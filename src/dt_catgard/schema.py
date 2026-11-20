"""Feature schema of DT-CATGARD (table 2.2 of the dissertation).

The 25 features of table 2.2 are laid out as 16 node features and 9 edge
features (see the note "Ответ_комиссии_тензор_на_входе"). The composition and
order are fixed before training and are identical for every tick and every
attack (section 2.7): the model is tied to column positions, so a feature that
does not apply to an element is written as 0 with mask 0, never dropped.

Kinds:
    X -- traffic features computed from flow data;
    Z -- digital-twin state (controller, switches, topology, policy).

Groups (table 2.2): Flow 7, Distribution 4, Control 4, Switch 3, Topology 4,
Policy 3 -> 25.

Article D2 (docs/article_d2/protocol_series.md, section 3) adds the group Service
(channel S, 14 host features), only when the environment variable DTCG_SERVICE=1
is set before the first import of this module; see SERVICE_ON below.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet, Tuple

import numpy as np

SCHEMA_VERSION = "dtcg-features-1.0"


class Group(str, Enum):
    FLOW = "flow"
    DISTRIBUTION = "distribution"
    CONTROL = "control"
    SWITCH = "switch"
    TOPOLOGY = "topology"
    POLICY = "policy"
    SERVICE = "service"    # article D2, channel S (SERVICE_ON)


class Kind(str, Enum):
    X = "x"  # traffic
    Z = "z"  # digital-twin state


class Role(str, Enum):
    CONTROLLER = "controller"
    SWITCH = "switch"
    HOST = "host"


class EdgeType(str, Enum):
    DATA = "data"
    CONTROL = "control"


@dataclass(frozen=True)
class Feature:
    name: str
    group: Group
    kind: Kind
    unit: str
    applies_to: FrozenSet[str]
    heavy_tailed: bool
    description: str


def _f(name, group, kind, unit, applies_to, heavy, description) -> Feature:
    return Feature(name, group, kind, unit, frozenset(a.value for a in applies_to), heavy, description)


_ALL_ROLES = (Role.CONTROLLER, Role.SWITCH, Role.HOST)

NODE_FEATURES: Tuple[Feature, ...] = (
    # Distribution (X): per node, per tick (100 ms)
    _f("src_entropy", Group.DISTRIBUTION, Kind.X, "bit", (Role.SWITCH, Role.HOST), False,
       "Shannon entropy H = -sum p_a log2 p_a of source addresses of packets arriving at the node"),
    _f("dst_entropy", Group.DISTRIBUTION, Kind.X, "bit", (Role.SWITCH, Role.HOST), False,
       "Shannon entropy of destination addresses of outgoing packets (switch: all transit packets)"),
    _f("new_flow_share", Group.DISTRIBUTION, Kind.X, "1", (Role.SWITCH, Role.HOST), False,
       "flows (5-tuples) first seen in the tick divided by all flows observed in the tick"),
    _f("failed_handshake_share", Group.DISTRIBUTION, Kind.X, "1", (Role.SWITCH, Role.HOST), False,
       "share of TCP connections started in the tick (SYN) that did not complete; 0 if no SYN"),
    # Control (Z): controller only
    _f("packet_in_rate", Group.CONTROL, Kind.Z, "msg/s", (Role.CONTROLLER,), True,
       "OpenFlow Packet-In messages received by the controller"),
    _f("flow_mod_rate", Group.CONTROL, Kind.Z, "msg/s", (Role.CONTROLLER,), True,
       "OpenFlow Flow-Mod messages sent by the controller"),
    _f("cpu_util", Group.CONTROL, Kind.Z, "%", (Role.CONTROLLER,), False,
       "controller process CPU utilisation"),
    _f("mem_util", Group.CONTROL, Kind.Z, "%", (Role.CONTROLLER,), False,
       "controller process memory utilisation"),
    # Switch (Z)
    _f("queue_occupancy", Group.SWITCH, Kind.Z, "pkt", (Role.SWITCH,), True,
       "maximum egress queue occupancy over ports"),
    _f("buffer_overflows", Group.SWITCH, Kind.Z, "pkt/s", (Role.SWITCH,), True,
       "packets dropped because of buffer overflow"),
    _f("tcam_util", Group.SWITCH, Kind.Z, "1", (Role.SWITCH,), False,
       "occupied flow-table (TCAM) entries divided by capacity"),
    # Topology (Z), node part
    _f("degree", Group.TOPOLOGY, Kind.Z, "1", _ALL_ROLES, False,
       "number of links of the node (control links included)"),
    _f("betweenness", Group.TOPOLOGY, Kind.Z, "1", (Role.SWITCH, Role.HOST), False,
       "normalised betweenness centrality in the data-plane graph"),
    # Policy (Z)
    _f("rule_age", Group.POLICY, Kind.Z, "s", (Role.SWITCH,), True,
       "mean age of installed flow rules"),
    _f("priority_conflicts", Group.POLICY, Kind.Z, "1", (Role.SWITCH,), True,
       "number of overlapping rules with the same priority and different actions"),
    _f("version_divergence", Group.POLICY, Kind.Z, "1", (Role.SWITCH,), False,
       "share of installed rules that are not in the approved policy version held by the twin"),
)

# Article D2 (docs/article_d2/protocol_series.md, section 3): the group Service -- channel S, the state of the HTTP
# service of each host, from the agent stand/mininet/svcstate.py and the server's own metrics (stand/mininet/flowgen.py,
# the counterpart of Apache mod_status). Twin state (Z), hosts only, all heavy-tailed. Appended to the node features
# only with DTCG_SERVICE=1 set before the first import of this module (the model of article D2 "with S"); without it
# the layout is the 16 + 9 of table 2.2 and every constant below is as before. Data sets keep the group apart
# (TickDataset.service_x) and join it to node_x on load with the variable set.
SERVICE_ON = os.environ.get("DTCG_SERVICE", "") == "1"
SERVICE_FEATURES: Tuple[Feature, ...] = (
    _f("svc_established", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "established TCP connections of the HTTP port (agent: established)"),
    _f("svc_reading", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "connections reading their request (server: header; mod_status R)"),
    _f("svc_reading_long", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "of them, reading longer than KeepAliveTimeout 5 s (server: header_gt_keepalive)"),
    _f("svc_busy", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "busy handlers (server: busy; mod_status busy workers)"),
    _f("svc_accept_queue", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "accept queue of the listening socket (agent: listen_queue)"),
    _f("svc_done_rate", Group.SERVICE, Kind.Z, "req/s", (Role.HOST,), True,
       "requests completed in the last second (server: done_1s)"),
    _f("svc_p95_ms", Group.SERVICE, Kind.Z, "ms", (Role.HOST,), True,
       "p95 of the service time of those requests, 0 without requests (server: p95_ms)"),
    _f("svc_last_recv_ms", Group.SERVICE, Kind.Z, "ms", (Role.HOST,), True,
       "median tcpi_last_data_recv of the established connections, 0 without them (agent)"),
    _f("svc_bytes_recv", Group.SERVICE, Kind.Z, "B", (Role.HOST,), True,
       "median tcpi_bytes_received of the established connections, 0 without them (agent)"),
    _f("svc_half_open", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "half-open connections of the port, SYN_RECV and NEW_SYN_RECV (agent: states)"),
    _f("tcp_retrans", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "increment of Tcp RetransSegs over the agent sample"),
    _f("tcp_timeouts", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "increment of TcpExt TCPTimeouts over the agent sample"),
    _f("udp_noports", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "increment of Udp NoPorts over the agent sample"),
    _f("icmp_unreach", Group.SERVICE, Kind.Z, "1", (Role.HOST,), True,
       "increment of Icmp OutDestUnreachs over the agent sample"),
)
SERVICE_FEATURE_NAMES = tuple(f.name for f in SERVICE_FEATURES)
N_SERVICE_FEATURES = len(SERVICE_FEATURES)  # 14
N_BASE_NODE_FEATURES = len(NODE_FEATURES)   # 16, the node part of table 2.2
if SERVICE_ON:
    NODE_FEATURES = NODE_FEATURES + SERVICE_FEATURES

EDGE_FEATURES: Tuple[Feature, ...] = (
    # Flow (X): statistics of flows carried by the directed channel u -> v
    _f("flow_duration", Group.FLOW, Kind.X, "s", (EdgeType.DATA,), True,
       "mean duration (age) of active flows on the channel"),
    _f("packets_per_flow", Group.FLOW, Kind.X, "pkt", (EdgeType.DATA,), True,
       "mean number of packets per active flow"),
    _f("bytes_per_flow", Group.FLOW, Kind.X, "B", (EdgeType.DATA,), True,
       "mean number of bytes per active flow"),
    _f("packet_rate", Group.FLOW, Kind.X, "pkt/s", (EdgeType.DATA, EdgeType.CONTROL), True,
       "packet intensity (control channel: OpenFlow messages)"),
    _f("byte_rate", Group.FLOW, Kind.X, "B/s", (EdgeType.DATA, EdgeType.CONTROL), True,
       "byte intensity (control channel: OpenFlow bytes)"),
    _f("iat_mean", Group.FLOW, Kind.X, "s", (EdgeType.DATA,), True,
       "mean packet inter-arrival time"),
    _f("iat_var", Group.FLOW, Kind.X, "s^2", (EdgeType.DATA,), True,
       "variance of packet inter-arrival time"),
    # Topology (Z), edge part
    _f("path_stretch", Group.TOPOLOGY, Kind.Z, "1", (EdgeType.DATA,), False,
       "flow-weighted ratio of the used path length to the shortest path length"),
    _f("delay_residual", Group.TOPOLOGY, Kind.Z, "ms", (EdgeType.DATA, EdgeType.CONTROL), True,
       "measured channel delay minus its baseline (control channel: OpenFlow round trip)"),
)

N_NODE_FEATURES = len(NODE_FEATURES)  # 16 (30 with SERVICE_ON)
N_EDGE_FEATURES = len(EDGE_FEATURES)  # 9
N_FEATURES = N_NODE_FEATURES + N_EDGE_FEATURES  # 25

NODE_FEATURE_NAMES = tuple(f.name for f in NODE_FEATURES)
EDGE_FEATURE_NAMES = tuple(f.name for f in EDGE_FEATURES)
NODE_INDEX = {f.name: i for i, f in enumerate(NODE_FEATURES)}
EDGE_INDEX = {f.name: i for i, f in enumerate(EDGE_FEATURES)}

# Positions of traffic (X) and twin-state (Z) columns, used by the forecast head (2.8)
NODE_X_IDX = np.array([i for i, f in enumerate(NODE_FEATURES) if f.kind is Kind.X], dtype=np.int64)
NODE_Z_IDX = np.array([i for i, f in enumerate(NODE_FEATURES) if f.kind is Kind.Z], dtype=np.int64)
EDGE_X_IDX = np.array([i for i, f in enumerate(EDGE_FEATURES) if f.kind is Kind.X], dtype=np.int64)
EDGE_Z_IDX = np.array([i for i, f in enumerate(EDGE_FEATURES) if f.kind is Kind.Z], dtype=np.int64)

# "Flow-only" columns used by the baseline models (groups Flow and Distribution, 11 of 25)
FLOW_ONLY_GROUPS = (Group.FLOW, Group.DISTRIBUTION)
NODE_FLOW_ONLY_IDX = np.array([i for i, f in enumerate(NODE_FEATURES) if f.group in FLOW_ONLY_GROUPS], dtype=np.int64)
EDGE_FLOW_ONLY_IDX = np.array([i for i, f in enumerate(EDGE_FEATURES) if f.group in FLOW_ONLY_GROUPS], dtype=np.int64)

NODE_HEAVY_TAILED = np.array([f.heavy_tailed for f in NODE_FEATURES])
EDGE_HEAVY_TAILED = np.array([f.heavy_tailed for f in EDGE_FEATURES])

# Classes (fig. 2.6). Index 0 is the normal class.
CLASSES = ("Normal", "DDoS", "FlowTableSaturation", "ControlPlaneFlood", "PolicyViolation")
CLASS_DISPLAY = {
    "Normal": "Normal",
    "DDoS": "DDoS",
    "FlowTableSaturation": "Flow-table saturation",
    "ControlPlaneFlood": "Control-plane flood",
    "PolicyViolation": "Policy violation",
}
N_CLASSES = len(CLASSES)
# Attack kinds of the testbed scenarios ("Class:kind", stand/mininet/attacks.py, attack set v2); index 0
# = no attack. A data set stores the kind of every tick (TickDataset.variant) for evaluations that leave
# one kind out of training. Append only: the indices are stored in data sets.
VARIANTS = ("Normal",
            "DDoS:syn", "DDoS:syn_spoof", "DDoS:udp", "DDoS:udp_fixed", "DDoS:icmp", "DDoS:http_flood",
            "DDoS:slow_http", "DDoS:pulse", "DDoS:reflection",
            "FlowTableSaturation:burst", "FlowTableSaturation:keepalive",
            "ControlPlaneFlood:unknown_dst", "ControlPlaneFlood:arp",
            "PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel", "PolicyViolation:acl_tamper",
            "PolicyViolation:mirror", "PolicyViolation:hijack", "PolicyViolation:blackhole",
            # article D2, series with unseen variants (docs/article_d2/protocol_unseen.md): kinds no model was trained on
            "DDoS:slow_post", "DDoS:slow_read", "DDoS:reflection_np", "DDoS:pulse_feint",
            # article D2, series with flash crowds at random places (docs/article_d2/protocol_random.md): the attack
            # that mimics a flash crowd (sessions of every other host, every request to /big)
            "DDoS:mimic_flood",
            # article D2, experiment [O] 1 with real web servers (docs/article_d2/protocol_o1.md, section 4): the slow
            # attacks of slowhttptest 1.9.0 (slow headers, slow body, slow read); its legitimate loads (slow clients,
            # httperf crowds) are logged as flash crowds and are not attack kinds
            "DDoS:sht_slowloris", "DDoS:sht_slowbody", "DDoS:sht_slowread")
V1_DEFAULT_KIND = {"FlowTableSaturation": "burst", "ControlPlaneFlood": "unknown_dst",
                   "PolicyViolation": "acl_bypass"}
NORMAL = 0


def group_counts() -> dict:
    """Number of features per group of table 2.2 (must be 7/4/4/3/4/3)."""
    counts = {g.value: 0 for g in Group if g is not Group.SERVICE or SERVICE_ON}
    for f in NODE_FEATURES + EDGE_FEATURES:
        counts[f.group.value] += 1
    return counts


def node_applicability(roles) -> np.ndarray:
    """Boolean matrix (N, 16): does feature j apply to node i (by role)."""
    roles = [r.value if isinstance(r, Role) else r for r in roles]
    return np.array([[r in f.applies_to for f in NODE_FEATURES] for r in roles], dtype=bool)


def edge_applicability(edge_types) -> np.ndarray:
    """Boolean matrix (E, 9): does feature j apply to edge e (by edge type)."""
    types = [t.value if isinstance(t, EdgeType) else t for t in edge_types]
    return np.array([[t in f.applies_to for f in EDGE_FEATURES] for t in types], dtype=bool)


assert N_NODE_FEATURES == (16 + N_SERVICE_FEATURES if SERVICE_ON else 16) and N_EDGE_FEATURES == 9, \
    "table 2.2 layout must be 16 + 9 (+ 14 of the group Service with DTCG_SERVICE=1)"
