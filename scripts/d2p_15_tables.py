"""[P] 15 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): additions to the tables.

  S5 upper bound: the 95th percentile of delta* of S5, from the replicates of the opening (the first three calls of
      default_rng(0) of scripts/d2_eval.py repeated); every saved number of S1 and S5 is checked first.
  thresholds: FPR 1 % and 0.1 % (and the matched cost in the fourth study) of every model and seed of all studies and of
      the ensembles of the fourth, with the number of normal windows and flash-crowd windows of validation (and how many
      of them are above each threshold); the frozen thresholds of the rules with their counts. Development data only.
      The validation data set is named by the freeze entries: the stock-server model (group article), validated on
      stand_v2_fig3_1 of the main repository, is labelled so and has no crowd counts (None).
  episodes by kind: intervals of episodes_per_kind (share of the episodes of a kind with at least half of their windows
      called an attack, d2_eval.episodes_per_kind; mean over the seeds) in the three summaries that hold it (d2fresh,
      d2u, d2ffresh), two-level bootstrap: runs with replacement (episodes pooled over the drawn runs), then the seeds.
  visibility: intervals of the AUC of every feature of channel S (d2_eval.visibility / d2u_eval.visibility, repeated as
      they are: the victim's ticks of the episodes of a kind group against the same host's normal ticks of the same run,
      added once per episode) by bootstrap over the runs, in all four studies and d2s. A replicate is the AUC of the
      concatenation of the drawn runs' parts (Mann-Whitney U from the run-by-run matrix of pair counts, ties 1/2).
Generator default_rng(20261113 + 100 * 15), 10 000 replicates; order: episodes (d2fresh, d2u, d2ffresh; groups and kinds
in the order of the summaries), then visibility (d2fresh, d2u, d2s, d2ffresh, d2rfresh; groups, features).

--selfcheck: sha256 of the inputs; S1 and S5 reproduced exactly; episodes_per_kind point values of every group and kind
of the three summaries; visibility of all five series by the functions of the openings (exactly) and by the run-matrix
AUC used for the intervals; ensemble thresholds of the fourth study. Nothing new is computed.
--dev: episodes on the validation predictions and visibility on the development data sets (d2dev, d2fdevu, d2rdevu);
no tag check. Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_15_tables.py [--selfcheck | --dev]
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402
import d2f_eval as F  # noqa: E402

ITEM = 15
EP_STUDIES = ("fresh", "d2u", "flash")
VIS = {"fresh": C.E.KIND_GROUPS, "d2u": C.U.U_GROUPS, "d2s": C.U.S_GROUPS, "flash": F.GROUPS_K, "random": C.RE.KINDS}
DEV_VIS = {"fresh": ("data/d2dev_fig3_1", C.E.KIND_GROUPS), "flash": ("data/d2fdevu_fig3_1", F.GROUPS_K),
           "random": ("data/d2rdevu_fig3_1", C.RE.KINDS)}


# --------------------------------------------------------------------------------------------- episodes by kind
def episode_counts(dfs, runs):
    """{kind index: (num (seeds, runs) detected episodes, den (runs,) episodes)} with the definition of
    d2_eval.episodes_per_kind (blocks of measures.blocks_of; detected = at least half of the windows called an attack)."""
    out = {}
    size = int(np.max(runs)) + 1
    block, _ = C.blocks_of(dfs[0])
    y, v, run = dfs[0]["y_true"].to_numpy(), dfs[0]["variant"].to_numpy(), dfs[0]["run"].to_numpy()
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    run_of_block = run[first]
    kinds = np.unique(v[y != C.NORMAL])
    blocks_of_kind = {int(kv): np.unique(block[(v == kv) & (y != C.NORMAL)]) for kv in kinds}
    for kv, b in blocks_of_kind.items():
        den = np.bincount(run_of_block[b], minlength=size)[runs].astype(float)
        out[kv] = [np.zeros((len(dfs), len(runs))), den]
    for s, df in enumerate(dfs):
        if not np.array_equal(C.blocks_of(df)[0], block):
            raise C.InputMismatch("blocks differ between seeds")
        called = (df["y_pred"].to_numpy() != C.NORMAL).astype(float)
        share = np.bincount(block, weights=called) / np.bincount(block)
        for kv, b in blocks_of_kind.items():
            det = (share[b] >= 0.5).astype(float)
            out[kv][0][s] = np.bincount(run_of_block[b], weights=det, minlength=size)[runs]
    return out


def episodes_part(study: str, dev: bool, gen, n_boot: int) -> dict:
    groups = C.all_groups(study)
    res = {}
    for g in groups:
        if dev:
            if g in C.BASES or "variant" not in C.load_val(study, g)[0].columns:
                continue                 # rules have no validation predictions; the boosting's have no kind column
            dfs = C.sorted_frames(C.load_val(study, g))
        else:
            dfs = C.load_preds(study, g)
        runs = C.runs_of(dfs[0])
        res[g] = {}
        for kv, (num, den) in episode_counts(dfs, runs).items():
            res[g][C.VARIANTS[kv]] = C.boot_pooled(num, den, gen, n_boot)
        del dfs
        gc.collect()
    return res


# --------------------------------------------------------------------------------------------- visibility
def light_dataset(ds_dir) -> SimpleNamespace:
    """The arrays that d2_eval.visibility / d2u_eval.visibility read, straight from ticks.npz."""
    d = C.absp(ds_dir)
    z = np.load(d / "ticks.npz")
    return SimpleNamespace(meta=json.loads((d / "meta.json").read_text()), run_id=z["run_id"], tick=z["tick"],
                           labels=z["labels"], service_x=z["service_x"], service_mask=z["service_mask"])


def visibility_parts(ds, groups: dict) -> dict:
    """{group: {feature index: [(positives, negatives) per run]}} with the selection of d2u_eval.visibility (the same
    as d2_eval.visibility): DDoS episodes with a victim among the nodes, ticks of the victim inside [start, end) by the
    tick end time, the victim's normal ticks of the run added once per episode; masked values dropped."""
    names = ds.meta["node_names"]
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    nf = len(C.SERVICE_FEATURE_NAMES)
    parts = {g: {j: [] for j in range(nf)} for g in groups}
    for k, rd in enumerate(ds.meta["run_dirs"]):
        rows = np.flatnonzero(ds.run_id == run_ids[k])
        C.record_input(Path(rd) / "scenario.jsonl")
        ev = [json.loads(x) for x in open(Path(rd) / "scenario.jsonl", encoding="utf-8") if x.strip()]   # file order
        t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
        ends = {e["id"]: float(e["t"]) for e in ev if e["event"] == "attack_end"}
        t_end = t0 + (ds.tick[rows].astype(np.float64) + 1.0) * 0.1
        normal = rows[ds.labels[rows] == C.NORMAL]
        acc = {g: {j: ([], []) for j in range(nf)} for g in groups}
        for e in ev:
            if e["event"] != "attack_start" or e.get("class") != "DDoS" or e.get("victim") not in names:
                continue
            kind = f"DDoS:{(e.get('params') or {}).get('kind')}"
            g = next((g for g, ks in groups.items() if kind in ks), None)
            if g is None or e["id"] not in ends:
                continue
            h = names.index(e["victim"])
            inside = rows[(t_end >= float(e["t"])) & (t_end < ends[e["id"]])]
            for j in range(nf):
                acc[g][j][0].append(ds.service_x[inside, h, j][ds.service_mask[inside, h, j]])
                acc[g][j][1].append(ds.service_x[normal, h, j][ds.service_mask[normal, h, j]])
        for g in groups:
            for j in range(nf):
                p, n = acc[g][j]
                if p or n:
                    parts[g][j].append((np.concatenate(p) if p else np.array([], np.float32),
                                        np.concatenate(n) if n else np.array([], np.float32)))
    return parts


def pair_matrix(runs_parts) -> tuple:
    """(U (K, K) with U[a, b] = sum over the positives of run a and the negatives of run b of [x > y] + 1/2 [x == y],
    P (K,), N (K,))."""
    K = len(runs_parts)
    pos = [p for p, _ in runs_parts]
    P = np.array([len(p) for p in pos], float)
    N = np.array([len(n) for _, n in runs_parts], float)
    allp = np.concatenate(pos) if K else np.array([])
    lab = np.repeat(np.arange(K), P.astype(int))
    U = np.zeros((K, K))
    for b, (_, n) in enumerate(runs_parts):
        if not len(n) or not len(allp):
            continue
        ns = np.sort(n)
        lt = np.searchsorted(ns, allp, side="left")
        le = np.searchsorted(ns, allp, side="right")
        U[:, b] = np.bincount(lab, weights=lt + 0.5 * (le - lt), minlength=K)
    return U, P, N


def auc_from(U, P, N, w=None):
    if w is None:
        den = P.sum() * N.sum()
        return None if den == 0 else float(U.sum() / den)
    num = np.einsum("bi,ij,bj->b", w, U, w)
    den = (w @ P) * (w @ N)
    return np.where(den > 0, num / np.maximum(den, 1e-300), np.nan)


def visibility_part(ds, groups: dict, gen, n_boot: int, boot: bool) -> dict:
    parts = visibility_parts(ds, groups)
    out = {}
    for g in groups:
        out[g] = {}
        for j, f in enumerate(C.SERVICE_FEATURE_NAMES):
            rp = parts[g][j]
            U, P, N = pair_matrix(rp)
            pt = auc_from(U, P, N)
            r = dict(value=pt, runs=len(rp), positives=int(P.sum()), negatives=int(N.sum()))
            if boot and pt is not None:
                rr = gen.integers(0, len(rp), (n_boot, len(rp)))
                reps = auc_from(U, P, N, C.run_weights(rr, len(rp)))
                r.update(lo=float(np.nanpercentile(reps, 2.5)), hi=float(np.nanpercentile(reps, 97.5)))
            out[g][f] = r
    return out


# --------------------------------------------------------------------------------------------- thresholds
def val_source(study: str, g: str):
    """(label, data set directory or None) of the validation of a model group, by the paths of its freeze entries
    (<runs>/<data set>/<model>/seed_XX/val_predictions.csv). The stock-server model (group article) was validated on
    stand_v2_fig3_1 of the main repository: it is labelled so, and no flash-crowd masks are built for it (no data set of
    it in this tree, no crowds in it)."""
    vp = C.absp(C.entries(study)[g][0]["val"])
    name = vp.parents[2].name
    if not vp.is_relative_to(C.ROOT):
        return f"{name} (основной репозиторий; предсказания валидации — {vp.parents[2]})", None
    if name != Path(C.VAL_DATASET[g]).name:
        raise C.InputMismatch(f"{g}: validation predictions of {name}, not of {C.VAL_DATASET[g]}")
    return C.VAL_DATASET[g], C.val_dataset(g)


def thresholds_part() -> dict:
    out = {}
    seen = set()
    for study in ("fresh", "flash", "random"):
        for g in C.model_groups(study):
            if g in seen:
                continue
            seen.add(g)
            label, ds = val_source(study, g)
            rows = []
            for k, v in enumerate(C.load_val(study, g)):
                t = C.seed_thresholds(v, g)
                rows.append(threshold_row(k, v, t, ds))
            out[g] = dict(val_dataset=label, seeds=rows)
    for e, g in C.ENSEMBLES.items():
        vals = C.load_val("random", g)
        ve = C.ensemble_val(vals)
        out[e] = dict(val_dataset=C.VAL_DATASET[e], seeds=[threshold_row(0, ve, C.seed_thresholds(ve, g),
                                                                         C.val_dataset(g))])
    fz = C.freeze_manifest("random")
    out["rules"] = dict(bases_thresholds=fz["bases_thresholds"]["values"], rule_thresholds=fz["rule_thresholds"]["values"])
    return out


def threshold_row(k, v, t, ds) -> dict:
    """Threshold row of one seed; ds: the data set of the validation windows (their flash crowds), None for a validation
    outside this tree (then the crowd counts are None)."""
    normal = C.normal_mask(v)
    fm = None
    if ds is not None:
        C.record_scenarios(v, ds)
        fm = C.RC.flash_masks(v, ds, C.ALL_SHAPES)
    score = 1.0 - v["p_0"].to_numpy()
    row = dict(seed=k, val_windows=int(len(v)), val_normal_windows=int(normal.sum()),
               val_runs=int(len(np.unique(v["run"].to_numpy()))),
               val_flash_windows=None if fm is None else {s: int(fm[s].sum()) for s in C.ALL_SHAPES + ("all",)},
               val_flash_windows_train_shapes=None if fm is None else int((fm["flash_crowd"] | fm["flash_sessions"]).sum()))
    for lv, key in ((0.01, "fpr1"), (0.001, "fpr0.1"), (C.MATCHED, "matched")):
        if lv not in t:
            continue
        row[key] = dict(threshold=float(t[lv]), normal_above=int((normal & (score > t[lv])).sum()),
                        flash_above=None if fm is None else int((fm["all"] & (score > t[lv])).sum()))
    return row


# --------------------------------------------------------------------------------------------- main
def selfcheck(n_boot: int) -> C.Check:
    chk = C.Check("[P] 15: S1, S5, episodes_per_kind, visibility, ensemble thresholds")
    for st in C.STUDIES:
        C.verify_frozen(st)
    C.check_s1_s5(chk, C.s1_s5_replay(n_boot))
    for study in EP_STUDIES:
        pub = C.published(study)["episodes_per_kind"]
        for g in C.all_groups(study):
            dfs = C.load_preds(study, g)
            for kv, (num, den) in episode_counts(dfs, C.runs_of(dfs[0])).items():
                k = C.VARIANTS[kv]
                chk.close(f"{study} episodes_per_kind {g} {k}", float(np.mean(num.sum(1) / den.sum())), pub[g][k], 1e-12)
            del dfs
            gc.collect()
    for study, groups in VIS.items():
        ds = light_dataset(C.STUDIES[study].fresh)
        pub = C.published(study)["visibility"]
        fn = C.E.visibility(ds) if study == "fresh" else C.U.visibility(ds, groups)
        mine = visibility_part(ds, groups, None, n_boot, boot=False)
        for g in groups:
            for f in C.SERVICE_FEATURE_NAMES:
                chk.close(f"{study} visibility {g} {f} (function of the opening)", fn[g][f], pub[g][f], 0.0)
                chk.close(f"{study} visibility {g} {f} (run-matrix AUC)", mine[g][f]["value"], pub[g][f], 1e-9)
        del ds
        gc.collect()
    pub = C.published("random")["ensemble_thresholds"]
    for e, g in C.ENSEMBLES.items():
        ve = C.ensemble_val(C.load_val("random", g))
        t = C.seed_thresholds(ve, g)
        for lv, key in ((0.01, "0.01"), (0.001, "0.001"), (C.MATCHED, "matched")):
            chk.close(f"ensemble threshold {e} {key}", t[lv], pub[e][key], 0.0)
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
        print(chk.md()[:3000])
        chk.raise_if_failed()
        print(f"selfcheck passed in {time.time() - t_start:.0f} s")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    pre = None if a.dev else selfcheck(a.boot)   # plan, section 1: published numbers first, stop on a difference
    if pre is not None:
        pre.raise_if_failed()
    for st in C.STUDIES:
        C.verify_frozen(st)
    res = dict(source="development data (--dev)" if a.dev else "fresh series")
    res["thresholds"] = thresholds_part()
    if not a.dev:
        rep = C.s1_s5_replay(a.boot)
        chk = C.Check("S1/S5 before the S5 bound")
        C.check_s1_s5(chk, rep)
        chk.raise_if_failed()
        res["S5_upper_one_sided_95"] = dict(value=rep["S5"]["upper_one_sided_95"], delta=rep["S5"]["delta"],
                                            lo=rep["S5"]["lo"], hi=rep["S5"]["hi"],
                                            lower_one_sided_95=rep["S5"]["lower_one_sided_95"], runs=rep["S5"]["runs"],
                                            source="replicates of the opening (default_rng(0), scripts/d2_eval.py)")
    gen = C.rng(ITEM)
    res["episodes_per_kind"] = {st: episodes_part(st, a.dev, gen, a.boot) for st in EP_STUDIES}
    res["visibility"] = {}
    if a.dev:
        for name, (d, groups) in DEV_VIS.items():
            res["visibility"][name] = visibility_part(light_dataset(d), groups, gen, a.boot, boot=True)
    else:
        for study, groups in VIS.items():
            ds = light_dataset(C.STUDIES[study].fresh)
            res["visibility"][study] = visibility_part(ds, groups, gen, a.boot, boot=True)
            del ds
            gc.collect()
    res["seconds"] = time.time() - t_start
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res)[:4000])
    return 0


def report(o: dict) -> str:
    pc = lambda d: "—" if d is None or d.get("value") is None else (   # noqa: E731
        f"{100 * d['value']:.1f} [{100 * d['lo']:.1f}; {100 * d['hi']:.1f}]" if d.get("lo") is not None
        else f"{100 * d['value']:.1f}")
    au = lambda d: "—" if d is None or d.get("value") is None else (   # noqa: E731
        f"{d['value']:.3f} [{d['lo']:.3f}; {d['hi']:.3f}]" if d.get("lo") is not None else f"{d['value']:.3f}")
    L = ["# [П] 15. Дополнения таблиц, post hoc", "", f"Источник: {o['source']}.", ""]
    if "S5_upper_one_sided_95" in o:
        s = o["S5_upper_one_sided_95"]
        L += ["## S5: верхняя односторонняя 95 % граница", "",
              f"Разность {100 * s['delta']:.2f} п. п. [{100 * s['lo']:.2f}; {100 * s['hi']:.2f}], нижняя граница "
              f"{100 * s['lower_one_sided_95']:.2f}, **верхняя граница {100 * s['value']:.2f} п. п.** (те же повторы, что при "
              "вскрытии).", ""]
    L += ["## Пороги по моделям и seed (валидация, данные разработки)", "",
          "| Модель | Набор валидации | seed | нормальных окон | окон толп (все формы) | FPR 1 %: порог | выше: норма / толпы | "
          "FPR 0,1 %: порог | выше: норма / толпы | равная цена: порог | выше: норма / толпы |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, d in o["thresholds"].items():
        if g == "rules":
            continue
        for r in d["seeds"]:
            def th(key):
                if key not in r:
                    return "— | —"
                x = r[key]
                return f"{x['threshold']:.6g} | {x['normal_above']} / {'—' if x['flash_above'] is None else x['flash_above']}"
            fw = "—" if r["val_flash_windows"] is None else r["val_flash_windows"]["all"]
            L.append(f"| {g} | {d['val_dataset']} | {r['seed']} | {r['val_normal_windows']} | {fw} | "
                     f"{th('fpr1')} | {th('fpr0.1')} | {th('matched')} |")
    L += ["", f"Правила (пороги замороженные): `{json.dumps(o['thresholds']['rules'], ensure_ascii=False)}`", "",
          "## Доля найденных эпизодов по видам (не меньше половины окон названы атакой), %, двухуровневый бутстреп", ""]
    for st, gs in o["episodes_per_kind"].items():
        kinds = sorted({k for g in gs.values() for k in g}, key=C.VARIANTS.index)
        L += [f"### `{st}`", "", "| Модель | " + " | ".join(kinds) + " |", "|---|" + "---|" * len(kinds)]
        for g, d in gs.items():
            L.append(f"| {g} | " + " | ".join(pc(d.get(k)) for k in kinds) + " |")
        L.append("")
    L += ["## Видимость канала S: AUC признака, бутстреп по прогонам", ""]
    for st, gs in o["visibility"].items():
        L += [f"### `{st}`", "", "| Признак | " + " | ".join(gs) + " |", "|---|" + "---|" * len(gs)]
        for f in C.SERVICE_FEATURE_NAMES:
            L.append(f"| {f} | " + " | ".join(au(gs[g][f]) for g in gs) + " |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
