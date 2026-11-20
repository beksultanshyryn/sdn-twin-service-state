"""[P] 10 of the post hoc plan of article D2: the simulation of the level of the tests of the openings
(scripts/d2p_10_level.py). Synthetic data only; run without DTCG_SERVICE."""
import os
import subprocess
import sys

import numpy as np
import pytest
from scipy.stats import norm

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)
for p in (os.path.join(REPO, "src"), os.path.join(REPO, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
import d2p_10_level as T  # noqa: E402


def predicted_reject(r, sa, sb, rho, scheme, corr=0.5, alpha=0.05):
    """Normal approximation of the one-sided rejection rate without an effect: the bootstrap variance of the scheme over
    the true variance of the point estimate (no clipping)."""
    var_true = (2 * rho * (1 - corr) + (1 - rho) * (1 / sa + 1 / sb)) / r
    var_boot = (r - 1) / r * var_true
    if scheme == "two_level":       # the seeds drawn again inside every run draw: their variance counted twice
        var_boot += (1 - rho) * (2 * r - 1) / r ** 2 * ((sa - 1) / sa ** 2 + (sb - 1) / sb ** 2)
    k = np.sqrt(var_boot / var_true)
    return float(1 - norm.cdf(norm.ppf(1 - alpha) * k))


def test_grid_order_and_seeds():
    pts = T.grid()
    assert len(pts) == 2 * 4 * 3 * 6 == 144
    assert pts[0] == dict(dist="no_ties", mu=0.5, sigma=0.05, runs=23, seeds_a=10, seeds_b=10, rho=0.1)
    assert pts[-1] == dict(dist="ties", mu=0.95, sigma=0.3, runs=96, seeds_a=5, seeds_b=5, rho=0.97)
    s1, s2 = T.point_seeds(len(pts)), T.point_seeds(len(pts))
    assert np.array_equal(s1, s2)
    want = np.random.default_rng(20261113 + 100 * 10).integers(0, np.iinfo(np.int64).max, size=144, dtype=np.int64)
    assert np.array_equal(s1, want) and len(set(s1.tolist())) == 144


def test_openings_share_compare():
    same = T.check_functions()
    assert all(same.values())


def test_cells_model():
    """Variance shares and the correlation of the run effects as declared (no clipping at mu 0.5, sigma 0.05)."""
    gen = np.random.default_rng(1)
    rho, sigma, r = 0.7, 0.05, 20000
    A, B = T.cells(gen, r, 3, 3, rho, 0.5, sigma)
    ra, rb = A.mean(axis=0), B.mean(axis=0)
    within = A - ra[None, :]
    assert abs(within.var(ddof=0) * 3 / 2 - (1 - rho) * sigma ** 2) < 0.05 * (1 - rho) * sigma ** 2
    # run means: rho sigma^2 + (1 - rho) sigma^2 / 3
    assert abs(ra.var() - (rho + (1 - rho) / 3) * sigma ** 2) < 0.05 * sigma ** 2
    cov = np.cov(ra, rb)[0, 1]
    assert abs(cov - 0.5 * rho * sigma ** 2) < 0.08 * rho * sigma ** 2
    At, Bt = T.cells(np.random.default_rng(2), 5000, 10, 10, 0.5, 0.95, 0.3)
    assert At.max() == 1.0 and (At == 1.0).mean() > 0.3 and At.min() >= 0.0       # mass at the bound (ties)


def test_run_point_deterministic():
    pt = T.grid()[7]
    a = T.run_point(pt, 12345, n_series=25, n_boot=200)
    b = T.run_point(pt, 12345, n_series=25, n_boot=200)
    assert np.array_equal(a["two"], b["two"]) and np.array_equal(a["ens"], b["ens"])
    c = T.run_point(pt, 12346, n_series=25, n_boot=200)
    assert not np.array_equal(a["two"], c["two"])


def test_parallel_and_checkpoints_equal_serial(tmp_path):
    pts = T.grid()
    seeds = T.point_seeds(len(pts))
    which = [0, 30, 100]
    serial = T.compute(pts, seeds, which, 1, None, 20, 150, log=None)
    par = T.compute(pts, seeds, which, 3, tmp_path / "ck", 20, 150, log=None)
    for k in which:
        assert np.array_equal(serial[k]["two"], par[k]["two"]) and np.array_equal(serial[k]["ens"], par[k]["ens"])
    again = T.compute(pts, seeds, which, 3, tmp_path / "ck", 20, 150, log=None)      # all from the checkpoints
    for k in which:
        assert np.array_equal(again[k]["two"], par[k]["two"])
    with pytest.raises(SystemExit):
        T.compute(pts, seeds, which, 1, tmp_path / "ck", 21, 150, log=None)            # other parameters


@pytest.mark.parametrize("rho", [0.1, 0.97])
def test_level_without_effect(rho):
    """Zero effect, small grid: rejection rates close to the normal approximation of each scheme (nominal 5 % for the
    run bootstrap of the ensembles; the two-level scheme conservative when the seeds carry much of the variance)."""
    pt = dict(dist="no_ties", mu=0.5, sigma=0.05, runs=23, seeds_a=10, seeds_b=10, rho=rho)
    n = 400
    res = T.run_point(pt, 20261113 + int(rho * 100), n_series=n, n_boot=400)
    m = T.measures(res)
    for scheme in ("two_level", "ensemble"):
        want = predicted_reject(23, 10, 10, rho, scheme)
        got = m[scheme]["reject"]["rate"]
        tol = 3 * np.sqrt(want * (1 - want) / n) + 0.015
        assert abs(got - want) <= tol, (scheme, rho, got, want)
        assert abs(m[scheme]["aux_mean_point"]) < 0.01
    if rho == 0.1:
        assert m["two_level"]["reject"]["rate"] < 0.03 and m["two_level"]["coverage_two_sided"]["rate"] > 0.97
    assert 0.02 <= m["ensemble"]["reject"]["rate"] <= 0.10
    # the non-inferiority rules at margin 0 mirror the one-sided coverages
    t = m["two_level"]
    assert abs(t["ni_lower_reject"]["rate"] - (1 - t["coverage_lower"]["rate"])) < 1e-12
    assert abs(t["ni_upper_reject"]["rate"] - (1 - t["coverage_upper"]["rate"])) < 1e-12


def test_ties_distribution_runs():
    pt = dict(dist="ties", mu=0.95, sigma=0.3, runs=24, seeds_a=10, seeds_b=5, rho=0.5)
    m = T.measures(T.run_point(pt, 99, n_series=60, n_boot=200))
    for scheme in ("two_level", "ensemble"):
        for key in ("reject", "coverage_two_sided", "coverage_lower", "coverage_upper"):
            assert 0.0 <= m[scheme][key]["rate"] <= 1.0


def test_estimate_makespan():
    pts = T.grid()
    timed = {0: dict(seconds=2.0), 71: dict(seconds=8.0)}
    est = T.estimate(pts, timed, 4)
    assert est["cpu_seconds"] > 0 and est["wall_seconds"] >= est["cpu_seconds"] / 4 - 1e-9


# ----------------------------------------------------------------------------------------------- code review 13.11
SCRIPT = os.path.join(REPO, "scripts", "d2p_10_level.py")


def run_script(*args, timeout=300):
    env = {k: v for k, v in os.environ.items() if k not in ("DTCG_SERVICE", "DTCG_DROP_FEATURES")}
    env["PYTHONPATH"] = os.path.join(REPO, "src")
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, env=env, cwd=REPO,
                          timeout=timeout)


def test_checkpoints_of_other_code_refused(tmp_path):
    """Finding 1: a checkpoint carries the code it was computed with (commit, sha256 of the script and d2_eval, numpy);
    a checkpoint of other code is refused, not reused."""
    pts = T.grid()
    seeds = T.point_seeds(len(pts))
    code = T.code_fingerprint()
    assert set(code["sha256"]) == {"scripts/d2p_10_level.py", "scripts/d2_eval.py"} and code["commit"]
    first = T.compute(pts, seeds, [5], 1, tmp_path / "ck", 10, 50, log=None, code=code)
    again = T.compute(pts, seeds, [5], 1, tmp_path / "ck", 10, 50, log=None, code=code)       # from the checkpoint
    assert np.array_equal(first[5]["two"], again[5]["two"])
    for other in (dict(code, sha256={k: "0" * 64 for k in code["sha256"]}), dict(code, commit="0" * 40),
                  dict(code, numpy="0.0")):
        with pytest.raises(SystemExit, match="other code"):
            T.compute(pts, seeds, [5], 1, tmp_path / "ck", 10, 50, log=None, code=other)


def test_main_mode_takes_only_the_numbers_of_the_plan(tmp_path):
    """Finding 4: other --n-series / --boot only with --dev (refused before the tag check and before any count)."""
    p = run_script("--n-series", "5", "--boot", "10", "--workers", "1", "--ckpt", str(tmp_path / "ck"))
    assert p.returncode != 0 and "only with --dev" in p.stderr and not (tmp_path / "ck").exists()


def test_main_mode_refused_before_the_tag(tmp_path):
    """Finding 1: the main mode runs only at a tag of CODE_TAGS (refused before any count)."""
    if T.C.code_tag_at_head() is not None:
        pytest.skip("a tag of the main mode is on HEAD: the main mode would run the full grid")
    p = run_script("--workers", "1", "--ckpt", str(tmp_path / "ck"))
    assert p.returncode != 0 and T.C.CODE_TAG in (p.stderr + p.stdout) and not (tmp_path / "ck").exists()


def test_time_writes_no_checkpoint_of_the_main_mode():
    """Finding 1: --time without --ckpt keeps no checkpoints; --time with the directory of the main mode is refused."""
    main_ck = T.C.POSTHOC / "p10" / "ckpt"
    state = lambda: sorted((p.name, p.stat().st_mtime_ns) for p in main_ck.glob("*")) if main_ck.exists() else None  # noqa: E731
    p10_existed, before = (T.C.POSTHOC / "p10").exists(), state()
    p = run_script("--time", "0", "--n-series", "2", "--boot", "20", "--workers", "1")
    assert p.returncode == 0, p.stderr
    assert state() == before and (T.C.POSTHOC / "p10").exists() == p10_existed
    p = run_script("--time", "0", "--n-series", "2", "--boot", "20", "--workers", "1", "--ckpt", str(main_ck))
    assert p.returncode != 0 and "checkpoints of the main mode" in p.stderr and state() == before
