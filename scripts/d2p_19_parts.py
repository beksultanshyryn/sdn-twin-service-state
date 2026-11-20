"""[P] 19 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): parts of the fresh series by
the conditions of recording.

Parts (boundaries from run_info.txt, fixed by the plan): d2rfresh r2201-r2267 (67 runs) and r2268-r2296 (29); d2ffresh
r2001-r2007 (7) and r2008-r2024 (17). Measures in each part and the difference "second part minus first part":
  actual FPR at the thresholds of FPR 1 % and 0.1 % (all normal windows and the normal windows outside the crowds);
  alarms on the flash crowds (all shapes and by shape) and the share of the windows of the hypothesis kinds of the
  study, of the HTTP flood and of the attack under a crowd (where the series has them), at FPR 1 % and at the matched
  cost (fourth study only: the matched cost is defined there);
  both aggregations for the FPR and the alarms (per_run, pooled);
  models with S and without S by seed (d2rfresh: dtcatgard_Sr, dtcatgard_noSr; d2ffresh: dtcatgard_Sf, dtcatgard_noSf)
  and the ensembles of the fourth study (ens_Sr, ens_noSr).
Interval of a part: two-level bootstrap inside the part; of the difference: runs with replacement inside each part,
the seeds once per replicate. 10 000 replicates, default_rng(20261113 + 100 * 19); order: studies d2rfresh, d2ffresh;
groups; FPR (levels, all normal then outside the crowds), crowds (levels, shapes then all), kinds (levels).
Next to them: the conditions of recording of every run (check.json: message_delay_ms median, p95, late_share;
run_info.txt: load and gpu use at start) and their summary by part.
Before the fresh measures: the smallest detectable difference (two-sided 5 %, power 80 %) at 67 vs 29 and 7 vs 17 runs,
with the between-run spread of each measure on the validation runs of the development data (d2rdevu, d2fdevu).

--selfcheck: sha256 of the inputs; the whole-series point values flash_alarms, per_kind and table fpr_at_fpr1 /
fpr_at_fpr0.1 of the groups in results/article_d2/random/summary.json and flash/summary.json. Nothing new is computed.
--dev: the parts are the first and the second half of the validation runs of d2rdevu and d2fdevu (code test only);
no tag check. Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_19_parts.py [--selfcheck | --dev]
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

ITEM = 19
Z_ALPHA, Z_POWER = 1.959963984540054, 0.8416212335729143
PARTS = {"random": (C.name_range("r2201", "r2267"), C.name_range("r2268", "r2296")),
         "flash": (C.name_range("r2001", "r2007"), C.name_range("r2008", "r2024"))}
GROUPS = {"random": ["dtcatgard_Sr", "dtcatgard_noSr", "ens_Sr", "ens_noSr"], "flash": ["dtcatgard_Sf", "dtcatgard_noSf"]}
KINDS = {"random": dict(C.RE.R1_KINDS, http_flood=["DDoS:http_flood"], mimic_flood=["DDoS:mimic_flood"]),
         "flash": dict(F.F2_KINDS)}       # d2ffresh: the F2 kinds include the HTTP flood; it has no attack under a crowd
LEVELS_K = {"random": (0.01, C.MATCHED), "flash": (0.01,)}
TAG = {0.01: "fpr1", 0.001: "fpr0.1", C.MATCHED: "matched"}


def frames(study: str, g: str, dev: bool):
    if not dev:
        return C.load_group(study, g)
    if g in C.ENSEMBLES:
        vals = C.sorted_frames(C.load_val(study, C.ENSEMBLES[g]))
        e, t = C.RE.ensemble(vals, vals, C.absp("data") / C.RC.DATASET)
        return [e], [t]
    vals = C.sorted_frames(C.load_val(study, g))
    return vals, [C.seed_thresholds(v, g) for v in vals]


def parts_block(M, num, den, ia, ib, gen, n_boot, pooled=True) -> dict:
    out = dict(per_run=dict(first=C.single_full(M[:, ia], gen, n_boot), second=C.single_full(M[:, ib], gen, n_boot),
                            difference=C.boot_two_parts(M, ia, ib, gen, n_boot)))
    if pooled:
        out["pooled"] = dict(first=C.boot_pooled(num[:, ia], den[ia], gen, n_boot),
                             second=C.boot_pooled(num[:, ib], den[ib], gen, n_boot),
                             difference=C.boot_two_parts_pooled(num, den, ia, ib, gen, n_boot))
    return out


def study_block(study: str, dev: bool, gen, n_boot: int) -> dict:
    res = dict(groups={})
    ds_dir = C.VAL_DATASET[GROUPS[study][0]] if dev else C.dataset_dir(study)
    shapes = tuple(C.RC.FLASH_SHAPES) if study == "random" else ("flash_crowd", "flash_half")
    ref = None
    for g in GROUPS[study]:
        dfs, thr = frames(study, g, dev)
        ref = C.check_same_windows({g: dfs}, ref)
        df0 = dfs[0]
        runs = C.runs_of(df0)
        names = C.run_names(study, runs) if not dev else [C.run_name_map(ds_dir)[int(r)] for r in runs]
        if dev:
            half = len(runs) // 2 + (len(runs) % 2)
            a_names, b_names = names[:half], names[half:]
        else:
            a_names, b_names = PARTS[study]
        ia = np.array([k for k, n in enumerate(names) if n in set(a_names)])
        ib = np.array([k for k, n in enumerate(names) if n in set(b_names)])
        if len(ia) + len(ib) != len(runs):
            raise C.InputMismatch(f"{study}: runs outside both parts")
        fm = C.flash_masks(df0, study, shapes, ds_dir=ds_dir)
        outside = C.outside_flash_mask(df0, study, ds_dir=ds_dir)
        normal = C.normal_mask(df0)
        out = dict(fpr={}, flash={}, kinds={})
        for lv in (0.01, 0.001):
            out["fpr"][TAG[lv]] = {}
            for key, mask in (("normal_all", normal), ("normal_outside_flash", outside)):
                M = C.mask_matrix(dfs, thr, mask, runs, lv)
                num, den = C.count_matrix(dfs, thr, mask, runs, lv)
                out["fpr"][TAG[lv]][key] = parts_block(M, num, den, ia, ib, gen, n_boot)
        for lv in LEVELS_K[study]:
            out["flash"][TAG[lv]] = {}
            for s in shapes + ("all",):
                M = C.mask_matrix(dfs, thr, fm[s], runs, lv)
                num, den = C.count_matrix(dfs, thr, fm[s], runs, lv)
                out["flash"][TAG[lv]][s] = parts_block(M, num, den, ia, ib, gen, n_boot)
        for lv in LEVELS_K[study]:
            out["kinds"][TAG[lv]] = {}
            for k, ks in KINDS[study].items():
                M = C.run_matrix(dfs, thr, ks, lv, runs)
                out["kinds"][TAG[lv]][k] = parts_block(M, None, None, ia, ib, gen, n_boot, pooled=False)
        res["groups"][g] = out
        res["parts"] = dict(first=[names[i] for i in ia], second=[names[i] for i in ib])
        del dfs
        gc.collect()
    rd = C.run_dir_map(ds_dir)
    res["conditions"] = [C.run_conditions(rd[int(r)]) for r in runs]
    res["conditions_by_part"] = {}
    for part, sel in (("first", set(res["parts"]["first"])), ("second", set(res["parts"]["second"]))):
        rows = [c for c in res["conditions"] if c["run"] in sel]
        res["conditions_by_part"][part] = {
            k: dict(median=float(np.median(v)), min=float(np.min(v)), max=float(np.max(v)), mean=float(np.mean(v)), runs=len(v))
            for k in ("message_delay_median_ms", "message_delay_p95_ms", "late_share", "load_1min", "gpu_mem_mib")
            for v in [[c[k] for c in rows if c.get(k) is not None]] if v}
    return res


def mdd_block() -> dict:
    """Smallest detectable difference of each measure at the sizes of the parts, with the between-run standard deviation
    of its per-run value (mean over the seeds) on the validation runs of the development data."""
    out = {}
    for study, (a_names, b_names) in PARTS.items():
        n1, n2 = len(a_names), len(b_names)
        res = dict(n_first=n1, n_second=n2, measures={})
        ds_dir = C.VAL_DATASET[GROUPS[study][0]]
        shapes = tuple(C.RC.FLASH_SHAPES) if study == "random" else ("flash_crowd", "flash_half")
        for g in GROUPS[study]:
            dfs, thr = frames(study, g, dev=True)
            df0 = dfs[0]
            runs = C.runs_of(df0)
            fm = C.flash_masks(df0, study, shapes, ds_dir=ds_dir)
            outside = C.outside_flash_mask(df0, study, ds_dir=ds_dir)
            rows = {}
            for lv in (0.01, 0.001):
                for key, mask in (("normal_all", C.normal_mask(df0)), ("normal_outside_flash", outside)):
                    rows[f"fpr {TAG[lv]} {key}"] = C.mask_matrix(dfs, thr, mask, runs, lv)
            for lv in LEVELS_K[study]:
                rows[f"flash {TAG[lv]} all"] = C.mask_matrix(dfs, thr, fm["all"], runs, lv)
                for k, ks in KINDS[study].items():
                    rows[f"kind {TAG[lv]} {k}"] = C.run_matrix(dfs, thr, ks, lv, runs)
            res["measures"][g] = {}
            for name, M in rows.items():
                v = np.nanmean(M, axis=0) if M.size else np.array([])
                v = v[~np.isnan(v)]
                sd = float(np.std(v, ddof=1)) if len(v) >= 2 else None
                res["measures"][g][name] = dict(
                    val_runs=int(len(v)), between_run_sd=sd,
                    mdd=None if sd is None else float((Z_ALPHA + Z_POWER) * sd * np.sqrt(1.0 / n1 + 1.0 / n2)))
            del dfs
            gc.collect()
        out[study] = res
    return out


def selfcheck() -> C.Check:
    chk = C.Check("[P] 19: whole-series flash_alarms, per_kind, table fpr (random and flash summaries)")
    for study in PARTS:
        C.verify_frozen(study)
        pub = C.published(study)
        ref = None
        for g in GROUPS[study]:
            dfs, thr = C.load_group(study, g)
            ref = C.check_same_windows({g: dfs}, ref)
            df0 = dfs[0]
            runs = C.runs_of(df0)
            if study == "random":
                fm = C.flash_masks(df0, study, C.RC.FLASH_SHAPES)
                fkeys = {s: s for s in tuple(C.RC.FLASH_SHAPES) + ("all",)}
                lkeys = {0.01: "0.01", C.MATCHED: "matched"}
                kkey = lambda k: k   # noqa: E731
            else:
                fm = C.flash_masks(df0, study, ("flash_crowd", "flash_half"))
                fkeys = {"flash_crowd": "flash_crowd", "flash_half": "flash_half", "both": "all"}
                lkeys = {0.01: "1"}
                kkey = lambda k: k   # noqa: E731  (the summary of the third study keys its kind groups by short name)
            for pk, mk in fkeys.items():
                M = C.mask_matrix(dfs, thr, fm[mk], runs, 0.01)
                ok = ~np.isnan(M[0])
                chk.close(f"{study} flash_alarms {pk} {g}", float(M[:, ok].mean()), pub["flash_alarms"][pk][g]["value"], 1e-12)
            for lv, lk in lkeys.items():
                for k, ks in KINDS[study].items():
                    M = C.run_matrix(dfs, thr, ks, lv, runs)
                    ok = ~np.isnan(M[0])
                    chk.close(f"{study} per_kind {g} {lk} {k}", float(M[:, ok].mean()), pub["per_kind"][g][lk][kkey(k)]["value"],
                              1e-12)
            normal = C.normal_mask(df0)
            for lv, key in ((0.01, "fpr_at_fpr1"), (0.001, "fpr_at_fpr0.1")):
                num, den = C.count_matrix(dfs, thr, normal, runs, lv)
                chk.close(f"{study} table {g} {key}", float(np.mean(num.sum(1) / den.sum())), pub["table"][g][key]["value"],
                          1e-10)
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
    for study in PARTS:
        C.verify_frozen(study)
    res = dict(mdd=mdd_block(), source="validation runs of d2rdevu / d2fdevu split in halves (--dev)" if a.dev else
               "d2rfresh, d2ffresh", parts_declared={k: dict(first=v[0], second=v[1]) for k, v in PARTS.items()})
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    C.write_summary(ITEM, dict(res, stage="smallest detectable difference written before the fresh measures"),
                    md=report(res), name=name + "_mdd", mode="dev" if a.dev else "main", n_boot=a.boot)
    gen = C.rng(ITEM)
    res["studies"] = {st: study_block(st, a.dev, gen, a.boot) for st in PARTS}
    res["seconds"] = time.time() - t_start
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res)[:5000])
    return 0


def cell(d) -> str:
    if d is None or d.get("value", d.get("delta")) is None:
        return "—"
    v = d.get("value", d.get("delta"))
    return f"{100 * v:.2f} [{100 * d['lo']:.2f}; {100 * d['hi']:.2f}]"


def report(o: dict) -> str:
    L = ["# [П] 19. Части серий по условиям записи, post hoc", "", f"Источник: {o['source']}.", "",
         "## Наименьшая различимая разность (двусторонний 5 %, мощность 80 %), разброс по валидационным прогонам", "",
         "| Серия | Модель | Мера | валидационных прогонов | SD между прогонами, п. п. | НРР, п. п. |", "|---|---|---|---|---|---|"]
    for st, m in o["mdd"].items():
        for g, ms in m["measures"].items():
            for name, r in ms.items():
                sd = "—" if r["between_run_sd"] is None else f"{100 * r['between_run_sd']:.2f}"
                md = "—" if r["mdd"] is None else f"{100 * r['mdd']:.2f}"
                L.append(f"| {st} ({m['n_first']} против {m['n_second']}) | {g} | {name} | {r['val_runs']} | {sd} | {md} |")
    for st, s in o.get("studies", {}).items():
        L += ["", f"## `{st}`: первая часть {len(s['parts']['first'])} прогонов, вторая {len(s['parts']['second'])}", "",
              "| Модель | Мера | Агрегация | первая | вторая | вторая минус первая |", "|---|---|---|---|---|---|"]
        for g, r in s["groups"].items():
            for lv, d in r["fpr"].items():
                for key, b in d.items():
                    for agg in ("pooled", "per_run"):
                        x = b[agg]
                        L.append(f"| {g} | FPR {lv}, {key} | {agg} | {cell(x['first'])} | {cell(x['second'])} | {cell(x['difference'])} |")
            for lv, d in r["flash"].items():
                for sh, b in d.items():
                    for agg in ("per_run", "pooled"):
                        x = b[agg]
                        L.append(f"| {g} | толпы {sh}, {lv} | {agg} | {cell(x['first'])} | {cell(x['second'])} | {cell(x['difference'])} |")
            for lv, d in r["kinds"].items():
                for k, b in d.items():
                    x = b["per_run"]
                    L.append(f"| {g} | {k}, {lv} | по прогонам | {cell(x['first'])} | {cell(x['second'])} | {cell(x['difference'])} |")
        L += ["", "Условия записи по частям (медиана [мин; макс]):", "", "| Часть | " +
              " | ".join(("message_delay_median_ms", "message_delay_p95_ms", "late_share", "load_1min", "gpu_mem_mib")) + " |",
              "|---|---|---|---|---|---|"]
        for part, c in s["conditions_by_part"].items():
            L.append(f"| {part} | " + " | ".join(
                "—" if k not in c else f"{c[k]['median']:.4g} [{c[k]['min']:.4g}; {c[k]['max']:.4g}]"
                for k in ("message_delay_median_ms", "message_delay_p95_ms", "late_share", "load_1min", "gpu_mem_mib")) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
