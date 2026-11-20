"""Post hoc analysis of article D2, item [П] 8 (docs/article_d2/protocol_posthoc.md of the main repository, section 4):
the false-positive rate with a guard interval after the attacks.

The actual FPR at the validation thresholds (FPR 1 % and 0.1 % of each seed; the frozen thresholds of the rules) without
the normal windows whose last tick lies in [end of an episode; end + G) of its run. Grid G: 0, 5, 10, 20, 40, 60 s (G = 0
excludes nothing: the FPR of the openings). Two variants: after the episodes of the slow kinds (slow_http, slow_post,
slow_read) and after the episodes of any kind. Models with S and without S of each study (dtcatgard_S / noS of the main
study on d2fresh and d2u, dtcatgard_Sf / noSf on d2ffresh, dtcatgard_Sr / noSr on d2rfresh, per seed) and the rule on S
(rule_s, thresholds of d2dev, on every series; on d2rfresh also rule_s_val, the rule on S of the fourth study with its
thresholds of d2rdevu); every fresh series fig3_1. Both aggregations of the plan (section 2): the share over all windows
together (fpr_at_fpr1 of the openings: per seed the sum over the runs, mean over the seeds) and the mean of the shares of
the runs (as flash_alarms). Intervals: models by seed -- two-level bootstrap (runs with replacement, then the seeds); the
rules -- the same code with one seed, that is over the runs only.
In addition, for each rule on S: the share of its false alarms (normal windows above its threshold of FPR 1 %) that lie
inside the interval of 60 s, after the slow episodes and after any episode (pooled over the runs with alarms, bootstrap
over those runs), and the distribution of its FPR over the runs (every run listed).

Generator default_rng(20261113 + 100 * 8), 10 000 replicates, drawn in this order: for series in (d2fresh, d2u, d2ffresh,
d2rfresh), for group in (with S, without S, rule_s[, rule_s_val]), for level in (0.01, 0.001), for variant in (slow,
any), for G in the grid: pooled (d2p_common.boot_pooled), per run (d2p_common.boot_two_level); then, per series, for
rule in (rule_s[, rule_s_val]), for variant in (slow, any): the share inside 60 s (boot_pooled).

Modes: --selfcheck (sha256 of the inputs; the published actual FPR of every group at FPR 1 % and 0.1 % = G = 0 of the
pooled measure, in the four summaries; on d2fresh the intervals of fpr_at_fpr1 and fpr_at_fpr0.1 of dtcatgard_S,
dtcatgard_noS and rule_s -- 8.25 % [0.47; 17.80] for rule_s -- repeated exactly with the default_rng(0) sequence of
scripts/d2_eval.py); --dev (development data, no tag check); main mode only at a tag of d2p_common.CODE_TAGS (d2posthoc1, d2posthoc1b).

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_08_guard.py [--selfcheck | --dev] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402

ITEM = 8
SERIES = ("fresh", "d2u", "flash", "random")
GVARIANTS = {"slow": P.SLOW_KINDS, "any": None}
LV_TAG = {0.01: "1", 0.001: "0.1"}


def groups_of(study: str):
    return list(C.PAIRS[study]) + ["rule_s"] + (["rule_s_val"] if study == "random" else [])


def rules_of(study: str):
    return ["rule_s"] + (["rule_s_val"] if study == "random" else [])


def series(src: P.Source, gen, n_boot: int) -> dict:
    groups = groups_of(src.study)
    loaded = P.align({g: src.group(g) for g in groups}, src.dev)
    df0 = loaded[groups[0]][0][0]
    runs = C.runs_of(df0)
    te = C.window_end_time(df0, src.ds_dir)
    idx, tab = P.episode_table(df0, src.ds_dir)
    normal = C.normal_mask(df0)
    guards = {(v, G): P.guard_mask(df0, te, tab, G, kinds) for v, kinds in GVARIANTS.items() for G in P.GUARD_GRID}
    out = dict(runs=int(len(runs)), normal_windows=int(normal.sum()),
               excluded={v: {str(G): int((normal & guards[(v, G)]).sum()) for G in P.GUARD_GRID} for v in GVARIANTS},
               episodes={v: int(len(tab) if kinds is None else tab["kind"].isin(list(kinds)).sum())
                         for v, kinds in GVARIANTS.items()},
               groups={})
    for g in groups:
        dfs, thrs = loaded[g]
        res = {}
        for lv in C.LEVELS:
            res[LV_TAG[lv]] = {}
            for v in GVARIANTS:
                res[LV_TAG[lv]][v] = {}
                for G in P.GUARD_GRID:
                    keep = normal & ~guards[(v, G)]
                    num, den = C.count_matrix(dfs, thrs, keep, runs, lv)
                    pooled = C.boot_pooled(num, den, gen, n_boot)
                    M = np.where(den[None, :] > 0, num / np.maximum(den[None, :], 1), np.nan)
                    per_run = C.boot_two_level(M, gen, None, n_boot)
                    res[LV_TAG[lv]][v][str(G)] = dict(pooled=pooled, per_run=per_run)
        out["groups"][g] = dict(seeds=len(dfs), fpr=res)
    out["rules"] = {}
    run = df0["run"].to_numpy()
    size = int(runs.max()) + 1
    names = C.run_name_map(src.ds_dir)
    for rule in rules_of(src.study):
        dfs, thrs = loaded[rule]
        hit = (1.0 - dfs[0]["p_0"].to_numpy()) > thrs[0][0.01]
        alarm = normal & hit
        den = np.bincount(run[alarm], minlength=size)[runs].astype(float)
        inside = {}
        for v in GVARIANTS:
            num = np.bincount(run[alarm & guards[(v, 60.0)]], minlength=size)[runs].astype(float)
            inside[v] = C.boot_pooled(num[None, :], den, gen, n_boot)
        nrm = np.bincount(run[normal], minlength=size)[runs].astype(float)
        fpr = den / np.maximum(nrm, 1)
        q = np.quantile(fpr, [0.0, 0.25, 0.5, 0.75, 1.0])
        out["rules"][rule] = dict(
            threshold=thrs[0][0.01], false_alarms=int(alarm.sum()), inside_60s=inside,
            fpr_by_run=[dict(run=names[int(r)], fpr=float(f), false_alarms=int(a), normal_windows=int(n))
                        for r, f, a, n in zip(runs, fpr, den, nrm)],
            fpr_quantiles=dict(zip(("min", "q25", "median", "q75", "max"), map(float, q))),
            runs_without_false_alarms=int((den == 0).sum()))
    return out


# ----------------------------------------------------------------------------------------------------- selfcheck
def replay_fresh_table(src: P.Source, chk: C.Check, n_boot: int) -> None:
    """The intervals of fpr_at_fpr1 / fpr_at_fpr0.1 of dtcatgard_S, dtcatgard_noS and rule_s in the table of the main
    opening, with the sequence of default_rng(0) of scripts/d2_eval.py: three compare calls (S1 slow_http, S1 http_flood,
    S5), the run draw of the table, then one seed draw per group in the order of MODEL_GROUPS + BASES."""
    from dt_catgard.article.measures import block_stats, blocks_of, measures_from
    pub = C.published("fresh")
    gen = np.random.default_rng(0)
    for g in ("slow_http", "http_flood"):
        C.E.draws(gen, pub["S1"][g]["runs"], n_boot, (C.n_seeds("fresh", "dtcatgard_S"), C.n_seeds("fresh", "dtcatgard_noS")))
    C.E.draws(gen, pub["S5"]["runs"], n_boot, (C.n_seeds("fresh", "dtcatgard_S"), C.n_seeds("fresh", "dtcatgard_noS")))
    df0 = src.group("dtcatgard_S")[0][0]
    runs = C.runs_of(df0)
    block, label = blocks_of(df0)
    nb = len(label)
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    run_of_block = np.searchsorted(runs, df0["run"].to_numpy()[first])
    rr = gen.integers(0, len(runs), (n_boot, len(runs)))
    W = C.run_weights(rr, len(runs))[:, run_of_block]
    for g in C.MAIN_GROUPS + C.BASES:
        ns = C.n_seeds("fresh", g)
        sd = gen.integers(0, ns, (n_boot, ns))
        if g not in ("dtcatgard_S", "dtcatgard_noS", "rule_s"):
            continue
        dfs, thrs = src.group(g)
        st = [block_stats(df, block, nb, {lv: t[lv] for lv in C.LEVELS}) for df, t in zip(dfs, thrs)]
        reps = [measures_from(s, W) for s in st]
        for m in ("fpr_at_fpr1", "fpr_at_fpr0.1"):
            R = np.stack([r[m] for r in reps], axis=1)
            v = np.take_along_axis(R, sd, axis=1).mean(axis=1)
            chk.close(f"fresh table {g} {m} lo", float(np.nanpercentile(v, 2.5)), pub["table"][g][m]["lo"], 1e-12)
            chk.close(f"fresh table {g} {m} hi", float(np.nanpercentile(v, 97.5)), pub["table"][g][m]["hi"], 1e-12)


def selfcheck() -> dict:
    chk = C.Check("[П] 8: фактическая FPR сводок (G = 0) и интервалы FPR главного вскрытия")
    for st in SERIES:
        src = P.Source(st)
        src.verify()
        pub = C.published(st)
        loaded = {g: src.group(g) for g in groups_of(st)}
        df0 = loaded[groups_of(st)[0]][0][0]
        runs = C.runs_of(df0)
        normal = C.normal_mask(df0)
        for g, (dfs, thrs) in loaded.items():
            if g not in pub["table"]:
                continue
            for lv in C.LEVELS:
                num, den = C.count_matrix(dfs, thrs, normal, runs, lv)
                point = float(np.mean(num.sum(axis=1) / den.sum()))
                chk.close(f"{st} {g} fpr_at_fpr{LV_TAG[lv]}", point, pub["table"][g][f"fpr_at_fpr{LV_TAG[lv]}"]["value"], 1e-12)
        if st == "fresh":
            replay_fresh_table(src, chk, C.N_BOOT)
    return chk.result()          # d2p_episodes.main_flow writes it, then stops on a mismatch


# ----------------------------------------------------------------------------------------------------- report
def pp(x):
    return "—" if x is None else f"{100 * x:.2f}"


def report(o: dict, mode: str) -> str:
    L = [f"# [П] 8. FPR с защитным интервалом после атак ({mode})", "",
         "Пометка: post hoc. Без нормальных окон, последний такт которых лежит в [конец эпизода; конец + G). Доля по всем "
         "окнам вместе (как `fpr_at_fpr1`) и среднее долей по прогонам; 95 % интервалы бутстрепа.", ""]
    for st in SERIES:                 # every declared series must be there: a missing one stops the report
        s = o[st]
        L += [f"## `{st}`: прогонов {s['runs']}, нормальных окон {s['normal_windows']}", "",
              "Исключено нормальных окон: " + "; ".join(f"{v}: " + ", ".join(f"G={G} — {n}" for G, n in d.items())
                                                       for v, d in s["excluded"].items()), "",
              "| Модель | FPR ур. | После | " + " | ".join(f"G={G:g}" for G in P.GUARD_GRID) + " |",
              "|---|---|---|" + "---|" * len(P.GUARD_GRID)]
        for g, d in s["groups"].items():
            for lv, dv in d["fpr"].items():
                for v, dg in dv.items():
                    L.append(f"| {g} | {lv} % | {v} | " + " | ".join(
                        f"{pp(dg[str(G)]['pooled']['value'])} [{pp(dg[str(G)]['pooled']['lo'])}; {pp(dg[str(G)]['pooled']['hi'])}]"
                        for G in P.GUARD_GRID) + " |")
        L += ["", "Среднее долей по прогонам:", "", "| Модель | FPR ур. | После | " + " | ".join(f"G={G:g}" for G in P.GUARD_GRID) + " |",
              "|---|---|---|" + "---|" * len(P.GUARD_GRID)]
        for g, d in s["groups"].items():
            for lv, dv in d["fpr"].items():
                for v, dg in dv.items():
                    L.append(f"| {g} | {lv} % | {v} | " + " | ".join(
                        f"{pp(dg[str(G)]['per_run']['value'])} [{pp(dg[str(G)]['per_run']['lo'])}; {pp(dg[str(G)]['per_run']['hi'])}]"
                        for G in P.GUARD_GRID) + " |")
        for rule, r in s["rules"].items():
            q = r["fpr_quantiles"]
            L += ["", f"**{rule}** (порог {r['threshold']}): ложных тревог {r['false_alarms']}; доля внутри 60 с после медленных "
                  f"эпизодов {pp(r['inside_60s']['slow']['value'])} % [{pp(r['inside_60s']['slow']['lo'])}; "
                  f"{pp(r['inside_60s']['slow']['hi'])}], после любых {pp(r['inside_60s']['any']['value'])} % "
                  f"[{pp(r['inside_60s']['any']['lo'])}; {pp(r['inside_60s']['any']['hi'])}]. FPR по прогонам: минимум "
                  f"{pp(q['min'])}, квартили {pp(q['q25'])} / {pp(q['median'])} / {pp(q['q75'])}, максимум {pp(q['max'])}; "
                  f"прогонов без ложных тревог {r['runs_without_false_alarms']}.", "",
                  "| Прогон | FPR, % | Ложных тревог | Нормальных окон |", "|---|---|---|---|"]
            for x in r["fpr_by_run"]:
                L.append(f"| {x['run']} | {pp(x['fpr'])} | {x['false_alarms']} | {x['normal_windows']} |")
        L.append("")
    return "\n".join(L) + "\n"


def compute(mode: str, n_boot: int) -> dict:
    gen = C.rng(ITEM)
    out = {}
    for st in SERIES:
        src = P.Source(st, mode == "dev")
        src.verify()
        out[st] = series(src, gen, n_boot)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--out-dir", default=None, help="write the summary there instead of results/article_d2/posthoc/p08")
    return P.main_flow(ITEM, ap.parse_args(), selfcheck, compute, report)


if __name__ == "__main__":
    sys.exit(main())
