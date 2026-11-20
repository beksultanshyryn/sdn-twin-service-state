"""Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10): the CPU cost of the agent of the service
channel S outside Mininet at 10^3-10^5 connections. Standard library only; run with python -I (the script puts
<tree>/stand/mininet and <tree>/src on sys.path itself). The runner is stand/scripts/o2_measure.sh, the holder of the
connections stand/scripts/o2_hold.sh, the table stand/scripts/o2_table.py.

Subcommands
  plan        the grid of section 10 in the order of the run, one tab-separated line per cell: repeat, N, placement,
              port of the connections, collector, Hz, seconds. Repeats outermost, N ascending, placement (service port,
              then the other port), collector (svcstate, then srvext); within each block of one (repeat, N, placement,
              collector) the four frequencies in an order drawn with a fixed seed,
              random.Random("<SEED>/<part>/<repeat>/<N>/<placement>/<collector>").sample(FREQS_HZ, 4).
  ports       the service port and the other port (for the runner)
  clients     opens N established connections from 127.0.0.1-127.0.0.4 (round robin; IP_BIND_ADDRESS_NO_PORT, so
              28 232 ports of ip_local_port_range per address) to 127.0.0.1:<port>, one at a time; each sends one
              keep-alive GET and reads the head of the answer, then stays idle, so that the holder's keepalive_timeout
              600s keeps it through the block. Raises RLIMIT_NOFILE to 1 048 576, writes <ready>.pid at once and the
              ready file when done, holds the connections until SIGTERM or SIGINT (blocked and taken with sigwait: no
              wake-up while idle) and closes them with RST (SO_LINGER 0), so no TIME_WAIT is left for the next block.
  cell        one cell in this process: imports the agent stand/mininet/svcstate.py (tag d2r, unchanged; its sha256 is
              recorded) or the collector stand/mininet/srvext.py, sets its module global EVERY_S = 1/f (svcstate.py:41,
              166) and calls its main() with --until now + seconds. Cost: 100 * (user + sys CPU time of this process
              during the call of main(), from getrusage(RUSAGE_SELF) just before and just after it, the source of
              svcstate.py:180-185) / the wall time of the call: numerator and denominator on the same interval, so
              the start of the interpreter and the imports of the cell process are left out. The collector's own
              summary (svcstate.py:180-185, the formula of d2pilot_eval.agent_cost), whose CPU counts them too, is kept
              as the cross-check cost_summary_pct. Achieved rate: samples without an error (the collector's summary,
              else its lines) per second of the call. Writes result.json in the cell directory.
  record      adds what the runner measured around a cell (established connections before and after by ss, machine
              load, /proc/stat, /proc/net/sockstat) to result.json and appends the cell to cells.jsonl
  conditions  machine, kernel tables of this namespace, limits, nginx, GPU and its services, top processes, code hashes

    python -I stand/scripts/o2_agent.py plan --part main|netns [--collectors svcstate,srvext] [--check]
    python -I stand/scripts/o2_agent.py clients --n 10000 --port 8000 --ready clients.json
    python -I stand/scripts/o2_agent.py cell --collector svcstate --hz 10 --seconds 60 --port 8000 --dir cells/x
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import resource
import signal
import socket
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
MN = os.path.join(TREE, "stand", "mininet")
sys.path[:0] = [p for p in (MN, os.path.join(TREE, "src")) if p not in sys.path]

SERVICE_PORT = 8000                 # the service port of the stand, svcstate --port default
OTHER_PORT = 8010                   # placement "other port": free in the root namespace of the machine on 14.11
PORT_OF = {"service": SERVICE_PORT, "other": OTHER_PORT}
DST = "127.0.0.1"
ADDRS = ("127.0.0.1", "127.0.0.2", "127.0.0.3", "127.0.0.4")
PORTS_PER_ADDR = 28_232             # net.ipv4.ip_local_port_range 32768-60999
NOFILE = 1_048_576
N_GRID = {"main": (0, 1_000, 10_000, 50_000, 100_000), "netns": (0, 1_000, 10_000)}
PLACEMENTS = {"main": ("service", "other"), "netns": ("service",)}
FREQS_HZ = (1, 2, 5, 10)
REPEATS = 3
CELL_S = 60.0
N_CHECK = (0, 200)                  # the pipeline check (either part): tiny settings, its numbers are not results
CHECK_REPEATS = 1
CHECK_CELL_S = 5.0
SEED = 20261114
COLLECTORS = ("svcstate", "srvext")
COUNT_FIELD = {"svcstate": "established", "srvext": "open"}     # connections of the service port in a sample
SVCSTATE_D2R_SHA256 = "956021abc1d7782beba006f519c5ac6ca28d501fbc598c489e5b32dea7baac6e"
# srvext.py runs as on a host of [O] 1 but without the status thread (the holder has no status page): the access log is
# the holder's, empty (access_log off), so its tail costs what an idle server's does; O2_SRVEXT_ARGS replaces this
SRVEXT_EXTRA = "--access-log {access_log}"
GPU_SERVICES = ("llama-server.service", "rerank-server.service", "rebooter.service")
NGINX = "/usr/sbin/nginx"
REQUEST = b"GET / HTTP/1.1\r\nHost: o2\r\n\r\n"
IP_BIND_ADDRESS_NO_PORT = getattr(socket, "IP_BIND_ADDRESS_NO_PORT", 24)
STOP_SIGNALS = {signal.SIGTERM, signal.SIGINT}
SYSCTLS = ("net/ipv4/tcp_ehash_entries", "net/ipv4/tcp_child_ehash_entries", "net/core/somaxconn",
           "net/ipv4/ip_local_port_range", "fs/nr_open")
CODE_FILES = ("stand/mininet/svcstate.py", "stand/mininet/srvext.py", "stand/scripts/o2_agent.py",
              "stand/scripts/o2_hold.sh", "stand/scripts/o2_measure.sh", "stand/scripts/o2_table.py")


# --------------------------------------------------------------------------------------------------------- plan
def grid(part, collectors=("svcstate",), check=False, seed=SEED):
    """The cells of the run in their order (dicts: rep, n, placement, port, collector, hz, seconds)."""
    import random
    if part not in N_GRID:
        raise ValueError("part must be one of %s" % ", ".join(sorted(N_GRID)))
    collectors = tuple(collectors)
    if not collectors or any(c not in COLLECTORS for c in collectors) or len(set(collectors)) != len(collectors):
        raise ValueError("collectors must be distinct names of %s" % ", ".join(COLLECTORS))
    ns, reps, secs = (N_CHECK, CHECK_REPEATS, CHECK_CELL_S) if check else (N_GRID[part], REPEATS, CELL_S)
    cells = []
    for rep in range(1, reps + 1):
        for n in ns:
            for place in PLACEMENTS[part]:
                for coll in collectors:
                    rng = random.Random("%d/%s/%d/%d/%s/%s" % (seed, part, rep, n, place, coll))
                    for hz in rng.sample(FREQS_HZ, len(FREQS_HZ)):
                        cells.append(dict(rep=rep, n=n, placement=place, port=PORT_OF[place], collector=coll, hz=hz,
                                          seconds=secs))
    return cells


def plan_lines(cells):
    return ["%d\t%d\t%s\t%d\t%s\t%d\t%g" % (c["rep"], c["n"], c["placement"], c["port"], c["collector"], c["hz"],
                                            c["seconds"]) for c in cells]


# ------------------------------------------------------------------------------------------------------ clients
class AnswerError(Exception):
    """The holder closed the connection or did not answer 2xx."""


def raise_nofile(want=NOFILE):
    """Soft RLIMIT_NOFILE up to `want` (at most the hard limit); the limits after."""
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    new = want if hard == resource.RLIM_INFINITY else min(want, hard)
    if soft < new:
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (new, hard))
        except (ValueError, OSError):
            pass
    return resource.getrlimit(resource.RLIMIT_NOFILE)


def rst_close(s):
    """Close with RST (SO_LINGER on, 0 s): neither side keeps a TIME_WAIT socket."""
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    except OSError:
        pass
    s.close()


def open_one(addr, port, dst=DST, timeout=10.0):
    """One established connection from `addr` (port chosen by connect) with one keep-alive GET answered."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.IPPROTO_IP, IP_BIND_ADDRESS_NO_PORT, 1)
        s.bind((addr, 0))
        s.settimeout(timeout)
        s.connect((dst, port))
        s.sendall(REQUEST)
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = s.recv(4096)
            if not chunk:
                raise AnswerError("closed before the answer")
            head += chunk
            if len(head) > 65536:
                raise AnswerError("answer head longer than 64 KiB")
        line = head.split(b"\r\n", 1)[0]
        if not line.startswith(b"HTTP/1.1 2"):
            raise AnswerError(line[:80].decode("latin-1"))
        s.settimeout(None)
        return s
    except BaseException:
        rst_close(s)
        raise


def _err_key(exc):
    if isinstance(exc, AnswerError):
        return "answer"
    if isinstance(exc, TimeoutError):
        return "timeout"
    code = getattr(exc, "errno", None)
    return errno.errorcode.get(code, str(code)) if code else type(exc).__name__


def open_connections(n, port, addrs=ADDRS, dst=DST, timeout=10.0, max_fail_run=100, stop=lambda: False):
    """Opens connections one at a time until n are established, `max_fail_run` attempts in a row failed or stop()
    is true. Returns (sockets, statistics)."""
    if n < 0 or n > len(addrs) * PORTS_PER_ADDR:
        raise ValueError("n = %d is outside 0..%d (%d ports per source address)"
                         % (n, len(addrs) * PORTS_PER_ADDR, PORTS_PER_ADDR))
    socks, per_addr, errors = [], dict.fromkeys(addrs, 0), {}
    attempts = failed = fail_run = 0
    first_error = None
    t0 = time.time()
    while len(socks) < n and fail_run < max_fail_run and not stop():
        addr = addrs[attempts % len(addrs)]
        attempts += 1
        try:
            s = open_one(addr, port, dst, timeout)
        except (OSError, AnswerError) as exc:
            failed += 1
            fail_run += 1
            k = _err_key(exc)
            errors[k] = errors.get(k, 0) + 1
            first_error = first_error or "%s: %s" % (addr, exc)
            continue
        socks.append(s)
        per_addr[addr] += 1
        fail_run = 0
    return socks, dict(requested=n, established=len(socks), attempts=attempts, failed=failed, errors=errors,
                       first_error=first_error, per_addr=per_addr, open_s=round(time.time() - t0, 3))


def _pending_stop():
    return bool(signal.sigpending() & STOP_SIGNALS)


def cmd_clients(a):
    signal.pthread_sigmask(signal.SIG_BLOCK, STOP_SIGNALS)       # taken by sigwait below, polled while opening
    _write_atomic(a.ready + ".pid", "%d\n" % os.getpid())
    nofile = raise_nofile()
    addrs = tuple(x for x in a.addrs.split(",") if x)
    if a.n > len(addrs) * PORTS_PER_ADDR:
        raise SystemExit("o2_agent clients: %d connections need more than %d source addresses" % (a.n, len(addrs)))
    socks, st = open_connections(a.n, a.port, addrs, a.dst, a.timeout, stop=_pending_stop)
    st.update(pid=os.getpid(), port=a.port, dst=a.dst, addrs=list(addrs), nofile=list(nofile),
              t_ready=round(time.time(), 3), stopped_while_opening=_pending_stop())
    _write_atomic(a.ready, json.dumps(st, sort_keys=True) + "\n")
    print(json.dumps(st, sort_keys=True), flush=True)
    sig = signal.sigwait(STOP_SIGNALS)
    t = time.time()
    for s in socks:
        rst_close(s)
    print(json.dumps(dict(signal=int(sig), closed=len(socks), close_s=round(time.time() - t, 3))), flush=True)
    return 0


# --------------------------------------------------------------------------------------------------------- cell
def cost_pct(summary):
    """100 * (cpu_user_s + cpu_sys_s) / wall_s of a collector's own summary (the formula of
    stand/scripts/d2pilot_eval.agent_cost): the cross-check of a cell, not its cost."""
    return 100.0 * (summary["cpu_user_s"] + summary["cpu_sys_s"]) / max(1e-9, summary["wall_s"])


def _median(v):
    if not v:
        return None
    v = sorted(v)
    m = len(v) // 2
    return float(v[m]) if len(v) % 2 else (v[m - 1] + v[m]) / 2.0


def read_records(path, field="established"):
    """Counts of a collector's JSON lines (a line with an "error" key is an error) and the connections of the service
    port that it saw (`field`: established of svcstate.py, open of srvext.py)."""
    ticks = errors = bad = 0
    est, ts = [], []
    try:
        fh = open(path, encoding="utf-8")
    except OSError:
        return None
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if not isinstance(r, dict):
                bad += 1
            elif "error" in r:
                errors += 1
            else:
                ticks += 1
                if isinstance(r.get("t"), (int, float)):
                    ts.append(float(r["t"]))
                if isinstance(r.get(field), (int, float)):
                    est.append(r[field])
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    med = _median(gaps)
    return dict(records=ticks, error_records=errors, unreadable_lines=bad, count_field=field, est_median=_median(est),
                est_min=min(est) if est else None, est_max=max(est) if est else None,
                gap_median_s=None if med is None else round(med, 4), gap_max_s=round(max(gaps), 3) if gaps else None)


def cmd_cell(a):
    """The measured part is the call of the collector's main(); everything else is done after it."""
    os.makedirs(a.dir, exist_ok=True)
    path = os.path.join(a.mn, a.collector + ".py")
    res = dict(collector=a.collector, file=_rel(path), hz=a.hz, every_s=1.0 / a.hz, seconds=a.seconds, port=a.port,
               pid=os.getpid(), python=sys.version.split()[0])
    mod = None
    if not os.path.isfile(path):
        res["skipped"] = "%s absent" % _rel(path)
    else:
        if a.mn not in sys.path[:1]:
            sys.path.insert(0, a.mn)
        try:
            mod = __import__(a.collector)
        except Exception as exc:                    # noqa: BLE001 (a collector of another author: any failure)
            res["skipped"] = "import failed: %r" % (exc,)
        else:
            if not callable(getattr(mod, "main", None)) or not hasattr(mod, "EVERY_S"):
                res["skipped"] = "%s has no main() or no module global EVERY_S" % _rel(path)
                mod = None
    if mod is not None:
        out = os.path.join(a.dir, a.collector + ".jsonl")
        summ = os.path.join(a.dir, a.collector + "_summary.json")
        extra = []
        if a.collector == "srvext":
            import shlex
            extra = [x.replace("{access_log}", a.access_log)
                     for x in shlex.split(os.environ.get("O2_SRVEXT_ARGS", SRVEXT_EXTRA))]
        mod.EVERY_S = 1.0 / a.hz
        ru0 = resource.getrusage(resource.RUSAGE_SELF)
        t0 = time.time()
        argv = ["--out", out, "--summary", summ, "--port", str(a.port), "--until", "%.6f" % (t0 + a.seconds)] + extra
        rc, exc_txt = None, None
        try:
            rc = mod.main(argv)
        except SystemExit as exc:
            rc, exc_txt = exc.code, "SystemExit(%r)" % (exc.code,)
        except Exception as exc:                    # noqa: BLE001
            exc_txt = repr(exc)
        t1 = time.time()
        ru1 = resource.getrusage(resource.RUSAGE_SELF)
        # ---- the measured part ends here
        wall = t1 - t0
        cpu_u, cpu_s = ru1.ru_utime - ru0.ru_utime, ru1.ru_stime - ru0.ru_stime
        wrapper = dict(cpu_user_s=round(cpu_u, 4), cpu_sys_s=round(cpu_s, 4), wall_s=round(wall, 4),
                       cpu_before_main_s=round(ru0.ru_utime + ru0.ru_stime, 4),
                       cpu_process_s=round(ru1.ru_utime + ru1.ru_stime, 4))
        summary = _read_json(summ)
        records = read_records(out, COUNT_FIELD[a.collector])
        res.update(argv=argv, rc=rc, exception=exc_txt, summary=summary, wrapper=wrapper, records=records,
                   t_start=round(t0, 3), t_end=round(t1, 3), every_s_after=getattr(mod, "EVERY_S", None))
        if isinstance(summary, dict) and isinstance(summary.get("ticks"), int):
            res["ticks"], res["errors"], res["ticks_source"] = summary["ticks"], summary.get("errors"), "summary"
        elif records is not None:
            res["ticks"], res["errors"], res["ticks_source"] = records["records"], records["error_records"], "records"
        else:
            res["ticks"], res["errors"], res["ticks_source"] = None, None, None
        # the cost: user + sys CPU of the call of main() over its wall time, both on the same interval (the start of
        # the interpreter and the imports of this cell process are left out); the collector's own summary
        # (svcstate.py:180-185), whose CPU counts them too, is kept as the cross-check cost_summary_pct
        res["wall_s"] = round(wall, 3)
        res["cost_pct"] = round(100.0 * (cpu_u + cpu_s) / max(1e-9, wall), 4) if exc_txt is None else None
        res["achieved_hz"] = round(res["ticks"] / wall, 4) if res["ticks"] is not None and wall > 0 else None
        keys = ("cpu_user_s", "cpu_sys_s", "wall_s")
        res["cost_summary_pct"] = (round(cost_pct(summary), 4) if isinstance(summary, dict)
                                   and all(isinstance(summary.get(k), (int, float)) for k in keys) else None)
    if os.path.isfile(path):
        res["sha256"] = _sha256(path)
        if a.collector == "svcstate":
            res["svcstate_d2r"] = res["sha256"] == SVCSTATE_D2R_SHA256
    _write_atomic(os.path.join(a.dir, "result.json"), json.dumps(res, indent=1, sort_keys=True) + "\n")
    return 0


# ------------------------------------------------------------------------------------------------------- record
def parse_kv(items):
    """["k=v", ...] -> {k: int, float, None (empty) or str}."""
    out = {}
    for it in items:
        if "=" not in it:
            raise SystemExit("o2_agent: expected key=value, got %r" % it)
        k, v = it.split("=", 1)
        if v == "":
            out[k] = None
            continue
        for conv in (int, float):
            try:
                out[k] = conv(v)
                break
            except ValueError:
                continue
        else:
            out[k] = v
    return out


def busy_pct(pre, post):
    """Busy share of all CPUs of the machine between two "cpu ..." lines of /proc/stat, %."""
    try:
        a = [int(x) for x in str(pre).split()[1:9]]
        b = [int(x) for x in str(post).split()[1:9]]
    except ValueError:
        return None
    if len(a) < 5 or len(b) != len(a):
        return None
    tot = sum(b) - sum(a)
    idle = (b[3] + b[4]) - (a[3] + a[4])
    return round(100.0 * (tot - idle) / tot, 2) if tot > 0 else None


def parse_loadavg(text):
    p = str(text).split()
    try:
        run, tasks = p[3].split("/")
        return dict(load1=float(p[0]), load5=float(p[1]), load15=float(p[2]), running=int(run), tasks=int(tasks))
    except (IndexError, ValueError):
        return None


def parse_sockstat(text):
    """"TCP: inuse 5 orphan 0 tw 0 alloc 10 mem 1" -> {"inuse": 5, ...}."""
    p = str(text).split()
    if not p or p[0] != "TCP:":
        return None
    try:
        return {p[i]: int(p[i + 1]) for i in range(1, len(p) - 1, 2)}
    except ValueError:
        return None


def one_line(r):
    if r.get("skipped"):
        return "skipped: %s" % r["skipped"]
    f = lambda v, d=2: "-" if v is None else "%.*f" % (d, v)     # noqa: E731
    return ("cost %s %% (own summary %s %%), %s Hz, %s samples, %s errors, established %s/%s, collector sees %s, "
            "machine busy %s %%%s" % (f(r.get("cost_pct")), f(r.get("cost_summary_pct")),
                                      f(r.get("achieved_hz")), r.get("ticks"), r.get("errors"), r.get("est_pre"),
                                      r.get("est_post"), (r.get("records") or {}).get("est_median"),
                                      f(r.get("machine_busy_pct"), 1),
                                      "; exception %s" % r["exception"] if r.get("exception") else ""))


def cmd_record(a):
    path = os.path.join(a.dir, "result.json")
    res = _read_json(path) or {}
    if a.skipped:
        res["skipped"] = a.skipped
    res.update(parse_kv(a.items))
    if "stat_pre" in res or "stat_post" in res:
        res["machine_busy_pct"] = busy_pct(res.pop("stat_pre", None), res.pop("stat_post", None))
    for k in ("load_pre", "load_post"):
        if k in res and not isinstance(res[k], dict):
            res[k] = parse_loadavg(res[k])
    for k in ("sockstat_pre", "sockstat_post"):
        if k in res and not isinstance(res[k], dict):
            res[k] = parse_sockstat(res[k])
    res["cell"] = os.path.basename(os.path.normpath(a.dir))
    os.makedirs(a.dir, exist_ok=True)
    _write_atomic(path, json.dumps(res, indent=1, sort_keys=True) + "\n")
    with open(a.jsonl, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(res, sort_keys=True) + "\n")
    print(one_line(res))
    return 0


# --------------------------------------------------------------------------------------------------- conditions
def _run(cmd, timeout=20.0):
    import subprocess
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)
    return p.returncode, (p.stdout + p.stderr).strip()


def _user_of(pid):
    import pwd
    try:
        uid = os.stat("/proc/%s" % pid).st_uid
    except OSError:
        return None
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def gpu_state():
    rc, gpus = _run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu",
                     "--format=csv,noheader"])
    rc2, apps = _run(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader"])
    procs = []
    if rc2 == 0:
        for line in apps.splitlines():
            p = [x.strip() for x in line.split(",")]
            if len(p) >= 3 and p[0].isdigit():
                procs.append(dict(pid=int(p[0]), user=_user_of(p[0]), name=p[1], used_memory=p[2]))
    services = {}
    for svc in GPU_SERVICES:
        _rc, txt = _run(["systemctl", "is-active", svc])
        services[svc] = txt
    return dict(gpus=gpus if rc == 0 else None, gpu_error=None if rc == 0 else gpus, processes=procs,
                services=services)


def _read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return None


def cmd_conditions(a):
    c = dict(date=time.strftime("%Y-%m-%d %H:%M:%S %z"), t=round(time.time(), 3), host=socket.gethostname(),
             kernel="%s %s" % (os.uname().release, os.uname().version), cpus=os.cpu_count(), python=sys.version)
    cpuinfo = _read("/proc/cpuinfo") or ""
    c["cpu_model"] = next((ln.split(":", 1)[1].strip() for ln in cpuinfo.splitlines() if ln.startswith("model name")),
                          None)
    c["governor"] = _read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    c["loadavg"] = parse_loadavg(_read("/proc/loadavg") or "")
    mem = {ln.split(":")[0]: ln.split(":")[1].strip()
           for ln in (_read("/proc/meminfo") or "").splitlines() if ":" in ln}
    c["mem_total"], c["mem_available"] = mem.get("MemTotal"), mem.get("MemAvailable")
    c["sysctl"] = {k.replace("/", "."): (_read("/proc/sys/" + k) or "").replace("\t", " ") or None for k in SYSCTLS}
    try:
        c["netns_inode"] = os.stat("/proc/self/ns/net").st_ino
    except OSError:
        c["netns_inode"] = None
    c["nofile"] = list(resource.getrlimit(resource.RLIMIT_NOFILE))
    c["sockstat_tcp"] = parse_sockstat(next((ln for ln in (_read("/proc/net/sockstat") or "").splitlines()
                                             if ln.startswith("TCP:")), ""))
    c["nginx"] = _run([NGINX, "-v"])[1]
    c["gpu"] = gpu_state()
    c["top"] = _run(["ps", "-eo", "pid,user,pcpu,etimes,comm", "--sort=-pcpu"])[1]
    if c["top"]:
        c["top"] = c["top"].splitlines()[:12]
    c["code"] = {f: (_sha256(os.path.join(TREE, f)) if os.path.isfile(os.path.join(TREE, f)) else None)
                 for f in CODE_FILES}
    c["svcstate_d2r"] = c["code"]["stand/mininet/svcstate.py"] == SVCSTATE_D2R_SHA256
    c["git"] = dict(head=_run(["git", "-C", TREE, "rev-parse", "HEAD"])[1],
                    describe=_run(["git", "-C", TREE, "describe", "--tags", "--always", "--dirty"])[1])
    c.update(parse_kv(a.items))
    _write_atomic(a.out, json.dumps(c, indent=1, sort_keys=True) + "\n")
    return 0


# -------------------------------------------------------------------------------------------------------- utils
def _rel(p):
    p = os.path.abspath(p)
    return os.path.relpath(p, TREE) if p.startswith(TREE + os.sep) else p


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _write_atomic(path, text):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = "%s.tmp%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def _pos_float(v):
    x = float(v)
    if not x > 0:
        raise argparse.ArgumentTypeError("must be > 0")
    return x


def _port(v):
    x = int(v)
    if not 0 < x < 65536:
        raise argparse.ArgumentTypeError("a TCP port is 1..65535")
    return x


def _count(v):
    x = int(v)
    if x < 0:
        raise argparse.ArgumentTypeError("must be >= 0")
    return x


def _collectors(v):
    out = tuple(x for x in v.split(",") if x)
    if not out or any(x not in COLLECTORS for x in out) or len(set(out)) != len(out):
        raise argparse.ArgumentTypeError("distinct names of %s, comma-separated" % ", ".join(COLLECTORS))
    return out


def build_parser():
    ap = argparse.ArgumentParser(prog="o2_agent.py", description="Article D2, measurement [O] 2: cost of the "
                                                                 "channel S agent outside Mininet")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="the grid of section 10 in the order of the run")
    p.add_argument("--part", choices=sorted(N_GRID), default="main")
    p.add_argument("--collectors", type=_collectors, default=("svcstate",))
    p.add_argument("--check", action="store_true", help="the pipeline check: N in {0, 200}, 5 s cells, one repeat")
    sub.add_parser("ports", help="the service port and the other port")
    p = sub.add_parser("clients", help="open and hold N idle established connections")
    p.add_argument("--n", type=_count, required=True)
    p.add_argument("--port", type=_port, required=True)
    p.add_argument("--ready", required=True, help="ready file (JSON); <ready>.pid is written at start")
    p.add_argument("--addrs", default=",".join(ADDRS))
    p.add_argument("--dst", default=DST)
    p.add_argument("--timeout", type=_pos_float, default=10.0, help="per connection, s")
    p = sub.add_parser("cell", help="one cell of the agent or of the collector")
    p.add_argument("--collector", choices=COLLECTORS, required=True)
    p.add_argument("--hz", type=_pos_float, required=True)
    p.add_argument("--seconds", type=_pos_float, required=True)
    p.add_argument("--port", type=_port, default=SERVICE_PORT, help="the service port the collector watches")
    p.add_argument("--dir", required=True)
    p.add_argument("--access-log", default="", help="the holder's access log, for {access_log} in O2_SRVEXT_ARGS")
    p.add_argument("--mn", default=MN, help=argparse.SUPPRESS)     # tests: another directory of collectors
    p = sub.add_parser("record", help="merge the runner's measurements into result.json, append to cells.jsonl")
    p.add_argument("--dir", required=True)
    p.add_argument("--jsonl", required=True)
    p.add_argument("--skipped", default=None)
    p.add_argument("items", nargs="*", metavar="key=value")
    p = sub.add_parser("conditions", help="conditions of the machine and of this namespace")
    p.add_argument("--out", required=True)
    p.add_argument("items", nargs="*", metavar="key=value")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.cmd == "plan":
        try:
            cells = grid(a.part, a.collectors, a.check)
        except ValueError as exc:
            raise SystemExit("o2_agent plan: %s" % exc)
        print("\n".join(plan_lines(cells)))
        return 0
    if a.cmd == "ports":
        print("%d %d" % (SERVICE_PORT, OTHER_PORT))
        return 0
    return {"clients": cmd_clients, "cell": cmd_cell, "record": cmd_record, "conditions": cmd_conditions}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
