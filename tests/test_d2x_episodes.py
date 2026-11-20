"""Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, sections 2 and 4): the
episodes of stand/mininet/attacks.py -- slowhttptest kinds, slow clients (curl), httperf crowds -- their parameters and
determinism by seed, command lines, the httperf session files, the parsers of the tools' outputs (samples written by
hand from the formats of the tools' binaries and man pages), the curl driver of attackgen.py, the onset of the
policy-violation episodes at the first change of a switch table, and the append-only list of attack kinds."""
import importlib.util
import json
import math
import os
import random
import signal
import subprocess
import sys
import threading
import time
import types

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MN = os.path.join(REPO, "stand", "mininet")
SRC = os.path.join(REPO, "src")
SHT = ("sht_slowloris", "sht_slowbody", "sht_slowread")
CROWDS = ("flash_httperf", "flash_saturating")
PV = ("acl_bypass", "rewrite_tunnel", "acl_tamper", "mirror", "hijack", "blackhole")


def _load(name):
    """The module under a name of its own (registered while it runs: dataclasses look the module up)."""
    spec = importlib.util.spec_from_file_location("d2x_" + name, os.path.join(MN, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def A():
    yield _load("attacks")
    sys.modules.pop("d2x_attacks", None)


@pytest.fixture(scope="module")
def G():
    yield _load("attackgen")
    sys.modules.pop("d2x_attackgen", None)


@pytest.fixture(scope="module")
def inv():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.inventory import build_inventory, topology_from_args
        return json.loads(json.dumps(build_inventory(topology_from_args("fig3_1"))))
    finally:
        sys.path.remove(SRC)


# ------------------------------------------------------------------ slowhttptest
def test_plan_sht(A, inv):
    hosts = set(inv["hosts"])
    for seed in range(2301000, 2301060):
        for kind in SHT:
            ep = A.plan_episode("DDoS", inv, random.Random(seed), 120.0, kind=kind)
            again = A.plan_episode("DDoS", inv, random.Random(seed), 120.0, kind=kind)
            assert ep == again and ep.cls == "DDoS"
            p = ep.params
            # victim and attackers as for DDoS (attacks.py _plan_episode): the same draws as slow_http
            ref = A.plan_episode("DDoS", inv, random.Random(seed), 120.0, kind="slow_http")
            assert (ep.victim, ep.attackers) == (ref.victim, ref.attackers)
            assert ep.victim in hosts and 1 <= len(ep.attackers) <= 3 and ep.victim not in ep.attackers
            assert len(set(ep.attackers)) == len(ep.attackers)
            assert p["kind"] == kind and p["mode"] == A.SHT_KINDS[kind] and p["port"] == 8000
            assert isinstance(p["open_rate"], int) and 20 <= p["open_rate"] <= 100
            assert p["conns"] == math.ceil(p["open_rate"] * 125) and p["length_s"] == 125
            assert p["procs"] == math.ceil(p["conns"] / 1000)
            assert p["proc_conns"] == math.ceil(p["conns"] / p["procs"]) <= 1000
            assert p["proc_rate"] == math.ceil(p["open_rate"] / p["procs"]) and p["probe_timeout_s"] == 3
            assert p["path"] == {"H": "/", "B": "/upload", "X": "/big"}[p["mode"]]
            if p["mode"] in "HB":
                assert p["interval_s"] in (5, 6, 7, 8, 9)
            if p["mode"] == "B":
                assert 1e5 <= p["content_length"] <= 1e6 and isinstance(p["content_length"], int)
            if p["mode"] == "X":
                assert (p["window_min"], p["window_max"], p["pipeline"]) == (1, 4096, 1)
                assert p["read_interval_s"] in (1, 2) and 64 <= p["read_bytes"] <= 512
                assert "interval_s" not in p
    # a 60 s episode: C = ceil(R * 65), -l 65
    p = A.plan_episode("DDoS", inv, random.Random(5), 60.0, kind="sht_slowloris").params
    assert p["conns"] == math.ceil(p["open_rate"] * 65) and p["length_s"] == 65


def test_sht_commands(A, inv):
    ep = A.Episode("DDoS", ["h2", "h4"], "h1", 120.0,
                   dict(kind="sht_slowloris", mode="H", open_rate=43, conns=5375, procs=6, proc_conns=896, proc_rate=8,
                        length_s=125, probe_timeout_s=3, path="/", port=8000, interval_s=6))
    lines = A.episode_commands(ep, inv, 7, tag="ep003")
    assert len(lines) == 2 * 6 + 2
    assert lines[0] == ("h2: exec slowhttptest -H -c 896 -r 8 -i 6 -l 125 -p 3 -g -o attacks/ep003_h2_0 "
                        "-u http://10.0.0.1:8000/ >attacks/ep003_h2_0.log 2>&1")
    assert lines[5].startswith("h2: exec slowhttptest -H -c 896 -r 8 -i 6 -l 125 -p 3 -g -o attacks/ep003_h2_5 ")
    assert lines[6] == "h2 (в конце): pkill -KILL -f attacks/ep003_h2_"
    assert lines[7].startswith("h4: exec slowhttptest -H ")
    assert lines[-1] == "h4 (в конце): pkill -KILL -f attacks/ep003_h4_"
    body = dict(ep.params, kind="sht_slowbody", mode="B", path="/upload", content_length=564301)
    cmd = A.sht_cmd(A.Episode("DDoS", ["h2"], "h1", 120.0, body), inv, "attacks/x")
    assert cmd == ("slowhttptest -B -c 896 -r 8 -i 6 -s 564301 -l 125 -p 3 -g -o attacks/x "
                   "-u http://10.0.0.1:8000/upload")
    read = {k: v for k, v in ep.params.items() if k != "interval_s"}
    read.update(kind="sht_slowread", mode="X", path="/big", window_min=1, window_max=4096, read_interval_s=2,
                read_bytes=448, pipeline=1)
    cmd = A.sht_cmd(A.Episode("DDoS", ["h2"], "h1", 120.0, read), inv, "attacks/x")
    assert cmd == ("slowhttptest -X -c 896 -r 8 -w 1 -y 4096 -n 2 -z 448 -k 1 -l 125 -p 3 -g -o attacks/x "
                   "-u http://10.0.0.1:8000/big")
    for c in (cmd, lines[0]):        # the tool's defaults are not given
        assert all(" %s " % o not in c for o in ("-x", "-t", "-f", "-m", "-v", "-d", "-e"))
    # every planned episode: P processes per attacker, outputs registered for measured
    for kind in SHT:
        ep = A.plan_episode("DDoS", inv, random.Random(11), 120.0, kind=kind)
        r = A._DryRun("ep001")
        A._start_episode(inv, ep, 11, r)
        assert sorted(r.outputs) == sorted("%s_%d" % (a, k) for a in ep.attackers for k in range(ep.params["procs"]))
        assert all(v[1] == "sht" for v in r.outputs.values())


# ------------------------------------------------------------------ slow clients
def test_plan_slow_clients(A, inv):
    hosts = set(inv["hosts"])
    for seed in range(40):
        ep = A.plan_episode(A.FLASH, inv, random.Random(seed), 120.0, kind="slow_clients")
        assert ep == A.plan_episode(A.FLASH, inv, random.Random(seed), 120.0, kind="slow_clients")
        ref = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind=A.SESSIONS_KIND)
        assert ep.cls == A.FLASH and ep.victim == ref.victim and set(ep.attackers) == hosts - {ep.victim}
        p = ep.params
        k = p["conns"]
        assert 20 <= k <= 100 and len(p["slot_dir"]) == len(p["slot_rate_Bps"]) == len(p["slot_body_B"]) == k
        assert p["slot_dir"].count("up") == k - k // 2 and p["slot_dir"].count("down") == k // 2
        assert p["slot_client"] == [ep.attackers[j % len(ep.attackers)] for j in range(k)]
        assert p["slots_by_client"] == [k // 5 + (1 if i < k % 5 else 0) for i in range(5)]
        for d, v, b in zip(p["slot_dir"], p["slot_rate_Bps"], p["slot_body_B"]):
            if d == "up":
                assert 1000 <= v <= 8000 and 50000 <= b <= 500000
            else:
                assert 10000 <= v <= 64000 and b == 0


def test_slow_clients_commands(A, inv):
    ep = A.plan_episode(A.FLASH, inv, random.Random(3), 120.0, kind="slow_clients")
    r = A._DryRun("ep004")
    A._start_episode(inv, ep, 3, r)
    p = ep.params
    ups = [j for j, d in enumerate(p["slot_dir"]) if d == "up"]
    writes = [x for x in r.lines if x.startswith("root: write attacks/ep004_body_")]
    assert writes == ["root: write attacks/ep004_body_%d.bin (%d bytes)" % (j, p["slot_body_B"][j]) for j in ups]
    drivers = [x for x in r.lines if "attackgen.py slow-clients" in x]
    assert len(drivers) == 5
    assert drivers[0].endswith("slow-clients --stats attacks/ep004_flash_%s.json --slots attacks/ep004_slots_%s.json "
                               "--out attacks/ep004_slow_%s.jsonl --duration 120" % ((ep.attackers[0],) * 3))
    assert sorted(r.outputs) == sorted("slow_" + c for c in ep.attackers)
    assert r.lines[-1] == "root (в конце): rm -f " + " ".join("attacks/ep004_body_%d.bin" % j for j in ups)
    # the slots of the first client: the protocol's curl line, then -w
    slots = []
    for line in r.lines:
        s = line.strip()
        if s.startswith('{"slot"'):
            slots.append(json.loads(s.rstrip(",")))
    assert sorted(s["slot"] for s in slots) == list(range(p["conns"]))
    by = {s["slot"]: s["argv"] for s in slots}
    ip = inv["hosts"][ep.victim]["ip"]
    j = ups[0]
    assert by[j] == ["curl", "-s", "-o", "/dev/null", "--limit-rate", str(p["slot_rate_Bps"][j]), "--data-binary",
                     "@attacks/ep004_body_%d.bin" % j, "http://%s:8000/upload" % ip, "-w", A.CURL_WRITE_OUT]
    j = 1
    assert by[j] == ["curl", "-s", "-o", "/dev/null", "--limit-rate", str(p["slot_rate_Bps"][j]),
                     "http://%s:8000/big" % ip, "-w", A.CURL_WRITE_OUT]
    assert A.CURL_WRITE_OUT == ("%{exitcode} %{http_code} %{size_upload} %{size_download} %{time_connect} "
                                "%{time_pretransfer} %{time_starttransfer} %{time_total}\\n")


# ------------------------------------------------------------------ httperf crowds
def _sessions(text):
    """Sessions of a --wsesslog file: lists of (uri, think or None)."""
    out, cur = [], []
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        if not line.strip():
            if cur:
                out.append(cur)
            cur = []
            continue
        assert not line[0].isspace()                    # single requests, no bursts
        parts = line.split()
        assert len(parts) in (1, 2) and (len(parts) == 1 or parts[1].startswith("think="))
        cur.append((parts[0], float(parts[1][6:]) if len(parts) == 2 else None))
    if cur:
        out.append(cur)
    return out


def test_plan_httperf(A, G, inv):
    assert A.CROWD_PAGES == G.SESSION_PAGES
    hosts = set(inv["hosts"])
    for kind, (lo, hi) in (("flash_httperf", (50, 200)), ("flash_saturating", (400, 1200))):
        for seed in (2401001, 2401002, 2401009, 7):
            ep = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind=kind)
            again = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind=kind)
            assert ep == again and ep.files == again.files
            ref = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind=A.SESSIONS_KIND)
            assert ep.victim == ref.victim and set(ep.attackers) == hosts - {ep.victim} and ep.cls == A.FLASH
            p = ep.params
            k = p["sessions_total"]
            assert lo <= k <= hi and 0.5 <= p["session_rate"] <= 2.0
            assert p["sessions_by_client"] == [k // 5 + (1 if i < k % 5 else 0) for i in range(5)]
            assert sorted(ep.files) == sorted("sess_%s_0.txt" % c for c in ep.attackers)
            seen, total_req = set(), 0
            for c, n, nreq in zip(ep.attackers, p["sessions_by_client"], p["requests_by_client"]):
                sess = _sessions(ep.files["sess_%s_0.txt" % c])
                assert len(sess) == n and sum(len(s) for s in sess) == nreq
                for s in sess:
                    assert s[-1][1] is None and all(t is not None for _, t in s[:-1])
                    assert sum(int(round(t * 1000)) for _, t in s[:-1]) < 60000      # in ms, as written
                    ks = set()
                    for i, (uri, _) in enumerate(s):
                        path, q = uri.split("?u=")
                        assert path in A.CROWD_PAGES
                        kk, ii = divmod(int(q), 1000003)
                        assert ii == i
                        ks.add(kk)
                    assert len(ks) == 1 and not (ks & seen)
                    seen |= ks
                total_req += nreq
            assert seen == set(range(k)) and total_req == p["requests_planned"]
    # pauses: exponential with mean 1 / r, pages by Zipf (s = 1)
    ep = A.plan_episode(A.FLASH, inv, random.Random(1), 60.0, kind="flash_saturating")
    pauses, pages = [], []
    for text in ep.files.values():
        for s in _sessions(text):
            pauses += [t for _, t in s[:-1]]
            pages += [u.split("?")[0] for u, _ in s]
    r = ep.params["session_rate"]
    # the pauses that fit into the window of d = 60 s: mean (1 / r) (1 - 1 / (r d)) for a Poisson process
    assert abs(np.mean(pauses) * r - (1 - 1 / (r * 60.0))) < 0.02
    share = np.array([pages.count(x) for x in A.CROWD_PAGES], float) / len(pages)
    want = np.array(A.CROWD_WEIGHTS) / sum(A.CROWD_WEIGHTS)
    assert np.abs(share - want).max() < 0.01
    # about 1 + r * d requests per session
    assert abs(ep.params["requests_planned"] / ep.params["sessions_total"] - (1 + r * 60.0)) < 0.1 * (1 + r * 60.0)


def test_httperf_sessions_split_and_commands(A, inv):
    # more than 1000 sessions on a client: several processes with equal shares
    assert A._shares(2501, A._procs(2501, A.HTTPERF_PROC_SESSIONS)) == [834, 834, 833]
    assert A._shares(1000, A._procs(1000, A.HTTPERF_PROC_SESSIONS)) == [1000]
    text, n = A.httperf_sessions(random.Random(0), 3, 1.0, 10.0, first=5)
    sess = _sessions(text)
    assert len(sess) == 3 and sum(len(s) for s in sess) == n
    assert int(sess[0][0][0].split("?u=")[1]) == 5 * 1000003 and int(sess[2][0][0].split("?u=")[1]) == 7 * 1000003
    assert text.startswith("#") and "\n\n" in text and text.endswith("\n")
    assert A.httperf_cmd("10.0.0.1", 8000, 40, 0.75, "attacks/ep003_sess_h2_0.txt") == (
        "httperf --hog --server 10.0.0.1 --port 8000 --timeout 10 --period=e0.0333333 "
        "--wsesslog=40,0,attacks/ep003_sess_h2_0.txt")
    ep = A.plan_episode(A.FLASH, inv, random.Random(2401003), 60.0, kind="flash_httperf")
    r = A._DryRun("ep003")
    A._start_episode(inv, ep, 2401003, r)
    p = ep.params
    starts = [x for x in r.lines if ": exec httperf " in x]
    assert len(starts) == 5
    c, n = ep.attackers[0], p["sessions_by_client"][0]
    assert starts[0] == ("%s: exec httperf --hog --server %s --port 8000 --timeout 10 --period=e%.6g "
                         "--wsesslog=%d,0,attacks/ep003_sess_%s_0.txt >attacks/ep003_httperf_%s_0.txt 2>&1"
                         % (c, inv["hosts"][ep.victim]["ip"], 1.0 / (n * p["session_rate"]), n, c, c))
    # the session files are written before any client starts
    first_start = r.lines.index(starts[0])
    assert all(x.startswith("root: write attacks/ep003_sess_") for x in r.lines[:first_start])
    assert r.outputs["httperf_%s_0" % c][2] == dict(sessions=n, planned=p["requests_by_client"][0],
                                                    rate=p["session_rate"], duration=60.0)
    # an Episode read back from logged parameters: the files are rebuilt from the seed, or refused
    logged = A.Episode(ep.cls, list(ep.attackers), ep.victim, ep.duration, json.loads(json.dumps(ep.params)))
    assert A.episode_commands(logged, inv, 2401003, tag="ep003") == r.lines
    with pytest.raises(ValueError):
        A.episode_commands(logged, inv, 2401004, tag="ep003")


# ------------------------------------------------------------------ parsers of the tools' outputs
SHT_CSV = """Seconds,Closed,Pending,Connected,Service Available
1,0,8,0,1
2,0,3,13,1
3,0,0,24,1
4,0,1,31,0
5,6,0,33,0
6,14,2,29,1
"""

SHT_LOG = ("\x1b[0;32mslow HTTP test status on \x1b[1;32m6\x1b[0;32mth second:\n\n"
           "initializing:        0\npending:             2\nconnected:           29\nerror:               0\n"
           "closed:              14\nservice available:   YES\x1b[0m\n"
           "\x1b[0;36mTest ended on 6th second\n\x1b[0;36mExit status: \x1b[1;36m Cancelled by user\n"
           "\x1b[0;36mCSV report saved to \x1b[1;36mattacks/ep003_h2_0.csv\n"
           "\x1b[0;36mHTML report saved to \x1b[1;36mattacks/ep003_h2_0.html\n")

HTTPERF_OUT = ("httperf --hog --timeout=10 --client=0/1 --server=10.0.0.1 --port=8000 --uri=/ --send-buffer=4096 "
               "--recv-buffer=16384 --period=e0.0348432 --wsesslog=35,0.000,attacks/ep003_sess_h2_0.txt\n") + """\
Maximum connect burst length: 1

Total: connections 61 requests 2050 replies 2040 test-duration 60.512 s

Connection rate: 1.0 conn/s (992.0 ms/conn, <=35 concurrent connections)
Connection time [ms]: min 1203.4 avg 33521.7 max 60011.2 median 32000.5 stddev 15002.3
Connection time [ms]: connect 0.4
Connection length [replies/conn]: 33.443

Request rate: 33.9 req/s (29.5 ms/req)
Request size [B]: 82.0

Reply rate [replies/s]: min 30.2 avg 33.7 max 36.0 stddev 2.1 (12 samples)
Reply time [ms]: response 1.1 transfer 0.9
Reply size [B]: header 251.0 content 25790.4 footer 0.0 (total 26041.4)
Reply status: 1xx=0 2xx=2030 3xx=0 4xx=10 5xx=0

CPU time [s]: user 12.10 system 40.21 (user 20.0% system 66.4% total 86.4%)
Net I/O: 863.4 KB/s (7.1*10^6 bps)

Errors: total 6 client-timo 4 socket-timo 0 connrefused 0 connreset 2
Errors: fd-unavail 0 addrunavail 0 ftab-full 0 other 0

Session rate [sess/s]: min 0.00 avg 0.45 max 1.40 stddev 0.50 (27/35)
Session: avg 1.74 connections/session
Session lifetime [s]: 58.3
Session failtime [s]: 21.7
Session length histogram: 0 0 1 0 2 3
"""


def test_parse_sht(A, tmp_path):
    d = A.parse_sht_csv(SHT_CSV)
    assert d == dict(rows=6, seconds_last=6, closed_last=14, closed_max=14, pending_max=8, connected_last=29,
                     connected_max=33, connected_mean=21.7, available_share=round(4 / 6, 4), unavailable_first_s=4)
    assert A.parse_sht_csv(SHT_CSV.replace("Pending", "Waiting"))["error"].startswith("unexpected statistics header")
    assert A.parse_sht_csv(SHT_CSV.splitlines()[0] + "\n") == {"rows": 0}
    assert A.parse_sht_csv(SHT_CSV + "7,1")["rows"] == 6                     # a row cut off at the end
    lg = A.parse_sht_log(SHT_LOG)
    assert lg == dict(exit_status="Cancelled by user", ended_s=6, fd_limit_hit=False)
    lg = A.parse_sht_log("Connection refused\n hit system limit for open fds: 1024. \n"
                         "Decreasing target connection number to 1000\nExit status: Hit test time limit\n")
    assert lg == dict(exit_status="Hit test time limit", fd_limit_hit=True, fd_limit=1024, fd_target=1000)
    lg = A.parse_sht_log("Exit status:\n No open connections left\n")
    assert lg["exit_status"] == "No open connections left"
    assert "exit_status" not in A.parse_sht_log("cannot connect socket 7: Connection refused\n")
    prefix = str(tmp_path / "ep003_h2_0")
    with open(prefix + ".csv", "w") as fh:
        fh.write(SHT_CSV)
    with open(prefix + ".log", "w") as fh:
        fh.write(SHT_LOG)
    m = A.parse_output("sht", prefix)
    assert m["exit_status"] == "Cancelled by user" and m["connected_max"] == 33 and m["available_share"] < 1
    m = A.parse_output("sht", str(tmp_path / "missing"))
    assert m == dict(fd_limit_hit=False, error="no statistics file")


def test_parse_httperf(A, tmp_path):
    d = A.parse_httperf(HTTPERF_OUT)
    assert (d["connections"], d["sent"], d["replies"], d["test_duration_s"]) == (61, 2050, 2040, 60.512)
    assert (d["conn_rate"], d["conn_concurrent_max"], d["conn_time_median_ms"], d["conn_connect_ms"]) == (
        1.0, 35, 32000.5, 0.4)
    assert (d["replies_per_conn"], d["request_rate"], d["request_size_B"]) == (33.443, 33.9, 82.0)
    assert (d["reply_rate_avg"], d["reply_rate_samples"], d["reply_response_ms"], d["reply_transfer_ms"]) == (
        33.7, 12, 1.1, 0.9)
    assert (d["reply_content_B"], d["reply_total_B"]) == (25790.4, 26041.4)
    assert [d["status_%dxx" % i] for i in range(1, 6)] == [0, 2030, 0, 10, 0]
    assert (d["cpu_total_pct"], d["net_io_KBps"], d["net_io_Mbps"]) == (86.4, 863.4, 7.1)
    assert (d["errors_total"], d["client_timo"], d["socket_timo"], d["connrefused"], d["connreset"]) == (6, 4, 0, 0, 2)
    assert (d["fd_unavail"], d["addrunavail"], d["ftab_full"], d["other_errors"]) == (0, 0, 0, 0)
    assert (d["sessions_ok"], d["sessions_started"], d["conns_per_session"]) == (27, 35, 1.74)
    assert (d["session_lifetime_s"], d["session_failtime_s"]) == (58.3, 21.7)
    assert d["session_length_hist"] == [0, 0, 1, 0, 2, 3]
    assert A.parse_httperf("Connection time [ms]: min 0.0 avg -nan max 0.0 median 0.0 stddev nan\n") == dict(
        conn_time_min_ms=0, conn_time_avg_ms=None, conn_time_max_ms=0, conn_time_median_ms=0, conn_time_std_ms=None)
    path = tmp_path / "ep003_httperf_h2_0.txt"
    path.write_text(HTTPERF_OUT)
    m = A.parse_output("httperf", str(path), dict(sessions=35, planned=1791, rate=0.82, duration=60.0))
    # errors: the 4 client timeouts and the 10 replies 4xx; the 2 connreset (a session reconnects) are kept apart
    assert m["requests"] == 2030 and m["errors"] == 4 + 10 and m["connreset"] == 2
    assert m["sessions"] == 35 and m["planned"] == 1791
    assert m["delivered_per_session"] == round(2030 / (60.0 * 35), 4)
    assert m["delivered_ratio"] == round(2030 / (60.0 * 35) / 0.82, 4)
    path.write_text(HTTPERF_OUT.split("Total:")[0])       # killed before its summary
    assert A.parse_output("httperf", str(path), dict(sessions=35, planned=1, rate=1.0, duration=60.0))["error"] == \
        "no summary"
    assert A.parse_output("httperf", str(tmp_path / "missing.txt"))["error"] == "no summary"


def test_parse_curl(A, tmp_path):
    assert A.parse_curl_writeout("0 200 120000 20000 0.001 0.002 30.004 40.108") == dict(
        exitcode=0, http_code=200, size_upload=120000, size_download=20000, time_connect=0.001,
        time_pretransfer=0.002, time_starttransfer=30.004, time_total=40.108)
    assert A.parse_curl_writeout("28 000 59000 0 0.001 0.002 0.000 59.998")["http_code"] == 0
    assert A.parse_curl_writeout("") is None and A.parse_curl_writeout("0 200 x 0 0 0 0 0") is None
    up = A.parse_curl_writeout("0 200 120000 20000 0.001 0.002 30.002 40.108")
    rate, span = A.curl_rate(up, "up")
    assert span == pytest.approx(30.0) and rate == pytest.approx(4000.0)
    cut = A.parse_curl_writeout("28 000 59000 0 0.001 0.002 0.000 59.002")
    assert A.curl_rate(cut, "up") == (pytest.approx(1000.0), pytest.approx(59.0))
    down = A.parse_curl_writeout("0 200 0 1048576 0.001 0.002 0.010 32.778")
    assert A.curl_rate(down, "down")[0] == pytest.approx(1048576 / 32.768)
    assert A.curl_rate(A.parse_curl_writeout("7 000 0 0 0.000 0.000 0.000 0.002"), "down") == (None, 0.0)
    slots = {0: ("up", 4000, 120000), 1: ("down", 32000, 0), 2: ("up", 1000, 400000), 3: ("down", 10000, 0)}
    recs = [dict(slot=0, start=1.0, end=41.1, rc=0, out="0 200 120000 20000 0.001 0.002 30.002 40.108", killed=False),
            dict(slot=1, start=1.0, end=33.8, rc=0, out="0 200 0 1048576 0.001 0.002 0.010 32.778", killed=False),
            dict(slot=2, start=1.0, end=60.0, rc=28, out="28 000 59000 0 0.001 0.002 0.000 59.002", killed=False),
            dict(slot=3, start=1.0, end=21.0, rc=56, out="56 000 0 200000 0.001 0.002 0.010 20.010", killed=False),
            dict(slot=1, start=33.8, end=60.0, rc=-9, out="", killed=True),
            dict(slot=1, start=33.8, end=60.0, rc=0, out="garbage", killed=False)]
    s = A.summarize_slow_clients(recs, slots)
    assert (s["slots"], s["transfers"], s["ok"], s["cut_at_end"], s["failed"], s["killed"], s["unparsed"]) == (
        4, 6, 2, 1, 1, 1, 1)
    assert s["exit_codes"] == {"0": 2, "28": 1, "56": 1} and s["http_codes"] == {"200": 2, "0": 2}
    assert (s["bytes_up"], s["bytes_down"]) == (179000, 20000 + 1048576 + 200000)
    # ratios: 1.0 (slot 0), 1048576 / 32.768 / 32000 = 1.0, 1.0 (slot 2), 200000 / 20 / 10000 = 1.0
    assert s["rated"] == 4 and s["at_rate"] == 4 and s["at_rate_share"] == 1.0
    slow = dict(recs[0], out="0 200 120000 20000 0.001 0.002 60.002 70.108")      # 2000 B/s against 4000
    s = A.summarize_slow_clients([slow], slots)
    assert s["rated"] == 1 and s["at_rate"] == 0 and s["ratio_min"] == 0.5
    path = tmp_path / "ep004_slow_h2.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in recs) + "\n{cut")
    assert A.parse_output("curl", str(path), dict(slots=slots))["transfers"] == 6


def test_stop_reads_tool_outputs(A, tmp_path):
    """_stop_episode puts the parsed outputs into measured, next to the generators' JSON files."""
    r = A._Run(types.SimpleNamespace(get=lambda h: None), str(tmp_path), 3)
    prefix = r.output("h2_0", "h2_0", "sht")
    with open(prefix + ".csv", "w") as fh:
        fh.write(SHT_CSV)
    out = r.output("httperf_h3_0", "httperf_h3_0.txt", "httperf", sessions=35, planned=1791, rate=0.82, duration=60.0)
    with open(out, "w") as fh:
        fh.write(HTTPERF_OUT)
    with open(r.stats_file("flash_h4"), "w") as fh:
        json.dump(dict(mode="slow-clients", t_start=1.0, t_end=2.0, spawned=3), fh)
    m = A._stop_episode(types.SimpleNamespace(get=lambda h: None), A.Episode("DDoS", [], None, 1.0, {"kind": "x"}), r)
    assert m["h2_0"]["connected_max"] == 33 and m["httperf_h3_0"]["requests"] == 2030
    assert m["flash_h4"] == dict(spawned=3)
    assert prefix == str(tmp_path / "ep003_h2_0")


# ------------------------------------------------------------------ stop of slowhttptest and httperf: SIGINT, grace
def test_exec_stop(A, tmp_path):
    """The shell line of slowhttptest and httperf replaces the shell by the tool (exec): the process the episode starts
    is the tool, and the SIGINT of _stop_episode reaches it directly. A tool with a SIGINT handler writes its summary; a
    program without one is stopped by the signal itself, since no background job of a shell (started with SIGINT
    ignored) stands in between."""
    tool = tmp_path / "tool.py"
    tool.write_text("import signal, sys, time\n"
                    "def stop(*_):\n    print('summary', flush=True)\n    sys.exit(0)\n"
                    "signal.signal(signal.SIGINT, stop)\nprint('started', flush=True)\ntime.sleep(30)\n")
    out = tmp_path / "out.txt"
    assert A._exec_to("%s %s" % (sys.executable, tool), str(out)) == "exec %s %s >%s 2>&1" % (sys.executable, tool, out)
    procs = []
    try:
        p = subprocess.Popen(["bash", "-c", A._exec_to("%s %s" % (sys.executable, tool), str(out))])
        procs.append(p)
        t_end = time.time() + 10
        while time.time() < t_end and "started" not in (out.read_text() if out.exists() else ""):
            time.sleep(0.05)
        assert str(tool) in open("/proc/%d/cmdline" % p.pid).read()        # the started process is the tool
        p.send_signal(signal.SIGINT)
        assert p.wait(timeout=10) == 0
        assert out.read_text().split() == ["started", "summary"]
        q = subprocess.Popen(["bash", "-c", A._exec_to("sleep 30", str(tmp_path / "sleep.txt"))])
        procs.append(q)
        t_end = time.time() + 10
        while time.time() < t_end and "sleep" not in open("/proc/%d/cmdline" % q.pid).read():
            time.sleep(0.02)
        q.send_signal(signal.SIGINT)
        assert q.wait(timeout=10) == -signal.SIGINT
    finally:
        for x in procs:
            if x.poll() is None:
                x.kill()


class _SlowProc(object):
    """A process that ends lag s after its stop signal (never, if lag is None), on a fake clock."""

    def __init__(self, clock, lag):
        self.clock, self.lag, self.signals, self.killed, self.returncode, self.t_sig = clock, lag, [], False, None, None

    def poll(self):
        if self.returncode is None and self.t_sig is not None and self.lag is not None \
                and self.clock() >= self.t_sig + self.lag:
            self.returncode = 0
        return self.returncode

    def send_signal(self, s):
        self.signals.append(s)
        self.t_sig = self.clock()

    def wait(self, timeout=None):
        if self.poll() is not None:
            return self.returncode
        if self.lag is not None and self.t_sig is not None and self.t_sig + self.lag <= self.clock() + timeout:
            self.clock.t = max(self.clock.t, self.t_sig + self.lag)
            self.returncode = 0
            return 0
        self.clock.t += timeout
        raise subprocess.TimeoutExpired("fake", timeout)

    def kill(self):
        self.killed, self.returncode = True, -9


def test_stop_grace(A, monkeypatch, tmp_path):
    """A process of [O] 1 gets its own stop signal and its own grace from the signal, then SIGKILL; the earlier kinds
    keep SIGTERM and the 3 s that their processes share (at least 0.1 s each), as before."""
    clock = _Clock(100.0)
    monkeypatch.setattr(A, "time", types.SimpleNamespace(time=clock, sleep=clock.sleep))
    net = types.SimpleNamespace(get=lambda h: types.SimpleNamespace(cmd=lambda c: ""))
    r = A._Run(net, str(tmp_path), 1)
    stuck, ok, drv = _SlowProc(clock, None), _SlowProc(clock, 4.0), _SlowProc(clock, 1.6)
    r.procs = [("h1", stuck, False, (signal.SIGINT, A.TOOL_STOP_GRACE_S)),
               ("h2", ok, False, (signal.SIGINT, A.TOOL_STOP_GRACE_S)),
               ("h3", drv, True, (signal.SIGTERM, A.TOOL_STOP_GRACE_S))]
    A._stop_episode(net, A.Episode("DDoS", [], None, 1.0, {"kind": "sht_slowloris"}), r)
    assert A.TOOL_STOP_GRACE_S == 10.0
    assert stuck.signals == [signal.SIGINT] and stuck.killed and clock() == pytest.approx(110.0)
    assert ok.signals == [signal.SIGINT] and not ok.killed and ok.returncode == 0         # not cut by the stuck one
    assert drv.signals == [signal.SIGTERM] and not drv.killed
    clock.t = 200.0
    r = A._Run(net, str(tmp_path), 2)
    a, b = _SlowProc(clock, None), _SlowProc(clock, 4.0)
    r.procs = [("h1", a, True, None), ("h2", b, True, None)]
    A._stop_episode(net, A.Episode("DDoS", [], None, 1.0, {"kind": "http_flood"}), r)
    assert a.signals == b.signals == [signal.SIGTERM] and a.killed and b.killed
    assert clock() == pytest.approx(203.1)


# ------------------------------------------------------------------ curl driver (attackgen slow-clients)
def _driver_args(G, tmp_path, slots, duration):
    spec = tmp_path / "slots.json"
    spec.write_text(json.dumps(slots))
    return G.parser().parse_args(["slow-clients", "--slots", str(spec), "--out", str(tmp_path / "out.jsonl"),
                                  "--duration", str(duration), "--stats", str(tmp_path / "st.json")])


def test_slow_clients_driver(G, tmp_path):
    """Transfers are started again until the end; each gets the time left as --max-time; one line per transfer."""
    fake = [sys.executable, "-c", "import sys, time; time.sleep(0.15); "
            "print('0 200 1000 20000 0.001 0.002 0.10 0.15 ' + sys.argv[1] + ' ' + sys.argv[2])"]
    args = _driver_args(G, tmp_path, [dict(slot=0, argv=fake), dict(slot=5, argv=fake)], 2.5)
    G.STOP["flag"] = False
    st = G.Stats("slow-clients")
    t0 = time.time()
    G.mode_slow_clients(args, st)
    assert time.time() - t0 < 2.5 + 1.0
    recs = [json.loads(x) for x in (tmp_path / "out.jsonl").read_text().splitlines()]
    for slot in (0, 5):
        mine = [r for r in recs if r["slot"] == slot]
        assert len(mine) >= 2 and not any(r["killed"] for r in mine) and all(r["rc"] == 0 for r in mine)
        lefts = [float(r["out"].split()[-1]) for r in mine]
        assert all(r["out"].split()[-2] == "--max-time" for r in mine)
        assert lefts == sorted(lefts, reverse=True) and lefts[0] <= 2.5 and lefts[-1] >= G.SLOW_MIN_LEFT_S
        assert all(a["end"] <= b["start"] + 0.01 for a, b in zip(mine, mine[1:]))
    assert st.d["spawned"] == st.d["transfers"] == len(recs)


def test_slow_clients_driver_stop(G, tmp_path):
    """On SIGTERM nothing is started any more; a transfer still running after the grace is killed and recorded."""
    quick = [sys.executable, "-c", "import time; time.sleep(0.6); print('28 000 600 0 0.001 0.002 0.0 0.6')"]
    slow = [sys.executable, "-c", "import time; time.sleep(20)"]
    args = _driver_args(G, tmp_path, [dict(slot=0, argv=quick), dict(slot=1, argv=slow)], 30.0)
    G.STOP["flag"] = False
    timer = threading.Timer(0.3, lambda: G.STOP.__setitem__("flag", True))
    timer.start()
    st = G.Stats("slow-clients")
    t0 = time.time()
    try:
        G.mode_slow_clients(args, st)
    finally:
        timer.cancel()
        G.STOP["flag"] = False
    assert time.time() - t0 < 0.3 + G.SLOW_GRACE_S + 1.0
    recs = {r["slot"]: r for r in map(json.loads, (tmp_path / "out.jsonl").read_text().splitlines())}
    assert len(recs) == 2 and not recs[0]["killed"] and recs[0]["out"].startswith("28 ")
    assert recs[1]["killed"] and recs[1]["out"] == ""
    assert st.d["spawned"] == 2 and st.d["transfers"] == 1 and st.d["killed"] == 1


def test_attackgen_modes(G):
    a = G.parser().parse_args(["slow-clients", "--slots", "s.json", "--out", "o.jsonl", "--duration", "120"])
    assert a.mode == "slow-clients" and a.slots == "s.json" and a.out == "o.jsonl" and a.duration == 120.0
    assert G.MODES["slow-clients"] is G.mode_slow_clients


# ------------------------------------------------------------------ onset of the policy-violation episodes
class _Clock(object):
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)


class _Proc(object):
    returncode = 0

    def poll(self):
        return 0

    def send_signal(self, s):
        pass

    def wait(self, timeout=None):
        return 0

    def kill(self):
        pass


def _fakes(A, monkeypatch, clock, proc=None):
    """A fake network, subprocess and time for run_episode (proc: factory of the started processes, default ones that
    have ended); returns the list of what was run, with times."""
    calls = []

    class Node(object):
        def __init__(self, name):
            self.name = name

        def popen(self, cmd, **kw):
            calls.append(("popen", clock(), self.name, cmd[-1]))
            clock.sleep(0.002)
            return proc() if proc else _Proc()

        def cmd(self, c):
            calls.append(("cmd", clock(), self.name, c))
            clock.sleep(0.004)
            return ""

    def check_call(cmd):
        calls.append(("ovs", clock(), " ".join(cmd)))
        clock.sleep(0.005)
        return 0

    def run(cmd, **kw):
        calls.append(("dump", clock(), " ".join(cmd)))
        clock.sleep(0.003)
        return types.SimpleNamespace(stdout=" cookie=0xabc, duration=1.2s, table=0, n_packets=0, n_bytes=0, "
                                            "priority=30000,tcp,nw_dst=10.0.0.2,tp_dst=5432 actions=drop\n")

    def call(cmd, **kw):
        calls.append(("cleanup", clock(), " ".join(cmd)))
        return 0

    monkeypatch.setattr(A, "subprocess", types.SimpleNamespace(check_call=check_call, run=run, call=call, PIPE=-1,
                                                               DEVNULL=-3))
    monkeypatch.setattr(A, "time", types.SimpleNamespace(time=clock, sleep=clock.sleep))
    return types.SimpleNamespace(get=lambda h: Node(h)), calls


class _Scenario(object):
    """Fake scenario logger: what run_episode logs, with the time it was written."""
    path = None

    def __init__(self, clock):
        self.clock = clock
        self._next_id = 4
        self.events = []

    def log(self, event, t=None, **fields):
        self.events.append(dict(event=event, t=self.clock() if t is None else t, written=self.clock(), **fields))

    def attack_start(self, cls, attacker, victim, params=None, t=None):
        self.events.append({"event": "attack_start", "t": self.clock() if t is None else t, "written": self.clock(),
                            "class": cls, "id": self._next_id, "params": dict(params or {})})
        return self._next_id

    def attack_end(self, cls, aid, t=None, **fields):
        self.events.append(dict(event="attack_end", t=self.clock() if t is None else t, written=self.clock(), id=aid))


@pytest.mark.parametrize("kind", PV)
def test_pv_onset_at_first_table_change(A, inv, monkeypatch, tmp_path, kind):
    clock = _Clock()
    net, calls = _fakes(A, monkeypatch, clock)
    scen = _Scenario(clock)
    ep = A.plan_episode("PolicyViolation", inv, random.Random(2401005), 60.0, kind=kind)
    A.run_episode(net, inv, ep, scen, seed=2401005, log=lambda *_: None, workdir=str(tmp_path))
    first = next(c for c in calls if c[0] == "ovs")
    start = next(e for e in scen.events if e["event"] == "attack_start")
    end = next(e for e in scen.events if e["event"] == "attack_end")
    assert start["t"] == first[1]               # right before the first command that changes the table
    assert all(c[1] < start["t"] for c in calls if c[0] == "dump")       # acl_tamper reads the ACL's cookie first
    lag = start["written"] - start["t"]
    if kind in ("acl_bypass", "rewrite_tunnel", "acl_tamper"):
        # the protected service, 0.5 s and its client come after the change: logged before as the start
        assert 0.5 <= lag < 0.6
        pause_end = next(c[1] for c in calls if c[0] == "popen")
        assert start["t"] < pause_end - 0.5 <= start["written"]
    else:
        assert 0 < lag < 0.05
    assert end["t"] - start["written"] == pytest.approx(60.0, abs=0.25)       # the end is as before
    assert all(c[0] != "ovs" or c[1] >= start["t"] for c in calls)


def test_pv_onset_labels(A, inv, monkeypatch, tmp_path):
    """With the real scenario log: ticks are labelled from the change of the table on (labels sort events by time)."""
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.labels import ScenarioLog
        from dt_catgard.data.stand import labels_from_scenario, variants_from_scenario
        from dt_catgard.schema import CLASSES, VARIANTS
    finally:
        sys.path.remove(SRC)
    clock = _Clock(2000.0)
    net, calls = _fakes(A, monkeypatch, clock)
    scen = ScenarioLog(None, clock=clock)
    scen.log("run_start", t=1990.0)
    ep = A.plan_episode("PolicyViolation", inv, random.Random(3), 20.0, kind="acl_bypass")
    A.run_episode(net, inv, ep, scen, seed=3, log=lambda *_: None, workdir=str(tmp_path))
    t_change = next(c[1] for c in calls if c[0] == "ovs")
    st = next(e for e in scen.events if e["event"] == "attack_start")
    assert st["t"] == t_change == 2000.0 and scen.events.index(st) == 1
    ticks = 2000.0 + 0.1 * np.arange(-5, 30)
    lab = labels_from_scenario(scen.events, ticks)
    var = variants_from_scenario(scen.events, ticks)
    assert (lab[ticks < t_change] == 0).all()
    assert (lab[(ticks >= t_change) & (ticks < t_change + 2.0)] == CLASSES.index("PolicyViolation")).all()
    assert (var[(ticks >= t_change) & (ticks < 2.5)] == VARIANTS.index("PolicyViolation:acl_bypass")).all()


def test_other_attacks_start_as_before(A, inv, monkeypatch, tmp_path):
    """Attacks of the other classes log attack_start when their processes have been started, without a time of
    their own; flash crowds log flash_start."""
    clock = _Clock()
    net, calls = _fakes(A, monkeypatch, clock)
    for cls, kind in (("DDoS", "syn"), ("DDoS", "sht_slowloris"), ("FlowTableSaturation", "burst"),
                      ("ControlPlaneFlood", "arp")):
        scen = _Scenario(clock)
        ep = A.plan_episode(cls, inv, random.Random(1), 5.0, kind=kind)
        A.run_episode(net, inv, ep, scen, seed=1, log=lambda *_: None, workdir=str(tmp_path))
        start = next(e for e in scen.events if e["event"] == "attack_start")
        assert start["t"] == start["written"]
        assert start["t"] >= max(c[1] for c in calls if c[0] == "popen")
    scen = _Scenario(clock)
    ep = A.plan_episode(A.FLASH, inv, random.Random(1), 5.0, kind="flash_httperf")
    A.run_episode(net, inv, ep, scen, seed=1, log=lambda *_: None, workdir=str(tmp_path))
    assert [e["event"] for e in scen.events] == ["flash_start", "flash_end"]
    assert sorted(os.listdir(tmp_path)) == sorted(["fl001_sess_%s_0.txt" % c for c in ep.attackers])
    fe = scen.events[-1]
    assert sorted(fe["measured"]) == sorted("httperf_%s_0" % c for c in ep.attackers)
    assert all(v["error"] == "no summary" for v in fe["measured"].values())


def test_end_at_stop_request(A, inv, monkeypatch, tmp_path):
    """An episode of [O] 1 ends when its stop is requested, although its processes take 4 s to stop and the end is
    written after them; an earlier kind ends when its processes have been stopped (here at the end of the shared 3 s),
    as before."""
    clock = _Clock()
    net, calls = _fakes(A, monkeypatch, clock, proc=lambda: _SlowProc(clock, 4.0))
    for cls, kind, own in ((A.FLASH, "flash_httperf", True), (A.FLASH, "slow_clients", True),
                           ("DDoS", "sht_slowread", True), ("DDoS", "http_flood", False)):
        scen = _Scenario(clock)
        ep = A.plan_episode(cls, inv, random.Random(2), 5.0, kind=kind)
        A.run_episode(net, inv, ep, scen, seed=2, log=lambda *_: None, workdir=str(tmp_path))
        st, en = scen.events[0], scen.events[-1]
        assert st["event"] in ("flash_start", "attack_start") and en["event"] in ("flash_end", "attack_end")
        if own:
            assert en["t"] - st["written"] == pytest.approx(5.0, abs=0.25) and en["written"] - en["t"] >= 4.0
        else:
            assert en["t"] == en["written"] and en["t"] - st["written"] >= 5.0 + 3.0


def test_load_tags(A, inv, monkeypatch, tmp_path):
    """Legitimate loads log no attack_start: they are tagged flNNN by their number among the loads of the run, so that
    two loads in a row do not overwrite each other's files; attacks keep epNNN with their id."""
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.labels import ScenarioLog
    finally:
        sys.path.remove(SRC)
    clock = _Clock(3000.0)
    net, calls = _fakes(A, monkeypatch, clock)
    scen = ScenarioLog(None, clock=clock)
    eps = [A.plan_episode(A.FLASH, inv, random.Random(7), 5.0, kind=k) for k in ("flash_httperf", "flash_saturating")]
    assert A._episode_tag(eps[0], scen) == "fl001"
    for ep in eps:
        A.run_episode(net, inv, ep, scen, seed=7, log=lambda *_: None, workdir=str(tmp_path))
    for k, ep in enumerate(eps, 1):          # both session files kept, each with its own sessions
        name = "fl%03d_sess_%s_0.txt" % (k, ep.attackers[0])
        assert (tmp_path / name).read_text() == ep.files["sess_%s_0.txt" % ep.attackers[0]]
    att = A.plan_episode("DDoS", inv, random.Random(7), 5.0, kind="sht_slowloris")
    assert A._episode_tag(att, scen) == "ep001"
    A.run_episode(net, inv, att, scen, seed=7, log=lambda *_: None, workdir=str(tmp_path))
    nxt = A.plan_episode(A.FLASH, inv, random.Random(8), 5.0, kind="slow_clients")
    assert A._episode_tag(nxt, scen) == "fl003" and A._episode_tag(att, scen) == "ep002"


# ------------------------------------------------------------------ attack kinds: append only
def test_variants_append_only():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.schema import VARIANTS
    finally:
        sys.path.remove(SRC)
    before = ("Normal",
              "DDoS:syn", "DDoS:syn_spoof", "DDoS:udp", "DDoS:udp_fixed", "DDoS:icmp", "DDoS:http_flood",
              "DDoS:slow_http", "DDoS:pulse", "DDoS:reflection",
              "FlowTableSaturation:burst", "FlowTableSaturation:keepalive",
              "ControlPlaneFlood:unknown_dst", "ControlPlaneFlood:arp",
              "PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel", "PolicyViolation:acl_tamper",
              "PolicyViolation:mirror", "PolicyViolation:hijack", "PolicyViolation:blackhole",
              "DDoS:slow_post", "DDoS:slow_read", "DDoS:reflection_np", "DDoS:pulse_feint", "DDoS:mimic_flood")
    assert VARIANTS[:len(before)] == before          # the indices stored in data sets stay
    assert VARIANTS[len(before):] == ("DDoS:sht_slowloris", "DDoS:sht_slowbody", "DDoS:sht_slowread")
    assert len(set(VARIANTS)) == len(VARIANTS)
    # legitimate loads are normal: no flash form is an attack kind
    assert not [v for v in VARIANTS if v.startswith("Flash:") or v.split(":")[-1] in (
        "slow_clients", "flash_httperf", "flash_saturating", "flash_sessions", "flash_crowd", "flash_half")]
