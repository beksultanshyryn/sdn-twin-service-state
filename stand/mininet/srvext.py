"""Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, section 2, item 3): the five
server features of channel S counted outside the server (standard library only, run inside a Mininet host's network
namespace by traffic.TrafficRunner).

Every EVERY_S = 0.1 s on the wall-clock grid one JSON line with the fields of the bounded server's own metrics
(flowgen.ServerMetrics), so that the data set is built from it unchanged (src/dt_catgard/data/stand.py:153-176):
  open, busy (feature 4)   accepted connections of the service port: TCP sockets of local port --port, other than the
                           listening one, that have an inode (a connection still in the accept queue has none); at the
                           bounded server and at Apache prefork these are the busy handlers, at Apache event and nginx
                           the connections the server holds;
  header (2)               of them, those that have not sent a data segment yet (tcpi_data_segs_out = 0): the first
                           request of the connection, its body included, is still being read;
  header_gt_keepalive (3)  of those, the ones accepted more than KEEPALIVE_TIMEOUT_S = 5 s ago; the moment of accept is
                           the first sample in which the socket, known by its cookie, had an inode (0.1 s precision);
  done_1s (6), p95_ms (7)  successful answers (status < 400) whose end time in the access log lies in the last second
                           [t - 1 s, t], and the 95th percentile of their durations in ms (null without answers). The
                           access logs of the real servers (realsrv.py) give the end time and the duration of every
                           request: Apache "%{end:msec}t %D %>s ..." (ms, us), nginx "$msec $request_time $status ..."
                           (s, s); --log-format auto tells them apart by the decimal point of the first field. Without
                           --access-log (next to the bounded server, which keeps no log) both fields are null.
The sockets come from one sock_diag dump per sample with the request of the S agent svcstate.py (its constants: TCP
sockets of the port filtered in the kernel, every state but TIME_WAIT, with INET_DIAG_INFO), read for three more fields
of the reply: the inode (struct inet_diag_msg offset 68), the cookie (offsets 44-51) and tcpi_data_segs_out (struct
tcp_info offset 156). A sample whose dump fails is the line {"t", "error"}. A sample whose access log cannot be read
keeps features 2-4 and leaves done_1s and p95_ms out of the line: the data set then takes 6 and 7 as missing (a p95_ms of
null would read as 0, no answer in the last second) and the record check d2_svc_check.py as incomplete.

With --status-url a thread asks the server's own status page once a second on the 1 s grid (Apache mod_status ?auto,
nginx stub_status, on 127.0.0.1:8001) and writes what it says to --status-out, descriptive only: a page that does not
answer within STATUS_TIMEOUT_S is the line {"t", "error"}, and the sampling of the channel never waits for it. At exit
(SIGTERM, SIGINT or --until) the collector writes to --summary its CPU time and wall time (the keys of svcstate.py), its
samples and errors, the delay of its samples (from the grid tick to the written line) and the counts of the access log.
A wrapper may change EVERY_S before it calls main() (the sampling loop reads it on every tick, as svcstate.py does).

    python3 srvext.py --out svcsrv_h1.jsonl --summary svcsrv_h1_summary.json --access-log access_h1.log \
        --status-url http://127.0.0.1:8001/server-status?auto --status-out svcstatus_h1.jsonl --until 1730000000.0
"""
import argparse
import collections
import http.client
import json
import math
import os
import re
import resource
import signal
import socket
import struct
import sys
import threading
import time
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import svcstate as S  # noqa: E402  (the sock_diag request of the S agent; svcstate.py itself does not change)

EVERY_S = 0.1
KEEPALIVE_TIMEOUT_S = 5.0          # = flowgen.KEEPALIVE_TIMEOUT_S: the phase age of feature 3 at the bounded server
STATUS_EVERY_S = 1.0
STATUS_TIMEOUT_S = 0.5
LAG_LIMIT_S = 0.05                 # delay of a sample counted in the summary (technical runs: p95 at most 50 ms)
TCP_LISTEN = 10
DIAG_COOKIE, DIAG_INODE, DIAG_ATTRS = 44, 68, 72    # offsets in struct inet_diag_msg
TCPI_DATA_SEGS_OUT = 156                            # offset in struct tcp_info (__u32)
STOP = {"flag": False}


def _on_signal(*_):
    STOP["flag"] = True


def server_sockets(port, family=socket.AF_INET, nl=None):
    """[(state, inode, cookie, data_segs_out or None)] of the TCP sockets (not in TIME_WAIT) whose local port is `port`,
    by one sock_diag dump with the request of svcstate.tcp_sockets (the port filtered in the kernel, and again here).
    The cookie is the socket's 8 bytes; tcpi_data_segs_out is read only for accepted sockets (inode, not listening).
    `nl` is an open NETLINK_SOCK_DIAG socket to reuse."""
    s = nl if nl is not None else socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, S.NETLINK_SOCK_DIAG)
    try:
        req = struct.pack("=BBBxI", family, socket.IPPROTO_TCP, 1 << (S.INET_DIAG_INFO - 1), S.STATES_MASK) + b"\0" * 48
        bc = struct.pack("=BBH", S.INET_DIAG_BC_S_EQ, 8, 12) + struct.pack("=BBH", 0, 0, port)
        req += struct.pack("=HH", 4 + len(bc), S.INET_DIAG_REQ_BYTECODE) + bc
        s.send(struct.pack("=IHHII", 16 + len(req), S.SOCK_DIAG_BY_FAMILY, S.NLM_F_REQUEST | S.NLM_F_DUMP, 1, 0) + req)
        out = []
        while True:
            data = s.recv(1 << 20)
            if not data:
                break
            off, done = 0, False
            while off + 16 <= len(data):
                ln, typ, _flags, _seq, _pid = struct.unpack_from("=IHHII", data, off)
                if ln < 16 or typ == S.NLMSG_DONE:
                    done = True
                    break
                if typ == S.NLMSG_ERROR:
                    raise OSError("sock_diag: netlink error")
                body = off + 16
                if struct.unpack_from(">H", data, body + 4)[0] == port:
                    state = data[body + 1]
                    inode = struct.unpack_from("=I", data, body + DIAG_INODE)[0]
                    segs = None
                    if inode and state != TCP_LISTEN:
                        a = body + DIAG_ATTRS
                        while a + 4 <= off + ln:
                            alen, atype = struct.unpack_from("=HH", data, a)
                            if alen < 4:
                                break
                            if atype == S.INET_DIAG_INFO and alen - 4 >= TCPI_DATA_SEGS_OUT + 4:
                                segs = struct.unpack_from("=I", data, a + 4 + TCPI_DATA_SEGS_OUT)[0]
                            a += (alen + 3) & ~3
                    out.append((state, inode, data[body + DIAG_COOKIE:body + DIAG_COOKIE + 8], segs))
                off += (ln + 3) & ~3
            if done:
                break
        return out
    finally:
        if nl is None:
            s.close()


def parse_line(line, fmt="auto"):
    """(end time in s, duration in ms, status) of an access log line of realsrv.py's formats, or None."""
    f = line.split(None, 3)
    if len(f) < 3:
        return None
    try:
        if fmt == "nginx" or (fmt == "auto" and b"." in f[0]):
            return float(f[0]), float(f[1]) * 1000.0, int(f[2])
        return int(f[0]) / 1000.0, int(f[1]) / 1000.0, int(f[2])
    except ValueError:
        return None


def p95(values):
    """95th percentile as flowgen.ServerMetrics takes it (the ceil(0.95 n)-th smallest), None without values."""
    sv = sorted(values)
    return sv[max(0, int(math.ceil(0.95 * len(sv))) - 1)] if sv else None


class LogTail(object):
    """The successful answers of an access log, read as the log grows; window(t) gives those of [t - 1 s, t]."""

    def __init__(self, path, fmt="auto"):
        self.path, self.fmt = path, fmt
        self.fh = None
        self.rest = b""
        self.recent = []                       # (end time, duration ms) of successful answers, not older than 1 s
        self.counts = collections.Counter()    # lines by status class; bad lines; late ones (read after their second)

    def lines(self):
        if self.fh is None:
            self.fh = open(self.path, "rb")
        if os.fstat(self.fh.fileno()).st_size < self.fh.tell():     # the log was cut: read it again from the start
            self.fh.seek(0)
            self.rest = b""
        data = self.fh.read()
        if not data:
            return []
        parts = (self.rest + data).split(b"\n")
        self.rest = parts.pop()                # an incomplete last line waits for its end
        return parts

    def window(self, t):
        for line in self.lines():
            e = parse_line(line, self.fmt)
            if e is None:
                self.counts["bad"] += line.strip() != b""
                continue
            end, dur_ms, status = e
            self.counts["%dxx" % (status // 100)] += 1
            if status >= 400:
                continue
            if end < t - 1.0:
                self.counts["late"] += 1
                continue
            self.recent.append((end, dur_ms))
        self.recent = [x for x in self.recent if x[0] >= t - 1.0]
        sv = [d for e, d in self.recent if e <= t]
        q = p95(sv)
        return len(sv), None if q is None else round(q, 2)


class Collector(object):
    """One record of the five server features per sample (sample(t))."""

    def __init__(self, port, access_log=None, log_format="auto", nl=None):
        self.port = port
        self.nl = nl
        self.log = LogTail(access_log, log_format) if access_log else None
        self.accepted_at = {}                  # cookie -> time of the first sample in which the socket had an inode
        self.log_first_error = None            # the first failure to read the access log (summary)

    def sample(self, t):
        seen = {}
        n_open = n_header = n_long = 0
        for state, inode, cookie, segs in server_sockets(self.port, nl=self.nl):
            if state == TCP_LISTEN or not inode:
                continue
            t_acc = self.accepted_at.get(cookie, t)
            seen[cookie] = t_acc
            n_open += 1
            if segs == 0:
                n_header += 1
                if t - t_acc > KEEPALIVE_TIMEOUT_S:
                    n_long += 1
        self.accepted_at = seen
        rec = {"open": n_open, "header": n_header, "header_gt_keepalive": n_long, "busy": n_open}
        if self.log is None:
            rec.update(done_1s=None, p95_ms=None)
            return rec
        try:
            done, q = self.log.window(t)
        except (OSError, ValueError) as exc:    # features 6 and 7 left out (missing), features 2-4 kept
            self.log.counts["read_error"] += 1
            self.log_first_error = self.log_first_error or "%s: %s" % (type(exc).__name__, exc)
            return rec
        rec.update(done_1s=done, p95_ms=q)
        return rec


def _number(v):
    for conv in (int, float):
        try:
            return conv(v)
        except ValueError:
            pass
    return v


def parse_status(text, fmt):
    """The fields of a status page: nginx stub_status, or Apache mod_status ?auto ("key: value" lines, numbers as
    numbers, the scoreboard as the count of every state)."""
    out = {}
    if fmt == "nginx":
        m = re.search(r"Active connections:\s*(\d+)", text)
        if m:
            out["active"] = int(m.group(1))
        m = re.search(r"server accepts handled requests\s+(\d+)\s+(\d+)\s+(\d+)", text)
        if m:
            out.update(accepts=int(m.group(1)), handled=int(m.group(2)), requests=int(m.group(3)))
        for k in ("Reading", "Writing", "Waiting"):
            m = re.search(k + r":\s*(\d+)", text)
            if m:
                out[k.lower()] = int(m.group(1))
        if not out:
            raise ValueError("not a stub_status page")
        return out
    for line in text.splitlines():
        k, sep, v = line.partition(":")
        if not sep:
            continue
        k, v = k.strip(), v.strip()
        out[k] = dict(collections.Counter(v)) if k == "Scoreboard" else _number(v)
    if not out:
        raise ValueError("not a mod_status page")
    return out


def poll_status(url, fmt, timeout=STATUS_TIMEOUT_S):
    """One GET of the status page (no proxy), parsed; raises on no answer within timeout or a status other than 200."""
    u = urlsplit(url)
    t0 = time.time()
    c = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=timeout)
    try:
        c.request("GET", u.path + ("?" + u.query if u.query else ""))
        r = c.getresponse()
        body = r.read().decode("utf-8", "replace")
        if r.status != 200:
            raise ValueError("status page answered %d" % r.status)
        if time.time() - t0 > timeout:
            raise socket.timeout("status page took %.3f s" % (time.time() - t0))
        return parse_status(body, fmt)
    finally:
        c.close()


def status_loop(url, fmt, path, until, stop_evt, counts):
    """--status-out: one line a second on the 1 s grid until stop_evt or until."""
    with open(path, "w") as fh:
        while not stop_evt.is_set() and (until is None or time.time() < until):
            nxt = (math.floor(time.time() / STATUS_EVERY_S) + 1) * STATUS_EVERY_S
            if stop_evt.wait(max(0.0, nxt - time.time())):
                break
            t = time.time()
            try:
                rec = {"t": round(t, 3), "status": poll_status(url, fmt)}
                rec["ms"] = round((time.time() - t) * 1000.0, 1)
                counts["ok"] += 1
            except (OSError, http.client.HTTPException, ValueError) as exc:
                rec = {"t": round(t, 3), "error": "%s: %s" % (type(exc).__name__, exc)}
                counts["failed"] += 1
            fh.write(json.dumps(rec) + "\n")


def _quantiles_ms(v):
    if not v:
        return None
    sv = sorted(v)
    q = lambda p: round(sv[max(0, int(math.ceil(p * len(sv))) - 1)] * 1000.0, 2)   # noqa: E731
    return {"p50": q(0.5), "p95": q(0.95), "p99": q(0.99), "max": round(sv[-1] * 1000.0, 2)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="DT-CATGARD server features of channel S outside the server "
                                             "(article D2, experiment [O] 1)")
    ap.add_argument("--out", required=True, help="JSON lines, one per sample (svcsrv_<host>.jsonl, svcext_<host>.jsonl)")
    ap.add_argument("--summary", default=None)
    ap.add_argument("--port", type=int, default=8000, help="service port")
    ap.add_argument("--until", type=float, default=None, help="epoch time to stop")
    ap.add_argument("--access-log", default=None, help="access log of the server (features 6 and 7)")
    ap.add_argument("--log-format", choices=("auto", "apache", "nginx"), default="auto")
    ap.add_argument("--status-url", default=None, help="the server's status page, asked once a second")
    ap.add_argument("--status-out", default=None, help="JSON lines of the status page (with --status-url)")
    a = ap.parse_args(argv)
    if bool(a.status_url) != bool(a.status_out):
        ap.error("--status-url and --status-out go together")
    for sg in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sg, _on_signal)
    t_start = time.time()
    ticks = errors = 0
    lags = []
    nl = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, S.NETLINK_SOCK_DIAG)
    col = Collector(a.port, a.access_log, a.log_format, nl)
    stop_evt, st_counts, th = threading.Event(), collections.Counter(), None
    if a.status_url:
        fmt = a.log_format if a.log_format != "auto" else ("nginx" if "nginx_status" in a.status_url else "apache")
        th = threading.Thread(target=status_loop, args=(a.status_url, fmt, a.status_out, a.until, stop_evt, st_counts),
                              daemon=True)
        th.start()
    try:
        with open(a.out, "w") as fh:
            while not STOP["flag"] and (a.until is None or time.time() < a.until):
                tick = (math.floor(time.time() / EVERY_S) + 1) * EVERY_S
                delay = tick - time.time()
                if delay > 0:
                    time.sleep(delay)                   # one sleep to the next tick of the grid
                if STOP["flag"]:
                    break
                t = time.time()
                try:
                    rec = col.sample(t)
                    fh.write(json.dumps(dict(t=round(t, 3), **rec)) + "\n")
                    ticks += 1
                except Exception as exc:                # noqa: BLE001  (a failed sample is a line, the run goes on)
                    errors += 1
                    fh.write(json.dumps({"t": round(t, 3), "error": "%s: %s" % (type(exc).__name__, exc)}) + "\n")
                lags.append(time.time() - tick)
    finally:
        stop_evt.set()
        if th is not None:
            th.join(STATUS_EVERY_S + STATUS_TIMEOUT_S + 1.0)
        nl.close()
    ru = resource.getrusage(resource.RUSAGE_SELF)
    summary = {"cpu_user_s": round(ru.ru_utime, 3), "cpu_sys_s": round(ru.ru_stime, 3),
               "wall_s": round(time.time() - t_start, 3), "ticks": ticks, "errors": errors, "pid": os.getpid(),
               "every_s": EVERY_S, "lag_ms": _quantiles_ms(lags), "lag_over_50ms": sum(1 for x in lags if x > LAG_LIMIT_S),
               "access_log": None if col.log is None else dict(col.log.counts),
               "access_log_first_error": col.log_first_error,
               "status": None if th is None else dict(ok=st_counts["ok"], failed=st_counts["failed"])}
    if a.summary:
        with open(a.summary, "w") as fh:
            json.dump(summary, fh)
    return 0


if __name__ == "__main__":
    sys.exit(main())
