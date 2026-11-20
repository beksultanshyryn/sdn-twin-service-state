"""[P] 16, first half, of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): the models of
the main study on d2rfresh (their predictions were saved at the opening of the fourth study).

Models: dtcatgard_S, dtcatgard_noS, lowo_S, lowo_noS, hgb_S, hgb_noS, ae_S, article, each with its own thresholds of
FPR 1 % and 0.1 % (normal validation windows of d2dev). Measures:
  share of the windows of every kind of d2rfresh above the threshold (run measure, d2_eval.run_matrix);
  actual FPR: normal windows outside the flash crowds, all normal windows, and the crowd windows (all shapes and by
  shape) above the threshold, both aggregations (per_run, pooled);
  confusion matrix 5 x 5 by the decision of the model (argmax, y_pred): mean counts over the seeds and the row shares
  (pooled over the windows, mean over the seeds) with intervals.
Two-level bootstrap, 10 000 replicates, default_rng(20261113 + 100 * 16); order: groups; levels FPR 1 %, 0.1 %; kinds,
normal outside the crowds, all normal, crowds by shape and all; then the 25 cells of the confusion matrix (row by row).

--selfcheck: sha256 of the inputs; per_kind (both levels, all kinds), flash_alarms (FPR 1 %, all shapes) and table
fpr_at_fpr1, fpr_at_fpr0.1, macro_f1 (macro-F1 from the confusion matrix of the argmax) of the eight groups in
results/article_d2/random/summary.json reproduced. Nothing new is computed.
--dev: the same measures on the validation predictions of the main models (d2dev); no tag check.
Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_16a_main_on_random.py [--selfcheck | --dev]
"""
from __future__ import annotations

import argparse
import gc
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402

ITEM = "16a"
STUDY = "random"
GROUPS = list(C.MAIN_GROUPS)
KINDS = dict(C.RE.KINDS)
SHAPES = tuple(C.RC.FLASH_SHAPES)
NC = len(C.CLASSES)


def confusion_counts(dfs, runs):
    """num (25, seeds, runs) windows with true class i and decision j (cell i * 5 + j), den (5, runs) windows of class i."""
    size = int(np.max(runs)) + 1
    y = dfs[0]["y_true"].to_numpy()
    run = dfs[0]["run"].to_numpy()
    den = np.stack([np.bincount(run[y == i], minlength=size)[runs] for i in range(NC)]).astype(float)
    num = np.zeros((NC * NC, len(dfs), len(runs)))
    for s, df in enumerate(dfs):
        cell = y * NC + df["y_pred"].to_numpy()
        for c in range(NC * NC):
            num[c, s] = np.bincount(run[cell == c], minlength=size)[runs]
    return num, den


def macro_f1(conf: np.ndarray) -> float:
    """measures.measures_from on one confusion matrix (rows true, columns decision): mean over the five classes."""
    tp = np.diag(conf)
    fp, fn = conf.sum(0) - tp, conf.sum(1) - tp
    den = 2 * tp + fp + fn
    return float(np.mean(np.where(den > 0, 2 * tp / np.maximum(den, 1e-12), 0.0)))


def frames(g: str, dev: bool):
    if dev:
        vals = C.sorted_frames(C.load_val(STUDY, g))
        return vals, [C.seed_thresholds(v, g) for v in vals], C.absp(C.VAL_DATASET[g])
    dfs, thr = C.load_group(STUDY, g)
    return dfs, thr, C.dataset_dir(STUDY)


def selfcheck() -> C.Check:
    C.verify_frozen(STUDY)
    chk = C.Check("[P] 16a: per_kind, flash_alarms, table (fpr, macro-F1) of the main models on d2rfresh")
    pub = C.published(STUDY)
    ref = None
    for g in GROUPS:
        dfs, thr, ds_dir = frames(g, dev=False)
        ref = C.check_same_windows({g: dfs}, ref)
        df0 = dfs[0]
        runs = C.runs_of(df0)
        for lv, key in ((0.01, "0.01"), (0.001, "0.001")):
            for k, ks in KINDS.items():
                M = C.run_matrix(dfs, thr, ks, lv, runs)
                ok = ~np.isnan(M[0])
                chk.close(f"per_kind {g} {key} {k}", float(M[:, ok].mean()), pub["per_kind"][g][key][k]["value"], 1e-12)
                chk.equal(f"per_kind runs {g} {key} {k}", int(ok.sum()), pub["per_kind"][g][key][k]["runs"])
        fm = C.flash_masks(df0, STUDY, SHAPES)
        for s in SHAPES + ("all",):
            M = C.mask_matrix(dfs, thr, fm[s], runs, 0.01)
            ok = ~np.isnan(M[0])
            chk.close(f"flash_alarms {s} {g}", float(M[:, ok].mean()), pub["flash_alarms"][s][g]["value"], 1e-12)
        normal = C.normal_mask(df0)
        for lv, key in ((0.01, "fpr_at_fpr1"), (0.001, "fpr_at_fpr0.1")):
            num, den = C.count_matrix(dfs, thr, normal, runs, lv)
            chk.close(f"table {g} {key}", float(np.mean(num.sum(1) / den.sum())), pub["table"][g][key]["value"], 1e-10)
        num, den = confusion_counts(dfs, runs)
        f1 = [macro_f1(num[:, s].sum(axis=1).reshape(NC, NC)) for s in range(len(dfs))]
        chk.close(f"table {g} macro_f1", float(np.mean(f1)), pub["table"][g]["macro_f1"]["value"], 1e-10)
        del dfs
        gc.collect()
    return chk


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    a = ap.parse_args()
    t_start = time.time()
    if a.selfcheck:
        C.drop_summary(ITEM)                     # no result of an earlier run stays if this one fails
        chk = selfcheck()
        C.write_summary(ITEM, dict(selfcheck=chk.result()), md=chk.md(), name="selfcheck", mode="selfcheck")
        print(chk.md()[:2000])
        chk.raise_if_failed()
        print(f"selfcheck passed in {time.time() - t_start:.0f} s")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    pre = None if a.dev else selfcheck()   # plan, section 1: published numbers first, stop on a difference
    if pre is not None:
        pre.raise_if_failed()
    C.verify_frozen(STUDY)
    gen = C.rng(ITEM)
    res = dict(groups={}, kinds=list(KINDS), shapes=list(SHAPES), classes=list(C.CLASSES),
               source="validation predictions of d2dev (--dev)" if a.dev else "d2rfresh")
    ref = None
    for g in GROUPS:
        if a.dev and "variant" not in C.load_val(STUDY, g)[0].columns:
            continue                   # validation predictions of the boosting have no kind column (dev only)
        dfs, thr, ds_dir = frames(g, a.dev)
        if not a.dev:                  # validation windows differ between groups (lowo: without the weak kinds)
            ref = C.check_same_windows({g: dfs}, ref)
        df0 = dfs[0]
        runs = C.runs_of(df0)
        fm = C.flash_masks(df0, STUDY, SHAPES, ds_dir=ds_dir)
        outside = C.outside_flash_mask(df0, STUDY, ds_dir=ds_dir)
        normal = C.normal_mask(df0)
        out = {}
        for lv, tag in ((0.01, "fpr1"), (0.001, "fpr0.1")):
            out[tag] = dict(kinds={k: C.kind_block(dfs, thr, ks, runs, lv, gen, a.boot) for k, ks in KINDS.items()},
                            normal_outside_flash=C.share_block(dfs, thr, outside, runs, lv, gen, a.boot),
                            normal_all=C.share_block(dfs, thr, normal, runs, lv, gen, a.boot),
                            flash={s: C.share_block(dfs, thr, fm[s], runs, lv, gen, a.boot) for s in SHAPES + ("all",)})
        num, den = confusion_counts(dfs, runs)
        conf = dict(mean_counts=num.sum(axis=2).mean(axis=1).reshape(NC, NC).tolist(),
                    seed_counts=[num[:, s].sum(axis=1).reshape(NC, NC).tolist() for s in range(len(dfs))],
                    row_shares={})
        for i in range(NC):
            if den[i].sum() == 0:
                continue
            conf["row_shares"][C.CLASSES[i]] = {C.CLASSES[j]: C.boot_pooled(num[i * NC + j], den[i], gen, a.boot)
                                                for j in range(NC)}
        conf["macro_f1_seeds"] = [macro_f1(num[:, s].sum(axis=1).reshape(NC, NC)) for s in range(len(dfs))]
        out["confusion"] = conf
        res["groups"][g] = out
        del dfs
        gc.collect()
    res["seconds"] = time.time() - t_start
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res)[:4000])
    return 0


def cell(d) -> str:
    if d is None or d.get("value") is None:
        return "—"
    return f"{100 * d['value']:.2f} [{100 * d['lo']:.2f}; {100 * d['hi']:.2f}]"


def report(o: dict) -> str:
    L = ["# [П] 16, первая половина. Модели главного исследования на `d2rfresh`, post hoc", "",
         f"Источник: {o['source']}. Доли в %, 95 % интервал (двухуровневый бутстреп).", ""]
    for tag in ("fpr1", "fpr0.1"):
        L += [f"## Порог {tag}: доли окон по видам", "", "| Модель | " + " | ".join(o["kinds"]) + " |",
              "|---|" + "---|" * len(o["kinds"])]
        for g, r in o["groups"].items():
            L.append(f"| {g} | " + " | ".join(cell(r[tag]["kinds"][k]) for k in o["kinds"]) + " |")
        L += ["", f"## Порог {tag}: фактическая FPR вне толп и на толпах", "",
              "| Модель | норма вне толп, по окнам | по прогонам | вся норма, по окнам | толпы все, по прогонам | по окнам | " +
              " | ".join(f"{s}, по прогонам" for s in o["shapes"]) + " |", "|---|---|---|---|---|---|" + "---|" * len(o["shapes"])]
        for g, r in o["groups"].items():
            x = r[tag]
            L.append(f"| {g} | {cell(x['normal_outside_flash']['pooled'])} | {cell(x['normal_outside_flash']['per_run'])} | "
                     f"{cell(x['normal_all']['pooled'])} | {cell(x['flash']['all']['per_run'])} | {cell(x['flash']['all']['pooled'])} | "
                     + " | ".join(cell(x["flash"][s]["per_run"]) for s in o["shapes"]) + " |")
        L.append("")
    L += ["## Матрица ошибок по решению модели (строки — истинный класс), доли строки в %", ""]
    for g, r in o["groups"].items():
        rs = r["confusion"]["row_shares"]
        L += [f"### {g}", "", "| Истинный \\ решение | " + " | ".join(o["classes"]) + " |", "|---|" + "---|" * len(o["classes"])]
        for i, row in rs.items():
            L.append(f"| {i} | " + " | ".join(cell(row[j]) for j in o["classes"]) + " |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
