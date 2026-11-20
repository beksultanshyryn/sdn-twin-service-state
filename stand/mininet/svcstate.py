"""Article D2, realism pilot (docs/article_d2/protocol_pilot.md, section 3): the service channel S of one Mininet host
(standard library only, run inside the host's network namespace by traffic.TrafficRunner).

Every 0.1 s on the wall-clock grid one JSON line: the TCP sockets of the service port by state (sock_diag over netlink:
the listening socket's accept queue and its limit; for established sockets the median and 90th percentile of
tcpi_last_data_recv and tcpi_bytes_received) and the increments of TcpExt ListenOverflows, ListenDrops, TCPTimeouts,
Tcp RetransSegs, Udp NoPorts and Icmp OutDestUnreachs (/proc/net/netstat, /proc/net/snmp). No payload is read. At exit
(SIGTERM, SIGINT or --until) the agent writes its own CPU time and wall time to --summary.

    python3 svcstate.py --out svc_h1.jsonl --summary svc_h1_summary.json --port 8000 --until 1730000000.0
"""
import argparse
import json
import math
import os
import resource
import signal
import socket
import struct
import sys
import time

NETLINK_SOCK_DIAG = 4
SOCK_DIAG_BY_FAMILY = 20
NLM_F_REQUEST, NLM_F_DUMP = 0x1, 0x300
NLMSG_ERROR, NLMSG_DONE = 2, 3
INET_DIAG_INFO = 2
INET_DIAG_REQ_BYTECODE = 1
INET_DIAG_BC_S_EQ = 11
# all states but TIME_WAIT: the kernel then skips the time-wait sockets, thousands per host from the background's short
# flows (walking them in Python cost about 9 % of a core per host in the technical run of 04.11)
STATES_MASK = 0xFFFFFFFF & ~(1 << 6)
TCP_STATES = {1: "established", 2: "syn_sent", 3: "syn_recv", 4: "fin_wait1", 5: "fin_wait2", 6: "time_wait", 7: "close",
              8: "close_wait", 9: "last_ack", 10: "listen", 11: "closing", 12: "new_syn_recv"}
# struct tcp_info (include/uapi/linux/tcp.h): offsets of the two fields read
TCPI_LAST_DATA_RECV = 52            # __u32, ms
TCPI_BYTES_RECEIVED = 128           # __u64
COUNTERS = (("netstat", "TcpExt", "ListenOverflows"), ("netstat", "TcpExt", "ListenDrops"),
            ("netstat", "TcpExt", "TCPTimeouts"), ("snmp", "Tcp", "RetransSegs"), ("snmp", "Udp", "NoPorts"),
            ("snmp", "Icmp", "OutDestUnreachs"))
EVERY_S = 0.1
STOP = {"flag": False}


def _on_signal(*_):
    STOP["flag"] = True


def tcp_sockets(port, family=socket.AF_INET, nl=None, kernel_filter=True):
    """[(state, rqueue, wqueue, last_data_recv_ms or None, bytes_received or None)] of the TCP sockets (not in
    TIME_WAIT) whose local port is `port`, by one sock_diag dump of the namespace (inet_diag_req_v2 with
    INET_DIAG_INFO; the port is filtered in the kernel by the bytecode INET_DIAG_BC_S_EQ, as `ss sport = :port` does,
    and again here). `nl` is an open NETLINK_SOCK_DIAG socket to reuse."""
    s = nl if nl is not None else socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_SOCK_DIAG)
    try:
        req = struct.pack("=BBBxI", family, socket.IPPROTO_TCP, 1 << (INET_DIAG_INFO - 1), STATES_MASK) + b"\0" * 48
        if kernel_filter:
            bc = struct.pack("=BBH", INET_DIAG_BC_S_EQ, 8, 12) + struct.pack("=BBH", 0, 0, port)
            req += struct.pack("=HH", 4 + len(bc), INET_DIAG_REQ_BYTECODE) + bc
        s.send(struct.pack("=IHHII", 16 + len(req), SOCK_DIAG_BY_FAMILY, NLM_F_REQUEST | NLM_F_DUMP, 1, 0) + req)
        out = []
        while True:
            data = s.recv(1 << 20)
            if not data:
                break
            off, done = 0, False
            while off + 16 <= len(data):
                ln, typ, _flags, _seq, _pid = struct.unpack_from("=IHHII", data, off)
                if ln < 16:
                    done = True
                    break
                if typ == NLMSG_DONE:
                    done = True
                    break
                if typ == NLMSG_ERROR:
                    raise OSError("sock_diag: netlink error")
                body = off + 16
                state = data[body + 1]
                sport = struct.unpack_from(">H", data, body + 4)[0]
                if sport == port:
                    rq, wq = struct.unpack_from("=II", data, body + 56)
                    last, got = None, None
                    a = body + 72
                    while a + 4 <= off + ln:
                        alen, atype = struct.unpack_from("=HH", data, a)
                        if alen < 4:
                            break
                        if atype == INET_DIAG_INFO and alen - 4 >= TCPI_BYTES_RECEIVED + 8:
                            last = struct.unpack_from("=I", data, a + 4 + TCPI_LAST_DATA_RECV)[0]
                            got = struct.unpack_from("=Q", data, a + 4 + TCPI_BYTES_RECEIVED)[0]
                        a += (alen + 3) & ~3
                    out.append((state, rq, wq, last, got))
                off += (ln + 3) & ~3
            if done:
                break
        return out
    finally:
        if nl is None:
            s.close()


def proc_counters():
    """The COUNTERS from /proc/net/netstat and /proc/net/snmp of the namespace (header line, value line pairs)."""
    vals = {}
    for name in ("netstat", "snmp"):
        try:
            lines = open("/proc/net/" + name).read().splitlines()
        except OSError:
            continue
        for i in range(0, len(lines) - 1, 2):
            head, val = lines[i].split(), lines[i + 1].split()
            if not head or head[0] != val[0]:
                continue
            sect = head[0].rstrip(":")
            for k, v in zip(head[1:], val[1:]):
                vals[(name, sect, k)] = int(v)
    return {"%s.%s" % (s, k): vals.get((n, s, k)) for n, s, k in COUNTERS}


def _pct(v, q):
    if not v:
        return None
    v = sorted(v)
    return v[max(0, int(math.ceil(q * len(v))) - 1)]


def sample(port, prev, nl=None):
    """One record of the channel and the counters to diff against next time."""
    socks = tcp_sockets(port, nl=nl)
    by = {}
    listen_q = listen_max = None
    last, got = [], []
    for state, rq, wq, ldr, br in socks:
        name = TCP_STATES.get(state, str(state))
        by[name] = by.get(name, 0) + 1
        if state == 10:
            listen_q, listen_max = rq, wq
        elif state == 1:
            if ldr is not None:
                last.append(ldr)
            if br is not None:
                got.append(br)
    cnt = proc_counters()
    inc = {k: (None if cnt[k] is None or prev.get(k) is None else cnt[k] - prev[k]) for k in cnt}
    rec = {"states": by, "listen_queue": listen_q, "listen_max": listen_max, "established": by.get("established", 0),
           "last_data_recv_p50_ms": _pct(last, 0.5), "last_data_recv_p90_ms": _pct(last, 0.9),
           "bytes_received_p50": _pct(got, 0.5), "bytes_received_p90": _pct(got, 0.9), "inc": inc}
    return rec, cnt


def main(argv=None):
    ap = argparse.ArgumentParser(description="DT-CATGARD service channel S agent (article D2 pilot)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", default=None)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--until", type=float, default=None, help="epoch time to stop")
    a = ap.parse_args(argv)
    for sg in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sg, _on_signal)
    t_start = time.time()
    ticks = errors = 0
    prev = proc_counters()
    nl = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_SOCK_DIAG)
    with open(a.out, "w") as fh:
        while not STOP["flag"] and (a.until is None or time.time() < a.until):
            delay = (math.floor(time.time() / EVERY_S) + 1) * EVERY_S - time.time()
            if delay > 0:
                time.sleep(delay)                   # one sleep to the next tick of the 0.1 s grid
            if STOP["flag"]:
                break
            t = time.time()
            try:
                rec, prev = sample(a.port, prev, nl)
                fh.write(json.dumps(dict(t=round(t, 3), **rec)) + "\n")
                ticks += 1
            except OSError as exc:
                errors += 1
                fh.write(json.dumps({"t": round(t, 3), "error": str(exc)}) + "\n")
    nl.close()
    ru = resource.getrusage(resource.RUSAGE_SELF)
    summary = {"cpu_user_s": round(ru.ru_utime, 3), "cpu_sys_s": round(ru.ru_stime, 3),
               "wall_s": round(time.time() - t_start, 3), "ticks": ticks, "errors": errors, "pid": os.getpid()}
    if a.summary:
        with open(a.summary, "w") as fh:
            json.dump(summary, fh)
    return 0


if __name__ == "__main__":
    sys.exit(main())
