"""[P] 4, the part on the features that track the time of the run (docs/article_d2/protocol_posthoc.md of the main
repository, declared 13.11.2026 before any code), without models.

Features: node:rule_age, node:mem_util, edge:flow_duration, edge:packets_per_flow, edge:bytes_per_flow (the five of the
ablation without time features, d2r_common.DROP). Ticks: the normal ticks (label Normal) of every run of a series. Value
of a tick: the median over the nodes or edges that have the feature in that tick (mask set); a tick without any is left
out. Time from the start of the run: the tick index (tick k covers [0.1 k, 0.1 (k + 1)) s from run_start); minute m holds
the ticks 600 m ... 600 m + 599. Per minute: the median of the tick values of that minute over all runs of the series
(with the number of ticks and of runs). Spearman's rank correlation of the tick value with the time over all normal ticks
of the series; two-sided 95 % percentile interval of the bootstrap over the runs (exact for the replicated sample),
10 000 replicates, generator default_rng(20261113 + 100 * 4) (item 4 of the plan), one run draw per series in the order
of SERIES (the five features share it).
Series: all recorded series of D2 (d2dev, d2fresh, d2u, d2s, d2fdev, d2ffresh, d2rdev, d2rfresh; d2fdev and d2rdev as the
parts of the hashed union sets).

Main mode: only on the tagged code (d2p_common.require_tag) with 10 000 replicates; the self-check runs first and stops
the script on a mismatch before any series is read or anything written (plan, section 1). --dev: d2dev, d2fdev, d2rdev
only (the self-check first as well). --selfcheck: the correlations of the diagnosis of 08.11
(results/article_d2/flash/diag/build.json, Pearson of the mean over the nodes or edges with the time on the normal ticks
of d2fdev, scripts/d2f_diag_time.py) reproduced on the d2fdev part of d2fdevu.

    PYTHONPATH=src python scripts/d2p_04t_time_features.py [--dev | --selfcheck] [--workers 24]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402
import d2p_runboot as R  # noqa: E402
from dt_catgard.schema import EDGE_FEATURE_NAMES, NODE_FEATURE_NAMES, NORMAL  # noqa: E402

ITEM = "04t"
FEATURES = (("node", "rule_age"), ("node", "mem_util"), ("edge", "flow_duration"), ("edge", "packets_per_flow"),
            ("edge", "bytes_per_flow"))
TICKS_PER_MINUTE = 600
CHUNK = 250                       # replicates per process-pool task
DIAG = C.ROOT / "results" / "article_d2" / "flash" / "diag" / "build.json"
KEYS = ("node_x", "node_mask", "edge_x", "edge_mask", "labels")
_WORK: dict = {}                  # per series, filled before the pool forks: feature -> Spearman


def tick_values(arr: dict, kind: str, name: str):
    """(value of every tick: median over the nodes or edges with the feature, ticks that have one)."""
    j = (NODE_FEATURE_NAMES if kind == "node" else EDGE_FEATURE_NAMES).index(name)
    x, m = arr[f"{kind}_x"][:, :, j], arr[f"{kind}_mask"][:, :, j]
    ok = m.any(axis=1)
    v = np.full(len(x), np.nan)
    if ok.any():
        v[ok] = np.nanmedian(np.where(m[ok], x[ok].astype(np.float64), np.nan), axis=1)
    return v, ok


def per_minute(v: np.ndarray, tick: np.ndarray, ri: np.ndarray) -> list:
    df = pd.DataFrame(dict(m=tick // TICKS_PER_MINUTE, v=v, r=ri))
    g = df.groupby("m", sort=True).agg(median=("v", "median"), ticks=("v", "size"), runs=("r", "nunique"))
    return [dict(minute=int(m), median=float(row["median"]), ticks=int(row["ticks"]), runs=int(row["runs"]))
            for m, row in g.iterrows()]


def _chunk(args):
    feat, W = args
    return _WORK[feat].replicates(W)


def series_result(series: str, dev: bool, gen: np.random.Generator, n_boot: int, workers: int) -> dict:
    arr, runs, _meta = R.load_series(series, KEYS, dev)
    ri_all = R.run_index(arr["run_id"], runs)
    normal = arr["labels"] == NORMAL
    W = C.run_weights(gen.integers(0, len(runs), (n_boot, len(runs))), len(runs))
    out = dict(runs=len(runs), normal_ticks=int(normal.sum()), features={})
    _WORK.clear()
    prep = {}
    for kind, name in FEATURES:
        v, ok = tick_values(arr, kind, name)
        sel = normal & ok
        x, t, ri = v[sel], arr["tick"][sel].astype(np.int64), ri_all[sel]
        sp = R.Spearman(x, t, ri)
        _WORK[f"{kind}:{name}"] = sp
        prep[f"{kind}:{name}"] = (x, t, ri, sp)
    del arr
    chunks = [(f, W[b:b + CHUNK]) for f in prep for b in range(0, n_boot, CHUNK)]
    if workers <= 1:
        reps = [_chunk(c) for c in chunks]
    else:
        with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("fork")) as ex:
            reps = list(ex.map(_chunk, chunks))
    by = {f: np.concatenate([r for (ff, _w), r in zip(chunks, reps) if ff == f]) for f in prep}
    for f, (x, t, ri, sp) in prep.items():
        out["features"][f] = dict(ticks=int(len(x)), runs_with_values=int(len(np.unique(ri))),
                                  spearman=R.interval(sp.value(), by[f]), minutes=per_minute(x, t, ri))
    _WORK.clear()
    return out


def selfcheck(dev_series: str = "d2fdev") -> C.Check:
    """Pearson of the mean over the nodes or edges with tick * 0.1 on the normal ticks of d2fdev, as
    scripts/d2f_diag_time.py build computed it (build.json -> time_corr)."""
    chk = C.Check("корреляции разбора 08.11 (results/article_d2/flash/diag/build.json)")
    pub = json.loads(DIAG.read_text())["time_corr"]
    C.record_input(DIAG)
    arr, _runs, _meta = R.load_series(dev_series, KEYS, True)
    t = arr["tick"].astype(np.float64) * 0.1
    normal = arr["labels"] == 0
    for kind, name in FEATURES:
        names = NODE_FEATURE_NAMES if kind == "node" else EDGE_FEATURE_NAMES
        j = names.index(name)
        xs, ms = arr[f"{kind}_x"], arr[f"{kind}_mask"]
        m = ms[:, :, j]
        num = np.where(m, xs[:, :, j], 0.0).sum(axis=1)
        den = m.sum(axis=1)
        ok = normal & (den > 0)
        v = num[ok] / den[ok]
        chk.close(f"{kind}.{name}", float(np.corrcoef(v, t[ok])[0, 1]), pub[f"{kind}.{name}"], 1e-9)
    return chk


def report_md(res: dict) -> str:
    feats = [f"{k}:{n}" for k, n in FEATURES]
    ser = list(res["series"])
    L = ["# [П] 4. Признаки времени на нормальных тактах против времени от начала прогона", "",
         "Значение такта — медиана по узлам или рёбрам, у которых признак есть. Спирмен — по всем нормальным тактам серии, "
         f"интервал — бутстреп по прогонам, {res['n_boot']} повторов.", "",
         "## Ранговая корреляция Спирмена со временем", "", "| Серия | Прогонов | " + " | ".join(feats) + " |",
         "|---|---|" + "---|" * len(feats)]
    for s in ser:
        d = res["series"][s]
        cells = []
        for f in feats:
            sp = d["features"][f]["spearman"]
            cells.append("—" if sp["value"] is None else f"{sp['value']:.3f} [{sp['lo']:.3f}; {sp['hi']:.3f}]")
        L.append(f"| {s} | {d['runs']} | " + " | ".join(cells) + " |")
    for f in feats:
        mins = sorted({m["minute"] for s in ser for m in res["series"][s]["features"][f]["minutes"]})
        L += ["", f"## {f}: медиана значений тактов по минутам прогона (все прогоны серии)", "",
              "| Минута | " + " | ".join(ser) + " |", "|---|" + "---|" * len(ser)]
        look = {s: {m["minute"]: m for m in res["series"][s]["features"][f]["minutes"]} for s in ser}
        for mm in mins:
            L.append(f"| {mm} | " + " | ".join(f"{look[s][mm]['median']:.4g}" if mm in look[s] else "—" for s in ser) + " |")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 1) - 8))
    a = ap.parse_args()
    if a.selfcheck:
        chk = selfcheck()
        print(chk.md())
        chk.raise_if_failed()
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    chk = selfcheck()                 # plan, section 1: the published numbers first; a mismatch stops before the count
    chk.raise_if_failed()
    series = R.DEV_SERIES if a.dev else R.ALL_SERIES
    gen = C.rng(ITEM)
    res = dict(n_boot=a.boot, ticks_per_minute=TICKS_PER_MINUTE, features=[f"{k}:{n}" for k, n in FEATURES], series={})
    for s in series:
        res["series"][s] = series_result(s, a.dev, gen, a.boot, a.workers)
        print(f"{C.now()} {s}: done", flush=True)
    res["selfcheck"] = chk.result()
    C.write_summary(ITEM, res, report_md(res), name="dev_summary" if a.dev else "summary",
                    mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report_md(res)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
