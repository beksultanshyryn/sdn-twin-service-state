"""Per-host traffic agent of the testbed (standard library only, Python >= 3.8).

One process per Mininet host, started in the host's network namespace by
traffic.TrafficRunner. It is at the same time
  * a sink: TCP (discard), UDP (discard) and HTTP/1.1 (fixed body, keep-alive) servers;
  * a source: the host's part of the seeded flow schedule, one asyncio task per flow:
      tcp  -- one TCP connection sending at the flow's rate (token bucket) for its duration;
      udp  -- UDP datagrams at the flow's rate;
      http -- one keep-alive connection with a GET of HTTP_BODY bytes every HTTP_INTERVAL s;
      ping -- `ping -i 0.2` for the flow's duration (ICMP needs a raw socket: system ping).

Why not iperf3 / curl per flow (as first planned): an iperf3 server serves one test at a
time, and one process per flow does not scale to 50-700 new flows/s with up to 42 000
concurrent flows (table 2.4); one asyncio process per host does.

    python3 flowgen.py --bind 10.0.0.1 --schedule sched_h1.json --t0 1728374600.0 \
        --stats stats_h1.json            # source + sink, until SIGTERM or --until
    python3 flowgen.py --bind 10.0.0.1   # sink only

Schedule file: JSON list of {"start": s after t0, "duration": s, "dst": "10.0.0.3",
"kind": "tcp"|"udp"|"http"|"ping", "rate_bps": float}.

Article D2, realism pilot (docs/article_d2/protocol_pilot.md), all off unless asked for:
  --http-server bounded  the HTTP sink is a bounded server after Apache 2.4 prefork with its defaults:
                         BOUNDED_WORKERS handlers that each accept and hold one connection, a listen queue of
                         BOUNDED_BACKLOG, the header timeout of mod_reqtimeout (header=20-40,MinRate=500) and
                         KeepAliveTimeout; --http-server current keeps the sink above;
  --req-log PATH         every GET of the host's HTTP flows: send time, destination, outcome, latency (CSV);
  --svc-metrics PATH     the HTTP server's state every 0.1 s for the service channel S (JSON lines).
Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, sections 2 and 11):
  --http-server external no HTTP sink: a real server (realsrv.py) holds the HTTP port; the TCP and UDP sinks and the
                         background clients stay;
  --req-conn             every row of --req-log gets two more columns at the end: the connection (number of the host's
                         HTTP flow connection, from 1; a flow keeps one connection) and the number of the request on it
                         (from 1; a failed connect is request 1), e.g. for the failures right after the 100th request of
                         a connection (Apache MaxKeepAliveRequests 100). Without it the journal is as before.
"""
import argparse
import asyncio
import collections
import json
import math
import signal
import socket
import sys
import time

TCP_PORT, UDP_PORT, HTTP_PORT = 5001, 5002, 8000
TICK_S = 0.02            # pacing granularity
SEND_EVERY_S = 0.2       # small flows send at least this often (when they have data)
CHUNK = 1448             # bytes per TCP write when the bucket allows
UDP_SIZE = 1200          # datagram payload of fast UDP flows
HTTP_BODY = 20000        # ASSUMPTION: size of the HTTP object
HTTP_INTERVAL = 1.0      # ASSUMPTION: one GET per second on a keep-alive connection
CONNECT_TIMEOUT = 3.0
# article D2 pilot: the bounded server, Apache 2.4 defaults (mpm_prefork MaxRequestWorkers, ListenBacklog,
# mod_reqtimeout RequestReadTimeout header=20-40,MinRate=500, KeepAliveTimeout); nothing is tuned
BOUNDED_WORKERS = 256
BOUNDED_BACKLOG = 511
HEADER_TIMEOUT_S, HEADER_TIMEOUT_MAX_S, HEADER_MIN_RATE = 20.0, 40.0, 500.0
KEEPALIVE_TIMEOUT_S = 5.0
METRICS_EVERY_S = 0.1


class Stats(object):
    def __init__(self, req_log=None, req_conn=False):
        self.started = {}
        self.failed = {}
        self.sent = {}
        self.sink = {"tcp_bytes": 0, "udp_bytes": 0, "udp_datagrams": 0, "http_requests": 0, "connections": 0}
        self.req_log = req_log            # article D2 pilot: open file of the GET journal, or None
        self.req_conn = bool(req_conn)    # article D2, experiment [O] 1: the connection and request columns too
        self.http_conns = 0

    def add(self, d, k, v=1):
        d[k] = d.get(k, 0) + v

    def new_conn(self):
        """Number of the next connection of the host's HTTP flows (from 1)."""
        self.http_conns += 1
        return self.http_conns

    def request(self, t, dst, done, latency, why="", conn=None, n=None):
        """One GET of an HTTP flow: send time, destination, whether the whole answer came, its latency (s); with req_conn
        two more columns at the end: the connection (new_conn) and the number of the request on it (from 1)."""
        if self.req_log is not None:
            row = "%.4f,%s,%d,%s,%s" % (t, dst, 1 if done else 0, "" if latency is None else "%.2f" % (latency * 1000.0),
                                        why)
            if self.req_conn:
                row += ",%s,%s" % ("" if conn is None else conn, "" if n is None else n)
            self.req_log.write(row + "\n")

    def to_dict(self):
        return {"started": self.started, "failed": self.failed, "sent_bytes": self.sent, "sink": self.sink}


class ServerMetrics(object):
    """Article D2 pilot: the state of the host's HTTP server for the service channel S. A connection is in phase
    "header" while a request header is being read (the bounded server from accept or from the first byte of a kept-alive
    request; the current server from accept or from its last answer, since it waits for a whole header at once),
    "idle" while the bounded server waits for the next request of a kept-alive connection, "respond" while answering."""

    def __init__(self):
        self.conns = {}                     # key -> [phase, time the phase began]
        self.done = collections.deque()     # (time, service time of a request, s)
        self.busy = 0                       # handlers holding a connection (the current server: open connections)

    def open(self, key):
        self.conns[key] = ["header", time.time()]

    def phase(self, key, ph):
        c = self.conns.get(key)
        if c is not None:
            c[0], c[1] = ph, time.time()

    def close(self, key):
        self.conns.pop(key, None)

    def served(self, service_s):
        self.done.append((time.time(), service_s))

    def snapshot(self, now):
        while self.done and self.done[0][0] < now - 1.0:
            self.done.popleft()
        hdr = [t for ph, t in self.conns.values() if ph == "header"]
        sv = sorted(s for _, s in self.done)
        p95 = sv[max(0, int(math.ceil(0.95 * len(sv))) - 1)] if sv else None
        return {"open": len(self.conns), "header": len(hdr),
                "header_gt_keepalive": sum(1 for t in hdr if now - t > KEEPALIVE_TIMEOUT_S), "busy": self.busy,
                "done_1s": len(sv), "p95_ms": None if p95 is None else round(p95 * 1000.0, 2)}


async def metrics_writer(metrics, path, stop):
    """A JSON line of ServerMetrics every METRICS_EVERY_S on the wall-clock grid until stop."""
    with open(path, "w") as fh:
        while not stop.is_set():
            now = time.time()
            nxt = (math.floor(now / METRICS_EVERY_S) + 1) * METRICS_EVERY_S
            try:
                await asyncio.wait_for(stop.wait(), max(0.0, nxt - time.time()))
                break
            except asyncio.TimeoutError:
                pass
            t = time.time()
            fh.write(json.dumps(dict(t=round(t, 3), **metrics.snapshot(t))) + "\n")


# --------------------------------------------------------------------- sinks
class _UdpSink(asyncio.DatagramProtocol):
    def __init__(self, stats):
        self.stats = stats

    def datagram_received(self, data, addr):
        self.stats.sink["udp_bytes"] += len(data)
        self.stats.sink["udp_datagrams"] += 1


async def _tcp_sink(reader, writer, stats):
    stats.sink["connections"] += 1
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            stats.sink["tcp_bytes"] += len(data)
    except (ConnectionError, OSError):
        pass
    finally:
        writer.close()


_BODY = b"x" * HTTP_BODY
_RESPONSE = (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\n\r\n" % HTTP_BODY) + _BODY
# Article D2, series with unseen variants (docs/article_d2/protocol_unseen.md, section 2): the bounded server reads a
# request body under mod_reqtimeout body=20,MinRate=500 and serves GET /big, 1 MB, giving up a connection whose socket
# takes no byte for TimeOut = 60 s (the background asks only for short GETs, so its answers do not change)
BODY_TIMEOUT_S = 20.0
WRITE_TIMEOUT_S = 60.0
BIG_BYTES = 1 << 20
BIG_CHUNK = 64 * 1024
# article D2, series with flash crowds at random places (docs/article_d2/protocol_random.md, section 2): pages of the
# bounded server for the sessions of the realistic flash crowd; "/" and every other path keep the HTTP_BODY answer
PAGE_BYTES = {b"/p1": 8000, b"/p2": 40000, b"/p3": 4000, b"/p4": 100000}
_PAGES = {k: (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\n\r\n" % n) + b"x" * n
          for k, n in PAGE_BYTES.items()}


def _page_of(req):
    """The answer of a request line: a page of PAGE_BYTES, else the HTTP_BODY answer."""
    parts = req.split(b" ", 2)
    return _PAGES.get(parts[1].split(b"?", 1)[0], _RESPONSE) if len(parts) > 1 else _RESPONSE


_BIG_HEAD = b"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: %d\r\n\r\n" % BIG_BYTES
_BIG_BODY = b"y" * BIG_BYTES


def _content_length(head):
    for line in head.split(b"\r\n")[1:]:
        if line[:15].lower() == b"content-length:":
            try:
                return max(0, int(line[15:].strip()))
            except ValueError:
                return 0
    return 0


async def _http_sink(reader, writer, stats, metrics=None):
    stats.sink["connections"] += 1
    key = object()
    if metrics is not None:
        metrics.open(key)
        metrics.busy += 1
    try:
        while True:
            try:
                req = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 30.0)
            except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError):
                break
            t_req = time.time()
            if metrics is not None:
                metrics.phase(key, "respond")
            stats.sink["http_requests"] += 1
            writer.write(_RESPONSE)
            await writer.drain()
            if metrics is not None:
                metrics.served(time.time() - t_req)
                metrics.phase(key, "header")
            if b"connection: close" in req.lower():
                break
    except (ConnectionError, OSError):
        pass
    finally:
        if metrics is not None:
            metrics.close(key)
            metrics.busy -= 1
        writer.close()


class BoundedHttpServer(object):
    """Article D2 pilot: the HTTP sink after Apache 2.4 prefork with its defaults. `workers` handlers each accept one
    connection from a listen queue of `backlog` and hold it until it closes; a request header gets `header_s` seconds
    from the start of its reading (the accept for the first request, the first byte for a kept-alive one), every
    `min_rate` bytes received extend this by 1 s up to `header_max_s` (mod_reqtimeout header=20-40,MinRate=500); between
    requests a connection waits at most `keepalive_s` for the next one (KeepAliveTimeout). Same answer as _http_sink."""

    def __init__(self, stats, metrics=None, workers=BOUNDED_WORKERS, backlog=BOUNDED_BACKLOG, header_s=HEADER_TIMEOUT_S,
                 header_max_s=HEADER_TIMEOUT_MAX_S, min_rate=HEADER_MIN_RATE, keepalive_s=KEEPALIVE_TIMEOUT_S,
                 body_s=BODY_TIMEOUT_S, write_timeout_s=WRITE_TIMEOUT_S):
        self.stats, self.metrics = stats, metrics
        self.workers, self.backlog = int(workers), int(backlog)
        self.header_s, self.header_max_s, self.min_rate = float(header_s), float(header_max_s), float(min_rate)
        self.keepalive_s = float(keepalive_s)
        self.body_s, self.write_timeout_s = float(body_s), float(write_timeout_s)
        self.sock = None
        self.acceptor = None
        self.handlers = set()
        self.free = None

    async def start(self, bind, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((bind, port))
        self.sock.listen(self.backlog)
        self.sock.setblocking(False)
        loop = asyncio.get_running_loop()
        self.free = asyncio.Semaphore(self.workers)
        self.acceptor = loop.create_task(self._accept(loop))
        return self

    def close(self):
        for t in [self.acceptor] + list(self.handlers):
            if t is not None:
                t.cancel()
        if self.sock is not None:
            self.sock.close()

    async def _accept(self, loop):
        """One accept at a time, and only while a handler is free, so that a busy server leaves new connections in the
        listen queue as prefork does. (asyncio keeps one reader per descriptor: several sock_accept calls waiting on one
        socket would leave all but the last waiting for ever -- the defect of the first version, found by the
        technical run of 04.11.)"""
        while True:
            await self.free.acquire()
            try:
                conn, _ = await loop.sock_accept(self.sock)
            except BaseException:
                self.free.release()
                raise
            t = loop.create_task(self._handle(loop, conn))
            self.handlers.add(t)
            t.add_done_callback(self.handlers.discard)

    async def _handle(self, loop, conn):
        try:
            await self._serve(loop, conn)
        except asyncio.CancelledError:
            conn.close()
            raise
        except Exception:
            conn.close()
        finally:
            self.free.release()

    async def _serve(self, loop, conn):
        st, m = self.stats, self.metrics
        st.sink["connections"] += 1
        key = object()
        if m is not None:
            m.open(key)
            m.busy += 1
        reader, writer = await asyncio.open_connection(sock=conn)
        buf, first = b"", True
        try:
            while True:
                if first:
                    t0 = loop.time()                         # the first request: the header timer runs from accept
                elif not buf:
                    if m is not None:
                        m.phase(key, "idle")
                    try:
                        chunk = await asyncio.wait_for(reader.read(4096), self.keepalive_s)
                    except asyncio.TimeoutError:
                        break
                    if not chunk:
                        break
                    buf, t0 = chunk, loop.time()
                    if m is not None:
                        m.phase(key, "header")
                else:
                    t0 = loop.time()
                deadline = min(t0 + self.header_max_s, t0 + self.header_s + len(buf) / self.min_rate)
                complete = b"\r\n\r\n" in buf
                while not complete:
                    left = deadline - loop.time()
                    if left <= 0:
                        break
                    try:
                        chunk = await asyncio.wait_for(reader.read(4096), left)
                    except asyncio.TimeoutError:
                        break
                    if not chunk:
                        break
                    buf += chunk
                    deadline = min(t0 + self.header_max_s, deadline + len(chunk) / self.min_rate)
                    complete = b"\r\n\r\n" in buf
                if not complete:
                    break
                req, buf = buf.split(b"\r\n\r\n", 1)
                clen = _content_length(req)
                if clen:                                     # a body: still reading the request (mod_status R)
                    body, buf = buf[:clen], buf[clen:]
                    deadline = loop.time() + self.body_s + len(body) / self.min_rate
                    while len(body) < clen:
                        left = deadline - loop.time()
                        if left <= 0:
                            break
                        try:
                            chunk = await asyncio.wait_for(reader.read(min(65536, clen - len(body))), left)
                        except asyncio.TimeoutError:
                            break
                        if not chunk:
                            break
                        body += chunk
                        deadline += len(chunk) / self.min_rate
                    if len(body) < clen:
                        break
                t_req = time.time()
                if m is not None:
                    m.phase(key, "respond")
                if req.startswith(b"GET /big"):
                    st.sink["http_requests"] += 1
                    await self._send_big(loop, writer)
                    if m is not None:
                        m.served(time.time() - t_req)
                    first = False
                    continue
                st.sink["http_requests"] += 1
                writer.write(_page_of(req))
                await writer.drain()
                if m is not None:
                    m.served(time.time() - t_req)
                first = False
                if b"connection: close" in req.lower():
                    break
        except (ConnectionError, OSError):
            pass
        finally:
            if m is not None:
                m.close(key)
                m.busy -= 1
            writer.close()

    async def _send_big(self, loop, writer):
        """GET /big in chunks; the connection is given up when its socket takes no byte for write_timeout_s."""
        tr = writer.transport
        writer.write(_BIG_HEAD)
        for i in range(0, BIG_BYTES, BIG_CHUNK):
            writer.write(_BIG_BODY[i:i + BIG_CHUNK])
            last, t_last = tr.get_write_buffer_size(), loop.time()
            while True:
                try:
                    await asyncio.wait_for(writer.drain(), 1.0)
                    break
                except asyncio.TimeoutError:
                    size = tr.get_write_buffer_size()
                    if size < last:
                        last, t_last = size, loop.time()
                    elif loop.time() - t_last >= self.write_timeout_s:
                        raise ConnectionError("no byte taken for %g s" % self.write_timeout_s)


async def start_sinks(bind, stats, tcp_port=TCP_PORT, udp_port=UDP_PORT, http_port=HTTP_PORT, http_server="current",
                      metrics=None):
    """The TCP, HTTP and UDP sinks; http_server "external" (article D2, experiment [O] 1: a real server of realsrv.py
    holds the HTTP port) leaves out the HTTP sink only."""
    loop = asyncio.get_running_loop()
    servers = [await asyncio.start_server(lambda r, w: _tcp_sink(r, w, stats), bind, tcp_port, backlog=4096)]
    if http_server == "external":
        pass
    elif http_server == "bounded":
        servers.append(await BoundedHttpServer(stats, metrics).start(bind, http_port))
    else:
        servers.append(await asyncio.start_server(lambda r, w: _http_sink(r, w, stats, metrics), bind, http_port,
                                                  backlog=4096))
    transport, _ = await loop.create_datagram_endpoint(lambda: _UdpSink(stats), local_addr=(bind, udp_port))
    return servers, transport


# -------------------------------------------------------------------- sources
class Bucket(object):
    """Token bucket: bytes allowed by rate_bps since the start (pure, testable)."""

    def __init__(self, rate_bps, t0):
        self.rate = max(0.0, float(rate_bps)) / 8.0
        self.last = t0
        self.tokens = 0.0
        self.last_send = t0

    def take(self, now, min_bytes):
        """Bytes to send now: everything accumulated once it reaches min_bytes, or whatever is
        there (>= 1 byte) every SEND_EVERY_S."""
        self.tokens += self.rate * max(0.0, now - self.last)
        self.last = now
        n = int(self.tokens)
        if n >= min_bytes or (n >= 1 and now - self.last_send >= SEND_EVERY_S):
            self.tokens -= n
            self.last_send = now
            return n
        return 0


async def tcp_flow(f, stats, port):
    loop = asyncio.get_running_loop()
    _, writer = await asyncio.wait_for(asyncio.open_connection(f["dst"], port), CONNECT_TIMEOUT)
    end = loop.time() + f["duration"]
    b = Bucket(f["rate_bps"], loop.time())
    try:
        while loop.time() < end:
            await asyncio.sleep(TICK_S)
            n = b.take(loop.time(), CHUNK)
            if n:
                writer.write(b"\0" * n)
                await writer.drain()
                stats.add(stats.sent, "tcp", n)
    finally:
        writer.close()


async def udp_flow(f, stats, port):
    loop = asyncio.get_running_loop()
    transport, _ = await loop.create_datagram_endpoint(asyncio.DatagramProtocol, remote_addr=(f["dst"], port))
    rate_Bps = f["rate_bps"] / 8.0
    # slow flows send ~5 datagrams per second, fast ones full-size datagrams
    size = UDP_SIZE if rate_Bps >= 5 * UDP_SIZE else max(64, int(rate_Bps / 5))
    end = loop.time() + f["duration"]
    b = Bucket(f["rate_bps"], loop.time())
    try:
        while loop.time() < end:
            await asyncio.sleep(TICK_S)
            n = b.take(loop.time(), size)
            while n >= 1:
                d = min(n, size)
                transport.sendto(b"\0" * d)
                stats.add(stats.sent, "udp", d)
                n -= d
    finally:
        transport.close()


async def http_flow(f, stats, port):
    loop = asyncio.get_running_loop()
    conn = stats.new_conn()
    t_conn = time.time()
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(f["dst"], port), CONNECT_TIMEOUT)
    except Exception as exc:                 # article D2 pilot: a failed connection is a failed GET in the journal
        stats.request(t_conn, f["dst"], False, None, "connect:" + type(exc).__name__, conn, 1)
        raise
    end = loop.time() + f["duration"]
    req = b"GET /index.html HTTP/1.1\r\nHost: %s\r\n\r\n" % f["dst"].encode()
    # one object per interval; the schedule's rate_bps (if any) sets the interval (scaled background)
    rate = float(f.get("rate_bps") or 0.0)
    interval = HTTP_BODY * 8.0 / rate if rate > 0 else HTTP_INTERVAL
    n = 0
    try:
        while loop.time() < end:
            n += 1
            t_req = time.time()
            try:
                writer.write(req)
                await writer.drain()
                head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 5.0)
                length = 0
                for line in head.split(b"\r\n"):
                    if line.lower().startswith(b"content-length:"):
                        length = int(line.split(b":", 1)[1])
                await asyncio.wait_for(reader.readexactly(length), 5.0)
            except Exception as exc:
                stats.request(t_req, f["dst"], False, None, type(exc).__name__, conn, n)
                raise
            stats.request(t_req, f["dst"], True, time.time() - t_req, "", conn, n)
            stats.add(stats.sent, "http_responses", 1)
            await asyncio.sleep(min(interval, max(0.0, end - loop.time())))
    finally:
        writer.close()


async def ping_flow(f, stats):
    from asyncio.subprocess import DEVNULL
    proc = await asyncio.create_subprocess_exec("ping", "-q", "-i", "0.2", "-w", str(max(1, int(math.ceil(f["duration"])))),
                                                f["dst"], stdout=DEVNULL, stderr=DEVNULL)
    await proc.wait()


async def run_flow(f, stats, ports):
    kind = f["kind"]
    stats.add(stats.started, kind)
    try:
        if kind == "tcp":
            await tcp_flow(f, stats, ports["tcp"])
        elif kind == "udp":
            await udp_flow(f, stats, ports["udp"])
        elif kind == "http":
            await http_flow(f, stats, ports["http"])
        elif kind == "ping":
            await ping_flow(f, stats)
        else:
            raise ValueError(kind)
    except asyncio.CancelledError:
        raise
    except Exception:
        stats.add(stats.failed, kind)


async def launcher(schedule, t0, stats, ports, stop):
    tasks = set()
    for f in sorted(schedule, key=lambda x: x["start"]):
        delay = t0 + f["start"] - time.time()
        if delay > 0:
            try:
                await asyncio.wait_for(stop.wait(), delay)
                break                       # stop requested
            except asyncio.TimeoutError:
                pass
        if stop.is_set():
            break
        t = asyncio.ensure_future(run_flow(f, stats, ports))
        tasks.add(t)
        t.add_done_callback(tasks.discard)
    await stop.wait()
    for t in list(tasks):
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def main_async(args):
    req_log = open(args.req_log, "w") if args.req_log else None
    stats = Stats(req_log, req_conn=args.req_conn)
    metrics = ServerMetrics() if args.svc_metrics else None
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except (NotImplementedError, RuntimeError):
            pass
    ports = {"tcp": args.tcp_port, "udp": args.udp_port, "http": args.http_port}
    servers, udp = await start_sinks(args.bind, stats, args.tcp_port, args.udp_port, args.http_port,
                                     http_server=args.http_server, metrics=metrics)
    writer = loop.create_task(metrics_writer(metrics, args.svc_metrics, stop)) if metrics is not None else None
    if args.until:
        loop.call_later(max(0.0, args.until - time.time()), stop.set)
    try:
        if args.schedule:
            with open(args.schedule) as fh:
                schedule = json.load(fh)
            await launcher(schedule, args.t0 if args.t0 is not None else time.time(), stats, ports, stop)
        else:
            await stop.wait()
    finally:
        for s in servers:
            s.close()
        udp.close()
        if writer is not None:
            await asyncio.gather(writer, return_exceptions=True)
        if req_log is not None:
            req_log.close()
        if args.stats:
            with open(args.stats, "w") as fh:
                json.dump(stats.to_dict(), fh)


def main(argv=None):
    ap = argparse.ArgumentParser(description="DT-CATGARD per-host traffic agent")
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--schedule", default=None)
    ap.add_argument("--t0", type=float, default=None, help="epoch time of schedule offset 0")
    ap.add_argument("--until", type=float, default=None, help="epoch time to stop")
    ap.add_argument("--stats", default=None)
    ap.add_argument("--tcp-port", type=int, default=TCP_PORT)
    ap.add_argument("--udp-port", type=int, default=UDP_PORT)
    ap.add_argument("--http-port", type=int, default=HTTP_PORT)
    ap.add_argument("--http-server", choices=("current", "bounded", "external"), default="current",
                    help="article D2 pilot: the HTTP sink (bounded: Apache 2.4 prefork defaults; external: none, a real "
                         "server holds the HTTP port, article D2 experiment [O] 1)")
    ap.add_argument("--req-log", default=None, help="article D2 pilot: CSV journal of every GET of the host's flows")
    ap.add_argument("--req-conn", action="store_true",
                    help="article D2, experiment [O] 1: two more columns at the end of every row of --req-log, the "
                         "connection (number of the host's HTTP flow connection, from 1) and the number of the request "
                         "on it (from 1)")
    ap.add_argument("--svc-metrics", default=None, help="article D2 pilot: JSON lines of the HTTP server's state")
    args = ap.parse_args(argv)
    if args.http_server == "external" and args.svc_metrics:
        ap.error("--svc-metrics needs the HTTP sink of this agent (not --http-server external)")
    if args.req_conn and not args.req_log:
        ap.error("--req-conn goes with --req-log")
    asyncio.run(main_async(args))
    return 0


if __name__ == "__main__":
    sys.exit(main())
