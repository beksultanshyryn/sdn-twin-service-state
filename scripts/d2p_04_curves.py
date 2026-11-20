"""[P] 4 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): curves, AUC, pAUC, FPR by
part of the normal traffic, values by seed. The five time features of the same item are another script (d2p_04t_*).

Studies and their pairs of models "with S, without S" (the study's own pairs; the main models applied to d2ffresh and
d2rfresh are not pairs of those studies):
  d2fresh, d2u: dtcatgard_S / dtcatgard_noS, lowo_S / lowo_noS, hgb_S / hgb_noS;  d2s: dtcatgard_S / dtcatgard_noS,
  lowo_S / lowo_noS;  d2ffresh: dtcatgard_Sf / dtcatgard_noSf;  d2rfresh: dtcatgard_Sr / dtcatgard_noSr and the
  ensembles ens_Sr / ens_noSr (their own curve).
Categories: every attack kind of the series and the kind groups of its opening with more than one kind (floods; a
group of one kind is that kind). Negative windows: all normal; normal outside the flash crowds; only the crowd windows
(series without crowds: only all normal, the second set is the same, the third undefined).
  ROC on a log FPR axis: the curve of a model is the mean over its seeds of the TPR on a common grid of 200 FPR points
      log-uniform in [1e-4, 1]; band: pointwise 95 % bootstrap interval. The ROC of a seed is the binned ROC of
      measures.py (histogram of the logit of 1 - p_0 in measures.SCORE_BINS, measures._cum), the TPR at a grid point by
      the linear interpolation of measures._roc_measures (oracle TPR).
  AUC (full) and pAUC at FPR <= 1 % and <= 0.1 % (measures._roc_measures: area divided by f; full AUC = f of 1), mean
      over the seeds of the AUC values.
  TPR at the actual FPR of 1 % and 0.1 % on the fresh series (tpr_oracle_*): the threshold from all normal windows of
      the fresh series, recomputed in every replicate; descriptive only.
  Actual FPR at the validation thresholds (FPR 1 %, 0.1 %, and the matched cost for the fourth study's models) on the
      normal windows outside the crowds and on the crowd windows (all shapes and by shape), both aggregations.
  Values by seed: TPR of the hypothesis kinds of the study (S1, U1, F2, R1; d2s: the S1 kinds), FPR, alarms on crowds;
      table and figure.
  Slow read in the fourth study at FPR 0.1 %: thresholds of every seed and of the ensembles with the number of normal
      validation windows above them, share of the windows of slow read (and slow HTTP, slow POST) above the threshold by
      seed, quantiles 0.1, 0.25, 0.5, 0.75, 0.9 of 1 - p_0 on those windows, with and without S (point values).
Bootstrap: runs with replacement jointly for all models of a study (replicates without a positive or a negative window
are left out), the seeds of each model independently; 10 000 replicates; default_rng(20261113 + 100 * 4); order: studies
d2fresh, d2u, d2s, d2ffresh, d2rfresh; per study the run draw, then per model (pairs in order, with S first) the seed
draw, the curves (no draws), the FPR at the validation thresholds (all normal, outside the crowds, crowds by shape and
all; levels), the TPR of the hypothesis kinds (levels). Figures (matplotlib, style of ~/DT-CATGARD/scripts/
article_d2_figures.py) in results/article_d2/posthoc/fig/: main text — curves of the kinds of S1, U1, F2, R1 against all
normal windows; supplementary — every category, pair and negative set; values by seed.

--selfcheck: sha256 of the inputs; per_kind (FPR 1 % and 0.1 %), flash_alarms (FPR 1 %) and table fpr_at_fpr1 /
fpr_at_fpr0.1 of every model of the pairs in the five summaries reproduced (among them the slow-read numbers of the
fourth study). Nothing new is computed.
--dev: the same on the validation predictions of the development data (d2dev, d2fdevu, d2rdevu); no tag check.
Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_04_curves.py [--selfcheck | --dev] [--no-figures]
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
import d2f_eval as F  # noqa: E402
from dt_catgard.article import measures as MS  # noqa: E402

ITEM = 4
GRID = np.logspace(-4.0, 0.0, 200)
NBINS = len(MS.SCORE_BINS) - 1
STUDY_ORDER = ("fresh", "d2u", "d2s", "flash", "random")
PAIRS4 = {"fresh": [("dtcatgard_S", "dtcatgard_noS"), ("lowo_S", "lowo_noS"), ("hgb_S", "hgb_noS")],
          "d2u": [("dtcatgard_S", "dtcatgard_noS"), ("lowo_S", "lowo_noS"), ("hgb_S", "hgb_noS")],
          "d2s": [("dtcatgard_S", "dtcatgard_noS"), ("lowo_S", "lowo_noS")],
          "flash": [("dtcatgard_Sf", "dtcatgard_noSf")],
          "random": [("dtcatgard_Sr", "dtcatgard_noSr"), ("ens_Sr", "ens_noSr")]}
GROUPS_OF = {"fresh": C.E.KIND_GROUPS, "d2u": C.U.U_GROUPS, "d2s": C.E.KIND_GROUPS, "flash": F.GROUPS_K,
             "random": C.RE.KINDS}
HYP = {"fresh": ["DDoS:slow_http", "DDoS:http_flood"], "d2u": ["DDoS:slow_post", "DDoS:slow_read"],
       "d2s": ["DDoS:slow_http", "DDoS:http_flood"],
       "flash": ["DDoS:slow_http", "DDoS:http_flood", "DDoS:slow_post", "DDoS:slow_read"],
       "random": ["DDoS:slow_http", "DDoS:slow_post", "DDoS:slow_read"]}
MAIN_FIG = {"fresh": "S1", "d2u": "U1", "flash": "F2", "random": "R1"}
DEV_DATA = {"fresh": "data/d2dev_fig3_1", "flash": "data/d2fdevu_fig3_1", "random": "data/d2rdevu_fig3_1"}
NEGS = ("normal_all", "normal_outside_flash", "flash_only")
QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9)
SLOW = ["DDoS:slow_read", "DDoS:slow_http", "DDoS:slow_post"]
# the same measure in two items (code review of 13.11.2026, section 2): written into the summary as it is
NOTE_D2S_AUC = ("AUC and pAUC on d2s for dtcatgard_S / dtcatgard_noS and lowo_S / lowo_noS are computed here and by "
                "[П] 7 (scripts/d2p_07_d2s.py, part A) with one definition (binned ROC, measures._roc_measures) and two "
                "ways of counting (here float32 histograms, generator of item 4, one run draw per study; there float64, "
                "generator of item 7, a run draw per model): the point values agree to about 1e-7, the intervals "
                "differ. The source of these numbers for the article is [П] 7.")


# --------------------------------------------------------------------------------------------- binned ROC
def bin_index(score: np.ndarray) -> np.ndarray:
    """Bin of the logit of the score in measures.SCORE_BINS, as measures.block_stats."""
    u = np.log(np.clip(score, 1e-7, 1 - 1e-7)) - np.log(np.clip(1.0 - score, 1e-7, 1 - 1e-7))
    return np.clip(np.searchsorted(MS.SCORE_BINS, u, side="right") - 1, 0, NBINS - 1)


def run_hists(sb, run, mask, runs, size) -> np.ndarray:
    """(runs, bins) histogram of the masked windows by run."""
    h = np.bincount(run[mask] * NBINS + sb[mask], minlength=size * NBINS).reshape(size, NBINS)
    return h[runs].astype(np.float32)


def tpr_on_grid(fpr_c: np.ndarray, tpr_c: np.ndarray, grid: np.ndarray = GRID) -> np.ndarray:
    """(rows, len(grid)) TPR at the FPR grid points with the interpolation of measures._roc_measures (oracle TPR):
    j = min(#{fpr_c <= f} - 1, bins - 1), linear between the bin edges j and j + 1."""
    n_rows, n = fpr_c.shape
    off = 2.0 * np.arange(n_rows)[:, None]
    flat = (fpr_c + off).ravel()                       # rows in [0, 1] shifted apart: one sorted array
    cnt = np.searchsorted(flat, (grid[None, :] + off).ravel(), side="right").reshape(n_rows, len(grid))
    cnt -= (np.arange(n_rows) * n)[:, None]
    j = np.minimum(cnt - 1, n - 2)
    r = np.arange(n_rows)[:, None]
    x0, x1, y0, y1 = fpr_c[r, j], fpr_c[r, j + 1], tpr_c[r, j], tpr_c[r, j + 1]
    t = np.where(x1 > x0, (grid[None, :] - x0) / np.maximum(x1 - x0, 1e-12), 0.0)
    return y0 + np.clip(t, 0.0, 1.0) * (y1 - y0)


def roc_stats(fpr_c: np.ndarray, tpr_c: np.ndarray, oracle: bool) -> dict:
    out = {}
    MS._roc_measures(out, fpr_c, tpr_c, "")
    x, y = fpr_c, tpr_c
    st = dict(grid=tpr_on_grid(fpr_c, tpr_c), auc=((x[:, 1:] - x[:, :-1]) * (y[:, 1:] + y[:, :-1]) / 2).sum(axis=1),
              pauc_fpr1=out["pauc_fpr1"], pauc_fpr01=out["pauc_fpr0.1"])
    if oracle:
        st.update(tpr_oracle_fpr1=out["tpr_oracle_fpr1"], tpr_oracle_fpr01=out["tpr_oracle_fpr0.1"])
    return st


SCALARS = ("auc", "pauc_fpr1", "pauc_fpr01", "tpr_oracle_fpr1", "tpr_oracle_fpr01")


def model_curves(dfs, cats: dict, negs: dict, runs, W, cnt) -> dict:
    """Curves and areas of one model: point (mean over the seeds) and the replicates (seeds drawn by cnt (B, S), the
    multiplicity of each seed divided by S, on the run weights W (B, R))."""
    size = int(np.max(runs)) + 1
    B = W.shape[0]
    acc, pts, bad = {}, {}, {}
    neg_tot = {n: None for n in negs}
    for s, df in enumerate(dfs):
        sb = bin_index(1.0 - df["p_0"].to_numpy())
        run = df["run"].to_numpy()
        fpr_rep, fpr_pt, neg_ok = {}, {}, {}
        for n, m in negs.items():
            hn = run_hists(sb, run, m, runs, size)
            fpr_rep[n] = MS._cum(W @ hn)
            fpr_pt[n] = MS._cum(hn.sum(axis=0, keepdims=True))
            neg_ok[n] = (W @ hn.sum(axis=1)) > 0
            neg_tot[n] = int(hn.sum())
        for c, m in cats.items():
            hp = run_hists(sb, run, m, runs, size)
            if hp.sum() == 0:
                continue
            tp = W @ hp
            pos_ok = tp.sum(axis=1) > 0
            tpr_rep = MS._cum(tp)
            tpr_pt = MS._cum(hp.sum(axis=0, keepdims=True))
            for n in negs:
                if neg_tot[n] == 0:
                    continue
                key = (c, n)
                orc = n == "normal_all"
                rep = roc_stats(fpr_rep[n], tpr_rep, orc)
                valid = pos_ok & neg_ok[n]
                pt = roc_stats(fpr_pt[n], tpr_pt, orc)
                if key not in acc:
                    acc[key] = {k: np.zeros((B,) + v.shape[1:]) for k, v in rep.items()}
                    pts[key] = {k: [] for k in rep}
                    bad[key] = ~valid
                w = cnt[:, s]
                for k, v in rep.items():
                    v = np.where(valid.reshape((-1,) + (1,) * (v.ndim - 1)), v, np.nan)
                    acc[key][k] += (w.reshape((-1,) + (1,) * (v.ndim - 1)) * v)
                    pts[key][k].append(pt[k][0])
    out = {}
    for key, a in acc.items():
        r = dict(invalid_replicates=int(bad[key].sum()), seeds=len(pts[key]["auc"]))
        for k, v in a.items():
            p = np.mean(np.stack(pts[key][k]), axis=0)
            if k == "grid":
                r["curve"] = dict(tpr=p.tolist(), lo=np.nanpercentile(v, 2.5, axis=0).tolist(),
                                  hi=np.nanpercentile(v, 97.5, axis=0).tolist())
            else:
                r[k] = dict(value=float(p), lo=float(np.nanpercentile(v, 2.5)), hi=float(np.nanpercentile(v, 97.5)),
                            seeds=[float(x) for x in pts[key][k]])
        out[f"{key[0]}|{key[1]}"] = r
    return out


# --------------------------------------------------------------------------------------------- data
def categories(df, study) -> dict:
    y, v = df["y_true"].to_numpy(), df["variant"].to_numpy()
    present = sorted({int(x) for x in np.unique(v[y != C.NORMAL])})
    cats = {C.VARIANTS[k]: (y != C.NORMAL) & (v == k) for k in present}
    for g, ks in GROUPS_OF[study].items():
        if len(ks) > 1:
            cats[f"group:{g}"] = C.kind_mask(df, ks)
    return cats


def negatives(df, study, ds_dir) -> dict:
    normal = C.normal_mask(df)
    shapes = C.STUDIES[study].shapes
    if not shapes or not (C.flash_masks(df, study, shapes, ds_dir=ds_dir)["all"]).any():
        return {"normal_all": normal}
    fm = C.flash_masks(df, study, C.ALL_SHAPES, ds_dir=ds_dir)["all"]
    return {"normal_all": normal, "normal_outside_flash": normal & ~fm, "flash_only": fm}


def load_model(study, g, dev):
    if not dev:
        return C.load_group(study, g)
    base = C.ENSEMBLES.get(g, g)
    vals = C.sorted_frames(C.load_val(study, base))
    if g in C.ENSEMBLES:
        e, t = C.RE.ensemble(vals, vals, C.absp("data") / C.RC.DATASET)
        return [e], [t]
    return vals, [C.seed_thresholds(v, g) for v in vals]


def levels_of(g):
    return (0.01, 0.001, C.MATCHED) if g in C.RANDOM_GROUPS + list(C.ENSEMBLES) else (0.01, 0.001)


TAG = {0.01: "fpr1", 0.001: "fpr0.1", C.MATCHED: "matched"}


def study_part(study, dev, gen, n_boot) -> dict:
    ds_dir = C.absp(DEV_DATA[study]) if dev else C.dataset_dir(study)
    models = [g for pair in PAIRS4[study] for g in pair]
    if dev:
        models = [g for g in models if "variant" in C.load_val(study, C.ENSEMBLES.get(g, g))[0].columns]
    res = dict(models={}, pairs=[list(p) for p in PAIRS4[study]], hyp=HYP[study])
    W = runs = None
    for g in models:
        dfs, thr = load_model(study, g, dev)
        df0 = dfs[0]
        r_g = C.runs_of(df0)
        if W is None:
            runs = r_g
            W = C.run_weights(gen.integers(0, len(runs), (n_boot, len(runs))), len(runs)).astype(np.float32)
        elif not np.array_equal(r_g, runs):
            raise C.InputMismatch(f"{study} {g}: other runs than the first model of the study")
        S = len(dfs)
        sd = gen.integers(0, S, (n_boot, S))
        cnt = np.stack([(sd == s).sum(axis=1) for s in range(S)], axis=1) / S
        cats, negs = categories(df0, study), negatives(df0, study, ds_dir)
        out = dict(seeds=S, curves=model_curves(dfs, cats, negs, runs, W, cnt), fpr={}, hyp_tpr={},
                   negative_sets=list(negs), categories=list(cats))
        normal = C.normal_mask(df0)
        has_flash = "flash_only" in negs
        shapes = C.STUDIES[study].shapes
        fm = C.flash_masks(df0, study, shapes, ds_dir=ds_dir) if has_flash else {}
        for lv in levels_of(g):
            b = dict(normal_all=C.share_block(dfs, thr, normal, runs, lv, gen, n_boot))
            if has_flash:
                b["normal_outside_flash"] = C.share_block(dfs, thr, negs["normal_outside_flash"], runs, lv, gen, n_boot)
                b["flash"] = {s: C.share_block(dfs, thr, fm[s], runs, lv, gen, n_boot) for s in tuple(shapes) + ("all",)}
            out["fpr"][TAG[lv]] = b
        for lv in levels_of(g):
            out["hyp_tpr"][TAG[lv]] = {k: C.kind_block(dfs, thr, [k], runs, lv, gen, n_boot) for k in HYP[study]}
        res["models"][g] = out
        del dfs
        gc.collect()
    res["runs"] = int(len(runs))
    return res


def slow_read_part(dev) -> dict:
    """Fourth study, FPR 0.1 %: thresholds and validation counts, shares and score quantiles on the slow kinds."""
    out = {}
    for g in ("dtcatgard_Sr", "ens_Sr", "dtcatgard_noSr", "ens_noSr"):
        base = C.ENSEMBLES.get(g, g)
        vals = C.sorted_frames(C.load_val("random", base))
        vframes = [C.ensemble_val(vals)] if g in C.ENSEMBLES else vals
        dfs, thr = load_model("random", g, dev)
        rows = []
        for s, (df, t, v) in enumerate(zip(dfs, thr, vframes)):
            vnorm = C.normal_mask(v)
            row = dict(seed=s, threshold_fpr01=float(t[0.001]), val_normal_windows=int(vnorm.sum()),
                       val_normal_above=int((vnorm & ((1.0 - v["p_0"].to_numpy()) > t[0.001])).sum()), kinds={})
            score = 1.0 - df["p_0"].to_numpy()
            runs = C.runs_of(df)
            for k in SLOW:
                m = C.kind_mask(df, [k])
                if not m.any():
                    row["kinds"][k] = None
                    continue
                M = C.run_matrix([df], [t], [k], 0.001, runs)
                row["kinds"][k] = dict(windows=int(m.sum()), share_above_pooled=float((score[m] > t[0.001]).mean()),
                                       share_above_run_measure=float(np.nanmean(M[0])),
                                       quantiles={str(q): float(np.quantile(score[m], q)) for q in QUANTILES})
            rows.append(row)
        out[g] = rows
        del dfs
        gc.collect()
    return out


# --------------------------------------------------------------------------------------------- figures
BLUE, ORANGE = "#2a78d6", "#eb6834"          # palette of ~/DT-CATGARD/scripts/article_d2_figures.py
INK, INK2, GRIDC = "#0b0b0b", "#52514e", "#e4e3df"


def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 8,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "axes.linewidth": 0.6,
        "xtick.color": INK2, "ytick.color": INK, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight",
        "legend.frameon": False, "pdf.fonttype": 42})
    return plt


def _save(plt, fig, name, fig_dir):
    fig_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(fig_dir / f"{name}.{ext}")
    plt.close(fig)


def _roc_panel(ax, curves: list, title: str):
    """curves: [(curve dict, colour, linestyle, label)]."""
    for cv, col, ls, lab in curves:
        if cv is None:
            continue
        c = cv["curve"]
        ax.fill_between(GRID, c["lo"], c["hi"], color=col, alpha=0.15, lw=0)
        ax.plot(GRID, c["tpr"], color=col, ls=ls, lw=1.2, label=lab)
    ax.set_xscale("log")
    ax.set_xlim(1e-4, 1)
    ax.set_xticks([1e-4, 1e-3, 1e-2, 1e-1, 1.0])
    ax.set_xticklabels(["10⁻⁴", "", "10⁻²", "", "1"])
    ax.xaxis.set_minor_locator(__import__("matplotlib").ticker.NullLocator())
    ax.set_ylim(0, 1.01)
    ax.grid(color=GRIDC, lw=0.5)
    ax.set_axisbelow(True)
    ax.set_title(title, fontsize=8, color=INK)


def _legend(axes, fontsize=6.5):
    """Legend on the first panel that has labelled curves (a panel of an absent kind stays empty)."""
    for ax in axes:
        if ax.get_legend_handles_labels()[0]:
            ax.legend(loc="lower right", fontsize=fontsize)
            return


def figures(res: dict, fig_dir: Path, tag: str = "") -> list:
    plt = _style()
    made = []
    for study, hyp_name in MAIN_FIG.items():
        if study not in res["studies"]:
            continue
        s = res["studies"][study]
        pairs = [p for p in s["pairs"] if p[0] in s["models"] and p[1] in s["models"]]
        main_pairs = pairs[:2] if study == "random" else pairs[:1]
        fig, axes = plt.subplots(len(main_pairs), len(HYP[study]), figsize=(1.75 * len(HYP[study]) + 0.4,
                                                                           2.0 * len(main_pairs) + 0.4),
                                 squeeze=False, sharey=True, sharex=True, gridspec_kw={"hspace": 0.35, "wspace": 0.18})
        for i, (a, b) in enumerate(main_pairs):
            for j, k in enumerate(HYP[study]):
                key = f"{k}|normal_all"
                _roc_panel(axes[i, j], [(s["models"][a]["curves"].get(key), BLUE, "-", f"{a} (с S)"),
                                        (s["models"][b]["curves"].get(key), ORANGE, "--", f"{b} (без S)")],
                           f"{k.split(':')[1]}" + (" — ансамбли" if a.startswith("ens") else ""))
                if i == len(main_pairs) - 1:
                    axes[i, j].set_xlabel("FPR (лог.)")
            axes[i, 0].set_ylabel("TPR")
            _legend(axes[i])
        fig.suptitle(f"{hyp_name}: {study}, отрицательные — все нормальные окна (post hoc)", fontsize=8.5, color=INK)
        name = f"p04_roc_{hyp_name}{tag}"
        _save(plt, fig, name, fig_dir)
        made.append(name)
    for study, s in res["studies"].items():                  # supplementary: every category, pair, negative set
        for a, b in s["pairs"]:
            if a not in s["models"] or b not in s["models"]:
                continue
            for n in s["models"][a]["negative_sets"]:
                cats = [c for c in s["models"][a]["categories"] if f"{c}|{n}" in s["models"][a]["curves"]]
                if not cats:
                    continue
                ncol = min(5, len(cats))
                nrow = int(np.ceil(len(cats) / ncol))
                fig, axes = plt.subplots(nrow, ncol, figsize=(1.6 * ncol + 0.3, 1.7 * nrow + 0.5), squeeze=False,
                                         sharey=True, sharex=True, gridspec_kw={"hspace": 0.45, "wspace": 0.18})
                for idx, c in enumerate(cats):
                    ax = axes[idx // ncol, idx % ncol]
                    _roc_panel(ax, [(s["models"][a]["curves"].get(f"{c}|{n}"), BLUE, "-", f"{a}"),
                                    (s["models"][b]["curves"].get(f"{c}|{n}"), ORANGE, "--", f"{b}")],
                               c.replace("FlowTableSaturation", "FTS").replace("ControlPlaneFlood", "CPF")
                               .replace("PolicyViolation", "PV"))
                    ax.tick_params(labelsize=6)
                for idx in range(len(cats), nrow * ncol):
                    axes[idx // ncol, idx % ncol].axis("off")
                _legend(axes.ravel(), fontsize=6)
                fig.suptitle(f"{study}: {a} / {b}, отрицательные — {n} (post hoc; ось FPR логарифмическая)",
                             fontsize=8, color=INK)
                name = f"p04_supp_roc_{study}_{a}_{n}{tag}"
                _save(plt, fig, name, fig_dir)
                made.append(name)
    studies = [st for st in ("fresh", "d2u", "d2s", "flash", "random") if st in res["studies"]]
    fig, axes = plt.subplots(len(studies), 1, figsize=(6.9, 1.7 * len(studies) + 0.4), squeeze=False,
                             gridspec_kw={"hspace": 0.6})
    rng_j = np.random.default_rng(0)                          # jitter of the dots only
    for i, st in enumerate(studies):
        ax = axes[i, 0]
        s = res["studies"][st]
        a, b = s["pairs"][0]
        xt, xl = [], []
        x = 0
        for k in HYP[st] + ["FPR вся норма", "тревоги на толпах"]:
            if k == "тревоги на толпах" and not any(
                    "flash" in s["models"][g]["fpr"]["fpr1"] for g in (a, b) if g in s["models"]):
                continue                                    # a series without flash crowds
            for g, col, mk, dx in ((a, BLUE, "o", -0.15), (b, ORANGE, "s", 0.15)):
                if g not in s["models"]:
                    continue
                m = s["models"][g]
                if k in HYP[st]:
                    vals = m["hyp_tpr"]["fpr1"][k]["seeds"]
                elif k == "FPR вся норма":
                    vals = m["fpr"]["fpr1"]["normal_all"]["seeds"]["pooled"]
                else:
                    if "flash" not in m["fpr"]["fpr1"]:
                        continue
                    vals = m["fpr"]["fpr1"]["flash"]["all"]["seeds"]["per_run"]
                vals = [v for v in vals if v is not None]
                ax.scatter(x + dx + rng_j.uniform(-0.05, 0.05, len(vals)), [100 * v for v in vals], s=10, marker=mk,
                           color=col, edgecolor="white", linewidth=0.4, zorder=3,
                           label=(f"{g}" if (k == HYP[st][0]) else None))
            xt.append(x)
            xl.append(k.split(":")[-1])
            x += 1
        ax.set_xticks(xt)
        ax.set_xticklabels(xl, fontsize=6.5)
        ax.set_ylim(-3, 103)
        ax.set_ylabel(f"{st}, %", fontsize=7)
        ax.grid(axis="y", color=GRIDC, lw=0.5)
        ax.set_axisbelow(True)
        ax.legend(loc="center left", fontsize=6, bbox_to_anchor=(1.01, 0.5))
    fig.suptitle("Значения по seed при пороге FPR 1 % валидации (post hoc)", fontsize=8.5, color=INK)
    _save(plt, fig, f"p04_seeds{tag}", fig_dir)
    made.append(f"p04_seeds{tag}")
    return made


# --------------------------------------------------------------------------------------------- selfcheck, main
def selfcheck() -> C.Check:
    chk = C.Check("[P] 4: per_kind, flash_alarms, table fpr of the models of the pairs (five summaries)")
    for study in STUDY_ORDER:
        C.verify_frozen(study)
        pub = C.published(study)
        lk = {0.01: "0.01", 0.001: "0.001"} if study == "random" else {0.01: "1", 0.001: "0.1"}
        ref = None
        for g in [g for pair in PAIRS4[study] for g in pair]:
            dfs, thr = C.load_group(study, g)
            ref = C.check_same_windows({g: dfs}, ref)
            df0 = dfs[0]
            runs = C.runs_of(df0)
            for lv, key in lk.items():
                for k in HYP[study]:
                    pk = k.split(":")[1] if study == "random" else k
                    M = C.run_matrix(dfs, thr, [k], lv, runs)
                    ok = ~np.isnan(M[0])
                    chk.close(f"{study} per_kind {g} {key} {pk}", float(M[:, ok].mean()), pub["per_kind"][g][key][pk]["value"],
                              1e-12)
            normal = C.normal_mask(df0)
            for lv, key in ((0.01, "fpr_at_fpr1"), (0.001, "fpr_at_fpr0.1")):
                num, den = C.count_matrix(dfs, thr, normal, runs, lv)
                chk.close(f"{study} table {g} {key}", float(np.mean(num.sum(1) / den.sum())), pub["table"][g][key]["value"],
                          1e-10)
            if C.STUDIES[study].shapes:
                fm = C.flash_masks(df0, study)
                keys = {"d2u": {"flash_crowd": None}, "flash": {"flash_crowd": "flash_crowd", "flash_half": "flash_half",
                                                                 "all": "both"},
                        "random": {s: s for s in tuple(C.RC.FLASH_SHAPES) + ("all",)}}[study]
                for mk, pk in keys.items():
                    M = C.mask_matrix(dfs, thr, fm[mk], runs, 0.01)
                    ok = ~np.isnan(M[0])
                    want = pub["flash_alarms"][g] if pk is None else pub["flash_alarms"][pk][g]
                    chk.close(f"{study} flash_alarms {mk} {g}", float(M[:, ok].mean()), want["value"], 1e-12)
            del dfs
            gc.collect()
    return chk


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args()
    t_start = time.time()
    if a.selfcheck:
        C.drop_summary(ITEM)                     # no result of an earlier run stays if this one fails
        chk = selfcheck()
        C.write_summary(ITEM, dict(selfcheck=chk.result()), md=chk.md(), name="selfcheck", mode="selfcheck")
        print(chk.md()[:2500])
        chk.raise_if_failed()
        print(f"selfcheck passed in {time.time() - t_start:.0f} s")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    pre = None if a.dev else selfcheck()   # plan, section 1: published numbers first, stop on a difference
    if pre is not None:
        pre.raise_if_failed()
    for study in STUDY_ORDER:
        C.verify_frozen(study)
    gen = C.rng(ITEM)
    order = [st for st in STUDY_ORDER if (not a.dev or st in DEV_DATA)]
    res = dict(grid=GRID.tolist(), studies={}, source="validation predictions of the development data (--dev)" if a.dev
               else "fresh series", pairs=PAIRS4, hypothesis_kinds=HYP, note_d2s_auc=NOTE_D2S_AUC)
    for st in order:
        t0 = time.time()
        res["studies"][st] = study_part(st, a.dev, gen, a.boot)
        res["studies"][st]["seconds"] = time.time() - t0
        print(f"{st}: {time.time() - t0:.0f} s", flush=True)
    res["slow_read_fpr01"] = slow_read_part(a.dev)
    res["seconds"] = time.time() - t_start
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    if not a.no_figures:
        res["figures"] = figures(res, C.FIG, tag="_dev" if a.dev else "")
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res)[:3000])
    return 0


def report(o: dict) -> str:
    f3 = lambda d: "—" if d is None or d.get("value") is None else f"{d['value']:.3f} [{d['lo']:.3f}; {d['hi']:.3f}]"  # noqa
    pc = lambda d: "—" if d is None or d.get("value") is None else (  # noqa: E731
        f"{100 * d['value']:.2f} [{100 * d['lo']:.2f}; {100 * d['hi']:.2f}]")
    L = ["# [П] 4. Кривые, AUC, pAUC, FPR по частям нормы, значения по seed (post hoc)", "",
         f"Источник: {o['source']}. Кривые — `summary.json` (сетка из 200 точек FPR) и рисунки `fig/p04_*`. AUC и pAUC "
         "(площадь/f) — средние по seed, 95 % интервал; TPR при фактической FPR свежей серии (оракул) — только описательно.", ""]
    for st, s in o["studies"].items():
        L += [f"## `{st}` (прогонов {s['runs']})", ""]
        if st == "d2s":
            L += ["AUC и pAUC на `d2s` для пар dtcatgard и lowo считает и [П] 7 (то же определение, другой способ счёта: точечные "
                  "значения совпадают примерно до 1e-7, интервалы разные). Источник этих чисел для статьи — [П] 7 "
                  "(`summary.json`, `note_d2s_auc`).", ""]
        L += ["| Модель | Категория | Отрицательные | AUC | pAUC 1 % | pAUC 0,1 % | TPR при факт. FPR 1 % | TPR при факт. FPR 0,1 % |",
              "|---|---|---|---|---|---|---|---|"]
        for g, m in s["models"].items():
            for key, r in m["curves"].items():
                c, n = key.split("|")
                L.append(f"| {g} | {c} | {n} | {f3(r.get('auc'))} | {f3(r.get('pauc_fpr1'))} | {f3(r.get('pauc_fpr01'))} | "
                         f"{pc(r.get('tpr_oracle_fpr1'))} | {pc(r.get('tpr_oracle_fpr01'))} |")
        L += ["", "Фактическая FPR при порогах валидации, % (по окнам / по прогонам):", "",
              "| Модель | Порог | вся норма | норма вне толп | толпы (все формы) |", "|---|---|---|---|---|"]
        for g, m in s["models"].items():
            for lv, b in m["fpr"].items():
                nf = b.get("normal_outside_flash")
                fl = b.get("flash", {}).get("all")
                L.append(f"| {g} | {lv} | {pc(b['normal_all']['pooled'])} / {pc(b['normal_all']['per_run'])} | "
                         f"{pc(nf['pooled']) + ' / ' + pc(nf['per_run']) if nf else '—'} | "
                         f"{pc(fl['pooled']) + ' / ' + pc(fl['per_run']) if fl else '—'} |")
        L += ["", "TPR видов гипотез, % (среднее по seed; значения seed — `summary.json`):", "",
              "| Модель | Порог | " + " | ".join(s["hyp"]) + " |", "|---|---|" + "---|" * len(s["hyp"])]
        for g, m in s["models"].items():
            for lv, d in m["hyp_tpr"].items():
                L.append(f"| {g} | {lv} | " + " | ".join(pc(d[k]) for k in s["hyp"]) + " |")
        L += ["", "Значения по seed при пороге FPR 1 %, %: TPR видов гипотез, FPR (вся норма, по окнам), тревоги на толпах "
              "(по прогонам):", "", "| Модель | seed | " + " | ".join(s["hyp"]) + " | FPR | тревоги на толпах |",
              "|---|---|" + "---|" * (len(s["hyp"]) + 2)]
        p1 = lambda x: "—" if x is None else f"{100 * x:.2f}"   # noqa: E731
        for g, m in s["models"].items():
            b = m["fpr"]["fpr1"]
            for i in range(m["seeds"]):
                fl = b["flash"]["all"]["seeds"]["per_run"][i] if "flash" in b else None
                L.append(f"| {g} | {i} | " + " | ".join(p1(m["hyp_tpr"]["fpr1"][k]["seeds"][i]) for k in s["hyp"]) +
                         f" | {p1(b['normal_all']['seeds']['pooled'][i])} | {p1(fl)} |")
        L.append("")
    L += ["## Медленное чтение и другие медленные виды, четвёртое исследование, FPR 0,1 %", "",
          "| Модель | seed | порог | нормальных окон валидации выше / всего | вид | доля окон выше (по окнам) | "
          "мера прогона | квантили 1 − p_0 (0,1; 0,25; 0,5; 0,75; 0,9) |", "|---|---|---|---|---|---|---|---|"]
    for g, rows in o["slow_read_fpr01"].items():
        for r in rows:
            for k, d in r["kinds"].items():
                if d is None:
                    continue
                q = "; ".join(f"{d['quantiles'][str(x)]:.4g}" for x in QUANTILES)
                L.append(f"| {g} | {r['seed']} | {r['threshold_fpr01']:.6g} | {r['val_normal_above']} / {r['val_normal_windows']} | "
                         f"{k} | {100 * d['share_above_pooled']:.2f} | {100 * d['share_above_run_measure']:.2f} | {q} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
