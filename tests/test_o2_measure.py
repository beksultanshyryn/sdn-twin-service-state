"""Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10): the arguments of
stand/scripts/o2_measure.sh (--help, --dry-run of both parts and of the pipeline check, refused arguments) and the
configuration of the holder stand/scripts/o2_hold.sh (the declared values; nginx -t when nginx is installed). Nothing
is started: --dry-run only prints the settings and the plan; nginx -t does not start a server."""
import os
import shutil
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEASURE = os.path.join(REPO, "stand", "scripts", "o2_measure.sh")
HOLD = os.path.join(REPO, "stand", "scripts", "o2_hold.sh")
AGENT = os.path.join(REPO, "stand", "scripts", "o2_agent.py")


def _sh(script, *args, **env):
    e = dict(os.environ, DTCG_PYTHON=sys.executable)
    e.pop("O2_COLLECTORS", None)
    e.update(env)
    return subprocess.run(["bash", script] + list(args), capture_output=True, text=True, env=e, timeout=120)


def _plan(*args):
    return subprocess.run([sys.executable, "-I", AGENT, "plan"] + list(args), capture_output=True, text=True,
                          check=True).stdout.strip().split("\n")


def _dry_plan(out):
    lines = out.split("\n")
    i = next(i for i, ln in enumerate(lines) if ln.startswith("plan (repeat"))
    return [ln for ln in lines[i + 1:] if ln]


def test_help():
    r = _sh(MEASURE, "--help")
    assert r.returncode == 0
    for token in ("measurement [O] 2", "--netns", "--check", "--dry-run", "tcp_child_ehash_entries = 4096",
                  "60 s per cell, 3 repeats", "O2_COLLECTORS"):
        assert token in r.stdout, token


def test_dry_run_main_part():
    r = _sh(MEASURE, "--dry-run", O2_COLLECTORS="svcstate")
    assert r.returncode == 0, r.stderr
    assert "part: main\n" in r.stdout and "cells: 120 in 30 blocks, measuring time 7200 s (2.00 h)" in r.stdout
    assert os.path.join(REPO, "runs", "article_d2", "o2", "main") in r.stdout
    assert "the root namespace of the machine" in r.stdout and "ports: service 8000, other 8010" in r.stdout
    assert _dry_plan(r.stdout) == _plan("--part", "main")


def test_dry_run_default_collectors_follow_srvext():
    r = _sh(MEASURE, "--dry-run")
    assert r.returncode == 0, r.stderr
    has = os.path.isfile(os.path.join(REPO, "stand", "mininet", "srvext.py"))
    assert ("collectors: svcstate,srvext" if has else "collectors: svcstate (stand/mininet/srvext.py absent") \
        in r.stdout
    assert len(_dry_plan(r.stdout)) == 120 * (2 if has else 1)


def test_dry_run_netns_part():
    r = _sh(MEASURE, "--netns", "--dry-run", O2_COLLECTORS="svcstate")
    assert r.returncode == 0, r.stderr
    assert "part: netns" in r.stdout and "cells: 36 in 9 blocks" in r.stdout
    assert "o2ns, made while net.ipv4.tcp_child_ehash_entries = 4096; after: the sysctl back to 0" in r.stdout
    assert _dry_plan(r.stdout) == _plan("--part", "netns")


def test_dry_run_check(tmp_path):
    r = _sh(MEASURE, "--check", "--out", str(tmp_path / "chk"), "--dry-run", O2_COLLECTORS="svcstate")
    assert r.returncode == 0, r.stderr
    assert "pipeline check" in r.stdout and "cells: 16 in 4 blocks, measuring time 80 s" in r.stdout
    assert _dry_plan(r.stdout) == _plan("--part", "main", "--check")
    assert not (tmp_path / "chk").exists()


def test_dry_run_check_of_the_netns_part(tmp_path):
    r = _sh(MEASURE, "--netns", "--check", "--out", str(tmp_path / "chk"), "--dry-run", O2_COLLECTORS="svcstate")
    assert r.returncode == 0, r.stderr
    assert "part: netns (pipeline check" in r.stdout and "cells: 8 in 2 blocks, measuring time 40 s" in r.stdout
    assert _dry_plan(r.stdout) == _plan("--part", "netns", "--check")


@pytest.mark.parametrize("args, env, message", [
    (["--check"], {}, "--check needs --out"),
    (["--check", "--netns"], {}, "--check needs --out"),
    (["--check", "--out", os.path.join(REPO, "results", "x"), "--dry-run"], {}, "outside runs/ and results/"),
    (["--check", "--out", os.path.join(REPO, "runs", "x"), "--dry-run"], {}, "outside runs/ and results/"),
    (["--bogus"], {}, "unknown argument"),
    (["--out"], {}, "--out needs a directory"),
    (["--dry-run"], {"O2_COLLECTORS": "svcstate,bogus"}, "plan failed"),
    (["--dry-run"], {"DTCG_PYTHON": "/nonexistent/python"}, "no Python"),
    (["--netns"], {"O2_STAGE": "root", "O2_UID": "0", "O2_GID": "0"}, "second stage of --netns"),
])
def test_refused_arguments(args, env, message):
    r = _sh(MEASURE, *args, **env)
    assert r.returncode == 1 and message in r.stderr, (r.stdout, r.stderr)


def test_holder_configuration(tmp_path):
    p = str(tmp_path / "holder")
    r = _sh(HOLD, "conf", p)
    assert r.returncode == 0, r.stderr
    conf = r.stdout
    for line in ("worker_processes 1;", "worker_rlimit_nofile 1048576;", "worker_connections 200000;",
                 "keepalive_timeout 600s;", "access_log off;", "listen 127.0.0.1:8000;", "listen 127.0.0.1:8010;",
                 "return 204;", 'pid "%s/logs/nginx.pid";' % p, 'error_log "%s/logs/error.log";' % p):
        assert line in conf, line
    for temp in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi"):
        assert '%s_temp_path "%s/tmp/%s";' % (temp, p, temp) in conf
    assert "listen 127.0.0.1:9001;" in _sh(HOLD, "conf", p, "9000", "9001").stdout
    assert not os.path.exists(p)                         # conf only prints
    for bad in ((), ("conf",), ("conf", p, "8000", "8000"), ("conf", p, "80x"), ("nope", p)):
        assert _sh(HOLD, *bad).returncode == 1, bad
    assert "not running" in _sh(HOLD, "stop", p).stdout


@pytest.mark.skipif(not os.access("/usr/sbin/nginx", os.X_OK) and not shutil.which("nginx"), reason="no nginx")
def test_holder_configuration_passes_nginx_t(tmp_path):
    p = tmp_path / "holder"
    r = _sh(HOLD, "test", str(p))
    assert r.returncode == 0 and "passes nginx -t" in r.stdout, r.stderr
    assert (p / "logs" / "access.log").exists() and (p / "logs" / "access.log").stat().st_size == 0
    pid = p / "logs" / "nginx.pid"                       # nginx -t only checks that it can write the pid file
    assert not pid.exists() or pid.stat().st_size == 0
    assert "not running" in _sh(HOLD, "status", str(p)).stdout
