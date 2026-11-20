"""Shared definitions of wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main
repository, section 5): the new model groups (variant, training set, directory, channel S, dropped features, seeds, the
fresh sets each is applied to), the frozen groups the wave applies again, the data sets, the copies and the paths. No
environment checks here: the training queue runs without DTCG_SERVICE, the application with it (variant S).

D2P_ROOT: the tree with data/, runs/ and results/ (default: this tree; in production ~/DT-CATGARD-d2 after the merge).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("D2P_ROOT", str(TREE))).resolve()
POST = "runs/article_d2/posthoc"
OUT = "results/article_d2/posthoc"
PRED = f"{OUT}/predictions"
FREEZE = f"{OUT}/freeze/manifest.json"
THRESHOLDS = f"{OUT}/thresholds.json"
COPIES = "data/posthoc"
CODE_TAG = "d2posthoc2"

# feature names in the layout without DTCG_SERVICE (16 base node features, 9 edge features) and channel S (14);
# spelled out so that this module does not depend on the DTCG_SERVICE of the process (checked against the schema in
# the tests)
BASE_NODE = ("src_entropy", "dst_entropy", "new_flow_share", "failed_handshake_share", "packet_in_rate",
             "flow_mod_rate", "cpu_util", "mem_util", "queue_occupancy", "buffer_overflows", "tcam_util", "degree",
             "betweenness", "rule_age", "priority_conflicts", "version_divergence")
EDGE = ("flow_duration", "packets_per_flow", "bytes_per_flow", "packet_rate", "byte_rate", "iat_mean", "iat_var",
        "path_stretch", "delay_residual")
SERVICE = ("svc_established", "svc_reading", "svc_reading_long", "svc_busy", "svc_accept_queue", "svc_done_rate",
           "svc_p95_ms", "svc_last_recv_ms", "svc_bytes_recv", "svc_half_open", "tcp_retrans", "tcp_timeouts",
           "udp_noports", "icmp_unreach")
ONLY_S = ",".join([f"node:{f}" for f in BASE_NODE] + [f"edge:{f}" for f in EDGE])      # [П] 1 (а)
AGENT_NOS, SERVER_NOS = (1, 5, 8, 9, 10, 11, 12, 13, 14), (2, 3, 4, 6, 7)                # protocol_series.md, section 3
DROP_SERVER = ",".join(f"node:{SERVICE[n - 1]}" for n in SERVER_NOS)   # [П] 1 (г): leaves the agent's features
DROP_AGENT = ",".join(f"node:{SERVICE[n - 1]}" for n in AGENT_NOS)     # [П] 1 (г): leaves the server's features
TIME = "node:rule_age,node:mem_util,edge:flow_duration,edge:packets_per_flow,edge:bytes_per_flow"  # d2r_common.DROP
SESSIONS = ("flash_sessions",)                                          # [П] 6 (2)

DEV = {"d2dev_fig3_1": "data/d2dev_fig3_1", "d2fdevu_fig3_1": "data/d2fdevu_fig3_1",
       "d2rdevu_fig3_1": "data/d2rdevu_fig3_1"}
FRESH = {"d2fresh": "data/d2fresh_fig3_1", "d2u": "data/d2u_fig3_1", "d2ffresh": "data/d2ffresh_fig3_1",
         "d2rfresh": "data/d2rfresh_fig3_1", "d2s": "data/d2s_scaled_10x50"}
CONFIG = {"d2dev_fig3_1": "configs/d2_series.yaml", "d2fdevu_fig3_1": "configs/d2_flash.yaml",
          "d2rdevu_fig3_1": "configs/d2_random.yaml"}
ALL_FRESH = ("d2fresh", "d2u", "d2ffresh", "d2rfresh")

# group -> definition. variant: level of runs/article_d2/posthoc; dataset: training set; model: last directory level;
# item: plan item; study: the study whose frozen "with S" / "without S" models the group is compared with; apply: the
# fresh sets of section 5 (the first is the set of the item's main rows, the others descriptive); pair: the group of
# the same variant on the other side of channel S (within-variant difference with S minus without S).
GROUPS = {
    "onlyS": dict(variant="onlyS", dataset="d2dev_fig3_1", model="dtcatgard", service=True, drop=ONLY_S, seeds=10,
                  item="1a", study="fresh", apply=("d2fresh", "d2u", "d2ffresh", "d2rfresh", "d2s")),
    "onlyS_r": dict(variant="onlyS", dataset="d2rdevu_fig3_1", model="dtcatgard", service=True, drop=ONLY_S, seeds=10,
                    item="1a", study="random", apply=("d2rfresh",)),
    "hgb_full_S": dict(variant="full_S", dataset="d2dev_fig3_1", model="hgb_twin", service=True, drop=None, seeds=5,
                       item="1v", study="fresh", apply=ALL_FRESH, pair="hgb_full_noS"),
    "hgb_full_noS": dict(variant="full_noS", dataset="d2dev_fig3_1", model="hgb_twin", service=False, drop=None,
                         seeds=5, item="1v", study="fresh", apply=ALL_FRESH),
    "ae_full_S": dict(variant="full_S", dataset="d2dev_fig3_1", model="ae_twin", service=True, drop=None, seeds=5,
                      item="1v", study="fresh", apply=ALL_FRESH, pair="ae_full_noS"),
    "ae_full_noS": dict(variant="full_noS", dataset="d2dev_fig3_1", model="ae_twin", service=False, drop=None, seeds=5,
                        item="1v", study="fresh", apply=ALL_FRESH),
    "hgb_fullsearch_S": dict(variant="full_search_S", dataset="d2dev_fig3_1", model="hgb_twin", service=True,
                             drop=None, seeds=5, item="1v", study="fresh", apply=ALL_FRESH, pair="hgb_fullsearch_noS"),
    "hgb_fullsearch_noS": dict(variant="full_search_noS", dataset="d2dev_fig3_1", model="hgb_twin", service=False,
                               drop=None, seeds=5, item="1v", study="fresh", apply=ALL_FRESH),
    "halfS_agent": dict(variant="halfS_agent", dataset="d2dev_fig3_1", model="dtcatgard", service=True,
                        drop=DROP_SERVER, seeds=5, item="1g", study="fresh", apply=ALL_FRESH),
    "halfS_server": dict(variant="halfS_server", dataset="d2dev_fig3_1", model="dtcatgard", service=True,
                         drop=DROP_AGENT, seeds=5, item="1g", study="fresh", apply=ALL_FRESH),
    "nograph_S": dict(variant="nograph_S", dataset="d2dev_fig3_1", model="dtcatgard", service=True, drop=None, seeds=5,
                      item="1e", study="fresh", apply=ALL_FRESH + ("d2s",), sets=("model.use_graph=false",),
                      pair="nograph_noS"),
    "nograph_noS": dict(variant="nograph_noS", dataset="d2dev_fig3_1", model="dtcatgard", service=False, drop=None,
                        seeds=5, item="1e", study="fresh", apply=ALL_FRESH + ("d2s",), sets=("model.use_graph=false",)),
    "notime_Sf": dict(variant="notime_S", dataset="d2fdevu_fig3_1", model="dtcatgard", service=True, drop=TIME, seeds=5,
                      item="6.1", study="flash", apply=("d2ffresh", "d2rfresh", "d2u"), pair="notime_noSf"),
    "notime_noSf": dict(variant="notime_noS", dataset="d2fdevu_fig3_1", model="dtcatgard", service=False, drop=TIME,
                        seeds=5, item="6.1", study="flash", apply=("d2ffresh", "d2rfresh", "d2u")),
    "nosessions_Sr": dict(variant="nosessions_S", dataset="d2rdevu_fig3_1", model="dtcatgard", service=True, drop=None,
                          seeds=5, item="6.2", study="random", apply=("d2rfresh",),
                          sets=("data.split.exclude_flash_train=[flash_sessions]",), pair="nosessions_noSr"),
    "nosessions_noSr": dict(variant="nosessions_noS", dataset="d2rdevu_fig3_1", model="dtcatgard", service=False,
                            drop=None, seeds=5, item="6.2", study="random", apply=("d2rfresh",),
                            sets=("data.split.exclude_flash_train=[flash_sessions]",)),
    "notime_S": dict(variant="notime_S", dataset="d2dev_fig3_1", model="dtcatgard", service=True, drop=TIME, seeds=5,
                     item="6.3", study="fresh", apply=ALL_FRESH, pair="notime_noS"),
    "notime_noS": dict(variant="notime_noS", dataset="d2dev_fig3_1", model="dtcatgard", service=False, drop=TIME,
                       seeds=5, item="6.3", study="fresh", apply=ALL_FRESH),
}
SEARCH = {"hgb_fullsearch_S": "full_search_S", "hgb_fullsearch_noS": "full_search_noS"}
N_SEARCH = 20
# frozen groups applied again: manifest, and where they go
FROZEN = {"dtcatgard_S": "results/article_d2/freeze/manifest.json",
          "dtcatgard_noS": "results/article_d2/freeze/manifest.json",
          "dtcatgard_Sr": "results/article_d2/random/freeze/manifest.json",
          "dtcatgard_noSr": "results/article_d2/random/freeze/manifest.json",
          "dtcatgard_Sr_notime": "results/article_d2/random/freeze/manifest.json"}
FROZEN_MANIFESTS = ("results/article_d2/freeze/manifest.json", "results/article_d2/flash/freeze/manifest.json",
                    "results/article_d2/random/freeze/manifest.json", "results/article_d2/unseen/freeze/manifest.json")
MASK_BASES = {"d2fresh": "dtcatgard_S", "d2rfresh": "dtcatgard_Sr"}       # [П] 1 (д) and [П] 14
RENORM_RUNS = ("r1701", "r1702")                                          # [П] 7 part M
CHUNK = 200_000                                                           # windows per part of the bases' application


def model_dir(group: str, seed: int) -> str:
    g = GROUPS[group]
    return f"{POST}/{g['variant']}/{g['dataset']}/{g['model']}/seed_{seed:02d}"


def search_dir(group: str) -> str:
    return f"{POST}/{SEARCH[group]}/d2dev_fig3_1/search/hgb_full"


def copy_variants() -> dict:
    """{family: [variant]} of scripts/d2p_mask_sets.py (the order of its copies)."""
    hosts = range(1, 7)
    return {"mask": [f"mask_drop_h{h}" for h in hosts] + [f"mask_only_h{h}" for h in hosts],
            "corrupt": [f"delay_{d:g}" for d in (0.1, 0.2, 0.5, 1.0, 2.0, 5.0)]
            + [f"loss_{p:g}" for p in (0.1, 0.25, 0.5, 0.9)] + ["burst_2of10", "burst_5of10", "loss_all"]}


def copy_dir(base: str, variant: str) -> str:
    return f"{COPIES}/{base}/{variant}"


def absp(p) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def sha256(p) -> str:
    h = hashlib.sha256()
    with open(absp(p), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(p) -> dict:
    return json.loads(absp(p).read_text())


def frozen_entries(group: str) -> list:
    """Manifest entries (dir, service, val, val_sha256, files[, drop]) of a frozen group."""
    return load_json(FROZEN[group])["models"][group]
