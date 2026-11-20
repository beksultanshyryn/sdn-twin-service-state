"""Post hoc analysis of article D2, item [П] 9 (docs/article_d2/protocol_posthoc.md of the main repository, section 4):
the detection delay by kind.

Levels: the decision of the model (argmax: y_pred; for a rule its decision at the threshold of FPR 1 %, y_pred of
scripts/d2_bases.py), FPR 1 %, FPR 0.1 %, and in the fourth study the matched cost. Episodes: from the scenario logs; a
window belongs to an episode by its last tick (end in [start, end)); only episodes with windows. Per kind: the share of
episodes with at least one alarm on their windows; the median and the 95th percentile of the delay over the detected
episodes (from the first window of the episode to its first window with an alarm, window number x 0.1 s; the quantile
convention of measures.measures_from); the share of episodes with the alarm on their first window; the share of
episodes whose window just before the episode (id - 1, same run) already carries an alarm (over the episodes that have
such a window). The share of detected episodes stands next to every median. Next to the kinds, the row "all" (every
episode; at argmax it is the delay of the table of the openings).
Series: the four fresh series fig3_1. Models: with S and without S of the study, per seed (dtcatgard_S / noS of the main
study on d2fresh and d2u, dtcatgard_Sf / noSf on d2ffresh, dtcatgard_Sr / noSr on d2rfresh), the ensembles of the
fourth study (ens_Sr, ens_noSr: mean of p_0...p_4 over the seeds, class by the largest mean), the rule on S (rule_s;
on d2rfresh also rule_s_val with its thresholds of d2rdevu).
Point value: per seed, then the mean over the seeds (as the table of the openings). Intervals: models by seed --
two-level bootstrap (the runs with episodes of the kind with replacement, the seeds with replacement; the statistic of a
seed on the episodes of the drawn runs with their multiplicity, then the mean over the drawn seeds); ensembles and rules
-- the same with one seed, that is over the runs only.

Generator default_rng(20261113 + 100 * 9), 10 000 replicates, drawn in this order: for series in (d2fresh, d2u, d2ffresh,
d2rfresh), for group in (with S, without S[, ens_Sr, ens_noSr], rule_s[, rule_s_val]), for level in (argmax, 0.01, 0.001[,
matched]), for kind in (the kinds of the series in the order of schema.VARIANTS, then "all"): one draw of the runs and
of the seeds (d2_eval.draws).

Modes: --selfcheck (sha256 of the inputs; the published median and 95th percentile of the delay and the share of episodes
detected by at least one window at argmax, table of the four openings, reproduced from the episodes of the scenario
logs; nothing new is computed); --dev (development data, no tag check); main mode only at a tag of d2p_common.CODE_TAGS (d2posthoc1, d2posthoc1b).

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_09_delay.py [--selfcheck | --dev] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402

ITEM = 9
SERIES = ("fresh", "d2u", "flash", "random")
ARGMAX = "argmax"
STATS = ("found", "delay_median_s", "delay_p95_s", "first", "before")


def groups_of(study: str):
    g = list(C.PAIRS[study])
    if study == "random":
        g += ["ens_Sr", "ens_noSr"]
    return g + ["rule_s"] + (["rule_s_val"] if study == "random" else [])


def levels_of(thrs) -> list:
    lv = [ARGMAX, 0.01, 0.001]
    if all(C.MATCHED in t for t in thrs):
        lv.append(C.MATCHED)
    return lv


def hits(df, t, level) -> np.ndarray:
    if level == ARGMAX:
        return df["y_pred"].to_numpy() != C.NORMAL
    return (1.0 - df["p_0"].to_numpy()) > t[level]


def seed_stats(al: dict, eps: np.ndarray, w: np.ndarray) -> dict:
    """Statistics of one seed on the episodes eps under the episode weights w (B, len(eps))."""
    found, delay, first, before = (al[k][eps] for k in ("found", "delay", "first", "before"))
    tot = w.sum(axis=1)
    out = dict(found=(w @ found) / np.where(tot > 0, tot, np.nan), first=(w @ first) / np.where(tot > 0, tot, np.nan))
    hb = np.isfinite(before)
    wb = w[:, hb]
    tb = wb.sum(axis=1)
    out["before"] = (wb @ before[hb]) / np.where(tb > 0, tb, np.nan) if hb.any() else np.full(len(w), np.nan)
    det = found > 0
    for q, name in ((0.5, "delay_median_s"), (0.95, "delay_p95_s")):
        out[name] = P.weighted_quantile(delay[det], w[:, det], q) if det.any() else np.full(len(w), np.nan)
    return out


def summarize(per_seed_alarms: list, eps: np.ndarray, run_pos: np.ndarray, n_runs: int, gen, n_boot: int) -> dict:
    S = len(per_seed_alarms)
    ones = np.ones((1, len(eps)))
    pts = [seed_stats(al, eps, ones) for al in per_seed_alarms]
    rr, (sd,) = C.E.draws(gen, n_runs, n_boot, (S,))
    w = C.run_weights(rr, n_runs)[:, run_pos]
    reps = [seed_stats(al, eps, w) for al in per_seed_alarms]
    out = dict(episodes=int(len(eps)), runs=int(n_runs), seeds=S,
               before_episodes=int(np.isfinite(per_seed_alarms[0]["before"][eps]).sum()))
    with warnings.catch_warnings():              # means over seeds without a detected episode (all NaN)
        warnings.simplefilter("ignore", RuntimeWarning)
        for k in STATS:
            v = np.array([p[k][0] for p in pts], float)
            R = np.stack([r[k] for r in reps], axis=1)
            bv = np.nanmean(np.take_along_axis(R, sd, axis=1), axis=1)
            out[k] = dict(value=None if not np.isfinite(v).any() else float(np.nanmean(v)), **P.pct(bv))
    return out


def series(src: P.Source, gen, n_boot: int) -> dict:
    groups = groups_of(src.study)
    loaded = P.align({g: src.group(g) for g in groups}, src.dev)
    df0 = loaded[groups[0]][0][0]
    idx, tab = P.episode_table(df0, src.ds_dir)
    pos = P.episode_positions(idx, len(tab))
    first_pos = np.array([p[0] if len(p) else -1 for p in pos], dtype=np.int64)
    prev = P.previous_window(df0, first_pos)
    has = tab["windows"].to_numpy() > 0
    kinds = P.kinds_present(df0)
    sel = {k: np.flatnonzero(has & (tab["kind"] == k).to_numpy()) for k in kinds}
    sel["all"] = np.flatnonzero(has)
    out = dict(kinds=kinds, episodes={k: int(len(v)) for k, v in sel.items()}, groups={})
    for g in groups:
        dfs, thrs = loaded[g]
        res = {}
        for lv in levels_of(thrs):
            per_seed = [P.episode_alarms(hits(df, t, lv), pos, prev) for df, t in zip(dfs, thrs)]
            res[str(lv)] = {}
            for k, eps in sel.items():
                runs_k, run_pos = np.unique(tab["run"].to_numpy()[eps], return_inverse=True)
                res[str(lv)][k] = summarize(per_seed, eps, run_pos, len(runs_k), gen, n_boot)
        out["groups"][g] = dict(seeds=len(dfs), levels=res)
    return out


# ----------------------------------------------------------------------------------------------------- selfcheck
def selfcheck() -> dict:
    chk = C.Check("[П] 9: задержка и эпизоды при решении модели (таблицы вскрытий)")
    for st in SERIES:
        src = P.Source(st)
        src.verify()
        pub = C.published(st)
        groups = [g for g in groups_of(st) if g in pub["table"]]
        loaded = {g: src.group(g) for g in groups}
        df0 = loaded[groups[0]][0][0]
        idx, tab = P.episode_table(df0, src.ds_dir)
        pos = P.episode_positions(idx, len(tab))
        first_pos = np.array([p[0] if len(p) else -1 for p in pos], dtype=np.int64)
        prev = P.previous_window(df0, first_pos)
        eps = np.flatnonzero(tab["windows"].to_numpy() > 0)
        chk.equal(f"{st}: windows of the episodes == attack windows", bool(np.array_equal(idx >= 0, df0["y_true"].to_numpy() != C.NORMAL)), True)
        for g in groups:
            dfs, thrs = loaded[g]
            ones = np.ones((1, len(eps)))
            pts = [seed_stats(P.episode_alarms(hits(df, t, ARGMAX), pos, prev), eps, ones) for df, t in zip(dfs, thrs)]
            for k, m in (("delay_median_s", "delay_median_s"), ("delay_p95_s", "delay_p95_s"), ("found", "episodes_detected_any")):
                v = np.array([p[k][0] for p in pts], float)
                chk.close(f"{st} {g} {m}", float(np.nanmean(v)) if np.isfinite(v).any() else None, pub["table"][g][m]["value"], 1e-9)
    return chk.result()          # d2p_episodes.main_flow writes it, then stops on a mismatch


# ----------------------------------------------------------------------------------------------------- report
def report(o: dict, mode: str) -> str:
    pp = (lambda x: "—" if x is None else f"{100 * x:.1f}")
    ss = (lambda x: "—" if x is None else f"{x:.1f}")
    L = [f"# [П] 9. Задержка обнаружения по видам ({mode})", "",
         "Пометка: post hoc. Отсчёт от первого окна эпизода до первого окна с тревогой, номер окна × 0,1 с; медиана и 95-й "
         "процентиль по найденным эпизодам; рядом доля найденных. 95 % интервалы бутстрепа.", ""]
    for st in SERIES:                 # every declared series must be there: a missing one stops the report
        s = o[st]
        L += [f"## `{st}`", "", "| Модель | Уровень | Вид | Эпизодов | Найдено, % | Медиана, с | p95, с | На первом окне, % | "
              "Тревога до эпизода, % |", "|---|---|---|---|---|---|---|---|---|"]
        for g, d in s["groups"].items():
            for lv, dk in d["levels"].items():
                for k, r in dk.items():
                    L.append(f"| {g} | {lv} | {k} | {r['episodes']} | {pp(r['found']['value'])} [{pp(r['found']['lo'])}; "
                             f"{pp(r['found']['hi'])}] | {ss(r['delay_median_s']['value'])} [{ss(r['delay_median_s']['lo'])}; "
                             f"{ss(r['delay_median_s']['hi'])}] | {ss(r['delay_p95_s']['value'])} | {pp(r['first']['value'])} | "
                             f"{pp(r['before']['value'])} |")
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
    ap.add_argument("--out-dir", default=None, help="write the summary there instead of results/article_d2/posthoc/p09")
    return P.main_flow(ITEM, ap.parse_args(), selfcheck, compute, report)


if __name__ == "__main__":
    sys.exit(main())
