"""Article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, sections 2 and 3.2): the HTTP
server of the branches AP (Apache httpd 2.4, MPM prefork), AE (MPM event) and NG (nginx) on one Mininet host.

start() renders the host's configuration from the templates in srv_templates/ and runs the server's master in the
foreground as a process of the host (net.get(h).popen, i.e. in its network namespace); stop() ends it. Mininet hosts
share the file system and the PID space, so every host has its own runtime directory /srv/dtcg/run/<run>/<host> (pid
file, Apache's mutexes, nginx's temporary directories); the configuration (traffic/httpd_<host>.conf or
traffic/nginx_<host>.conf), the access log (traffic/access_<host>.log: end time, duration, final status, client, the
request line), the error log and the master's own output (traffic/server_<host>.log) stay in the run directory.

The server listens on <host IP>:8000 over IPv4 only -- the S agent dumps AF_INET sockets only (svcstate.py:49), and
Apache's "Listen 8000" would listen on [::]:8000 -- and gives its status on 127.0.0.1:8001, outside the agent's port
filter (Apache mod_status ?auto, nginx stub_status). The site root /srv/dtcg/www (outside /home, whose mode 750 keeps
www-data out) holds the pages of the bounded server of flowgen.py: index.html 20 000 bytes, p1-p4 8000, 40 000, 4000
and 100 000 bytes, big 1 MiB, upload 20 000 bytes (POST /upload is read whole, then answered with it); any other path
gets index.html. Workers run as www-data, as in the packages' files; the master runs as root (the scenario runs under
sudo) and opens the logs before it forks, so the logs may lie in the run directory.

stop() sends SIGTERM to the master (Apache and nginx then stop at once, with their workers), waits, then sends SIGKILL to
whatever is left of the server: the processes of its session (mnexec -d makes the master a session leader; nginx
renames its workers, so the command line alone would not find them) and those whose command line carries the
configuration path. safe_cleanup() of run_scenario.py kills only `mininet:` shells, so the server's own cleanup is here.

    h = start(net.get("h1"), "apache-prefork", "runs/stand/d2xdev/ap/r2301", "10.0.0.1")
    ...
    summary = stop(h)
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import flowgen  # noqa: E402  (the pages of the bounded server)

TEMPLATES = os.path.join(HERE, "srv_templates")
BRANCHES = ("apache-prefork", "apache-event", "nginx")
BRANCH_CODES = {"apache-prefork": "AP", "apache-event": "AE", "nginx": "NG", "bounded": "B"}
HTTP_PORT = flowgen.HTTP_PORT
STATUS_IP, STATUS_PORT = "127.0.0.1", 8001
WWW = "/srv/dtcg/www"
RUN_ROOT = "/srv/dtcg/run"
APACHE2 = "/usr/sbin/apache2"
NGINX = "/usr/sbin/nginx"
NGINX_MODULES_ENABLED = "/etc/nginx/modules-enabled"  # included by the package's nginx.conf (and by the template)
APACHE_MODULES = "/usr/lib/apache2/modules"
SERVER_USER = SERVER_GROUP = "www-data"
LISTEN_TIMEOUT_S = 20.0
STOP_TIMEOUT_S = 10.0
# page -> (filling byte, size): the answers of the bounded server (flowgen.py:154-177); "upload" answers POST /upload
PAGES = {"index.html": (b"x", flowgen.HTTP_BODY), "upload": (b"x", flowgen.HTTP_BODY), "big": (b"y", flowgen.BIG_BYTES)}
PAGES.update({k.decode().lstrip("/"): (b"x", n) for k, n in flowgen.PAGE_BYTES.items()})
PACKAGES = ("apache2-bin", "nginx", "slowhttptest", "httperf", "curl")
_FIELD = re.compile(r"\{\{([a-z_]+)\}\}")


class ServerError(RuntimeError):
    """A server did not come up (it exited, or it did not listen in time)."""


@dataclass
class Server:
    """A running server of one host (what stop() and the collector srvext.py need)."""
    host: str
    branch: str
    ip: str
    run_dir: str
    runtime: str
    conf: str
    access_log: str
    error_log: str
    out_log: str
    log_format: str            # "apache" | "nginx": the access log's format (srvext.py --log-format)
    status_url: str
    config_sha256: str
    version: Optional[str]
    proc: Any = None           # Popen of the master
    t_listen: Optional[float] = None
    argv: Optional[List[str]] = None   # the command line of the master (nginx -e only where it exists)

    def info(self) -> Dict[str, Any]:
        return dict(branch=self.branch, conf=os.path.basename(self.conf), config_sha256=self.config_sha256,
                    version=self.version, pid=None if self.proc is None else self.proc.pid, argv=self.argv)


def fill(text: str, values: Dict[str, Any]) -> str:
    """The text of a template with every {{name}} replaced by values[name]; a field without a value is an error."""
    missing = sorted(set(_FIELD.findall(text)) - set(values))
    if missing:
        raise KeyError("template fields without a value: %s" % ", ".join(missing))
    return _FIELD.sub(lambda m: str(values[m.group(1)]), text)


def _template(name: str) -> str:
    with open(os.path.join(TEMPLATES, name), "r", encoding="utf-8") as fh:
        return fh.read()


def render(branch: str, host: str, ip: str, runtime: str, access_log: str, error_log: str, port: int = HTTP_PORT,
           status_ip: str = STATUS_IP, status_port: int = STATUS_PORT, www: str = WWW, user: str = SERVER_USER,
           group: str = SERVER_GROUP) -> str:
    """The configuration file of a host's server (pure: the same arguments give the same text)."""
    values = dict(host=host, ip=ip, port=int(port), status_ip=status_ip, status_port=int(status_port), runtime=runtime,
                  access_log=access_log, error_log=error_log, www=www, user=user, group=group)
    if branch == "nginx":
        return fill(_template("nginx.conf"), values)
    if branch not in ("apache-prefork", "apache-event"):
        raise ValueError("unknown server branch %r" % branch)
    mpm = branch.split("-", 1)[1]
    values.update(modules=APACHE_MODULES, mpm_module="mpm_%s_module" % mpm, mpm_file="mod_mpm_%s.so" % mpm,
                  mpm=_template("apache_mpm_%s.conf" % mpm).strip())
    return fill(_template("apache.conf"), values)


def nginx_has_e() -> bool:
    """Whether the nginx has -e (the error log from the start, before the configuration is read): nginx 1.19.5 and
    later, read from server_version("nginx"). An older nginx (1.18 on Ubuntu 22.04, e.g. a CI runner) rejects the
    option; it writes start-up messages to stderr (server_<host>.log, which start() quotes on a failure) and to its
    compiled-in error log, and the error_log of the configuration applies after it is read. The testbed has 1.24.0, so
    its command line keeps -e; the command line used is recorded (Server.argv, run_start.server_configs). An unreadable
    version counts as new. The same threshold is in stand/scripts/o2_hold.sh."""
    m = re.search(r"nginx/(\d+)\.(\d+)\.(\d+)", server_version("nginx") or "")
    return m is None or tuple(int(x) for x in m.groups()) >= (1, 19, 5)


def command(branch: str, conf: str, runtime: str, error_log: str) -> List[str]:
    """The master in the foreground (Apache -DFOREGROUND, nginx daemon off) with the host's configuration."""
    if branch == "nginx":
        return ([NGINX, "-c", conf, "-p", runtime.rstrip("/") + "/"] + (["-e", error_log] if nginx_has_e() else [])
                + ["-g", "daemon off;"])
    return [APACHE2, "-f", conf, "-DFOREGROUND"]


def nginx_modules_enabled() -> List[str]:
    """The files that the package's "include /etc/nginx/modules-enabled/*.conf;" (kept in the template, decision 4)
    would load and that hold a load_module with a relative path: such a path is relative to the package's prefix, which
    a host's own -p prefix breaks, so a server with any of them would not start. Absolute paths work and are not
    listed. The testbed has no file there (Ubuntu 24.04 package nginx 1.24.0); an unreadable file is listed."""
    out = []
    for path in sorted(glob.glob(os.path.join(NGINX_MODULES_ENABLED, "*.conf"))):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            out.append(path)
            continue
        if any(not os.path.isabs(m) for m in re.findall(r"^\s*load_module\s+([^;\s]+)\s*;", text, re.M)):
            out.append(path)
    return out


def run_name(run_dir: str) -> str:
    """<run> of the runtime directory: the run directory below runs/stand ("d2xfresh/ap/r2401" gives
    "d2xfresh_ap_r2401"), else its last component."""
    p = os.path.abspath(run_dir)
    key = os.sep + os.path.join("runs", "stand") + os.sep
    rel = p.rsplit(key, 1)[1] if key in p else os.path.basename(p)
    return re.sub(r"[^A-Za-z0-9._-]+", "_", rel.replace(os.sep, "_")).lstrip(".") or "run"


def ensure_pages(www: str = WWW) -> Dict[str, int]:
    """The pages of PAGES in the site root (written once; a page of another size is written again)."""
    os.makedirs(www, mode=0o755, exist_ok=True)
    for name, (byte, n) in PAGES.items():
        path = os.path.join(www, name)
        if os.path.isfile(path) and os.path.getsize(path) == n:
            continue
        tmp = "%s.tmp%d" % (path, os.getpid())
        with open(tmp, "wb") as fh:
            fh.write(byte * n)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    return {name: n for name, (_, n) in PAGES.items()}


_VERSIONS: Dict[str, Optional[str]] = {}


def _first_line(cmd: List[str]) -> Optional[str]:
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = [l.strip() for l in r.stdout.splitlines() if l.strip()]
    return lines[0] if lines else None


def server_version(branch: str) -> Optional[str]:
    """First line of `apache2 -v` or `nginx -v`; a failed call (None) is not cached, so the next call tries again."""
    prog = NGINX if branch == "nginx" else APACHE2
    if _VERSIONS.get(prog) is None:
        _VERSIONS[prog] = _first_line([prog, "-v"])
    return _VERSIONS[prog]


def program_versions() -> Dict[str, Any]:
    """Versions of the servers and of the tools of the episodes: the Ubuntu packages (dpkg) and the servers' own words."""
    pk: Dict[str, Optional[str]] = {p: None for p in PACKAGES}
    try:
        r = subprocess.run(["dpkg-query", "-W", "-f", "${Package} ${Version}\n"] + list(PACKAGES),
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, timeout=10)
        for line in r.stdout.splitlines():
            name, _, ver = line.strip().partition(" ")
            if name in pk:
                pk[name] = ver or None
    except (OSError, subprocess.SubprocessError):
        pass
    return dict(packages=pk, apache2=server_version("apache-prefork"), nginx=server_version("nginx"))


def listening(host_node) -> Set[str]:
    """Local addresses ("10.0.0.1:8000") of the TCP sockets listening in the host's namespace (ss)."""
    p = host_node.popen(["ss", "-Hltn"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        out, _ = p.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        return set()
    text = out.decode("utf-8", "replace") if isinstance(out, bytes) else (out or "")
    got = set()
    for line in text.splitlines():
        f = line.split()
        if len(f) >= 4 and f[0] == "LISTEN":
            got.add(f[3])
    return got


def _tail(path: str, n: int = 400) -> str:
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - n))
            return fh.read().decode("utf-8", "replace").strip().replace("\n", " | ")
    except OSError:
        return ""


def start(host_node, branch: str, run_dir: str, ip: str, www: str = WWW, run_root: str = RUN_ROOT,
          port: int = HTTP_PORT, status_port: int = STATUS_PORT, user: str = SERVER_USER, group: str = SERVER_GROUP,
          listen_timeout: float = LISTEN_TIMEOUT_S) -> Server:
    """Start the server of the branch on the host and wait until it listens on <ip>:port and on the status port;
    raises ServerError (after stopping it) if it does not."""
    if branch not in BRANCHES:
        raise ValueError("unknown server branch %r (one of %s)" % (branch, ", ".join(BRANCHES)))
    host = host_node.name
    nginx = branch == "nginx"
    mods = nginx_modules_enabled() if nginx else []
    if mods:
        raise ServerError("%s: nginx modules are enabled on this machine (%s): the package file's include would load "
                          "them with paths relative to the package's prefix, which the host's own -p prefix breaks; the "
                          "testbed has none (protocol, section 3.2)" % (host, ", ".join(mods)))
    tdir = os.path.join(os.path.abspath(run_dir), "traffic")
    runtime = os.path.join(os.path.abspath(run_root), run_name(run_dir), host)
    conf = os.path.join(tdir, "%s_%s.conf" % ("nginx" if nginx else "httpd", host))
    access_log = os.path.join(tdir, "access_%s.log" % host)
    error_log = os.path.join(tdir, "%s_error_%s.log" % ("nginx" if nginx else "httpd", host))
    out_log = os.path.join(tdir, "server_%s.log" % host)
    text = render(branch, host, ip, runtime, access_log, error_log, port=port, status_port=status_port, www=www,
                  user=user, group=group)
    try:
        os.makedirs(tdir, exist_ok=True)
        if os.path.isdir(runtime):          # left by an earlier attempt of this run: start clean
            shutil.rmtree(runtime)
        os.makedirs(runtime, mode=0o755)
        os.chmod(runtime, 0o755)
        ensure_pages(www)
        with open(conf, "w", encoding="utf-8") as fh:
            fh.write(text)
    except OSError as exc:
        raise ServerError("%s: %s not prepared: %s" % (host, branch, exc))
    status_url = "http://%s:%d/%s" % (STATUS_IP, status_port, "nginx_status" if nginx else "server-status?auto")
    srv = Server(host=host, branch=branch, ip=ip, run_dir=os.path.abspath(run_dir), runtime=runtime, conf=conf,
                 access_log=access_log, error_log=error_log, out_log=out_log, log_format="nginx" if nginx else "apache",
                 status_url=status_url, config_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                 version=server_version(branch))
    srv.argv = command(branch, conf, runtime, error_log)
    with open(out_log, "w") as log:
        try:
            srv.proc = host_node.popen(srv.argv, stdout=log, stderr=subprocess.STDOUT)
        except OSError as exc:
            raise ServerError("%s: %s not started: %s" % (host, branch, exc))
    want = {"%s:%d" % (ip, port), "%s:%d" % (STATUS_IP, status_port)}
    t_dead = time.time() + listen_timeout
    while True:
        if srv.proc.poll() is not None:
            stop(srv)
            raise ServerError("%s: %s exited with code %s before it listened: %s %s" % (
                host, branch, srv.proc.returncode, _tail(out_log), _tail(error_log)))
        if want <= listening(host_node):
            break
        if time.time() > t_dead:
            stop(srv)
            raise ServerError("%s: %s does not listen on %s after %g s: %s %s" % (
                host, branch, " and ".join(sorted(want)), listen_timeout, _tail(out_log), _tail(error_log)))
        time.sleep(0.1)
    srv.t_listen = time.time()
    return srv


def _session(pid: int) -> Optional[int]:
    try:
        with open("/proc/%d/stat" % pid, "rb") as fh:
            stat = fh.read().decode("utf-8", "replace")
        return int(stat.rsplit(")", 1)[1].split()[3])   # fields after "(comm)": state, ppid, pgrp, session
    except (OSError, ValueError, IndexError):
        return None


def _cmdline(pid: int) -> str:
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as fh:
            return fh.read().replace(b"\0", b" ").decode("utf-8", "replace")
    except OSError:
        return ""


def leftovers(srv: Server) -> List[int]:
    """Processes of the server: of the master's session, or with the configuration path on the command line."""
    sid = None if srv.proc is None else srv.proc.pid
    out = []
    for name in os.listdir("/proc"):
        if not name.isdigit() or int(name) == os.getpid():
            continue
        pid = int(name)
        if (sid is not None and _session(pid) == sid) or srv.conf in _cmdline(pid):
            out.append(pid)
    return sorted(out)


def stop(srv: Server, timeout: float = STOP_TIMEOUT_S) -> Dict[str, Any]:
    """SIGTERM to the master, up to timeout s for it to exit, then SIGKILL to what is left (leftovers); returns what was
    done and what, if anything, survived."""
    p = srv.proc
    out: Dict[str, Any] = dict(host=srv.host, branch=srv.branch, alive_at_stop=bool(p is not None and p.poll() is None),
                               sigterm=False, exit_code=None, killed=[], left=[])
    t0 = time.time()
    if p is not None and p.poll() is None:
        try:
            p.send_signal(signal.SIGTERM)
            out["sigterm"] = True
        except OSError:
            pass
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pass
    for pid in leftovers(srv):
        try:
            os.kill(pid, signal.SIGKILL)
            out["killed"].append(pid)
        except OSError:
            pass
    if p is not None:
        try:
            p.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            pass
        out["exit_code"] = p.returncode
    if out["killed"]:
        time.sleep(0.2)
    out["left"] = leftovers(srv)
    out["stop_s"] = round(time.time() - t0, 3)
    return out
