"""Post hoc analysis of article D2, item [П] 1 (б) (docs/article_d2/protocol_posthoc.md of the main repository, section 4):
simple rules on the features of channel S.

Score of a window: the largest value of the feature over the hosts at the last tick of the window (masked values as 0,
as rule_refl of scripts/d2_bases.py). Rules: single ones on No. 2 svc_reading, No. 3 svc_reading_long, No. 8
svc_last_recv_ms; the double rule "No. 4 svc_busy and No. 8" (the reviewer's rule for slow read): an alarm when at the
last tick of the window at least one host has both features strictly above their thresholds. Thresholds: the 0.99 and
0.999 quantiles of the scores on the normal windows of validation of d2dev (for d2fresh, d2u, d2ffresh and d2s, as the
thresholds of the frozen rule on S) and of d2rdevu (for d2rfresh; there also the matched-cost threshold of the single
rules: d2r_common.matched_threshold, at most 10 % of the flash-crowd windows of validation of both training shapes above
it). The comparison is strict (score > threshold), as in scripts/d2r_bases.py. In the double rule each feature takes its
own quantile of the same level (the quantile of its own score, the largest value over the hosts, on the same normal
windows of validation); it has no matched-cost threshold; its actual FPR on validation is given (for every rule the
actual FPR on validation is given: thresholds on the edge of the range of a score stay as they are, with the share of
validation windows tied at the threshold).
Measures on each of the four fresh series fig3_1 and on d2s: the share of the windows of every kind and kind group
(d2_eval.KIND_GROUPS) above the threshold (mean over the runs with the kind, as d2_eval.single), the actual FPR (all
normal windows; outside the flash crowds), the alarms on the flash crowds (every shape and all shapes together); FPR
and alarms in both aggregations of the plan (pooled over the windows; mean of the shares of the runs). Intervals: the
bootstrap over the runs (rules have no seeds), 10 000 replicates, two-sided 95 % percentile intervals.

Generator default_rng(20261113 + 100 * 1), drawn in this order: for series in (d2fresh, d2u, d2ffresh, d2rfresh, d2s), for
rule in (No. 2, No. 3, No. 8, No. 4 and No. 8), for level in (fpr1, fpr01[, matched]), for measure in (kinds in the order
of schema.VARIANTS, kind groups, FPR of all normal windows pooled / per run, FPR outside the crowds pooled / per run,
then for shape in (the shapes of the series, all): alarms pooled / per run); FPR outside the crowds and the alarms only
in the series with crowds.

Modes: --selfcheck (sha256 of the inputs; the thresholds of the frozen rules rule_refl (d2dev) and rule_s_val
(d2rdevu, with the matched cost) reproduced by this script's threshold code; the window ends and the scores of rule_s,
rule_refl and rule_s_val recomputed from the data sets equal the saved predictions on every fresh series; the published
TPR by kind and group, the FPR of the table and the alarms on the flash crowds of those rules reproduced by this
script's measures; nothing new is computed on the fresh series); --dev (development data: the thresholds as in the main
mode, the training runs of d2dev / d2rdevu in place of the fresh series; no tag check); main mode only at the tag
d2posthoc1. The thresholds on validation are written in every mode except --selfcheck.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_01b_rules.py [--selfcheck | --dev] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402
import d2r_common as RC  # noqa: E402

ITEM = "01b"
SERIES = ("fresh", "d2u", "flash", "random", "d2s")
RULES = {"n2": ("svc_reading",), "n3": ("svc_reading_long",), "n8": ("svc_last_recv_ms",),
         "n4_and_n8": ("svc_busy", "svc_last_recv_ms")}
RULE_NAMES = {"n2": "№ 2 svc_reading", "n3": "№ 3 svc_reading_long", "n8": "№ 8 svc_last_recv_ms",
              "n4_and_n8": "№ 4 svc_busy и № 8 svc_last_recv_ms"}
QUANT = {"fpr1": 0.99, "fpr01": 0.999}
VAL = {"d2dev": ("data/d2dev_fig3_1", "configs/d2_series.yaml", ()),
       "d2rdevu": ("data/d2rdevu_fig3_1", "configs/d2_random.yaml", tuple(RC.TRAIN_SHAPES))}
VAL_OF = {"fresh": "d2dev", "d2u": "d2dev", "flash": "d2dev", "d2s": "d2dev", "random": "d2rdevu"}
ALL_SHAPES = ("flash_crowd", "flash_half", "flash_sessions")
FEATURES = ("svc_reading", "svc_reading_long", "svc_last_recv_ms", "svc_busy")
RC_CAP = 0.10                   # matched cost: at most 10 % of the flash-crowd windows of validation (d2r_eval.CAP)


# ----------------------------------------------------------------------------------------------------- thresholds
def alarms(scores: dict, rule: str, thr) -> np.ndarray:
    """Alarm of every window: single rule score > thr; double rule host-wise (scores[feature] holds the host values)."""
    f = RULES[rule]
    if len(f) == 1:
        return scores[f[0]].max(axis=1) > thr
    return ((scores[f[0]] > thr[0]) & (scores[f[1]] > thr[1])).any(axis=1)


def host_scores(ds: P.Light, ends: np.ndarray) -> dict:
    return {f: P.host_values(ds, ends, f) for f in FEATURES}


def val_thresholds(name: str) -> dict:
    """Thresholds of every rule from the normal windows of validation of a development set, with the actual shares on
    validation (development data)."""
    ds_dir, config, shapes = VAL[name]
    ds = P.load_light(ds_dir)
    ends = P.val_ends(ds, config)
    df = P.window_frame(ds, ends)
    normal = C.normal_mask(df)
    hv = host_scores(ds, ends)
    sc = {f: v.max(axis=1) for f, v in hv.items()}
    if shapes:
        C.record_scenarios(df, C.absp(ds_dir))          # the scenario logs that the crowd masks read
    flash = RC.flash_masks(df, C.absp(ds_dir), shapes)["all"] if shapes else np.zeros(len(df), bool)
    outside = normal & ~(RC.flash_masks(df, C.absp(ds_dir), ALL_SHAPES)["all"] if shapes else np.zeros(len(df), bool))
    out = dict(dataset=ds_dir, val_windows=int(len(df)), val_normal_windows=int(normal.sum()),
               val_flash_windows=int(flash.sum()), val_normal_outside_windows=int(outside.sum()), rules={})
    for rule, feats in RULES.items():
        r = {}
        for lv, q in QUANT.items():
            t = tuple(float(np.quantile(sc[f][normal], q)) for f in feats)
            r[lv] = dict(threshold=t[0] if len(t) == 1 else list(t))
        if name == "d2rdevu" and len(feats) == 1:
            r["matched"] = dict(threshold=float(RC.matched_threshold(sc[feats[0]][flash], RC_CAP)))
        for lv, d in r.items():
            thr = d["threshold"]
            hit = alarms(hv, rule, thr if len(feats) == 1 else tuple(thr))
            d["val_fpr"] = float(hit[normal].mean())
            if shapes:
                d["val_fpr_outside"] = float(hit[outside].mean())
                d["val_flash_alarms"] = float(hit[flash].mean())
            d["edge"] = {f: dict(min_normal=float(sc[f][normal].min()), max_normal=float(sc[f][normal].max()),
                                 tied_share=float((sc[f][normal] == t).mean()),
                                 on_edge=bool(t <= sc[f][normal].min() or t >= sc[f][normal].max()))
                         for f, t in zip(feats, (thr,) if len(feats) == 1 else thr)}
        out["rules"][rule] = r
    return out


def thr_of(vt: dict, rule: str, lv: str):
    t = vt["rules"][rule][lv]["threshold"]
    return tuple(t) if isinstance(t, list) else t


# ----------------------------------------------------------------------------------------------------- measures
def series(study: str, vt: dict, gen, n_boot: int, dev: bool) -> dict:
    if dev:                          # dev stand-in: the training runs of the development set of the thresholds
        ds_dir, config, shapes = VAL[VAL_OF[study]]
        ds = P.load_light(ds_dir)
        ends = P.train_ends(ds, config)
    else:
        ds_dir, shapes = C.STUDIES[study].fresh, C.STUDIES[study].shapes
        ds = P.load_light(ds_dir)
        ends = P.valid_ends(ds)
    df = P.window_frame(ds, ends)
    runs = C.runs_of(df)
    run = df["run"].to_numpy()
    size = int(runs.max()) + 1
    normal = C.normal_mask(df)
    if shapes:
        C.record_scenarios(df, C.absp(ds_dir))          # the scenario logs that the crowd masks read
    fm = RC.flash_masks(df, C.absp(ds_dir), shapes) if shapes else {}
    outside = normal & ~RC.flash_masks(df, C.absp(ds_dir), ALL_SHAPES)["all"] if shapes else normal
    kinds = P.kinds_present(df)
    meas = {k: [k] for k in kinds}
    for g, ks in C.KIND_GROUPS.items():
        if any(k in kinds for k in ks):
            meas[g] = list(ks)
    hv = host_scores(ds, ends)

    def per_run(hit, mask):
        num = np.bincount(run[mask], weights=hit[mask], minlength=size)[runs]
        den = np.bincount(run[mask], minlength=size)[runs].astype(float)
        return num, den

    def both(hit, mask):
        num, den = per_run(hit, mask)
        M = np.where(den > 0, num / np.maximum(den, 1), np.nan)
        return dict(pooled=C.boot_pooled(num[None, :], den, gen, n_boot), per_run=C.boot_runs(M, gen, None, n_boot))

    out = dict(runs=int(len(runs)), windows=int(len(df)), normal_windows=int(normal.sum()), shapes=list(shapes),
               crowd_windows={s: int(m.sum()) for s, m in fm.items()}, rules={})
    for rule in RULES:
        levels = [lv for lv in vt["rules"][rule]]
        res = {}
        for lv in levels:
            hit = alarms(hv, rule, thr_of(vt, rule, lv))
            r = dict(threshold=vt["rules"][rule][lv]["threshold"], kinds={})
            for name, ks in meas.items():
                num, den = per_run(hit, C.kind_mask(df, ks))
                M = np.where(den > 0, num / np.maximum(den, 1), np.nan)
                r["kinds"][name] = C.boot_runs(M, gen, None, n_boot)
            r["fpr_all"] = both(hit, normal)
            if shapes:
                r["fpr_outside"] = both(hit, outside)
                r["crowds"] = {s: both(hit, fm[s]) for s in tuple(shapes) + ("all",)}
            res[lv] = r
        out["rules"][rule] = res
    return out


# ----------------------------------------------------------------------------------------------------- selfcheck
def check_thresholds(chk: C.Check) -> None:
    """The thresholds of the frozen rules rule_refl (d2dev) and rule_s_val (d2rdevu) by the threshold code of this script,
    on the development data alone."""
    import d2_bases
    import d2r_bases
    dev = P.load_light(VAL["d2dev"][0])
    e = P.val_ends(dev, VAL["d2dev"][1])
    nrm = dev.labels[e] == C.NORMAL
    bt = C.freeze_manifest("fresh")["bases_thresholds"]["values"]
    s_ref = np.asarray(d2_bases.rule_refl(dev, e), dtype=np.float64)
    s_gen = (P.host_values(dev, e, "udp_noports") + P.host_values(dev, e, "icmp_unreach")).max(axis=1)
    s_gen = s_gen / (1.0 + s_gen)
    for lv, q in (("0.01", 0.99), ("0.001", 0.999)):
        chk.close(f"rule_refl threshold {lv} (d2_bases)", float(np.quantile(s_ref[nrm], q)), bt["rule_refl"][lv], 0.0)
        chk.close(f"rule_refl threshold {lv} (host values)", float(np.quantile(s_gen[nrm], q)), bt["rule_refl"][lv], 0.0)
    chk.equal("rule_refl validation normal windows", int(nrm.sum()), bt["rule_refl_val_normal_windows"])
    rd = P.load_light(VAL["d2rdevu"][0])
    e = P.val_ends(rd, VAL["d2rdevu"][1])
    df = P.window_frame(rd, e)
    nrm = C.normal_mask(df)
    C.record_scenarios(df, C.absp(VAL["d2rdevu"][0]))
    fl = RC.flash_masks(df, C.absp(VAL["d2rdevu"][0]), RC.TRAIN_SHAPES)["all"]
    rt = C.freeze_manifest("random")["rule_thresholds"]["values"]
    s_ref = 1.0 - (1.0 - d2r_bases.rule_s_val(rd, e))
    s_gen = np.maximum(P.host_values(rd, e, "svc_busy") / 256.0, P.host_values(rd, e, "svc_accept_queue") / 511.0).max(axis=1)
    for s, tag in ((s_ref, "d2r_bases"), (s_gen, "host values")):
        chk.close(f"rule_s_val fpr1 ({tag})", float(np.quantile(s[nrm], 0.99)), rt["fpr1"], 0.0)
        chk.close(f"rule_s_val fpr01 ({tag})", float(np.quantile(s[nrm], 0.999)), rt["fpr01"], 0.0)
        chk.close(f"rule_s_val matched ({tag})", float(RC.matched_threshold(s[fl], RC_CAP)), rt["matched"], 0.0)
    chk.equal("rule_s_val validation normal windows", int(nrm.sum()), rt["val_normal_windows"])
    chk.equal("rule_s_val validation flash windows", int(fl.sum()), rt["val_flash_windows"])


def selfcheck() -> dict:
    import d2_bases
    import d2r_bases
    chk = C.Check("[П] 1 (б): пороги и меры замороженных правил по S")
    for st in ("fresh", "d2u", "flash", "random"):
        C.verify_frozen(st)
    check_thresholds(chk)
    # fresh series: window ends and scores of the frozen rules recomputed from the data sets = the saved predictions
    for st in SERIES:
        ds = P.load_light(C.STUDIES[st].fresh)
        ends = P.valid_ends(ds)
        rules = ["rule_s", "rule_refl"] + (["rule_s_val"] if st == "random" else [])
        loaded = {g: C.load_group(st, g) for g in rules}
        for g, (dfs, thrs) in loaded.items():
            saved = dfs[0]
            chk.equal(f"{st} {g}: window ends", bool(np.array_equal(saved["id"].to_numpy(), ends)), True)
            fn = {"rule_s": d2_bases.rule_s, "rule_refl": d2_bases.rule_refl, "rule_s_val": d2r_bases.rule_s_val}[g]
            score = np.asarray(fn(ds, ends))
            chk.equal(f"{st} {g}: p_0 = 1 - score", bool(np.array_equal(saved["p_0"].to_numpy(), 1.0 - score)), True)
        busy, queue = P.host_values(ds, ends, "svc_busy"), P.host_values(ds, ends, "svc_accept_queue")
        gen_rule_s = ((busy >= d2_bases.BUSY_MIN) | (queue >= d2_bases.QUEUE_MIN)).any(axis=1).astype(float)
        chk.equal(f"{st} rule_s from host values", bool(np.array_equal(1.0 - loaded["rule_s"][0][0]["p_0"].to_numpy(),
                                                                      gen_rule_s)), True)
        # published measures of the rules by the measures of this script
        pub = C.published(st)
        df = P.window_frame(ds, ends)
        runs = C.runs_of(df)
        for g, (dfs, thrs) in loaded.items():
            score = 1.0 - dfs[0]["p_0"].to_numpy()
            levels = list(C.LEVELS) + ([C.MATCHED] if g == "rule_s_val" else [])
            for lv in levels:
                hit = score > thrs[0][lv]
                if st == "random":
                    keys = [k for k in pub["per_kind"][g].get(str(lv), {})]
                    kinds_of = {k: [v for v in C.VARIANTS if v.endswith(":" + k)] for k in keys}
                    table = pub["per_kind"][g].get(str(lv), {})
                else:
                    table = pub["per_kind"][g][{0.01: "1", 0.001: "0.1"}[lv]]
                    kinds_of = {k: C.KIND_GROUPS.get(k, [k]) for k in table}
                    if st == "d2u":
                        import d2u_eval
                        kinds_of.update({k: v for k, v in d2u_eval.U_GROUPS.items() if k in table})
                    if st == "flash":
                        import d2f_eval
                        kinds_of.update({k: v for k, v in d2f_eval.GROUPS_K.items() if k in table})
                for k, ks in kinds_of.items():
                    m = C.kind_mask(df, ks)
                    num = np.bincount(df["run"].to_numpy()[m], weights=hit[m], minlength=int(runs.max()) + 1)[runs]
                    den = np.bincount(df["run"].to_numpy()[m], minlength=int(runs.max()) + 1)[runs]
                    ok = den > 0
                    chk.close(f"{st} {g} {k} TPR {lv}", float((num[ok] / den[ok]).mean()) if ok.any() else None,
                              table[k]["value"], 1e-12)
                if g in pub.get("table", {}) and lv in C.LEVELS:
                    nm = C.normal_mask(df)
                    chk.close(f"{st} {g} fpr_at_fpr{ {0.01: '1', 0.001: '0.1'}[lv]}", float(hit[nm].mean()),
                              pub["table"][g][f"fpr_at_fpr{ {0.01: '1', 0.001: '0.1'}[lv]}"]["value"], 1e-12)
            # alarms on the flash crowds (FPR 1 % level, as the openings)
            hit = score > thrs[0][0.01]
            shapes = C.STUDIES[st].shapes
            if not shapes:
                continue
            C.record_scenarios(df, C.absp(C.STUDIES[st].fresh))
            fm = RC.flash_masks(df, C.absp(C.STUDIES[st].fresh), shapes)
            fa = pub["flash_alarms"]
            if st == "d2u":
                pairs = [("flash_crowd", fm["flash_crowd"], fa[g])]
            elif st == "flash":
                pairs = [("flash_crowd", fm["flash_crowd"], fa["flash_crowd"][g]),
                         ("flash_half", fm["flash_half"], fa["flash_half"][g]),
                         ("both", fm["flash_crowd"] | fm["flash_half"], fa["both"][g])]
            else:
                pairs = [(s, fm[s], fa[s][g]) for s in tuple(shapes) + ("all",)]
            for s, m, want in pairs:
                num = np.bincount(df["run"].to_numpy()[m], weights=hit[m], minlength=int(runs.max()) + 1)[runs]
                den = np.bincount(df["run"].to_numpy()[m], minlength=int(runs.max()) + 1)[runs]
                ok = den > 0
                chk.close(f"{st} {g} flash alarms {s}", float((num[ok] / den[ok]).mean()) if ok.any() else None,
                          want["value"], 1e-12)
    return chk.result()          # d2p_episodes.main_flow writes it, then stops on a mismatch


# ----------------------------------------------------------------------------------------------------- report
def report(o: dict, mode: str) -> str:
    pp = (lambda x: "—" if x is None else f"{100 * x:.2f}")
    L = [f"# [П] 1 (б). Простые правила по признакам S ({mode})", "",
         "Пометка: post hoc. Оценка окна — наибольшее по хостам значение признака на последнем такте окна; сравнение строгое; "
         "пороги — квантили 0,99 (fpr1) и 0,999 (fpr01) нормальных окон валидации `d2dev` (для `d2rfresh` — `d2rdevu`, там же "
         "равная цена у одиночных правил). Интервалы — бутстреп по прогонам.", "", "## Пороги и фактические доли на валидации", "",
         "| Валидация | Правило | Уровень | Порог | FPR вал. | вне толп | толпы | на краю области |", "|---|---|---|---|---|---|---|---|"]
    for vn, v in o["thresholds"].items():
        for rule, d in v["rules"].items():
            for lv, r in d.items():
                edge = ", ".join(f"{f}: {'да' if e['on_edge'] else 'нет'} (связей {100 * e['tied_share']:.1f} %)" for f, e in r["edge"].items())
                L.append(f"| {vn} | {RULE_NAMES[rule]} | {lv} | {r['threshold']} | {pp(r['val_fpr'])} | "
                         f"{pp(r.get('val_fpr_outside'))} | {pp(r.get('val_flash_alarms'))} | {edge} |")
    for st, s in o["series"].items():
        L += ["", f"## `{st}`: прогонов {s['runs']}, окон {s['windows']}", ""]
        names = None
        for rule, d in s["rules"].items():
            for lv, r in d.items():
                if names is None:
                    names = list(r["kinds"])
                    L += ["| Правило | Уровень | FPR (окна) | FPR (прогоны) | FPR вне толп | Толпы (все) | " + " | ".join(names) + " |",
                          "|---|---|---|---|---|---|" + "---|" * len(names)]
                fo = r.get("fpr_outside", {}).get("pooled", {}).get("value")
                cr = r.get("crowds", {}).get("all", {}).get("pooled", {}).get("value")
                L.append(f"| {RULE_NAMES[rule]} | {lv} | {pp(r['fpr_all']['pooled']['value'])} "
                         f"[{pp(r['fpr_all']['pooled']['lo'])}; {pp(r['fpr_all']['pooled']['hi'])}] | "
                         f"{pp(r['fpr_all']['per_run']['value'])} | {pp(fo)} | {pp(cr)} | "
                         + " | ".join(pp(r["kinds"][k]["value"]) for k in names) + " |")
    return "\n".join(L) + "\n"


def compute(mode: str, n_boot: int) -> dict:
    dev = mode == "dev"
    for st in ("fresh", "d2u", "flash", "random"):
        C.verify_frozen(st)
    vts = {name: val_thresholds(name) for name in VAL}
    gen = C.rng(ITEM)
    out = dict(thresholds=vts, series={})
    for st in SERIES:
        out["series"][st] = series(st, vts[VAL_OF[st]], gen, n_boot, dev)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--out-dir", default=None, help="write the summary there instead of results/article_d2/posthoc/p01b")
    return P.main_flow(ITEM, ap.parse_args(), selfcheck, compute, report)


if __name__ == "__main__":
    sys.exit(main())
