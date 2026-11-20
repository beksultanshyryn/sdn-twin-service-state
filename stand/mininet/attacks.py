"""Attack episodes on the Mininet testbed: four classes (fig. 2.6), several kinds each (attack set v2).

Every episode has seeded random parameters (``plan_episode``) and is executed by ``run_episode``,
which writes attack_start / attack_end events with timestamps to the scenario log around the actual
execution; attack_end carries what the generators report they sent (``measured``). The kind of an
episode is assigned by ``kind_for``: within a class the kinds are taken in turn over the episodes of
consecutive runs, so that every kind gets about the same number of episodes in a series. The choice of
parameters is pure Python and unit-tested; execution needs Mininet, hping3, iperf3, ovs-ofctl and
attackgen.py (standard-library generators of this directory).

Classes and kinds (what each attack does to the network; the class is the target of the attack):

  DDoS -- traffic that exhausts a victim host or service (1-3 attackers):
    syn          TCP SYN flood, a new source port per packet (hping3 -S)
    syn_spoof    the same with random spoofed source addresses (hping3 -S --rand-source)
    udp          UDP flood, a new source port per packet (hping3 --udp)
    udp_fixed    volumetric UDP flood on one 5-tuple per attacker: after the first packet the
                 reactive rule forwards it at full rate and it fills the victim's access link
                 (hping3 --udp -k)
    icmp         ICMP echo flood (hping3 --icmp)
    http_flood   keep-alive HTTP GET flood on the victim's web service (port 8000; each answer is a
                 20 kB object), application layer (attackgen http-flood)
    slow_http    slow HTTP: hundreds of connections that send an incomplete request and one more
                 header line every few seconds (attackgen slow-http)
    pulse        low-rate pulsing UDP: short bursts at a high rate once a period (attackgen pulse;
                 shrew-type, Kuzmanovic & Knightly 2003)
    reflection   reflected, amplified UDP: requests with the victim's address as source are sent to
                 2-3 reflector hosts, which answer the victim with 8-25 times the bytes
                 (attackgen reflect-req / reflector)
  FlowTableSaturation -- distinct flows that fill the switches' flow tables (one attacker):
    burst        new 5-tuples at a high rate towards 3 hosts (hping3 -S -p ++1024)
    keepalive    new 5-tuples at a moderate rate, each sent again before the idle timeout, so that
                 the rules stay and the tables grow to their limit (attackgen keepalive)
  ControlPlaneFlood -- table misses that reach the controller as Packet-In and cannot be turned into
  a rule (1-2 attackers):
    unknown_dst  UDP to addresses no host has, random destination MACs and ports (attackgen
                 unknown-dst)
    arp          ARP requests for random addresses (attackgen arp)
  PolicyViolation -- the forwarding of a switch departs from the approved policy: rules that the
  controller did not install, or approved rules removed or changed (ovs-ofctl on the switch, i.e.
  access to the switch past the controller):
    acl_bypass      a rule above the approved ACL forwards attacker -> protected service, plus a
                    rule at the ACL's own priority that overlaps it with another action; the
                    attacker then pulls data from the service (iperf3 -R)
    rewrite_tunnel  the attacker connects to an unprotected port of the server; a rule rewrites the
                    destination port to the protected one and a second rule rewrites the answers
                    back (dynamic flow tunnelling, Porras et al. 2012); then data are pulled
    acl_tamper      the approved ACL drop of a protected service is deleted, or its action changed
                    to forward; then data are pulled; the ACL is restored at the end
    mirror          two rules copy every packet to and from a server to another host on its switch
                    (eavesdropping)
    hijack          rules redirect the web service of a host to another host on the same switch,
                    which answers in its name (rewritten addresses and port)
    blackhole       a drop rule cuts a service (port) or all traffic of a host

All rates, sizes and durations are drawn from the ranges below; the kinds and their ranges are the
experiment design of attack set v2 (stand/README.md, "Атаки").
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import shlex
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ATTACKGEN = os.path.join(HERE, "attackgen.py")

ATTACK_SET = "v2"
ATTACK_CLASSES = ("DDoS", "FlowTableSaturation", "ControlPlaneFlood", "PolicyViolation")
KINDS = {
    "DDoS": ("syn", "syn_spoof", "udp", "udp_fixed", "icmp", "http_flood", "slow_http", "pulse", "reflection"),
    "FlowTableSaturation": ("burst", "keepalive"),
    "ControlPlaneFlood": ("unknown_dst", "arp"),
    "PolicyViolation": ("acl_bypass", "rewrite_tunnel", "acl_tamper", "mirror", "hijack", "blackhole"),
}
UNKNOWN_NET = "10.0.200.0/21"   # addresses no host has (control-plane flood targets)
PV_PRIORITY = 30010             # above the approved ACL (30000/30001 in the Ryu app)
PV_ACL_PRIORITY = 30000         # = priority of the approved ACL drop (same-priority conflict)
PV_TUNNEL_PRIORITY = 30005      # tunnel rules: above the ACL, so that the rewritten flow is not dropped
PV_RULE_PRIORITY = 20000        # mirror / hijack / blackhole: below the ACL, above the default goto
TUNNEL_PORTS = (2222, 4422, 6022, 8022)
HTTP_PORT, TCP_SINK_PORT, UDP_SINK_PORT = 8000, 5001, 5002   # flowgen.py services on every host
HIJACK_PORT = 8080
REFLECT_PORT = 53


@dataclass
class Episode:
    cls: str
    attackers: List[str]
    victim: Optional[str]
    duration: float
    params: Dict[str, Any] = field(default_factory=dict)
    # files the episode writes when it starts (name -> text), drawn from the episode's random generator after the
    # parameters and not logged (article D2, experiment [O] 1: the session files of the httperf crowds)
    files: Dict[str, str] = field(default_factory=dict, repr=False, compare=False)


VARIANT_RE = re.compile(r"^(.+?)_([kr])(\d+)$")


def parse_kind(kind: Optional[str]) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    """(base kind, number of attackers, number of reflectors) of a requested kind. The stress variants of the
    series v2x name a base kind with a suffix: burst_k2 / keepalive_k3 (k attackers of a flow-table
    saturation, each with its own targets, the drawn rate and table budget shared between them),
    syn_spoof_k4 / udp_k5 (k attackers of a DDoS, each at the drawn rate), unknown_dst_k3 (k attackers of
    a control-plane flood, the drawn rate shared), reflection_r4 (r reflectors). A plain kind gives
    (kind, None, None). Variants are taken only when requested explicitly (run_scenario.py --episodes);
    KINDS and kind_for, which draw the kinds of the recorded series, do not change, and a plain kind draws
    exactly the same episode as before."""
    m = VARIANT_RE.match(kind or "")
    if not m:
        return kind, None, None
    n = int(m.group(3))
    return m.group(1), (n if m.group(2) == "k" else None), (n if m.group(2) == "r" else None)


def kind_for(cls: str, seed: int, occurrence: int) -> str:
    """Kind of the occurrence-th episode (0-based) of class cls in the run with this seed: the kinds of
    a class are taken in turn, two steps per run, so that consecutive runs continue the cycle and every
    block of a few runs has every kind."""
    kinds = KINDS[cls]
    return kinds[(2 * int(seed) + int(occurrence)) % len(kinds)]


def _logu(rng: random.Random, lo: float, hi: float) -> float:
    return math.exp(rng.uniform(math.log(lo), math.log(hi)))


def _sorted_hosts(inventory: Dict) -> List[str]:
    return sorted(inventory["hosts"], key=lambda n: (len(n), n))


def _same_switch(inventory: Dict, h: str) -> List[str]:
    sw = inventory["hosts"][h]["switch"]
    return [x for x in _sorted_hosts(inventory) if x != h and inventory["hosts"][x]["switch"] == sw]


# Article D2, series with unseen variants (docs/article_d2/protocol_unseen.md, section 2): kinds of DDoS no model was
# trained on, taken only when requested explicitly (run_scenario.py --unseen-plan), and the flash crowd -- legitimate
# short GETs from every other host to one server, logged as flash_start / flash_end, so that its ticks stay normal.
# KINDS and kind_for, which draw the kinds of the recorded series, do not change.
UNSEEN_KINDS = ("slow_post", "slow_read", "reflection_np", "pulse_feint")
FLASH = "Flash"
NEW_REFLECT_PORTS = (1900, 11211)


def _plan_unseen(inventory: Dict, rng: random.Random, duration: float, kind: str) -> Episode:
    hosts = _sorted_hosts(inventory)
    victim = rng.choice(hosts)
    others = [h for h in hosts if h != victim]
    if kind == "reflection_np":
        attackers = rng.sample(others, 1)
        rest = [h for h in others if h not in attackers]
        reflectors = rng.sample(rest, min(len(rest), rng.randint(2, 3)))
        return Episode("DDoS", attackers, victim, duration,
                       dict(kind=kind, rate_pps=round(_logu(rng, 1000, 6000)), amp=round(rng.uniform(8, 25), 1),
                            size=48, port=rng.choice(NEW_REFLECT_PORTS), reflectors=reflectors))
    attackers = rng.sample(others, rng.randint(1, min(2 if kind == "pulse_feint" else 3, len(others))))
    # connections 300-500 for both slow variants: deviation 1 of the series (decision log, 06.11), after the technical
    # run 1699 -- with the declared 100-500 and 50-200 the handlers were held but not exhausted (228 and 182 of 256)
    if kind == "slow_post":
        p = dict(kind=kind, conns=rng.randint(300, 500), open_rate=round(_logu(rng, 20, 100)),
                 interval_s=round(rng.uniform(5, 9), 1), content_length=int(round(_logu(rng, 1e5, 1e6))), port=HTTP_PORT)
    elif kind == "slow_read":
        p = dict(kind=kind, conns=rng.randint(300, 500), rcvbuf=4096, read_min=64, read_max=512, gap_min_s=1.0,
                 gap_max_s=2.0, path="/big", port=HTTP_PORT)
    else:   # pulse_feint
        p = dict(kind=kind, burst_pps=round(_logu(rng, 10000, 30000)), period_min_s=0.5, period_max_s=4.0,
                 on_min_s=0.05, on_max_s=0.5, size=1000, dport=UDP_SINK_PORT)
    return Episode("DDoS", attackers, victim, duration, p)


def _plan_flash(inventory: Dict, rng: random.Random, duration: float, half: bool = False) -> Episode:
    """The flash crowd: every other host (flash_crowd), or ceil((n - 1) / 2) of them drawn at random (flash_half, the
    new shape of the D2 series with flash crowds in training, docs/article_d2/protocol_flash.md, section 2)."""
    hosts = _sorted_hosts(inventory)
    server = rng.choice(hosts)
    clients = [h for h in hosts if h != server]
    rate = round(_logu(rng, 100, 600))
    if half:
        clients = sorted(rng.sample(clients, (len(clients) + 1) // 2), key=lambda n: (len(n), n))
    return Episode(FLASH, clients, server, duration, dict(kind="flash_half" if half else "flash_crowd", rate_rps=rate,
                                                          conns=4, port=HTTP_PORT))


# Article D2, series with flash crowds at random places (docs/article_d2/protocol_random.md, section 2): the realistic
# flash crowd (FLASH, kind flash_sessions) -- every other host, round(R / r) sessions in all, R 100-600 requests/s
# log-uniform, r 0.5-2 requests/s per session log-uniform, pages by Zipf (attackgen sessions); and the attack that
# mimics it (DDoS, kind mimic_flood) -- the same clients, rates and sessions, every request to /big. Logged like the
# other flash crowds (flash_start / flash_end, ticks normal) and attacks (attack_start / attack_end). KINDS and
# kind_for, which draw the kinds of the recorded series, do not change.
SESSIONS_KIND, MIMIC_KIND = "flash_sessions", "mimic_flood"


def _plan_sessions(inventory: Dict, rng: random.Random, duration: float, mimic: bool = False) -> Episode:
    hosts = _sorted_hosts(inventory)
    server = rng.choice(hosts)
    clients = [h for h in hosts if h != server]
    rate = round(_logu(rng, 100, 600))
    per_session = round(_logu(rng, 0.5, 2.0), 3)
    total = max(len(clients), int(round(rate / per_session)))
    by_client = [total // len(clients) + (1 if i < total % len(clients) else 0) for i in range(len(clients))]
    p = dict(kind=MIMIC_KIND if mimic else SESSIONS_KIND, rate_rps=rate, session_rate=per_session,
             sessions_by_client=by_client, sessions_total=total, paths="big" if mimic else "zipf", port=HTTP_PORT)
    return Episode("DDoS" if mimic else FLASH, clients, server, duration, p)


# Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, sections 2 and 4): three kinds of
# DDoS by the well-known tool slowhttptest 1.9.0 -- slow headers (-H), slow body (-B, POST /upload) and slow read (-X,
# /big) -- and three legitimate loads of the class Flash, logged as flash_start / flash_end so that their ticks stay
# normal: slow clients (curl 8.5.0 --limit-rate) and two crowds of the independent generator httperf 0.9.0, below and
# above the 256 handlers of Apache prefork (the saturating crowd is normal too, decision 9 of the protocol). Victims and
# attackers are drawn like those of DDoS, servers and clients like those of the flash crowds. Taken only when requested
# explicitly (the plans of run_scenario.py); KINDS and kind_for, which draw the kinds of the recorded series, do not
# change.
SHT_KINDS = {"sht_slowloris": "H", "sht_slowbody": "B", "sht_slowread": "X"}     # kind -> test mode of slowhttptest
SHT_PATHS = {"H": "/", "B": "/upload", "X": "/big"}
SHT_PROC_CONNS = 1000           # connections of one slowhttptest process at most (limit of descriptors)
SHT_PROBE_TIMEOUT_S = 3
SLOW_CLIENTS_KIND = "slow_clients"
HTTPERF_KINDS = {"flash_httperf": (50, 200), "flash_saturating": (400, 1200)}     # kind -> range of the sessions K
HTTPERF_PROC_SESSIONS = 1000    # sessions of one httperf process at most (select(): FD_SETSIZE = 1024 descriptors)
HTTPERF_TIMEOUT_S = 10
# grace of every process of these kinds after its stop signal, then SIGKILL (_stop_episode): slowhttptest and httperf
# write their statistics on SIGINT within a second, the slow-clients driver needs at most SLOW_GRACE_S = 1.5 s of
# attackgen.py plus a line per transfer; 10 s leaves a wide margin on a loaded machine and stays far below the 60 s of
# normal traffic after every episode, so the next one still starts on plan. The episode ends in the scenario log when
# the stop is requested (run_episode), so the grace does not lengthen the labelled interval.
TOOL_STOP_GRACE_S = 10.0
CROWD_PAGES = ("/", "/p1", "/p2", "/p3", "/p4")     # pages of the realistic flash crowd (attackgen.SESSION_PAGES)
CROWD_WEIGHTS = tuple(1.0 / (j + 1) for j in range(len(CROWD_PAGES)))     # Zipf, s = 1
# what every curl transfer of the slow clients reports (-w): exit code, HTTP status, body bytes sent and received, and
# the times (s from its start) of the connection, of the start of the transfer, of the first byte of the answer and of
# the end
CURL_FIELDS = ("exitcode", "http_code", "size_upload", "size_download", "time_connect", "time_pretransfer",
               "time_starttransfer", "time_total")
CURL_WRITE_OUT = " ".join("%%{%s}" % f for f in CURL_FIELDS) + "\\n"      # curl writes \n as a newline


def _shares(n: int, k: int) -> List[int]:
    """n split into k parts as equal as possible, the remainder to the first ones."""
    return [n // k + (1 if i < n % k else 0) for i in range(k)]


def _procs(n: int, per: int) -> int:
    """Processes needed for n connections or sessions, at most per in one."""
    return max(1, int(math.ceil(n / float(per))))


def _plan_sht(inventory: Dict, rng: random.Random, duration: float, kind: str) -> Episode:
    """slowhttptest: victim and 1-3 attackers as for DDoS; per attacker the connection rate R (log-uniform 20-100/s)
    and C = ceil(R (d + 5)) connections over the test length d + 5 s, since the tool does not open again what the server
    closes; P = ceil(C / 1000) processes, each with ceil(C / P) connections at ceil(R / P) per second. slowhttptest
    reads -i, -n and -z as integers, so these are drawn as integers."""
    hosts = _sorted_hosts(inventory)
    victim = rng.choice(hosts)
    others = [h for h in hosts if h != victim]
    attackers = rng.sample(others, rng.randint(1, min(3, len(others))))
    mode = SHT_KINDS[kind]
    rate = int(round(_logu(rng, 20, 100)))
    length = float(duration) + 5
    conns = int(math.ceil(rate * length))
    procs = _procs(conns, SHT_PROC_CONNS)
    p = dict(kind=kind, mode=mode, open_rate=rate, conns=conns, procs=procs,
             proc_conns=int(math.ceil(conns / float(procs))), proc_rate=int(math.ceil(rate / float(procs))),
             length_s=int(math.ceil(length)), probe_timeout_s=SHT_PROBE_TIMEOUT_S, path=SHT_PATHS[mode], port=HTTP_PORT)
    if mode in ("H", "B"):
        p["interval_s"] = rng.randint(5, 9)
    if mode == "B":
        p["content_length"] = int(round(_logu(rng, 1e5, 1e6)))
    if mode == "X":   # as the stand's own slow read: receive window up to 4096 bytes, 64-512 bytes read every 1-2 s
        p.update(window_min=1, window_max=4096, read_interval_s=rng.randint(1, 2), read_bytes=rng.randint(64, 512),
                 pipeline=1)
    return Episode("DDoS", attackers, victim, duration, p)


def _plan_slow_clients(inventory: Dict, rng: random.Random, duration: float) -> Episode:
    """Legitimate slow clients: server as for the flash crowds, clients every other host; K concurrent connections
    (log-uniform 20-100), slot j an upload if j is even (body 50-500 kB at 1-8 kB/s to /upload) and a download of /big
    (10-64 kB/s) if it is odd, sizes and rates log-uniform (1 kB = 1000 bytes); slot j belongs to client j mod n, so the
    clients have equal shares, the remainder to the first ones."""
    hosts = _sorted_hosts(inventory)
    server = rng.choice(hosts)
    clients = [h for h in hosts if h != server]
    k = int(round(_logu(rng, 20, 100)))
    owner, dirs, rates, bodies = [], [], [], []
    for j in range(k):
        up = j % 2 == 0
        bodies.append(int(round(_logu(rng, 50e3, 500e3))) if up else 0)
        rates.append(int(round(_logu(rng, 1e3, 8e3) if up else _logu(rng, 10e3, 64e3))))
        dirs.append("up" if up else "down")
        owner.append(clients[j % len(clients)])
    p = dict(kind=SLOW_CLIENTS_KIND, conns=k, slots_by_client=[owner.count(c) for c in clients], slot_client=owner,
             slot_dir=dirs, slot_rate_Bps=rates, slot_body_B=bodies, port=HTTP_PORT)
    return Episode(FLASH, clients, server, duration, p)


def httperf_sessions(rng: random.Random, sessions: int, rate: float, duration: float,
                     first: int = 0) -> Tuple[str, int]:
    """(text of an httperf --wsesslog file, number of its requests). Sessions are numbered first, first + 1, ...; a
    session is a sequence of single requests (no bursts) to pages drawn by Zipf among CROWD_PAGES with the query
    ?u=<k*1000003 + i> (session k, request i), every request but the last followed by think=<pause>, the pauses
    exponential with mean 1 / rate; requests are added while the sum of the pauses stays below the episode's length, so
    that a session ends by itself before the end of the episode. Format of man httperf (--wsesslog): lines starting with
    # are comments, a blank line separates two sessions."""
    out = ["# DT-CATGARD, article D2, experiment [O] 1: %d sessions, %.3f requests/s per session, %g s"
           % (sessions, rate, duration)]
    n_req, length_ms = 0, int(round(duration * 1000))
    for s in range(sessions):
        if s:
            out.append("")
        k, total_ms, i = first + s, 0, 0       # pauses in whole milliseconds, as written: their sum is exact
        while True:
            uri = "%s?u=%d" % (rng.choices(CROWD_PAGES, CROWD_WEIGHTS)[0], k * 1000003 + i)
            pause_ms = int(round(rng.expovariate(rate) * 1000))
            n_req += 1
            if total_ms + pause_ms >= length_ms:
                out.append(uri)
                break
            out.append("%s think=%d.%03d" % (uri, pause_ms // 1000, pause_ms % 1000))
            total_ms += pause_ms
            i += 1
    return "\n".join(out) + "\n", n_req


def _plan_httperf(inventory: Dict, rng: random.Random, duration: float, kind: str) -> Episode:
    """httperf crowd: server as for the flash crowds, clients every other host; K sessions in all (log-uniform 50-200
    below and 400-1200 above the 256 handlers of prefork), r requests/s per session (log-uniform 0.5-2), equal shares of
    the clients, the remainder to the first ones; a client with more than 1000 sessions runs several processes with
    equal shares. The session files are built from the same random generator right after the parameters, sessions
    numbered over the whole episode in the order of clients and processes."""
    hosts = _sorted_hosts(inventory)
    server = rng.choice(hosts)
    clients = [h for h in hosts if h != server]
    lo, hi = HTTPERF_KINDS[kind]
    total = int(round(_logu(rng, lo, hi)))
    rate = round(_logu(rng, 0.5, 2.0), 3)
    by_client = _shares(total, len(clients))
    files: Dict[str, str] = {}
    planned, first = [], 0
    for c, n in zip(clients, by_client):
        req = 0
        for j, m in enumerate(_shares(n, _procs(n, HTTPERF_PROC_SESSIONS))):
            if m:
                files["sess_%s_%d.txt" % (c, j)], nr = httperf_sessions(rng, m, rate, duration, first)
                first += m
                req += nr
        planned.append(req)
    p = dict(kind=kind, sessions_total=total, session_rate=rate, sessions_by_client=by_client,
             requests_by_client=planned, requests_planned=sum(planned), paths="zipf", port=HTTP_PORT)
    return Episode(FLASH, clients, server, duration, p, files=files)


def plan_episode(cls: str, inventory: Dict, rng: random.Random, duration: float,
                 kind: Optional[str] = None) -> Episode:
    """Seeded random parameters of one attack episode (kind: from kind_for; None = drawn)."""
    if cls == FLASH:
        if kind == SESSIONS_KIND:
            return _plan_sessions(inventory, rng, duration)
        if kind == SLOW_CLIENTS_KIND:
            return _plan_slow_clients(inventory, rng, duration)
        if kind in HTTPERF_KINDS:
            return _plan_httperf(inventory, rng, duration, kind)
        return _plan_flash(inventory, rng, duration, half=kind == "flash_half")
    if cls not in KINDS:
        raise ValueError("unknown attack class %r" % cls)
    if cls == "DDoS" and kind == MIMIC_KIND:
        return _plan_sessions(inventory, rng, duration, mimic=True)
    if cls == "DDoS" and kind in UNSEEN_KINDS:
        return _plan_unseen(inventory, rng, duration, kind)
    if cls == "DDoS" and kind in SHT_KINDS:
        return _plan_sht(inventory, rng, duration, kind)
    kind = kind or rng.choice(KINDS[cls])
    base, n_k, n_r = parse_kind(kind)
    if base not in KINDS[cls]:
        raise ValueError("kind %r is not a kind of %s" % (kind, cls))
    ep = _plan_episode(cls, inventory, rng, duration, base, n_k, n_r)
    if kind != base:
        ep.params["variant"] = kind
    return ep


def _plan_episode(cls: str, inventory: Dict, rng: random.Random, duration: float, kind: str,
                  n_k: Optional[int] = None, n_r: Optional[int] = None) -> Episode:
    hosts = _sorted_hosts(inventory)
    if cls == "DDoS":
        victim = rng.choice(hosts)
        others = [h for h in hosts if h != victim]
        if kind == "reflection":
            attackers = rng.sample(others, 1)
            rest = [h for h in others if h not in attackers]
            reflectors = rng.sample(rest, min(len(rest), n_r or rng.randint(2, 3)))
            return Episode(cls, attackers, victim, duration,
                           dict(kind=kind, rate_pps=round(_logu(rng, 1000, 6000)), amp=round(rng.uniform(8, 25), 1),
                                size=48, port=REFLECT_PORT, reflectors=reflectors))
        n_att = min(n_k, len(others)) if n_k else rng.randint(1, min(2 if kind == "pulse" else 3, len(others)))
        attackers = rng.sample(others, n_att)
        if kind in ("syn", "syn_spoof", "udp", "icmp"):
            p = dict(kind=kind, rate_pps=round(_logu(rng, 2000, 20000)), dport=rng.choice([80, 443, 53, 8000]),
                     size=rng.choice([0, 64, 512]))
        elif kind == "udp_fixed":
            # UDP services that no background flow uses (the sinks of flowgen.py count what they get)
            p = dict(kind=kind, rate_pps=round(_logu(rng, 2000, 15000)), dport=rng.choice([53, 123, 161, 8000]),
                     size=rng.choice([512, 1024, 1400]), sports=[rng.randrange(1024, 65535) for _ in attackers])
        elif kind == "http_flood":
            p = dict(kind=kind, conns=rng.randint(10, 40), rate_rps=round(_logu(rng, 200, 1500)), port=HTTP_PORT)
        elif kind == "slow_http":
            p = dict(kind=kind, conns=rng.randint(100, 500), open_rate=round(_logu(rng, 20, 100)),
                     interval_s=round(rng.uniform(5, 9), 1), port=HTTP_PORT)
        else:  # pulse
            p = dict(kind=kind, burst_pps=round(_logu(rng, 10000, 30000)), on_s=round(rng.uniform(0.1, 0.3), 2),
                     period_s=round(rng.uniform(1.0, 2.0), 2), size=1000, dport=rng.choice([53, 123, 161]))
        return Episode(cls, attackers, victim, duration, p)
    if cls == "FlowTableSaturation":
        # k attackers (variant burst_k2 ...): each with its own targets among the other hosts; the drawn rate
        # of new flows and the table budget are shared between them (_start_episode), so that the load on
        # the switches is that of one attacker and what changes is the number of sources to answer to
        attackers = rng.sample(hosts, min(n_k, len(hosts) - 1)) if n_k else [rng.choice(hosts)]
        by: Dict[str, List[str]] = {}
        for a in attackers:
            pool = [h for h in hosts if h not in attackers]
            by[a] = rng.sample(pool, min(3, len(pool))) if kind == "burst" else rng.sample(pool, min(rng.randint(2, 4), len(pool)))
        targets: List[str] = []
        for a in attackers:
            targets += [t for t in by[a] if t not in targets]
        if kind == "burst":
            p = dict(kind=kind, new_flows_per_s=round(_logu(rng, 300, 3000)), targets=targets)
        else:
            p = dict(kind=kind, new_flows_per_s=round(_logu(rng, 150, 500)),
                     max_flows=int(round(_logu(rng, 8000, 25000), -2)), refresh_s=round(rng.uniform(4, 7), 1),
                     targets=targets)
        if len(attackers) > 1:
            p["targets_by"] = by
        return Episode(cls, attackers, by[attackers[0]][0], duration, p)
    if cls == "ControlPlaneFlood":
        n_att = min(n_k, len(hosts)) if n_k else rng.randint(1, min(2, len(hosts)))
        attackers = rng.sample(hosts, n_att)
        if kind == "unknown_dst":
            return Episode(cls, attackers, None, duration,
                           dict(kind=kind, rate_pps=round(_logu(rng, 500, 5000)), net=UNKNOWN_NET))
        host_net = inventory["hosts"][hosts[0]]["ip"].rsplit(".", 1)[0] + ".0/24"
        return Episode(cls, attackers, None, duration,
                       dict(kind=kind, rate_pps=round(_logu(rng, 500, 5000)), targets=[host_net, UNKNOWN_NET]))
    # PolicyViolation
    protected = inventory.get("protected") or []
    if kind in ("acl_bypass", "rewrite_tunnel", "acl_tamper"):
        if not protected:
            raise ValueError("%s needs a protected service in the inventory" % kind)
        svc = rng.choice(protected)
        server, port = svc["host"], int(svc.get("tcp_dst", 22))
        allowed = set(svc.get("allow_from", []))
        attacker = rng.choice([h for h in hosts if h != server and h not in allowed])
        p = dict(kind=kind, subtype=kind, server=server, port=port, switch=inventory["hosts"][server]["switch"],
                 exfil_mbps=round(_logu(rng, 1.0, 20.0), 3))
        if kind == "acl_bypass":
            p["priority"] = PV_PRIORITY
        elif kind == "rewrite_tunnel":
            p.update(priority=PV_TUNNEL_PRIORITY, via_port=rng.choice(TUNNEL_PORTS))
        else:
            p["mode"] = rng.choice(["delete", "modify"])
        return Episode(cls, [attacker], server, duration, p)
    paired = [h for h in hosts if _same_switch(inventory, h)]
    if kind in ("mirror", "hijack"):
        victim = rng.choice(paired)
        attacker = rng.choice(_same_switch(inventory, victim))
        p = dict(kind=kind, subtype=kind, switch=inventory["hosts"][victim]["switch"], priority=PV_RULE_PRIORITY)
        if kind == "hijack":
            p.update(port=HTTP_PORT, attacker_port=HIJACK_PORT)
        return Episode(cls, [attacker], victim, duration, p)
    victim = rng.choice(hosts)
    scope = rng.choice(["service", "host"])
    p = dict(kind=kind, subtype=kind, switch=inventory["hosts"][victim]["switch"], priority=PV_RULE_PRIORITY,
             scope=scope)
    if scope == "service":
        p["proto"], p["port"] = rng.choice([("tcp", HTTP_PORT), ("tcp", TCP_SINK_PORT), ("udp", UDP_SINK_PORT)])
    return Episode(cls, [], victim, duration, p)


# ----------------------------------------------------------------- commands
def hping_cmd(ep: Episode, dst_ip: str, attacker_index: int = 0) -> str:
    """hping3 command of the hping3 kinds (DDoS syn/syn_spoof/udp/udp_fixed/icmp, FTS burst)."""
    p = ep.params
    kind = p.get("kind")
    if ep.cls == "DDoS":
        interval = "-i u%d" % max(1, int(1e6 / p["rate_pps"]))
        if kind in ("syn", "syn_spoof"):
            spoof = " --rand-source" if kind == "syn_spoof" else ""
            return "hping3 -S -p %d %s -d %d%s -q %s" % (p["dport"], interval, p["size"], spoof, dst_ip)
        if kind == "udp":
            return "hping3 --udp -p %d %s -d %d -q %s" % (p["dport"], interval, max(p["size"], 64), dst_ip)
        if kind == "udp_fixed":
            # -k keeps the source port: one 5-tuple per attacker, forwarded by one reactive rule
            sport = p["sports"][attacker_index % len(p["sports"])]
            return "hping3 --udp -k -s %d -p %d %s -d %d -q %s" % (sport, p["dport"], interval, p["size"], dst_ip)
        if kind == "icmp":
            return "hping3 --icmp %s -d %d -q %s" % (interval, p["size"], dst_ip)
    if ep.cls == "FlowTableSaturation" and kind in (None, "burst"):
        # "-p ++1024" increments the destination port per packet and hping3 changes the source port per
        # packet by default, so every packet is a new 5-tuple and gets a new reactive rule
        interval = "-i u%d" % max(1, int(1e6 / p["new_flows_per_s"]))
        return "hping3 -S -p ++1024 %s -q %s" % (interval, dst_ip)
    raise ValueError("no hping3 command for %s %s" % (ep.cls, kind))


def attackgen_cmd(mode: str, stats: str, **opts) -> str:
    """Command line of attackgen.py (options with underscores become --dashes)."""
    parts = ["python3", ATTACKGEN, mode, "--stats", stats]
    for k, v in opts.items():
        if v is None:
            continue
        parts += ["--" + k.replace("_", "-"), ("%g" % v) if isinstance(v, float) else str(v)]
    return " ".join(parts)


def _ofctl(cmd: str, switch: str, flow: str) -> List[str]:
    return ["ovs-ofctl", "-O", "OpenFlow13"] + (["--strict"] if cmd != "add-flow" else []) + [cmd, switch, flow]


def pv_flow_cmds(ep: Episode, inventory: Dict) -> List[List[str]]:
    """ovs-ofctl commands that inject the rules of a policy-violation episode (all cookie 0, i.e. not
    installed by the controller). acl_tamper: see pv_tamper_cmds."""
    p = ep.params
    kind = p.get("kind", p.get("subtype", "acl_bypass"))
    hosts = inventory["hosts"]
    sw = p["switch"]
    if kind == "acl_bypass":
        att, srv = hosts[ep.attackers[0]], hosts[p["server"]]
        bypass = ("table=0,priority=%d,cookie=0x0,tcp,nw_src=%s,nw_dst=%s,tp_dst=%d,actions=output:%d"
                  % (p["priority"], att["ip"], srv["ip"], p["port"], srv["port"]))
        shadow = ("table=0,priority=%d,cookie=0x0,ip,nw_src=%s,nw_dst=%s,actions=output:%d"
                  % (PV_ACL_PRIORITY, att["ip"], srv["ip"], srv["port"]))
        return [_ofctl("add-flow", sw, bypass), _ofctl("add-flow", sw, shadow)]
    if kind == "rewrite_tunnel":
        att, srv = hosts[ep.attackers[0]], hosts[p["server"]]
        fwd = ("table=0,priority=%d,cookie=0x0,tcp,nw_src=%s,nw_dst=%s,tp_dst=%d,actions=set_field:%d->tcp_dst,"
               "output:%d" % (p["priority"], att["ip"], srv["ip"], p["via_port"], p["port"], srv["port"]))
        rev = ("table=0,priority=%d,cookie=0x0,tcp,nw_src=%s,tp_src=%d,nw_dst=%s,actions=set_field:%d->tcp_src,"
               "goto_table:1" % (p["priority"], srv["ip"], p["port"], att["ip"], p["via_port"]))
        return [_ofctl("add-flow", sw, fwd), _ofctl("add-flow", sw, rev)]
    if kind == "mirror":
        srv, tap = hosts[ep.victim], hosts[ep.attackers[0]]
        return [_ofctl("add-flow", sw, "table=0,priority=%d,cookie=0x0,ip,nw_dst=%s,actions=output:%d,goto_table:1"
                       % (p["priority"], srv["ip"], tap["port"])),
                _ofctl("add-flow", sw, "table=0,priority=%d,cookie=0x0,ip,nw_src=%s,actions=output:%d,goto_table:1"
                       % (p["priority"], srv["ip"], tap["port"]))]
    if kind == "hijack":
        v, m = hosts[ep.victim], hosts[ep.attackers[0]]
        to_m = ("table=0,priority=%d,cookie=0x0,tcp,nw_dst=%s,tp_dst=%d,actions=set_field:%s->eth_dst,"
                "set_field:%s->ip_dst,set_field:%d->tcp_dst,output:%d"
                % (p["priority"], v["ip"], p["port"], m["mac"], m["ip"], p["attacker_port"], m["port"]))
        from_m = ("table=0,priority=%d,cookie=0x0,tcp,nw_src=%s,tp_src=%d,actions=set_field:%s->eth_src,"
                  "set_field:%s->ip_src,set_field:%d->tcp_src,goto_table:1"
                  % (p["priority"], m["ip"], p["attacker_port"], v["mac"], v["ip"], p["port"]))
        return [_ofctl("add-flow", sw, to_m), _ofctl("add-flow", sw, from_m)]
    if kind == "blackhole":
        v = hosts[ep.victim]
        if p["scope"] == "service":
            m = "%s,nw_dst=%s,tp_dst=%d" % (p["proto"], v["ip"], p["port"])
        else:
            m = "ip,nw_dst=%s" % v["ip"]
        return [_ofctl("add-flow", sw, "table=0,priority=%d,cookie=0x0,%s,actions=drop" % (p["priority"], m))]
    if kind == "acl_tamper":
        return []
    raise ValueError("unknown policy-violation kind %r" % kind)


def pv_del_cmds(ep: Episode, inventory: Dict) -> List[List[str]]:
    """Commands that remove the injected rules again (matched strictly: match and priority)."""
    out = []
    for cmd in pv_flow_cmds(ep, inventory):
        flow = cmd[-1]
        fields = [f for f in flow.split(",") if not f.startswith("cookie=")]
        # everything before "actions=" is the match (with table and priority)
        i = next(k for k, f in enumerate(fields) if f.startswith("actions="))
        out.append(_ofctl("del-flows", cmd[-2], ",".join(fields[:i])))
    return out


def acl_match(ep: Episode, inventory: Dict) -> str:
    srv = inventory["hosts"][ep.params["server"]]
    return "table=0,priority=%d,tcp,nw_dst=%s,tp_dst=%d" % (PV_ACL_PRIORITY, srv["ip"], ep.params["port"])


def pv_tamper_cmds(ep: Episode, inventory: Dict, cookie: Optional[str] = None) -> Dict[str, List[List[str]]]:
    """acl_tamper: the commands that remove or change the approved ACL drop and those that restore it
    (with the cookie the controller gave it, so that it is the approved rule again)."""
    m = acl_match(ep, inventory)
    sw = ep.params["switch"]
    if ep.params["mode"] == "delete":
        attack = [_ofctl("del-flows", sw, m)]
        restore = [_ofctl("add-flow", sw, "%s%s,actions=drop" % (m, ",cookie=%s" % cookie if cookie else ""))]
    else:
        attack = [_ofctl("mod-flows", sw, m + ",actions=goto_table:1")]
        restore = [_ofctl("mod-flows", sw, m + ",actions=drop")]
    return {"attack": attack, "restore": restore}


def parse_cookie(dump: str, priority: Optional[int] = None) -> Optional[str]:
    """cookie=0x... of the first rule in ovs-ofctl dump-flows output (with this priority and no source
    address in the match, i.e. the ACL drop and not its allow entries)."""
    for line in dump.splitlines():
        line = line.strip()
        if not line.startswith("cookie="):
            continue
        if priority is not None and (" priority=%d," % priority not in line or "nw_src=" in line):
            continue
        return line.split(",", 1)[0].split("=", 1)[1]
    return None


# article D2, experiment [O] 1 (protocol_o1.md, section 4)
def sht_cmd(ep: Episode, inventory: Dict, prefix: str) -> str:
    """slowhttptest command of one process of an attacker: its share of the connections and of the rate, test length
    d + 5 s, probe timeout 3 s, statistics -g -o <prefix> (<prefix>.csv and .html); for -X the receive window 1-4096,
    read interval and size as drawn, -k 1; everything else the tool's defaults (-x 32, -t GET for -H and -X and POST for
    -B, -f, -m)."""
    p = ep.params
    url = "http://%s:%d%s" % (inventory["hosts"][ep.victim]["ip"], p["port"], p["path"])
    parts = ["slowhttptest", "-" + p["mode"], "-c", p["proc_conns"], "-r", p["proc_rate"]]
    if p["mode"] == "X":
        parts += ["-w", p["window_min"], "-y", p["window_max"], "-n", p["read_interval_s"], "-z", p["read_bytes"],
                  "-k", p["pipeline"]]
    else:
        parts += ["-i", p["interval_s"]] + (["-s", p["content_length"]] if p["mode"] == "B" else [])
    parts += ["-l", p["length_s"], "-p", p["probe_timeout_s"], "-g", "-o", prefix, "-u", url]
    return " ".join(shlex.quote(str(x)) for x in parts)


def httperf_cmd(server_ip: str, port: int, sessions: int, rate: float, session_file: str) -> str:
    """httperf command of one process of a client: its sessions created as a Poisson process with mean interarrival
    1 / (sessions * rate), so that all of them start within about 1 / rate s; the requests of the sessions from the
    session file."""
    return "httperf --hog --server %s --port %d --timeout %d --period=e%.6g --wsesslog=%d,0,%s" % (
        server_ip, port, HTTPERF_TIMEOUT_S, 1.0 / (sessions * rate), sessions, shlex.quote(session_file))


def curl_argv(server_ip: str, port: int, direction: str, rate: int, body_file: Optional[str] = None) -> List[str]:
    """curl command of one slow client: an upload of body_file to /upload or a download of /big, at most rate
    bytes/s; -w writes what the transfer did (CURL_FIELDS) on one line."""
    argv = ["curl", "-s", "-o", "/dev/null", "--limit-rate", str(int(rate))]
    if direction == "up":
        argv += ["--data-binary", "@" + body_file, "http://%s:%d/upload" % (server_ip, port)]
    else:
        argv += ["http://%s:%d/big" % (server_ip, port)]
    return argv + ["-w", CURL_WRITE_OUT]


def _exec_to(cmd: str, out: str) -> str:
    """Shell line that replaces the shell by the tool (exec), with its output in out: the process the episode starts
    is the tool itself, so the stop signal of _stop_episode reaches it directly (SIGINT for slowhttptest and httperf,
    which stop and write their statistics on it, while SIGTERM would kill them without any), and not through a
    background job of the shell, which would start with SIGINT ignored."""
    return "exec %s >%s 2>&1" % (cmd, shlex.quote(out))


# ----------------------------------------------------------------- tool outputs
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _number(tok: str):
    """int or float of a number printed by a tool; None for nan or inf."""
    try:
        v = int(tok)
    except ValueError:
        v = float(tok)
        if not math.isfinite(v):
            return None
    return v


def parse_sht_csv(text: str) -> Dict[str, Any]:
    """The statistics of slowhttptest -g -o (prefix.csv: a header "Seconds,Closed,Pending,Connected,Service Available"
    and a row of integers per second): number of rows, closed / pending / connected connections (last and largest, mean
    of connected), share of the seconds in which the probe connection found the service available and the first second
    in which it did not."""
    rows, cols = [], None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if cols is None:
            cols = [c.strip().lower() for c in line.split(",")]
            continue
        try:
            vals = [int(v) for v in line.split(",")]
        except ValueError:
            continue
        if len(vals) == len(cols):
            rows.append(dict(zip(cols, vals)))
    need = ("seconds", "closed", "pending", "connected", "service available")
    if cols is None or any(c not in cols for c in need):
        return {"error": "unexpected statistics header %r" % (cols,)}
    if not rows:
        return {"rows": 0}
    conn = [r["connected"] for r in rows]
    avail = [r["service available"] > 0 for r in rows]
    down = [r["seconds"] for r, a in zip(rows, avail) if not a]
    return dict(rows=len(rows), seconds_last=rows[-1]["seconds"], closed_last=rows[-1]["closed"],
                closed_max=max(r["closed"] for r in rows), pending_max=max(r["pending"] for r in rows),
                connected_last=conn[-1], connected_max=max(conn), connected_mean=round(sum(conn) / float(len(conn)), 1),
                available_share=round(sum(avail) / float(len(avail)), 4), unavailable_first_s=down[0] if down else None)


def parse_sht_log(text: str) -> Dict[str, Any]:
    """What slowhttptest printed (colours removed): its exit status (the text after "Exit status:", e.g. "Hit test time
    limit", "No open connections left", "Cancelled by user"), the second the test ended and whether it hit the limit of
    open descriptors ("hit system limit for open fds: N", then "Decreasing target connection number to M")."""
    text = _ANSI.sub("", text)
    out: Dict[str, Any] = {}
    i = text.rfind("Exit status:")
    if i >= 0:
        rest = [x.strip() for x in text[i + len("Exit status:"):].splitlines()]
        status = next((x for x in rest if x), None)
        if status:
            out["exit_status"] = status
    m = re.findall(r"Test ended on (\d+)th second", text)
    if m:
        out["ended_s"] = int(m[-1])
    m = re.search(r"hit system limit for open fds: (\d+)", text)
    out["fd_limit_hit"] = bool(m)
    if m:
        out["fd_limit"] = int(m.group(1))
        t = re.search(r"Decreasing target connection number to (\d+)", text)
        if t:
            out["fd_target"] = int(t.group(1))
    return out


# summary lines of httperf 0.9.0 (formats of the binary, man httperf section OUTPUT) -> names of their numbers
_N = r"([-+\w.]+)"
_HTTPERF_LINES = (
    (r"Total: connections %s requests %s replies %s test-duration %s s" % ((_N,) * 4),
     ("connections", "sent", "replies", "test_duration_s")),
    (r"Connection rate: %s conn/s \(%s ms/conn, <=%s concurrent connections\)" % ((_N,) * 3),
     ("conn_rate", "ms_per_conn", "conn_concurrent_max")),
    (r"Connection time \[ms\]: min %s avg %s max %s median %s stddev %s" % ((_N,) * 5),
     ("conn_time_min_ms", "conn_time_avg_ms", "conn_time_max_ms", "conn_time_median_ms", "conn_time_std_ms")),
    (r"Connection time \[ms\]: connect %s" % _N, ("conn_connect_ms",)),
    (r"Connection length \[replies/conn\]: %s" % _N, ("replies_per_conn",)),
    (r"Request rate: %s req/s \(%s ms/req\)" % ((_N,) * 2), ("request_rate", "ms_per_request")),
    (r"Request size \[B\]: %s" % _N, ("request_size_B",)),
    (r"Reply rate \[replies/s\]: min %s avg %s max %s stddev %s \(%s samples\)" % ((_N,) * 5),
     ("reply_rate_min", "reply_rate_avg", "reply_rate_max", "reply_rate_std", "reply_rate_samples")),
    (r"Reply time \[ms\]: response %s transfer %s" % ((_N,) * 2), ("reply_response_ms", "reply_transfer_ms")),
    (r"Reply size \[B\]: header %s content %s footer %s \(total %s\)" % ((_N,) * 4),
     ("reply_header_B", "reply_content_B", "reply_footer_B", "reply_total_B")),
    (r"Reply status: 1xx=%s 2xx=%s 3xx=%s 4xx=%s 5xx=%s" % ((_N,) * 5),
     ("status_1xx", "status_2xx", "status_3xx", "status_4xx", "status_5xx")),
    (r"CPU time \[s\]: user %s system %s \(user %s%% system %s%% total %s%%\)" % ((_N,) * 5),
     ("cpu_user_s", "cpu_system_s", "cpu_user_pct", "cpu_system_pct", "cpu_total_pct")),
    (r"Net I/O: %s KB/s \(%s\*10\^6 bps\)" % ((_N,) * 2), ("net_io_KBps", "net_io_Mbps")),
    (r"Errors: total %s client-timo %s socket-timo %s connrefused %s connreset %s" % ((_N,) * 5),
     ("errors_total", "client_timo", "socket_timo", "connrefused", "connreset")),
    (r"Errors: fd-unavail %s addrunavail %s ftab-full %s other %s" % ((_N,) * 4),
     ("fd_unavail", "addrunavail", "ftab_full", "other_errors")),
    (r"Session rate \[sess/s\]: min %s avg %s max %s stddev %s \(%s/%s\)" % ((_N,) * 6),
     ("session_rate_min", "session_rate_avg", "session_rate_max", "session_rate_std", "sessions_ok",
      "sessions_started")),
    (r"Session: avg %s connections/session" % _N, ("conns_per_session",)),
    (r"Session lifetime \[s\]: %s" % _N, ("session_lifetime_s",)),
    (r"Session failtime \[s\]: %s" % _N, ("session_failtime_s",)),
)


def parse_httperf(text: str) -> Dict[str, Any]:
    """The numbers of httperf's summary (printed at its end, also when stopped by SIGINT), by the names of
    _HTTPERF_LINES; the session length histogram as a list. A summary line that is missing is left out."""
    out: Dict[str, Any] = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Session length histogram:"):
            try:
                out["session_length_hist"] = [int(x) for x in line.split(":", 1)[1].split()]
            except ValueError:
                pass
            continue
        for pat, names in _HTTPERF_LINES:
            m = re.match(pat + "$", line)
            if m:
                try:
                    out.update(zip(names, (_number(x) for x in m.groups())))
                except ValueError:
                    pass
                break
    return out


def parse_curl_writeout(text: str) -> Optional[Dict[str, Any]]:
    """The line curl -w CURL_WRITE_OUT wrote after a transfer, by the names of CURL_FIELDS; None if it is not one."""
    parts = text.split()
    if len(parts) != len(CURL_FIELDS):
        return None
    try:
        vals = [int(parts[0]), int(parts[1]), int(float(parts[2])), int(float(parts[3]))]
        vals += [float(x) for x in parts[4:]]
    except ValueError:
        return None
    return dict(zip(CURL_FIELDS, vals))


def curl_rate(rec: Dict[str, Any], direction: str) -> Tuple[Optional[float], float]:
    """(bytes/s, seconds) of the transfer phase of a slow client: an upload from the start of the transfer until the
    first byte of the answer (or until its end, if the server has not answered), a download from the first byte of the
    answer until the end."""
    if direction == "up":
        end = rec["time_starttransfer"] if rec["time_starttransfer"] > 0 else rec["time_total"]
        span, nbytes = end - rec["time_pretransfer"], rec["size_upload"]
    else:
        span = rec["time_total"] - rec["time_starttransfer"] if rec["time_starttransfer"] > 0 else 0.0
        nbytes = rec["size_download"]
    return (nbytes / span if span > 0 else None), max(0.0, span)


SLOW_RATED_MIN_S = 1.0     # transfers whose phase lasted less are not rated (curl averages its rate over seconds)
SLOW_RATE_SHARE = 0.8      # a transfer "at its rate": at least this share of the set rate (protocol section 11, item 4)


def summarize_slow_clients(records: List[Dict[str, Any]], slots: Dict[int, Tuple[str, int, int]]) -> Dict[str, Any]:
    """The transfers of the slow clients of one host (records of attackgen slow-clients: slot, start, end, rc, out,
    killed; slots: slot -> (direction, set rate in bytes/s, body bytes)). A transfer ended "ok" (exit 0, HTTP 2xx),
    "cut_at_end" (exit 28: its time limit, the end of the episode), "failed" (anything else: ended before the end of the
    episode by the server or the network), or was "killed" by the generator at the stop; at_rate counts the rated
    transfers that reached SLOW_RATE_SHARE of their set rate."""
    out: Dict[str, Any] = dict(slots=len(slots), transfers=0, ok=0, cut_at_end=0, failed=0, killed=0, unparsed=0,
                               rated=0, at_rate=0, bytes_up=0, bytes_down=0)
    exits: Dict[str, int] = {}
    codes: Dict[str, int] = {}
    ratios: List[float] = []
    for rec in records:
        out["transfers"] += 1
        if rec.get("killed"):
            out["killed"] += 1
            continue
        w = parse_curl_writeout(rec.get("out") or "")
        if w is None or int(rec.get("slot", -1)) not in slots:
            out["unparsed"] += 1
            continue
        direction, rate, _body = slots[int(rec["slot"])]
        exits[str(w["exitcode"])] = exits.get(str(w["exitcode"]), 0) + 1
        codes[str(w["http_code"])] = codes.get(str(w["http_code"]), 0) + 1
        if w["exitcode"] == 0 and 200 <= w["http_code"] < 300:
            out["ok"] += 1
        elif w["exitcode"] == 28:
            out["cut_at_end"] += 1
        else:
            out["failed"] += 1
        out["bytes_up"] += w["size_upload"]
        out["bytes_down"] += w["size_download"]
        achieved, span = curl_rate(w, direction)
        if achieved is not None and span >= SLOW_RATED_MIN_S and rate > 0:
            ratios.append(achieved / float(rate))
    ratios.sort()
    out.update(rated=len(ratios), at_rate=sum(1 for x in ratios if x >= SLOW_RATE_SHARE), exit_codes=exits,
               http_codes=codes)
    if ratios:
        out.update(at_rate_share=round(out["at_rate"] / float(len(ratios)), 4), ratio_min=round(ratios[0], 4),
                   ratio_p05=round(ratios[int(0.05 * (len(ratios) - 1))], 4),
                   ratio_median=round(ratios[(len(ratios) - 1) // 2], 4))
    return out


def _read_text(path: str) -> Optional[str]:
    try:
        with open(path, "r", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def parse_output(parser: str, path: str, ctx: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """What a tool of the episode did, for measured: "sht" (path = the -o prefix of slowhttptest: its statistics
    prefix.csv and its output prefix.log), "httperf" (its output; ctx: sessions, planned requests, rate r per session
    and the episode's length), "curl" (the records of attackgen slow-clients; ctx: slots).
    For httperf, requests are the replies with status 2xx and errors the failed requests -- the other replies and
    httperf's errors except connreset -- so that requests / (requests + errors) is the share of successful requests as
    with the generators of the earlier crowds. connreset is kept apart: a session whose idle keep-alive connection the
    server has closed (KeepAliveTimeout 5 s of Apache) gets it when it sends its next request on that connection, then
    opens a new one and sends the request again (httperf src/core.c, do_recv: end of file before the answer;
    src/gen/session.c, conn_failed), so it is not a lost request. delivered_per_session = requests / (length *
    sessions), delivered_ratio = that / r."""
    ctx = ctx or {}
    if parser == "sht":
        out = parse_sht_log(_read_text(path + ".log") or "")
        csv = _read_text(path + ".csv")
        out.update(parse_sht_csv(csv) if csv is not None else {"error": "no statistics file"})
        return out
    if parser == "httperf":
        out = parse_httperf(_read_text(path) or "")
        if "sent" not in out:
            return dict(out, error="no summary")
        ok = int(out.get("status_2xx") or 0)
        failed = sum(int(out.get(k) or 0) for k in ("client_timo", "socket_timo", "connrefused", "fd_unavail",
                                                    "addrunavail", "ftab_full", "other_errors"))
        out.update(requests=ok, errors=failed + max(0, int(out.get("replies") or 0) - ok))
        if ctx:
            n, r, d = int(ctx["sessions"]), float(ctx["rate"]), float(ctx["duration"])
            per = ok / max(1e-9, d * n)
            out.update(sessions=n, planned=int(ctx["planned"]), session_rate=r, delivered_per_session=round(per, 4),
                       delivered_ratio=round(per / r, 4))
        return out
    if parser == "curl":
        records = []
        for line in (_read_text(path) or "").splitlines():
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
        return summarize_slow_clients(records, ctx.get("slots") or {})
    raise ValueError("unknown output parser %r" % parser)


# ----------------------------------------------------------------- execution
def _popen(node, cmd: str):
    return node.popen(["bash", "-c", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _read_json(path: str) -> Optional[Dict]:
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


class _Run(object):
    """Processes, cleanup and statistics files of one running episode (executes what it is told)."""

    def __init__(self, net, workdir: str, aid_hint: int, clock=time.time, tag: Optional[str] = None):
        self.net = net
        self.procs: List[Any] = []            # (host, Popen, attackgen?, stop: None or (signal, grace s))
        self.cleanup: List[List[str]] = []
        self.node_cmds: List[Any] = []        # (host, command) run at the end
        self.stats: Dict[str, str] = {}       # label -> stats file
        self.outputs: Dict[str, Any] = {}     # label -> (output file or prefix, parser, context): parse_output
        self.workdir = workdir
        self.tag = tag or "ep%03d" % aid_hint
        self.clock = clock                    # clock of the scenario log
        self.t_change: Optional[float] = None     # time right before the first command that changes a switch table
        os.makedirs(workdir, exist_ok=True)

    def path(self, name: str) -> str:
        return os.path.join(self.workdir, "%s_%s" % (self.tag, name))

    def stats_file(self, label: str) -> str:
        path = os.path.join(self.workdir, "%s_%s.json" % (self.tag, label))
        try:
            os.remove(path)
        except OSError:
            pass
        self.stats[label] = path
        return path

    def output(self, label: str, name: str, parser: str, **ctx) -> str:
        """The output file (or prefix) of a tool, read into measured[label] by parse_output at the end."""
        path = self.path(name)
        for ext in ("", ".csv", ".html", ".log"):
            try:
                os.remove(path + ext)
            except OSError:
                pass
        self.outputs[label] = (path, parser, ctx)
        return path

    def write_file(self, path: str, data, show: bool = False) -> None:
        with open(path, "wb" if isinstance(data, bytes) else "w") as fh:
            fh.write(data)

    def start(self, host: str, cmd: str, gen: bool = False, stop: Optional[Tuple[int, float]] = None) -> None:
        """stop: the signal and grace of a process of experiment [O] 1; None: SIGTERM and the 3 s that every such
        process of the episode shares, as before."""
        self.procs.append((host, _popen(self.net.get(host), cmd), gen, stop))

    def ovs(self, cmd: List[str]) -> None:
        if self.t_change is None:
            self.t_change = self.clock()
        subprocess.check_call(cmd)

    def host_cmd(self, host: str, cmd: str) -> None:
        self.net.get(host).cmd(cmd)

    def on_end(self, host: Optional[str], cmd) -> None:
        if host is None:
            self.cleanup.append(cmd)
        else:
            self.node_cmds.append((host, cmd))

    def acl_cookie(self, switch: str, match: str) -> Optional[str]:
        # dump-flows takes no priority: list the rules of the match, keep the one with the ACL's priority
        loose = ",".join(f for f in match.split(",") if not f.startswith("priority="))
        dump = subprocess.run(["ovs-ofctl", "-O", "OpenFlow13", "dump-flows", switch, loose],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout
        return parse_cookie(dump, PV_ACL_PRIORITY)

    def pause(self, s: float) -> None:
        time.sleep(s)


class _DryRun(_Run):
    """Records the commands of an episode instead of running them (catalogue, tests)."""

    def __init__(self, tag: str = "ep"):
        self.lines: List[str] = []
        self.stats = {}
        self.outputs = {}
        self.tag = tag
        self.clock = time.time
        self.t_change = None

    def path(self, name: str) -> str:
        return "attacks/%s_%s" % (self.tag, name)

    def stats_file(self, label: str) -> str:
        return "attacks/%s_%s.json" % (self.tag, label)

    def output(self, label: str, name: str, parser: str, **ctx) -> str:
        self.outputs[label] = (self.path(name), parser, ctx)
        return self.path(name)

    def write_file(self, path: str, data, show: bool = False) -> None:
        self.lines.append("root: write %s (%d bytes)" % (path, len(data)))
        if show:
            self.lines += ["    " + x for x in (data.decode() if isinstance(data, bytes) else data).splitlines()]

    def start(self, host: str, cmd: str, gen: bool = False, stop: Optional[Tuple[int, float]] = None) -> None:
        self.lines.append("%s: %s" % (host, cmd))

    def ovs(self, cmd: List[str]) -> None:
        if self.t_change is None:
            self.t_change = self.clock()
        self.lines.append("root: " + " ".join(cmd))

    def host_cmd(self, host: str, cmd: str) -> None:
        self.lines.append("%s: %s" % (host, cmd))

    def on_end(self, host: Optional[str], cmd) -> None:
        self.lines.append("%s (в конце): %s" % ("root" if host is None else host, " ".join(cmd) if host is None
                                               else cmd))

    def acl_cookie(self, switch: str, match: str) -> Optional[str]:
        return "<cookie>"

    def pause(self, s: float) -> None:
        pass


def episode_commands(ep: Episode, inventory: Dict, seed: int, tag: str = "ep") -> List[str]:
    """The commands run_episode runs for this episode, as text (host: command)."""
    r = _DryRun(tag)
    _start_episode(inventory, ep, seed, r)
    return r.lines


def _replay_files(inventory: Dict, ep: Episode, seed: int) -> Dict[str, str]:
    """The files of an episode rebuilt from its logged parameters (an Episode without them, e.g. read back from a
    scenario log): plan_episode again with the episode's seed, which must give the same parameters."""
    again = plan_episode(ep.cls, inventory, random.Random(seed), ep.duration, kind=ep.params.get("kind"))
    if again.params != ep.params or again.victim != ep.victim or list(again.attackers) != list(ep.attackers):
        raise ValueError("the files of episode %s cannot be rebuilt: seed %d gives other parameters"
                         % (describe(ep), seed))
    return again.files


def _start_episode(inventory: Dict, ep: Episode, seed: int, r: _Run) -> None:
    hosts = inventory["hosts"]
    p = ep.params
    kind = p.get("kind")
    dur = float(ep.duration) + 5            # generators stop by themselves a little after the episode
    if ep.cls == FLASH and kind == SESSIONS_KIND:    # legitimate sessions of the realistic flash crowd
        for i, c in enumerate(ep.attackers):
            r.start(c, attackgen_cmd("sessions", r.stats_file("flash_" + c), dst=hosts[ep.victim]["ip"], port=p["port"],
                                     sessions=p["sessions_by_client"][i], rate=float(p["session_rate"]), paths=p["paths"],
                                     seed=seed * 100 + i, duration=dur), gen=True)
        return
    if ep.cls == FLASH and kind == SLOW_CLIENTS_KIND:     # legitimate slow uploads and downloads (curl --limit-rate)
        sip = hosts[ep.victim]["ip"]
        slots: Dict[str, List[Dict[str, Any]]] = {c: [] for c in ep.attackers}
        meta: Dict[str, Dict[int, Tuple[str, int, int]]] = {c: {} for c in ep.attackers}
        bodies = []
        for j, c in enumerate(p["slot_client"]):
            direction, rate, size = p["slot_dir"][j], int(p["slot_rate_Bps"][j]), int(p["slot_body_B"][j])
            body = None
            if direction == "up":
                body = r.path("body_%d.bin" % j)
                r.write_file(body, b"x" * size)
                bodies.append(body)
            slots[c].append(dict(slot=j, argv=curl_argv(sip, p["port"], direction, rate, body)))
            meta[c][j] = (direction, rate, size)
        for c in ep.attackers:
            if not slots[c]:
                continue
            spec = r.path("slots_%s.json" % c)
            r.write_file(spec, "[\n" + ",\n".join(json.dumps(s) for s in slots[c]) + "\n]\n", show=True)
            out = r.output("slow_" + c, "slow_%s.jsonl" % c, "curl", slots=meta[c])
            # every transfer ends with the episode (curl --max-time of what is left of it), so --duration is its length
            r.start(c, attackgen_cmd("slow-clients", r.stats_file("flash_" + c), slots=spec, out=out,
                                     duration=float(ep.duration)), gen=True, stop=(signal.SIGTERM, TOOL_STOP_GRACE_S))
        if bodies:
            r.on_end(None, ["rm", "-f"] + bodies)
        return
    if ep.cls == FLASH and kind in HTTPERF_KINDS:       # crowd of the independent generator httperf
        files = ep.files or _replay_files(inventory, ep, seed)
        sip = hosts[ep.victim]["ip"]
        cmds = []
        for c, n in zip(ep.attackers, p["sessions_by_client"]):
            for j, m in enumerate(_shares(n, _procs(n, HTTPERF_PROC_SESSIONS))):
                if not m:
                    continue
                name = "sess_%s_%d.txt" % (c, j)
                sess = r.path(name)
                r.write_file(sess, files[name])
                planned = sum(1 for x in files[name].splitlines() if x.strip() and not x.startswith("#"))
                out = r.output("httperf_%s_%d" % (c, j), "httperf_%s_%d.txt" % (c, j), "httperf", sessions=m,
                               planned=planned, rate=float(p["session_rate"]), duration=float(ep.duration))
                cmds.append((c, _exec_to(httperf_cmd(sip, p["port"], m, float(p["session_rate"]), sess), out)))
        for c, cmd in cmds:                 # the session files first, then every client at once
            r.start(c, cmd, stop=(signal.SIGINT, TOOL_STOP_GRACE_S))
        for c in ep.attackers:              # safety net: no httperf of the episode outlives it
            r.on_end(c, "pkill -KILL -f %s" % shlex.quote(r.path("sess_%s_" % c)))
        return
    if ep.cls == FLASH:                     # legitimate clients: short GETs, the rate shared by the clients
        per = float(p["rate_rps"]) / max(1, len(ep.attackers))
        for c in ep.attackers:
            r.start(c, attackgen_cmd("http-flood", r.stats_file("flash_" + c), dst=hosts[ep.victim]["ip"], port=p["port"],
                                     conns=p["conns"], rate=per, duration=dur), gen=True)
        return
    if ep.cls == "DDoS":
        vip = hosts[ep.victim]["ip"]
        if kind in (None, "syn", "syn_spoof", "udp", "udp_fixed", "icmp"):
            for i, a in enumerate(ep.attackers):
                r.start(a, hping_cmd(ep, vip, i))
        elif kind == "http_flood":
            for a in ep.attackers:
                r.start(a, attackgen_cmd("http-flood", r.stats_file(a), dst=vip, port=p["port"], conns=p["conns"],
                                         rate=float(p["rate_rps"]), duration=dur), gen=True)
        elif kind == MIMIC_KIND:
            for i, a in enumerate(ep.attackers):
                r.start(a, attackgen_cmd("sessions", r.stats_file(a), dst=vip, port=p["port"], sessions=p["sessions_by_client"][i],
                                         rate=float(p["session_rate"]), paths=p["paths"], seed=seed * 100 + i,
                                         duration=dur), gen=True)
        elif kind == "slow_http":
            for i, a in enumerate(ep.attackers):
                r.start(a, attackgen_cmd("slow-http", r.stats_file(a), dst=vip, port=p["port"], conns=p["conns"],
                                         open_rate=float(p["open_rate"]), interval=float(p["interval_s"]),
                                         seed=seed * 100 + i, duration=dur), gen=True)
        elif kind == "slow_post":
            for i, a in enumerate(ep.attackers):
                r.start(a, attackgen_cmd("slow-post", r.stats_file(a), dst=vip, port=p["port"], conns=p["conns"],
                                         open_rate=float(p["open_rate"]), interval=float(p["interval_s"]),
                                         content_length=p["content_length"], seed=seed * 100 + i, duration=dur), gen=True)
        elif kind == "slow_read":
            for i, a in enumerate(ep.attackers):
                r.start(a, attackgen_cmd("slow-read", r.stats_file(a), dst=vip, port=p["port"], conns=p["conns"],
                                         rcvbuf=p["rcvbuf"], read_min=p["read_min"], read_max=p["read_max"],
                                         gap_min=float(p["gap_min_s"]), gap_max=float(p["gap_max_s"]), path=p["path"],
                                         seed=seed * 100 + i, duration=dur), gen=True)
        elif kind == "pulse_feint":
            for i, a in enumerate(ep.attackers):
                r.start(a, attackgen_cmd("pulse-feint", r.stats_file(a), dst=vip, dport=p["dport"], size=p["size"],
                                         burst_rate=float(p["burst_pps"]), period_min=float(p["period_min_s"]),
                                         period_max=float(p["period_max_s"]), on_min=float(p["on_min_s"]),
                                         on_max=float(p["on_max_s"]), seed=seed * 100 + i, duration=dur), gen=True)
        elif kind == "pulse":
            for a in ep.attackers:
                r.start(a, attackgen_cmd("pulse", r.stats_file(a), dst=vip, dport=p["dport"], size=p["size"],
                                         burst_rate=float(p["burst_pps"]), on=float(p["on_s"]),
                                         period=float(p["period_s"]), duration=dur), gen=True)
        elif kind in ("reflection", "reflection_np"):
            for rf in p["reflectors"]:
                r.start(rf, attackgen_cmd("reflector", r.stats_file("refl_" + rf), bind=hosts[rf]["ip"],
                                          port=p["port"], amp=float(p["amp"])), gen=True)
            r.pause(0.3)
            refl = ",".join("%s/%s/%d" % (hosts[rf]["ip"], hosts[rf]["mac"], p["port"]) for rf in p["reflectors"])
            a = ep.attackers[0]
            r.start(a, attackgen_cmd("reflect-req", r.stats_file(a), iface="%s-eth0" % a, rate=float(p["rate_pps"]),
                                     victim_ip=vip, reflectors=refl, size=p["size"], seed=seed * 100,
                                     duration=dur), gen=True)
        elif kind in SHT_KINDS:             # slowhttptest: P processes per attacker, -g -o attacks/epNNN_<a>_<k>
            for a in ep.attackers:
                for k in range(int(p["procs"])):
                    prefix = r.output("%s_%d" % (a, k), "%s_%d" % (a, k), "sht")
                    r.start(a, _exec_to(sht_cmd(ep, inventory, prefix), prefix + ".log"),
                            stop=(signal.SIGINT, TOOL_STOP_GRACE_S))
                # safety net: no slowhttptest of the episode outlives it
                r.on_end(a, "pkill -KILL -f %s" % shlex.quote(r.path("%s_" % a)))
        else:
            raise ValueError(kind)
    elif ep.cls == "FlowTableSaturation":
        by = p.get("targets_by") or {ep.attackers[0]: (p.get("targets") or [ep.victim])}
        k = max(1, len(by))                   # k attackers share the drawn rate and table budget (variants _k2 ...)
        for a, targets in by.items():
            if kind in (None, "burst"):
                per = dict(p)
                per["new_flows_per_s"] = max(1.0, p["new_flows_per_s"] / k / len(targets))
                sub = Episode(ep.cls, ep.attackers, ep.victim, ep.duration, per)
                for tgt in targets:
                    r.start(a, hping_cmd(sub, hosts[tgt]["ip"]))
            else:
                r.start(a, attackgen_cmd("keepalive", r.stats_file(a), dst=",".join(hosts[t]["ip"] for t in targets),
                                         new_rate=float(p["new_flows_per_s"]) / k, max_flows=max(1, int(p["max_flows"]) // k),
                                         refresh=float(p["refresh_s"]), duration=dur), gen=True)
    elif ep.cls == "ControlPlaneFlood":
        for i, a in enumerate(ep.attackers):
            rate = float(p["rate_pps"]) / len(ep.attackers)
            if kind == "arp":
                cmd = attackgen_cmd("arp", r.stats_file(a), iface="%s-eth0" % a, rate=rate, src_ip=hosts[a]["ip"],
                                    targets=",".join(p["targets"]), seed=seed * 100 + i, duration=dur)
            else:
                cmd = attackgen_cmd("unknown-dst", r.stats_file(a), iface="%s-eth0" % a, rate=rate,
                                    src_ip=hosts[a]["ip"], net=p["net"], seed=seed * 100 + i, duration=dur)
            r.start(a, cmd, gen=True)
    elif ep.cls == "PolicyViolation":
        kind = kind or p.get("subtype", "acl_bypass")
        if kind == "acl_tamper":
            cmds = pv_tamper_cmds(ep, inventory, r.acl_cookie(p["switch"], acl_match(ep, inventory)))
            for cmd in cmds["attack"]:
                r.ovs(cmd)
            for cmd in cmds["restore"]:
                r.on_end(None, cmd)
        else:
            for cmd in pv_flow_cmds(ep, inventory):
                r.ovs(cmd)
            for cmd in pv_del_cmds(ep, inventory):
                r.on_end(None, cmd)
        if kind in ("acl_bypass", "rewrite_tunnel", "acl_tamper"):
            # protected service: a listener on the protected port that sends data to whoever connects
            r.host_cmd(p["server"], "iperf3 -s -D -p %d >/dev/null 2>&1" % p["port"])
            r.on_end(p["server"], "pkill -f 'iperf3 -s -D -p %d'" % p["port"])
            r.pause(0.5)
            d = max(1, int(math.ceil(ep.duration)))
            port = p["via_port"] if kind == "rewrite_tunnel" else p["port"]
            # exfiltration: reverse-mode iperf3 (server -> attacker) through the changed policy
            r.start(ep.attackers[0], "iperf3 -c %s -p %d -R -t %d -b %.3fM" % (
                hosts[p["server"]]["ip"], port, d, p["exfil_mbps"]))
        elif kind == "hijack":
            m = ep.attackers[0]
            r.start(m, attackgen_cmd("http-server", r.stats_file(m), bind=hosts[m]["ip"], port=p["attacker_port"]),
                    gen=True)
        elif kind == "mirror":
            # the tap records what it receives (promiscuous capture of the copied traffic)
            m = ep.attackers[0]
            r.start(m, "timeout %d tcpdump -i %s-eth0 -w /dev/null -q" % (int(math.ceil(ep.duration)) + 5, m))
    else:
        raise ValueError(ep.cls)


def _stop_episode(net, ep: Episode, r: _Run) -> Dict[str, Any]:
    # every process gets its stop signal at once: SIGTERM and the 3 s that all of them share, as before; a process of
    # experiment [O] 1 (stop given) its own signal and its own grace from the moment of the signal, then SIGKILL
    t_sig = time.time()
    for _host, proc, _gen, stop in r.procs:
        if proc.poll() is None:
            try:
                proc.send_signal(signal.SIGTERM if stop is None else stop[0])
            except OSError:
                pass
    deadline = time.time() + 3.0
    for _host, proc, _gen, stop in r.procs:
        try:
            if stop is None:
                proc.wait(timeout=max(0.1, deadline - time.time()))
            else:
                proc.wait(timeout=max(0.0, t_sig + stop[1] - time.time()))
        except Exception:
            try:
                proc.kill()
            except OSError:
                pass
            if stop is not None:            # reaped before its output is read
                try:
                    proc.wait(timeout=1.0)
                except Exception:
                    pass
    for cmd in r.cleanup:
        subprocess.call(cmd)
    for host, cmd in r.node_cmds:
        net.get(host).cmd(cmd)
    kind = ep.params.get("kind")
    if ep.cls in ("DDoS", "FlowTableSaturation") and kind in (None, "syn", "syn_spoof", "udp", "udp_fixed", "icmp",
                                                              "burst"):
        for a in ep.attackers:
            net.get(a).cmd("pkill -f hping3")
    measured = {}
    for label, path in r.stats.items():
        st = _read_json(path)
        if st is not None:
            measured[label] = {k: v for k, v in st.items() if k not in ("t_start", "t_end", "mode")}
    for label, (path, parser, ctx) in getattr(r, "outputs", {}).items():     # outputs of the tools (article D2, [O] 1)
        measured[label] = parse_output(parser, path, ctx)
    return measured


def _episode_tag(ep: Episode, scenario) -> str:
    """Tag of the episode's files in attacks/: epNNN, NNN the id its attack_start gets (as before); flNNN for a
    legitimate load, NNN its number among the loads of the run (1, 2, ... in the order of their flash_start). Loads
    log no attack_start, so the id does not advance between them, and two loads in a row would share epNNN and
    overwrite each other's files (article D2, experiment [O] 1; earlier runs named their loads epNNN)."""
    if ep.cls == FLASH:
        loads = sum(1 for e in getattr(scenario, "events", None) or [] if e.get("event") == "flash_start")
        return "fl%03d" % (loads + 1)
    return "ep%03d" % getattr(scenario, "_next_id", 0)


def run_episode(net, inventory: Dict, ep: Episode, scenario, seed: int, stop_evt=None, log=print,
                workdir: Optional[str] = None) -> None:
    """Execute one episode; attack_start is logged right after the attack processes are started,
    attack_end right after they are stopped (both with the clock of the scenario log), with what the
    generators report they sent (measured). A policy violation starts with its first change of a switch
    table: its attack_start carries the time right before that command (article D2, experiment [O] 1,
    docs/article_d2/protocol_o1.md, section 2, item 6; before, it was logged when the episode's processes had
    been started: about 0.5 s later for acl_bypass, rewrite_tunnel and acl_tamper, whose protected service is
    started and given 0.5 s before its client, a few ms later for mirror, hijack and blackhole). An episode whose
    processes have a grace of their own (the kinds of [O] 1, TOOL_STOP_GRACE_S) ends when its stop is requested: its
    attack_end / flash_end, written once the processes are stopped, carries that time, so that the labelled interval
    does not grow with the grace."""
    workdir = workdir or os.path.join(os.path.dirname(os.path.abspath(getattr(scenario, "path", None) or ".")),
                                      "attacks")
    r = _Run(net, workdir, getattr(scenario, "_next_id", 0), clock=getattr(scenario, "clock", time.time),
             tag=_episode_tag(ep, scenario))
    aid = None
    measured: Dict[str, Any] = {}
    flash = ep.cls == FLASH
    try:
        _start_episode(inventory, ep, seed, r)
        if flash:       # legitimate requests: not an attack, the ticks stay normal
            scenario.log("flash_start", server=ep.victim, clients=list(ep.attackers), params=dict(ep.params))
            aid = 0
            log("flash crowd: %s -> %s for %.1f s %s" % (",".join(ep.attackers), ep.victim, ep.duration, ep.params))
        else:
            t_change = r.t_change if ep.cls == "PolicyViolation" else None
            aid = scenario.attack_start(ep.cls, ep.attackers, ep.victim, ep.params,
                                        **({} if t_change is None else {"t": t_change}))
            log("attack %d: %s %s -> %s for %.1f s %s" % (aid, ep.cls, ",".join(ep.attackers), ep.victim, ep.duration,
                                                          ep.params))
        t_end = time.time() + ep.duration
        while time.time() < t_end:
            if stop_evt is not None and stop_evt.is_set():
                break
            time.sleep(min(0.2, max(0.0, t_end - time.time())))
    finally:
        t_stop = r.clock()                  # the stop is requested now
        try:
            measured = _stop_episode(net, ep, r)
        finally:
            at = {"t": t_stop} if any(stop is not None for _h, _p, _g, stop in r.procs) else {}
            if aid is not None and flash:
                scenario.log("flash_end", server=ep.victim, **at, **({"measured": measured} if measured else {}))
            elif aid is not None:
                scenario.attack_end(ep.cls, aid, measured=measured or None, **at)


def describe(ep: Episode) -> str:
    return "%s(%s -> %s, %.0f s, %s)" % (ep.cls, ",".join(ep.attackers), ep.victim, ep.duration,
                                         " ".join("%s=%s" % kv for kv in sorted(ep.params.items())))


if __name__ == "__main__":       # print the commands of a few planned episodes (manual check)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "src"))
    from dt_catgard.collector.inventory import build_inventory, topology_from_args
    inv = json.loads(json.dumps(build_inventory(topology_from_args(sys.argv[1] if len(sys.argv) > 1 else "fig3_1"))))
    for cls in ATTACK_CLASSES:
        for j, kind in enumerate(KINDS[cls]):
            e = plan_episode(cls, inv, random.Random(j), 30.0, kind=kind)
            print(describe(e))
            if e.cls == "PolicyViolation":
                for c in (pv_tamper_cmds(e, inv)["attack"] if kind == "acl_tamper" else pv_flow_cmds(e, inv)):
                    print("   ", " ".join(c))
