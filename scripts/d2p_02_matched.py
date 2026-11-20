"""[P] 2 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): the table at the
matched-cost threshold of the fourth study.

Groups: dtcatgard_Sr, dtcatgard_noSr, dtcatgard_Sr_notime by seed (mean over the seeds, two-level bootstrap, and the
value of every seed) and their ensembles ens_Sr, ens_noSr, ens_Sr_notime (d2r_eval.ensemble; bootstrap over the runs).
Thresholds (validation of d2rdevu, development data): matched cost (d2r_common.matched_threshold, at most 10 % of the
flash-crowd windows of both training shapes above it), FPR 1 %, FPR 0.1 %, and the larger of FPR 1 % and the matched
cost (the reviewer's point).
  validation (d2rdevu): share above the threshold of the normal windows outside the crowds, of all normal windows, of
      the crowd windows (all shapes and by shape);
  fresh (d2rfresh): the same shares (the crowd windows = alarms on the crowds) and the share of the windows of the R1
      kinds (slow HTTP, slow POST, slow read; run measure of d2_eval.run_matrix).
Shares of windows: both aggregations of the plan (per_run = mean over the runs, as flash_alarms; pooled = over all
windows, as fpr_at_fpr1). Intervals: 10 000 replicates, generator default_rng(20261113 + 100 * 2), order: validation
(groups, then ensembles; levels; crowds by shape and all, outside the crowds, all normal), then the same on d2rfresh
with the R1 kinds after the normal windows.

--selfcheck: sha256 of the inputs; R1, R1_per_seed and ensemble_thresholds of results/article_d2/random/summary.json
reproduced exactly (the whole sequence of default_rng(0) of scripts/d2r_eval.py), and the point values per_kind,
flash_alarms (FPR 1 %) and table fpr_at_fpr1 / fpr_at_fpr0.1 of the six groups. Nothing new is computed.
--dev: the fresh part is computed on the validation predictions (d2rdevu) to test the code; no tag check.
Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_02_matched.py [--selfcheck | --dev]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402

ITEM = 2
STUDY = "random"
GROUPS = ["dtcatgard_Sr", "dtcatgard_noSr", "dtcatgard_Sr_notime"]
ENS = list(C.ENSEMBLES)
SHAPES = tuple(C.RC.FLASH_SHAPES)
R1_KINDS = dict(C.RE.R1_KINDS)
LEVELS = (C.MATCHED, 0.01, 0.001, "max")
LNAME = {C.MATCHED: "matched", 0.01: "fpr1", 0.001: "fpr0.1", "max": "max_fpr1_matched"}


def with_max(t: dict) -> dict:
    t = dict(t)
    t["max"] = max(t[0.01], t[C.MATCHED])
    return t


def load(dev: bool):
    """{group: (frames, thresholds, validation frames)} for the three groups and the ensembles; the fresh frames are the
    saved d2rfresh predictions, or in --dev the validation frames."""
    out = {}
    for g in GROUPS:
        vals = C.sorted_frames(C.load_val(STUDY, g))
        thr = [with_max(C.seed_thresholds(v, g)) for v in vals]
        dfs = vals if dev else C.load_preds(STUDY, g)
        out[g] = (dfs, thr, vals)
    for e in ENS:
        g = C.ENSEMBLES[e]
        vals = out[g][2]
        ens_df, t = C.RE.ensemble(out[g][0], vals, C.absp("data") / C.RC.DATASET)
        ve = C.ensemble_val(vals)
        t2 = C.seed_thresholds(ve, g)                    # same rule on the ensemble's validation p_0
        for lv in (0.01, 0.001, C.MATCHED):
            if t2[lv] != t[lv]:
                raise C.InputMismatch(f"{e}: threshold {lv} of the validation ensemble differs from d2r_eval.ensemble")
        out[e] = ([ens_df], [with_max(t)], [ve])
    ref = out[GROUPS[0]][0][0]["id"].to_numpy()
    C.check_same_windows({g: v[0] for g, v in out.items()}, ref)
    return out


def block(dfs, thrs, df0, ds_dir, runs, gen, n_boot, kinds: bool) -> dict:
    fm = C.flash_masks(df0, STUDY, SHAPES, ds_dir=ds_dir)
    outside = C.outside_flash_mask(df0, STUDY, ds_dir=ds_dir)
    normal = C.normal_mask(df0)
    res = {}
    for lv in LEVELS:
        r = dict(flash={s: C.share_block(dfs, thrs, fm[s], runs, lv, gen, n_boot) for s in SHAPES + ("all",)},
                 normal_outside_flash=C.share_block(dfs, thrs, outside, runs, lv, gen, n_boot),
                 normal_all=C.share_block(dfs, thrs, normal, runs, lv, gen, n_boot))
        if kinds:
            r["kinds"] = {k: C.kind_block(dfs, thrs, ks, runs, lv, gen, n_boot) for k, ks in R1_KINDS.items()}
        res[LNAME[lv]] = r
    return res


def thresholds_table(data) -> dict:
    out = {}
    for g, (_, thr, vals) in data.items():
        out[g] = [dict(seed=k, **{LNAME[lv]: float(t[lv]) for lv in LEVELS},
                       val_normal_windows=int(C.normal_mask(v).sum()),
                       val_flash_windows_train_shapes=int(C.val_flash_mask(v, C.ENSEMBLES.get(g, g)).sum()))
                  for k, (t, v) in enumerate(zip(thr, vals))]
    return out


def selfcheck(n_boot: int) -> C.Check:
    C.verify_frozen(STUDY)
    chk = C.Check("[P] 2: R1, R1_per_seed, ensemble_thresholds, per_kind, flash_alarms, table (random/summary.json)")
    data = load(dev=False)
    loaded = {g: (data[g][0], [{k: v for k, v in t.items() if k != "max"} for t in data[g][1]]) for g in GROUPS}
    rep = C.random_r1_replay(n_boot, loaded=loaded)
    C.check_random_r1(chk, rep)
    pub = C.published(STUDY)
    df0 = data[GROUPS[0]][0][0]
    runs = C.runs_of(df0)
    fm = C.flash_masks(df0, STUDY, SHAPES)
    normal = C.normal_mask(df0)
    for g in GROUPS + ENS:
        dfs, thr, _ = data[g]
        for lv, key in ((0.01, "0.01"), (0.001, "0.001"), (C.MATCHED, "matched")):
            for k, ks in C.RE.KINDS.items():
                M = C.run_matrix(dfs, thr, ks, lv, runs)
                ok = ~np.isnan(M[0])
                chk.close(f"per_kind {g} {key} {k}", float(M[:, ok].mean()) if ok.any() else None,
                          pub["per_kind"][g][key][k]["value"], 1e-12)
        for s in SHAPES + ("all",):
            M = C.mask_matrix(dfs, thr, fm[s], runs, 0.01)
            ok = ~np.isnan(M[0])
            chk.close(f"flash_alarms {s} {g}", float(M[:, ok].mean()), pub["flash_alarms"][s][g]["value"], 1e-12)
        for lv, key in ((0.01, "fpr_at_fpr1"), (0.001, "fpr_at_fpr0.1")):
            num, den = C.count_matrix(dfs, thr, normal, runs, lv)
            chk.close(f"table {g} {key}", float(np.mean(num.sum(1) / den.sum())), pub["table"][g][key]["value"], 1e-10)
    return chk


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    a = ap.parse_args()
    t_start = time.time()
    if a.selfcheck:
        C.drop_summary(ITEM)                     # no result of an earlier run stays if this one fails
        chk = selfcheck(a.boot)
        C.write_summary(ITEM, dict(selfcheck=chk.result()), md=chk.md(), name="selfcheck", mode="selfcheck",
                        n_boot=a.boot)
        print(chk.md())
        chk.raise_if_failed()
        print(f"selfcheck passed in {time.time() - t_start:.0f} s")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    pre = None if a.dev else selfcheck(a.boot)   # plan, section 1: published numbers first, stop on a difference
    if pre is not None:
        pre.raise_if_failed()
    C.verify_frozen(STUDY)
    data = load(a.dev)
    gen = C.rng(ITEM)
    dev_dir = C.absp("data") / C.RC.DATASET
    res = dict(thresholds=thresholds_table(data), validation={}, fresh={})
    for g in GROUPS + ENS:                                              # validation (development data)
        vals = data[g][2]
        res["validation"][g] = block(vals, data[g][1], vals[0], dev_dir, C.runs_of(vals[0]), gen, a.boot, kinds=False)
    fresh_dir = dev_dir if a.dev else C.dataset_dir(STUDY)
    for g in GROUPS + ENS:                                              # fresh series (post hoc)
        dfs = data[g][0]
        res["fresh"][g] = block(dfs, data[g][1], dfs[0], fresh_dir, C.runs_of(dfs[0]), gen, a.boot, kinds=True)
    res.update(groups=GROUPS + ENS, levels=[LNAME[lv] for lv in LEVELS], shapes=list(SHAPES), r1_kinds=R1_KINDS,
               fresh_source="validation of d2rdevu (--dev)" if a.dev else "d2rfresh", seconds=time.time() - t_start)
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res))
    return 0


def _v(d, key="value"):
    return None if d is None or d.get(key) is None else d[key]


def cell(d) -> str:
    if d is None or d.get("value") is None:
        return "—"
    return f"{100 * d['value']:.2f} [{100 * d['lo']:.2f}; {100 * d['hi']:.2f}]"


def report(o: dict) -> str:
    L = ["# [П] 2. Таблица при пороге равной цены (четвёртое исследование), post hoc", "",
         f"Свежая часть: {o['fresh_source']}. Доли в %, 95 % интервал; «по прогонам» — среднее долей по прогонам, "
         "«по окнам» — доля по всем окнам вместе. Модели по seed — среднее по seed (двухуровневый бутстреп), ансамбли — "
         "бутстреп по прогонам.", ""]
    for part, title in (("validation", "Валидация `d2rdevu` (данные разработки)"), ("fresh", "Свежая серия `d2rfresh`")):
        for lv in o["levels"]:
            L += [f"## {title}, порог {lv}", "",
                  "| Модель | толпы все, по прогонам | толпы все, по окнам | " +
                  " | ".join(f"{s}, по прогонам" for s in o["shapes"]) +
                  " | норма вне толп, по окнам | норма вне толп, по прогонам | вся норма, по окнам | вся норма, по прогонам |" +
                  ("".join(f" {k} |" for k in o["r1_kinds"]) if part == "fresh" else ""),
                  "|---|" + "---|" * (2 + len(o["shapes"]) + 4 + (len(o["r1_kinds"]) if part == "fresh" else 0))]
            for g in o["groups"]:
                r = o[part][g][lv]
                row = [cell(r["flash"]["all"]["per_run"]), cell(r["flash"]["all"]["pooled"])]
                row += [cell(r["flash"][s]["per_run"]) for s in o["shapes"]]
                row += [cell(r["normal_outside_flash"]["pooled"]), cell(r["normal_outside_flash"]["per_run"]),
                        cell(r["normal_all"]["pooled"]), cell(r["normal_all"]["per_run"])]
                if part == "fresh":
                    row += [cell(r["kinds"][k]) for k in o["r1_kinds"]]
                L.append(f"| {g} | " + " | ".join(row) + " |")
            L.append("")
    L += ["## Пороги (валидация `d2rdevu`)", "", "| Модель | seed | равная цена | FPR 1 % | FPR 0,1 % | больший | нормальных окон | "
          "окон толп форм обучения |", "|---|---|---|---|---|---|---|---|"]
    for g, rows in o["thresholds"].items():
        for r in rows:
            L.append(f"| {g} | {r['seed']} | {r['matched']:.6g} | {r['fpr1']:.6g} | {r['fpr0.1']:.6g} | "
                     f"{r['max_fpr1_matched']:.6g} | {r['val_normal_windows']} | {r['val_flash_windows_train_shapes']} |")
    L += ["", "Значения каждого seed — `summary.json`, ключи `seeds`."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
