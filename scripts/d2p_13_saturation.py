"""[P] 13 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): alarms on the saturating
and the non-saturating realistic flash crowds (flash_sessions) of d2rfresh.

Saturation of a realistic crowd (one per run), from the recorded run by scripts/d2r_trial_check.check_run:
  main (protocol_random.md, lines 175-176): the delivered rate per session below 0.8 of the drawn session rate;
  backup, separate rows: share of successful requests below 99 %; more than 256 sessions.
Measure: share of the windows of the crowds of a subgroup above the threshold (both aggregations: per_run = mean over
the crowds, pooled = over all their windows), at FPR 1 %, 0.1 % and, where defined, the matched cost; models of the
fourth study by seed (dtcatgard_Sr, dtcatgard_noSr, dtcatgard_Sr_notime) and their ensembles, the models of the main
study (dtcatgard_S, dtcatgard_noS, lowo_S, lowo_noS, hgb_S, hgb_noS, ae_S, article) and of the third (dtcatgard_Sf,
dtcatgard_noSf), the rules on S (rule_s, rule_refl, rule_s_val). Bootstrap over the runs of the subgroup (and the
seeds), 10 000 replicates, default_rng(20261113 + 100 * 13); order: groups as listed, levels, then the row of all
crowds, then for each definition the saturating and the non-saturating subgroup. The number of crowds of each subgroup
is given.

--selfcheck: sha256 of the inputs; flash_alarms.flash_sessions (FPR 1 %) of every group of
results/article_d2/random/summary.json reproduced (point values and run counts). Nothing new is computed.
--dev: the same on the validation predictions of d2rdevu (its six runs with realistic crowds); no tag check.
Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_13_saturation.py [--selfcheck | --dev]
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
import d2r_trial_check as TC  # noqa: E402

ITEM = 13
STUDY = "random"
SHAPE = "flash_sessions"
MODELS = (C.RANDOM_GROUPS + list(C.ENSEMBLES) + C.MAIN_GROUPS + C.FLASH_GROUPS)
RULES = ["rule_s", "rule_refl", "rule_s_val"]
DEFS = ("main_rate_below_0.8", "backup_success_below_99", "backup_sessions_above_256")


def levels_of(g: str) -> tuple:
    return (0.01, 0.001, C.MATCHED) if g in C.RANDOM_GROUPS + list(C.ENSEMBLES) + C.RULES_R else (0.01, 0.001)


def crowd_table(ds_dir) -> dict:
    """{run id: row of check_run for its realistic crowd, with the three saturation flags}."""
    out = {}
    for rid, rd in C.run_dir_map(ds_dir).items():
        rows = [r for r in TC.check_run(C.stand_dir(rd))["flash"] if r["kind"] == SHAPE]
        if not rows:
            continue
        if len(rows) != 1:
            raise C.InputMismatch(f"{rd}: {len(rows)} realistic flash crowds, expected one")
        r = dict(rows[0], run=Path(rd).name)
        r[DEFS[0]] = bool(r["saturating"])
        r[DEFS[1]] = bool(r["success_share"] < 0.99)
        r[DEFS[2]] = bool(int(r["sessions_total"]) > 256)
        out[rid] = r
    return out


def frames(g: str, dev: bool):
    """(frames, thresholds) of a group on the fresh windows, or on its validation windows in --dev."""
    if not dev:
        return C.load_group(STUDY, g)
    if g in C.ENSEMBLES:
        base = C.ENSEMBLES[g]
        vals = C.sorted_frames(C.load_val(STUDY, base))
        e, t = C.RE.ensemble(vals, vals, C.absp("data") / C.RC.DATASET)
        return [e], [t]
    if g in C.BASES + C.RULES_R:
        raise ValueError("rules have no validation predictions")
    vals = C.sorted_frames(C.load_val(STUDY, g))
    return vals, [C.seed_thresholds(v, g) for v in vals]


def selfcheck() -> C.Check:
    C.verify_frozen(STUDY)
    chk = C.Check("[P] 13: flash_alarms.flash_sessions at FPR 1 % (random/summary.json)")
    pub = C.published(STUDY)["flash_alarms"][SHAPE]
    ref = None
    for g in MODELS + RULES:
        dfs, thr = C.load_group(STUDY, g)
        ref = C.check_same_windows({g: dfs}, ref)
        fm = C.flash_masks(dfs[0], STUDY, (SHAPE,))[SHAPE]
        M = C.mask_matrix(dfs, thr, fm, C.runs_of(dfs[0]), 0.01)
        ok = ~np.isnan(M[0])
        chk.close(f"flash_alarms {SHAPE} {g}", float(M[:, ok].mean()), pub[g]["value"], 1e-12)
        chk.equal(f"flash_alarms runs {g}", int(ok.sum()), pub[g]["runs"])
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
        print(chk.md())
        chk.raise_if_failed()
        print(f"selfcheck passed in {time.time() - t_start:.0f} s")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    pre = None if a.dev else selfcheck()   # plan, section 1: published numbers first, stop on a difference
    if pre is not None:
        pre.raise_if_failed()
    C.verify_frozen(STUDY)
    ds_dir = (C.absp("data") / C.RC.DATASET) if a.dev else C.dataset_dir(STUDY)
    crowds = crowd_table(ds_dir)
    gen = C.rng(ITEM)
    groups = MODELS if a.dev else MODELS + RULES
    res = dict(crowds=list(crowds.values()), counts={}, groups={}, definitions=list(DEFS),
               source="validation predictions of d2rdevu (--dev)" if a.dev else "d2rfresh")
    for d in DEFS:
        res["counts"][d] = dict(saturating=sum(r[d] for r in crowds.values()),
                                not_saturating=sum(not r[d] for r in crowds.values()))
    ref = None
    for g in groups:
        if a.dev and g in C.MAIN_GROUPS + C.FLASH_GROUPS:
            continue                         # validation of other data sets (no realistic crowds there)
        dfs, thr = frames(g, a.dev)
        ref = C.check_same_windows({g: dfs}, ref)
        df0 = dfs[0]
        runs = C.runs_of(df0)
        crowd = C.flash_masks(df0, STUDY, (SHAPE,), ds_dir=ds_dir)[SHAPE]
        run = df0["run"].to_numpy()
        out = {}
        for lv in levels_of(g):
            tag = {0.01: "fpr1", 0.001: "fpr0.1", C.MATCHED: "matched"}[lv]
            r = dict(all=C.share_block(dfs, thr, crowd, runs, lv, gen, a.boot))
            for d in DEFS:
                sat_runs = np.array([rid for rid, row in crowds.items() if row[d]], dtype=np.int64)
                in_sat = np.isin(run, sat_runs)
                r[d] = dict(saturating=C.share_block(dfs, thr, crowd & in_sat, runs, lv, gen, a.boot),
                            not_saturating=C.share_block(dfs, thr, crowd & ~in_sat, runs, lv, gen, a.boot))
            out[tag] = r
        res["groups"][g] = out
        del dfs
        gc.collect()
    res["seconds"] = time.time() - t_start
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res))
    return 0


def cell(d) -> str:
    if d is None or d.get("value") is None:
        return "—"
    return f"{100 * d['value']:.2f} [{100 * d['lo']:.2f}; {100 * d['hi']:.2f}]"


def report(o: dict) -> str:
    L = ["# [П] 13. Тревоги на насыщающих и ненасыщающих реалистичных толпах, post hoc", "",
         f"Источник: {o['source']}. Доля окон толпы с тревогой, %, 95 % интервал (бутстреп по прогонам подгруппы и seed). "
         "«по толпам» — среднее долей по толпам (одна на прогон), «по окнам» — по всем окнам подгруппы.", "",
         "| Определение | насыщающих | ненасыщающих |", "|---|---|---|"]
    for d, c in o["counts"].items():
        L.append(f"| {d} | {c['saturating']} | {c['not_saturating']} |")
    for tag in ("fpr1", "fpr0.1", "matched"):
        rows = [(g, r[tag]) for g, r in o["groups"].items() if tag in r]
        if not rows:
            continue
        L += ["", f"## Порог {tag}", "", "| Модель | все, по толпам | " +
              " | ".join(f"{d}: насыщ., по толпам | {d}: ненасыщ., по толпам | {d}: насыщ., по окнам | {d}: ненасыщ., по окнам"
                         for d in o["definitions"]) + " |",
              "|---|---|" + "---|---|---|---|" * len(o["definitions"])]
        for g, r in rows:
            cells = [cell(r["all"]["per_run"])]
            for d in o["definitions"]:
                cells += [cell(r[d]["saturating"]["per_run"]), cell(r[d]["not_saturating"]["per_run"]),
                          cell(r[d]["saturating"]["pooled"]), cell(r[d]["not_saturating"]["pooled"])]
            L.append(f"| {g} | " + " | ".join(cells) + " |")
    L += ["", "Толпы по прогонам (насыщение по трём определениям, сеансы, доля успешных) — `summary.json`, `crowds`."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
