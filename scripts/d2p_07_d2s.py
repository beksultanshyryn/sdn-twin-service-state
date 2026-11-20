"""Post hoc analysis of article D2, item [П] 7, the part without applying models (docs/article_d2/protocol_posthoc.md of
the main repository, section 4): 61 nodes (d2s, 10 x 50, 10 runs), the saved scores of the frozen models.

A. AUC and pAUC by kind and kind group on all 10 runs (as [П] 4): the binned ROC of measures.block_stats (logit of
   1 - p_0 in measures.SCORE_BINS), the full AUC and the pAUC at FPR <= 1 % and <= 0.1 % (measures._roc_measures: the
   area of min(FPR, f) divided by f); positives the windows of the kind, negatives all normal windows (d2s has no flash
   crowds); per seed, then the mean of the values over the seeds (not the AUC of the mean curve). Interval: two-level
   bootstrap, the 10 runs with replacement (weighted histograms of the runs), the seeds with replacement; replicates
   without a run of the kind give no value (their number is written).
B. Threshold calibration: thresholds of FPR 1 % and 0.1 % of each seed on the normal windows of two d2s runs
   (np.quantile, as measures.val_thresholds), evaluated on the other eight: TPR by kind and group (mean over the seeds of
   the mean over the runs with the kind, as d2_eval.single) and the actual FPR (both aggregations of the plan: pooled over
   the windows, and the mean of the shares of the runs). Main pair: r1701 and r1702 (the first by number); next to it
   the distribution over all 45 pairs (median, minimum, maximum, and every point). Interval of the main pair: bootstrap
   over the eight evaluation runs and the seeds; by section 2 of the plan the threshold is recomputed in every replicate
   on the replicate's sample -- the two calibration runs drawn with replacement from the pair (r1701 r1701, r1702 r1702 or
   both). Next to it, as a supplement, the interval with the threshold of the pair kept fixed (the same draws).
   Models: dtcatgard_S, dtcatgard_noS, lowo_S, lowo_noS, article. The three rules (rule_s, rule_refl, binding) at their
   frozen thresholds (their score is binary or fixed, the calibration does not change it), on the same eight runs
   (bootstrap over the runs) and over the 45 pairs.

Generator default_rng(20261113 + 100 * 7), 10 000 replicates, drawn in this order: A: for model in (dtcatgard_S,
dtcatgard_noS, lowo_S, lowo_noS, article): one draw of the 10 runs and of the seeds (d2_eval.draws), shared by the kinds
and groups; B: for model in the same order, for level in (0.01, 0.001), for measure in (kinds in the order of
schema.VARIANTS, groups of d2_eval.KIND_GROUPS, FPR pooled, FPR per run): the calibration pair (B, 2), then the eight
evaluation runs (among those with windows of the measure) and the seeds (d2_eval.draws) -- no draw for a measure without
windows on the eight runs; then for rule in (rule_s,
rule_refl, binding), for level, for measure in the same order: d2p_common.boot_runs / boot_pooled over the eight runs.

Modes: --selfcheck (sha256 of the inputs; the published measures of d2s at the frozen thresholds: TPR by kind and group
of every group at FPR 1 % and 0.1 %, the TPR and FPR of the table, the differences with S minus without S; nothing new
is computed); --dev (development data: the 8 validation runs of d2dev with the validation predictions of the same
models stand in for the 10 runs; binding is left out there); main mode only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_07_d2s.py [--selfcheck | --dev] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import itertools
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402

ITEM = 7
STUDY = "d2s"
MODELS = ["dtcatgard_S", "dtcatgard_noS", "lowo_S", "lowo_noS", "article"]
RULES = ["rule_s", "rule_refl", "binding"]
MAIN_PAIR = ("r1701", "r1702")
# the same measure in two items (code review of 13.11.2026, section 2): written into the summary as it is
NOTE_AUC = ("AUC and pAUC on d2s (part A) for dtcatgard_S / dtcatgard_noS and lowo_S / lowo_noS are also computed by "
            "[П] 4 (scripts/d2p_04_curves.py) with one definition (binned ROC, measures._roc_measures) and another way of "
            "counting (there float32 histograms, generator of item 4, one run draw per study; here float64, generator "
            "of item 7, a run draw per model): the point values agree to about 1e-7, the intervals differ. The source of "
            "these numbers for the article is this item, [П] 7.")
FS = (1.0, 0.01, 0.001)
F_TAG = {1.0: "auc", 0.01: "pauc_fpr1", 0.001: "pauc_fpr0.1"}
LV_TAG = {0.01: "1", 0.001: "0.1"}


def measures_of(df0) -> dict:
    """{name: kinds} of the kinds with windows (VARIANTS order) and of the groups of d2_eval.KIND_GROUPS with windows."""
    kinds = P.kinds_present(df0)
    out = {k: [k] for k in kinds}
    for g, ks in C.KIND_GROUPS.items():
        if any(k in kinds for k in ks):
            out[g] = list(ks)
    return out


# ----------------------------------------------------------------------------------------------------- A
def part_a(loaded, models, df0, runs, gen, n_boot) -> dict:
    R = len(runs)
    run_pos = np.searchsorted(runs, df0["run"].to_numpy())
    normal = C.normal_mask(df0)
    meas = measures_of(df0)
    masks = {name: C.kind_mask(df0, ks) for name, ks in meas.items()}
    out = {}
    for g in models:
        dfs, _ = loaded[g]
        S = len(dfs)
        rr, (sd,) = C.E.draws(gen, R, n_boot, (S,))
        W = C.run_weights(rr, R)
        bins = [P.score_bins(1.0 - df["p_0"].to_numpy()) for df in dfs]
        hn = [P.run_hist(b, normal, run_pos, R) for b in bins]
        fpr_rep = [P.cum_from_top(W @ h) for h in hn]
        out[g] = {}
        for name, m in masks.items():
            hp = [P.run_hist(b, m, run_pos, R) for b in bins]
            pts = [P.roc_areas(a.sum(axis=0), b.sum(axis=0), FS) for a, b in zip(hn, hp)]
            reps = []
            for f_c, h in zip(fpr_rep, hp):
                hw = W @ h
                tpr = P.cum_from_top(hw)
                empty = hw.sum(axis=1) <= 0
                r = {}
                for f in FS:
                    x = np.minimum(f_c, f)
                    area = ((x[:, 1:] - x[:, :-1]) * (tpr[:, 1:] + tpr[:, :-1]) / 2).sum(axis=1) / f
                    r[f] = np.where(empty, np.nan, area)
                reps.append(r)
            has = np.bincount(run_pos[m], minlength=R) > 0
            res = dict(runs=int(has.sum()), windows=int(m.sum()),
                       replicates_without_positives=int((W[:, has].sum(axis=1) == 0).sum()))
            for f in FS:
                v = np.array([p[f][0] for p in pts], float)
                Rm = np.stack([r[f] for r in reps], axis=1)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", RuntimeWarning)
                    bv = np.nanmean(np.take_along_axis(Rm, sd, axis=1), axis=1)
                res[F_TAG[f]] = dict(value=float(np.nanmean(v)), per_seed=[float(x) for x in v], **P.pct(bv))
            out[g][name] = res
    return out


# ----------------------------------------------------------------------------------------------------- B
def _thr(scores_normal_by_run: list, idx: list) -> dict:
    s = np.concatenate([scores_normal_by_run[i] for i in idx])
    return {f: float(np.quantile(s, 1.0 - f)) for f in C.LEVELS}


def _counts(score, t, masks, normal, run_pos, R):
    """{name: (above per run, windows per run)} of every measure mask and of the normal windows at threshold t."""
    hit = score > t
    out = {}
    for name, m in list(masks.items()) + [("__normal__", normal)]:
        out[name] = (np.bincount(run_pos[m], weights=hit[m], minlength=R), np.bincount(run_pos[m], minlength=R).astype(float))
    return out


def _point(nums, den, ev):
    """TPR of a kind over the evaluation runs ev: mean over the seeds (rows of nums) of the mean over the runs with
    windows of the kind (d2_eval.single); None without such runs."""
    ok = ev[den[ev] > 0]
    if not len(ok):
        return None
    return float((nums[:, ok] / den[ok]).mean())


def part_b(loaded, models, rules, df0, runs, names, main_pair, gen, n_boot) -> dict:
    R = len(runs)
    run_pos = np.searchsorted(runs, df0["run"].to_numpy())
    normal = C.normal_mask(df0)
    meas = measures_of(df0)
    masks = {name: C.kind_mask(df0, ks) for name, ks in meas.items()}
    pos_of = {n: i for i, n in enumerate(names)}
    a, b = pos_of[main_pair[0]], pos_of[main_pair[1]]
    pairs = list(itertools.combinations(range(R), 2))
    out = dict(main_pair=list(main_pair), pairs=[[names[i], names[j]] for i, j in pairs], models={}, rules={})

    def evaluate(cnt_by_seed, ev):
        """Point values over the evaluation runs ev from per-seed counts."""
        res = {}
        for name in masks:
            nums = np.stack([c[name][0] for c in cnt_by_seed])
            den = cnt_by_seed[0][name][1]
            res[name] = _point(nums, den, ev)
        nums = np.stack([c["__normal__"][0] for c in cnt_by_seed])
        den = cnt_by_seed[0]["__normal__"][1]
        res["fpr_pooled"] = float(np.mean(nums[:, ev].sum(axis=1) / den[ev].sum()))
        res["fpr_per_run"] = float((nums[:, ev] / np.maximum(den[ev], 1)).mean())
        return res

    def dist(points: list) -> dict:
        keys = points[0].keys()
        d = {}
        for k in keys:
            v = np.array([np.nan if p[k] is None else p[k] for p in points], float)
            ok = np.isfinite(v)
            d[k] = dict(median=float(np.median(v[ok])) if ok.any() else None, min=float(v[ok].min()) if ok.any() else None,
                        max=float(v[ok].max()) if ok.any() else None, pairs=int(ok.sum()),
                        points=[None if not np.isfinite(x) else float(x) for x in v])
        return d

    for g in models:
        dfs, _ = loaded[g]
        S = len(dfs)
        scores = [1.0 - df["p_0"].to_numpy() for df in dfs]
        snorm = [[s[normal & (run_pos == r)] for r in range(R)] for s in scores]
        res_g = {}
        for lv in C.LEVELS:
            # every pair: thresholds per seed, point values on the other eight runs
            pts = []
            for i, j in pairs:
                ev = np.array([r for r in range(R) if r not in (i, j)])
                cnt = [_counts(scores[s], _thr(snorm[s], [i, j])[lv], masks, normal, run_pos, R) for s in range(S)]
                pts.append(evaluate(cnt, ev))
            # main pair: the three calibration samples of the pair (aa, bb, ab)
            ev = np.array([r for r in range(R) if r not in (a, b)])
            cfg = {"aa": [a, a], "bb": [b, b], "ab": [a, b]}
            thr_cfg = {c: [_thr(snorm[s], idx)[lv] for s in range(S)] for c, idx in cfg.items()}
            cnt_cfg = {c: [_counts(scores[s], thr_cfg[c][s], masks, normal, run_pos, R) for s in range(S)] for c in cfg}
            main = dict(thresholds={c: v for c, v in thr_cfg.items()}, point=pts[pairs.index((min(a, b), max(a, b)))])
            boot = {}
            for name in list(masks) + ["fpr_pooled", "fpr_per_run"]:
                key = "__normal__" if name.startswith("fpr") else name
                den = cnt_cfg["ab"][0][key][1]
                ok = ev[den[ev] > 0]
                if not len(ok):
                    boot[name] = dict(lo=None, hi=None, fixed_lo=None, fixed_hi=None, runs=0)
                    continue
                cal = gen.integers(0, 2, (n_boot, 2))
                which = np.where(cal[:, 0] == cal[:, 1], np.where(cal[:, 0] == 0, 0, 1), 2)     # aa, bb, ab
                rr, (sd,) = C.E.draws(gen, len(ok), n_boot, (S,))
                reps = []
                for c in ("aa", "bb", "ab"):
                    nums = np.stack([cc[key][0] for cc in cnt_cfg[c]])[:, ok]
                    d = den[ok]
                    if name == "fpr_pooled":
                        w = C.run_weights(rr, len(ok))
                        per_seed = (w @ nums.T) / np.maximum(w @ d, 1e-12)[:, None]
                        reps.append(np.take_along_axis(per_seed, sd, axis=1).mean(axis=1))
                    else:
                        reps.append(C.E.boot_mean(nums / d, rr, sd))
                reps = np.stack(reps, axis=1)
                rec = reps[np.arange(n_boot), which]
                boot[name] = dict(runs=int(len(ok)), **P.pct(rec), fixed_lo=P.pct(reps[:, 2])["lo"],
                                  fixed_hi=P.pct(reps[:, 2])["hi"])
            main["interval"] = boot
            res_g[LV_TAG[lv]] = dict(main=main, pairs=dist(pts))
        out["models"][g] = dict(seeds=S, levels=res_g)
    for g in rules:
        dfs, thrs = loaded[g]
        score = 1.0 - dfs[0]["p_0"].to_numpy()
        res_g = {}
        for lv in C.LEVELS:
            cnt = [_counts(score, thrs[0][lv], masks, normal, run_pos, R)]
            pts = [evaluate(cnt, np.array([r for r in range(R) if r not in (i, j)])) for i, j in pairs]
            ev = np.array([r for r in range(R) if r not in (a, b)])
            boot = {}
            for name in list(masks) + ["fpr_pooled", "fpr_per_run"]:
                key = "__normal__" if name.startswith("fpr") else name
                num, den = cnt[0][key][0][ev], cnt[0][key][1][ev]
                if name == "fpr_pooled":
                    boot[name] = C.boot_pooled(num[None, :], den, gen, n_boot)
                else:
                    M = np.where(den > 0, num / np.maximum(den, 1), np.nan)
                    boot[name] = C.boot_runs(M, gen, None, n_boot)
            res_g[LV_TAG[lv]] = dict(threshold=thrs[0][lv], main=boot, pairs=dist(pts))
        out["rules"][g] = res_g
    return out


# ----------------------------------------------------------------------------------------------------- selfcheck
def selfcheck() -> dict:
    chk = C.Check("[П] 7: меры `d2s` при замороженных порогах (сводка второго вскрытия)")
    src = P.Source(STUDY)
    src.verify()
    pub = C.published(STUDY)
    loaded = {g: src.group(g) for g in MODELS + RULES}
    C.check_same_windows({g: v[0] for g, v in loaded.items()})
    df0 = loaded[MODELS[0]][0][0]
    runs = C.runs_of(df0)
    normal = C.normal_mask(df0)
    attack = ~normal
    for g, (dfs, thrs) in loaded.items():
        for lv in C.LEVELS:
            tag = LV_TAG[lv]
            for name in pub["per_kind"][g][tag]:      # the kinds of VARIANTS at the opening and the groups
                ks = C.KIND_GROUPS.get(name, [name])
                M = C.run_matrix(dfs, thrs, ks, lv, runs)
                ok = ~np.isnan(M[0])
                want = pub["per_kind"][g][tag][name]
                chk.close(f"{g} {name} TPR {tag}", float(M[:, ok].mean()) if ok.any() else None, want["value"], 1e-12)
                chk.equal(f"{g} {name} runs {tag}", int(ok.sum()), want["runs"])
            for what, m in (("tpr", attack), ("fpr", normal)):
                num, den = C.count_matrix(dfs, thrs, m, runs, lv)
                chk.close(f"{g} {what}_at_fpr{tag}", float(np.mean(num.sum(axis=1) / den.sum())),
                          pub["table"][g][f"{what}_at_fpr{tag}"]["value"], 1e-12)
    for name in ("slow_http", "http_flood", "floods"):
        A = C.run_matrix(*loaded["dtcatgard_S"], C.KIND_GROUPS[name], 0.01, runs)
        B = C.run_matrix(*loaded["dtcatgard_noS"], C.KIND_GROUPS[name], 0.01, runs)
        ok = ~np.isnan(A[0]) & ~np.isnan(B[0])
        chk.close(f"difference {name}", float(np.mean(A[:, ok].mean(axis=0) - B[:, ok].mean(axis=0))),
                  pub["differences"][name]["delta"], 1e-12)
        chk.equal(f"difference {name} runs", int(ok.sum()), pub["differences"][name]["runs"])
    names = C.run_names(STUDY, runs)
    chk.equal("main pair present", all(n in names for n in MAIN_PAIR), True)
    return chk.result()          # d2p_episodes.main_flow writes it, then stops on a mismatch


# ----------------------------------------------------------------------------------------------------- report
def report(o: dict, mode: str) -> str:
    pp = (lambda x: "—" if x is None else f"{100 * x:.1f}")
    f3 = (lambda x: "—" if x is None else f"{x:.3f}")
    L = [f"# [П] 7. 61 узел (`d2s`), часть без применения моделей ({mode})", "",
         "Пометка: post hoc. A — AUC и pAUC (площадь, делённая на f) по видам и группам на всех прогонах; B — пороги по "
         "нормальным окнам двух прогонов, оценка на остальных восьми.", "", "## A. AUC, pAUC ≤ 1 %, pAUC ≤ 0,1 %", "",
         "Те же AUC и pAUC для пар dtcatgard и lowo считает и [П] 4 (то же определение, другой способ счёта: точечные "
         "значения совпадают примерно до 1e-7, интервалы разные). Источник этих чисел для статьи — этот пункт, [П] 7 "
         "(`summary.json`, `note_auc`).", "",
         "| Модель | Вид / группа | Прогонов | AUC | pAUC 1 % | pAUC 0,1 % |", "|---|---|---|---|---|---|"]
    for g, d in o["A"].items():
        for name, r in d.items():
            L.append(f"| {g} | {name} | {r['runs']} | " + " | ".join(
                f"{f3(r[t]['value'])} [{f3(r[t]['lo'])}; {f3(r[t]['hi'])}]" for t in ("auc", "pauc_fpr1", "pauc_fpr0.1")) + " |")
    b = o["B"]
    L += ["", f"## B. Калибровка по паре {b['main_pair'][0]}, {b['main_pair'][1]}; оценка на восьми прогонах", "",
          "Интервал: бутстреп по восьми прогонам и seed с пересчётом порога на выборке повтора (пара калибровки с возвращением); "
          "рядом «фикс.» — порог пары без пересчёта. Распределение по 45 парам: медиана [минимум; максимум].", "",
          "| Модель | FPR | Мера | Основная пара | 95 % интервал | фикс. | 45 пар |", "|---|---|---|---|---|---|---|"]
    for g, d in b["models"].items():
        for lv, dl in d["levels"].items():
            for name, iv in dl["main"]["interval"].items():
                pt = dl["main"]["point"][name]
                ds = dl["pairs"][name]
                L.append(f"| {g} | {lv} % | {name} | {pp(pt)} | [{pp(iv.get('lo'))}; {pp(iv.get('hi'))}] | "
                         f"[{pp(iv.get('fixed_lo'))}; {pp(iv.get('fixed_hi'))}] | {pp(ds['median'])} [{pp(ds['min'])}; {pp(ds['max'])}] |")
    L += ["", "Правила при замороженных порогах (те же восемь прогонов):", "",
          "| Правило | FPR | Мера | Значение | 95 % интервал | 45 пар |", "|---|---|---|---|---|---|"]
    for g, d in b["rules"].items():
        for lv, dl in d.items():
            for name, r in dl["main"].items():
                ds = dl["pairs"][name]
                L.append(f"| {g} | {lv} % | {name} | {pp(r.get('value'))} | [{pp(r.get('lo'))}; {pp(r.get('hi'))}] | "
                         f"{pp(ds['median'])} [{pp(ds['min'])}; {pp(ds['max'])}] |")
    return "\n".join(L) + "\n"


def compute(mode: str, n_boot: int) -> dict:
    dev = mode == "dev"
    src = P.Source(STUDY, dev)
    src.verify()
    rules = [r for r in RULES if not (dev and r == "binding")]
    models = [g for g in MODELS if not (dev and g in P.DEV_EXCLUDE)]
    loaded = P.align({g: src.group(g) for g in models + rules}, dev)
    df0 = loaded[models[0]][0][0]
    runs = C.runs_of(df0)
    nm = C.run_name_map(src.ds_dir)
    names = [nm[int(r)] for r in runs]
    main_pair = tuple(sorted(names)[:2]) if dev else MAIN_PAIR   # dev stand-in: the first two validation runs by number
    gen = C.rng(ITEM)
    return dict(runs=names, windows=int(len(df0)), note_auc=NOTE_AUC, A=part_a(loaded, models, df0, runs, gen, n_boot),
                B=part_b(loaded, models, rules, df0, runs, names, main_pair, gen, n_boot))


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--out-dir", default=None, help="write the summary there instead of results/article_d2/posthoc/p07")
    return P.main_flow(ITEM, ap.parse_args(), selfcheck, compute, report)


if __name__ == "__main__":
    sys.exit(main())
