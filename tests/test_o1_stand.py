"""Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, sections 2-5): the stand's part --
the server templates (rendered, parsed by apache2 -t and nginx -t), realsrv.py (start, pages, POST /upload read whole,
access log, status page, stop without leftovers; servers in user space on loopback, no load), the collector srvext.py on
synthetic sockets and logs and next to a real server, flowgen.py without its HTTP sink, the commands of TrafficRunner,
the plans of d2xdev and d2xfresh, the options of run_scenario.py, the record check d2_svc_check.py and the series runner
d2series/d2x_run.sh (queues, load wait, fingerprint; no root)."""
import asyncio
import http.client
import importlib.util
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MN = os.path.join(REPO, "stand", "mininet")
SCRIPTS = os.path.join(REPO, "stand", "scripts")
SRC = os.path.join(REPO, "src")
RUNNER = os.path.join(REPO, "d2series", "d2x_run.sh")
HAVE_APACHE = os.path.exists("/usr/sbin/apache2") and os.path.isdir("/usr/lib/apache2/modules")
HAVE_NGINX = os.path.exists("/usr/sbin/nginx")
needs_runner = pytest.mark.skipif(not os.path.exists(RUNNER),
                                  reason="the series runner d2series/d2x_run.sh is not in this repository")


def _load(name, where=MN):
    spec = importlib.util.spec_from_file_location(name, os.path.join(where, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mods():
    sys.path.insert(0, MN)
    names = ("flowgen", "svcstate", "realsrv", "srvext", "traffic", "attacks", "run_scenario")
    try:
        out = {n: _load(n) for n in names}
        out["svc_check"] = _load("d2_svc_check", SCRIPTS)
        assert "mininet" not in sys.modules
        yield out
    finally:
        sys.path.remove(MN)
        for n in names + ("d2_svc_check",):
            sys.modules.pop(n, None)


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class _Node(object):
    """A Mininet host stand-in: popen in this namespace, in a session of its own (as mnexec -d)."""

    def __init__(self, name):
        self.name = name

    def popen(self, cmd, **kw):
        kw.setdefault("stdout", subprocess.PIPE)
        kw.setdefault("stderr", subprocess.PIPE)
        return subprocess.Popen(cmd, start_new_session=True, **kw)


# ------------------------------------------------------------------------------------------- templates (section 3.2)
def _render(R, branch, tmp, ip="10.0.0.1", port=8000, status_port=8001, www="/srv/dtcg/www"):
    rt = os.path.join(str(tmp), "run", "h1")
    return R.render(branch, "h1", ip, rt, os.path.join(str(tmp), "access_h1.log"), os.path.join(str(tmp), "err_h1.log"),
                    port=port, status_port=status_port, www=www)


def test_templates_render_declared_values(mods, tmp_path):
    R = mods["realsrv"]
    for branch in R.BRANCHES:
        text = _render(R, branch, tmp_path)
        assert "{{" not in text and not re.search(r"\{\{[a-z_]+\}\}", text)
    ap, ae, ng = (_render(R, b, tmp_path) for b in R.BRANCHES)
    for text in (ap, ae):
        lines = [l.strip() for l in text.splitlines()]
        for d in ("ListenBacklog 511", "Timeout 60", "KeepAlive On", "KeepAliveTimeout 5", "MaxKeepAliveRequests 100",
                  "RequestReadTimeout header=20-40,MinRate=500 body=20,MinRate=500", "Listen 10.0.0.1:8000",
                  "Listen 127.0.0.1:8001", "User www-data", "Group www-data", "FallbackResource /index.html",
                  "DirectoryIndex index.html", 'DocumentRoot "/srv/dtcg/www"', "SetHandler server-status"):
            assert d in lines, d
        assert "Listen 8000" not in lines                      # [::]:8000 would be invisible to the AF_INET agent
        assert '%{end:msec}t %D %>s' in text
        assert text.count("CustomLog") == 1                    # only the service port is logged
    mpm = lambda text: {l.split()[0]: l.split()[1] for l in text.splitlines()   # noqa: E731
                        if l.split() and l.split()[0] in ("StartServers", "MinSpareServers", "MaxSpareServers",
                                                          "ServerLimit", "MaxRequestWorkers", "ThreadsPerChild",
                                                          "AsyncRequestWorkerFactor", "MinSpareThreads",
                                                          "MaxSpareThreads")}
    assert "mod_mpm_prefork.so" in ap and "mod_mpm_event.so" not in ap
    assert mpm(ap) == {"StartServers": "5", "MinSpareServers": "5", "MaxSpareServers": "10", "ServerLimit": "256",
                       "MaxRequestWorkers": "256"}
    assert "mod_mpm_event.so" in ae and "mod_mpm_prefork.so" not in ae
    assert mpm(ae) == {"ServerLimit": "16", "ThreadsPerChild": "25", "MaxRequestWorkers": "400",
                       "AsyncRequestWorkerFactor": "2"}
    for m in ("authz_core", "mime", "dir", "alias", "reqtimeout", "status"):
        assert "mod_%s.so" % m in ap
    for d in ("user www-data;", "worker_processes auto;", "worker_connections 768;", "listen 10.0.0.1:8000;",
              "listen 127.0.0.1:8001;", "stub_status;", "try_files $uri /index.html;", "mirror_request_body on;",
              "error_page 405 =200 /index.html;", "root /srv/dtcg/www;"):
        assert d in ng, d
    ngd = "\n".join(_directives(ng))
    assert "keepalive_timeout" not in ngd and "listen 8000" not in ngd     # the package file sets none: 75 s
    assert "$msec $request_time $status" in ngd
    assert "sites-enabled" not in ngd and "conf.d" not in ngd
    assert R.render("nginx", "h1", "10.0.0.1", "/a", "/b", "/c") == R.render("nginx", "h1", "10.0.0.1", "/a", "/b", "/c")
    with pytest.raises(ValueError):
        R.render("lighttpd", "h1", "10.0.0.1", "/a", "/b", "/c")
    with pytest.raises(KeyError):
        R.fill("x {{nope}}", {})


def _directives(text):
    """Directive lines of an nginx configuration (comments and blank lines left out, whitespace normalised)."""
    out = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            out.append(" ".join(line.split()))
    return out


@pytest.mark.skipif(not os.path.exists("/etc/nginx/nginx.conf"), reason="no package nginx.conf")
def test_nginx_template_keeps_the_package_file(mods, tmp_path):
    """Decision 4: every directive of the Ubuntu package's nginx.conf is kept, except its pid, logs and virtual hosts."""
    ng = _directives(_render(mods["realsrv"], "nginx", tmp_path))
    replaced = ("pid ", "error_log ", "access_log ", "include /etc/nginx/conf.d/", "include /etc/nginx/sites-enabled/")
    for d in _directives(open("/etc/nginx/nginx.conf").read()):
        if not d.startswith(replaced):
            assert d in ng, d


def _syntax_ok(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=30)
    return r.returncode, r.stdout


@pytest.mark.skipif(not (HAVE_APACHE and HAVE_NGINX), reason="apache2 or nginx not installed")
def test_templates_parse(mods, tmp_path):
    R = mods["realsrv"]
    for branch in R.BRANCHES:
        d = tmp_path / branch
        (d / "run").mkdir(parents=True)
        conf = d / "server.conf"
        conf.write_text(R.render(branch, "h1", "127.0.0.1", str(d / "run"), str(d / "access.log"), str(d / "error.log"),
                                 port=_free_port(), status_port=_free_port(), www=str(d)))
        cmd = R.command(branch, str(conf), str(d / "run"), str(d / "error.log"))
        test = [c for c in cmd if c not in ("-DFOREGROUND", "-g", "daemon off;")] + ["-t"]
        rc, out = _syntax_ok(test)
        assert rc == 0, out
        assert ("Syntax OK" in out) or ("test is successful" in out), out


# ------------------------------------------------------------------------------------------------- realsrv (section 2)
def test_pages_and_run_name(mods, tmp_path):
    R, F = mods["realsrv"], mods["flowgen"]
    sizes = R.ensure_pages(str(tmp_path / "www"))
    assert sizes == {"index.html": F.HTTP_BODY, "upload": F.HTTP_BODY, "big": F.BIG_BYTES, "p1": 8000, "p2": 40000,
                     "p3": 4000, "p4": 100000}
    for name, n in sizes.items():
        assert os.path.getsize(tmp_path / "www" / name) == n
    (tmp_path / "www" / "p2").write_bytes(b"short")
    t = os.path.getmtime(tmp_path / "www" / "p1")
    R.ensure_pages(str(tmp_path / "www"))
    assert os.path.getsize(tmp_path / "www" / "p2") == 40000 and os.path.getmtime(tmp_path / "www" / "p1") == t
    assert R.run_name("/home/x/DT-CATGARD-d2/runs/stand/d2xfresh/AP/r2401") == "d2xfresh_AP_r2401"
    assert R.run_name("/tmp/somewhere/r9") == "r9"
    assert R.BRANCH_CODES == {"apache-prefork": "AP", "apache-event": "AE", "nginx": "NG", "bounded": "B"}
    assert tuple(mods["traffic"].REAL_SERVERS) == tuple(R.BRANCHES)
    v = R.program_versions()
    assert set(v["packages"]) == set(R.PACKAGES) and "apache2" in v and "nginx" in v


def _get(port, path, method="GET", body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        c.request(method, path, body=body)
        r = c.getresponse()
        return r.status, len(r.read())
    finally:
        c.close()


def _upload_in_two_halves(port, n=40000):
    """POST /upload whose body comes in two halves 0.5 s apart: (bytes answered before the second half, status line,
    length of the answer)."""
    body = b"z" * n
    c = socket.create_connection(("127.0.0.1", port))
    try:
        c.sendall(b"POST /upload HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % n + body[:n // 2])
        c.settimeout(0.5)
        try:
            early = c.recv(100)
        except socket.timeout:
            early = b""
        c.sendall(body[n // 2:])
        c.settimeout(5)
        data = b""
        while b"\r\n\r\n" not in data:
            data += c.recv(65536)
        head, rest = data.split(b"\r\n\r\n", 1)
        length = int([l for l in head.split(b"\r\n") if l.lower().startswith(b"content-length")][0].split(b":")[1])
        while len(rest) < length:
            rest += c.recv(65536)
        return early, head.split(b"\r\n")[0], len(rest)
    finally:
        c.close()


@pytest.mark.parametrize("branch", ["apache-prefork", "apache-event", "nginx"])
def test_real_server_start_pages_log_status_stop(mods, tmp_path, branch):
    if not (HAVE_NGINX if branch == "nginx" else HAVE_APACHE):
        pytest.skip("server not installed")
    R, X = mods["realsrv"], mods["srvext"]
    port, sport = _free_port(), _free_port()
    run_dir = tmp_path / "runs" / "stand" / "d2xtest" / "AP" / "r9999"
    s = R.start(_Node("h1"), branch, str(run_dir), "127.0.0.1", www=str(tmp_path / "www"), run_root=str(tmp_path / "srv"),
                port=port, status_port=sport, listen_timeout=15)
    try:
        assert s.runtime == str(tmp_path / "srv" / "d2xtest_AP_r9999" / "h1")
        assert os.path.dirname(s.conf) == str(run_dir / "traffic") and os.path.exists(s.conf)
        assert len(s.config_sha256) == 64 and s.version and s.info()["config_sha256"] == s.config_sha256
        sizes = {"/": 20000, "/index.html": 20000, "/p1?u=3": 8000, "/p2": 40000, "/p3": 4000, "/p4": 100000,
                 "/big": 1 << 20, "/no/such/page": 20000, "/?r=1": 20000}
        for path, n in sizes.items():
            assert _get(port, path) == (200, n), path
        early, status, n = _upload_in_two_halves(port)
        assert early == b"" and status.startswith(b"HTTP/1.1 200") and n == 20000      # answered after the whole body
        time.sleep(0.3)
        lines = [l for l in open(s.access_log, "rb").read().splitlines() if l.strip()]
        assert len(lines) == len(sizes) + 1
        parsed = [X.parse_line(l, s.log_format) for l in lines]
        assert all(p is not None and p[2] == 200 and abs(p[0] - time.time()) < 30 for p in parsed)
        assert parsed[-1][1] >= 400.0                          # the upload's duration includes reading its body
        assert b"POST /upload" in lines[-1]
        st = X.poll_status(s.status_url.replace(":8001/", ":%d/" % sport), s.log_format, timeout=3)
        assert ("active" in st) if branch == "nginx" else ("BusyWorkers" in st and isinstance(st["Scoreboard"], dict))
        assert len(R.leftovers(s)) >= 2                        # master and workers
    finally:
        out = R.stop(s)
    assert out["sigterm"] and out["exit_code"] == 0 and out["left"] == [] and R.leftovers(s) == []


@pytest.mark.skipif(not HAVE_APACHE, reason="apache2 not installed")
def test_real_server_that_cannot_listen(mods, tmp_path):
    R = mods["realsrv"]
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    port = busy.getsockname()[1]
    try:
        with pytest.raises(R.ServerError):
            R.start(_Node("h2"), "apache-prefork", str(tmp_path / "r1"), "127.0.0.1", www=str(tmp_path / "www"),
                    run_root=str(tmp_path / "srv"), port=port, status_port=_free_port(), listen_timeout=5)
        conf = str(tmp_path / "r1" / "traffic" / "httpd_h2.conf")
        assert not [p for p in os.listdir("/proc") if p.isdigit() and conf in mods["realsrv"]._cmdline(int(p))]
    finally:
        busy.close()


# ------------------------------------------------------------------------------------------------- srvext (section 2)
def test_srvext_record_fields_and_constants(mods):
    F, X, S = mods["flowgen"], mods["srvext"], mods["svcstate"]
    assert set(F.ServerMetrics().snapshot(time.time())) == {"open", "header", "header_gt_keepalive", "busy", "done_1s",
                                                            "p95_ms"}
    assert X.KEEPALIVE_TIMEOUT_S == F.KEEPALIVE_TIMEOUT_S and X.EVERY_S == S.EVERY_S == 0.1
    assert X.p95([]) is None and X.p95([3.0]) == 3.0
    v = [float(i) for i in range(1, 41)]
    m = F.ServerMetrics()
    for d in v:
        m.done.append((time.time(), d / 1000.0))
    assert X.p95(v) == m.snapshot(time.time())["p95_ms"]   # the same percentile as the bounded server


def test_srvext_sockets_header_and_age(mods):
    X = mods["srvext"]
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(16)
    port = srv.getsockname()[1]
    clients, accepted = [], []
    try:
        for _ in range(5):
            clients.append(socket.create_connection(("127.0.0.1", port)))
        for _ in range(3):                                     # 3 accepted, 2 left in the accept queue (no inode)
            accepted.append(srv.accept()[0])
        accepted[0].sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")   # one answered: data segment out
        clients[1].sendall(b"GET / HTTP/1.1\r\nHost")                          # a header being read, not answered
        time.sleep(0.2)
        socks = X.server_sockets(port)
        states = [st for st, _, _, _ in socks]
        assert states.count(10) == 1 and states.count(1) == 5
        acc = [x for x in socks if x[0] == 1 and x[1]]
        assert len(acc) == 3 and sorted(x[3] for x in acc) == [0, 0, 1]
        assert all(len(x[2]) == 8 for x in socks)
        col = X.Collector(port)
        t = time.time()
        r = col.sample(t)
        assert r == {"open": 3, "header": 2, "header_gt_keepalive": 0, "busy": 3, "done_1s": None, "p95_ms": None}
        r = col.sample(t + 5.5)                                # the accept moment stays that of the first sample
        assert r["header"] == 2 and r["header_gt_keepalive"] == 2
        accepted[2].close()
        time.sleep(0.1)
        r = col.sample(t + 6.0)
        assert r["open"] == 2 and r["header_gt_keepalive"] == 1 and len(col.accepted_at) == 2
    finally:
        for s in clients + accepted:
            s.close()
        srv.close()


def test_srvext_access_log_window(mods, tmp_path):
    X = mods["srvext"]
    assert X.parse_line(b"1794639940234 165 200 127.0.0.1 \"GET / HTTP/1.1\"") == (1794639940.234, 0.165, 200)
    assert X.parse_line(b"1794639951.361 0.602 404 127.0.0.1 \"GET / HTTP/1.1\"") == (1794639951.361, 602.0, 404)
    assert X.parse_line(b"1794639951.361 0.602 200 x", "nginx")[1] == 602.0
    assert X.parse_line(b"garbage") is None and X.parse_line(b"a b c") is None
    log = tmp_path / "access.log"
    log.write_bytes(b"")
    tail = X.LogTail(str(log), "apache")
    t = 1000.0
    with open(log, "ab") as fh:                                # Apache: end in ms, duration in us
        fh.write(b"998500 1000 200 a \"x\"\n")                 # older than the window when first read: late
        fh.write(b"999200 2000 200 a \"x\"\n999500 3000 408 a \"x\"\n999900 4000 304 a \"x\"\n1000200 5000 200 a \"x\"\n")
        fh.write(b"1000000 7000 2")                             # an incomplete line waits for its end
    assert tail.window(t) == (2, 4.0)                          # 999.2 and 999.9 (the 408 is not a success)
    with open(log, "ab") as fh:
        fh.write(b"00 a \"x\"\n")
    assert tail.window(t + 0.3) == (3, 7.0)                    # 999.9, 1000.0 (7 ms), 1000.2; 999.2 left the window
    assert tail.window(t + 5.0) == (0, None)
    assert tail.counts == {"2xx": 4, "3xx": 1, "4xx": 1, "late": 1}
    ng = X.LogTail(str(tmp_path / "ng.log"))
    (tmp_path / "ng.log").write_bytes(b"999.5 0.010 200 a \"x\"\n999.6 0.020 200 a \"x\"\n")
    assert ng.window(1000.0) == (2, 20.0)                      # auto: the decimal point tells nginx
    missing = X.LogTail(str(tmp_path / "none.log"))
    with pytest.raises(OSError):
        missing.window(1000.0)


def test_srvext_status_pages(mods):
    X = mods["srvext"]
    ng = X.parse_status("Active connections: 3 \nserver accepts handled requests\n 11 11 12 \n"
                        "Reading: 1 Writing: 1 Waiting: 1 \n", "nginx")
    assert ng == {"active": 3, "accepts": 11, "handled": 11, "requests": 12, "reading": 1, "writing": 1, "waiting": 1}
    ap = X.parse_status("127.0.0.1\nServerMPM: prefork\nTotal Accesses: 12\nCPULoad: .25\nBusyWorkers: 2\n"
                        "Scoreboard: _RW_K..\n", "apache")
    assert ap["Total Accesses"] == 12 and ap["CPULoad"] == 0.25 and ap["ServerMPM"] == "prefork"
    assert ap["Scoreboard"] == {"_": 2, "R": 1, "W": 1, "K": 1, ".": 2}
    with pytest.raises(ValueError):
        X.parse_status("<html>no</html>", "nginx")


def test_srvext_records_build_as_server_records(mods):
    """The data set reads srvext.py's records as it reads the bounded server's (stand.py:97-112, 130-142)."""
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data import stand
    finally:
        sys.path.remove(SRC)
    rec = {"t": 1.0, "open": 4, "header": 3, "header_gt_keepalive": 1, "busy": 4, "done_1s": 0, "p95_ms": None}
    got = {n: stand._field(rec, f, z) for n, (k, f, z) in stand._SERVICE_SOURCE.items() if k == "server"}
    assert got == {"svc_reading": 3.0, "svc_reading_long": 1.0, "svc_busy": 4.0, "svc_done_rate": 0.0, "svc_p95_ms": 0.0}
    err = {n: stand._field({"t": 1.0, "error": "x"}, f, z) for n, (k, f, z) in stand._SERVICE_SOURCE.items()
           if k == "server"}
    assert all(v != v for v in err.values())                   # NaN: missing


def test_srvext_unreadable_log_keeps_socket_features(mods, tmp_path):
    """A sample whose access log cannot be read keeps features 2-4 and leaves 6 and 7 out: the data set reads them as
    missing (a null p95_ms would read as 0) and the record check counts the record as incomplete."""
    X, C = mods["srvext"], mods["svc_check"]
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data import stand
    finally:
        sys.path.remove(SRC)
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    port = srv.getsockname()[1]
    c = socket.create_connection(("127.0.0.1", port))
    a, _ = srv.accept()
    log = tmp_path / "access.log"
    try:
        col = X.Collector(port, str(log), "apache")
        r = col.sample(time.time())                            # the log does not exist yet
        assert r == {"open": 1, "header": 1, "header_gt_keepalive": 0, "busy": 1}
        got = {n: stand._field(dict(t=1.0, **r), f, z) for n, (k, f, z) in stand._SERVICE_SOURCE.items() if k == "server"}
        assert got["svc_reading"] == 1.0 and got["svc_busy"] == 1.0
        assert got["svc_done_rate"] != got["svc_done_rate"] and got["svc_p95_ms"] != got["svc_p95_ms"]   # NaN, not 0
        assert C._usable(dict(t=1.0, **r), agent=False) == "fields"
        assert col.log.counts["read_error"] == 1 and col.log_first_error.startswith("FileNotFoundError")
        t = time.time()
        log.write_bytes(b"%d 2000 200 a \"x\"\n" % int((t - 0.5) * 1000))
        r = col.sample(t)
        assert r["done_1s"] == 1 and r["p95_ms"] == 2.0 and C._usable(dict(t=t, **r), agent=False) == ""
    finally:
        c.close()
        a.close()
        srv.close()


def _run_srvext(args, wrapper_every=None, timeout=20):
    code = "import sys; sys.path.insert(0, %r); import srvext; " % MN
    if wrapper_every is not None:
        code += "srvext.EVERY_S = %r; " % wrapper_every
    code += "sys.exit(srvext.main(%r))" % (args,)
    return subprocess.run([sys.executable, "-I", "-c", code], timeout=timeout, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True)


def test_srvext_main_and_wrapper_interface(mods, tmp_path):
    """The interface of [O] 2 (protocol section 10): main(argv) with --out --summary --port --until --access-log; the
    module global EVERY_S read on every tick; the summary keys of svcstate.py."""
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(8)
    port = srv.getsockname()[1]
    c = socket.create_connection(("127.0.0.1", port))
    a, _ = srv.accept()
    log = tmp_path / "access.log"
    log.write_bytes(b"")
    try:
        out, summ = tmp_path / "x.jsonl", tmp_path / "x.json"
        r = _run_srvext(["--out", str(out), "--summary", str(summ), "--port", str(port), "--until",
                         "%.3f" % (time.time() + 1.3), "--access-log", str(log)])
        assert r.returncode == 0, r.stdout
        rows = [json.loads(l) for l in open(out)]
        assert len(rows) >= 8 and all(set(x) == {"t", "open", "header", "header_gt_keepalive", "busy", "done_1s",
                                                 "p95_ms"} for x in rows)
        assert all(x["open"] == 1 and x["header"] == 1 and x["done_1s"] == 0 and x["p95_ms"] is None for x in rows)
        s = json.load(open(summ))
        for k in ("cpu_user_s", "cpu_sys_s", "wall_s", "ticks", "errors", "lag_ms", "access_log"):
            assert k in s
        assert s["ticks"] == len(rows) and s["errors"] == 0 and s["every_s"] == 0.1
        out2 = tmp_path / "y.jsonl"
        r = _run_srvext(["--out", str(out2), "--summary", str(tmp_path / "y.json"), "--port", str(port), "--until",
                         "%.3f" % (time.time() + 1.6)], wrapper_every=0.5)
        assert r.returncode == 0, r.stdout
        t = [json.loads(l)["t"] for l in open(out2)]
        # as svcstate.py, the loop checks --until before it sleeps to the next tick: one sample may fall just after it
        assert 2 <= len(t) <= 5 and all(abs(b - a - 0.5) < 0.2 for a, b in zip(t, t[1:]))
        assert json.load(open(tmp_path / "y.json"))["every_s"] == 0.5
        assert json.loads(open(out2).readline())["done_1s"] is None        # no access log: features 6, 7 null
        bad = _run_srvext(["--out", str(out2), "--status-url", "http://127.0.0.1:1/x"])
        assert bad.returncode == 2                             # --status-url without --status-out
    finally:
        c.close()
        a.close()
        srv.close()


@pytest.mark.skipif(not HAVE_APACHE, reason="apache2 not installed")
def test_srvext_next_to_a_real_server(mods, tmp_path):
    R = mods["realsrv"]
    port, sport = _free_port(), _free_port()
    s = R.start(_Node("h3"), "apache-prefork", str(tmp_path / "r3"), "127.0.0.1", www=str(tmp_path / "www"),
                run_root=str(tmp_path / "srv"), port=port, status_port=sport)
    try:
        out, stat = tmp_path / "svcsrv_h3.jsonl", tmp_path / "svcstatus_h3.jsonl"
        p = subprocess.Popen([sys.executable, os.path.join(MN, "srvext.py"), "--out", str(out), "--summary",
                              str(tmp_path / "s.json"), "--port", str(port), "--access-log", s.access_log,
                              "--log-format", s.log_format, "--status-url", s.status_url.replace(":8001/", ":%d/" % sport),
                              "--status-out", str(stat), "--until", "%.3f" % (time.time() + 3.2)])
        time.sleep(0.4)
        keep = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        keep.request("GET", "/p3")
        keep.getresponse().read()                              # answered and kept alive: open, not header
        part = socket.create_connection(("127.0.0.1", port))
        part.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n")         # the header not complete: header
        for i in range(3):
            assert _get(port, "/?r=%d" % i)[0] == 200
        time.sleep(1.0)
        part.close()
        keep.close()
        p.wait(15)
        rows = [json.loads(l) for l in open(out)]
        # the partial request is held about 1 s (10 samples) next to the kept-alive one; a short GET may add one at a
        # sample now and then
        assert sum(x["header"] == 1 and x["open"] == 2 for x in rows) >= 5
        assert max(x["header"] for x in rows) <= 2 and max(x["open"] for x in rows) <= 3
        assert max(x["done_1s"] for x in rows) == 4 and any(x["p95_ms"] is not None for x in rows)
        st = [json.loads(l) for l in open(stat)]
        assert len(st) >= 2 and all("status" in x and x["status"].get("ServerMPM") == "prefork" for x in st)
        summ = json.load(open(tmp_path / "s.json"))
        assert summ["errors"] == 0 and summ["status"]["ok"] == len(st)
    finally:
        R.stop(s)


# ------------------------------------------------------------------------------------------------ flowgen (section 2)
def test_flowgen_external_has_no_http_sink(mods):
    F = mods["flowgen"]

    async def run():
        tp, up, hp = _free_port(), _free_port(), _free_port()
        servers, udp = await F.start_sinks("127.0.0.1", F.Stats(), tp, up, hp, http_server="external")
        try:
            assert len(servers) == 1
            r, w = await asyncio.open_connection("127.0.0.1", tp)          # the TCP sink stays
            w.close()
            with pytest.raises(OSError):
                await asyncio.open_connection("127.0.0.1", hp)             # nothing on the HTTP port
            assert udp.get_extra_info("sockname")[1] == up                 # the UDP sink stays
        finally:
            for s in servers:
                s.close()
            udp.close()
        servers, udp = await F.start_sinks("127.0.0.1", F.Stats(), _free_port(), _free_port(), _free_port())
        assert len(servers) == 2                                           # the default keeps its HTTP sink
        for s in servers:
            s.close()
        udp.close()
    asyncio.run(run())
    with pytest.raises(SystemExit):
        F.main(["--http-server", "external", "--svc-metrics", "/tmp/never_written.jsonl"])


class _Lines(object):
    def __init__(self):
        self.rows = []

    def write(self, s):
        self.rows.append(s)


def test_get_journal_columns(mods, tmp_path):
    """Section 11, item 4 (failures right after the 100th request of a connection): with --req-conn every row of the GET
    journal ends with the connection and the number of the request on it; without it the row is as before."""
    F = mods["flowgen"]
    old = lambda t, dst, done, lat, why: "%.4f,%s,%d,%s,%s\n" % (                   # noqa: E731  (the format of d2posthoc2)
        t, dst, 1 if done else 0, "" if lat is None else "%.2f" % (lat * 1000.0), why)
    off, on = _Lines(), _Lines()
    a, b = F.Stats(off), F.Stats(on, req_conn=True)
    for args in ((1.5, "10.0.0.2", True, 0.0123, ""), (2.25, "10.0.0.3", False, None, "IncompleteReadError")):
        a.request(*args, conn=7, n=101)
        b.request(*args, conn=7, n=101)
    assert off.rows == [old(1.5, "10.0.0.2", True, 0.0123, ""), old(2.25, "10.0.0.3", False, None, "IncompleteReadError")]
    assert on.rows == [r[:-1] + ",7,101\n" for r in off.rows]

    async def run():
        port = _free_port()

        async def two_then_close(reader, writer):          # a server that closes after two answers (as Apache after
            for _ in range(2):                             # MaxKeepAliveRequests)
                await reader.readuntil(b"\r\n\r\n")
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello")
                await writer.drain()
            writer.close()

        srv = await asyncio.start_server(two_then_close, "127.0.0.1", port)
        st = F.Stats(_Lines(), req_conn=True)
        try:
            f = {"dst": "127.0.0.1", "duration": 5.0, "rate_bps": F.HTTP_BODY * 8.0 / 0.05}
            with pytest.raises(Exception):
                await F.http_flow(f, st, port)
            with pytest.raises(Exception):
                await F.http_flow(dict(f, duration=1.0), st, _free_port())         # nothing listens: a failed connect
        finally:
            srv.close()
        return st.req_log.rows

    rows = [r.rstrip("\n").split(",") for r in asyncio.run(run())]
    assert [(r[2], r[5], r[6]) for r in rows] == [("1", "1", "1"), ("1", "1", "2"), ("0", "1", "3"), ("0", "2", "1")]
    assert rows[2][4] and rows[3][4].startswith("connect:")
    sys.path.insert(0, SCRIPTS)
    try:
        P = _load("d2pilot_eval", SCRIPTS)                 # the reader of the journal takes the first four columns
    finally:
        sys.path.remove(SCRIPTS)
        sys.modules.pop("d2pilot_eval", None)
    (tmp_path / "traffic").mkdir()
    (tmp_path / "traffic" / "req_h1.csv").write_text("".join(off.rows))
    (tmp_path / "traffic" / "req_h2.csv").write_text("".join(on.rows))
    req = P.requests(str(tmp_path), 0.0)
    assert len(req) == 4 and list(req["dst"]) == ["10.0.0.2", "10.0.0.3"] * 2 and list(req["ok"]) == [True, False] * 2
    with pytest.raises(SystemExit):
        F.main(["--req-conn"])                             # without --req-log


# ---------------------------------------------------------------------------------------- traffic.py (section 2, item 4)
def _inventory():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.inventory import build_inventory, topology_from_args
        return json.loads(json.dumps(build_inventory(topology_from_args("fig3_1"))))
    finally:
        sys.path.remove(SRC)


class _Proc(object):
    def __init__(self, cmd):
        self.cmd, self.pid, self.returncode = cmd, 0, None
        self.terminated = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated, self.returncode = True, 0

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.returncode = -9


class _Net(object):
    def __init__(self):
        self.started = []

    def get(self, h):
        net = self

        class N(object):
            name = h

            def popen(self, cmd, **kw):
                p = _Proc(cmd)
                net.started.append((h, cmd))
                return p
        return N()


def test_traffic_runner_commands(mods, tmp_path):
    T, R = mods["traffic"], mods["realsrv"]
    inv = _inventory()
    wd = str(tmp_path / "traffic")
    old = T.TrafficRunner(None, inv, [], wd, python="py", http_server="bounded", svc_agent=True)
    assert old.flowgen_cmd("h1", "s.json", 10.0, 20.0) == [
        "py", T.FLOWGEN, "--bind", "10.0.0.1", "--schedule", "s.json", "--t0", "10.000000", "--stats",
        os.path.join(wd, "stats_h1.json"), "--until", "20.000000", "--http-server", "bounded", "--req-log",
        os.path.join(wd, "req_h1.csv"), "--svc-metrics", os.path.join(wd, "svcsrv_h1.jsonl")]
    assert not old.svc_ext and not old.real
    b = T.TrafficRunner(None, inv, [], wd, python="py", http_server="bounded", svc_agent=True, svc_ext=True)
    assert b.flowgen_cmd("h1", "s.json", 10.0, 20.0) == old.flowgen_cmd("h1", "s.json", 10.0, 20.0)
    assert b.ext_cmd("h2", 20.0) == ["py", T.SRVEXT, "--out", os.path.join(wd, "svcext_h2.jsonl"), "--summary",
                                     os.path.join(wd, "svcext_h2_summary.json"), "--until", "20.000000"]
    servers = {h: R.Server(host=h, branch="nginx", ip=inv["hosts"][h]["ip"], run_dir=str(tmp_path), runtime="/r/" + h,
                           conf="/c/%s.conf" % h, access_log="/l/access_%s.log" % h, error_log="/l/e", out_log="/l/o",
                           log_format="nginx", status_url="http://127.0.0.1:8001/nginx_status", config_sha256="0" * 64,
                           version="v", proc=_Proc([])) for h in inv["hosts"]}
    real = T.TrafficRunner(None, inv, [], wd, python="py", http_server="nginx", svc_agent=True, servers=servers)
    cmd = real.flowgen_cmd("h1", "s.json", 10.0, 20.0)
    assert cmd[cmd.index("--http-server") + 1] == "external" and "--req-log" in cmd and "--svc-metrics" not in cmd
    e = real.ext_cmd("h1", 20.0)
    assert e[e.index("--out") + 1] == os.path.join(wd, "svcsrv_h1.jsonl")
    assert e[e.index("--access-log") + 1] == "/l/access_h1.log" and e[e.index("--log-format") + 1] == "nginx"
    assert e[e.index("--status-out") + 1] == os.path.join(wd, "svcstatus_h1.jsonl") and real.svc_ext
    with pytest.raises(ValueError):
        T.TrafficRunner(None, inv, [], wd, http_server="nginx", svc_agent=True)          # no server handles
    with pytest.raises(ValueError):
        T.TrafficRunner(None, inv, [], wd, http_server="current", svc_agent=True, svc_ext=True)
    rc = T.TrafficRunner(None, inv, [], wd, python="py", http_server="nginx", svc_agent=True, servers=servers,
                         req_conn=True).flowgen_cmd("h1", "s.json", 10.0, 20.0)
    i = rc.index("--req-log")
    assert rc[i + 2] == "--req-conn" and rc[:i + 2] + rc[i + 3:] == cmd                 # only the flag is added
    assert "--req-conn" not in b.flowgen_cmd("h1", "s.json", 10.0, 20.0)
    with pytest.raises(ValueError):
        T.TrafficRunner(None, inv, [], wd, req_conn=True)                                # no GET journal


def test_traffic_runner_start_stop_order(mods, tmp_path, monkeypatch):
    T, R = mods["traffic"], mods["realsrv"]
    inv = _inventory()
    net, events = _Net(), []

    def fake_start(node, branch, run_dir, ip):
        events.append(("start", node.name))
        return R.Server(host=node.name, branch=branch, ip=ip, run_dir=run_dir, runtime="/r", conf="/c/%s" % node.name,
                        access_log="/l/a_%s" % node.name, error_log="/l/e", out_log="/l/o", log_format="apache",
                        status_url="http://127.0.0.1:8001/server-status?auto", config_sha256="1" * 64, version="v",
                        proc=_Proc([]))

    monkeypatch.setattr(R, "start", fake_start)
    monkeypatch.setattr(R, "stop", lambda s: events.append(("stop", s.host)) or {"host": s.host, "left": []})
    servers = T.start_servers(net, inv, "apache-prefork", str(tmp_path), log=lambda *_: None)
    assert [h for _, h in events] == ["h1", "h2", "h3", "h4", "h5", "h6"] and not net.started
    runner = T.TrafficRunner(net, inv, [], str(tmp_path / "traffic"), python="py", http_server="apache-prefork",
                             svc_agent=True, servers=servers, log=lambda *_: None)
    runner.start(t_origin=100.0, until=200.0)
    kinds = [(h, os.path.basename(c[1])) for h, c in net.started]
    assert kinds == [(h, k) for h in sorted(inv["hosts"], key=lambda n: (len(n), n))
                     for k in ("flowgen.py", "svcstate.py", "srvext.py")]
    assert runner.servers_alive() == 6
    runner.stop()
    assert [e for e in events if e[0] == "stop"] == [("stop", h) for h in servers]
    assert json.load(open(tmp_path / "traffic" / "servers_summary.json"))["h1"]["left"] == []

    def failing_start(node, branch, run_dir, ip):
        if node.name == "h3":
            raise R.ServerError("h3 does not listen")
        return fake_start(node, branch, run_dir, ip)
    events.clear()
    monkeypatch.setattr(R, "start", failing_start)
    with pytest.raises(R.ServerError):
        T.start_servers(net, inv, "nginx", str(tmp_path), log=lambda *_: None)
    assert ("stop", "h1") in events and ("stop", "h2") in events                    # those started are stopped


# ----------------------------------------------------------------------------------------- plans (section 4)
def test_x_plans(mods):
    Rs, A = mods["run_scenario"], mods["attacks"]
    lengths = {"sht_slowloris": 120.0, "sht_slowbody": 120.0, "sht_slowread": 120.0, "slow_http": 120.0,
               "http_flood": 60.0, "slow_clients": 120.0, "flash_sessions": 60.0, "flash_httperf": 60.0,
               "flash_saturating": 60.0}
    orders = set()
    for seed in list(range(2301, 2325)) + list(range(2397, 2449)):
        items = Rs.x_episodes(seed)
        assert len(items) == 10 and sum(d for _, _, d in items) == 900.0
        pv = [k for c, k, _ in items if c == "PolicyViolation"]
        assert pv == [("acl_bypass", "rewrite_tunnel", "acl_tamper")[seed % 3]]
        for cls, kind, d in items:
            if cls != "PolicyViolation":
                assert d == lengths[kind]
                assert cls == (A.FLASH if kind in ("slow_clients", "flash_sessions", "flash_httperf",
                                                   "flash_saturating") else "DDoS")
        plan, kinds, length = Rs.plan_xfresh(seed, 30.0)
        assert (plan, kinds, length) == Rs.plan_xdev(seed, 30.0)          # the same plan in both series
        assert length == Rs.X_RUN_S == 1590.0
        order = list(items)
        random.Random(seed).shuffle(order)
        assert [(c, k) for c, k, _ in order] == [(c, k) for (c, _, _), k in zip(plan, kinds)]
        t = 30.0
        for (cls, start, d), (_, _, d0) in zip(plan, order):
            t += 60.0
            assert abs(start - t) < 1e-6 and d == d0
            t += d
        assert abs(length - (t + 60.0)) < 1e-6
        orders.add(tuple(kinds))
    assert len(orders) > 20


def test_x_plan_episodes_draw(mods):
    """Every planned kind draws an episode (attacks.plan_episode of the episodes agent) with its class and kind."""
    Rs, A = mods["run_scenario"], mods["attacks"]
    inv = _inventory()
    try:
        A.plan_episode(A.FLASH, inv, random.Random(1), 60.0, kind="flash_httperf")
        A.plan_episode("DDoS", inv, random.Random(1), 120.0, kind="sht_slowloris")
    except (ValueError, KeyError) as exc:
        pytest.skip("attacks.py does not know the kinds of [O] 1 yet: %s" % exc)
    for seed in (2301, 2302, 2303, 2401):
        plan, kinds, _ = Rs.plan_xfresh(seed, 30.0)
        for i, ((cls, _, d), kind) in enumerate(zip(plan, kinds)):
            ep = A.plan_episode(cls, inv, random.Random(seed * 1000 + i), d, kind=kind)
            assert ep.cls == cls and ep.params.get("kind") == kind and ep.duration == d


def test_run_scenario_options(mods):
    Rs = mods["run_scenario"]
    bad = [["--x-plan", "fresh"],                                          # with the default 1200 s
           ["--x-plan", "fresh", "--duration", "1590", "--rfresh-plan"],
           ["--x-plan", "dev", "--duration", "1590", "--episodes", "none"],
           ["--svc-ext", "on", "--http-server", "nginx", "--svc-agent", "on", "--duration", "1590", "--x-plan", "fresh"],
           ["--svc-ext", "on", "--http-server", "bounded", "--duration", "1590", "--x-plan", "fresh"],
           ["--http-server", "lighttpd"]]
    for argv in bad:
        with pytest.raises(SystemExit) as e:
            Rs.main(["--log", "/dev/null"] + argv)
        assert e.value.code == 2, argv
    assert "mininet" not in sys.modules


# --------------------------------------------------------------------------------- d2_svc_check (section 2, item 10)
def _svc_run(d, n_err=0, n_nofield=0, null_p95=True, server_rows=True):
    (d / "traffic").mkdir(parents=True)
    ev = [{"event": "run_start", "t": 0.0}, {"event": "warmup_end", "t": 100.0}, {"event": "run_end", "t": 200.0}]
    (d / "scenario.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev))
    (d / "traffic" / "sched_h1.json").write_text("[]")
    agent = {"states": {"listen": 1}, "listen_queue": 0, "listen_max": 511, "established": 0,
             "last_data_recv_p50_ms": None, "last_data_recv_p90_ms": None, "bytes_received_p50": None,
             "bytes_received_p90": None, "inc": {"TcpExt.ListenOverflows": 0, "TcpExt.ListenDrops": 0,
                                                 "TcpExt.TCPTimeouts": 0, "Tcp.RetransSegs": 0, "Udp.NoPorts": 0,
                                                 "Icmp.OutDestUnreachs": 0}}
    server = {"open": 1, "header": 0, "header_gt_keepalive": 0, "busy": 1, "done_1s": 2, "p95_ms": None if null_p95 else 1.5}
    ts = [round(100.0 + 0.1 * i, 3) for i in range(1001)]
    with open(d / "traffic" / "svc_h1.jsonl", "w") as fa, open(d / "traffic" / "svcsrv_h1.jsonl", "w") as fs:
        for i, t in enumerate(ts):
            fa.write(json.dumps(dict(t=t, **agent)) + "\n")
            if not server_rows:
                continue
            if i < n_err:
                fs.write(json.dumps({"t": t, "error": "sock_diag: netlink error"}) + "\n")
            elif i < n_err + n_nofield:
                fs.write(json.dumps({k: v for k, v in dict(t=t, **server).items() if k != "busy"}) + "\n")
            else:
                fs.write(json.dumps(dict(t=t, **server)) + "\n")


def test_svc_check_server_errors_and_fields(mods, tmp_path):
    C = mods["svc_check"]
    _svc_run(tmp_path / "ok")
    rep = C.check(str(tmp_path / "ok"))
    assert rep["verdict"] == "PASS" and rep["hosts"]["h1"] == {"agent": 1.0, "server": 1.0}
    _svc_run(tmp_path / "e5", n_err=5)                         # 0.5 % error lines: still at least 99 %
    assert C.check(str(tmp_path / "e5"))["verdict"] == "PASS"
    _svc_run(tmp_path / "e20", n_err=20)                       # 2 %: the old check passed it, the new one does not
    rep = C.check(str(tmp_path / "e20"))
    assert rep["verdict"] == "FAIL" and rep["hosts"]["h1"]["server"] == 0.981
    assert "20 with an error" in rep["errors"][0]
    _svc_run(tmp_path / "f20", n_nofield=20)
    rep = C.check(str(tmp_path / "f20"))
    assert rep["verdict"] == "FAIL" and "20 without all fields" in rep["errors"][0]
    _svc_run(tmp_path / "p95", null_p95=False)
    assert C.check(str(tmp_path / "p95"))["verdict"] == "PASS"
    assert C._usable({"t": 1, "open": 1, "header": 0, "header_gt_keepalive": 0, "busy": 1, "done_1s": None,
                      "p95_ms": None}, agent=False) == "fields"
    _svc_run(tmp_path / "none", server_rows=False)
    assert C.check(str(tmp_path / "none"))["verdict"] == "FAIL"
    assert C.main([str(tmp_path / "ok")]) == 0 and json.load(open(tmp_path / "ok" / "svc_check.json"))["verdict"] == "PASS"
    # the fields are those the data set reads (stand._SERVICE_SOURCE): open is not a feature, a null counter is missing
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data import stand
    finally:
        sys.path.remove(SRC)
    assert C.SOURCE_FIELDS["server"] == tuple((f, z) for k, f, z in stand._SERVICE_SOURCE.values() if k == "server")
    srv = {"t": 1, "header": 0, "header_gt_keepalive": 0, "busy": 1, "done_1s": 0, "p95_ms": None}
    assert C._usable(srv, agent=False) == "" and C._usable({k: v for k, v in srv.items() if k != "p95_ms"}, False) == "fields"
    ag = json.loads(open(tmp_path / "ok" / "traffic" / "svc_h1.jsonl").readline())
    assert C._usable(ag, agent=True) == ""
    assert C._usable(dict(ag, listen_queue=None), agent=True) == "fields"        # no listening socket: missing in the set
    assert C._usable(dict(ag, inc=dict(ag["inc"], **{"Udp.NoPorts": None})), agent=True) == "fields"


EARLIER = Path("/home/bshyryn/DT-CATGARD-d2/runs/stand/d2rdev/r2101")


@pytest.mark.skipif(not (EARLIER / "svc_check.json").exists(), reason="no earlier run directory on this machine")
def test_svc_check_earlier_verdict_unchanged(mods):
    """A record of the fourth study (read only, nothing written): the same verdict and shares as its svc_check.json."""
    old = json.loads((EARLIER / "svc_check.json").read_text())
    new = mods["svc_check"].check(str(EARLIER))
    assert (new["verdict"], new["hosts"], new["errors"], new["expected_samples"]) == (
        old["verdict"], old["hosts"], old["errors"], old["expected_samples"])


# -------------------------------------------------------------------------------------- the series runner (section 5)
def _runner(*args, env=None):
    return subprocess.run(["bash", RUNNER] + list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          universal_newlines=True, timeout=60, env=dict(os.environ, **(env or {})))


@needs_runner
def test_runner_syntax_and_queues():
    assert subprocess.run(["bash", "-n", RUNNER]).returncode == 0
    q = lambda *a: _runner("__queue", *a).stdout.split()      # noqa: E731
    trial = q("trial")
    assert trial == ["d2xtrial:%s:2398:none" % b for b in ("AP", "AE", "NG")] + [
        "d2xtrial:%s:2399:xfresh" % b for b in ("AP", "AE", "NG", "B")] + [
        "d2xtrial:AP:2397:xfresh"]           # deviation 1 (author 14.11.2026 13:49): acl_bypass for the onset check
    assert q("dev") == ["d2xdev:AP:%d:xdev" % s for s in range(2301, 2325)]
    for n in (32, 40, 48):
        fresh = [x.split(":") for x in q("fresh", str(n))]
        assert all(x[0] == "d2xfresh" and x[3] == "xfresh" for x in fresh)
        by = {}
        for _, b, s, _ in fresh:
            by.setdefault(b, []).append(int(s))
        assert by["AP"] == list(range(2401, 2401 + n)) and by["B"] == list(range(2401, 2433))
        assert by["AE"] == by["NG"] == list(range(2401, 2413))
        assert [int(s) for _, _, s, _ in fresh][-max(1, n - 32):] == (list(range(2433, 2401 + n)) if n > 32 else [2432])
        for s in range(2401, 2433):                            # the order of the branches of a seed, by turns
            got = [b for _, b, x, _ in fresh if int(x) == s]
            base = ["AP", "AE", "NG", "B"] if s <= 2412 else ["AP", "B"]
            k = (s - 2401) % 4 if s <= 2412 else (s - 2413) % 2
            assert got == base[k:] + base[:k], s
    assert _runner("bogus").returncode == 1 and _runner("fresh", "36").returncode == 1


@needs_runner
def test_runner_load_wait(tmp_path):
    hi, lo = tmp_path / "hi", tmp_path / "lo"
    hi.write_text("7.25 5.00 4.00 1/100 1\n")
    lo.write_text("6.00 5.00 4.00 1/100 1\n")
    r = _runner("__wait_load", env={"D2X_LOADAVG": str(hi), "D2X_WAIT_S": "0", "D2X_WAIT_N": "60"})
    assert r.stdout.strip().splitlines()[-1] == "LOAD=7.25 WAITED=60 ABOVE=yes"
    r = _runner("__wait_load", env={"D2X_LOADAVG": str(lo), "D2X_WAIT_S": "0"})
    assert r.stdout.strip().splitlines()[-1] == "LOAD=6.00 WAITED=0 ABOVE=no"          # at most 6: no wait


def _function(name):
    text = open(RUNNER).read()
    m = re.search(r"^%s\(\) \{.*?^\}" % name, text, re.S | re.M)
    assert m, name
    return m.group(0)


@needs_runner
def test_runner_fingerprint_covers_templates(tmp_path):
    tree = tmp_path / "tree"
    for d in ("src/x", "stand/mininet/srv_templates", "stand/ryu_app", "configs", "stand/scripts"):
        (tree / d).mkdir(parents=True)
    for f in ("src/x/a.py", "stand/mininet/realsrv.py", "stand/mininet/srv_templates/apache.conf",
              "stand/ryu_app/r.py", "configs/c.yaml", "stand/scripts/run_stand.sh", "stand/scripts/d2_svc_check.py"):
        (tree / f).write_text(f)
    script = _function("tree_print") + "\ntree_print %s\n" % tree
    one = subprocess.run(["bash", "-c", script], stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    (tree / "stand/mininet/srv_templates/apache.conf").write_text("changed")
    two = subprocess.run(["bash", "-c", script], stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    assert len(one) == 64 and one != two


@needs_runner
def test_runner_heaviest_processes():
    text = open(RUNNER).read()
    code = text.split("<<'PYEOF'\n", 1)[1].split("\nPYEOF", 1)[0]
    r = subprocess.run([sys.executable, "-I", "-", str(os.getsid(0))], input=code, stdout=subprocess.PIPE,
                       universal_newlines=True, timeout=30)
    rows = [l.split(" ", 3) for l in r.stdout.splitlines()]
    assert r.returncode == 0 and 1 <= len(rows) <= 3
    assert all(float(c) >= 0 and p.isdigit() and int(p) != os.getpid() for c, p, _, _ in rows)


@needs_runner
@pytest.mark.skipif(not os.path.exists(os.path.expanduser("~/d2x_run.sh")), reason="no ~/d2x_run.sh")
def test_runner_copy_in_home_is_the_same():
    assert open(os.path.expanduser("~/d2x_run.sh")).read() == open(RUNNER).read()
