"""W6 of experiment [О] 1 of article D2, the rule of the ensemble as a parameter study by the author's rule of 18.10
(docs/article_d2/protocol_o1.md of the main repository, section 6.4; decision 11), on validation only.

Grid: (1) mean -- the score 1 - p_0 of the mean p_0 over the 10 seeds, the published rule (protocol_random.md:104,
d2r_eval.ensemble); (2) median -- the same with the median p_0 over the seeds; thresholds of (1) and (2): the quantile of
the level of the normal windows of validation (measures.val_thresholds); (3) majority -- an alarm when at least 6 of
the 10 seeds are strictly above their own thresholds at the quantile q of their normal validation scores, q one for all
seeds, chosen so that the share of normal validation windows with an alarm is at most the level and as close to it as
possible (the smallest such q; d2x_common.majority_q). Levels FPR 1 % and 0.1 %. Normal windows of validation: every
window labelled normal (the legitimate loads included, as for the thresholds of the models).
Criterion, written before the count: at FPR 0.1 % the largest mean over the attack kinds of validation of the share of
their windows found (the share over the windows of the kind, pooled over the validation runs); when the difference
from rule (1) is below 0.5 p.p., rule (1) stays. Ties between (2) and (3): the order of the grid. Every ensemble (with S
and without S) is chosen on its own.
Parts: (a) the frozen ensembles of the fourth study (dtcatgard_Sr, dtcatgard_noSr; their validation predictions, the 14
runs of d2rdevu, sha256 against the manifest 7c80880), after the declaration and before the series ->
results/article_d2/o1/w6_a.json; (b) the new ensembles (dtcatgard_Sx, dtcatgard_noSx; the 8 validation runs of d2xdev
of their validation predictions), after the training and before the freeze -> w6_b.json. Every point of the grid at both
levels is written (and printed); the chosen rule goes into the freeze manifest.

    PYTHONPATH=src python scripts/d2x_w6.py a|b [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run without DTCG_SERVICE and DTCG_DROP_FEATURES")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402

CRITERION_LEVEL = 0.001
MIN_GAIN = 0.005
COLS = ("id", "run", "y_true", "p_0", "variant")


def stack(vals: list) -> tuple:
    """(windows frame of the first seed, p_0 matrix (seeds, windows)) of validation frames sorted by id."""
    vs = [v.sort_values("id", kind="stable").reset_index(drop=True) for v in vals]
    for v in vs[1:]:
        if not np.array_equal(v["id"].to_numpy(), vs[0]["id"].to_numpy()):
            raise SystemExit("validation windows differ between seeds")
    return vs[0][["id", "run", "y_true", "variant"]], np.stack([v["p_0"].to_numpy(np.float64) for v in vs])


def kinds_of(w: pd.DataFrame) -> list:
    names = C.variants()
    v = w["variant"].to_numpy()[w["y_true"].to_numpy() != 0]
    return [names[int(k)] for k in sorted(np.unique(v))]


def rule_alarms(p0: np.ndarray, normal: np.ndarray, rule: str, level: float) -> tuple:
    """(alarm per window, threshold record) of one rule of the grid at one level, from validation."""
    if rule == "majority":
        q, thr, share = C.majority_q(1.0 - p0, normal, level)
        return C.majority_alarm(1.0 - p0, thr), dict(q=q, thresholds=thr, k=C.MAJORITY_K, val_share_at_q=share)
    s = C.ens_score(p0, rule)
    t = C.level_threshold(s, normal, level)
    return s > t, dict(threshold=t)


def grid(vals: list) -> dict:
    w, p0 = stack(vals)
    y = w["y_true"].to_numpy()
    normal = y == 0
    kinds = kinds_of(w)
    names = C.variants()
    var = w["variant"].to_numpy()
    out = dict(seeds=int(p0.shape[0]), windows=int(len(w)), normal_windows=int(normal.sum()), kinds=kinds, points={})
    for rule in C.ENS_RULES:
        out["points"][rule] = {}
        for lv in C.LEVELS:
            hit, rec = rule_alarms(p0, normal, rule, lv)
            per = {k: float(hit[(y != 0) & (var == names.index(k))].mean()) for k in kinds}
            out["points"][rule][C.lv_key(lv)] = dict(rec, val_fpr=float(hit[normal].mean()), kinds=per,
                                                     mean_over_kinds=float(np.mean(list(per.values()))))
    crit = {r: out["points"][r][C.lv_key(CRITERION_LEVEL)]["mean_over_kinds"] for r in C.ENS_RULES}
    best = C.ENS_RULES[0]
    for r in C.ENS_RULES[1:]:
        if crit[r] > crit[best]:
            best = r
    gain = crit[best] - crit["mean"]
    out.update(criterion=dict(level=CRITERION_LEVEL, values=crit, best=best, gain_over_mean=gain, min_gain=MIN_GAIN),
               selected=best if (best != "mean" and gain >= MIN_GAIN) else "mean")
    return out


def frozen_vals() -> dict:
    man = C.load_json(C.FROZEN_MANIFEST)["models"]
    out = {}
    for g in C.FROZEN_GROUPS:
        out[g] = []
        for e in man[g]:
            if C.sha256(C.absp(e["val"])) != e["val_sha256"]:
                raise SystemExit(f"{e['val']}: sha256 differs from the manifest 7c80880")
            out[g].append((e["val"], e["val_sha256"], pd.read_csv(C.absp(e["val"]), usecols=list(COLS))))
    return out


def new_vals() -> dict:
    union = C.load_light(C.UNION, service=False)
    names = C.run_name_map(union)
    out = {}
    for g, (d, _s) in C.NEW_GROUPS.items():
        out[g] = []
        for k in range(C.NEW_SEEDS):
            vp = C.absp(d) / f"seed_{k:02d}" / "val_predictions.csv"
            v = pd.read_csv(vp, usecols=list(COLS))
            v = v[v["run"].map(names).isin(C.VAL_RUNS_X).to_numpy()].reset_index(drop=True)
            if set(v["run"].map(names)) != set(C.VAL_RUNS_X):
                raise SystemExit(f"{vp}: not every validation run of d2xdev")
            out[g].append((str(Path(d) / f"seed_{k:02d}" / "val_predictions.csv"), C.sha256(vp), v))
    return out


def report(res: dict) -> str:
    pp = lambda x: f"{100 * x:.2f}"                    # noqa: E731
    L = [f"# W6, часть ({res['part']}): правило ансамбля на валидации", "",
         f"{res['validation']}. Критерий: при FPR 0,1 % наибольшее среднее по видам долей найденных окон; при разнице с "
         "правилом «среднее» меньше 0,5 п. п. остаётся «среднее».", ""]
    for g, r in res["ensembles"].items():
        L += [f"## {g}", "", f"Окон {r['windows']}, нормальных {r['normal_windows']}, seed {r['seeds']}. Выбрано: "
              f"**{r['selected']}** (лучшее по критерию {r['criterion']['best']}, выигрыш над «средним» "
              f"{pp(r['criterion']['gain_over_mean'])} п. п.).", "",
              "| Правило | Уровень | Порог / q | FPR валидации, % | Среднее по видам, % | " + " | ".join(r["kinds"]) + " |",
              "|---|---|---|---|---|" + "---|" * len(r["kinds"])]
        for rule, d in r["points"].items():
            for lv, x in d.items():
                t = f"q = {x['q']:.6f}" if "q" in x else f"{x['threshold']:.6g}"
                L.append(f"| {rule} | {lv} | {t} | {pp(x['val_fpr'])} | {pp(x['mean_over_kinds'])} | "
                         + " | ".join(pp(x["kinds"][k]) for k in r["kinds"]) + " |")
        L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("a", "b"))
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    if a.part == "a":
        vals, rel = frozen_vals(), C.W6_A
        where = "Замороженные ансамбли четвёртого исследования, 14 валидационных прогонов d2rdevu"
    else:
        vals, rel = new_vals(), C.W6_B
        where = "Новые ансамбли, 8 валидационных прогонов d2xdev"
    res = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol=C.PROTOCOL, part=a.part, validation=where,
               grid=list(C.ENS_RULES), majority_k=C.MAJORITY_K, levels=[C.lv_key(x) for x in C.LEVELS],
               criterion_level=CRITERION_LEVEL, min_gain=MIN_GAIN, ensembles={}, inputs={})
    for g, lst in vals.items():
        res["inputs"][g] = [dict(val=p, val_sha256=h) for p, h, _ in lst]
        res["ensembles"][g] = grid([v for _, _, v in lst])
    p = C.out_path(rel, a.out_dir)
    C.write_json(p, res)
    md = report(res)
    p.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
