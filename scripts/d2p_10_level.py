"""[P] 10 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md of the main repository, declared
13.11.2026 before any code): the level of the tests of the openings on artificial data. No data of any series is read.

Schemes of the openings, called through the functions of the opening scripts themselves (not copies):
  two-level bootstrap (S1, U1, F2): d2_eval.compare (runs with replacement jointly, then the seeds of each model with
      replacement, independently), one-sided p = (1 + #{delta* <= 0}) / (1 + B) as in d2_eval.py, d2u_eval.py,
      d2f_eval.py; rejection when p < 0.05;
  non-inferiority (S5; U2, F1, R2): the same d2_eval.compare, decision by the percentile bound: S5 confirmed when the
      5th percentile of delta* is above -margin, U2, F1, R2 when the 95th percentile is below +margin. At zero effect the
      rule with margin 0 is counted (q05 > 0, q95 < 0): without clipping a shift of one model moves the point and every
      replicate by the same amount, so this is the rate of confirming non-inferiority at the boundary of its null;
  bootstrap over the runs for the ensembles (R1): d2_eval.compare on one-row matrices, as d2r_eval.py calls it for the
      ensembles (seed draws of one seed only), the same p rule.
Measures per grid point: the rejection rate without an effect at the one-sided level of 5 %, the coverage of the
two-sided 95 % percentile interval and of the one-sided 95 % bounds (lower: q05 <= 0; upper: q95 >= 0), each with its
Monte Carlo standard error. Auxiliary (not in the plan, diagnostics): the rate for the other direction (the R3 form,
p = (1 + #{delta* >= 0}) / (1 + B)), the mean point estimate, the SD of the point estimates over the artificial series
and the mean SD of the replicates.

Model of an artificial series (plan): value of the cell (run r, seed s) of model M = mu + a_r^M + e_rs^M clipped to
[0, 1]; (a_r^A, a_r^B) bivariate normal, variance rho sigma^2 each, correlation 0.5; e_rs^M ~ N(0, (1 - rho) sigma^2)
independent. No effect: both models have the same mu. The ensemble of a model in a run is the mean of its seeds' cells
(the ensembles of R1 average the seeds; reading of the plan, see the report of part C). Grid (plan): runs 23, 24, 36, 96;
seeds of the two models 10 + 10, 10 + 5, 5 + 5; rho 0.1, 0.3, 0.5, 0.7, 0.9, 0.97; distributions without ties
(mu 0.5, sigma 0.05) and with ties at the bound (mu 0.95, sigma 0.3); 1000 artificial series per point, 2000 bootstrap
replicates. 144 points; all three schemes on the same series of a point.

Random numbers: the generator of the item, numpy default_rng(20261113 + 100 * 10) (d2p_common.rng), draws one 63-bit
seed per point in the grid order (distribution, runs, seeds, rho); a point runs on default_rng(its seed), drawing per
artificial series in this order: z1 (R), z2 (R), e of model A (S_A, R), e of model B (S_B, R), the draws of
d2_eval.compare for the two-level and non-inferiority schemes, the draws of d2_eval.compare for the ensembles. The result
of a point depends only on its seed and the code: points run in parallel processes, each saved to a checkpoint file; an
interrupted run continues from the saved points. A checkpoint carries the parameters of its point, its seed and the code
it was computed with (commit, sha256 of this script and of scripts/d2_eval.py, numpy version); one of other parameters
or other code is refused.

Modes: the main mode (the full grid with the numbers of the plan, 1000 series and 2000 replicates) only on the tagged code
(d2p_common.require_tag), checkpoints in results/article_d2/posthoc/p10/ckpt unless --ckpt; --dev: any --n-series and
--boot, no tag check, summary dev_summary, checkpoints only into a given --ckpt; --time: timing of a few points, no
summary, checkpoints only into a given --ckpt (never the directory of the main mode); --selfcheck: no count.

    PYTHONPATH=src python scripts/d2p_10_level.py [--workers 24]            # full grid -> results/.../p10/summary.json
    PYTHONPATH=src python scripts/d2p_10_level.py --time 0,57,100,143 [--ckpt DIR]   # timing of a few points
    PYTHONPATH=src python scripts/d2p_10_level.py --dev --n-series 20 --boot 100
    PYTHONPATH=src python scripts/d2p_10_level.py --selfcheck
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402
import d2_eval as E  # noqa: E402
import d2f_eval as F  # noqa: E402
import d2r_eval as RE  # noqa: E402
import d2u_eval as U  # noqa: E402

ITEM = 10
DISTS = (("no_ties", 0.5, 0.05), ("ties", 0.95, 0.3))
RUNS = (23, 24, 36, 96)
SEEDS = ((10, 10), (10, 5), (5, 5))
RHOS = (0.1, 0.3, 0.5, 0.7, 0.9, 0.97)
CORR_RUNS = 0.5
N_SERIES = 1000
N_BOOT = 2000
ALPHA = 0.05
QS = (2.5, 5.0, 95.0, 97.5)
# columns of the per-series record of one scheme
FIELDS = ("point", "p_pos", "p_neg", "q025", "q05", "q95", "q975", "rep_sd")
MARGINS = dict(S5=E.NI_MARGIN, U2=U.NI_MARGIN, F1=F.NI_MARGIN, R2=RE.NI_MARGIN)


def grid() -> list:
    """The 144 points in the fixed order: distribution, runs, seeds, rho."""
    pts = []
    for dist, mu, sigma in DISTS:
        for r in RUNS:
            for sa, sb in SEEDS:
                for rho in RHOS:
                    pts.append(dict(dist=dist, mu=mu, sigma=sigma, runs=r, seeds_a=sa, seeds_b=sb, rho=rho))
    return pts


def point_seeds(n: int) -> np.ndarray:
    """One seed per grid point, drawn in the grid order from the generator of the item."""
    return C.rng(ITEM).integers(0, np.iinfo(np.int64).max, size=n, dtype=np.int64)


def check_functions() -> dict:
    """The openings call d2_eval.compare: the evaluation modules of the four studies hold the very same function."""
    same = dict(d2u_eval=U.E.compare is E.compare, d2f_eval=F.E.compare is E.compare,
                d2r_eval=RE.E.compare is E.compare, d2r_draws=RE.E.draws is E.draws)
    if not all(same.values()):
        raise C.InputMismatch(f"the opening scripts do not share d2_eval.compare: {same}")
    return same


def cells(gen: np.random.Generator, r: int, sa: int, sb: int, rho: float, mu: float, sigma: float):
    """(A (S_A, R), B (S_B, R)) of one artificial series without an effect."""
    z1 = gen.standard_normal(r)
    z2 = gen.standard_normal(r)
    sd_run, sd_cell = np.sqrt(rho) * sigma, np.sqrt(1.0 - rho) * sigma
    a_a = sd_run * z1
    a_b = sd_run * (CORR_RUNS * z1 + np.sqrt(1.0 - CORR_RUNS ** 2) * z2)
    A = np.clip(mu + a_a[None, :] + sd_cell * gen.standard_normal((sa, r)), 0.0, 1.0)
    B = np.clip(mu + a_b[None, :] + sd_cell * gen.standard_normal((sb, r)), 0.0, 1.0)
    return A, B


def record(point: float, reps: np.ndarray, n_boot: int) -> list:
    q = np.percentile(reps, QS)
    return [point, (1 + int((reps <= 0).sum())) / (1 + n_boot), (1 + int((reps >= 0).sum())) / (1 + n_boot),
            q[0], q[1], q[2], q[3], float(np.std(reps, ddof=1))]


def run_point(pt: dict, seed: int, n_series: int = N_SERIES, n_boot: int = N_BOOT) -> dict:
    """Both record arrays (n_series, len(FIELDS)) of one grid point: 'two' (two-level and non-inferiority) and 'ens'."""
    gen = np.random.default_rng(int(seed))
    two = np.empty((n_series, len(FIELDS)))
    ens = np.empty((n_series, len(FIELDS)))
    t0 = time.perf_counter()
    for i in range(n_series):
        A, B = cells(gen, pt["runs"], pt["seeds_a"], pt["seeds_b"], pt["rho"], pt["mu"], pt["sigma"])
        point, reps, n = E.compare(A, B, gen, n_boot)
        if n != pt["runs"]:
            raise RuntimeError("compare dropped runs of an artificial series")
        two[i] = record(point, reps, n_boot)
        point, reps, n = E.compare(A.mean(axis=0, keepdims=True), B.mean(axis=0, keepdims=True), gen, n_boot)
        ens[i] = record(point, reps, n_boot)
    return dict(two=two, ens=ens, seconds=time.perf_counter() - t0)


def _ckpt_path(ckpt: Path, k: int) -> Path:
    return ckpt / f"point_{k:03d}.npz"


# the code a point result depends on: this script (cells, run_point, record) and scripts/d2_eval.py (compare, draws,
# boot_mean)
CODE_FILES = (Path(__file__).resolve(), Path(E.__file__).resolve())


def code_fingerprint() -> dict:
    """The code a checkpoint is computed with: the commit, the sha256 of this script and of scripts/d2_eval.py, and the
    numpy version (its generator and percentiles)."""
    return dict(commit=C.git("rev-parse", "HEAD"), numpy=np.__version__,
                sha256={C.rel(p): C.sha256(p) for p in CODE_FILES})


def _params(pt: dict, n_series: int, n_boot: int, code: dict) -> str:
    return json.dumps(dict(pt, n_series=n_series, n_boot=n_boot, code=code), sort_keys=True)


def _task(args):
    k, pt, seed, n_series, n_boot, ckpt, code = args
    res = run_point(pt, seed, n_series, n_boot)
    if ckpt is not None:
        tmp = _ckpt_path(Path(ckpt), k).with_suffix(".tmp.npz")
        np.savez(tmp, two=res["two"], ens=res["ens"], seconds=res["seconds"], seed=np.int64(seed),
                 params=_params(pt, n_series, n_boot, code))
        os.replace(tmp, _ckpt_path(Path(ckpt), k))
    return k, res


def load_ckpt(ckpt: Path, k: int, pt: dict, seed: int, n_series: int, n_boot: int, code: dict):
    p = _ckpt_path(ckpt, k)
    if not p.exists():
        return None
    z = np.load(p, allow_pickle=False)
    got = json.loads(str(z["params"]))
    if got.get("code") != code:
        raise SystemExit(f"{p}: checkpoint of other code ({got.get('code')}, now {code}); remove it or use another "
                         f"--ckpt")
    if str(z["params"]) != _params(pt, n_series, n_boot, code) or int(z["seed"]) != int(seed):
        raise SystemExit(f"{p}: checkpoint of other parameters or seed; remove it or use another --ckpt")
    return dict(two=z["two"], ens=z["ens"], seconds=float(z["seconds"]))


def compute(points: list, seeds: np.ndarray, which: list, workers: int, ckpt, n_series: int, n_boot: int,
            log=print, code: dict = None) -> dict:
    """Results of the points `which` (indices into points): checkpoints of the same parameters, seed and code reused,
    the rest in a process pool."""
    code = code_fingerprint() if code is None else code
    out, todo = {}, []
    for k in which:
        got = load_ckpt(Path(ckpt), k, points[k], seeds[k], n_series, n_boot, code) if ckpt is not None else None
        if got is not None:
            out[k] = got
        else:
            todo.append(k)
    if ckpt is not None:
        Path(ckpt).mkdir(parents=True, exist_ok=True)
    if log and out:
        log(f"{len(out)} points from the checkpoints in {ckpt}")
    # largest first (load balance); the results do not depend on the order
    todo.sort(key=lambda k: -cost_units(points[k]))
    args = [(k, points[k], int(seeds[k]), n_series, n_boot, None if ckpt is None else str(ckpt), code) for k in todo]
    if workers <= 1:
        for a in args:
            k, res = _task(a)
            out[k] = res
            if log:
                log(f"{time.strftime('%H:%M:%S')} point {k}: {res['seconds']:.1f} s")
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_task, a) for a in args]
            for f in as_completed(futs):
                k, res = f.result()
                out[k] = res
                if log:
                    log(f"{time.strftime('%H:%M:%S')} point {k}: {res['seconds']:.1f} s ({len(out)}/{len(which)})")
    return out


def cost_units(pt: dict) -> float:
    """Work of one artificial series: runs times the seed rows of both schemes (two-level A and B, ensembles 1 + 1)."""
    return pt["runs"] * (pt["seeds_a"] + pt["seeds_b"] + 2)


def rate(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=bool)
    p = float(x.mean())
    return dict(rate=p, mc_se=float(np.sqrt(p * (1.0 - p) / len(x))))


def measures(res: dict) -> dict:
    """Rates of one point from its record arrays (true difference 0)."""
    out = {}
    for scheme, arr in (("two_level", res["two"]), ("ensemble", res["ens"])):
        c = {f: arr[:, i] for i, f in enumerate(FIELDS)}
        m = dict(reject=rate(c["p_pos"] < ALPHA),
                 coverage_two_sided=rate((c["q025"] <= 0.0) & (c["q975"] >= 0.0)),
                 coverage_lower=rate(c["q05"] <= 0.0), coverage_upper=rate(c["q95"] >= 0.0),
                 aux_reject_other_direction=rate(c["p_neg"] < ALPHA),
                 aux_mean_point=float(c["point"].mean()), aux_sd_point=float(c["point"].std(ddof=1)),
                 aux_mean_rep_sd=float(c["rep_sd"].mean()))
        m["aux_se_ratio"] = (m["aux_mean_rep_sd"] / m["aux_sd_point"]) if m["aux_sd_point"] > 0 else None
        if scheme == "two_level":
            m["ni_lower_reject"] = rate(c["q05"] > 0.0)       # S5 form, margin 0
            m["ni_upper_reject"] = rate(c["q95"] < 0.0)       # U2, F1, R2 form, margin 0
        out[scheme] = m
    return out


def estimate(points: list, timed: dict, workers: int) -> dict:
    """Seconds of the full grid from the timed points: a + b * cost units per point (least squares), then the makespan
    of the largest-first assignment to the workers."""
    ks = sorted(timed)
    x = np.array([cost_units(points[k]) for k in ks], dtype=float)
    y = np.array([timed[k]["seconds"] for k in ks], dtype=float)
    if len(set(x)) >= 2:
        b, a = np.polyfit(x, y, 1)
    else:
        a, b = 0.0, float(y.mean() / x.mean())
    pred = [max(0.0, a + b * cost_units(p)) for p in points]
    loads = [0.0] * max(1, workers)
    for t in sorted(pred, reverse=True):
        i = int(np.argmin(loads))
        loads[i] += t
    return dict(timed={int(k): dict(point=points[k], seconds=timed[k]["seconds"]) for k in ks},
                fit=dict(a=float(a), b=float(b)), cpu_seconds=float(sum(pred)), workers=workers,
                wall_seconds=float(max(loads)))


def report_md(points: list, seeds: np.ndarray, meas: dict, meta_extra: dict) -> str:
    pp = lambda r: f"{100 * r['rate']:.1f}"   # noqa: E731
    L = ["# [П] 10. Уровень тестов вскрытий на искусственных данных", "",
         f"Сетка плана: {len(points)} точек; {meta_extra['n_series']} искусственных серий на точку, "
         f"{meta_extra['n_boot']} повторов бутстрепа. Стандартная ошибка доли около 0,7 п. п. при 5 %. Истинная разность 0. "
         "Схемы: двухуровневый бутстреп `d2_eval.compare` (S1, U1, F2: отклонение при p < 0,05); «не хуже» (тот же "
         "`compare`; правило S5 «5-й процентиль > 0» и правило U2, F1, R2 «95-й процентиль < 0», то есть с границей 0); "
         "бутстреп по прогонам для ансамблей (`compare` на строке ансамбля, R1).", "",
         "Столбцы: откл. — частота отклонения на одностороннем уровне 5 %; покр. 2 — покрытие двустороннего 95 % интервала; "
         "покр. н / в — покрытие нижней / верхней односторонней 95 % границы; НХ н / в — правило «не хуже» S5 / U2, F1, R2 "
         "с границей 0 (без обрезки равно уровню «не хуже» на границе его нулевой гипотезы). Всё в процентах.", "",
         "| Распр. | Прогонов | Seed | ρ | Двухур.: откл. | покр. 2 | покр. н | покр. в | НХ н | НХ в | Ансамбль: откл. | покр. 2 | покр. н | покр. в |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, pt in enumerate(points):
        m = meas[k]
        t, e = m["two_level"], m["ensemble"]
        L.append(f"| {pt['dist']} | {pt['runs']} | {pt['seeds_a']} + {pt['seeds_b']} | {pt['rho']:g} | {pp(t['reject'])} | "
                 f"{pp(t['coverage_two_sided'])} | {pp(t['coverage_lower'])} | {pp(t['coverage_upper'])} | "
                 f"{pp(t['ni_lower_reject'])} | {pp(t['ni_upper_reject'])} | {pp(e['reject'])} | "
                 f"{pp(e['coverage_two_sided'])} | {pp(e['coverage_lower'])} | {pp(e['coverage_upper'])} |")
    L += ["", "Вспомогательное (вне плана, диагностика) — в `summary.json`: частота для другого направления (форма R3), "
          "средняя точечная оценка, разброс точечных оценок по сериям и средний разброс повторов."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 1) - 8))
    ap.add_argument("--ckpt", default=None, help="checkpoint directory (main mode: default results/article_d2/posthoc/"
                    "p10/ckpt; --time and --dev: none unless given, never the one of the main mode)")
    ap.add_argument("--time", default=None, help="comma-separated point indices: time them, write no summary")
    ap.add_argument("--n-series", type=int, default=N_SERIES)
    ap.add_argument("--boot", type=int, default=N_BOOT)
    ap.add_argument("--name", default=None, help="name of the summary file (--dev only; default dev_summary)")
    ap.add_argument("--dev", action="store_true", help="any --n-series / --boot, no tag check; summary dev_summary")
    ap.add_argument("--selfcheck", action="store_true", help="check that the openings share d2_eval.compare; no count")
    a = ap.parse_args()
    points = grid()
    seeds = point_seeds(len(points))
    same = check_functions()
    if a.selfcheck:
        print(json.dumps(dict(functions=same, points=len(points), first_seeds=[int(s) for s in seeds[:4]]), indent=1))
        return 0
    plan = a.n_series == N_SERIES and a.boot == N_BOOT
    main_ckpt = C.POSTHOC / C.item_tag(ITEM) / "ckpt"
    if a.time is not None or a.dev:
        ckpt = Path(a.ckpt) if a.ckpt else None
        if ckpt is not None and ckpt.resolve() == main_ckpt.resolve():
            raise SystemExit(f"--time and --dev do not write into the checkpoints of the main mode ({C.rel(main_ckpt)})")
        if a.dev and a.name == "summary":
            raise SystemExit("--dev does not write summary.json (the summary of the main mode)")
    else:
        if not plan:
            raise SystemExit(f"main mode: {N_SERIES} artificial series and {N_BOOT} bootstrap replicates per point (plan, "
                             f"[П] 10), not {a.n_series} and {a.boot}; other numbers only with --dev")
        if a.name not in (None, "summary"):
            raise SystemExit("main mode: the summary is summary.json; --name only with --dev")
        C.require_tag(False)
        ckpt = Path(a.ckpt) if a.ckpt else main_ckpt
    if a.time is not None:
        which = [int(x) for x in a.time.split(",") if x.strip()]
        t0 = time.perf_counter()
        res = compute(points, seeds, which, min(a.workers, len(which)), ckpt, a.n_series, a.boot)
        wall = time.perf_counter() - t0
        est = estimate(points, res, a.workers)
        est.update(timing_wall_seconds=wall, n_series=a.n_series, n_boot=a.boot)
        print(json.dumps(est, indent=1, ensure_ascii=False, default=float))
        return 0
    t0 = time.perf_counter()
    res = compute(points, seeds, list(range(len(points))), a.workers, ckpt, a.n_series, a.boot)
    meas = {k: measures(res[k]) for k in range(len(points))}
    obj = dict(grid=dict(dists=[dict(name=d, mu=m, sigma=s) for d, m, s in DISTS], runs=list(RUNS),
                         seeds=[list(s) for s in SEEDS], rho=list(RHOS), corr_runs=CORR_RUNS),
               n_series=a.n_series, n_boot=a.boot, alpha_one_sided=ALPHA, margins_of_the_openings=MARGINS,
               functions=same, wall_seconds=time.perf_counter() - t0,
               points=[dict(index=k, seed=int(seeds[k]), seconds=res[k]["seconds"], **points[k], **meas[k])
                       for k in range(len(points))])
    extra = dict(n_boot=a.boot, n_series=a.n_series, plan_parameters=plan,
                 checkpoints=None if ckpt is None else C.rel(ckpt))
    name = a.name or ("dev_summary" if a.dev else "summary")
    C.write_summary(ITEM, obj, report_md(points, seeds, meas, extra), name=name, mode="dev" if a.dev else "main",
                    extra_meta=extra, n_boot=a.boot)
    print(f"written {C.rel(C.OUT(ITEM) / (name + '.json'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
