"""One testbed run: network, checks, warm-up, normal gaps and attack episodes, scenario log.

    sudo -E env PYTHONPATH=src python3 stand/mininet/run_scenario.py --topology fig3_1 \
        --duration 1200 --seed 1 --log runs/r01/scenario.jsonl --inventory runs/inventory_fig3_1.json

Ryu (stand/ryu_app/dtcg_ryu.py) and the collector (python -m dt_catgard.collector.service)
must already run (see stand/README.md). Steps:
  1. start the Mininet network (topo.py), set OVS flow-table limits and protect the controller
     connection (Packet-In rate limit, inactivity probe: topo.controller_protection);
  2. wait until every switch has registered with Ryu and the LLDP topology matches the
     configuration (GET /dtcg/state);
  3. run_start, normal traffic only for the warm-up (GeneratorCfg.warmup_s), wait until the
     collector's telemetry file shows a formed initial state (every switch reported), warmup_end;
  4. alternate normal gaps and attack episodes (classes cycled in a seeded random order)
     until --duration; run_end; stop everything.
A run is DISCARDED (event "discard" with the reason, no run_end) if: the topology does not
match the configuration; a switch did not register; the twin did not form its initial
state; the warm-up was not completed (section 3.1).

Times in the log are time.time() of this machine; on one machine this is the clock of the
Ryu app as well (PTP note in stand/README.md). run_start is aligned to the 100 ms grid.
Leftovers are removed with safe_cleanup(), never with `mn -c`, which would kill the Ryu app.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from typing import Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, os.path.join(REPO, "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

from dt_catgard.collector.inventory import build_inventory, save_inventory, topology_from_args  # noqa: E402
from dt_catgard.collector.labels import ScenarioLog  # noqa: E402
from dt_catgard.config import GeneratorCfg  # noqa: E402

import attacks  # noqa: E402
import traffic  # noqa: E402


LLDP_GRACE_S = 10.0     # a topology deviation shorter than this does not discard the run


class Discard(Exception):
    """A rejection criterion of section 3.1 was met."""


# ------------------------------------------------------------------ planning
def plan_from_episodes(spec: str, warmup_s: float, gap_s: float, episode_s: float
                       ) -> Tuple[List[Tuple[str, float, float]], List[Optional[str]]]:
    """The fixed plan of --episodes: 'class:kind' items (or 'class:kind@seconds' with a length of their own, article D2
    pilot), every one after gap_s of normal traffic; returns (plan, kinds)."""
    plan, kinds, t = [], [], float(warmup_s)
    for item in spec.split(","):
        item, _, dur = item.strip().partition("@")
        cls, _, kind = item.partition(":")
        d = float(dur) if dur else float(episode_s)
        t += gap_s
        plan.append((cls, round(t, 3), round(d, 3)))
        kinds.append(kind or None)
        t += d
    return plan, kinds


# Article D2 series (docs/article_d2/protocol_series.md, section 2): the v2 plan of the seed in its first 900 s, then
# two episodes of the weak kinds in turn, W[i mod 4] at 990 s and W[(i + 1) mod 4] at 1200 s from the run start
# (i = number of the run in its series, from 0 in seed order); slow HTTP lasts 120 s, the others 60 s; 1380 s in all.
WEAK_KINDS = ("slow_http", "http_flood", "reflection", "pulse")
WEAK_SLOTS_S = (990.0, 1200.0)
WEAK_LENGTH_S = {"slow_http": 120.0}
WEAK_DEFAULT_S = 60.0
V2_PART_S = 900.0
WEAK_RUN_S = 1380.0


def plan_v2_weak(seed: int, index: int, warmup_s: float, gap_s=(30.0, 90.0), attack_s=(20.0, 60.0)
                 ) -> Tuple[List[Tuple[str, float, float]], List[Optional[str]]]:
    """(plan, kinds) of a run of the article D2 series: the v2 plan of the seed (plan_run with 900 s, kinds by
    attacks.kind_for) and the two weak episodes of position index."""
    plan = plan_run(V2_PART_S, warmup_s, seed, gap_s, attack_s)
    occurrence: Dict[str, int] = {}
    kinds: List[Optional[str]] = []
    for cls, _, _ in plan:
        kinds.append(attacks.kind_for(cls, seed, occurrence.get(cls, 0)))
        occurrence[cls] = occurrence.get(cls, 0) + 1
    for slot, kind in zip(WEAK_SLOTS_S, (WEAK_KINDS[index % 4], WEAK_KINDS[(index + 1) % 4])):
        plan.append(("DDoS", slot, WEAK_LENGTH_S.get(kind, WEAK_DEFAULT_S)))
        kinds.append(kind)
    return plan, kinds


# Article D2, series with unseen variants (docs/article_d2/protocol_unseen.md, section 3): six episodes in the order of
# random.Random(seed).shuffle, each after 60 s of normal traffic, from the end of the 30 s warm-up; 60 s of normal after
# the last; 990 s in all. The flash crowd (attacks.FLASH) is legitimate traffic, logged as flash_start / flash_end.
UNSEEN_EPISODES = (("DDoS", "slow_post", 120.0), ("DDoS", "slow_read", 120.0), ("DDoS", "reflection_np", 60.0),
                   ("DDoS", "pulse_feint", 60.0), (attacks.FLASH, "flash_crowd", 60.0), ("DDoS", "slow_http", 120.0))
UNSEEN_GAP_S = 60.0
UNSEEN_RUN_S = 990.0


def plan_unseen(seed: int, warmup_s: float) -> Tuple[List[Tuple[str, float, float]], List[Optional[str]]]:
    order = list(UNSEEN_EPISODES)
    random.Random(seed).shuffle(order)
    plan, kinds, t = [], [], float(warmup_s)
    for cls, kind, d in order:
        t += UNSEEN_GAP_S
        plan.append((cls, round(t, 3), d))
        kinds.append(kind)
        t += d
    return plan, kinds


# Article D2, series with flash crowds in training (docs/article_d2/protocol_flash.md, section 2):
#   d2fdev   -- the plan of the D2 fresh series (plan_v2_weak) and two flash crowds from every other host, 60 s each,
#               at 1410 s and 1530 s; 1650 s in all;
#   d2ffresh -- eight episodes in the order of random.Random(seed).shuffle, each after 60 s of normal traffic, from the end
#               of the 30 s warm-up, 60 s of normal after the last; 1230 s in all.
FLASH_DEV_SLOTS_S = (1410.0, 1530.0)
FLASH_DEV_RUN_S = 1650.0
FLASH_FRESH_EPISODES = (("DDoS", "slow_post", 120.0), ("DDoS", "slow_read", 120.0), ("DDoS", "slow_http", 120.0),
                        ("DDoS", "http_flood", 60.0), ("DDoS", "reflection_np", 60.0), ("DDoS", "pulse_feint", 60.0),
                        (attacks.FLASH, "flash_crowd", 60.0), (attacks.FLASH, "flash_half", 60.0))
FLASH_FRESH_RUN_S = 1230.0


def plan_flash_dev(seed: int, index: int, warmup_s: float, gap_s=(30.0, 90.0), attack_s=(20.0, 60.0)):
    plan, kinds = plan_v2_weak(seed, index, warmup_s, gap_s, attack_s)
    for slot in FLASH_DEV_SLOTS_S:
        plan.append((attacks.FLASH, slot, 60.0))
        kinds.append("flash_crowd")
    return plan, kinds


def plan_flash_fresh(seed: int, warmup_s: float):
    order = list(FLASH_FRESH_EPISODES)
    random.Random(seed).shuffle(order)
    plan, kinds, t = [], [], float(warmup_s)
    for cls, kind, d in order:
        t += UNSEEN_GAP_S
        plan.append((cls, round(t, 3), d))
        kinds.append(kind)
        t += d
    return plan, kinds


# Article D2, series with flash crowds at random places (docs/article_d2/protocol_random.md, section 2):
#   d2rdev   -- the episodes of plan_v2_weak of the seed and index, two dense flash crowds from every other host and one
#               realistic flash crowd (60 s each), all in the order of random.Random(seed).shuffle, each after 60 s of
#               normal traffic from the end of the 30 s warm-up, 60 s of normal after the last; the length follows the
#               plan (run_scenario.py --rdev-index I --print-duration gives it);
#   d2rfresh -- ten episodes in the same way; 1470 s in all.
RANDOM_GAP_S = 60.0
RDEV_FLASH = ((attacks.FLASH, "flash_crowd", 60.0), (attacks.FLASH, "flash_crowd", 60.0),
              (attacks.FLASH, attacks.SESSIONS_KIND, 60.0))
RFRESH_EPISODES = (("DDoS", "slow_post", 120.0), ("DDoS", "slow_read", 120.0), ("DDoS", "slow_http", 120.0),
                   ("DDoS", "http_flood", 60.0), ("DDoS", "reflection_np", 60.0), ("DDoS", "pulse_feint", 60.0),
                   (attacks.FLASH, "flash_crowd", 60.0), (attacks.FLASH, "flash_half", 60.0),
                   (attacks.FLASH, attacks.SESSIONS_KIND, 60.0), ("DDoS", attacks.MIMIC_KIND, 60.0))
RFRESH_RUN_S = 1470.0


def _place_random(items, seed: int, warmup_s: float):
    """(plan, kinds, run length): the items in the order of random.Random(seed).shuffle, each after RANDOM_GAP_S of normal
    traffic from the end of the warm-up, RANDOM_GAP_S of normal after the last."""
    order = list(items)
    random.Random(seed).shuffle(order)
    plan, kinds, t = [], [], float(warmup_s)
    for cls, kind, d in order:
        t += RANDOM_GAP_S
        plan.append((cls, round(t, 3), float(d)))
        kinds.append(kind)
        t += float(d)
    return plan, kinds, round(t + RANDOM_GAP_S, 3)


def plan_rdev(seed: int, index: int, warmup_s: float, gap_s=(30.0, 90.0), attack_s=(20.0, 60.0)):
    base, kinds = plan_v2_weak(seed, index, warmup_s, gap_s, attack_s)
    items = [(cls, kind, d) for (cls, _, d), kind in zip(base, kinds)] + list(RDEV_FLASH)
    return _place_random(items, seed, warmup_s)


def plan_rfresh(seed: int, warmup_s: float):
    return _place_random(RFRESH_EPISODES, seed, warmup_s)


# Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, section 4): ten episodes, the same
# plan in d2xdev and d2xfresh and in every branch (server) of a seed, placed by _place_random: the order of
# random.Random(seed).shuffle, each after 60 s of normal traffic from the end of the 30 s warm-up, 60 s of normal after
# the last; 30 + 900 + 660 = 1590 s. One policy-violation kind per run by the seed (seed mod 3 = 0, 1, 2: acl_bypass,
# rewrite_tunnel, acl_tamper). The legitimate loads (class attacks.FLASH: slow clients and three flash crowds) are logged
# as flash_start / flash_end, so that their ticks stay normal; the saturating flash crowd too (decision 9).
X_PV_KINDS = ("acl_bypass", "rewrite_tunnel", "acl_tamper")
X_RUN_S = 1590.0


def x_episodes(seed: int):
    """The ten (class, kind, length) items of the plan of a seed, in the order of the protocol's table (before the
    shuffle)."""
    return (("DDoS", "sht_slowloris", 120.0), ("DDoS", "sht_slowbody", 120.0), ("DDoS", "sht_slowread", 120.0),
            ("DDoS", "slow_http", 120.0), ("DDoS", "http_flood", 60.0),
            ("PolicyViolation", X_PV_KINDS[int(seed) % 3], 60.0),
            (attacks.FLASH, "slow_clients", 120.0), (attacks.FLASH, attacks.SESSIONS_KIND, 60.0),
            (attacks.FLASH, "flash_httperf", 60.0), (attacks.FLASH, "flash_saturating", 60.0))


def plan_xfresh(seed: int, warmup_s: float):
    return _place_random(x_episodes(seed), seed, warmup_s)


def plan_xdev(seed: int, warmup_s: float):
    """The plan of d2xdev: the same as that of d2xfresh (protocol_o1.md, section 4)."""
    return plan_xfresh(seed, warmup_s)


def plan_run(duration_s: float, warmup_s: float, seed: int, gap_s=(30.0, 90.0), attack_s=(20.0, 60.0),
             classes=attacks.ATTACK_CLASSES) -> List[Tuple[str, float, float]]:
    """Seeded plan of (class, start offset after run start, duration) episodes.

    ASSUMPTION: normal gaps uniform in [30, 90] s and attacks uniform in [20, 60] s
    (GeneratorCfg.normal_gap_s / attack_duration_s); classes are cycled, each cycle in a
    new random order; an episode that would not end 5 s before the end of the run is not
    started.
    """
    rng = random.Random(seed)
    plan = []
    t = warmup_s
    order: List[str] = []
    while True:
        t += rng.uniform(*gap_s)
        d = rng.uniform(*attack_s)
        if t + d > duration_s - 5.0:
            break
        if not order:
            order = list(classes)
            rng.shuffle(order)
        plan.append((order.pop(0), round(t, 3), round(d, 3)))
        t += d
    return plan


def align_to_grid(t: float, tick_s: float = 0.1) -> float:
    return math.ceil(t / tick_s) * tick_s


def safe_cleanup(topology) -> None:
    """Remove leftovers of an earlier run of THIS topology (OVS bridges, veth links, node shells).

    Not mininet.clean.cleanup() / `mn -c`: those kill every ryu-manager process (the Ryu app of
    this run must keep running) and delete /tmp/*.log."""
    from mininet.clean import killprocs, sh
    for s in topology.switches:
        subprocess.call(["ovs-vsctl", "--if-exists", "del-br", s], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)
    names = set(topology.node_names)
    links = sh("ip link show | egrep -o '([-_.[:alnum:]]+-eth[[:digit:]]+)'").splitlines()
    for link in links:
        if link.rsplit("-eth", 1)[0] in names:
            subprocess.call(["ip", "link", "del", link], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    killprocs("mininet:")


# ------------------------------------------------------------------- checks
def ryu_state(url: str, timeout: float = 2.0) -> Optional[Dict]:
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/dtcg/state", timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def topology_matches(state: Dict, inventory: Dict) -> Tuple[bool, str]:
    """Switches registered and LLDP links equal to the configured switch links."""
    sw = state.get("switches", {})
    missing = [s for s in inventory["switches"] if not sw.get(s, {}).get("connected")]
    if missing:
        return False, "switch(es) not registered: %s" % ",".join(missing)
    want = set()
    for l in inventory["links"]:
        want.add((l["src"], int(l["src_port"]), l["dst"], int(l["dst_port"])))
        want.add((l["dst"], int(l["dst_port"]), l["src"], int(l["src_port"])))
    got = {tuple(x) for x in state.get("links", [])}
    got = {(a, int(pa), b, int(pb)) for a, pa, b, pb in got}
    if got != want:
        return False, "topology mismatch: missing %s, unexpected %s" % (sorted(want - got)[:5], sorted(got - want)[:5])
    return True, "ok"


def initial_state_formed(telemetry_path: str, t_from: float, inventory: Dict) -> Tuple[bool, str]:
    """The collector produced messages after t_from in which every switch reported (no NaN
    TCAM utilisation): the twin can form its initial state from them."""
    if not os.path.exists(telemetry_path):
        return False, "no telemetry file %s" % telemetry_path
    n_ok = 0
    n_sw = len(inventory["switches"])
    with open(telemetry_path, "r", encoding="utf-8") as fh:
        for line in fh:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("timestamp", 0.0) < t_from:
                continue
            # rows 1..n_sw are the switches (node order controller, switches, hosts); column 10 = tcam_util
            rows = m["node_values"][1:1 + n_sw]
            if all(r[10] is not None for r in rows):
                n_ok += 1
    if n_ok < 20:
        return False, "the twin did not form its initial state (%d complete messages after warm-up start)" % n_ok
    return True, "ok"


# ---------------------------------------------------------------------- run
def main(argv=None) -> int:
    gen = GeneratorCfg()
    ap = argparse.ArgumentParser(description="DT-CATGARD testbed run")
    ap.add_argument("--topology", default="fig3_1", help="fig3_1 | scaled")
    ap.add_argument("--switches", type=int, default=None)
    ap.add_argument("--hosts", type=int, default=None)
    ap.add_argument("--duration", type=float, default=1200.0, help="run length, s (default 20 min)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--log", required=True, help="scenario log (JSON lines)")
    ap.add_argument("--inventory", default=None, help="write / use this inventory JSON (must match Ryu's)")
    ap.add_argument("--controller", default="127.0.0.1:6653")
    ap.add_argument("--ryu-rest", default="http://127.0.0.1:8080")
    ap.add_argument("--telemetry", default=None, help="collector output (checks the initial twin state)")
    ap.add_argument("--warmup", type=float, default=gen.warmup_s)
    ap.add_argument("--flows-per-s", type=float, default=None)
    ap.add_argument("--mean-flow-duration", type=float, default=None)
    ap.add_argument("--register-timeout", type=float, default=60.0)
    ap.add_argument("--tcam-capacity", type=int, default=None)
    ap.add_argument("--datapath", choices=("kernel", "user"), default=None,
                    help="OVS datapath (default: $DTCG_OVS_DATAPATH or kernel; user = without the kernel module)")
    ap.add_argument("--no-link-delay", action="store_true", help="no netem delay on links (htb bandwidth only)")
    ap.add_argument("--episodes", default=None,
                    help="validation runs: a fixed plan instead of the seeded one, e.g. "
                         "'DDoS:udp_fixed,PolicyViolation:hijack' (class:kind, in this order)")
    ap.add_argument("--episode-s", type=float, default=30.0, help="with --episodes: duration of every episode")
    ap.add_argument("--gap-s", type=float, default=20.0, help="with --episodes: normal traffic before every episode")
    ap.add_argument("--http-server", choices=("current", "bounded") + traffic.REAL_SERVERS, default=None,
                    help="article D2 pilot: the HTTP sink of every host (bounded: Apache 2.4 prefork defaults); "
                         "given at all, it also turns on the journal of every GET of the background. Article D2, "
                         "experiment [O] 1: apache-prefork, apache-event, nginx -- a real server on every host "
                         "(realsrv.py), started before the traffic agents")
    ap.add_argument("--svc-agent", choices=("on", "off"), default="off",
                    help="article D2 pilot: the service channel S agent and the server's metrics on every host (with a "
                         "real server: the collector outside the server, srvext.py)")
    ap.add_argument("--svc-ext", choices=("on", "off"), default="off",
                    help="article D2, experiment [O] 1: also the collector outside the server next to the bounded "
                         "server (svcext_<host>.jsonl, comparison D3); with --http-server bounded and --svc-agent on")
    ap.add_argument("--x-plan", choices=("dev", "fresh"), default=None,
                    help="article D2, experiment [O] 1: the ten episodes of d2xdev / d2xfresh (the same plan); the run "
                         "lasts 1590 s")
    ap.add_argument("--flash-dev-index", type=int, default=None,
                    help="article D2, series with flash crowds: the d2fdev plan of this position; the run lasts 1650 s")
    ap.add_argument("--flash-fresh-plan", action="store_true",
                    help="article D2, series with flash crowds: the eight episodes of d2ffresh; the run lasts 1230 s")
    ap.add_argument("--rdev-index", type=int, default=None,
                    help="article D2 random series: the plan of d2rdev (position of the weak kinds); --duration as given "
                         "by --print-duration")
    ap.add_argument("--rfresh-plan", action="store_true", help="article D2 random series: the plan of d2rfresh (1470 s)")
    ap.add_argument("--print-duration", action="store_true",
                    help="with --rdev-index or --rfresh-plan: print the run length of the plan and exit")
    ap.add_argument("--unseen-plan", action="store_true",
                    help="article D2, series with unseen variants: the six episodes of plan_unseen; the run lasts 990 s")
    ap.add_argument("--weak-index", type=int, default=None,
                    help="article D2 series: the v2 plan of the seed (900 s) and two weak episodes of this position "
                         "(the number of the run in its series); the run must last 1380 s")
    args = ap.parse_args(argv)
    if args.weak_index is not None and (args.episodes or abs(args.duration - WEAK_RUN_S) > 1e-9):
        ap.error("--weak-index goes with --duration %g and without --episodes" % WEAK_RUN_S)
    if args.unseen_plan and (args.episodes or args.weak_index is not None or abs(args.duration - UNSEEN_RUN_S) > 1e-9):
        ap.error("--unseen-plan goes with --duration %g, without --episodes and --weak-index" % UNSEEN_RUN_S)
    if args.print_duration:
        if args.rdev_index is not None and args.rfresh_plan:
            ap.error("--print-duration goes with one of --rdev-index, --rfresh-plan")
        if args.rdev_index is not None:
            print(plan_rdev(args.seed, args.rdev_index, args.warmup, tuple(gen.normal_gap_s), tuple(gen.attack_duration_s))[2])
        elif args.rfresh_plan:
            print(plan_rfresh(args.seed, args.warmup)[2])
        else:
            ap.error("--print-duration goes with --rdev-index or --rfresh-plan")
        return 0
    plans = [args.episodes is not None, args.weak_index is not None, args.unseen_plan, args.flash_dev_index is not None,
             args.flash_fresh_plan, args.rdev_index is not None, args.rfresh_plan, args.x_plan is not None]
    if sum(plans) > 1:
        ap.error("one plan at a time: --episodes, --weak-index, --unseen-plan, --flash-dev-index, --flash-fresh-plan, "
                 "--rdev-index, --rfresh-plan, --x-plan")
    if args.x_plan is not None and abs(args.duration - plan_xfresh(args.seed, args.warmup)[2]) > 1e-6:
        ap.error("--x-plan goes with --duration %g" % plan_xfresh(args.seed, args.warmup)[2])
    if args.svc_ext == "on" and (args.http_server != "bounded" or args.svc_agent != "on"):
        ap.error("--svc-ext on goes with --http-server bounded and --svc-agent on")
    real_server = args.http_server in traffic.REAL_SERVERS
    o1 = real_server or args.svc_ext == "on" or args.x_plan is not None    # experiment [O] 1 records more in run_start
    # experiment [O] 1 (protocol section 11, item 4: failures right after the 100th request of a connection): the GET
    # journal gets the connection and the number of the request on it; the journals of earlier runs stay as they were
    req_conn = o1 and args.http_server is not None
    if args.rdev_index is not None:
        need = plan_rdev(args.seed, args.rdev_index, args.warmup, tuple(gen.normal_gap_s), tuple(gen.attack_duration_s))[2]
        if abs(args.duration - need) > 1e-6:
            ap.error("--rdev-index %d with seed %d goes with --duration %g" % (args.rdev_index, args.seed, need))
    if args.rfresh_plan and abs(args.duration - RFRESH_RUN_S) > 1e-9:
        ap.error("--rfresh-plan goes with --duration %g" % RFRESH_RUN_S)
    if args.flash_dev_index is not None and abs(args.duration - FLASH_DEV_RUN_S) > 1e-9:
        ap.error("--flash-dev-index goes with --duration %g" % FLASH_DEV_RUN_S)
    if args.flash_fresh_plan and abs(args.duration - FLASH_FRESH_RUN_S) > 1e-9:
        ap.error("--flash-fresh-plan goes with --duration %g" % FLASH_FRESH_RUN_S)
    if args.datapath:
        os.environ["DTCG_OVS_DATAPATH"] = args.datapath
    if args.no_link_delay:
        os.environ["DTCG_LINK_DELAY"] = "0"

    from mininet.log import setLogLevel
    from topo import apply_flow_limits, build_net, fix_checksum_offload, protect_controller

    setLogLevel("warning")
    topo = topology_from_args(args.topology, args.switches, args.hosts)
    cap = int(args.tcam_capacity if args.tcam_capacity is not None else gen.tcam_capacity)
    inv = build_inventory(topo, tcam_capacity=cap)
    if args.inventory:
        if os.path.exists(args.inventory):
            with open(args.inventory) as fh:
                if json.load(fh) != json.loads(json.dumps(inv)):
                    print("inventory %s differs from the configured topology" % args.inventory, file=sys.stderr)
                    return 2
        else:
            save_inventory(inv, args.inventory)
    os.makedirs(os.path.dirname(os.path.abspath(args.log)) or ".", exist_ok=True)
    scen = ScenarioLog(args.log)
    rng = random.Random(args.seed)
    (lam_lo, lam_hi), (dur_lo, dur_hi) = traffic.ranges_for(len(topo.switches), len(topo.hosts))
    lam = args.flows_per_s or rng.uniform(lam_lo, lam_hi)
    mean_dur = args.mean_flow_duration or rng.uniform(dur_lo, dur_hi)
    if args.episodes == "none":            # normal traffic only (technical run of the unseen series)
        plan, kinds = [], []
    elif args.episodes:
        plan, kinds = plan_from_episodes(args.episodes, args.warmup, args.gap_s, args.episode_s)
    elif args.unseen_plan:
        plan, kinds = plan_unseen(args.seed, args.warmup)
    elif args.flash_dev_index is not None:
        plan, kinds = plan_flash_dev(args.seed, args.flash_dev_index, args.warmup, tuple(gen.normal_gap_s),
                                     tuple(gen.attack_duration_s))
    elif args.flash_fresh_plan:
        plan, kinds = plan_flash_fresh(args.seed, args.warmup)
    elif args.rdev_index is not None:
        plan, kinds, _ = plan_rdev(args.seed, args.rdev_index, args.warmup, tuple(gen.normal_gap_s),
                                   tuple(gen.attack_duration_s))
    elif args.rfresh_plan:
        plan, kinds, _ = plan_rfresh(args.seed, args.warmup)
    elif args.x_plan is not None:
        plan, kinds, _ = (plan_xdev if args.x_plan == "dev" else plan_xfresh)(args.seed, args.warmup)
    elif args.weak_index is not None:
        plan, kinds = plan_v2_weak(args.seed, args.weak_index, args.warmup, tuple(gen.normal_gap_s),
                                   tuple(gen.attack_duration_s))
    else:
        plan = plan_run(args.duration, args.warmup, args.seed, tuple(gen.normal_gap_s), tuple(gen.attack_duration_s))
        occurrence: Dict[str, int] = {}
        kinds = []
        for cls, _, _ in plan:
            kinds.append(attacks.kind_for(cls, args.seed, occurrence.get(cls, 0)))
            occurrence[cls] = occurrence.get(cls, 0) + 1
    host_bps = min(l.capacity_bps for l in topo.links if l.type.name == "DATA" and
                   (topo.role_of(l.u).name == "HOST" or topo.role_of(l.v).name == "HOST"))
    bg = traffic.background_scale(lam, mean_dur, len(topo.hosts), host_bps)
    stop_evt = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop_evt.set())
    signal.signal(signal.SIGINT, lambda *_: stop_evt.set())

    safe_cleanup(topo)
    net, _ = build_net(topo, args.controller, cap)
    runner = None
    servers = None
    run_dir = os.path.dirname(os.path.abspath(args.log))
    t_start = None
    try:
        net.build()
        net.start()
        apply_flow_limits(topo, cap)
        fix_checksum_offload(net)
        ctl = protect_controller(topo.switches)     # Packet-In rate limit, inactivity probe (ASSUMPTION)
        print("controller connection of every switch: %s" % ctl, flush=True)
        # (1) switches registered, (2) topology matches the configuration
        t_dead = time.time() + args.register_timeout
        ok, why = False, "Ryu REST API not reachable at %s" % args.ryu_rest
        while time.time() < t_dead and not stop_evt.is_set():
            st = ryu_state(args.ryu_rest)
            if st is not None:
                ok, why = topology_matches(st, inv)
                if ok:
                    break
            time.sleep(1.0)
        if not ok:
            raise Discard(why)
        if o1:              # experiment [O] 1: the real servers listen before run_start and before the agents
            import realsrv
            if real_server:
                try:
                    servers = traffic.start_servers(net, inv, args.http_server, run_dir)
                except realsrv.ServerError as exc:
                    raise Discard("servers not started: %s" % exc)
            o1_fields = dict(server_branch=realsrv.BRANCH_CODES.get(args.http_server), svc_ext=args.svc_ext,
                             programs=realsrv.program_versions(),
                             server_configs={h: s.info() for h, s in (servers or {}).items()},
                             req_conn=req_conn,
                             **({} if args.x_plan is None else dict(x_plan=args.x_plan)))
        # (3) warm-up on normal traffic
        t_start = align_to_grid(time.time() + 0.05)
        time.sleep(max(0.0, t_start - time.time()))
        scen.log("run_start", t=t_start, topology=topo.name, seed=args.seed, duration_s=args.duration,
                 flows_per_s=round(lam, 3), mean_flow_duration_s=round(mean_dur, 3), warmup_s=args.warmup,
                 tcam_capacity=cap, controller_connection=ctl, plan=[list(p) for p in plan],
                 attack_set=attacks.ATTACK_SET, kinds=kinds, background=bg,
                 **(dict(http_server=args.http_server, svc_agent=args.svc_agent) if args.http_server or
                    args.svc_agent == "on" else {}),
                 **({} if args.weak_index is None else dict(weak_index=args.weak_index)),
                 **(dict(unseen_plan=True) if args.unseen_plan else {}),
                 **({} if args.flash_dev_index is None else dict(flash_dev_index=args.flash_dev_index)),
                 **(dict(flash_fresh_plan=True) if args.flash_fresh_plan else {}),
                 **({} if args.rdev_index is None else dict(rdev_index=args.rdev_index)),
                 **(dict(rfresh_plan=True) if args.rfresh_plan else {}),
                 **(o1_fields if o1 else {}))
        sched = traffic.make_schedule(sorted(inv["hosts"]), args.duration, lam, mean_dur, args.seed,
                                      rate_scale=bg["rate_scale"])
        workdir = os.path.join(os.path.dirname(os.path.abspath(args.log)), "traffic")
        runner = traffic.TrafficRunner(net, inv, sched, workdir, http_server=args.http_server,
                                       svc_agent=args.svc_agent == "on", svc_ext=args.svc_ext == "on",
                                       servers=servers, req_conn=req_conn)
        runner.start(t_origin=t_start, until=t_start + args.duration)
        bad_since = None
        while time.time() < t_start + args.warmup:
            if stop_evt.is_set():
                raise Discard("warm-up not completed (interrupted)")
            st = ryu_state(args.ryu_rest)
            ok_now, why = topology_matches(st, inv) if st is not None else (False, "Ryu not reachable")
            # ASSUMPTION: an LLDP link may time out for a moment under load (ryu.topology deletes it
            # and rediscovers it); only a deviation that lasts LLDP_GRACE_S discards the run
            if ok_now:
                bad_since = None
            elif bad_since is None:
                bad_since = time.time()
            elif time.time() - bad_since >= LLDP_GRACE_S:
                raise Discard("warm-up not completed: %s (for %.0f s)" % (why, time.time() - bad_since))
            if runner.alive() < len(inv["hosts"]):
                raise Discard("warm-up not completed: %d of %d traffic agents running"
                              % (runner.alive(), len(inv["hosts"])))
            if real_server and runner.servers_alive() < len(inv["hosts"]):
                raise Discard("warm-up not completed: %d of %d servers running"
                              % (runner.servers_alive(), len(inv["hosts"])))
            time.sleep(1.0)
        if args.telemetry:
            ok, why = initial_state_formed(args.telemetry, t_start, inv)
            if not ok:
                raise Discard(why)
        scen.log("warmup_end")
        # (4) normal gaps and attack episodes
        for i, (cls, offset, dur) in enumerate(plan):
            while time.time() < t_start + offset:
                if stop_evt.wait(min(0.5, max(0.0, t_start + offset - time.time()))):
                    break
            if stop_evt.is_set():
                break
            ep = attacks.plan_episode(cls, inv, random.Random(args.seed * 1000 + i), dur, kind=kinds[i])
            attacks.run_episode(net, inv, ep, scen, seed=args.seed * 1000 + i, stop_evt=stop_evt,
                                workdir=os.path.join(os.path.dirname(os.path.abspath(args.log)), "attacks"))
        while time.time() < t_start + args.duration and not stop_evt.is_set():
            stop_evt.wait(0.5)
        scen.log("run_end", interrupted=stop_evt.is_set())
        print("run finished: %s" % args.log)
        return 0
    except Discard as exc:
        scen.log("discard", reason=str(exc))
        print("run DISCARDED: %s" % exc, file=sys.stderr)
        return 3
    finally:
        if runner is not None:
            runner.stop()
        elif servers:                       # started, but the agents were not
            traffic.stop_servers(servers, os.path.join(run_dir, "traffic"))
        try:
            net.stop()
        finally:
            safe_cleanup(topo)


if __name__ == "__main__":
    sys.exit(main())
