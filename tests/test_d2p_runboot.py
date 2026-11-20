"""Helpers of the post hoc items of wave 1, part C (scripts/d2p_runboot.py): exact run-bootstrap AUC and Spearman's rho
against brute force on replicated samples; the series map and the --dev guard. Synthetic data and development data only;
run without DTCG_SERVICE."""
import os
import subprocess
import sys

import numpy as np
import pytest
from scipy.stats import rankdata, spearmanr

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)
for p in (os.path.join(REPO, "src"), os.path.join(REPO, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
import d2p_common as C  # noqa: E402
import d2p_runboot as R  # noqa: E402


def brute_u(xa, ra, na, xb, rb, nb):
    U = np.zeros((na, nb))
    for a, r in zip(xa, ra):
        for b, s in zip(xb, rb):
            U[r, s] += 1.0 if a > b else (0.5 if a == b else 0.0)
    return U


def sample(gen, n, runs, ties=True):
    x = gen.integers(0, 6, n).astype(float) if ties else gen.normal(size=n)
    return x, gen.integers(0, runs, n)


@pytest.mark.parametrize("ties", [True, False])
def test_pair_counts_dense_and_search_equal_brute_force(ties):
    gen = np.random.default_rng(3)
    xa, ra = sample(gen, 120, 5, ties)
    xb, rb = sample(gen, 90, 4, ties)
    want = brute_u(xa, ra, 5, xb, rb, 4)
    assert np.array_equal(R.pair_counts(xa, ra, 5, xb, rb, 4), want)
    assert np.array_equal(R.pair_counts(xa, ra, 5, xb, rb, 4, dense_limit=0), want)       # per-run search
    assert R.pair_counts(xa[:0], ra[:0], 5, xb, rb, 4).sum() == 0


def test_auc_weighted_equals_sklearn_on_replicated_runs():
    from sklearn.metrics import roc_auc_score
    gen = np.random.default_rng(5)
    xa, ra = sample(gen, 300, 7)
    xb, rb = sample(gen, 250, 7)
    xa = xa + 0.7 * (ra % 2)
    U = R.pair_counts(xa, ra, 7, xb, rb, 7)
    na, nb = np.bincount(ra, minlength=7), np.bincount(rb, minlength=7)
    pooled = roc_auc_score(np.r_[np.ones(len(xa)), np.zeros(len(xb))], np.r_[xa, xb])
    assert abs(R.auc_weighted(U, na, nb)[0] - pooled) < 1e-12
    for _ in range(5):
        c = gen.integers(0, 3, 7)                           # joint draw (the same runs on both sides)
        if (c @ na) == 0 or (c @ nb) == 0:
            continue
        pa, pb = np.repeat(xa, c[ra]), np.repeat(xb, c[rb])
        want = roc_auc_score(np.r_[np.ones(len(pa)), np.zeros(len(pb))], np.r_[pa, pb])
        assert abs(R.auc_weighted(U, na, nb, c, c)[0] - want) < 1e-12
    ca, cb = gen.integers(0, 3, (4, 7)), gen.integers(0, 3, (4, 7))   # independent draws (two series)
    got = R.auc_weighted(U, na, nb, ca, cb)
    for b in range(4):
        pa, pb = np.repeat(xa, ca[b][ra]), np.repeat(xb, cb[b][rb])
        if len(pa) and len(pb):
            want = roc_auc_score(np.r_[np.ones(len(pa)), np.zeros(len(pb))], np.r_[pa, pb])
            assert abs(got[b] - want) < 1e-12


def test_spearman_equals_replicated_sample():
    gen = np.random.default_rng(11)
    n, runs = 400, 9
    ri = gen.integers(0, runs, n)
    t = gen.integers(0, 50, n).astype(float)               # ties in time across runs, as tick indices
    x = np.round(0.02 * t + gen.normal(size=n), 1)          # ties in the value
    sp = R.Spearman(x, t, ri)
    assert abs(sp.value() - spearmanr(x, t).statistic) < 1e-12
    # the same as the Pearson correlation of the midranks (scipy's definition with ties)
    assert abs(sp.value() - np.corrcoef(rankdata(x), rankdata(t))[0, 1]) < 1e-12
    W = gen.integers(0, 3, (6, runs)).astype(float)
    reps = sp.replicates(W)
    for b in range(len(W)):
        w = W[b][ri].astype(int)
        xr, tr = np.repeat(x, w), np.repeat(t, w)          # the replicated sample: run r copied W[b, r] times
        assert abs(reps[b] - spearmanr(xr, tr).statistic) < 1e-10
    assert np.isnan(R.Spearman(x[:0], t[:0], ri[:0]).value())


def test_interval_and_guard():
    iv = R.interval(0.5, np.r_[np.linspace(0, 1, 101), np.nan])
    assert iv["value"] == 0.5 and abs(iv["lo"] - 0.025) < 1e-12 and abs(iv["hi"] - 0.975) < 1e-12
    assert R.interval(None, np.zeros(3))["lo"] is None
    for s in R.FRESH_SERIES:
        with pytest.raises(SystemExit):
            R.guard(s, True)
        R.guard(s, False)
    with pytest.raises(ValueError):
        R.guard("d2x", True)


def test_series_map_matches_manifests():
    for s, (man, key, part) in R.SERIES.items():
        d = R._manifest(man)["datasets"][key]
        assert set(d["files"]) >= {"ticks.npz", "meta.json"}
        assert (part is None) == (key == s)
    assert set(R.ALL_SERIES) == set(R.SERIES) == set(R.FRESH_SERIES) | set(R.DEV_SERIES)


# the series d2fdev and d2rdev resolve to the union sets d2fdevu, d2rdevu (scripts/d2p_runboot.SERIES); the test also
# reads the meta of the stand-alone sets and the run directories
@pytest.mark.skipif(not (all(os.path.exists(os.path.join(REPO, "data", d, f))
                             for d in ("d2fdevu_fig3_1", "d2rdevu_fig3_1") for f in ("meta.json", "ticks.npz"))
                         and all(os.path.exists(os.path.join(REPO, "data", d, "meta.json"))
                                 for d in ("d2fdev_fig3_1", "d2rdev_fig3_1"))
                         and all(os.path.isdir(os.path.join(REPO, "runs", "stand", s)) for s in ("d2fdev", "d2rdev"))),
                    reason="development data sets and records of d2fdev, d2rdev not present")
def test_dev_series_runs_and_rows():
    dirs = R.series_run_dirs("d2rdev", True)
    assert len(dirs) == 24 and all(d.parent.name == "d2rdev" for d in dirs)
    assert [d.name for d in dirs] == [f"r{k}" for k in range(2101, 2125)]
    # the parts of the hashed union sets are the runs of the stand-alone development sets
    import json
    for s, d in (("d2fdev", "d2fdev_fig3_1"), ("d2rdev", "d2rdev_fig3_1")):
        meta = json.loads((C.ROOT / "data" / d / "meta.json").read_text())
        assert [str(x) for x in R.series_run_dirs(s, True)] == meta["run_dirs"]
    arr, runs, meta = R.load_series("d2fdev", ("labels",), True)
    assert [d.name for _r, d in runs] == [f"r{k}" for k in range(1901, 1913)]
    ri = R.run_index(arr["run_id"], runs)
    assert ri.min() == 0 and ri.max() == 11 and len(arr["labels"]) == len(arr["tick"]) == len(ri)
    assert R.roles(meta)[:4] == ["controller", "switch", "switch", "switch"]


@pytest.mark.parametrize("script", ["d2p_11_agent_cost.py", "d2p_17_feature_auc.py", "d2p_18_s_distributions.py",
                                    "d2p_04t_time_features.py"])
def test_main_mode_refused_before_the_tag(script):
    # with the tag among the tags on HEAD the subprocess could pass the check and run the main count on the fresh series
    # (plan, section 6: once after the tag); its refusal is checked before the tag only
    if C.code_tag_at_head() is not None:
        pytest.skip("a tag of the main mode is on HEAD: the main mode would read the fresh series")
    env = {k: v for k, v in os.environ.items() if k not in ("DTCG_SERVICE", "DTCG_DROP_FEATURES")}
    env["PYTHONPATH"] = os.path.join(REPO, "src")
    p = subprocess.run([sys.executable, os.path.join(REPO, "scripts", script)], capture_output=True, text=True, env=env,
                       cwd=REPO, timeout=300)
    assert p.returncode != 0 and C.CODE_TAG in (p.stderr + p.stdout)
