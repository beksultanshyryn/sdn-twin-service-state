"""Shared pieces of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, declared
14.11.2026 before any code, sha256 77c42d36...): the series, branches and seeds (section 5), the kinds of attack and
the forms of legitimate load (section 4), the data sets and the model groups (sections 5, 6), the windows and their
masks (section 7: windows of an episode or a load by their last tick, clean normal windows), the rules on one feature
of channel S and the rule set R (section 6.3, thresholds at the validation quantiles or at the common quantile q of
equal actual FPR), the ensemble rules of the parameter study W6 (section 6.4), the exact binomial test and the
Clopper-Pearson interval of W1, Holm, and the bootstrap over runs and seeds of the earlier evaluations (holm, draws and
boot_mean are those of scripts/d2_eval.py, imported when first needed; single and compare are d2_eval.single /
compare with the replicates and the one-sided bounds kept), and the list of the files of a recorded run that the
evaluation reads (STAND_INPUTS: hashed by the freeze, checked before the opening).

Only the standard library, numpy and dt_catgard.schema / config are imported at the top: scripts/d2x_apply.py imports
this module with DTCG_SERVICE=1, the evaluation without it; nothing here loads torch (dt_catgard.data.windows does,
3.2 GB of virtual memory), so valid_ends is spelled out (the code of data.windows.valid_ends, checked in the tests).

D2X_ROOT: the tree whose data/, runs/ and results/ are read (default: this tree; ~/DT-CATGARD-d2 after the merge, where
the series is recorded and evaluated). Outputs go to <ROOT>/results/article_d2/o1 only when ROOT is this tree;
otherwise a script needs an explicit output directory, so that a development test never writes into another tree.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

TREE = Path(__file__).resolve().parents[1]
if str(TREE / "src") not in sys.path:
    sys.path.insert(0, str(TREE / "src"))
ROOT = Path(os.environ.get("D2X_ROOT", str(TREE))).resolve()

PROTOCOL = ("docs/article_d2/protocol_o1.md (main repository, declared 14.11.2026, sha256 "
            "77c42d36d62422086a7243c945995ddab4799a6d00a8906c267250d70b5fffe3)")
OUT = "results/article_d2/o1"
TICK_S = 0.1
CONFIG = "configs/d2_random.yaml"          # model, training, telemetry blocks of configs/stand_offline.yaml
N_BOOT = 10_000
BOOT_SEED = 0
ALPHA = 0.05

# ------------------------------------------------------------------------------------------------ series (section 5)
BRANCHES = ("AP", "AE", "NG", "B")
SERVER_OF = {"AP": "apache-prefork", "AE": "apache-event", "NG": "nginx", "B": "bounded"}   # run_start.http_server
DEV_SEEDS = tuple(range(2301, 2325))
VAL_SEEDS_X = (2304, 2307, 2308, 2309, 2316, 2320, 2323, 2324)
VAL_RUNS_X = tuple(f"r{s}" for s in VAL_SEEDS_X)
# the 14 validation runs of the fourth study (configs/d2_random.yaml, protocol_random.md:71-75)
VAL_RUNS_OLD = ("r1410", "r1420", "r1423", "r1425", "r1431", "r1432", "r1433", "r1434",
                "r2102", "r2103", "r2108", "r2111", "r2120", "r2124")
VAL_RUNS_ALL = VAL_RUNS_OLD + VAL_RUNS_X
FRESH_SEEDS = {"AP": tuple(range(2401, 2433)), "B": tuple(range(2401, 2433)),
               "AE": tuple(range(2401, 2413)), "NG": tuple(range(2401, 2413))}
AP_EXTRA_SEEDS = tuple(range(2433, 2449))   # up to 16 more AP runs after the W5 power check (section 9)
N_AP_CHOICES = (32, 40, 48)
# technical runs; r2397 on AP is deviation 1 (author 14.11.2026 13:49): r2399 has acl_tamper, r2397 acl_bypass
TECH_RUNS = {"r2398": ("AP", "AE", "NG"), "r2399": BRANCHES, "r2397": ("AP",)}

DEV_SET = "data/d2xdev_AP_fig3_1"
UNION = "data/d2xdevu_fig3_1"
UNION_NAME = "d2xdevu_fig3_1"
UNION_PARTS = ("data/d2dev_fig3_1", "data/d2rdev_fig3_1", DEV_SET)
OLD_UNION = "data/d2rdevu_fig3_1"          # training set of the fourth study (validation of the frozen models)


def fresh_set(branch: str) -> str:
    return f"data/d2xfresh_{branch}_fig3_1"


def series_dir(series: str, branch: str) -> str:
    return f"runs/stand/{series}/{branch}"


# ------------------------------------------------------------------------------------------------ kinds (section 4)
SHT = ("DDoS:sht_slowloris", "DDoS:sht_slowbody", "DDoS:sht_slowread")
SLOW_HTTP = "DDoS:slow_http"
HTTP_FLOOD = "DDoS:http_flood"
PV_KINDS = ("PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel", "PolicyViolation:acl_tamper")
ATTACK_KINDS = SHT + (SLOW_HTTP, HTTP_FLOOD) + PV_KINDS
SERVICE_KINDS = SHT + (SLOW_HTTP, HTTP_FLOOD)      # attacks on the HTTP service of one victim
SLOW_KINDS = SHT + (SLOW_HTTP,)
PV_OF_SEED = {0: PV_KINDS[0], 1: PV_KINDS[1], 2: PV_KINDS[2]}   # seed mod 3
LOADS = ("slow_clients", "flash_sessions", "flash_httperf", "flash_saturating")   # labelled normal (decision 9)
CROWDS = ("flash_sessions", "flash_httperf", "flash_saturating")                  # W5 group (a)
SLOW_CLIENTS = ("slow_clients",)                                                  # W5 group (b)
W5_GROUPS = {"crowds": CROWDS, "slow_clients": SLOW_CLIENTS}
# W5: hypothesis delta_g < bar; group (b) +10 p.p. by deviation 3 (docs/article_d2/o1_clarifications.md), declared 0;
# descriptive bar of group (b) +5 p.p., as the -5 p.p. of W4 (the 95th percentile of delta*). The evaluation and the
# freeze manifest both take them from here.
W5_BARS = {"crowds": 0.0, "slow_clients": 0.10}
W5B_BAR_DESC = 0.05
LEVELS = (0.01, 0.001)
EQ = "eq1"                       # threshold at equal actual FPR 1 % on the clean normal windows of a branch
GUARD_S = 5.0                    # clean normal windows end at least 5 s after the end of any episode

# ------------------------------------------------------------------------------------------------ rules (section 6.3)
FEATURE_RULES = {"n2": (2,), "n3": (3,), "n8": (8,), "n4_and_n8": (4, 8)}   # feature numbers, 1-based (schema.py)
W2_RULE = {"DDoS:sht_slowloris": "n2", "DDoS:sht_slowbody": "n2", "DDoS:sht_slowread": "n8"}
QUANT = {0.01: 0.99, 0.001: 0.999}

# ------------------------------------------------------------------------------------------------ models (section 6)
O1_RUNS = "runs/article_d2/o1"
NEW_GROUPS = {"dtcatgard_Sx": (f"{O1_RUNS}/S/{UNION_NAME}/dtcatgard", True),
              "dtcatgard_noSx": (f"{O1_RUNS}/noS/{UNION_NAME}/dtcatgard", False)}
NEW_SEEDS = 10
FROZEN_MANIFEST = "results/article_d2/random/freeze/manifest.json"
FROZEN_COMMIT = "7c80880"
FROZEN_GROUPS = ("dtcatgard_Sr", "dtcatgard_noSr")
WAVE2_MANIFEST = "results/article_d2/posthoc/freeze/manifest.json"
WAVE2_THRESHOLDS = "results/article_d2/posthoc/thresholds.json"
WAVE2_BASES = ("hgb_full_S", "hgb_full_noS", "ae_full_S", "ae_full_noS", "hgb_fullsearch_S", "hgb_fullsearch_noS")
PAIRS = {"new": ("dtcatgard_Sx", "dtcatgard_noSx"), "frozen": ("dtcatgard_Sr", "dtcatgard_noSr")}
P01B = "results/article_d2/posthoc/p01b/summary.json"
# frozen d2rdevu thresholds of the rules on B, as the protocol prints them (section 6.3); the values are read from p01b
# and checked against these within the printed rounding
B_RULES_PRINTED = {"n2": {0.01: 1.0, 0.001: 8.0}, "n8": {0.01: 1790.0, 0.001: 2951.3}}

# ------------------------------------------------------------------------------------------------ outputs
RULE_THRESHOLDS = f"{OUT}/rule_thresholds.json"
MODEL_THRESHOLDS = f"{OUT}/model_thresholds.json"
W6_A = f"{OUT}/w6_a.json"
W6_B = f"{OUT}/w6_b.json"
POWER_CHECK = f"{OUT}/power_check.json"
FREEZE = f"{OUT}/freeze/manifest.json"
PRED = f"{OUT}/predictions"
DEV_PRED = f"{OUT}/dev_predictions"
SUMMARY = f"{OUT}/summary.json"
PRED_COLS = ("id", "run", "tick", "y_true", "y_pred", "p_0", "p_1", "p_2", "p_3", "p_4", "variant")


def absp(p) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def out_path(rel: str, out_dir: Optional[str] = None) -> Path:
    """Where an output goes: <out_dir>/<name of rel> when out_dir is given, else <ROOT>/<rel>; the latter only when
    ROOT is this tree (a test reading another tree must name its output directory)."""
    if out_dir:
        return Path(out_dir) / Path(rel).name
    if ROOT != TREE.resolve():
        raise SystemExit(f"reading from {ROOT} (D2X_ROOT), not this tree: give an output directory")
    return ROOT / rel


def sha256(p) -> str:
    h = hashlib.sha256()
    with open(absp(p), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(p) -> dict:
    return json.loads(absp(p).read_text(encoding="utf-8"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=_jsonable) + "\n", encoding="utf-8")
    tmp.replace(path)


def _jsonable(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def lv_key(level) -> str:
    """JSON key of a level: '0.01', '0.001', 'eq1', 'argmax'."""
    return level if isinstance(level, str) else repr(float(level))


@lru_cache(maxsize=None)
def window_horizon() -> Tuple[int, int]:
    from dt_catgard.config import load_config
    cfg = load_config(str(TREE / CONFIG))
    return int(cfg.telemetry.window), int(cfg.telemetry.horizon)


# ------------------------------------------------------------------------------------------------ kinds and features
def variants() -> tuple:
    from dt_catgard import schema
    return tuple(schema.VARIANTS)


def kind_index(name: str) -> int:
    v = variants()
    if name not in v:
        raise SystemExit(f"{name} is not in dt_catgard.schema.VARIANTS: the new kinds are appended there before the data "
                         "sets are built (protocol, section 2, item 7)")
    return v.index(name)


def feature_names() -> tuple:
    from dt_catgard.schema import SERVICE_FEATURE_NAMES
    return tuple(SERVICE_FEATURE_NAMES)


def feature_of(number: int) -> str:
    return feature_names()[number - 1]


# ------------------------------------------------------------------------------------------------ data sets
@dataclass
class Light:
    """The arrays of a data set that the rules and the masks need (run ids, ticks, labels, kinds, channel S of the
    hosts), without node and edge arrays."""
    path: Path
    run_id: np.ndarray
    tick: np.ndarray
    labels: np.ndarray
    variant: np.ndarray
    service_x: Optional[np.ndarray]       # (T, hosts, 14)
    service_mask: Optional[np.ndarray]
    hosts: List[str]
    meta: dict

    @property
    def n_ticks(self) -> int:
        return int(self.labels.shape[0])


def load_light(ds_dir, service: bool = True) -> Light:
    p = absp(ds_dir)
    z = np.load(p / "ticks.npz")
    meta = json.loads((p / "meta.json").read_text())
    names = meta["node_names"]
    h = [i for i, n in enumerate(names) if n.startswith("h")]
    sx = sm = None
    if service:
        if "service_x" not in z.files:
            raise SystemExit(f"{p}: no group Service in the data set")
        sx = z["service_x"][:, h, :]
        sm = z["service_mask"][:, h, :]
    return Light(p, z["run_id"], z["tick"], z["labels"], z["variant"] if "variant" in z.files else
                 np.zeros(len(z["labels"]), np.int16), sx, sm, [names[i] for i in h], meta)


def valid_ends(run_id: np.ndarray, window: int, horizon: int) -> np.ndarray:
    """Every window end whose window and forecast target lie inside one run (dt_catgard.data.windows.valid_ends)."""
    n = len(run_id)
    idx = np.arange(n)
    lo, hi = idx - window + 1, idx + horizon
    ok = (lo >= 0) & (hi < n)
    lo_c, hi_c = np.clip(lo, 0, n - 1), np.clip(hi, 0, n - 1)
    ok &= (run_id[lo_c] == run_id) & (run_id[hi_c] == run_id)
    return idx[ok]


def run_order(ds: Light) -> List[int]:
    """Run ids in the order of meta run_dirs (order of appearance)."""
    return list(dict.fromkeys(ds.run_id.tolist()))


def run_dir_map(ds: Light) -> Dict[int, str]:
    ids = run_order(ds)
    dirs = ds.meta["run_dirs"]
    if len(ids) != len(dirs):
        raise SystemExit(f"{ds.path}: {len(ids)} runs in ticks.npz, {len(dirs)} in meta run_dirs")
    return {i: str(d) for i, d in zip(ids, dirs)}


def run_name_map(ds: Light) -> Dict[int, str]:
    return {i: Path(d).name for i, d in run_dir_map(ds).items()}


def ends_of_runs(ds: Light, names: Optional[Sequence[str]] = None) -> np.ndarray:
    """Window ends of the data set (valid_ends), only of the named runs when names are given (every name must be
    there); the windows of a whole run are those of val_run_split with purge, the run being one part."""
    w, h = window_horizon()
    ends = valid_ends(ds.run_id, w, h)
    if names is None:
        return ends
    nm = run_name_map(ds)
    missing = [n for n in names if n not in nm.values()]
    if missing:
        raise SystemExit(f"{ds.path}: runs {missing} not in the data set")
    keep = [r for r, n in nm.items() if n in set(names)]
    return ends[np.isin(ds.run_id[ends], keep)]


def stand_dir(run_dir) -> Path:
    """Recorded run directory of a replay directory (its SOURCE.txt), or the directory itself."""
    rd = Path(run_dir)
    src = rd / "SOURCE.txt"
    return Path(src.read_text().split()[0]) if src.exists() else rd


# files of a recorded run (runs/stand/<series>/<branch>/rNNNN) that scripts/d2x_eval.py reads besides the data set and
# the replay copy of the scenario log: the stand's scenario log and the request journals (W1 and D1 through
# stand/scripts/d2pilot_eval.run_info / requests), the statistics of slowhttptest (W1, descriptive), the collector
# outside the server and the bounded server's metrics (D3), the status pages (D4), the summaries of the agent and of
# the collector (D8). The outputs of httperf and curl are read only through measured of the scenario log. The freeze
# hashes them for every run of d2xfresh; the evaluation checks them before any measure (protocol, section 8)
STAND_INPUTS = ("scenario.jsonl", "traffic/req_*.csv", "traffic/svc_*_summary.json", "traffic/svcsrv_*.jsonl",
                "traffic/svcsrv_*_summary.json", "traffic/svcext_*.jsonl", "traffic/svcext_*_summary.json",
                "traffic/svcstatus_*.jsonl", "attacks/*.csv")


def stand_files(run_dir) -> List[str]:
    """Paths (relative to the recorded run directory) of the files of STAND_INPUTS of a run, sorted."""
    d = stand_dir(run_dir)
    out = set()
    for pat in STAND_INPUTS:
        out.update(str(p.relative_to(d)) for p in d.glob(pat) if p.is_file())
    return sorted(out)


def stand_hashes(run_dirs: Iterable) -> Dict[str, Dict[str, str]]:
    """{recorded run directory: {relative path: sha256}} of the files of STAND_INPUTS of the runs (replay directories
    of a data set's meta, or recorded ones)."""
    out = {}
    for rd in run_dirs:
        d = stand_dir(rd)
        out[str(d)] = {f: sha256(d / f) for f in stand_files(d)}
    return out


# ------------------------------------------------------------------------------------------------ scenario logs
@lru_cache(maxsize=None)
def _events(run_dir: str) -> tuple:
    p = Path(run_dir) / "scenario.jsonl"
    ev = [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
    return tuple(sorted(ev, key=lambda e: e["t"]))


def events(run_dir) -> List[dict]:
    return list(_events(str(run_dir)))


@lru_cache(maxsize=None)
def _episodes(run_dir: str):
    ev = _events(run_dir)
    t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
    attacks, loads, open_a, fs = [], [], {}, None
    for e in ev:
        if e["event"] == "attack_start":
            open_a[e["id"]] = e
        elif e["event"] == "attack_end" and e.get("id") in open_a:
            s = open_a.pop(e["id"])
            p = s.get("params") or {}
            att = s.get("attacker")
            attacks.append(dict(id=s["id"], cls=s.get("class"), kind=f"{s.get('class')}:{p.get('kind') or p.get('subtype')}",
                                victim=s.get("victim"), attackers=list(att) if isinstance(att, list) else ([att] if att else []),
                                start=float(s["t"]), end=float(e["t"]), params=p, measured=e.get("measured") or {}))
        elif e["event"] == "flash_start":
            fs = e
        elif e["event"] == "flash_end" and fs is not None:
            p = fs.get("params") or {}
            loads.append(dict(form=p.get("kind", "flash_crowd"), server=fs.get("server"), clients=list(fs.get("clients") or []),
                              start=float(fs["t"]), end=float(e["t"]), params=p, measured=e.get("measured") or {}))
            fs = None
    return t0, tuple(attacks), tuple(loads)


def episodes(run_dir) -> Tuple[float, List[dict], List[dict]]:
    """(t0, attack episodes, legitimate loads) of a run from its scenario log. Attack: id, cls, kind ('Class:kind' as in
    schema.VARIANTS), victim, attackers, start, end (absolute s), params, measured. Load (flash_start ... flash_end):
    form (params.kind), server, clients, start, end, params, measured."""
    t0, a, l = _episodes(str(run_dir))
    return t0, [dict(x) for x in a], [dict(x) for x in l]


def tick_end_times(ds: Light) -> np.ndarray:
    """End time t0 + (tick + 1) * 0.1 s of every tick of the data set, by the scenario log of its run."""
    out = np.full(ds.n_ticks, np.nan)
    for rid, rd in run_dir_map(ds).items():
        sel = ds.run_id == rid
        out[sel] = episodes(rd)[0] + (ds.tick[sel].astype(np.float64) + 1.0) * TICK_S
    return out


# ------------------------------------------------------------------------------------------------ window masks
class Windows:
    """The windows of one data set (ends), with the per-window arrays the measures need: run, tick, label, kind, end
    time of the last tick, and the masks of section 7."""

    def __init__(self, ds: Light, ends: np.ndarray):
        self.ds = ds
        self.ends = np.asarray(ends, dtype=np.int64)
        self.run = ds.run_id[self.ends].astype(np.int64)
        self.tick = ds.tick[self.ends]
        self.y = ds.labels[self.ends].astype(np.int64)
        self.variant = ds.variant[self.ends].astype(np.int64)
        self.te_rows = tick_end_times(ds)
        self.te = self.te_rows[self.ends]
        self.runs = np.unique(self.run)
        self.dirs = run_dir_map(ds)

    def __len__(self) -> int:
        return len(self.ends)

    @property
    def normal(self) -> np.ndarray:
        return self.y == 0

    def kind(self, kinds: Iterable[str]) -> np.ndarray:
        """Attack windows of the kinds (variant names), as d2_eval.run_matrix selects them."""
        return (self.y != 0) & np.isin(self.variant, [kind_index(k) for k in kinds])

    def loads(self, forms: Iterable[str]) -> np.ndarray:
        """Windows whose last tick lies in [flash_start, flash_end) of a load of the given forms (d2r_common.flash_masks
        with every form named explicitly)."""
        forms = set(forms)
        out = np.zeros(len(self), bool)
        for rid, rd in self.dirs.items():
            sel = np.flatnonzero(self.run == rid)
            if not len(sel):
                continue
            for ld in episodes(rd)[2]:
                if ld["form"] in forms:
                    out[sel] |= (self.te[sel] >= ld["start"]) & (self.te[sel] < ld["end"])
        return out

    def load_rows(self, pred) -> np.ndarray:
        """Windows whose last tick lies in a load for which pred(load) is true."""
        out = np.zeros(len(self), bool)
        for rid, rd in self.dirs.items():
            sel = np.flatnonzero(self.run == rid)
            if not len(sel):
                continue
            for ld in episodes(rd)[2]:
                if pred(dict(ld, run=rid, run_dir=rd)):
                    out[sel] |= (self.te[sel] >= ld["start"]) & (self.te[sel] < ld["end"])
        return out

    @property
    def clean_normal(self) -> np.ndarray:
        """Section 7: normal windows none of whose 20 ticks lies in an attack episode or a legitimate load, and whose
        last tick ends at least 5 s after the end of every episode and load of the run (te not in [end, end + 5 s))."""
        if getattr(self, "_clean", None) is None:
            w, _ = window_horizon()
            covered = np.zeros(self.ds.n_ticks, bool)
            guard = np.zeros(self.ds.n_ticks, bool)
            for rid, rd in self.dirs.items():
                rows = np.flatnonzero(self.ds.run_id == rid)
                if not len(rows):
                    continue
                t = self.te_rows[rows]
                _, att, lds = episodes(rd)
                for e in list(att) + list(lds):
                    covered[rows] |= (t >= e["start"]) & (t < e["end"])
                    guard[rows] |= (t >= e["end"]) & (t < e["end"] + GUARD_S)
            cs = np.concatenate([[0], np.cumsum(covered)])
            lo = self.ends - w + 1
            if (lo < 0).any() or (self.ds.run_id[np.clip(lo, 0, None)] != self.run).any():
                raise SystemExit(f"{self.ds.path}: a window reaches outside its run")
            n_cov = cs[self.ends + 1] - cs[lo]
            self._clean = (self.y == 0) & (n_cov == 0) & ~guard[self.ends]
        return self._clean


# ------------------------------------------------------------------------------------------------ rules on channel S
def host_values(ds: Light, ends: np.ndarray, number: int) -> np.ndarray:
    """(windows, hosts) value of feature No. `number` of channel S at the last tick of each window, 0 where masked (as
    d2_bases.rule_refl and scripts/d2p_episodes.host_values), float64."""
    j = number - 1
    e = np.asarray(ends, dtype=np.int64)
    return np.where(ds.service_mask[e, :, j], ds.service_x[e, :, j].astype(np.float64), 0.0)


def rule_score(ds: Light, ends: np.ndarray, number: int) -> np.ndarray:
    """Score of a single rule: the largest value of the feature over the hosts at the last tick of the window."""
    return host_values(ds, ends, number).max(axis=1)


def rule_alarm(ds: Light, ends: np.ndarray, rule: str, thr) -> np.ndarray:
    """Alarm of a rule of FEATURE_RULES at threshold thr (a number; for the double rule a pair): score > thr; the
    double rule host-wise, both features of one host strictly above their thresholds."""
    nos = FEATURE_RULES[rule]
    if len(nos) == 1:
        return rule_score(ds, ends, nos[0]) > float(thr)
    t1, t2 = thr
    return ((host_values(ds, ends, nos[0]) > float(t1)) & (host_values(ds, ends, nos[1]) > float(t2))).any(axis=1)


def quantile_thresholds(score: np.ndarray, normal: np.ndarray) -> Dict[float, float]:
    """{0.01: 0.99 quantile, 0.001: 0.999 quantile} of the score on the normal windows (np.quantile, linear)."""
    s = np.asarray(score, float)[normal]
    if not len(s):
        raise SystemExit("no normal windows for the thresholds")
    return {lv: float(np.quantile(s, q)) for lv, q in QUANT.items()}


def common_q(scores: Sequence[np.ndarray], ref: np.ndarray, cap: float = 0.01, iters: int = 64):
    """The smallest common quantile q at which an alarm of any score (score_f > its quantile q on the reference
    windows) falls on at most `cap` of the reference windows (section 7: the rule set R at equal actual FPR 1 %, the
    clean normal windows as reference; also the majority rule of W6 on the normal validation windows). The share is
    non-increasing in q; bisection on [0, 1] keeps the upper end, which always meets the cap (at q = 1 no score is
    strictly above its maximum). Returns (q, thresholds per score, share at q)."""
    ref_scores = [np.asarray(s, float)[ref] for s in scores]
    if not len(ref_scores[0]):
        raise SystemExit("no reference windows for the common quantile")

    def share(q):
        thr = [float(np.quantile(s, q)) for s in ref_scores]
        hit = np.zeros(len(ref_scores[0]), bool)
        for s, t in zip(ref_scores, thr):
            hit |= s > t
        return float(hit.mean()), thr
    lo, hi = 0.0, 1.0
    if share(lo)[0] <= cap:
        hi = lo
    else:
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if share(mid)[0] <= cap:
                hi = mid
            else:
                lo = mid
    sh, thr = share(hi)
    return hi, thr, sh


def flood_selection(ds: Light, ends: np.ndarray) -> Tuple[int, List[dict]]:
    """Section 6.3: the feature of channel S with the largest share of the HTTP-flood windows of validation above its
    0.99 quantile of the normal windows of validation (ties: the smaller number); all 14 rows are returned. The share
    is over the windows (pooled over the validation runs)."""
    y = ds.labels[ends]
    normal = y == 0
    flood = (y != 0) & (ds.variant[ends] == kind_index(HTTP_FLOOD))
    if not flood.any():
        raise SystemExit("no HTTP-flood windows in validation")
    rows, best = [], None
    for no, name in enumerate(feature_names(), start=1):
        s = rule_score(ds, ends, no)
        t = float(np.quantile(s[normal], 0.99))
        share = float((s[flood] > t).mean())
        rows.append(dict(number=no, feature=name, threshold_q99=t, share=share, flood_windows=int(flood.sum()),
                         normal_windows=int(normal.sum())))
        if best is None or share > rows[best - 1]["share"]:
            best = no
    return best, rows


# ------------------------------------------------------------------------------------------------ ensemble rules (W6)
ENS_RULES = ("mean", "median", "majority")
MAJORITY_K = 6


def ens_score(p0: np.ndarray, rule: str) -> np.ndarray:
    """(seeds, windows) p_0 -> the ensemble score 1 - p_0 of the mean p_0 over the seeds (the published rule,
    d2r_eval.ensemble, the same arithmetic) or of the median p_0 over the seeds."""
    if rule == "mean":
        return 1.0 - p0.mean(axis=0)
    if rule == "median":
        return 1.0 - np.median(p0, axis=0)
    raise ValueError(rule)


def level_threshold(score: np.ndarray, normal: np.ndarray, level: float) -> float:
    """measures.val_thresholds on one score: np.quantile(score of the normal windows, 1 - level)."""
    return float(np.quantile(np.asarray(score, float)[normal], 1.0 - level))


def majority_alarm(scores: np.ndarray, thr: Sequence[float], k: int = MAJORITY_K) -> np.ndarray:
    """At least k seeds with their score strictly above their own threshold."""
    return (scores > np.asarray(thr, float)[:, None]).sum(axis=0) >= k


def majority_q(scores: np.ndarray, normal: np.ndarray, level: float, k: int = MAJORITY_K, iters: int = 64):
    """W6 rule (3): the quantile q (one for every seed, each seed's threshold its own quantile q of its normal
    validation scores) at which the share of normal validation windows with a majority alarm is at most `level` and
    as close to it as possible: the smallest such q (the share is non-increasing in q). (q, thresholds, share)."""
    ref = [np.asarray(s, float)[normal] for s in scores]

    def share(q):
        thr = [float(np.quantile(s, q)) for s in ref]
        return float(majority_alarm(np.stack(ref), thr, k).mean()), thr
    lo, hi = 0.0, 1.0
    if share(lo)[0] <= level:
        hi = lo
    else:
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if share(mid)[0] <= level:
                hi = mid
            else:
                lo = mid
    sh, thr = share(hi)
    return hi, thr, sh


# ------------------------------------------------------------------------------------------------ statistics
def binom_greater(k: int, n: int, p0: float = 0.5) -> float:
    """Exact one-sided binomial p-value of h > p0: P(X >= k | n, p0)."""
    from scipy.stats import binom
    return float(binom.sf(k - 1, n, p0)) if n > 0 else 1.0


def clopper_pearson(k: int, n: int, alpha: float = ALPHA) -> Tuple[Optional[float], Optional[float]]:
    """Two-sided (1 - alpha) Clopper-Pearson interval of k successes in n."""
    from scipy.stats import beta
    if n <= 0:
        return None, None
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return lo, hi


def _d2_eval():
    """scripts/d2_eval.py, imported when first needed: it refuses DTCG_SERVICE at import, and with that variable set
    only the application imports this module, which never calls the statistics."""
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import d2_eval
    return d2_eval


def holm(ps: Dict[str, float]) -> Dict[str, float]:
    """Holm-adjusted p-values: d2_eval.holm."""
    return _d2_eval().holm(ps)


def draws(rng, n_runs: int, n_boot: int, seed_counts):
    """d2_eval.draws: one draw of the runs, then one of the seeds of every model."""
    return _d2_eval().draws(rng, n_runs, n_boot, seed_counts)


def boot_mean(M: np.ndarray, rr: np.ndarray, sd: np.ndarray) -> np.ndarray:
    """d2_eval.boot_mean: per replicate the mean over the drawn seeds of the mean over the drawn runs of M (S, R)."""
    return _d2_eval().boot_mean(M, rr, sd)


def single(M: np.ndarray, rng, n_boot: int = N_BOOT) -> dict:
    """d2_eval.single (the same draws) with the replicates: value, two-sided 95 % interval, one-sided bounds, runs."""
    M = np.atleast_2d(M)
    ok = ~np.isnan(M[0])
    if not ok.any():
        return dict(value=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None, runs=0, reps=None)
    M = M[:, ok]
    rr, (sd,) = draws(rng, M.shape[1], n_boot, (M.shape[0],))
    reps = boot_mean(M, rr, sd)
    return dict(value=float(M.mean()), lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)),
                lower_one_sided_95=float(np.percentile(reps, 5)), upper_one_sided_95=float(np.percentile(reps, 95)),
                runs=int(ok.sum()), reps=reps)


def compare(A: np.ndarray, B: np.ndarray, rng, n_boot: int = N_BOOT) -> dict:
    """d2_eval.compare (the same draws): A - B over the runs both have, runs drawn jointly, the seeds of each model
    independently; with the replicates and the one-sided bounds."""
    A, B = np.atleast_2d(A), np.atleast_2d(B)
    ok = ~np.isnan(A[0]) & ~np.isnan(B[0])
    if not ok.any():
        return dict(delta=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None, runs=0, reps=None)
    A, B = A[:, ok], B[:, ok]
    rr, (sa, sb) = draws(rng, A.shape[1], n_boot, (A.shape[0], B.shape[0]))
    reps = boot_mean(A, rr, sa) - boot_mean(B, rr, sb)
    return dict(delta=float(np.mean(A.mean(axis=0) - B.mean(axis=0))), lo=float(np.percentile(reps, 2.5)),
                hi=float(np.percentile(reps, 97.5)), lower_one_sided_95=float(np.percentile(reps, 5)),
                upper_one_sided_95=float(np.percentile(reps, 95)), runs=int(ok.sum()), reps=reps)


def share_matrix(alarms: Sequence[np.ndarray], mask: np.ndarray, run: np.ndarray, runs: np.ndarray) -> np.ndarray:
    """(seeds, runs) share of the masked windows with an alarm in each run (d2_eval.run_matrix with any mask); NaN in
    the runs without such windows."""
    size = int(max(runs.max(), run.max())) + 1
    den = np.bincount(run[mask], minlength=size)[runs].astype(float)
    out = np.full((len(alarms), len(runs)), np.nan)
    for s, a in enumerate(alarms):
        num = np.bincount(run[mask], weights=np.asarray(a, float)[mask], minlength=size)[runs]
        out[s] = np.where(den > 0, num / np.maximum(den, 1), np.nan)
    return out


def pooled_share(alarms: Sequence[np.ndarray], mask: np.ndarray, run: np.ndarray, runs: np.ndarray, rng,
                 n_boot: int = N_BOOT) -> dict:
    """Share of the masked windows with an alarm pooled over all of them (as fpr_at_fpr1 of the openings; the actual
    FPR of section 7): per seed sum of the alarms / sum of the windows over the runs, mean over the seeds; bootstrap
    with the runs drawn with replacement (weights = multiplicities) and then the seeds (scripts/d2p_common.boot_pooled,
    the same draws)."""
    size = int(max(runs.max(), run.max())) + 1
    den = np.bincount(run[mask], minlength=size)[runs].astype(float)
    num = np.stack([np.bincount(run[mask], weights=np.asarray(a, float)[mask], minlength=size)[runs] for a in alarms])
    keep = den > 0
    num, den = num[:, keep], den[keep]
    if not len(den):
        return dict(value=None, lo=None, hi=None, runs=0, windows=0)
    point = float(np.mean(num.sum(axis=1) / den.sum()))
    rr, (sd,) = draws(rng, len(den), n_boot, (num.shape[0],))
    w = np.zeros((n_boot, len(den)))
    np.add.at(w, (np.repeat(np.arange(n_boot), len(den)), rr.ravel()), 1.0)
    per_seed = (w @ num.T) / np.maximum(w @ den, 1e-12)[:, None]
    reps = np.take_along_axis(per_seed, sd, axis=1).mean(axis=1)
    return dict(value=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)),
                runs=int(len(den)), windows=int(den.sum()))


def drop_reps(d: dict) -> dict:
    return {k: v for k, v in d.items() if k != "reps"}
