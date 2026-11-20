"""Article D2, realism pilot (docs/article_d2/protocol_pilot.md, section 7, step 2): the plan of episodes with lengths, the
bounded HTTP server (handlers, listen queue, header timeout with extension, KeepAliveTimeout; scaled-down times), the
sock_diag reader of the service channel S against a known socket, the /proc counters and the GET journal."""
import asyncio
import importlib.util
import os
import socket
import sys
import time

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MN = os.path.join(REPO, "stand", "mininet")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(MN, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mods():
    sys.path.insert(0, MN)
    names = ("traffic", "attacks", "run_scenario", "flowgen", "svcstate")
    try:
        out = {n: _load(n) for n in names}
        assert "mininet" not in sys.modules
        yield out
    finally:
        sys.path.remove(MN)
        for n in names:
            sys.modules.pop(n, None)


def test_plan_with_lengths(mods):
    R = mods["run_scenario"]
    plan, kinds = R.plan_from_episodes("DDoS:slow_http@120,DDoS:http_flood@60,DDoS:slow_http@120,DDoS:syn@60",
                                       30.0, 90.0, 30.0)
    assert plan == [("DDoS", 120.0, 120.0), ("DDoS", 330.0, 60.0), ("DDoS", 480.0, 120.0), ("DDoS", 690.0, 60.0)]
    assert kinds == ["slow_http", "http_flood", "slow_http", "syn"]
    plan, kinds = R.plan_from_episodes("DDoS:udp,PolicyViolation:hijack", 30.0, 20.0, 40.0)   # the old form
    assert plan == [("DDoS", 50.0, 40.0), ("PolicyViolation", 110.0, 40.0)] and kinds == ["udp", "hijack"]


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


GET = b"GET /index.html HTTP/1.1\r\nHost: x\r\n\r\n"


async def _read_response(reader, timeout):
    head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout)
    n = int([l for l in head.split(b"\r\n") if l.lower().startswith(b"content-length:")][0].split(b":")[1])
    await asyncio.wait_for(reader.readexactly(n), timeout)


async def _closed_after(reader, limit):
    """Seconds until the server closes the connection (read returns b""), or None within limit."""
    t0 = time.monotonic()
    try:
        while True:
            data = await asyncio.wait_for(reader.read(65536), max(0.01, limit - (time.monotonic() - t0)))
            if not data:
                return time.monotonic() - t0
    except asyncio.TimeoutError:
        return None


def test_bounded_server_handlers_and_queue(mods):
    F = mods["flowgen"]

    async def run():
        port = _free_port()
        st, m = F.Stats(), F.ServerMetrics()
        srv = await F.BoundedHttpServer(st, m, workers=8, backlog=7, header_s=5.0, header_max_s=10.0,
                                        keepalive_s=5.0).start("127.0.0.1", port)
        try:
            idle = [await asyncio.open_connection("127.0.0.1", port) for _ in range(8)]   # hold all eight handlers
            await asyncio.sleep(0.3)
            assert m.busy == 8 and m.snapshot(time.time())["header"] == 8                 # all at once, not one
            r3, w3 = await asyncio.open_connection("127.0.0.1", port)                   # waits in the listen queue
            w3.write(GET)
            await w3.drain()
            with pytest.raises(asyncio.TimeoutError):
                await _read_response(r3, 0.4)
            S = mods["svcstate"]
            socks = S.tcp_sockets(port)
            listen = [x for x in socks if x[0] == 10]
            assert listen and listen[0][2] == 7                                          # the queue limit
            for _r, w in idle:
                w.close()
            await _read_response(r3, 2.0)                                                # served once a handler frees
            w3.close()
            assert st.sink["http_requests"] == 1

            async def client():                                                          # 24 clients on 8 handlers
                r, w = await asyncio.open_connection("127.0.0.1", port)
                w.write(b"GET / HTTP/1.1\r\nConnection: close\r\n\r\n")
                await w.drain()
                await _read_response(r, 3.0)
                w.close()
            t0 = time.monotonic()
            await asyncio.gather(*[client() for _ in range(24)])
            assert time.monotonic() - t0 < 3.0 and st.sink["http_requests"] == 25
            await asyncio.sleep(0.2)
            assert m.busy == 0
        finally:
            srv.close()
    asyncio.run(run())


def test_bounded_server_timeouts(mods):
    F = mods["flowgen"]

    async def run():
        port = _free_port()
        st = F.Stats()
        srv = await F.BoundedHttpServer(st, None, workers=4, backlog=8, header_s=0.3, header_max_s=0.6, min_rate=500.0,
                                        keepalive_s=0.2).start("127.0.0.1", port)
        try:
            r, w = await asyncio.open_connection("127.0.0.1", port)                     # nothing sent: closed at 0.3 s
            t = await _closed_after(r, 2.0)
            assert t is not None and 0.2 <= t <= 0.5
            w.close()
            r, w = await asyncio.open_connection("127.0.0.1", port)                     # a slow header: +0.3 s per
            t0 = time.monotonic()                                                       # 150 bytes, never past 0.6 s
            closed = None
            while time.monotonic() - t0 < 2.0:
                try:
                    w.write(b"X-a: " + b"b" * 145)
                    await w.drain()
                except (ConnectionError, OSError):
                    break
                got = await _closed_after(r, 0.1)
                if got is not None:
                    closed = time.monotonic() - t0
                    break
            assert closed is not None and 0.45 <= closed <= 0.85
            w.close()
            r, w = await asyncio.open_connection("127.0.0.1", port)                     # kept alive at most 0.2 s
            w.write(GET)
            await w.drain()
            await _read_response(r, 1.0)
            t = await _closed_after(r, 2.0)
            assert t is not None and 0.1 <= t <= 0.4
            w.close()
        finally:
            srv.close()
    asyncio.run(run())


def test_sock_diag_reads_a_known_socket(mods):
    S = mods["svcstate"]
    port = _free_port()
    ls = socket.socket()
    ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    ls.bind(("127.0.0.1", port))
    ls.listen(77)
    c = socket.create_connection(("127.0.0.1", port))
    a, _ = ls.accept()
    c.sendall(b"y" * 12345)
    got = 0
    while got < 12345:
        got += len(a.recv(65536))
    try:
        socks = S.tcp_sockets(port)
        est = [x for x in socks if x[0] == 1]
        lis = [x for x in socks if x[0] == 10]
        assert len(est) == 1 and est[0][4] == 12345 and est[0][3] is not None
        assert len(lis) == 1 and lis[0][2] == 77
        rec, cnt = S.sample(port, S.proc_counters())
        assert rec["states"]["established"] == 1 and rec["listen_max"] == 77 and rec["bytes_received_p50"] == 12345
        assert set(rec["inc"]) == {"TcpExt.ListenOverflows", "TcpExt.ListenDrops", "TcpExt.TCPTimeouts",
                                   "Tcp.RetransSegs", "Udp.NoPorts", "Icmp.OutDestUnreachs"}
        assert all(isinstance(v, int) for v in cnt.values())
    finally:
        a.close()
        c.close()
        ls.close()


def test_sock_diag_kernel_filter(mods):
    """The kernel filter (INET_DIAG_BC_S_EQ) keeps only the port's sockets and TIME_WAIT is not dumped."""
    S = mods["svcstate"]
    p1, p2 = _free_port(), _free_port()
    keep = []
    for p in (p1, p2):
        ls = socket.socket()
        ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        ls.bind(("127.0.0.1", p))
        ls.listen(5)
        c = socket.create_connection(("127.0.0.1", p))
        a, _ = ls.accept()
        keep += [ls, c, a]
    tw_l = socket.socket()                                    # a server-side socket closed first goes to TIME_WAIT
    tw_l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tw_l.bind(("127.0.0.1", 0))
    tw_l.listen(1)
    tw_port = tw_l.getsockname()[1]
    tw_c = socket.create_connection(("127.0.0.1", tw_port))
    tw_a, _ = tw_l.accept()
    tw_a.close()
    tw_c.recv(10)
    tw_c.close()
    time.sleep(0.1)
    try:
        f1 = S.tcp_sockets(p1)
        u1 = S.tcp_sockets(p1, kernel_filter=False)
        assert sorted(x[:3] for x in f1) == sorted(x[:3] for x in u1)
        assert sorted(x[0] for x in f1) == [1, 10]            # one established, one listening; nothing of p2
        assert all(x[0] != 6 for x in S.tcp_sockets(tw_port, kernel_filter=False))
    finally:
        for s in keep + [tw_l]:
            s.close()


def test_get_journal(mods, tmp_path):
    F = mods["flowgen"]

    async def run():
        port = _free_port()
        path = tmp_path / "req.csv"
        fh = open(path, "w")
        st = F.Stats(fh)
        srv = await asyncio.start_server(lambda r, w: F._http_sink(r, w, st), "127.0.0.1", port)
        try:
            await F.http_flow({"dst": "127.0.0.1", "duration": 1.5, "rate_bps": 160000.0}, st, port)
            with pytest.raises(Exception):
                await F.http_flow({"dst": "127.0.0.1", "duration": 1.0}, st, _free_port())   # nobody listens
        finally:
            srv.close()
            fh.close()
        rows = [l.split(",") for l in open(path).read().splitlines()]
        ok = [r for r in rows if r[2] == "1"]
        bad = [r for r in rows if r[2] == "0"]
        assert len(ok) >= 2 and all(float(r[3]) >= 0 for r in ok)
        assert len(bad) == 1 and bad[0][4].startswith("connect:") and bad[0][3] == ""
    asyncio.run(run())


def test_server_metrics_snapshot(mods):
    F = mods["flowgen"]
    m = F.ServerMetrics()
    now = time.time()
    m.conns = {1: ["header", now - 6.0], 2: ["header", now - 1.0], 3: ["idle", now - 9.0], 4: ["respond", now]}
    m.busy = 4
    m.done.append((now - 2.0, 1.0))                                   # older than 1 s: dropped (records come in order)
    for s in (0.001, 0.002, 0.010):
        m.done.append((now - 0.5, s))
    snap = m.snapshot(now)
    assert snap == {"open": 4, "header": 2, "header_gt_keepalive": 1, "busy": 4, "done_1s": 3, "p95_ms": 10.0}
