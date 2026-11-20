"""Helpers of the post hoc items of wave 1, part C (docs/article_d2/protocol_posthoc.md of the main repository, declared
13.11.2026 before any code): [P] 10, 11, 17, 18 and the time features of [P] 4. What scripts/d2p_common.py (part A)
does not give is kept here; d2p_common is imported, never changed.

  * the recorded series of article D2 and their data sets: the data set of a series and its sha256 against the freeze
    manifest that holds it (d2fdev and d2rdev are the parts of the union sets d2fdevu and d2rdevu, the hashed ones);
    the fresh series are refused in --dev mode;
  * loaders of the tick arrays of a series (only the needed members of ticks.npz, the runs of the series in the order
    of meta run_dirs); the scenario logs of the runs (sha256 against the scenario list of the random freeze where it
    has a line, else recorded as read);
  * AUC of two pooled samples with run multiplicities (bootstrap over the runs, exact: per pair of runs the count of
    pairs a > b plus half the ties, then a weighted sum per replicate);
  * Spearman's rank correlation of a pooled sample with run multiplicities (exact: weighted midranks of the replicated
    sample, then the weighted Pearson correlation of the ranks).

Run without DTCG_SERVICE and DTCG_DROP_FEATURES (d2p_common refuses them).
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

import d2p_common as C
from dt_catgard.data.build import make_topology
from dt_catgard.schema import EDGE_FEATURE_NAMES, NODE_FEATURE_NAMES, SERVICE_FEATURE_NAMES, Role

FREEZE = {"main": "results/article_d2/freeze/manifest.json",
          "unseen": "results/article_d2/unseen/freeze/manifest.json",
          "flash": "results/article_d2/flash/freeze/manifest.json",
          "random": "results/article_d2/random/freeze/manifest.json"}
# series -> (freeze manifest, key of its data set there, series directory of its runs inside a union data set or None)
SERIES = {"d2dev": ("main", "d2dev", None), "d2fresh": ("main", "d2fresh", None),
          "d2u": ("unseen", "d2u", None), "d2s": ("unseen", "d2s", None),
          "d2fdev": ("flash", "d2fdevu", "d2fdev"), "d2ffresh": ("flash", "d2ffresh", None),
          "d2rdev": ("random", "d2rdevu", "d2rdev"), "d2rfresh": ("random", "d2rfresh", None)}
ALL_SERIES = ("d2dev", "d2fresh", "d2u", "d2s", "d2fdev", "d2ffresh", "d2rdev", "d2rfresh")
FRESH_SERIES = ("d2fresh", "d2u", "d2s", "d2ffresh", "d2rfresh")
DEV_SERIES = ("d2dev", "d2fdev", "d2rdev")
TICK_S = C.TICK_S
DENSE_LIMIT = 30_000_000          # cells of the dense histogram of pair_counts before it switches to per-run search


def guard(series: str, dev: bool) -> None:
    """--dev runs on development data only: a fresh series is refused before anything of it is read."""
    if series not in SERIES:
        raise ValueError(f"unknown series {series}")
    if dev and series in FRESH_SERIES:
        raise SystemExit(f"--dev: the fresh series {series} is not read before the tag {C.CODE_TAG}")


# ----------------------------------------------------------------------------------------------------- data sets
@lru_cache(maxsize=None)
def _manifest(name: str) -> dict:
    p = C.absp(FREEZE[name])
    C.record_input(p)
    return json.loads(p.read_text())


def verify_dataset(series: str, files: Sequence[str] = ("ticks.npz", "meta.json")) -> Path:
    """sha256 of the data set files of a series against the freeze manifest that holds the data set."""
    man, key, _part = SERIES[series]
    d = _manifest(man)["datasets"][key]
    ddir = C.absp(d["dir"])
    for f in files:
        want = d["files"][f]
        got = C.sha256(ddir / f)
        if got != want:
            raise C.InputMismatch(f"{C.rel(ddir / f)}: sha256 {got} differs from {FREEZE[man]} ({want})")
        C.record_input(ddir / f, got)
    return ddir


def series_run_dirs(series: str, dev: bool) -> List[Path]:
    """Run directories of a series (meta run_dirs of its data set; of a union set only the runs of the series' part)."""
    guard(series, dev)
    ddir = verify_dataset(series, ("meta.json",))
    part = SERIES[series][2]
    meta = json.loads((ddir / "meta.json").read_text())
    return [Path(rd) for rd in meta["run_dirs"] if part is None or Path(rd).parent.name == part]


def load_series(series: str, keys: Sequence[str], dev: bool) -> Tuple[Dict[str, np.ndarray], List[Tuple[int, Path]], dict]:
    """(arrays of the series' ticks: the requested members of ticks.npz plus run_id and tick, restricted to the runs of
    the series; [(run id, run directory)] in the order of meta run_dirs; meta). sha256 of ticks.npz and meta.json
    checked first. The node columns are the 16 of table 2.2 (data sets keep channel S apart, in service_x)."""
    guard(series, dev)
    ddir = verify_dataset(series)
    meta = json.loads((ddir / "meta.json").read_text())
    if list(meta["node_features"]) != list(NODE_FEATURE_NAMES) or list(meta["edge_features"]) != list(EDGE_FEATURE_NAMES):
        raise C.InputMismatch(f"{C.rel(ddir)}: feature layout differs from the schema")
    if "service_x" in keys and list(meta.get("service_features", [])) != list(SERVICE_FEATURE_NAMES):
        raise C.InputMismatch(f"{C.rel(ddir)}: service features differ from the schema")
    z = np.load(ddir / "ticks.npz")
    run_id = z["run_id"]
    order = list(dict.fromkeys(run_id.tolist()))           # run ids in the order of meta run_dirs (d2r_common.run_order)
    rdirs = meta["run_dirs"]
    if len(order) != len(rdirs):
        raise C.InputMismatch(f"{C.rel(ddir)}: {len(order)} run ids for {len(rdirs)} run_dirs")
    part = SERIES[series][2]
    keep = [k for k, rd in enumerate(rdirs) if part is None or Path(rd).parent.name == part]
    runs = [(int(order[k]), Path(rdirs[k])) for k in keep]
    rows = np.isin(run_id, [r for r, _ in runs]) if part is not None else None
    out = {}
    for k in tuple(keys) + ("run_id", "tick"):
        if k in out:
            continue
        a = z[k]
        out[k] = a if (k == "edge_index" or rows is None) else a[rows]
    return out, runs, meta


def run_index(run_id: np.ndarray, runs: List[Tuple[int, Path]]) -> np.ndarray:
    """Position of every tick's run in the list runs (0 ... R - 1)."""
    lut = np.full(int(max(int(np.max(run_id)), max(r for r, _ in runs))) + 1, -1, dtype=np.int64)
    for i, (r, _d) in enumerate(runs):
        lut[r] = i
    ri = lut[run_id]
    if (ri < 0).any():
        raise ValueError("ticks of a run outside the series")
    return ri


def roles(meta: dict) -> List[str]:
    """Role of every node (controller, switch, host) from the topology of the data set; node names checked."""
    topo = make_topology(meta["topology"])
    if list(topo.node_names) != list(meta["node_names"]):
        raise C.InputMismatch("node names of the data set differ from its topology")
    return [r.value if isinstance(r, Role) else str(r) for r in topo.roles]


def verify_scenarios(run_dirs: Sequence[Path]) -> Dict[str, int]:
    """sha256 of the scenario logs only (nothing parsed): against the scenario list of the random freeze where it has
    a line; counts of checked and of only recorded files."""
    listed = _manifest("random")["scenario_sha256"]
    n = dict(checked=0, recorded=0)
    for rd in run_dirs:
        p = Path(rd) / "scenario.jsonl"
        h = C.sha256(p)
        want = listed.get(str(rd))
        if want is not None and want != h:
            raise C.InputMismatch(f"{p}: sha256 {h} differs from {FREEZE['random']} ({want})")
        C.record_input(p, h)
        n["checked" if want is not None else "recorded"] += 1
    return n


def scenarios(runs: Sequence[Tuple[int, Path]]) -> Dict[int, tuple]:
    """{run id: (t0, episodes, crowds)} by d2p_common.episodes; scenario.jsonl checked against the scenario list of the
    random freeze (d2dev, d2rdev and d2rfresh runs have a line there), else only recorded as read."""
    listed = _manifest("random")["scenario_sha256"]
    out = {}
    for rid, rd in runs:
        p = Path(rd) / "scenario.jsonl"
        h = C.sha256(p)
        want = listed.get(str(rd))
        if want is not None and want != h:
            raise C.InputMismatch(f"{p}: sha256 {h} differs from {FREEZE['random']} ({want})")
        out[rid] = C.episodes(rd)
    return out


def tick_end_abs(tick: np.ndarray, t0: float) -> np.ndarray:
    """Absolute end time of ticks of one run: t0 + (tick + 1) * 0.1 s (as the labels and the flash masks)."""
    return t0 + (np.asarray(tick, dtype=np.float64) + 1.0) * TICK_S


# ----------------------------------------------------------------------------------------------------- AUC
def pair_counts(xa, ra, n_ra: int, xb, rb, n_rb: int, dense_limit: int = DENSE_LIMIT) -> np.ndarray:
    """U[r, s] = sum over the values a of run r (side A) and b of run s (side B) of 1(a > b) + 1/2 1(a == b).

    Exact in float64 (counts and halves below 2**53). Dense histograms over the unique values when they fit, otherwise a
    sorted search per run of side B."""
    xa = np.asarray(xa, dtype=np.float64)
    xb = np.asarray(xb, dtype=np.float64)
    ra = np.asarray(ra, dtype=np.int64)
    rb = np.asarray(rb, dtype=np.int64)
    U = np.zeros((n_ra, n_rb))
    if not len(xa) or not len(xb):
        return U
    u, inv = np.unique(np.concatenate([xa, xb]), return_inverse=True)
    K = len(u)
    ia, ib = inv[:len(xa)], inv[len(xa):]
    if n_rb * K <= dense_limit and n_ra * K <= dense_limit:
        Hb = np.bincount(rb * K + ib, minlength=n_rb * K).reshape(n_rb, K).astype(np.float64)
        Mb = np.cumsum(Hb, axis=1) - 0.5 * Hb          # strictly below plus half the ties, per unique value
        Ha = np.bincount(ra * K + ia, minlength=n_ra * K).reshape(n_ra, K).astype(np.float64)
        return Ha @ Mb.T
    for s in range(n_rb):
        bs = np.sort(xb[rb == s])
        if not len(bs):
            continue
        lo = np.searchsorted(bs, xa, side="left")
        hi = np.searchsorted(bs, xa, side="right")
        U[:, s] = np.bincount(ra, weights=lo + 0.5 * (hi - lo), minlength=n_ra)
    return U


def auc_weighted(U: np.ndarray, na: np.ndarray, nb: np.ndarray, ca: Optional[np.ndarray] = None,
                 cb: Optional[np.ndarray] = None) -> np.ndarray:
    """AUC (probability that a value of side A exceeds one of side B, ties one half) of the pooled sample in which run r
    of side A appears ca[r] times and run s of side B cb[s] times. ca, cb: (R,) or (B, R); None = once. Returns (B,)."""
    ca = np.ones((1, U.shape[0])) if ca is None else np.atleast_2d(np.asarray(ca, dtype=np.float64))
    cb = np.ones((1, U.shape[1])) if cb is None else np.atleast_2d(np.asarray(cb, dtype=np.float64))
    num = ((ca @ U) * cb).sum(axis=1)
    den = (ca @ np.asarray(na, dtype=np.float64)) * (cb @ np.asarray(nb, dtype=np.float64))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def interval(point, reps: np.ndarray) -> dict:
    """Point and the two-sided 95 % percentile interval of the replicates (NaN replicates ignored)."""
    reps = np.asarray(reps, dtype=np.float64)
    ok = np.isfinite(reps)
    if point is None or not np.isfinite(point) or not ok.any():
        return dict(value=None if point is None or not np.isfinite(point) else float(point), lo=None, hi=None,
                    replicates_finite=int(ok.sum()))
    return dict(value=float(point), lo=float(np.percentile(reps[ok], 2.5)), hi=float(np.percentile(reps[ok], 97.5)),
                replicates_finite=int(ok.sum()))


# ----------------------------------------------------------------------------------------------------- Spearman
class Spearman:
    """Spearman's rho of (x, y) pooled over runs, for any run multiplicities (bootstrap over the runs, exact).

    The items are held in the order of x: the weights come from the small array of run multiplicities, the tie groups of
    x are contiguous (sums by reduceat), those of y are codes into the sorted unique y (sums by bincount); y should be
    the variable with fewer distinct values (the time in ticks)."""

    def __init__(self, x: np.ndarray, y: np.ndarray, ri: np.ndarray):
        x, y = np.asarray(x), np.asarray(y)
        order = np.argsort(x, kind="stable")
        xs = x[order]
        new = np.ones(len(xs), dtype=bool)
        new[1:] = xs[1:] != xs[:-1]
        self.sx = np.flatnonzero(new)
        self.gx = np.cumsum(new) - 1                         # tie group of x, nondecreasing in this order
        uy, code = np.unique(y, return_inverse=True)
        self.ky = len(uy)
        self.gy = code.reshape(-1)[order]                   # rank group of y of every item in the order of x
        self.ri = np.asarray(ri, dtype=np.int64)[order]

    @staticmethod
    def _mid(gs: np.ndarray) -> np.ndarray:
        return np.cumsum(gs) - gs + (gs + 1.0) / 2.0

    def value(self, c: Optional[np.ndarray] = None) -> float:
        """Pearson correlation of the midranks in the replicated sample (n = sum of the weights). The mean midrank of
        both variables is (n + 1) / 2; the sums of squares come from the tie groups, the cross sum in one pass."""
        if not len(self.ri):
            return float("nan")
        w = np.ones(len(self.ri)) if c is None else np.asarray(c, dtype=np.float64)[self.ri]
        gsx = np.add.reduceat(w, self.sx)
        gsy = np.bincount(self.gy, weights=w, minlength=self.ky)
        n = gsx.sum()
        if n <= 0:
            return float("nan")
        m = (n + 1.0) / 2.0
        dx, dy = self._mid(gsx) - m, self._mid(gsy) - m          # centred midrank of every tie group
        vx, vy = float((gsx * dx * dx).sum()), float((gsy * dy * dy).sum())
        if vx <= 0 or vy <= 0:
            return float("nan")
        return float(np.einsum("i,i,i->", w, dx[self.gx], dy[self.gy]) / np.sqrt(vx * vy))

    def replicates(self, W: np.ndarray) -> np.ndarray:
        """W (B, R) run multiplicities -> (B,) rho of each replicate."""
        return np.array([self.value(W[b]) for b in range(len(W))])
