"""Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10): stand/scripts/o2_agent.py. The grid of
section 10 and its order, the arguments, the clients against a small HTTP server on the loopback (a few connections from
127.0.0.1-127.0.0.4, closed with RST), one cell of the agent svcstate.py (the file of tag d2r) and of a stand-in
collector, the record of a cell and the conditions. No sudo, no Mininet; the real measurement is not run here."""
import collections
import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "stand", "scripts")
AGENT = os.path.join(SCRIPTS, "o2_agent.py")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def A():
    saved = list(sys.path)
    try:
        yield _load("o2_agent")
    finally:
        sys.path[:] = saved
        sys.modules.pop("o2_agent", None)


def _run(*args, env=None, timeout=60):
    return subprocess.run([sys.executable, "-I", AGENT] + list(args), capture_output=True, text=True, env=env,
                          timeout=timeout)


def _blocks(cells):
    out = []
    for c in cells:
        key = (c["rep"], c["n"], c["placement"], c["collector"])
        if not out or out[-1][0] != key:
            out.append((key, []))
        out[-1][1].append(c)
    return out


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


# ----------------------------------------------------------------------------------------------------- the grid
def test_grid_main_order(A):
    cells = A.grid("main")
    assert len(cells) == 5 * 4 * 2 * 3
    assert [c["rep"] for c in cells] == sorted(c["rep"] for c in cells)              # repeats outermost
    for rep in (1, 2, 3):
        rc = [c for c in cells if c["rep"] == rep]
        assert [c["n"] for c in rc] == sorted(c["n"] for c in rc)                    # N ascending
    blocks = _blocks(cells)
    assert len(blocks) == 30 and all(len(b) == 4 for _, b in blocks)
    for (rep, n, place, coll), b in blocks:
        assert sorted(c["hz"] for c in b) == [1, 2, 5, 10] and coll == "svcstate"
    assert [k[2] for k, _ in blocks[:2]] == ["service", "other"]                    # placements in order within N
    assert all(c["seconds"] == 60.0 and c["port"] == {"service": 8000, "other": 8010}[c["placement"]] for c in cells)
    cnt = collections.Counter((c["n"], c["hz"], c["placement"]) for c in cells)
    assert len(cnt) == 40 and set(cnt.values()) == {3}
    assert {c["n"] for c in cells} == {0, 1_000, 10_000, 50_000, 100_000}
    assert len({tuple(c["hz"] for c in b) for _, b in blocks}) > 1                  # the order is drawn
    assert A.grid("main") == cells                                                  # with a fixed seed
    assert A.grid("main", seed=A.SEED + 1) != cells


def test_grid_collectors_keep_the_agent_order(A):
    both = A.grid("main", ("svcstate", "srvext"))
    assert len(both) == 240
    assert [c for c in both if c["collector"] == "svcstate"] == A.grid("main")
    keys = [k for k, _ in _blocks(both)]
    for i in range(0, len(keys), 2):
        assert keys[i][:3] == keys[i + 1][:3] and (keys[i][3], keys[i + 1][3]) == ("svcstate", "srvext")


def test_grid_netns_and_check(A):
    ns = A.grid("netns")
    assert len(ns) == 3 * 4 * 3
    assert {c["n"] for c in ns} == {0, 1_000, 10_000} and {c["placement"] for c in ns} == {"service"}
    chk = A.grid("main", check=True)
    assert len(chk) == 2 * 4 * 2 and {c["n"] for c in chk} == {0, 200}
    assert {c["seconds"] for c in chk} == {5.0} and {c["rep"] for c in chk} == {1}
    chk = A.grid("netns", check=True)
    assert len(chk) == 2 * 4 and {c["placement"] for c in chk} == {"service"} and {c["seconds"] for c in chk} == {5.0}
    for bad in (dict(part="nope"), dict(part="main", collectors=("svcstate",) * 2),
                dict(part="main", collectors=("other",)), dict(part="main", collectors=())):
        with pytest.raises(ValueError):
            A.grid(**bad)


def test_plan_and_ports_cli(A):
    r = _run("plan", "--part", "main")
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().split("\n")
    assert lines == A.plan_lines(A.grid("main"))
    rows = [ln.split("\t") for ln in lines]
    assert len(rows) == 120 and all(len(x) == 7 for x in rows)
    assert rows[0][:5] == ["1", "0", "service", "8000", "svcstate"] and rows[0][6] == "60"
    r = _run("plan", "--part", "netns", "--collectors", "svcstate,srvext")
    assert len(r.stdout.strip().split("\n")) == 72
    r = _run("plan", "--part", "nope")
    assert r.returncode != 0 and "invalid choice" in r.stderr
    assert _run("ports").stdout.split() == ["8000", "8010"]


def test_argument_parsing(A):
    p = A.build_parser()
    a = p.parse_args(["cell", "--collector", "svcstate", "--hz", "10", "--seconds", "60", "--dir", "x"])
    assert (a.port, a.hz, a.seconds, a.mn, a.access_log) == (8000, 10.0, 60.0, A.MN, "")
    a = p.parse_args(["clients", "--n", "100000", "--port", "8010", "--ready", "r.json"])
    assert (a.n, a.port, a.addrs, a.dst, a.timeout) == (100_000, 8010, ",".join(A.ADDRS), "127.0.0.1", 10.0)
    a = p.parse_args(["plan", "--collectors", "svcstate,srvext", "--check"])
    assert (a.part, a.collectors, a.check) == ("main", ("svcstate", "srvext"), True)
    bad = (["cell", "--collector", "nope", "--hz", "1", "--seconds", "1", "--dir", "x"],
           ["cell", "--collector", "svcstate", "--hz", "0", "--seconds", "1", "--dir", "x"],
           ["cell", "--collector", "svcstate", "--hz", "1", "--seconds", "-1", "--dir", "x"],
           ["clients", "--n", "-1", "--port", "8000", "--ready", "r"],
           ["clients", "--n", "1", "--port", "70000", "--ready", "r"],
           ["plan", "--part", "x"], ["plan", "--collectors", "svcstate,svcstate"], ["record", "--dir", "d"], [])
    for argv in bad:
        with pytest.raises(SystemExit):
            p.parse_args(argv)
    assert A.parse_kv(["a=1", "b=2.5", "c=x y", "d=", "e=TCP: inuse 1"]) == dict(a=1, b=2.5, c="x y", d=None,
                                                                              e="TCP: inuse 1")
    with pytest.raises(SystemExit):
        A.parse_kv(["novalue"])
    with pytest.raises(ValueError):
        A.open_connections(len(A.ADDRS) * A.PORTS_PER_ADDR + 1, 9)


def test_measures_of_the_runner(A):
    pre, post = "cpu  100 0 100 800 0 0 0 0 0 0", "cpu  150 0 150 900 0 0 0 0 0 0"
    assert A.busy_pct(pre, post) == 50.0
    assert A.busy_pct(pre, pre) is None and A.busy_pct(None, post) is None
    assert A.parse_loadavg("0.50 0.40 0.30 2/1000 12345") == dict(load1=0.5, load5=0.4, load15=0.3, running=2,
                                                                  tasks=1000)
    assert A.parse_sockstat("TCP: inuse 5 orphan 0 tw 1 alloc 7 mem 2") == dict(inuse=5, orphan=0, tw=1, alloc=7,
                                                                                 mem=2)
    assert A.parse_sockstat(None) is None and A.parse_loadavg("") is None
    assert A.cost_pct(dict(cpu_user_s=0.3, cpu_sys_s=0.12, wall_s=6.0)) == pytest.approx(7.0)


# ------------------------------------------------------------------------------------------------------ clients
class TinyServer:
    """Accepts on 127.0.0.1:<port>, answers each request head with 204 and keeps the connection."""

    def __init__(self):
        self.ls = socket.socket()
        self.ls.bind(("127.0.0.1", 0))
        self.ls.listen(64)
        self.ls.settimeout(0.2)
        self.port = self.ls.getsockname()[1]
        self.conns, self.peers = [], []
        self.stop = False
        self.th = threading.Thread(target=self.loop, daemon=True)
        self.th.start()

    def loop(self):
        while not self.stop:
            try:
                c, peer = self.ls.accept()
            except OSError:
                continue
            c.settimeout(5.0)
            head = b""
            while b"\r\n\r\n" not in head:
                head += c.recv(4096)
            c.sendall(b"HTTP/1.1 204 No Content\r\nConnection: keep-alive\r\n\r\n")
            self.conns.append(c)
            self.peers.append(peer[0])

    def close(self):
        self.stop = True
        self.th.join(2.0)
        self.ls.close()
        for c in self.conns:
            c.close()


def test_clients_open_hold_and_reset(tmp_path):
    srv = TinyServer()
    ready = str(tmp_path / "clients.json")
    proc = subprocess.Popen([sys.executable, "-I", AGENT, "clients", "--n", "6", "--port", str(srv.port),
                             "--ready", ready], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        for _ in range(200):
            if os.path.exists(ready):
                break
            time.sleep(0.05)
        st = json.load(open(ready))
        assert (st["requested"], st["established"], st["failed"]) == (6, 6, 0)
        assert st["per_addr"] == {"127.0.0.1": 2, "127.0.0.2": 2, "127.0.0.3": 1, "127.0.0.4": 1}
        assert st["pid"] == proc.pid == int(open(ready + ".pid").read())
        assert st["nofile"][0] == min(1_048_576, st["nofile"][1])
        assert sorted(srv.peers) == sorted(["127.0.0.1"] * 2 + ["127.0.0.2"] * 2 + ["127.0.0.3", "127.0.0.4"])
        time.sleep(0.3)
        assert proc.poll() is None                      # holds the connections
        proc.send_signal(signal.SIGTERM)
        out, err = proc.communicate(timeout=10)
        assert proc.returncode == 0, err
        assert json.loads(out.strip().split("\n")[-1])["closed"] == 6
        for c in srv.conns:                             # closed with RST: no TIME_WAIT is left
            with pytest.raises(ConnectionResetError):
                c.recv(1)
    finally:
        if proc.poll() is None:
            proc.kill()
        srv.close()


def test_clients_count_failures_and_stop(tmp_path):
    port = _free_port()                                 # nobody listens: every attempt is refused
    ready = str(tmp_path / "c.json")
    proc = subprocess.Popen([sys.executable, "-I", AGENT, "clients", "--n", "3", "--port", str(port), "--ready", ready],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        for _ in range(200):
            if os.path.exists(ready):
                break
            time.sleep(0.05)
        st = json.load(open(ready))
        assert st["established"] == 0 and st["failed"] == 100 and st["errors"] == {"ECONNREFUSED": 100}
        proc.send_signal(signal.SIGINT)
        proc.communicate(timeout=10)
        assert proc.returncode == 0
    finally:
        if proc.poll() is None:
            proc.kill()


# --------------------------------------------------------------------------------------------------------- cell
def test_cell_of_the_agent(tmp_path, A):
    port = _free_port()
    ls = socket.socket()
    ls.bind(("127.0.0.1", port))
    ls.listen(8)
    cl = [socket.create_connection(("127.0.0.1", port)) for _ in range(3)]
    acc = [ls.accept()[0] for _ in range(3)]
    try:
        d = tmp_path / "cell"
        r = _run("cell", "--collector", "svcstate", "--hz", "10", "--seconds", "0.6", "--port", str(port),
                 "--dir", str(d))
        assert r.returncode == 0, r.stderr
        res = json.load(open(d / "result.json"))
    finally:
        for s in cl + acc + [ls]:
            s.close()
    assert res["ticks_source"] == "summary" and res["exception"] is None and res["rc"] == 0
    assert res["sha256"] == A.SVCSTATE_D2R_SHA256 and res["svcstate_d2r"] is True
    assert res["file"] == "stand/mininet/svcstate.py"
    assert res["every_s"] == pytest.approx(0.1) and res["every_s_after"] == pytest.approx(0.1)
    s, w = res["summary"], res["wrapper"]
    # the cost is the call of main() alone; the agent's own summary (the cross-check) also counts the start of the
    # interpreter and the imports, which are many times the work of 0.6 s at 10 Hz
    assert res["cost_pct"] == pytest.approx(100.0 * (w["cpu_user_s"] + w["cpu_sys_s"]) / w["wall_s"], abs=0.05)
    assert res["cost_summary_pct"] == pytest.approx(round(A.cost_pct(s), 4))
    assert w["cpu_before_main_s"] > 0 and w["cpu_process_s"] >= w["cpu_before_main_s"]
    assert res["cost_summary_pct"] > res["cost_pct"]
    assert 3 <= res["ticks"] <= 8 and res["errors"] == 0 and res["ticks"] == s["ticks"]
    assert res["achieved_hz"] == pytest.approx(s["ticks"] / w["wall_s"], rel=1e-3)      # wall_s rounded to 0.1 ms
    assert res["wall_s"] == pytest.approx(w["wall_s"], abs=1e-3) and abs(res["wall_s"] - s["wall_s"]) < 0.05
    assert res["records"]["records"] == res["ticks"] and res["records"]["error_records"] == 0
    assert res["records"]["est_median"] == 3.0          # the accepted sockets of the port, not the clients' halves
    assert res["records"]["count_field"] == "established"
    assert res["argv"][-2] == "--until" and "--port" in res["argv"]
    assert (d / "svcstate.jsonl").exists() and (d / "svcstate_summary.json").exists()


STAND_IN = '''
import argparse, json, time
EVERY_S = 0.1
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out"); ap.add_argument("--summary"); ap.add_argument("--port", type=int)
    ap.add_argument("--until", type=float); ap.add_argument("--extra", default=None)
    a, _rest = ap.parse_known_args(argv)
    with open(a.out, "w") as fh:
        fh.write(json.dumps({"t": time.time(), "error": "first sample failed"}) + "\\n")
        while time.time() < a.until:
            time.sleep(EVERY_S)
            fh.write(json.dumps({"t": time.time(), "open": 0, "extra": a.extra}) + "\\n")
    return 0
'''


def test_cell_of_a_collector_without_summary(tmp_path):
    mn = tmp_path / "mn"
    mn.mkdir()
    (mn / "srvext.py").write_text(STAND_IN)
    env = dict(os.environ, O2_SRVEXT_ARGS="--extra {access_log}")
    d = tmp_path / "cell"
    r = _run("cell", "--collector", "srvext", "--hz", "20", "--seconds", "0.5", "--dir", str(d), "--mn", str(mn),
             "--access-log", "/x/access.log", env=env)
    assert r.returncode == 0, r.stderr
    res = json.load(open(d / "result.json"))
    assert res["summary"] is None and res["cost_summary_pct"] is None and res["ticks_source"] == "records"
    assert res["every_s_after"] == pytest.approx(0.05) and res["argv"][-2:] == ["--extra", "/x/access.log"]
    assert res["records"]["count_field"] == "open" and res["records"]["est_median"] == 0.0
    assert res["errors"] == 1 and res["ticks"] == res["records"]["records"] >= 5
    w = res["wrapper"]
    assert res["cost_pct"] == pytest.approx(100.0 * (w["cpu_user_s"] + w["cpu_sys_s"]) / w["wall_s"], abs=0.05)
    assert res["achieved_hz"] == pytest.approx(res["ticks"] / w["wall_s"], rel=1e-3)
    assert "svcstate_d2r" not in res
    env.pop("O2_SRVEXT_ARGS")                           # default: the holder's (empty) access log
    r = _run("cell", "--collector", "srvext", "--hz", "20", "--seconds", "0.2", "--dir", str(tmp_path / "c2"),
             "--mn", str(mn), "--access-log", "/x/access.log", env=env)
    assert r.returncode == 0, r.stderr
    assert json.load(open(tmp_path / "c2" / "result.json"))["argv"][-2:] == ["--access-log", "/x/access.log"]


def test_cell_skips_a_missing_or_foreign_collector(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    r = _run("cell", "--collector", "srvext", "--hz", "1", "--seconds", "1", "--dir", str(tmp_path / "a"),
             "--mn", str(empty))
    assert r.returncode == 0
    res = json.load(open(tmp_path / "a" / "result.json"))
    assert "absent" in res["skipped"] and "cost_pct" not in res
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    (foreign / "srvext.py").write_text("def main(argv=None):\n    return 0\n")
    _run("cell", "--collector", "srvext", "--hz", "1", "--seconds", "1", "--dir", str(tmp_path / "b"),
         "--mn", str(foreign))
    res = json.load(open(tmp_path / "b" / "result.json"))
    assert "EVERY_S" in res["skipped"] and "sha256" in res


# ------------------------------------------------------------------------------------------ record, conditions
def test_record_merges_and_appends(tmp_path, A, capsys):
    d, j = tmp_path / "cells" / "r1_n1000_service_svcstate_f10", tmp_path / "cells.jsonl"
    d.mkdir(parents=True)
    (d / "result.json").write_text(json.dumps(dict(cost_pct=1.25, hz=10.0, ticks=600, errors=0)))
    args = ["record", "--dir", str(d), "--jsonl", str(j), "part=main", "check=0", "rep=1", "n=1000", "hz=10",
            "placement=service", "est_pre=1000", "est_post=999", "stat_pre=cpu  100 0 100 800 0 0 0 0 0 0",
            "stat_post=cpu  150 0 150 900 0 0 0 0 0 0", "load_pre=0.50 0.40 0.30 2/1000 12345",
            "sockstat_pre=TCP: inuse 5 orphan 0 tw 1 alloc 7 mem 2", "sockstat_post="]
    assert A.main(args) == 0
    assert "cost 1.25 %" in capsys.readouterr().out
    rows = [json.loads(x) for x in open(j)]
    assert len(rows) == 1
    r = rows[0]
    assert (r["n"], r["hz"], r["rep"], r["check"], r["est_pre"], r["est_post"]) == (1000, 10, 1, 0, 1000, 999)
    assert r["machine_busy_pct"] == 50.0 and "stat_pre" not in r and r["load_pre"]["load1"] == 0.5
    assert r["sockstat_pre"]["tw"] == 1 and r["sockstat_post"] is None and r["cell"] == d.name
    assert json.load(open(d / "result.json"))["machine_busy_pct"] == 50.0
    s = tmp_path / "cells" / "skipped"
    A.main(["record", "--dir", str(s), "--jsonl", str(j), "--skipped", "clients not ready", "n=10000"])
    rows = [json.loads(x) for x in open(j)]
    assert len(rows) == 2 and rows[1]["skipped"] == "clients not ready" and rows[1]["n"] == 10000


def test_conditions(tmp_path, A):
    out = tmp_path / "cond.json"
    r = _run("conditions", "--out", str(out), "part=main", "check=1", "namespace=")
    assert r.returncode == 0, r.stderr
    c = json.load(open(out))
    assert (c["part"], c["check"], c["namespace"]) == ("main", 1, None)
    assert set(c["sysctl"]) == {"net.ipv4.tcp_ehash_entries", "net.ipv4.tcp_child_ehash_entries", "net.core.somaxconn",
                                "net.ipv4.ip_local_port_range", "fs.nr_open"}
    assert c["svcstate_d2r"] is True and c["code"]["stand/scripts/o2_agent.py"]
    assert set(c["gpu"]["services"]) == set(A.GPU_SERVICES) and isinstance(c["netns_inode"], int)
    assert c["loadavg"]["load1"] >= 0 and len(c["nofile"]) == 2
