"""Diagnosis after the result of the D2 flash series (08.11.2026, «разбор после итога», development data only): is the
switch feature rule_age (mean age of the installed rules, which grows with the time of the run) the cue by which the
models trained with flash crowds kept the flash crowds of the training plan quiet? In d2fdev every flash crowd sits at
1410-1590 s, after every attack; the opened fresh series put them anywhere and drew alarms on 61 % of their windows.

Data: the three validation runs of d2fdev with flash crowds (r1902, r1908, r1912), never the opened series.
Variants of these runs:
  orig   unchanged;
  shift  from 1320 s on (after the last attack episode, before the windows of the flash crowds) rule_age of every
         switch is lowered by the difference between its median in the quiet normal stretch before the first flash
         crowd (1350-1410 s) and its median in the quiet normal stretches of the first 390 s, clipped at 0: the
         dynamics of the flash crowds stay, only the level of a late run is replaced by that of an early run;
  shift_all  the same for every feature that tracks the time of the run (rule_age, controller mem_util; edge
         flow_duration, packets_per_flow, bytes_per_flow).
Models: the frozen models of the flash series (dtcatgard_Sf, dtcatgard_noSf, 10 seeds each, manifest 427c47d) and the
frozen models of the D2 series (dtcatgard_S, dtcatgard_noS, trained without flash crowds, bf28dd3). Thresholds: each
model's FPR-1 % and 0.1 % thresholds on its own validation predictions, as in the evaluation.
Also: the correlation of every node and edge feature with the time of the run on the normal ticks of d2fdev.

    PYTHONPATH=src python scripts/d2f_diag_time.py build
    DTCG_SERVICE=1 PYTHONPATH=src python scripts/d2f_diag_time.py apply --variant S --device cuda
    PYTHONPATH=src python scripts/d2f_diag_time.py apply --variant noS --device cuda
    PYTHONPATH=src python scripts/d2f_diag_time.py report
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
from dt_catgard.article.apply import apply_model  # noqa: E402
from dt_catgard.article.fresh_eval import as_recorded  # noqa: E402
from dt_catgard.article.measures import val_thresholds  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.schema import EDGE_FEATURE_NAMES, NODE_FEATURE_NAMES, SERVICE_ON  # noqa: E402

SRC = TREE / "data" / "d2fdev_fig3_1"
OUT = TREE / "results" / "article_d2" / "flash" / "diag"
DATA = {v: TREE / "data" / f"d2fdiag_{v}_fig3_1" for v in ("orig", "shift", "shift_all")}
# features whose mean over the nodes or edges correlates with the time of the run on the normal ticks of d2fdev with
# |r| > 0.4 (build.json of the first build): shifted together in the variant shift_all
TIME_NODE, TIME_EDGE = ("rule_age", "mem_util"), ("flow_duration", "packets_per_flow", "bytes_per_flow")
VAL_RUNS = ("r1902", "r1908", "r1912")
SHIFT_FROM_S, LATE_QUIET, EARLY_END_S = 1320.0, (1350.0, 1410.0), 390.0
FLASH_MANIFEST = "results/article_d2/flash/freeze/manifest.json"
GROUPS = {"dtcatgard_Sf": "new", "dtcatgard_noSf": "new", "dtcatgard_S": "ref", "dtcatgard_noS": "ref"}
TICK = 0.1


def events(run_dir: Path):
    ev = sorted((json.loads(x) for x in open(run_dir / "scenario.jsonl", encoding="utf-8") if x.strip()),
                key=lambda e: e["t"])
    t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
    flash, start = [], None
    for e in ev:
        if e["event"] == "flash_start":
            start = float(e["t"])
        elif e["event"] == "flash_end" and start is not None:
            flash.append((start, float(e["t"])))
            start = None
    return t0, flash


def build() -> int:
    if SERVICE_ON:
        raise SystemExit("build without DTCG_SERVICE")
    ds = TickDataset.load(str(SRC))
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    dirs = [Path(d) for d in ds.meta["run_dirs"]]
    keep = [k for k, d in enumerate(dirs) if d.name in VAL_RUNS]
    sel = np.isin(ds.run_id, [run_ids[k] for k in keep])
    ra = NODE_FEATURE_NAMES.index("rule_age")
    base = dict(node_x=ds.node_x[sel].copy(), node_mask=ds.node_mask[sel], edge_x=ds.edge_x[sel],
                edge_mask=ds.edge_mask[sel], freshness=ds.freshness[sel], labels=ds.labels[sel],
                run_id=ds.run_id[sel], tick=ds.tick[sel], edge_index=ds.edge_index,
                variant=None if ds.variant is None else ds.variant[sel],
                service_x=None if ds.service_x is None else ds.service_x[sel],
                service_mask=None if ds.service_mask is None else ds.service_mask[sel])
    meta = dict(ds.meta, run_dirs=[str(dirs[k]) for k in keep], diag="d2f_diag_time.py")
    log = {}

    def shift(arr, mask, cols, tag, variant):
        for k in keep:
            r = base["run_id"] == run_ids[k]
            t = base["tick"][r].astype(np.float64) * TICK
            normal = base["labels"][r] == 0
            late = normal & (t >= LATE_QUIET[0]) & (t < LATE_QUIET[1])
            early = normal & (t >= 30.0) & (t < EARLY_END_S)
            xr, mr = arr[r], mask[r]
            for j in cols:
                for n in range(arr.shape[1]):
                    m = mr[:, n, j]
                    if not (m & late).any() or not (m & early).any():
                        continue
                    delta = float(np.median(xr[m & late, n, j]) - np.median(xr[m & early, n, j]))
                    from_ = (t >= SHIFT_FROM_S) & m
                    xr[from_, n, j] = np.maximum(0.0, xr[from_, n, j] - delta)
                    log.setdefault(variant, {}).setdefault(dirs[k].name, {})[f"{tag}{n}.{j}"] = round(delta, 4)
            arr[r] = xr

    for variant in DATA:
        x, ex = base["node_x"].copy(), base["edge_x"].copy()
        if variant == "shift":
            shift(x, base["node_mask"], [ra], "node", variant)
        elif variant == "shift_all":
            shift(x, base["node_mask"], [NODE_FEATURE_NAMES.index(f) for f in TIME_NODE], "node", variant)
            shift(ex, base["edge_mask"], [EDGE_FEATURE_NAMES.index(f) for f in TIME_EDGE], "edge", variant)
        out = TickDataset(node_x=x, node_mask=base["node_mask"], edge_x=ex, edge_mask=base["edge_mask"],
                          freshness=base["freshness"], labels=base["labels"], run_id=base["run_id"], tick=base["tick"],
                          edge_index=base["edge_index"], meta=meta, variant=base["variant"],
                          service_x=base["service_x"], service_mask=base["service_mask"])
        out.save(str(DATA[variant]))
        print(f"{DATA[variant]}: {out.n_ticks} ticks")
    # correlation of every feature with the time of the run, normal ticks of all d2fdev runs
    t = ds.tick.astype(np.float64) * TICK
    normal = ds.labels == 0
    corr = {}
    for name, xs, ms in (("node", ds.node_x, ds.node_mask), ("edge", ds.edge_x, ds.edge_mask)):
        names = NODE_FEATURE_NAMES if name == "node" else EDGE_FEATURE_NAMES
        for j, f in enumerate(names):
            m = ms[:, :, j]
            num = np.where(m, xs[:, :, j], 0.0).sum(axis=1)
            den = m.sum(axis=1)
            ok = normal & (den > 0)
            if ok.sum() > 100:
                v = num[ok] / den[ok]
                if np.std(v) > 0:
                    corr[f"{name}.{f}"] = float(np.corrcoef(v, t[ok])[0, 1])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "build.json").write_text(json.dumps(dict(shift_delta=log, time_corr=corr), indent=1) + "\n", encoding="utf-8")
    return 0


def entries():
    fz = json.load(open(TREE / FLASH_MANIFEST))
    ref = json.load(open(TREE / fz["reference_models"]["file"]))["models"]
    return {g: (fz["models"][g] if src == "new" else ref[g]) for g, src in GROUPS.items()}


def apply(variant_s: str, device: str) -> int:
    if SERVICE_ON != (variant_s == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    for g, lst in entries().items():
        if any(e["service"] != (variant_s == "S") for e in lst):
            continue
        for k, e in enumerate(lst):
            d = Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]
            for v, path in DATA.items():
                cache = OUT / "predictions" / v / g / f"{k:02d}.npz"
                if cache.exists():
                    continue
                df = as_recorded(apply_model(str(d), str(path), None, device))
                cache.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(cache, **{c: df[c].to_numpy() for c in df.columns})
                print(f"{time.strftime('%H:%M:%S')} {v} {g} #{k}: {len(df)} windows", flush=True)
    return 0


def report() -> int:
    ds_meta = json.loads((DATA["orig"] / "meta.json").read_text())
    dirs = [Path(d) for d in ds_meta["run_dirs"]]
    run_ids = list(dict.fromkeys(np.load(DATA["orig"] / "ticks.npz")["run_id"].tolist()))   # order of meta run_dirs
    info = {run_ids[i]: events(dirs[i]) for i in range(len(dirs))}
    rows, per_run = [], []
    for g, lst in entries().items():
        for k, e in enumerate(lst):
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            thr = val_thresholds(pd.read_csv(vp))
            for v in DATA:
                z = np.load(OUT / "predictions" / v / g / f"{k:02d}.npz")
                score = 1.0 - z["p_0"]
                run, tick, y = z["run"], z["tick"].astype(np.float64), z["y_true"]
                flash = np.zeros(len(run), bool)
                late_norm = np.zeros(len(run), bool)
                for rid, (t0, fl) in info.items():
                    r = run == rid
                    te = (tick[r] + 1.0) * TICK
                    m = np.zeros(r.sum(), bool)
                    for a, b in fl:
                        m |= (te >= a - t0) & (te < b - t0)
                    flash[r] = m
                    late_norm[r] = (te >= SHIFT_FROM_S + 10.0) & ~m
                late_norm &= y == 0
                for lv in (0.01, 0.001):
                    hit = score > thr[lv]
                    rows.append(dict(group=g, seed=k, data=v, level=lv, flash=float(hit[flash].mean()),
                                     late_normal=float(hit[late_norm].mean()), n_flash=int(flash.sum()),
                                     n_late_normal=int(late_norm.sum())))
                    for rid in run_ids:
                        r = run == rid
                        per_run.append(dict(group=g, seed=k, data=v, level=lv, run=dirs[run_ids.index(rid)].name,
                                            flash=float(hit[r & flash].mean())))
    df = pd.DataFrame(rows)
    pr = pd.DataFrame(per_run)
    summ = df.groupby(["group", "data", "level"])[["flash", "late_normal"]].agg(["mean", "min", "max"]).round(4)
    runs = pr.groupby(["group", "data", "level", "run"])["flash"].mean().unstack("run").round(4)
    build = json.loads((OUT / "build.json").read_text())
    top = sorted(build["time_corr"].items(), key=lambda kv: -abs(kv[1]))[:12]
    pp = lambda x: f"{100 * x:.1f}"  # noqa: E731
    L = ["# Разбор после итога: признак времени rule_age (данные разработки)", "",
         "Три валидационных прогона `d2fdev` с флеш-толпами (r1902, r1908, r1912); вскрытые серии не использованы. Варианты: "
         "`orig` — без изменений; `shift` — с 1320 с `rule_age` каждого коммутатора снижен до уровня начала прогона "
         "(разность медиан спокойной нормы 1350–1410 с и первых 390 с), динамика флеш-толп сохранена. Пороги — FPR 1 % и "
         "0,1 % по валидации каждой модели. Доля окон с тревогой, среднее по 10 (новые) или 10 (прежние) seed.", "",
         "| Модели | Данные | Флеш-толпы, FPR 1 % | Норма после 1330 с, FPR 1 % | Флеш-толпы, FPR 0,1 % | Норма после 1330 с, FPR 0,1 % |",
         "|---|---|---|---|---|---|"]
    for g in GROUPS:
        for v in DATA:
            a = df[(df.group == g) & (df.data == v) & (df.level == 0.01)]
            b = df[(df.group == g) & (df.data == v) & (df.level == 0.001)]
            L.append(f"| {g} | {v} | {pp(a.flash.mean())} (от {pp(a.flash.min())} до {pp(a.flash.max())}) | "
                     f"{pp(a.late_normal.mean())} | {pp(b.flash.mean())} | {pp(b.late_normal.mean())} |")
    L += ["", "По прогонам (флеш-толпы, FPR 1 %, среднее по seed):", "", "| Модели | Данные | " +
          " | ".join(VAL_RUNS) + " |", "|---|---|" + "---|" * len(VAL_RUNS)]
    for g in GROUPS:
        for v in DATA:
            q = pr[(pr.group == g) & (pr.data == v) & (pr.level == 0.01)].groupby("run")["flash"].mean()
            L.append(f"| {g} | {v} | " + " | ".join(pp(q.get(r, float("nan"))) for r in VAL_RUNS) + " |")
    L += ["", "Признаки с наибольшей по модулю корреляцией со временем прогона (норма всех прогонов `d2fdev`):", "",
          "| Признак | r |", "|---|---|"] + [f"| {f} | {r:+.3f} |" for f, r in top]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "time_cue.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    df.to_csv(OUT / "time_cue_rows.csv", index=False)
    runs.to_csv(OUT / "time_cue_runs.csv")
    print("\n".join(L))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("build", "apply", "report"))
    ap.add_argument("--variant", choices=("S", "noS"))
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args()
    if a.mode == "build":
        return build()
    if a.mode == "apply":
        return apply(a.variant, a.device)
    return report()


if __name__ == "__main__":
    sys.exit(main())
