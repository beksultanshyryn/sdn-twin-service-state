"""Power check of W5 on the development series of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the
main repository, section 9, declared before the recording), after d2xdev is recorded and its data set built, before the
first run of d2xfresh. No model is needed; no fresh data take part.

On the 24 runs of d2xdev (data/d2xdev_AP_fig3_1): the rule set R = {No. 2, No. 8, flood feature} (the flood feature
chosen on the 8 validation runs of d2xdev exactly as scripts/d2x_thresholds.py rules does) at equal actual FPR 1 %:
the smallest common quantile q of the three scores on the clean normal windows of d2xdev (section 7) with at most 1 %
of those windows alarmed; per run, the share of the windows of group (a) (crowds of the three forms together) and of
group (b) (slow legitimate clients) above R's thresholds; their standard deviation over the runs (sample, ddof = 1).
SE of R at N runs: sd / sqrt(N); SE of the model: the source of section 9, 0.41 p.p. over 96 runs, 0.41 * sqrt(96 / N)
p.p. (the declared value, used as printed), for both groups. Power at a true difference of -10 p.p.:
Phi(0.10 / sqrt(SE_R^2 + SE_model^2) - z_{1-0.05/2}), for (a) and (b) separately, without the factor sqrt(3) (the share
of group (a) in a run already pools its three crowds). N of branch AP: the smallest of 32, 40, 48 at which both powers
are at least 0.8; otherwise 48. Extra AP runs take seeds 2433-2448 after the 32 of the main part.

    PYTHONPATH=src python scripts/d2x_power.py [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from math import sqrt
from pathlib import Path

import numpy as np

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run without DTCG_SERVICE and DTCG_DROP_FEATURES")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402

SE_MODEL_96 = 0.0041          # 0.41 p.p. over 96 runs (protocol, section 9)
SRC_RUNS = 96
DIFF = 0.10
POWER_MIN = 0.80
FPR_CAP = 0.01


def power(sd: float, n: int) -> float:
    from scipy.stats import norm
    se = sqrt((sd / sqrt(n)) ** 2 + (SE_MODEL_96 * sqrt(SRC_RUNS / n)) ** 2)
    return float(norm.cdf(DIFF / se - norm.ppf(1 - C.ALPHA / 2)))


def compute(ds: C.Light) -> dict:
    flood_no, table = C.flood_selection(ds, C.ends_of_runs(ds, C.VAL_RUNS_X))
    w = C.Windows(ds, C.ends_of_runs(ds))
    nos = (2, 8, flood_no)
    scores = [C.rule_score(ds, w.ends, n) for n in nos]
    clean = w.clean_normal
    q, thr, fpr = C.common_q(scores, clean, FPR_CAP)
    hit = np.zeros(len(w), bool)
    for s, t in zip(scores, thr):
        hit |= s > t
    groups = {}
    for g, forms in C.W5_GROUPS.items():
        M = C.share_matrix([hit], w.loads(forms), w.run, w.runs)[0]
        ok = ~np.isnan(M)
        sd = float(np.std(M[ok], ddof=1)) if ok.sum() > 1 else float("nan")
        groups[g] = dict(forms=list(forms), runs_with_windows=int(ok.sum()), mean=float(np.mean(M[ok])) if ok.any() else None,
                         sd=sd, per_run={str(int(r)): (None if np.isnan(v) else float(v)) for r, v in zip(w.runs, M)},
                         power={str(n): power(sd, n) for n in C.N_AP_CHOICES})
    n_ap = next((n for n in C.N_AP_CHOICES if all(groups[g]["power"][str(n)] >= POWER_MIN for g in groups)),
                C.N_AP_CHOICES[-1])
    return dict(flood=dict(number=flood_no, feature=C.feature_of(flood_no), table=table),
                R=dict(numbers=list(nos), q=q, thresholds=thr, clean_fpr=fpr, clean_windows=int(clean.sum())),
                runs=int(len(w.runs)), groups=groups, n_ap=n_ap,
                extra_ap_seeds=list(C.AP_EXTRA_SEEDS[:n_ap - 32]),
                rule=("N_AP = smallest of 32, 40, 48 with the power of W5 (a) and (b) at -10 p.p. both >= 0.80, "
                      "SE_R = sd / sqrt(N), SE_model = 0.41 p.p. * sqrt(96 / N); else 48"))


def report(r: dict) -> str:
    pp = lambda x: "—" if x is None or x != x else f"{100 * x:.2f}"   # noqa: E731
    L = ["# [О] 1: проверка мощности W5 на `d2xdev`", "",
         f"Прогонов {r['runs']}; признак флуда № {r['flood']['number']} `{r['flood']['feature']}`; набор R при равной "
         f"фактической FPR 1 % по {r['R']['clean_windows']} чистым нормальным окнам: q = {r['R']['q']:.6f}, FPR "
         f"{pp(r['R']['clean_fpr'])} %.", "",
         "| Группа | Прогонов с окнами | Среднее, % | sd, п. п. | " + " | ".join(f"мощность при N = {n}" for n in C.N_AP_CHOICES)
         + " |", "|---|---|---|---|" + "---|" * len(C.N_AP_CHOICES)]
    for g, d in r["groups"].items():
        L.append(f"| {g} | {d['runs_with_windows']} | {pp(d['mean'])} | {pp(d['sd'])} | "
                 + " | ".join(f"{d['power'][str(n)]:.3f}" for n in C.N_AP_CHOICES) + " |")
    L += ["", f"**N ветви AP = {r['n_ap']}**" + (f"; добавочные seed {r['extra_ap_seeds'][0]}–{r['extra_ap_seeds'][-1]}."
                                                  if r["extra_ap_seeds"] else "; добавочных прогонов нет."), ""]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    ds = C.load_light(C.DEV_SET)
    res = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol=C.PROTOCOL,
               dev_set=dict(dir=C.DEV_SET, ticks_sha256=C.sha256(C.absp(C.DEV_SET) / "ticks.npz"),
                            fingerprint=ds.meta.get("fingerprint")), **compute(ds))
    p = C.out_path(C.POWER_CHECK, a.out_dir)
    C.write_json(p, res)
    md = report(res)
    p.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
