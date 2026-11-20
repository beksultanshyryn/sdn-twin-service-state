"""Post hoc analysis of article D2, item [П] 5 (docs/article_d2/protocol_posthoc.md of the main repository, section 4):
S1 by early and late episodes; detected windows against the number of connections.

A. d2fresh, slow HTTP and HTTP flood, models of the main study (dtcatgard_S minus dtcatgard_noS, frozen thresholds of
   FPR 1 % and 0.1 % of each seed). Early episode: start earlier than 900 s from the run start (run_start of the
   scenario log); late: the others. The measure of a run is the S1 measure (d2_eval.run_matrix) restricted to the windows
   of the early (late) episodes of the kind: the mean over the seeds of the share of those windows above the seed's
   threshold; runs without such windows are skipped. Difference with S minus without S over the runs that have them,
   two-level bootstrap (d2_eval.compare: runs with replacement jointly, seeds of each model independently), next to it
   the value of each model (d2_eval.single). The same on the windows of the first 20 s of every episode (end of the last
   tick in [start, start + 20 s)), because early episodes are shorter (20-60 s against 120 s).
B. Episodes of slow HTTP on d2fresh and d2u (main models), d2ffresh (dtcatgard_Sf / noSf) and d2rfresh (dtcatgard_Sr /
   noSr, per seed): the share of the episode's windows above the seed's threshold of FPR 1 %, mean over the seeds, against
   the actual number of connections (attack_end.measured: the sum of open_max over the attackers; main), the planned one
   (params.conns x the number of attackers), the start (s from the run start) and the duration; Spearman rank
   correlation, interval by the bootstrap over the runs (the episodes of the drawn runs with their multiplicity); the
   number of episodes with fewer than 256 connections (actual; planned next to it); the table of every episode.

Generator default_rng(20261113 + 100 * 5), 10 000 replicates, drawn in this order:
  A: for kind in (slow_http, http_flood), for windows in (whole episode, first 20 s), for level in (0.01, 0.001), for
     part in (early, late): compare(S, noS), single(S), single(noS);
  B: for series in (d2fresh, d2u, d2ffresh, d2rfresh), for model in (with S, without S), for x in (actual connections,
     planned connections, start, duration): runs drawn with replacement among the runs with such episodes (no draw when
     fewer than 3 episodes have both values).

Modes: --selfcheck (sha256 of the inputs; S1 and S5 of the main opening repeated exactly with its default_rng(0)
sequence; the published TPR of slow HTTP / HTTP flood of the pair models at FPR 1 % and 0.1 % in the four summaries;
the windows of the episodes of the scenario logs equal the labelled windows of the kinds; nothing new is computed);
--dev (development data: validation predictions of the frozen models, no tag check); main mode only at the tag
d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_05_early_late.py [--selfcheck | --dev] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402

ITEM = 5
KINDS_A = ("DDoS:slow_http", "DDoS:http_flood")
WSETS = ("episode", "first20")
PARTS = ("early", "late")
SERIES_B = ("fresh", "d2u", "flash", "random")
X_B = ("open_max_sum", "conns_planned", "a", "duration")
X_NAMES = {"open_max_sum": "соединений по факту (сумма open_max)", "conns_planned": "соединений по плану (conns × атакующие)",
           "a": "начало, с от начала прогона", "duration": "длительность, с"}
SLOW = "DDoS:slow_http"
LV_TAG = {0.01: "1", 0.001: "0.1"}


# ----------------------------------------------------------------------------------------------------- A
def part_a(src: P.Source, gen, n_boot: int) -> dict:
    gS, gN = C.PAIRS[src.study]
    (dS, tS), (dN, tN) = src.group(gS), src.group(gN)
    df0 = dS[0]
    runs = C.runs_of(df0)
    te = C.window_end_time(df0, src.ds_dir)
    idx, tab = P.episode_table(df0, src.ds_dir)
    first = P.first_seconds_mask(te, idx, tab, P.FIRST_S)
    out = {}
    for kind in KINDS_A:
        km = C.kind_mask(df0, [kind])
        rows = {"early": tab.index[(tab["kind"] == kind) & tab["early"]].to_numpy(),
                "late": tab.index[(tab["kind"] == kind) & ~tab["early"]].to_numpy()}
        out[kind] = {}
        for ws in WSETS:
            out[kind][ws] = {}
            for lv in C.LEVELS:
                out[kind][ws][LV_TAG[lv]] = {}
                for part in PARTS:
                    m = km & P.episode_mask(idx, rows[part])
                    if ws == "first20":
                        m &= first
                    A = C.mask_matrix(dS, tS, m, runs, lv)
                    B = C.mask_matrix(dN, tN, m, runs, lv)
                    d = C.boot_two_level(A, gen, B, n_boot)
                    sa = C.boot_two_level(A, gen, None, n_boot)
                    sb = C.boot_two_level(B, gen, None, n_boot)
                    sub = tab.loc[rows[part]]
                    out[kind][ws][LV_TAG[lv]][part] = dict(
                        d, S=sa, noS=sb, episodes=int(len(sub)), episodes_with_windows=int((sub["windows"] > 0).sum()),
                        windows=int(m.sum()), duration_s=dict(min=_f(sub["duration"].min()), max=_f(sub["duration"].max())))
    return dict(models=[gS, gN], runs=int(len(runs)), parts=out)


def _f(x):
    return None if x is None or not np.isfinite(x) else float(x)


# ----------------------------------------------------------------------------------------------------- B
def episode_shares(dfs, thrs, pos, level=0.01) -> np.ndarray:
    """Per episode: the share of its windows above the seed's threshold, mean over the seeds (NaN without windows)."""
    acc = np.zeros((len(dfs), len(pos)))
    for s, (df, t) in enumerate(zip(dfs, thrs)):
        hit = (1.0 - df["p_0"].to_numpy()) > t[level]
        acc[s] = [hit[p].mean() if len(p) else np.nan for p in pos]
    return acc.mean(axis=0)


def part_b(src: P.Source, gen, n_boot: int) -> dict:
    gS, gN = C.PAIRS[src.study]
    (dS, tS), (dN, tN) = src.group(gS), src.group(gN)
    df0 = dS[0]
    idx, tab = P.episode_table(df0, src.ds_dir)
    pos = P.episode_positions(idx, len(tab))
    share = {"S": episode_shares(dS, tS, pos), "noS": episode_shares(dN, tN, pos)}
    sel = np.flatnonzero((tab["kind"] == SLOW).to_numpy() & (tab["windows"] > 0).to_numpy())
    rows = []
    for e in sel:
        r = tab.iloc[e]
        rows.append(dict(run_name=r["run_name"], episode=int(r["id"]), victim=r["victim"], attackers=r["attackers"],
                         start_s=float(r["a"]), duration_s=float(r["duration"]), early=bool(r["early"]),
                         conns_param=_f(r["conns_param"]), n_attackers=int(r["n_attackers"]),
                         conns_planned=_f(r["conns_planned"]), open_max_sum=_f(r["open_max_sum"]),
                         open_max_attackers=int(r["open_max_n"]), connections_sum=_f(r["connections_sum"]),
                         windows=int(r["windows"]), share_S=_f(share["S"][e]), share_noS=_f(share["noS"][e])))
    spear = {}
    for model in ("S", "noS"):
        spear[model] = {}
        y_all = share[model][sel]
        for x_name in X_B:
            x_all = tab[x_name].to_numpy(dtype=float)[sel]
            ok = np.isfinite(x_all) & np.isfinite(y_all)
            x, y = x_all[ok], y_all[ok]
            run_of = tab["run"].to_numpy()[sel][ok]
            uruns, rpos = np.unique(run_of, return_inverse=True)
            if len(x) < 3:
                spear[model][x_name] = dict(rho=None, lo=None, hi=None, episodes=int(len(x)), runs=int(len(uruns)))
                continue
            rho = float(P.spearman_weighted(x, y)[0])
            rr = gen.integers(0, len(uruns), (n_boot, len(uruns)))
            w = C.run_weights(rr, len(uruns))[:, rpos]
            reps = P.spearman_weighted(x, y, w)
            spear[model][x_name] = dict(rho=None if not np.isfinite(rho) else rho, **P.pct(reps),
                                        episodes=int(len(x)), runs=int(len(uruns)),
                                        replicates_without_spread=int((~np.isfinite(reps)).sum()))
    om, pl = tab["open_max_sum"].to_numpy(float)[sel], tab["conns_planned"].to_numpy(float)[sel]
    below = dict(episodes=int(len(sel)), actual_below_256=int((om < 256).sum()), actual_missing=int((~np.isfinite(om)).sum()),
                 planned_below_256=int((pl < 256).sum()), planned_missing=int((~np.isfinite(pl)).sum()),
                 open_max_partial=int((tab["open_max_n"].to_numpy()[sel] < tab["n_attackers"].to_numpy()[sel]).sum()))
    return dict(models=[gS, gN], episodes=rows, spearman=spear, below_256=below)


# ----------------------------------------------------------------------------------------------------- selfcheck
def selfcheck() -> dict:
    chk = C.Check("[П] 5: S1, S5 и опубликованные доли окон")
    srcs = {st: P.Source(st) for st in SERIES_B}
    for s in srcs.values():
        s.verify()
    preds = {g: srcs["fresh"].group(g) for g in C.PAIRS["fresh"]}
    C.check_s1_s5(chk, C.s1_s5_replay(C.N_BOOT, preds))
    for st, src in srcs.items():
        pub = C.published(st)
        for g in C.PAIRS[st]:
            dfs, thrs = src.group(g)
            runs = C.runs_of(dfs[0])
            kinds = KINDS_A if st == "fresh" else (SLOW,)
            for kind in kinds:
                for lv in C.LEVELS:
                    M = C.run_matrix(dfs, thrs, [kind], lv, runs)
                    ok = ~np.isnan(M[0])
                    if st == "random":
                        want = pub["per_kind"][g][str(lv)][kind.split(":")[1]]
                    else:
                        want = pub["per_kind"][g][LV_TAG[lv]][kind]
                    chk.close(f"{st} {g} {kind} TPR {lv}", float(M[:, ok].mean()) if ok.any() else None, want["value"], 1e-12)
                    chk.equal(f"{st} {g} {kind} runs", int(ok.sum()), want["runs"])
        # structure: the windows of the episodes of the kinds = the labelled windows of the kinds
        df0 = src.group(C.PAIRS[st][0])[0][0]
        idx, tab = P.episode_table(df0, src.ds_dir)
        for kind in (KINDS_A if st == "fresh" else (SLOW,)):
            rows = tab.index[tab["kind"] == kind].to_numpy()
            chk.equal(f"{st} {kind}: windows of the episodes == labelled windows",
                      bool(np.array_equal(P.episode_mask(idx, rows), C.kind_mask(df0, [kind]))), True)
    return chk.result()          # d2p_episodes.main_flow writes it, then stops on a mismatch


# ----------------------------------------------------------------------------------------------------- report
def pp(x):
    return "—" if x is None else f"{100 * x:.1f}"


def report(o: dict, mode: str) -> str:
    L = [f"# [П] 5. S1 по ранним и поздним эпизодам; найденные окна против числа соединений ({mode})", "",
         "Пометка: post hoc. Ранний эпизод — начало раньше 900 с от начала прогона. Разность «с S минус без S» по прогонам с "
         "такими эпизодами; двухуровневый бутстреп, 10 000 повторов, двусторонний 95 % интервал.", ""]
    a = o["A"]
    L += [f"## A. `d2fresh`, модели {a['models'][0]} и {a['models'][1]}", "",
          "| Вид | Окна | FPR | Часть | Эпизодов | Прогонов | С S | Без S | Разность, п. п. | 95 % интервал |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for kind, d1 in a["parts"].items():
        for ws, d2 in d1.items():
            for lv, d3 in d2.items():
                for part, r in d3.items():
                    L.append(f"| {kind} | {'весь эпизод' if ws == 'episode' else 'первые 20 с'} | {lv} % | {part} | "
                             f"{r['episodes']} | {r['runs']} | {pp(r['S']['value'])} | {pp(r['noS']['value'])} | "
                             f"{pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] |")
    for st, b in o["B"].items():
        L += ["", f"## B. `{st}`: эпизоды медленного HTTP, модели {b['models'][0]} и {b['models'][1]} (FPR 1 %)", "",
              f"Эпизодов {b['below_256']['episodes']}; сумма соединений меньше 256: по факту {b['below_256']['actual_below_256']} "
              f"(нет записи {b['below_256']['actual_missing']}), по плану {b['below_256']['planned_below_256']}.", "",
              "| Модель | Против | ρ Спирмена | 95 % интервал | Эпизодов | Прогонов |", "|---|---|---|---|---|---|"]
        for model, d in b["spearman"].items():
            for x, r in d.items():
                f = (lambda v: "—" if v is None else f"{v:.3f}")
                L.append(f"| {model} | {X_NAMES[x]} | {f(r['rho'])} | [{f(r['lo'])}; {f(r['hi'])}] | {r['episodes']} | {r['runs']} |")
        L += ["", "| Прогон | Эпизод | Начало, с | Длит., с | План | Факт (open_max) | Окон | С S | Без S |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in b["episodes"]:
            L.append(f"| {r['run_name']} | {r['episode']} | {r['start_s']:.1f} | {r['duration_s']:.1f} | "
                     f"{'—' if r['conns_planned'] is None else int(r['conns_planned'])} | "
                     f"{'—' if r['open_max_sum'] is None else int(r['open_max_sum'])} | {r['windows']} | "
                     f"{pp(r['share_S'])} | {pp(r['share_noS'])} |")
    return "\n".join(L) + "\n"


def compute(mode: str, n_boot: int) -> dict:
    gen = C.rng(ITEM)
    dev = mode == "dev"
    src_a = P.Source("fresh", dev)
    src_a.verify()
    out = dict(A=part_a(src_a, gen, n_boot), B={})
    for st in SERIES_B:
        src = src_a if st == "fresh" else P.Source(st, dev)
        src.verify()
        out["B"][st] = part_b(src, gen, n_boot)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--out-dir", default=None, help="write the summary there instead of results/article_d2/posthoc/p05")
    return P.main_flow(ITEM, ap.parse_args(), selfcheck, compute, report)


if __name__ == "__main__":
    sys.exit(main())
