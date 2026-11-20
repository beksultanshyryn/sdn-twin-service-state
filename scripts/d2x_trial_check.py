"""Checks of the technical runs of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main
repository, section 11, item 4), those that can be computed from a run directory; the pattern of
scripts/d2r_trial_check.py:52-93. Runs: 2398 (no attacks, 300 s; AP, AE, NG), 2399 (plan of d2xfresh; AP, AE, NG, B)
and 2397 (plan of d2xfresh, AP only; deviation 1, author 14.11.2026: its policy-violation kind is acl_bypass, so the
onset check by rule duration is judged on it), by default runs/stand/d2xtrial/<branch>/r<seed> (C.TECH_RUNS,
default_runs); the branch of a run is read from run_start.http_server.

Per run:
  record      check.json not FAIL, svc_check.json PASS, run_end without discard (section 5);
  background  share of successful background GETs in normal time at least 99 % (G2 of the pilot: sent at t >= 30 s and
              not in [a; b + 30 s) of any episode or legitimate load); on AP also the failed requests right after the
              100th request of a connection, when the request journal records the request's number on its connection
              (a fifth column of traffic/req_<host>.csv; otherwise "not recorded");
  harm        criterion G1 of the pilot (stand/scripts/d2pilot_eval.episode_harm) for the three modes of slowhttptest
              and slow_http: required on AP and B, recorded on AE and NG (decision 2);
  slowhttptest per episode, exactly the three checks of the protocol: the statistics of every process are written
              (attacks/epNNN_<attacker>_<k>.csv of -g -o with rows, no error in its measured entry), no process
              reported the limit of open descriptors (fd_limit_hit), the victim's agent saw at least 256 established
              connections of port 8000 (enough to occupy the 256 handlers of AP and B); whether every process reached
              its -c is written, not checked (a process often ends with the episode first);
  slow clients at least 95 % of the rated transfers at no less than 0.8 of their set rate, none ended by the server
              before the end of the episode (measured["slow_<client>"]: rated, at_rate, failed);
  crowds      each crowd that does not saturate the server (main definition: delivered rate per session below 0.8 of
              r, scripts/d2r_trial_check.py:66-68) has at least 99 % successful requests and a delivered rate per
              session in [0.8 r, 1.2 r]; the saturating crowd (flash_saturating) saturates on AP and B by the main
              definition, recorded on AE and NG; successful requests are the answers with status 2xx, httperf's
              connreset is not a failure (crowd_counts);
  policy      the time of the change of the table recorded (attack_start.t, and equal to a separate t_change when the
              record has one); for acl_bypass and rewrite_tunnel the install time of the first injected rule, from its
              OVS duration in the flow tables of the snapshots, within [t_change; t_change + 0.05 s] (the check of the
              definition of addendum 1, section 1, with t_change in place of t_plan); acl_tamper changes or removes a
              rule, so its first rule is not judged; the labels of the ticks start from t_change (first labelled tick
              end in [t_change; t_change + 0.1 s));
  collector   AP, AE, NG (svcsrv_<host>.jsonl) and B (svcext_<host>.jsonl): at least 99 % of the 0.1 s samples
              between warmup_end and run_end per host without an error and with every field; p95 of the delay of a
              sample at most 50 ms (lag_ms.p95 of the collector's summary <file>_summary.json); on B the rank correlation of feature No. 2 of the collector with the metrics of the bounded server
              on the victim's ticks of the attacks on the service at least 0.9;
  status      AP, AE, NG: svcstatus_<host>.jsonl written on every host (1 Hz), with the share of its seconds present.
Writes d2series/check_o1/trial_check.json (status of every check); exit 0 when every required check passes.

    PYTHONPATH=src python scripts/d2x_trial_check.py [RUN_DIR ...] [--out DIR]
"""
from __future__ import annotations

import argparse
import csv
import glob
import gzip
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent / "stand" / "scripts"))
import d2x_common as C  # noqa: E402

BRANCH_OF = {v: k for k, v in C.SERVER_OF.items()}
REQUIRED_HARM = ("AP", "B")
HARM_KINDS = C.SLOW_KINDS
BUSY_ALL = 256
SRV_FIELDS = ("header", "header_gt_keepalive", "busy", "done_1s", "p95_ms")
LAT_MAX_MS = 50.0
RHO_MIN = 0.9
DEF_WINDOW_S = 0.05            # addendum 1, section 1
OVS_MS = 0.001                 # millisecond clock of OVS
SCAN_BEFORE_S, SCAN_AFTER_S = 0.5, 2.0
PV_ACL_PRIORITY = 30000        # stand/mininet/attacks.PV_ACL_PRIORITY: the shadow rule of acl_bypass
DEF_KINDS = ("PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel")
_HEAD = re.compile(r'"timestamp":\s*([0-9.]+)')


def _jl(p: Path) -> list:
    if not p.exists():
        return []
    out = []
    for x in open(p, encoding="utf-8"):
        try:
            out.append(json.loads(x))
        except ValueError:
            continue
    return out


def run_meta(sd: Path) -> dict:
    ev = C.events(sd)
    start = next(e for e in ev if e["event"] == "run_start")
    t = {e["event"]: float(e["t"]) for e in ev if e["event"] in ("warmup_end", "run_end")}
    return dict(start=start, branch=BRANCH_OF.get(start.get("http_server")), t0=float(start["t"]),
                warmup_end=t.get("warmup_end"), run_end=t.get("run_end"),
                discarded=any(e["event"] in ("discard", "run_discarded") for e in ev))


# ------------------------------------------------------------------------------------------------ background
def background(sd: Path, meta: dict) -> dict:
    import d2pilot_eval as H
    t0 = meta["t0"]
    req = H.requests(str(sd), t0)
    _, att, lds = C.episodes(sd)
    m = req["t"] >= H.WARMUP_S
    for e in list(att) + list(lds):
        m &= ~((req["t"] >= e["start"] - t0) & (req["t"] < e["end"] - t0 + H.AFTER_S))
    share = float(req[m]["ok"].mean()) if m.any() else None
    out = dict(requests=int(m.sum()), success_share=share, ok=bool(share is not None and share >= 0.99))
    if meta["branch"] == "AP":
        idx = []
        for f in sorted(glob.glob(str(sd / "traffic" / "req_*.csv"))):
            for line in open(f):
                p = line.rstrip("\n").split(",")
                # flowgen --req-conn (run_start.req_conn): column 5 = connection id, column 6 = number of the request on
                # that connection (column 4 is the failure reason); the 101st request of a connection follows the 100th
                if len(p) >= 7 and p[6]:
                    idx.append((p[6], p[2] == "1"))
        out["after_100th"] = (dict(requests=sum(i == "101" for i, _ in idx),
                                   failed=sum(i == "101" and not ok for i, ok in idx)) if idx else "not recorded")
    return out


# ------------------------------------------------------------------------------------------------ slow attacks
def slowhttptest_csv(path: Path) -> Optional[dict]:
    """Columns of the CSV of slowhttptest -g -o (Seconds, Closed, Pending, Connected, Service Available; the names are
    matched without case and spaces): per second the counts, or None when the file has no such header."""
    rows = list(csv.reader(open(path, encoding="utf-8", errors="replace")))
    if not rows:
        return None
    head = [re.sub(r"\s+", "", h).lower() for h in rows[0]]
    want = {"seconds": None, "closed": None, "pending": None, "connected": None, "serviceavailable": None}
    for k in want:
        if k in head:
            want[k] = head.index(k)
    if any(v is None for v in want.values()):
        return None
    out = {k: [] for k in want}
    for r in rows[1:]:
        try:
            vals = {k: float(r[i]) for k, i in want.items()}
        except (ValueError, IndexError):
            continue
        for k, v in vals.items():
            out[k].append(v)
    return {k: np.array(v) for k, v in out.items()}


def plan_of(ep: dict) -> List[tuple]:
    """(attacker, k, planned -c) of every process of a slowhttptest episode: params conns = C connections per attacker
    (section 4), procs = P = ceil(C / 1000) processes, proc_conns = ceil(C / P) each (computed when not recorded)."""
    p = ep["params"] or {}
    c = int(p.get("conns") or 0)
    procs = int(p.get("procs") or max(1, math.ceil(c / 1000)))
    per = int(p.get("proc_conns") or (math.ceil(c / procs) if c else 0))
    return [(a, k, per) for a in ep["attackers"] for k in range(procs)]


def slowhttptest_episode(sd: Path, ep: dict) -> dict:
    """Statistics of one slowhttptest episode: per process <attacker>_<k> its entry in attack_end.measured (the stand's
    parse of prefix.log and prefix.csv: rows, error, fd_limit_hit, exit_status) and its CSV
    attacks/epNNN_<attacker>_<k>.csv (NNN: the attack id; written by the tool on SIGINT at the end of the episode),
    read here for the closed, pending and connected sockets summed over the processes second by second. The checks of
    section 11, item 4 use only "written" (every process has its CSV with rows and no error in measured) and the limit
    of open descriptors (fd_limit_hit); opened_all (every process reached its -c) is descriptive: by design a process
    often ends with the episode before it has opened all of its -c (o1_code_episodes.md, section 4, item 1)."""
    out = dict(files=0, processes=0, missing=[], fd_limit_hit=[], opened_all=True, connected_max=0.0, closed_max=0.0,
               pending_max=0.0, available_share=None, exit_status={})
    sums = {"connected": {}, "closed": {}, "pending": {}}
    avail = []
    meas = ep.get("measured") or {}
    for a, k, per in plan_of(ep):
        label = f"{a}_{k}"
        out["processes"] += 1
        m = meas.get(label) or {}
        if m.get("fd_limit_hit"):
            out["fd_limit_hit"].append(label)
        if m.get("exit_status"):
            out["exit_status"][label] = m["exit_status"]
        cands = sorted(glob.glob(str(sd / "attacks" / f"ep{int(ep['id']):03d}_{label}.csv")))
        st = slowhttptest_csv(Path(cands[0])) if cands else None
        if st is None or not len(st["seconds"]) or m.get("error"):
            out["missing"].append(label)
            out["opened_all"] = False
            continue
        out["files"] += 1
        opened = float(np.max(st["closed"] + st["pending"] + st["connected"]))
        if per and opened < per:
            out["opened_all"] = False
        for col, acc in sums.items():
            for s, v in zip(st["seconds"].astype(int), st[col]):
                acc[s] = acc.get(s, 0.0) + v
        avail.extend((st["serviceavailable"] > 0).tolist())
    for col, acc in sums.items():
        out[f"{col}_max"] = float(max(acc.values())) if acc else 0.0
    out["available_share"] = float(np.mean(avail)) if avail else None
    return out


def victim_established(sd: Path, ep: dict) -> Optional[float]:
    """Largest number of established connections of port 8000 at the victim in the episode (agent records)."""
    recs = [r for r in _jl(sd / "traffic" / f"svc_{ep['victim']}.jsonl")
            if "error" not in r and ep["start"] <= r.get("t", -1) < ep["end"]]
    v = [float(r["established"]) for r in recs if r.get("established") is not None]
    return max(v) if v else None


# ------------------------------------------------------------------------------------------------ loads
def crowd_counts(measured: dict) -> dict:
    """Successful requests and failures of a crowd summed over its processes (scripts/d2r_trial_check.py:59-61): requests
    = the answers with status 2xx (httperf: status_2xx; the realistic crowd: its successful requests), errors = the
    failures, connect_errors added (realistic crowd); httperf's connreset is not a failure -- a connection the server
    closed after KeepAliveTimeout or after 100 requests is opened again and the request is not lost -- and stands apart,
    with the requests httperf sent (o1_code_episodes.md, section 3, item 11 and section 4, item 3)."""
    vs = [v for v in measured.values() if isinstance(v, dict)]
    return dict(requests=sum(float(v.get("requests", 0)) for v in vs),
                errors=sum(float(v.get("errors", 0)) + float(v.get("connect_errors", 0)) for v in vs),
                connreset=sum(float(v.get("connreset", 0) or 0) for v in vs),
                sent=sum(float(v.get("sent", 0) or 0) for v in vs) or None,
                no_summary=sum(1 for v in vs if v.get("error")))


def crowd_rows(sd: Path, branch: str) -> List[dict]:
    rows = []
    for ld in C.episodes(sd)[2]:
        if ld["form"] not in C.CROWDS:
            continue
        p = ld["params"]
        cnt = crowd_counts(ld["measured"])
        req, err = cnt["requests"], cnt["errors"]
        dur = max(1e-9, ld["end"] - ld["start"])
        share = req / max(1.0, req + err)
        r, k = p.get("session_rate"), p.get("sessions_total")
        per = req / dur / max(1, int(k)) if k else None
        sat = bool(per is not None and r is not None and per < 0.8 * float(r))
        row = dict(form=ld["form"], server=ld["server"], start_s=round(ld["start"], 1), **cnt,
                   success_share=share, session_rate=r, sessions_total=k, delivered_per_session=per, saturating=sat)
        if r is None or k is None:
            row.update(ok=False, error="params session_rate / sessions_total not recorded")
        elif ld["form"] == "flash_saturating":
            row["ok"] = sat if branch in REQUIRED_HARM else None
        else:
            row["ok"] = bool(sat or (share >= 0.99 and 0.8 * float(r) <= per <= 1.2 * float(r)))
        rows.append(row)
    return rows


SLOW_KEYS = ("transfers", "rated", "at_rate", "ok", "cut_at_end", "failed", "killed", "unparsed")


def slow_client_rows(sd: Path) -> List[dict]:
    """Per slow-clients load: the counts of its clients in flash_end.measured["slow_<client>"] (the stand's summary of
    the curl transfers, attacks.summarize_slow_clients): rated -- transfers whose transfer phase lasted at least 1 s,
    at_rate -- of them at no less than 0.8 of the set rate, failed -- ended before the end of the episode by the server
    or the network (not by the time limit of the episode, not killed at the stop). Passes with at_rate / rated >= 0.95
    and no failed transfer."""
    rows = []
    for ld in C.episodes(sd)[2]:
        if ld["form"] not in C.SLOW_CLIENTS:
            continue
        per = [v for k, v in ld["measured"].items() if k.startswith("slow_") and isinstance(v, dict) and "rated" in v]
        if not per:
            rows.append(dict(server=ld["server"], clients=0, ok=False, error="no slow_<client> summary in measured"))
            continue
        tot = {("ended_ok" if k == "ok" else k): int(sum(int(v.get(k) or 0) for v in per)) for k in SLOW_KEYS}
        share = tot["at_rate"] / tot["rated"] if tot["rated"] else None
        rows.append(dict(server=ld["server"], clients=len(per), **tot, at_rate_share=share,
                         ok=bool(share is not None and share >= 0.95 and tot["failed"] == 0)))
    return rows


# ------------------------------------------------------------------------------------------------ policy violation
def injected(rows: list, ep: dict, ips: Dict[str, str]) -> List[tuple]:
    """The rules of a policy-violation episode in a decoded flow table (stand/mininet/attacks.pv_flow_cmds): table 0,
    cookie 0, the priority of the episode (acl_bypass also its shadow rule) and the addresses of the attacker and the
    server; first: the rule of the first command, attacker to server at the priority of the episode (addendum 1)."""
    p = ep["params"] or {}
    prio = int(p["priority"])
    prios = {prio} | ({PV_ACL_PRIORITY} if ep["kind"].endswith(":acl_bypass") else set())
    att, srv = ips[ep["attackers"][0]], ips[p["server"]]
    out = []
    for r in rows:
        m = r[0] or {}
        if int(r[9]) == 0 and int(r[2]) == 0 and int(r[1]) in prios and {m.get("ipv4_src"), m.get("ipv4_dst")} == {att, srv}:
            out.append((r, int(r[1]) == prio and m.get("ipv4_src") == att and m.get("ipv4_dst") == srv))
    return out


def scan_snapshots(path: Path, wins: List[tuple]) -> Dict[int, List[tuple]]:
    """For every window (lo, hi, switch) the flow tables of the switch in the snapshots whose timestamp lies in
    [lo, hi]: (request time of the reply, upper end of the reply time, decoded rows)."""
    from dt_catgard.collector import ofbin
    res: Dict[int, List[tuple]] = {i: [] for i in range(len(wins))}
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            m = _HEAD.search(line[:400])
            if not m:
                continue
            ts = float(m.group(1))
            hit = [i for i, w in enumerate(wins) if w[0] <= ts <= w[1]]
            if not hit:
                continue
            snap = json.loads(line)["snapshot"]
            for i in hit:
                sw = next((x for x in snap["switches"] if x["name"] == wins[i][2]), None)
                if sw is None or sw.get("flows_t") is None:
                    continue
                if sw.get("flows_of") is not None:
                    rows = ofbin.decode_rows(ofbin.b64decode(sw["flows_of"]))[0] if sw["flows_of"] else []
                elif isinstance(sw.get("flows"), list):
                    rows = [[f.get("match"), f.get("priority"), f.get("cookie"), f.get("packet_count"),
                             f.get("byte_count"), f.get("duration_sec"), f.get("duration_nsec"), f.get("idle_timeout"),
                             f.get("hard_timeout"), f.get("table_id"), f.get("actions"), f.get("out_ports")]
                            for f in sw["flows"]]
                else:
                    continue
                t_req = float(sw["flows_t"])
                reply = sw.get("flows_reply_ms")
                hi_t = t_req + float(reply) / 1000.0 if reply is not None else float(snap.get("collected_at") or ts)
                res[i].append((t_req, hi_t, rows))
    return res


def first_rule(polls: List[tuple], ep: dict, ips: Dict[str, str], t_change: float) -> dict:
    """Install time bounds of the first injected rule, intersected over the polls that hold it (T in
    [flows_t - duration - 1 ms; reply time - duration + 1 ms]); within: restored and in [t_change; t_change + 0.05 s]."""
    lo, hi, n, count = -math.inf, math.inf, 0, set()
    for t_req, hi_t, rows in polls:
        for r, first in injected(rows, ep, ips):
            if not first:
                continue
            count.add(json.dumps(r[0], sort_keys=True))
            dur = float(r[5]) + float(r[6]) / 1e9
            lo, hi, n = max(lo, t_req - dur - OVS_MS), min(hi, hi_t - dur + OVS_MS), n + 1
    if n == 0:
        status = "not_found"
    elif len(count) > 1:
        status = "ambiguous"
    elif lo > hi:
        status = "inconsistent"
    else:
        status = "restored"
    within = status == "restored" and t_change <= lo and hi <= t_change + DEF_WINDOW_S
    return dict(status=status, polls=n, lo_s=None if n == 0 else lo - t_change, hi_s=None if n == 0 else hi - t_change,
                within=bool(within))


def policy_rows(sd: Path, meta: dict, ips: Dict[str, str]) -> List[dict]:
    from dt_catgard.data.stand import labels_from_scenario
    from dt_catgard.schema import CLASSES
    _, att, _ = C.episodes(sd)
    ev = C.events(sd)
    pv = [e for e in att if e["kind"] in C.PV_KINDS]
    if not pv:
        return []
    starts = {e["id"]: e for e in ev if e["event"] == "attack_start"}
    t_end = meta["t0"] + (np.arange(int((meta["run_end"] or pv[-1]["end"]) - meta["t0"]) * 10 + 10) + 1.0) * C.TICK_S
    lab = labels_from_scenario(ev, t_end)
    judge = [e for e in pv if e["kind"] in DEF_KINDS]
    polls = {}
    snaps = sd / "snapshots.jsonl.gz"
    if judge and snaps.exists():
        wins = [(e["start"] - SCAN_BEFORE_S - 0.5, e["start"] + SCAN_AFTER_S + 0.5, e["params"]["switch"]) for e in judge]
        res = scan_snapshots(snaps, wins)
        polls = {e["id"]: [p for p in res[i] if e["start"] - SCAN_BEFORE_S <= p[0] <= e["start"] + SCAN_AFTER_S]
                 for i, e in enumerate(judge)}
    rows = []
    for e in pv:
        s = starts[e["id"]]
        sep = s.get("t_change", (s.get("params") or {}).get("t_change"))
        recorded = dict(attack_start_t=e["start"], t_change=sep,
                        equal=None if sep is None else bool(abs(float(sep) - e["start"]) <= 1e-3))
        inside = np.flatnonzero((t_end >= e["start"]) & (t_end < e["end"]))
        first_lab = float(t_end[inside[0]]) if len(inside) else None
        labels_ok = bool(first_lab is not None and 0.0 <= first_lab - e["start"] < C.TICK_S + 1e-9
                         and lab[inside[0]] == CLASSES.index("PolicyViolation"))
        row = dict(kind=e["kind"], id=e["id"], recorded=recorded, first_label_after_s=None if first_lab is None else
                   first_lab - e["start"], labels_ok=labels_ok)
        if e["kind"] in DEF_KINDS:
            row["first_rule"] = (first_rule(polls[e["id"]], e, ips, e["start"]) if e["id"] in polls
                                 else dict(status="no snapshots", within=False))
            row["ok"] = bool(row["first_rule"]["within"] and labels_ok and recorded["equal"] is not False)
        else:
            row["first_rule"] = "not judged (the change modifies or removes a rule)"
            row["ok"] = bool(labels_ok and recorded["equal"] is not False)
        rows.append(row)
    return rows


# ------------------------------------------------------------------------------------------------ collector, status
def grid_lateness_ms(t: float) -> float:
    return 1000.0 * (t - math.floor(t / C.TICK_S + 1e-6) * C.TICK_S)


def collector(sd: Path, meta: dict, hosts: List[str]) -> dict:
    """The samples of the collector outside the server per host (svcsrv_<host>.jsonl with a real server, svcext_<host>.jsonl
    next to the bounded one) and the delay of its samples: lag_ms.p95 of its summary <file>_summary.json (from the grid
    tick to the written line, stand/mininet/srvext.py); without the summary, the lateness of the record times on the
    0.1 s grid (a lower bound, marked)."""
    stem = "svcext_{}" if meta["branch"] == "B" else "svcsrv_{}"
    t0, t1 = meta["warmup_end"], meta["run_end"]
    expected = int((t1 - t0) / C.TICK_S) if t0 is not None and t1 is not None else 0
    out = dict(file=stem.format("<host>") + ".jsonl", hosts={}, ok=True)
    for h in hosts:
        recs = [r for r in _jl(sd / "traffic" / (stem.format(h) + ".jsonl"))
                if t0 is not None and t0 <= r.get("t", -1) <= t1]
        good = [r for r in recs if "error" not in r and all(f in r for f in SRV_FIELDS)]
        share = min(1.0, len(good) / max(1, expected))
        summ = sd / "traffic" / (stem.format(h) + "_summary.json")
        if summ.exists() and (json.loads(summ.read_text()).get("lag_ms") or {}).get("p95") is not None:
            p95, src = float(json.loads(summ.read_text())["lag_ms"]["p95"]), "summary lag_ms.p95"
        else:
            lat = [grid_lateness_ms(float(r["t"])) for r in good]
            p95, src = (float(np.percentile(lat, 95)) if lat else None), "record times on the grid (no summary)"
        ok = bool(share >= 0.99 and p95 is not None and p95 <= LAT_MAX_MS)
        out["hosts"][h] = dict(samples=len(recs), good=len(good), share=round(share, 5), p95_lag_ms=p95, lag_source=src,
                               ok=ok)
        out["ok"] &= ok
    return out


def agreement_b(sd: Path, meta: dict, hosts: List[str]) -> dict:
    """B: Spearman of feature No. 2 (header) of svcext against svcsrv on the victim's 0.1 s ticks of the attacks on the
    service (records aligned as the data set aligns them: the last at or before the tick end, at most 0.2 s old)."""
    from scipy.stats import spearmanr
    from dt_catgard.data.stand import last_record
    _, att, _ = C.episodes(sd)
    xa, xb = [], []
    for e in att:
        if e["kind"] not in C.SERVICE_KINDS or e["victim"] not in hosts:
            continue
        te = np.arange(e["start"], e["end"], C.TICK_S)
        cols = []
        for name in ("svcext", "svcsrv"):
            recs = sorted(_jl(sd / "traffic" / f"{name}_{e['victim']}.jsonl"), key=lambda r: r.get("t", 0.0))
            t = np.array([r.get("t", 0.0) for r in recs], np.float64)
            idx = last_record(t, te, 0.2)
            col = np.array([np.nan if "error" in r or r.get("header") is None else float(r["header"]) for r in recs]
                           + [np.nan])
            cols.append(col[idx])
        ok = np.isfinite(cols[0]) & np.isfinite(cols[1])
        xa.append(cols[0][ok])
        xb.append(cols[1][ok])
    a = np.concatenate(xa) if xa else np.array([])
    b = np.concatenate(xb) if xb else np.array([])
    rho = float(spearmanr(a, b).statistic) if len(a) > 2 and a.std() > 0 and b.std() > 0 else None
    return dict(ticks=int(len(a)), spearman=rho, ok=bool(rho is not None and rho >= RHO_MIN))


def status(sd: Path, meta: dict, hosts: List[str]) -> dict:
    t0, t1 = meta["warmup_end"], meta["run_end"]
    n_exp = int(t1 - t0) if t0 is not None and t1 is not None else 0
    out = dict(hosts={}, ok=True)
    for h in hosts:
        p = sd / "traffic" / f"svcstatus_{h}.jsonl"
        recs = [r for r in _jl(p) if t0 is not None and t0 <= r.get("t", -1) < t1]
        good = {int(math.floor(r["t"] - t0)) for r in recs if "error" not in r}
        out["hosts"][h] = dict(written=p.exists(), records=len(recs),
                               seconds_present_share=min(1.0, len(good) / max(1, n_exp)))
        out["ok"] &= p.exists() and bool(recs)
    return out


# ------------------------------------------------------------------------------------------------ one run
def servers(meta: dict, hosts: List[str], branch: str) -> dict:
    """Section 11 item 4, "versions and configurations in the run directory": run_start.server_configs names every host
    with its version, configuration hash and command line (realsrv.Server.info); on NG the command line has -e (nginx
    1.24.0 of the testbed; realsrv.nginx_has_e drops it only on nginx older than 1.19.5)."""
    cfgs = meta["start"].get("server_configs") or {}
    argv = {h: (cfgs.get(h) or {}).get("argv") or [] for h in hosts}
    nginx_e = all("-e" in a for a in argv.values()) if branch == "NG" else None
    return dict(hosts=sorted(cfgs), versions=sorted({str((c or {}).get("version")) for c in cfgs.values()}),
                missing=[h for h in hosts if h not in cfgs or not argv[h]], nginx_e=nginx_e,
                ok=bool(all(h in cfgs and argv[h] for h in hosts) and nginx_e is not False))


def check_run(sd: Path) -> dict:
    import d2pilot_eval as H
    sd = Path(sd)
    meta = run_meta(sd)
    b = meta["branch"]
    out = dict(run=sd.name, dir=str(sd), branch=b, http_server=meta["start"].get("http_server"), checks={})
    ck = out["checks"]
    cj = json.loads((sd / "check.json").read_text()) if (sd / "check.json").exists() else {}
    sv = json.loads((sd / "svc_check.json").read_text()) if (sd / "svc_check.json").exists() else {}
    ck["record"] = dict(check=cj.get("verdict"), svc_check=sv.get("verdict"), run_end=meta["run_end"] is not None,
                        discarded=meta["discarded"],
                        ok=bool(cj.get("verdict") not in (None, "FAIL") and sv.get("verdict") == "PASS"
                                and meta["run_end"] is not None and not meta["discarded"]))
    ck["background"] = background(sd, meta)
    info = H.run_info(str(sd))
    hosts = sorted(info["ip"], key=lambda h: (len(h), h))
    _, att, _ = C.episodes(sd)
    if att:
        req = H.requests(str(sd), info["t0"])
        harm = {}
        for ep in info["eps"]:
            k = f"{ep['cls']}:{ep['kind']}"
            if k in HARM_KINDS:
                hm = H.episode_harm(req, ep, info["ip"])
                harm[k] = dict(hm, ok=bool(hm["harm"]) if b in REQUIRED_HARM else None)
        ck["harm"] = dict(episodes=harm, required=b in REQUIRED_HARM,
                          ok=(all(harm.get(k, {}).get("ok") for k in HARM_KINDS) if b in REQUIRED_HARM else None))
        sht = {}
        for e in att:
            if e["kind"] in C.SHT:
                st = slowhttptest_episode(sd, e)
                est = victim_established(sd, e)
                st.update(victim_established_max=est, ok=bool(st["files"] == st["processes"] and not st["fd_limit_hit"]
                                                              and est is not None and est >= BUSY_ALL))
                sht[e["kind"]] = st
        ck["slowhttptest"] = dict(episodes=sht, ok=bool(sht) and all(x["ok"] for x in sht.values()))
        crowds = crowd_rows(sd, b)
        ck["crowds"] = dict(rows=crowds, ok=bool(crowds) and all(r["ok"] is not False for r in crowds))
        sc = slow_client_rows(sd)
        ck["slow_clients"] = dict(rows=sc, ok=bool(sc) and all(r["ok"] for r in sc))
        pv = policy_rows(sd, meta, info["ip"])
        ck["policy"] = dict(rows=pv, ok=bool(pv) and all(r["ok"] for r in pv))
    ck["collector"] = collector(sd, meta, hosts)
    if b == "B" and att:
        ck["agreement_n2"] = agreement_b(sd, meta, hosts)
    if b in ("AP", "AE", "NG"):
        ck["status"] = status(sd, meta, hosts)
        ck["servers"] = servers(meta, hosts, b)
    out["ok"] = all(v.get("ok") is not False for v in ck.values() if isinstance(v, dict))
    return out


def default_runs() -> List[Path]:
    out = []
    for run, branches in C.TECH_RUNS.items():
        for b in branches:
            out.append(C.absp(f"runs/stand/d2xtrial/{b}/{run}"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--out", default=None, help="output directory (default d2series/check_o1)")
    a = ap.parse_args()
    runs = [Path(r) for r in a.runs] or default_runs()
    rep = dict(runs={})
    for r in runs:
        if not (r / "scenario.jsonl").exists():
            rep["runs"][f"{r.parent.name}/{r.name}"] = dict(ok=False, error="no scenario.jsonl")
            continue
        rep["runs"][f"{r.parent.name}/{r.name}"] = check_run(r)
    rep["ok"] = bool(rep["runs"]) and all(v.get("ok") for v in rep["runs"].values())
    od = Path(a.out) if a.out else C.out_path("d2series/check_o1/trial_check.json").parent
    od.mkdir(parents=True, exist_ok=True)
    C.write_json(od / "trial_check.json", rep)
    print(json.dumps(rep, indent=1, ensure_ascii=False, default=C._jsonable)[:20000])
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
