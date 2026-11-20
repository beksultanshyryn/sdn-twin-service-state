"""Episodes, windows and the helpers of the post hoc analysis of article D2, wave 1, part B (docs/article_d2/
protocol_posthoc.md of the main repository, declared 13.11.2026 before any code; items [П] 1 (б), 5, 7, 8, 9). Built on
scripts/d2p_common.py (owner: wave 1, part A), which it imports and does not change; what that module does not give and
these items need is here.

Episodes (d2p_common.episodes / episode_index over scenario.jsonl of every run): kind, victim, attackers, start, end; the
planned connections (params.conns x the number of attackers) and the actual ones (attack_end.measured: the sum of
open_max over the attackers -- the main count of [П] 5 -- and the sum of connections). A window belongs to an episode
by its last tick: its end t0 + (tick + 1) * 0.1 s lies in [start, end), as the labels of the data sets
(dt_catgard.data.stand.labels_from_scenario) and d2r_common.flash_masks. Early episode: start before 900 s from the run
start, late: the others; the first 20 s of an episode ([П] 5); the guard interval [end, end + G) after an episode
([П] 8); the window before an episode ([П] 9).

Also:
  * load_light: the group Service of a data set (service_x, service_mask) with labels, kinds, runs and ticks, without the
    node and edge arrays; window ends as scripts/d2_bases.py takes them (data.windows.valid_ends);
  * host_values / rule_score / pair_alarm: the rules on channel S of [П] 1 (б) (score of a window: the largest value over
    the hosts at its last tick, masked values as 0, as rule_refl);
  * weighted_quantile (the convention of measures.measures_from for the median and p95 of the delay), spearman_weighted
    (rank correlation of a sample drawn with multiplicities, for the bootstrap over runs);
  * the binned ROC of measures.block_stats (logit of 1 - p_0 in measures.SCORE_BINS) with the full AUC and the pAUC of
    measures._roc_measures (area of min(FPR, f), divided by f);
  * dev stand-ins (--dev, tests on development data): the validation predictions of the frozen models on their
    development sets in place of the fresh windows, the rules computed on the same validation windows (Source, align);
  * main_flow: the three modes of the scripts (--selfcheck; --dev; the main mode only at a tag of CODE_TAGS (d2posthoc1, d2posthoc1b), with
    10 000 replicates, after the self-check, which stops it on any mismatch, plan, section 1; an item outside wave 1
    passes its own tags, allowed); write: the summary into results/article_d2/posthoc/pNN/ or, for tests, into --out-dir.

Run without DTCG_SERVICE and DTCG_DROP_FEATURES (d2p_common refuses them).
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402  (sets sys.path to src/ and scripts/)
from dt_catgard.article.measures import SCORE_BINS  # noqa: E402
from dt_catgard.schema import NORMAL, SERVICE_FEATURE_NAMES, VARIANTS  # noqa: E402

TICK_S = C.TICK_S
EARLY_S = 900.0                 # [П] 5: early episode starts before 900 s from the run start
FIRST_S = 20.0                  # [П] 5: the first 20 s of every episode
GUARD_GRID = (0.0, 5.0, 10.0, 20.0, 40.0, 60.0)          # [П] 8
SLOW_KINDS = ("DDoS:slow_http", "DDoS:slow_post", "DDoS:slow_read")
COL = {n: j for j, n in enumerate(SERVICE_FEATURE_NAMES)}
PRED_COLS = ("id", "run", "tick", "y_true", "y_pred", "p_0", "p_1", "p_2", "p_3", "p_4", "variant")


# ----------------------------------------------------------------------------------------------------- data sets
@dataclass
class Light:
    """The arrays of a data set that the rules and the masks need (duck type of TickDataset for valid_ends,
    val_run_split, d2_bases.rule_s / rule_refl and d2r_bases.rule_s_val)."""
    path: Path
    run_id: np.ndarray
    tick: np.ndarray
    labels: np.ndarray
    variant: np.ndarray
    service_x: Optional[np.ndarray]
    service_mask: Optional[np.ndarray]
    meta: dict

    @property
    def n_ticks(self) -> int:
        return int(self.labels.shape[0])


def load_light(ds_dir, service: bool = True) -> Light:
    p = C.absp(ds_dir)
    z = np.load(p / "ticks.npz")
    meta = json.loads((p / "meta.json").read_text())
    return Light(p, z["run_id"], z["tick"], z["labels"], z["variant"],
                 z["service_x"] if service else None, z["service_mask"] if service else None, meta)


@lru_cache(maxsize=None)
def window_horizon(config: str = "configs/d2_series.yaml") -> Tuple[int, int]:
    from dt_catgard.config import load_config
    cfg = load_config(str(C.absp(config)))
    return int(cfg.telemetry.window), int(cfg.telemetry.horizon)


def valid_ends(ds: Light) -> np.ndarray:
    from dt_catgard.data.windows import valid_ends as _ve
    w, h = window_horizon()
    return _ve(ds, w, h)


def val_ends(ds: Light, config: str) -> np.ndarray:
    """Validation window ends of a development data set (data.windows.val_run_split with the val_runs of the config)."""
    from dt_catgard.config import load_config
    from dt_catgard.data.windows import val_run_split
    cfg = load_config(str(C.absp(config)))
    return val_run_split(ds, cfg.telemetry.window, cfg.telemetry.horizon, cfg.data.split.val_runs).val


def train_ends(ds: Light, config: str) -> np.ndarray:
    from dt_catgard.config import load_config
    from dt_catgard.data.windows import val_run_split
    cfg = load_config(str(C.absp(config)))
    return val_run_split(ds, cfg.telemetry.window, cfg.telemetry.horizon, cfg.data.split.val_runs).train


def window_frame(ds: Light, ends: np.ndarray) -> pd.DataFrame:
    """id, run, tick, y_true, variant of the windows ending at `ends` (as d2_bases.frame without the scores)."""
    return pd.DataFrame({"id": ends, "run": ds.run_id[ends], "tick": ds.tick[ends], "y_true": ds.labels[ends],
                         "variant": ds.variant[ends].astype(int)})


# ----------------------------------------------------------------------------------------------------- rules on S
def host_index(ds) -> np.ndarray:
    """Columns of the hosts (node names h*), as d2_bases.hosts_of."""
    return np.array([i for i, n in enumerate(ds.meta["node_names"]) if n.startswith("h")], dtype=np.int64)


def host_values(ds, ends: np.ndarray, feature: str) -> np.ndarray:
    """(windows, hosts) value of a feature of the group Service at the last tick of each window, 0 where masked (as
    d2_bases.rule_s / rule_refl), in float64 (the float32 values are kept exactly)."""
    h, j = host_index(ds), COL[feature]
    e = np.asarray(ends, dtype=np.int64)[:, None]
    x = ds.service_x[e, h[None, :], j].astype(np.float64)
    m = ds.service_mask[e, h[None, :], j]
    return np.where(m, x, 0.0)


def rule_score(ds, ends: np.ndarray, feature: str) -> np.ndarray:
    """Score of a single rule: the largest value of the feature over the hosts at the last tick of the window."""
    return host_values(ds, ends, feature).max(axis=1)


def pair_alarm(ds, ends: np.ndarray, f1: str, t1: float, f2: str, t2: float) -> np.ndarray:
    """Double rule: some host has both features strictly above their thresholds at the last tick of the window."""
    return ((host_values(ds, ends, f1) > t1) & (host_values(ds, ends, f2) > t2)).any(axis=1)


# ----------------------------------------------------------------------------------------------------- episodes
EP_COLS = ("ep", "run", "run_name", "id", "cls", "kind", "victim", "attackers", "n_attackers", "start", "end", "a", "b",
           "duration", "early", "conns_param", "conns_planned", "open_max_sum", "open_max_n", "connections_sum",
           "windows")


def episode_table(df: pd.DataFrame, ds_dir) -> Tuple[np.ndarray, pd.DataFrame]:
    """(episode row of every window, -1 outside the episodes; table of the episodes of the runs of df). The table keeps
    every episode of those runs, also the ones without windows (column windows = 0)."""
    idx, eps = C.episode_index(df, ds_dir)
    rows = []
    for k, ep in enumerate(eps):
        att = [str(a) for a in ep["attackers"]]
        meas = {a: v for a, v in (ep["measured"] or {}).items() if isinstance(v, dict)}
        om = [float(v["open_max"]) for v in meas.values() if v.get("open_max") is not None]
        cn = [float(v["connections"]) for v in meas.values() if v.get("connections") is not None]
        conns = (ep["params"] or {}).get("conns")
        rows.append(dict(ep=k, run=int(ep["run"]), run_name=ep["run_name"], id=ep["id"], cls=ep["cls"], kind=ep["kind"],
                         victim=ep["victim"], attackers=",".join(att), n_attackers=len(att), start=ep["start"],
                         end=ep["end"], a=ep["a"], b=ep["b"], duration=ep["b"] - ep["a"], early=bool(ep["a"] < EARLY_S),
                         conns_param=np.nan if conns is None else float(conns),
                         conns_planned=np.nan if conns is None else float(conns) * len(att),
                         open_max_sum=float(sum(om)) if om else np.nan, open_max_n=len(om),
                         connections_sum=float(sum(cn)) if cn else np.nan))
    tab = pd.DataFrame(rows, columns=[c for c in EP_COLS if c != "windows"])
    tab["windows"] = np.bincount(idx[idx >= 0], minlength=len(tab)) if len(tab) else np.zeros(0, int)
    return idx, tab


def episode_mask(idx: np.ndarray, rows: Sequence[int]) -> np.ndarray:
    """Windows of the given episode rows."""
    return np.isin(idx, np.asarray(list(rows), dtype=np.int64)) & (idx >= 0)


def first_seconds_mask(te: np.ndarray, idx: np.ndarray, tab: pd.DataFrame, seconds: float = FIRST_S) -> np.ndarray:
    """Windows of an episode whose last tick lies in the first `seconds` of it: end in [start, start + seconds)."""
    out = np.zeros(len(idx), bool)
    inside = np.flatnonzero(idx >= 0)
    if len(inside):
        st = tab["start"].to_numpy()[idx[inside]]
        out[inside] = te[inside] < st + seconds
    return out


def guard_mask(df: pd.DataFrame, te: np.ndarray, tab: pd.DataFrame, guard_s: float,
               kinds: Optional[Sequence[str]] = None) -> np.ndarray:
    """Windows (any label) whose last tick lies in [end, end + guard_s) of an episode of the given kinds (None: any kind)
    of their own run. guard_s = 0 gives an empty mask."""
    out = np.zeros(len(df), bool)
    if guard_s <= 0 or not len(tab):
        return out
    run = df["run"].to_numpy()
    sel_tab = tab if kinds is None else tab[tab["kind"].isin(list(kinds))]
    for r, grp in sel_tab.groupby("run"):
        rows = np.flatnonzero(run == r)
        if not len(rows):
            continue
        t = te[rows]
        m = np.zeros(len(rows), bool)
        for end in grp["end"].to_numpy():
            m |= (t >= end) & (t < end + guard_s)
        out[rows] = m
    return out


def previous_window(df: pd.DataFrame, first_pos: np.ndarray) -> np.ndarray:
    """Position in df of the window just before each first window (id - 1, same run), -1 when there is none."""
    ids, run = df["id"].to_numpy(), df["run"].to_numpy()
    out = np.full(len(first_pos), -1, dtype=np.int64)
    for k, p in enumerate(first_pos):
        if p < 0:
            continue
        q = np.searchsorted(ids, ids[p] - 1)
        if q < len(ids) and ids[q] == ids[p] - 1 and run[q] == run[p]:
            out[k] = q
    return out


def episode_positions(idx: np.ndarray, n_eps: int) -> List[np.ndarray]:
    """Positions (sorted) of the windows of every episode row."""
    order = np.argsort(idx, kind="stable")
    srt = idx[order]
    out = []
    for e in range(n_eps):
        a, b = np.searchsorted(srt, e, "left"), np.searchsorted(srt, e, "right")
        out.append(np.sort(order[a:b]))
    return out


def episode_alarms(hit: np.ndarray, pos: List[np.ndarray], prev: np.ndarray) -> Dict[str, np.ndarray]:
    """Per episode (rows of pos): found (an alarm on one of its windows), delay_s (window number of the first alarm x
    0.1 s from its first window; NaN when not found), first (alarm on its first window), before (alarm on the window
    just before it; NaN when there is none). Episodes without windows: NaN everywhere."""
    n = len(pos)
    found, delay, first, before = (np.full(n, np.nan) for _ in range(4))
    for e, p in enumerate(pos):
        if len(p):
            h = hit[p]
            found[e] = float(h.any())
            delay[e] = float(np.argmax(h)) * TICK_S if h.any() else np.nan
            first[e] = float(h[0])
        if prev[e] >= 0:
            before[e] = float(hit[prev[e]])
    return dict(found=found, delay=delay, first=first, before=before)


# ----------------------------------------------------------------------------------------------------- statistics
def weighted_quantile(values: np.ndarray, w: np.ndarray, q: float) -> np.ndarray:
    """(B,) quantile of values (n,) under weights w (B, n) with the convention of measures.measures_from (stable sort,
    the first value whose cumulative weight reaches q of the total); NaN where the total weight is 0."""
    values = np.asarray(values, dtype=float)
    w = np.atleast_2d(np.asarray(w, dtype=float))
    if not len(values):
        return np.full(len(w), np.nan)
    order = np.argsort(values, kind="stable")
    vals = values[order]
    cw = np.cumsum(w[:, order], axis=1)
    tot = cw[:, -1:]
    k = np.argmax(cw >= q * np.maximum(tot, 1e-12), axis=1)
    return np.where(tot[:, 0] > 0, vals[k], np.nan)


def _midranks(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    """(B, n) mid-ranks of x (n,) in the sample where item i appears w[b, i] times."""
    uniq, g = np.unique(x, return_inverse=True)
    onehot = np.zeros((len(x), len(uniq)))
    onehot[np.arange(len(x)), g] = 1.0
    wg = w @ onehot                                   # (B, G) weight of each distinct value
    before = np.cumsum(wg, axis=1) - wg
    mid = before + (wg + 1.0) / 2.0
    return mid[:, g]


def spearman_weighted(x: np.ndarray, y: np.ndarray, w: Optional[np.ndarray] = None) -> np.ndarray:
    """Spearman rank correlation of the sample in which item i appears w[b, i] times (B, n); w None: once each.
    Equals scipy.stats.spearmanr of the expanded sample (mid-ranks for ties). NaN without spread."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    w = np.ones((1, len(x))) if w is None else np.atleast_2d(np.asarray(w, float))
    rx, ry = _midranks(x, w), _midranks(y, w)
    tot = w.sum(axis=1, keepdims=True)
    mx = (w * rx).sum(axis=1, keepdims=True) / np.maximum(tot, 1e-12)
    my = (w * ry).sum(axis=1, keepdims=True) / np.maximum(tot, 1e-12)
    cov = (w * (rx - mx) * (ry - my)).sum(axis=1)
    vx = (w * (rx - mx) ** 2).sum(axis=1)
    vy = (w * (ry - my) ** 2).sum(axis=1)
    den = np.sqrt(vx * vy)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 1e-12, cov / np.maximum(den, 1e-300), np.nan)


def pct(reps: np.ndarray) -> dict:
    reps = np.asarray(reps, float)
    if not np.isfinite(reps).any():
        return dict(lo=None, hi=None)
    return dict(lo=float(np.nanpercentile(reps, 2.5)), hi=float(np.nanpercentile(reps, 97.5)))


# ----------------------------------------------------------------------------------------------------- binned ROC
N_BINS = len(SCORE_BINS) - 1


def score_bins(score: np.ndarray) -> np.ndarray:
    """Bin of every score 1 - p_0 on the logit axis of measures.block_stats."""
    s = np.asarray(score, dtype=np.float64)
    u = np.log(np.clip(s, 1e-7, 1 - 1e-7)) - np.log(np.clip(1.0 - s, 1e-7, 1 - 1e-7))
    return np.clip(np.searchsorted(SCORE_BINS, u, side="right") - 1, 0, N_BINS - 1)


def run_hist(bins: np.ndarray, mask: np.ndarray, run_pos: np.ndarray, n_runs: int) -> np.ndarray:
    """(runs, bins) histogram of the masked windows by run (run_pos: column of the window's run)."""
    h = np.zeros((n_runs, N_BINS))
    np.add.at(h, (run_pos[mask], bins[mask]), 1.0)
    return h


def cum_from_top(h: np.ndarray) -> np.ndarray:
    """(R, bins) -> (R, bins + 1) share of windows above each bin edge from the top (measures._cum)."""
    h = np.atleast_2d(h)
    c = np.cumsum(h[:, ::-1], axis=1) / np.maximum(h.sum(axis=1, keepdims=True), 1e-12)
    return np.concatenate([np.zeros((len(h), 1)), c], axis=1)


def roc_areas(hn: np.ndarray, hp: np.ndarray, fs: Sequence[float] = (1.0, 0.01, 0.001)) -> Dict[float, np.ndarray]:
    """Area under the binned ROC up to FPR f, divided by f (measures._roc_measures; f = 1: the full AUC), for (R, bins)
    histograms of negatives and positives; (R,) per f, NaN where a side is empty."""
    hn, hp = np.atleast_2d(hn), np.atleast_2d(hp)
    fpr, tpr = cum_from_top(hn), cum_from_top(hp)
    empty = (hn.sum(axis=1) <= 0) | (hp.sum(axis=1) <= 0)
    out = {}
    for f in fs:
        x = np.minimum(fpr, f)
        area = ((x[:, 1:] - x[:, :-1]) * (tpr[:, 1:] + tpr[:, :-1]) / 2).sum(axis=1) / f
        out[f] = np.where(empty, np.nan, area)
    return out


# ----------------------------------------------------------------------------------------------------- loading
def as_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Prediction frame with the columns of the openings, sorted by window id (d2r_eval.frame)."""
    return pd.DataFrame({c: df[c].to_numpy() for c in PRED_COLS}).sort_values("id", kind="stable").reset_index(drop=True)


def rule_frame(ends: np.ndarray, ds: Light, score: np.ndarray, thr: float) -> pd.DataFrame:
    """A rule as a prediction frame (d2_bases.frame): p_0 = 1 - score, p_1 = score, decision score > thr."""
    df = window_frame(ds, ends)
    df["y_pred"] = np.where(score > thr, 1, NORMAL)
    df["p_0"] = 1.0 - score
    df["p_1"] = score
    for c in (2, 3, 4):
        df[f"p_{c}"] = 0.0
    return as_frame(df)


# groups without validation predictions on the development set of their study (the stock-server model was
# validated on stand_v2_fig3_1 of the main repository): left out of the dev stand-ins
DEV_EXCLUDE = {"article"}
DEV_SOURCE = {   # study -> (study of the frozen models, development data set, config of its split)
    "fresh": ("fresh", "data/d2dev_fig3_1", "configs/d2_series.yaml"),
    "d2u": ("fresh", "data/d2dev_fig3_1", "configs/d2_series.yaml"),
    "d2s": ("fresh", "data/d2dev_fig3_1", "configs/d2_series.yaml"),
    "flash": ("flash", "data/d2fdevu_fig3_1", "configs/d2_flash.yaml"),
    "random": ("random", "data/d2rdevu_fig3_1", "configs/d2_random.yaml"),
}


class Source:
    """Windows of one series for a script: the saved fresh predictions (main mode, --selfcheck) or the dev stand-in
    (validation predictions of the same frozen models on their development set, rules computed on those windows)."""

    def __init__(self, study: str, dev: bool = False):
        self.study, self.dev = study, dev
        if dev:
            self.model_study, ds, self.config = DEV_SOURCE[study]
            self.ds_dir = C.absp(ds)
        else:
            self.model_study, self.config = study, None
            self.ds_dir = C.dataset_dir(study)
        self._cache: Dict[str, Tuple[List[pd.DataFrame], List[dict]]] = {}
        self._light: Optional[Light] = None

    def verify(self) -> None:
        C.verify_frozen(self.model_study)
        if not self.dev:
            C.verify_frozen(self.study)

    def light(self) -> Light:
        if self._light is None:
            self._light = load_light(self.ds_dir)
        return self._light

    def group(self, g: str) -> Tuple[List[pd.DataFrame], List[dict]]:
        if g in self._cache:
            return self._cache[g]
        if not self.dev and g in C.ENSEMBLES:
            src = C.ENSEMBLES[g]          # d2p_common.ensemble on the frames of the seeds already loaded here
            e, t = C.ensemble(self.study, g, dfs=self.group(src)[0], vals=C.load_val(self.study, src))
            out = ([e], [t])
        elif not self.dev:
            out = C.load_group(self.study, g)
        elif g in C.ENSEMBLES:
            src = C.ENSEMBLES[g]
            vals = C.load_val(self.model_study, src)
            e, t = C.ensemble(self.model_study, g, dfs=[as_frame(v) for v in vals], vals=vals)
            out = ([e], [t])
        elif g in C.BASES or g in C.RULES_R:
            out = self._dev_rule(g)
        else:
            vals = C.load_val(self.model_study, g)
            out = ([as_frame(v) for v in vals], C.thresholds(self.model_study, g))
        self._cache[g] = out
        return out

    def _dev_rule(self, g: str):
        import d2_bases
        import d2r_bases
        ref = self.reference_ids()
        ds = self.light()
        fn = {"rule_s": d2_bases.rule_s, "rule_refl": d2_bases.rule_refl, "rule_s_val": d2r_bases.rule_s_val}[g]
        study_thr = "random" if g in C.RULES_R else self.model_study
        thr = C.rule_thresholds(study_thr, g)
        return [rule_frame(ref, ds, np.asarray(fn(ds, ref), dtype=np.float64), thr[0.01])], [thr]

    def reference_ids(self) -> np.ndarray:
        if not self.dev:
            return self.group(C.STUDIES[self.study].ref)[0][0]["id"].to_numpy()
        ref = {"fresh": "dtcatgard_S", "flash": "dtcatgard_Sf", "random": "dtcatgard_Sr"}[self.model_study]
        return as_frame(C.load_val(self.model_study, ref)[0])["id"].to_numpy()


def write(item, obj: dict, md: str, name: str, mode: str, out_dir=None, n_boot: Optional[int] = None,
          allowed: Optional[Sequence[str]] = None) -> Path:
    """d2p_common.write_summary into results/article_d2/posthoc/pNN/, or into out_dir (tests, development runs): the
    module's output root is replaced for the call only. n_boot: the replicates actually used (meta.n_boot); allowed: the
    tags of the main mode of the item (meta.code_tag; by default d2p_common.CODE_TAGS)."""
    extra = None if n_boot is None else dict(n_boot=int(n_boot))
    if out_dir is None:
        return C.write_summary(item, obj, md, name=name, mode=mode, extra_meta=extra, allowed=allowed)
    old = C.POSTHOC
    try:
        C.POSTHOC = Path(out_dir)
        return C.write_summary(item, obj, md, name=name, mode=mode, extra_meta=extra, allowed=allowed)
    finally:
        C.POSTHOC = old


def align(loaded: Dict[str, Tuple[List[pd.DataFrame], List[dict]]], dev: bool):
    """Main mode: every group holds the same windows (d2p_common.check_same_windows). Dev stand-ins: the validation parts
    of some models differ (lowo_* leave windows of their held-out kinds out of validation), so the frames are cut to
    the windows common to all groups."""
    if not dev:
        C.check_same_windows({g: v[0] for g, v in loaded.items()})
        return loaded
    common = None
    for dfs, _ in loaded.values():
        for df in dfs:
            ids = df["id"].to_numpy()
            common = ids if common is None else np.intersect1d(common, ids)
    if common is None or not len(common):
        raise C.InputMismatch("dev stand-ins: no window common to all groups")
    out = {}
    for g, (dfs, thrs) in loaded.items():
        out[g] = ([df[np.isin(df["id"].to_numpy(), common)].reset_index(drop=True) for df in dfs], thrs)
    C.check_same_windows({g: v[0] for g, v in out.items()})
    return out


def require_mode(a, allowed: Optional[Sequence[str]] = None) -> str:
    """'selfcheck', 'dev' or 'main'; the main mode checks the tag (d2p_common.require_tag; allowed: the tags of the item,
    by default CODE_TAGS)."""
    if a.selfcheck and a.dev:
        raise SystemExit("--selfcheck and --dev exclude each other")
    if a.selfcheck:
        return "selfcheck"
    if allowed is None:
        C.require_tag(a.dev)
    else:
        C.require_tag(a.dev, allowed)
    return "dev" if a.dev else "main"


def check_md(res: dict) -> str:
    c = C.Check(res["check"])
    c.rows, c.failed = res["rows"], res["failed"]
    return c.md()


def raise_if_failed(res: dict) -> None:
    """InputMismatch when a self-check result (Check.result()) holds a published number that was not reproduced."""
    c = C.Check(res["check"])
    c.rows, c.failed = res["rows"], res["failed"]
    c.raise_if_failed()


def main_flow(item, a, selfcheck_fn, compute_fn, report_fn, allowed: Optional[Sequence[str]] = None) -> int:
    """The modes of every script of this part (plan, sections 1 and 6):
      --selfcheck  sha256 of the inputs and the published numbers reproduced; nothing new. The selfcheck.json of an
                   earlier run is removed first; the result is written in any outcome (an exception: its text), then a
                   mismatch stops the script (InputMismatch);
      --dev        the new measures on development data (dev stand-ins), no tag check, any --boot;
      main         only at a tag of CODE_TAGS (or of allowed, the tags of an item outside wave 1) with the code, the
                   configurations and the tracked references clean (d2p_common.require_tag) and 10 000 replicates; the
                   self-check runs first and stops the script on any mismatch, then the new measures; its result goes
                   into the summary.
    selfcheck_fn() -> Check.result() (it does not raise on a mismatch); compute_fn(mode, n_boot) -> dict;
    report_fn(obj, mode) -> markdown."""
    mode = require_mode(a, allowed)
    out_dir = getattr(a, "out_dir", None)
    if mode == "selfcheck":
        C.drop_summary(item, "selfcheck", out_dir)
        try:
            res = selfcheck_fn()
        except Exception as exc:
            err = dict(check=str(item), compared=None, failed=None, error=f"{type(exc).__name__}: {exc}")
            write(item, dict(selfcheck=err), f"## Сверка: {item}\n\nОстановлена исключением: `{err['error']}`\n",
                  "selfcheck", mode, out_dir)
            raise
        write(item, dict(selfcheck=res), check_md(res), "selfcheck", mode, out_dir)
        print(f"selfcheck: {res['compared']} compared, {res['failed']} failed")
        raise_if_failed(res)
        return 0
    check = None
    if mode == "main":
        if a.boot != C.N_BOOT:
            raise SystemExit(f"main mode: {C.N_BOOT} bootstrap replicates (plan, section 2), not {a.boot}")
        check = selfcheck_fn()
        raise_if_failed(check)               # plan, section 1: a mismatch stops the script before the new measures
    out = compute_fn(mode, a.boot)
    md = report_fn(out, mode) + ("" if check is None else "\n" + check_md(check))
    if check is not None:                    # after report_fn: the result it sees holds the computed measures only
        out["selfcheck"] = check
    write(item, out, md, "summary" if mode == "main" else "dev_summary", mode, out_dir, a.boot, allowed)
    print(md[:6000])
    return 0


def kinds_present(df: pd.DataFrame) -> List[str]:
    """Attack kinds with windows in df, in the order of schema.VARIANTS."""
    v = np.unique(df["variant"].to_numpy()[df["y_true"].to_numpy() != NORMAL])
    return [VARIANTS[int(k)] for k in sorted(v) if int(k) > 0]
