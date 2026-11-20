"""Article D2, series with unseen variants (docs/article_d2/protocol_unseen.md, section 8, step 1): the plan of d2u, the
unseen kinds and the flash crowd in the planner and in the generator commands, the bounded server's POST body and large
answer (scaled-down times), the new generator modes against a local server, the flash events and the labels."""
import asyncio
import importlib.util
import json
import os
import random
import socket
import subprocess
import sys
import time

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MN = os.path.join(REPO, "stand", "mininet")
SRC = os.path.join(REPO, "src")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(MN, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mods():
    sys.path.insert(0, MN)
    names = ("traffic", "attacks", "run_scenario", "flowgen")
    try:
        out = {n: _load(n) for n in names}
        assert "mininet" not in sys.modules
        yield out
    finally:
        sys.path.remove(MN)
        for n in names:
            sys.modules.pop(n, None)


def _inventory():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.inventory import build_inventory, topology_from_args
        return json.loads(json.dumps(build_inventory(topology_from_args("fig3_1"))))
    finally:
        sys.path.remove(SRC)


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


async def _closed_after(reader, limit):
    t0 = time.monotonic()
    try:
        while True:
            data = await asyncio.wait_for(reader.read(65536), max(0.01, limit - (time.monotonic() - t0)))
            if not data:
                return time.monotonic() - t0
    except asyncio.TimeoutError:
        return None


def test_plan_unseen(mods):
    R, A = mods["run_scenario"], mods["attacks"]
    seen = set()
    for seed in (1601, 1602, 1624, 1699):
        plan, kinds = R.plan_unseen(seed, 30.0)
        assert sorted(kinds) == sorted(k for _, k, _ in R.UNSEEN_EPISODES)
        order = list(R.UNSEEN_EPISODES)
        random.Random(seed).shuffle(order)
        assert kinds == [k for _, k, _ in order]
        t = 30.0
        for (cls, start, d), (c2, k, d2) in zip(plan, order):
            t += 60.0
            assert cls == c2 and abs(start - t) < 1e-6 and d == d2
            t += d
        assert abs(t - 930.0) < 1e-6 and t + 60.0 == R.UNSEEN_RUN_S
        seen.add(tuple(kinds))
    assert len(seen) > 1                                              # the order changes with the seed
    assert len(A.KINDS["DDoS"]) == 9 and not set(A.UNSEEN_KINDS) & set(A.KINDS["DDoS"])


def test_unseen_kinds_and_flash(mods):
    A = mods["attacks"]
    inv = _inventory()
    hosts = set(inv["hosts"])
    for seed in range(30):
        rng = random.Random(seed)
        e = A.plan_episode("DDoS", inv, rng, 120.0, kind="slow_post")
        p = e.params
        assert 1 <= len(e.attackers) <= 3 and e.victim not in e.attackers
        assert 300 <= p["conns"] <= 500 and 20 <= p["open_rate"] <= 100 and 5 <= p["interval_s"] <= 9
        assert 10 ** 5 <= p["content_length"] <= 10 ** 6
        p = A.plan_episode("DDoS", inv, random.Random(seed), 120.0, kind="slow_read").params
        assert 300 <= p["conns"] <= 500 and p["rcvbuf"] == 4096 and p["path"] == "/big"
        e = A.plan_episode("DDoS", inv, random.Random(seed), 60.0, kind="reflection_np")
        assert e.params["port"] in (1900, 11211) and 2 <= len(e.params["reflectors"]) <= 3
        e = A.plan_episode("DDoS", inv, random.Random(seed), 60.0, kind="pulse_feint")
        assert 1 <= len(e.attackers) <= 2 and e.params["dport"] == 5002 and 10000 <= e.params["burst_pps"] <= 30000
        f = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind="flash_crowd")
        assert set(f.attackers) == hosts - {f.victim} and 100 <= f.params["rate_rps"] <= 600
    cmds = A.episode_commands(f, inv, 7)
    assert len(cmds) == len(f.attackers) and all("http-flood" in c for c in cmds)
    for kind, mode in (("slow_post", "slow-post"), ("slow_read", "slow-read"), ("pulse_feint", "pulse-feint"),
                       ("reflection_np", "reflect-req")):
        e = A.plan_episode("DDoS", inv, random.Random(3), 60.0, kind=kind)
        assert any(mode in c for c in A.episode_commands(e, inv, 7)), kind
    # the recorded series draw what they drew before: a plain kind of the attack set is not routed to the new code
    e1 = A.plan_episode("DDoS", inv, random.Random(5), 60.0, kind="slow_http")
    assert e1.params["kind"] == "slow_http" and "content_length" not in e1.params


def test_bounded_server_post_body(mods):
    F = mods["flowgen"]

    async def run():
        port = _free_port()
        st, m = F.Stats(), F.ServerMetrics()
        srv = await F.BoundedHttpServer(st, m, workers=4, backlog=8, header_s=1.0, header_max_s=2.0, min_rate=500.0,
                                        keepalive_s=1.0, body_s=0.4).start("127.0.0.1", port)
        try:
            r, w = await asyncio.open_connection("127.0.0.1", port)                     # whole body: answered
            w.write(b"POST /u HTTP/1.1\r\nHost: x\r\nContent-Length: 10\r\n\r\n0123456789")
            await w.drain()
            head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 2.0)
            assert head.startswith(b"HTTP/1.1 200")
            w.close()
            r, w = await asyncio.open_connection("127.0.0.1", port)                     # body one byte at a time:
            w.write(b"POST /u HTTP/1.1\r\nHost: x\r\nContent-Length: 100000\r\n\r\n")   # closed after body_s
            await w.drain()
            t0 = time.monotonic()
            await asyncio.sleep(0.05)
            assert m.snapshot(time.time())["header"] >= 1                               # still reading the request
            closed = None
            while time.monotonic() - t0 < 3.0:
                try:
                    w.write(b"a")
                    await w.drain()
                except (ConnectionError, OSError):
                    break
                got = await _closed_after(r, 0.1)
                if got is not None:
                    closed = time.monotonic() - t0
                    break
            assert closed is not None and 0.3 <= closed <= 0.8
            w.close()
            assert st.sink["http_requests"] == 1
        finally:
            srv.close()
    asyncio.run(run())


def test_bounded_server_big_answer(mods):
    F = mods["flowgen"]

    async def run():
        port = _free_port()
        st, m = F.Stats(), F.ServerMetrics()
        srv = await F.BoundedHttpServer(st, m, workers=4, backlog=8, keepalive_s=1.0,
                                        write_timeout_s=1.0).start("127.0.0.1", port)
        try:
            r, w = await asyncio.open_connection("127.0.0.1", port)                     # a normal reader gets 1 MB
            w.write(b"GET /big HTTP/1.1\r\nHost: x\r\n\r\n")
            await w.drain()
            head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 2.0)
            assert b"Content-Length: %d" % F.BIG_BYTES in head
            body = await asyncio.wait_for(r.readexactly(F.BIG_BYTES), 5.0)
            assert len(body) == F.BIG_BYTES
            w.close()
            sock = socket.socket()                                                       # a reader that reads nothing:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)                   # given up after 1 s without
            sock.setblocking(False)                                                      # progress, handler busy until
            await asyncio.get_running_loop().sock_connect(sock, ("127.0.0.1", port))
            r, w = await asyncio.open_connection(sock=sock, limit=4096)
            w.write(b"GET /big HTTP/1.1\r\nHost: x\r\n\r\n")
            await w.drain()
            await asyncio.sleep(0.5)
            assert m.busy >= 1 and m.snapshot(time.time())["header"] == 0                # sending, not reading
            t_busy = None
            t0 = time.monotonic()
            while time.monotonic() - t0 < 6.0:
                await asyncio.sleep(0.1)
                if m.busy == 0:
                    t_busy = time.monotonic() - t0
                    break
            assert t_busy is not None and 0.5 <= t_busy <= 4.0
            w.close()
            g = b"GET /x HTTP/1.1\r\nHost: x\r\n\r\n"                                     # GET path as before
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(g)
            await w.drain()
            head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 2.0)
            n = int([x for x in head.split(b"\r\n") if x.lower().startswith(b"content-length:")][0].split(b":")[1])
            assert head + await r.readexactly(n) == F._RESPONSE
            w.close()
        finally:
            srv.close()
    asyncio.run(run())


def _attackgen(args, timeout=30):
    return subprocess.run([sys.executable, os.path.join(MN, "attackgen.py")] + args, capture_output=True, text=True,
                          timeout=timeout)


def test_generator_modes(mods, tmp_path):
    F = mods["flowgen"]
    port = _free_port()
    loop = asyncio.new_event_loop()

    async def serve(stop):
        srv = await F.BoundedHttpServer(F.Stats(), None, workers=16, backlog=32, body_s=20.0).start("127.0.0.1", port)
        await stop.wait()
        srv.close()
    import threading
    stop_box = {}

    def runner():
        asyncio.set_event_loop(loop)
        stop_box["evt"] = asyncio.Event()
        loop.run_until_complete(serve(stop_box["evt"]))
    th = threading.Thread(target=runner, daemon=True)
    th.start()
    time.sleep(0.5)
    try:
        s1 = tmp_path / "post.json"
        _attackgen(["slow-post", "--stats", str(s1), "--dst", "127.0.0.1", "--port", str(port), "--conns", "3",
                    "--open-rate", "10", "--interval", "0.2", "--content-length", "1000", "--duration", "2"])
        d = json.load(open(s1))
        assert d.get("connections", 0) >= 3 and d.get("body_bytes", 0) >= 3, d
        s2 = tmp_path / "read.json"
        _attackgen(["slow-read", "--stats", str(s2), "--dst", "127.0.0.1", "--port", str(port), "--conns", "2",
                    "--gap-min", "0.1", "--gap-max", "0.2", "--duration", "2"])
        d = json.load(open(s2))
        assert d.get("connections", 0) >= 2 and 0 < d.get("read_bytes", 0) < (1 << 20), d
    finally:
        loop.call_soon_threadsafe(stop_box["evt"].set)
        th.join(5)
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    u.bind(("127.0.0.1", 0))
    s3 = tmp_path / "pulse.json"
    _attackgen(["pulse-feint", "--stats", str(s3), "--dst", "127.0.0.1", "--dport", str(u.getsockname()[1]),
                "--burst-rate", "2000", "--period-min", "0.2", "--period-max", "0.4", "--on-min", "0.05",
                "--on-max", "0.1", "--duration", "2"])
    u.close()
    d = json.load(open(s3))
    assert d.get("bursts", 0) >= 4 and d.get("packets", 0) > 0, d


def test_flash_events_and_labels():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.labels import ScenarioLog
        from dt_catgard.data.stand import labels_from_scenario, variants_from_scenario
        from dt_catgard.schema import VARIANTS
        log = ScenarioLog(None)
        log.log("flash_start", t=10.0, server="h1", clients=["h2"], params={})
        log.log("flash_end", t=20.0, server="h1")
        aid = log.attack_start("DDoS", ["h2"], "h3", {"kind": "slow_post"}, t=30.0)
        log.attack_end("DDoS", aid, t=40.0)
        t = np.arange(0.0, 50.0, 1.0)
        lab = labels_from_scenario(log.events, t)
        assert (lab[(t >= 10) & (t < 20)] == 0).all() and (lab[(t >= 30) & (t < 40)] == 1).all()
        var = variants_from_scenario(log.events, t)
        assert (var[(t >= 30) & (t < 40)] == VARIANTS.index("DDoS:slow_post")).all()
        # append only: the indices stored in data sets stay (the random series appends DDoS:mimic_flood after these)
        assert VARIANTS[19] == "PolicyViolation:blackhole" and VARIANTS[20:24] == (
            "DDoS:slow_post", "DDoS:slow_read", "DDoS:reflection_np", "DDoS:pulse_feint")
    finally:
        sys.path.remove(SRC)
