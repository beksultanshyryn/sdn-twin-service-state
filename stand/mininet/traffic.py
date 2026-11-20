"""Normal background traffic on the Mininet testbed (table 2.4).

Flows arrive as a Poisson process with rate λ flows/s between random host pairs;
flow durations are lognormal with the configured mean (table 2.4: 5-30 s at the
smallest scale, 5-60 s at the larger ones). A flow is one of
  * tcp  -- a TCP connection carrying a rate-limited bulk transfer,
  * udp  -- a constant-bit-rate UDP stream,
  * http -- a keep-alive HTTP connection with one GET per second,
  * ping -- ICMP echo every 0.2 s.
The schedule is a pure function of the seed (``make_schedule``). It is executed by
one traffic agent per host (flowgen.py: asyncio sources and TCP / UDP / HTTP sinks)
rather than one process per flow, so that 50-700 new flows/s and tens of thousands
of concurrent flows are feasible. iperf3 / curl remain available for manual checks
(``command_for``) but are not used by the scenario.

ASSUMPTION: the mix of flow kinds, per-flow rates and the lognormal sigma are not
given in the dissertation (DEFAULT_MIX, RATE_RANGE_MBPS, sigma = 0.8).
"""
from __future__ import annotations

import json
import math
import os
import random
import subprocess
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
FLOWGEN = os.path.join(HERE, "flowgen.py")
SVCSTATE = os.path.join(HERE, "svcstate.py")       # article D2 pilot: the service channel S agent
SRVEXT = os.path.join(HERE, "srvext.py")           # article D2, experiment [O] 1: server features outside the server
# article D2, experiment [O] 1 (docs/article_d2/protocol_o1.md, section 3.2): the real HTTP servers of the branches AP,
# AE and NG (realsrv.py); the bounded server of flowgen.py is branch B
REAL_SERVERS = ("apache-prefork", "apache-event", "nginx")

# table 2.4 by scale (switches, hosts): (flows/s range, mean flow duration range in s)
TABLE_2_4 = {
    (3, 6): ((50.0, 100.0), (5.0, 30.0)),      # fig. 3.1: ASSUMPTION -- smallest range of table 2.4
    (10, 50): ((50.0, 100.0), (5.0, 30.0)),
    (25, 150): ((100.0, 300.0), (5.0, 60.0)),  # ASSUMPTION: intermediate scales interpolate the ranges
    (50, 300): ((200.0, 500.0), (5.0, 60.0)),
    (100, 600): ((300.0, 700.0), (5.0, 60.0)),
}

# share of flow kinds in normal traffic and per-flow rates (log-uniform)
DEFAULT_MIX = (("tcp", 0.35), ("udp", 0.15), ("http", 0.35), ("ping", 0.15))
RATE_RANGE_MBPS = (0.05, 2.0)
HTTP_PORT = 8000
HTTP_OBJECT_BYTES = 20000      # flowgen.py HTTP_BODY: one GET per HTTP_INTERVAL_S on a keep-alive connection
HTTP_INTERVAL_S = 1.0
# The background must not congest the network by itself: the expected mean load of a host's access link
# (offered by its flows as source) is kept at or below this share of the link capacity; above it the
# bitrates of all TCP / UDP / HTTP flows of the run are scaled down by one factor (flows per second and
# durations stay as table 2.4 gives them, so do the rules and Packet-Ins they cause).
HOST_LOAD_CAP = 0.5


def mean_flow_bitrate_bps(mix=DEFAULT_MIX, rate_range=RATE_RANGE_MBPS) -> float:
    """Mean bitrate of a background flow: log-uniform TCP / UDP rates, HTTP objects, ping ~0."""
    lo, hi = rate_range
    logu_mean = (hi - lo) / math.log(hi / lo) * 1e6
    w = dict(mix)
    return (w.get("tcp", 0) + w.get("udp", 0)) * logu_mean + w.get("http", 0) * HTTP_OBJECT_BYTES * 8 / HTTP_INTERVAL_S


def background_scale(flows_per_s: float, mean_duration_s: float, n_hosts: int, host_bps: float,
                     cap: float = HOST_LOAD_CAP, mix=DEFAULT_MIX) -> Dict[str, float]:
    """Factor for the bitrates of the run's flows so that the expected mean host-link load
    (concurrent flows lambda * D times the mean flow bitrate, spread over the hosts) is at most cap * C."""
    load = flows_per_s * mean_duration_s * mean_flow_bitrate_bps(mix) / max(1, n_hosts)
    scale = min(1.0, cap * host_bps / load) if load > 0 else 1.0
    return {"rate_scale": round(scale, 4), "expected_host_load_mbps": round(load / 1e6, 2),
            "host_load_cap": cap, "host_link_mbps": round(host_bps / 1e6, 1)}


@dataclass
class FlowSpec:
    start: float            # seconds after the start of the traffic
    duration: float
    src: str
    dst: str
    kind: str               # "tcp" | "udp" | "http" | "ping"
    rate_mbps: float = 0.0  # tcp / udp target rate


def ranges_for(n_switches: int, n_hosts: int) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    if (n_switches, n_hosts) in TABLE_2_4:
        return TABLE_2_4[(n_switches, n_hosts)]
    key = min(TABLE_2_4, key=lambda k: abs(k[1] - n_hosts))
    return TABLE_2_4[key]


def lognormal_with_mean(rng: random.Random, mean: float, sigma: float = 0.8) -> float:
    """Lognormal sample with the given mean (mu = ln(mean) - sigma^2 / 2)."""
    return rng.lognormvariate(math.log(mean) - sigma * sigma / 2.0, sigma)


def make_schedule(hosts: Sequence[str], duration_s: float, flows_per_s: float, mean_duration_s: float,
                  seed: int, mix=DEFAULT_MIX, sigma: float = 0.8, t0: float = 0.0,
                  max_duration_s: float = 600.0, rate_scale: float = 1.0) -> List[FlowSpec]:
    """Poisson arrivals over [t0, t0 + duration_s); every flow between a random ordered host pair.
    rate_scale multiplies the bitrate of every TCP / UDP / HTTP flow (background_scale); the random
    draws are the same for every scale."""
    rng = random.Random(seed)
    kinds = [k for k, _ in mix]
    weights = [w for _, w in mix]
    hosts = list(hosts)
    out: List[FlowSpec] = []
    t = t0
    while True:
        t += rng.expovariate(flows_per_s)
        if t >= t0 + duration_s:
            break
        src, dst = rng.sample(hosts, 2)
        kind = rng.choices(kinds, weights)[0]
        dur = min(max_duration_s, max(0.5, lognormal_with_mean(rng, mean_duration_s, sigma)))
        rate = 0.0
        if kind in ("tcp", "udp"):
            rate = math.exp(rng.uniform(math.log(RATE_RANGE_MBPS[0]), math.log(RATE_RANGE_MBPS[1]))) * rate_scale
        elif kind == "http":
            rate = HTTP_OBJECT_BYTES * 8 / HTTP_INTERVAL_S / 1e6 * rate_scale
        out.append(FlowSpec(round(t, 6), round(dur, 3), src, dst, kind, round(rate, 4)))
    return out


def per_host_schedules(schedule: Sequence[FlowSpec], inventory: Dict) -> Dict[str, List[Dict]]:
    """Split a schedule into the per-source-host files read by flowgen.py."""
    out: Dict[str, List[Dict]] = {h: [] for h in inventory["hosts"]}
    for f in schedule:
        out[f.src].append({"start": f.start, "duration": f.duration, "dst": inventory["hosts"][f.dst]["ip"],
                           "kind": f.kind, "rate_bps": f.rate_mbps * 1e6})
    return out


def command_for(flow: FlowSpec, dst_ip: str) -> str:
    """Equivalent single-flow command with standard tools (manual checks only)."""
    d = max(1, int(math.ceil(flow.duration)))
    if flow.kind == "tcp":
        return "iperf3 -c %s -t %d -b %.3fM" % (dst_ip, d, flow.rate_mbps)
    if flow.kind == "udp":
        return "iperf3 -c %s -u -t %d -b %.3fM" % (dst_ip, d, flow.rate_mbps)
    if flow.kind == "http":
        return "curl -s -o /dev/null http://%s:%d/index.html" % (dst_ip, HTTP_PORT)
    if flow.kind == "ping":
        return "ping -q -i 0.2 -w %d %s" % (d, dst_ip)
    raise ValueError(flow.kind)


def _host_order(inventory: Dict) -> List[str]:
    return sorted(inventory["hosts"], key=lambda n: (len(n), n))


def start_servers(net, inventory: Dict, branch: str, run_dir: str, log=print) -> Dict:
    """Article D2, experiment [O] 1: the real server of the branch on every host (realsrv.start: listening on
    <host IP>:8000 and 127.0.0.1:8001 before it returns), before the traffic agents start. If one does not come up,
    those already started are stopped and realsrv.ServerError is raised."""
    import realsrv
    servers: Dict = {}
    try:
        for h in _host_order(inventory):
            servers[h] = realsrv.start(net.get(h), branch, run_dir, inventory["hosts"][h]["ip"])
    except BaseException:
        for s in servers.values():
            realsrv.stop(s)
        raise
    log("servers: %s on %d hosts (%s)" % (branch, len(servers), ", ".join(
        "%s %s" % (h, s.config_sha256[:12]) for h, s in servers.items())))
    return servers


def stop_servers(servers: Dict, workdir: str) -> Dict:
    """Stop the real servers (realsrv.stop) and write what was done to traffic/servers_summary.json."""
    import realsrv
    out = {h: realsrv.stop(s) for h, s in servers.items()}
    if out:
        os.makedirs(workdir, exist_ok=True)
        with open(os.path.join(workdir, "servers_summary.json"), "w") as fh:
            json.dump(out, fh, indent=1)
    return out


class TrafficRunner:
    """Runs one flowgen.py agent per Mininet host (``net.get(name).popen``).

    Article D2 pilot (docs/article_d2/protocol_pilot.md): http_server ("current" or "bounded") chooses the HTTP sink of
    every host and turns on the journal of every GET (traffic/req_<host>.csv); svc_agent also starts the service channel
    S agent svcstate.py on every host (svc_<host>.jsonl, svc_<host>_summary.json) and the server's own metrics
    (svcsrv_<host>.jsonl). With neither, the agents run exactly as before.

    Article D2, experiment [O] 1 (docs/article_d2/protocol_o1.md, section 2, items 2-4): with a real server
    (http_server in REAL_SERVERS, started on every host by start_servers before the agents; `servers` are their handles)
    flowgen.py runs without its HTTP sink (--http-server external) and keeps its TCP 5001 and UDP 5002 sinks, its
    background clients and the GET journal; with svc_agent the server's features of channel S come from the collector
    outside the server, srvext.py, on every host (svcsrv_<host>.jsonl, svcsrv_<host>_summary.json, and the server's
    status page once a second in svcstatus_<host>.jsonl). svc_ext runs the same collector next to the bounded server,
    without an access log or a status page (svcext_<host>.jsonl, svcext_<host>_summary.json; comparison D3). req_conn
    adds the connection and the number of the request on it to every row of the GET journal (flowgen.py --req-conn)."""

    def __init__(self, net, inventory: Dict, schedule: List[FlowSpec], workdir: str, log=print,
                 python: str = sys.executable, http_server: Optional[str] = None, svc_agent: bool = False,
                 svc_ext: bool = False, servers: Optional[Dict] = None, req_conn: bool = False):
        self.net = net
        self.inv = inventory
        self.schedule = schedule
        self.workdir = workdir
        self.log = log
        self.python = python
        self.http_server = http_server
        self.svc_agent = bool(svc_agent)
        self.real = http_server in REAL_SERVERS
        if self.real and set(servers or {}) != set(inventory["hosts"]):
            raise ValueError("a real server needs the handles of its servers on every host (start_servers)")
        if svc_ext and not (self.svc_agent and http_server == "bounded"):
            raise ValueError("svc_ext goes with svc_agent and the bounded server")
        if req_conn and http_server is None:
            raise ValueError("req_conn goes with the GET journal (an http_server)")
        self.req_conn = bool(req_conn)
        self.svc_ext = bool(svc_ext) or (self.real and self.svc_agent)
        self.servers: Dict = dict(servers or {})
        self.procs: Dict[str, subprocess.Popen] = {}
        self.agents: Dict[str, subprocess.Popen] = {}
        self.exts: Dict[str, subprocess.Popen] = {}

    def flowgen_cmd(self, h: str, sched_path: str, t_origin: float, until: Optional[float]) -> List[str]:
        cmd = [self.python, FLOWGEN, "--bind", self.inv["hosts"][h]["ip"], "--schedule", sched_path,
               "--t0", "%.6f" % t_origin, "--stats", os.path.join(self.workdir, "stats_%s.json" % h)]
        if until is not None:
            cmd += ["--until", "%.6f" % until]
        if self.http_server is not None:
            cmd += ["--http-server", "external" if self.real else self.http_server,
                    "--req-log", os.path.join(self.workdir, "req_%s.csv" % h)]
            if self.req_conn:
                cmd += ["--req-conn"]
        if self.svc_agent and not self.real:
            cmd += ["--svc-metrics", os.path.join(self.workdir, "svcsrv_%s.jsonl" % h)]
        return cmd

    def agent_cmd(self, h: str, until: Optional[float]) -> List[str]:
        cmd = [self.python, SVCSTATE, "--out", os.path.join(self.workdir, "svc_%s.jsonl" % h),
               "--summary", os.path.join(self.workdir, "svc_%s_summary.json" % h)]
        if until is not None:
            cmd += ["--until", "%.6f" % until]
        return cmd

    def ext_cmd(self, h: str, until: Optional[float]) -> List[str]:
        """srvext.py of a host: svcsrv_<host>.jsonl with a real server (its access log and status page), else
        svcext_<host>.jsonl next to the bounded server's own metrics."""
        name = ("svcsrv_%s" if self.real else "svcext_%s") % h
        cmd = [self.python, SRVEXT, "--out", os.path.join(self.workdir, name + ".jsonl"),
               "--summary", os.path.join(self.workdir, name + "_summary.json")]
        if self.real:
            s = self.servers[h]
            cmd += ["--access-log", s.access_log, "--log-format", s.log_format, "--status-url", s.status_url,
                    "--status-out", os.path.join(self.workdir, "svcstatus_%s.jsonl" % h)]
        if until is not None:
            cmd += ["--until", "%.6f" % until]
        return cmd

    def start(self, t_origin: float, until: Optional[float] = None) -> None:
        os.makedirs(self.workdir, exist_ok=True)
        for h, flows in per_host_schedules(self.schedule, self.inv).items():
            path = os.path.join(self.workdir, "sched_%s.json" % h)
            with open(path, "w") as fh:
                json.dump(flows, fh)
            log = open(os.path.join(self.workdir, "flowgen_%s.log" % h), "w")
            self.procs[h] = self.net.get(h).popen(self.flowgen_cmd(h, path, t_origin, until), stdout=log,
                                                  stderr=subprocess.STDOUT)
            if self.svc_agent:
                alog = open(os.path.join(self.workdir, "svc_%s.log" % h), "w")
                self.agents[h] = self.net.get(h).popen(self.agent_cmd(h, until), stdout=alog, stderr=subprocess.STDOUT)
            if self.svc_ext:
                elog = open(os.path.join(self.workdir, "%s_%s.log" % ("svcsrv" if self.real else "svcext", h)), "w")
                self.exts[h] = self.net.get(h).popen(self.ext_cmd(h, until), stdout=elog, stderr=subprocess.STDOUT)
        self.log("traffic: %d flows on %d hosts (schedule in %s)" % (len(self.schedule), len(self.procs),
                                                                     self.workdir))

    def alive(self) -> int:
        return sum(1 for p in self.procs.values() if p.poll() is None)

    def servers_alive(self) -> int:
        """Masters of the real servers still running (0 without real servers)."""
        return sum(1 for s in self.servers.values() if s.proc is not None and s.proc.poll() is None)

    def stop(self, timeout: float = 5.0) -> None:
        procs = list(self.procs.values()) + list(self.agents.values()) + list(self.exts.values())
        for p in procs:
            if p.poll() is None:
                try:
                    p.terminate()
                except OSError:
                    pass
        for p in procs:
            try:
                p.wait(timeout=timeout)
            except Exception:
                try:
                    p.kill()
                except OSError:
                    pass
        self.procs = {}
        self.agents = {}
        self.exts = {}
        if self.servers:                    # the real servers last, after their clients
            stop_servers(self.servers, self.workdir)
            self.servers = {}
