"""[P] 3 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md, section 4): differences "with S minus
without S" by kind.

  d2fresh: all 19 kinds of the attack set v2 and the five groups of d2_eval.KIND_GROUPS, FPR 1 % and 0.1 %,
      DT-CATGARD dtcatgard_S minus dtcatgard_noS, paired over the runs with the kind (d2_eval.compare), two-level
      bootstrap; delta, two-sided 95 % interval, lower one-sided 95 % bound (5th percentile of delta*). The rows of S1
      (slow_http, http_flood at FPR 1 %, as kind and as group) and S5 (floods at FPR 1 %) are confirmatory: their delta
      and interval are taken from results/article_d2/fresh/summary.json; their one-sided bound is the 5th percentile of
      the same replicates (the sequence of default_rng(0) of scripts/d2_eval.py repeated).
  the kinds outside the hypotheses of the other series, with the models of their own study: d2u (reflection_np,
      pulse_feint, slow_http; dtcatgard_S - dtcatgard_noS), d2ffresh (reflection_np, pulse_feint; dtcatgard_Sf -
      dtcatgard_noSf), d2rfresh (http_flood, reflection_np, pulse_feint, mimic_flood; dtcatgard_Sr - dtcatgard_noSr).
Generator default_rng(20261113 + 100 * 3), 10 000 replicates; order: studies fresh, d2u, flash, random; levels FPR 1 %,
0.1 %; rows in the order above (the confirmatory rows draw nothing).

--selfcheck: sha256 of the inputs; S1 and S5 reproduced exactly; per_kind point values and run counts of both models of
every row at both levels, and http_flood_gain.per_seed_fpr1 (point) of the fourth study. Nothing new is computed.
--dev: the same differences on the validation predictions of the development data (d2dev for the main models,
d2fdevu, d2rdevu); no tag check. Main mode: only at the tag d2posthoc1.

    cd ~/DT-CATGARD-d2 && PYTHONPATH=src python scripts/d2p_03_kind_diffs.py [--selfcheck | --dev]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402

ITEM = 3
V2_KINDS = list(C.VARIANTS[1:20])                      # the 19 kinds of the attack set v2
LEVELS = ((0.01, "1"), (0.001, "0.1"))
# study -> (row name -> kinds), with S group, without S group
ROWS = {
    "fresh": dict({k: [k] for k in V2_KINDS}, **{f"group:{g}": ks for g, ks in C.KIND_GROUPS.items()}),
    "d2u": {"DDoS:reflection_np": ["DDoS:reflection_np"], "DDoS:pulse_feint": ["DDoS:pulse_feint"],
            "DDoS:slow_http": ["DDoS:slow_http"]},
    "flash": {"DDoS:reflection_np": ["DDoS:reflection_np"], "DDoS:pulse_feint": ["DDoS:pulse_feint"]},
    "random": {"DDoS:http_flood": ["DDoS:http_flood"], "DDoS:reflection_np": ["DDoS:reflection_np"],
               "DDoS:pulse_feint": ["DDoS:pulse_feint"], "DDoS:mimic_flood": ["DDoS:mimic_flood"]},
}
# confirmatory rows of the main study at FPR 1 %: row -> (hypothesis, key in the summary)
CONFIRMATORY = {"DDoS:slow_http": ("S1", "slow_http"), "group:slow_http": ("S1", "slow_http"),
                "DDoS:http_flood": ("S1", "http_flood"), "group:http_flood": ("S1", "http_flood"),
                "group:floods": ("S5", None)}


def published_key(study: str, row: str) -> tuple:
    """(group key of the per_kind block, level keys) of a row in the summary of the study."""
    if study == "random":
        short = row.split(":", 1)[1]
        return short, {0.01: "0.01", 0.001: "0.001"}
    name = row.split(":", 1)[1] if row.startswith("group:") else row
    return name, {0.01: "1", 0.001: "0.1"}


def load(study: str, dev: bool):
    a, b = C.PAIRS[study]
    out = {}
    for g in (a, b):
        if dev:
            vals = C.sorted_frames(C.load_val(study, g))
            out[g] = (vals, [C.seed_thresholds(v, g) for v in vals])
        else:
            out[g] = C.load_group(study, g)
    C.check_same_windows({g: v[0] for g, v in out.items()})
    return out


def selfcheck(n_boot: int) -> C.Check:
    chk = C.Check("[P] 3: S1, S5, per_kind of both models of every row, http_flood_gain")
    for study in ROWS:
        C.verify_frozen(study)
    data = load("fresh", dev=False)
    rep = C.s1_s5_replay(n_boot, preds=data)
    C.check_s1_s5(chk, rep)
    for study, rows in ROWS.items():
        data = data if study == "fresh" else load(study, dev=False)
        pub = C.published(study)
        a, b = C.PAIRS[study]
        runs = C.runs_of(data[a][0][0])
        for row, kinds in rows.items():
            key, lkeys = published_key(study, row)
            for lv, _ in LEVELS:
                for g in (a, b):
                    M = C.run_matrix(*data[g], kinds, lv, runs)
                    ok = ~np.isnan(M[0])
                    want = pub["per_kind"][g][lkeys[lv]][key]
                    chk.close(f"{study} per_kind {g} {lkeys[lv]} {key}", float(M[:, ok].mean()) if ok.any() else None,
                              want["value"], 1e-12)
                    chk.equal(f"{study} per_kind runs {g} {lkeys[lv]} {key}", int(ok.sum()), want["runs"])
        if study == "random":
            A = C.run_matrix(*data[a], ["DDoS:http_flood"], 0.01, runs)
            B = C.run_matrix(*data[b], ["DDoS:http_flood"], 0.01, runs)
            ok = ~np.isnan(A[0]) & ~np.isnan(B[0])
            chk.close("random http_flood_gain per_seed_fpr1 delta", float(np.mean(A[:, ok].mean(0) - B[:, ok].mean(0))),
                      pub["http_flood_gain"]["per_seed_fpr1"]["delta"], 1e-12)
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
    for study in ROWS:
        C.verify_frozen(study)
    gen = C.rng(ITEM)
    res = dict(studies={}, source="validation predictions of the development data (--dev)" if a.dev else "fresh series")
    s1s5 = None
    if not a.dev:
        s1s5 = C.s1_s5_replay(a.boot, preds=load("fresh", dev=False))
        chk = C.Check("S1/S5 before the main computation")
        C.check_s1_s5(chk, s1s5)
        chk.raise_if_failed()
    for study, rows in ROWS.items():
        data = load(study, a.dev)
        A_, B_ = C.PAIRS[study]
        runs = C.runs_of(data[A_][0][0])
        out = {}
        for lv, tag in LEVELS:
            out[tag] = {}
            for row, kinds in rows.items():
                conf = CONFIRMATORY.get(row) if (study == "fresh" and lv == 0.01) else None
                if conf is not None and not a.dev:
                    hyp, key = conf
                    pub = C.published("fresh")[hyp]
                    pub = pub[key] if key else pub
                    src = s1s5[key] if key else s1s5["S5"]
                    reps_lo = float(np.percentile(src["reps"], 5))      # S1: not in the summary, same replicates
                    out[tag][row] = dict(delta=pub["delta"], lo=pub["lo"], hi=pub["hi"], runs=pub["runs"],
                                         lower_one_sided_95=pub.get("lower_one_sided_95", reps_lo),
                                         confirmatory=hyp, source="summary of the opening (results/article_d2/fresh/"
                                         "summary.json); one-sided bound: 5th percentile of the replicates of the opening")
                    continue
                M_a = C.run_matrix(*data[A_], kinds, lv, runs)
                M_b = C.run_matrix(*data[B_], kinds, lv, runs)
                if not (~np.isnan(M_a[0]) & ~np.isnan(M_b[0])).any():
                    out[tag][row] = dict(delta=None, lo=None, hi=None, lower_one_sided_95=None, runs=0)
                    continue
                d = C.boot_two_level(M_a, gen, M_b, a.boot)
                d.pop("upper_one_sided_95", None)
                ok = ~np.isnan(M_a[0])
                d.update(with_s=float(M_a[:, ok].mean()), without_s=float(M_b[:, ok].mean()))
                if conf is not None:
                    d["confirmatory"] = conf[0]
                out[tag][row] = d
        res["studies"][study] = dict(pair=[A_, B_], runs=int(len(runs)), rows=out)
    res["seconds"] = time.time() - t_start
    res["selfcheck"] = None if pre is None else pre.result()
    name = "summary_dev" if a.dev else "summary"
    C.write_summary(ITEM, res, md=report(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report(res))
    return 0


def report(o: dict) -> str:
    pp = lambda x: "—" if x is None else f"{100 * x:+.1f}"   # noqa: E731
    L = ["# [П] 3. Разности «с S минус без S» по видам, post hoc", "",
         f"Источник: {o['source']}. Разность в п. п., двусторонний 95 % интервал, нижняя односторонняя 95 % граница; "
         "двухуровневый бутстреп, парно по прогонам с видом. Строки S1 и S5 (FPR 1 %) — подтверждающие, числа из сводки "
         "вскрытия.", ""]
    for study, s in o["studies"].items():
        L += [f"## `{study}`: {s['pair'][0]} минус {s['pair'][1]}", "",
              "| Вид / группа | Прогонов | FPR 1 %: разность | интервал | нижняя граница | FPR 0,1 %: разность | интервал | "
              "нижняя граница |", "|---|---|---|---|---|---|---|---|"]
        for row in s["rows"]["1"]:
            r1, r01 = s["rows"]["1"][row], s["rows"]["0.1"][row]
            mark = f" ({r1['confirmatory']}, подтверждающая)" if r1.get("confirmatory") else ""
            L.append(f"| {row}{mark} | {r1['runs']} | {pp(r1['delta'])} | [{pp(r1['lo'])}; {pp(r1['hi'])}] | "
                     f"{pp(r1['lower_one_sided_95'])} | {pp(r01['delta'])} | [{pp(r01['lo'])}; {pp(r01['hi'])}] | "
                     f"{pp(r01['lower_one_sided_95'])} |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
