"""Post hoc analysis of article D2, wave 1 part A (scripts/d2p_02, 03, 04, 13, 15, 16a, 19): the new pieces of the scripts
on synthetic data and on the development data (validation predictions, development data sets); no fresh series is
read except run names of the data sets."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
sys.path.insert(0, os.path.join(REPO, "src"))
if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc evaluation runs without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)
import d2p_common as C  # noqa: E402
import d2p_02_matched as P02  # noqa: E402
import d2p_03_kind_diffs as P03  # noqa: E402
import d2p_04_curves as P04  # noqa: E402
import d2p_13_saturation as P13  # noqa: E402
import d2p_15_tables as P15  # noqa: E402
import d2p_16a_main_on_random as P16  # noqa: E402
import d2p_19_parts as P19  # noqa: E402
from dt_catgard.article import measures as MS  # noqa: E402

HAVE_DEV = os.path.exists(os.path.join(REPO, "data", "d2dev_fig3_1", "ticks.npz"))


def test_declared_lists():
    assert len(P03.V2_KINDS) == 19 and P03.V2_KINDS[0] == "DDoS:syn" and P03.V2_KINDS[-1] == "PolicyViolation:blackhole"
    assert len(P03.ROWS["fresh"]) == 19 + 5
    assert set(P03.CONFIRMATORY) == {"DDoS:slow_http", "group:slow_http", "DDoS:http_flood", "group:http_flood",
                                     "group:floods"}
    assert list(P03.ROWS["d2u"]) == ["DDoS:reflection_np", "DDoS:pulse_feint", "DDoS:slow_http"]
    assert list(P03.ROWS["random"]) == ["DDoS:http_flood", "DDoS:reflection_np", "DDoS:pulse_feint", "DDoS:mimic_flood"]
    assert len(P04.GRID) == 200 and P04.GRID[0] == pytest.approx(1e-4) and P04.GRID[-1] == pytest.approx(1.0)
    assert np.allclose(np.diff(np.log10(P04.GRID)), 4 / 199)
    assert P02.with_max({0.01: 0.3, 0.001: 0.9, "matched": 0.5})["max"] == 0.5
    assert P02.with_max({0.01: 0.3, 0.001: 0.9, "matched": 0.1})["max"] == 0.3
    assert len(P19.PARTS["random"][0]) == 67 and len(P19.PARTS["random"][1]) == 29
    assert len(P19.PARTS["flash"][0]) == 7 and len(P19.PARTS["flash"][1]) == 17
    assert P13.DEFS[0].startswith("main")


def test_tpr_on_grid_matches_oracle_of_measures():
    g = np.random.default_rng(3)
    hn = g.integers(0, 50, (7, MS.SCORE_BINS.size - 1)).astype(np.float32)
    hp = g.integers(0, 5, (7, MS.SCORE_BINS.size - 1)).astype(np.float32)
    hn[:, -30:] = 0
    fpr_c, tpr_c = MS._cum(hn), MS._cum(hp)
    out = {}
    MS._roc_measures(out, fpr_c, tpr_c, "")
    grid = np.array([0.001, 0.01])
    t = P04.tpr_on_grid(fpr_c, tpr_c, grid)
    assert np.allclose(t[:, 0], out["tpr_oracle_fpr0.1"]) and np.allclose(t[:, 1], out["tpr_oracle_fpr1"])
    st = P04.roc_stats(fpr_c, tpr_c, oracle=True)
    assert np.allclose(st["pauc_fpr1"], out["pauc_fpr1"]) and np.allclose(st["tpr_oracle_fpr01"], out["tpr_oracle_fpr0.1"])
    assert (np.diff(P04.tpr_on_grid(fpr_c, tpr_c), axis=1) >= -1e-12).all()


def test_binned_auc_is_mann_whitney_on_bins():
    from sklearn.metrics import roc_auc_score
    g = np.random.default_rng(4)
    s_pos, s_neg = g.beta(4, 2, 3000), g.beta(2, 4, 5000)
    bp, bn = P04.bin_index(s_pos), P04.bin_index(s_neg)
    hp = np.bincount(bp, minlength=P04.NBINS)[None].astype(np.float32)
    hn = np.bincount(bn, minlength=P04.NBINS)[None].astype(np.float32)
    st = P04.roc_stats(MS._cum(hn), MS._cum(hp), oracle=False)
    want = roc_auc_score(np.r_[np.ones(len(bp)), np.zeros(len(bn))], np.r_[bp, bn])
    assert st["auc"][0] == pytest.approx(want, abs=1e-9)
    assert st["pauc_fpr1"][0] <= 1.0 and st["pauc_fpr01"][0] <= 1.0


def test_model_curves_point_and_determinism():
    g = np.random.default_rng(5)
    rows = []
    for r in range(5):
        for t in range(300):
            att = t >= 250
            rows.append((len(rows), r, t, int(att), C.VARIANTS.index("DDoS:slow_http") if att else 0))
    base = pd.DataFrame(rows, columns=["id", "run", "tick", "y_true", "variant"])
    dfs = []
    for s in range(2):
        d = base.copy()
        d["p_0"] = np.where(d["y_true"] == 1, g.beta(1, 5, len(d)), g.beta(5, 1, len(d)))
        dfs.append(d)
    runs = C.runs_of(dfs[0])
    cats = {"DDoS:slow_http": C.kind_mask(dfs[0], ["DDoS:slow_http"])}
    negs = {"normal_all": C.normal_mask(dfs[0])}

    def run(seed):
        gen = np.random.default_rng(seed)
        W = C.run_weights(gen.integers(0, len(runs), (200, len(runs))), len(runs)).astype(np.float32)
        sd = gen.integers(0, 2, (200, 2))
        cnt = np.stack([(sd == s).sum(axis=1) for s in range(2)], axis=1) / 2
        return P04.model_curves(dfs, cats, negs, runs, W, cnt)
    a, b = run(1), run(1)
    r = a["DDoS:slow_http|normal_all"]
    assert r == b["DDoS:slow_http|normal_all"]
    pts = []
    for d in dfs:
        sb = P04.bin_index(1 - d["p_0"].to_numpy())
        hp = np.bincount(sb[cats["DDoS:slow_http"]], minlength=P04.NBINS)[None].astype(np.float32)
        hn = np.bincount(sb[negs["normal_all"]], minlength=P04.NBINS)[None].astype(np.float32)
        pts.append(P04.roc_stats(MS._cum(hn), MS._cum(hp), oracle=True)["auc"][0])
    assert r["auc"]["value"] == pytest.approx(np.mean(pts)) and r["auc"]["lo"] <= r["auc"]["value"] <= r["auc"]["hi"]
    assert len(r["curve"]["tpr"]) == 200 and r["invalid_replicates"] >= 0


def test_pair_matrix_auc_equals_sklearn_with_multiplicities():
    from sklearn.metrics import roc_auc_score
    g = np.random.default_rng(6)
    parts = [(np.round(g.normal(1, 1, g.integers(5, 40)), 1).astype(np.float32),
              np.round(g.normal(0, 1, g.integers(5, 60)), 1).astype(np.float32)) for _ in range(6)]
    U, P, N = P15.pair_matrix(parts)
    allp = np.concatenate([p for p, _ in parts])
    alln = np.concatenate([n for _, n in parts])
    want = roc_auc_score(np.r_[np.ones(len(allp)), np.zeros(len(alln))], np.r_[allp, alln])
    assert P15.auc_from(U, P, N) == pytest.approx(want, abs=1e-12)
    m = np.array([2, 0, 1, 3, 0, 1])
    rp = np.concatenate([np.repeat(parts[i][0][None], m[i], 0).ravel() for i in range(6) if m[i]])
    rn = np.concatenate([np.repeat(parts[i][1][None], m[i], 0).ravel() for i in range(6) if m[i]])
    want2 = roc_auc_score(np.r_[np.ones(len(rp)), np.zeros(len(rn))], np.r_[rp, rn])
    assert P15.auc_from(U, P, N, m[None].astype(float))[0] == pytest.approx(want2, abs=1e-12)


@pytest.mark.skipif(not all(os.path.isdir(os.path.join(REPO, "results", "article_d2", s, "predictions"))
                            for s in ("fresh", "flash", "random")),
                    reason="saved predictions of the openings not present")
def test_validation_label_of_the_article_model():
    """Finding 8 of the code review of 13.11.2026: the threshold table names the validation data set by the freeze
    entries; the article model (stand_v2_fig3_1 of the main repository) gets no crowd masks (freeze manifests only)."""
    label, ds = P15.val_source("fresh", "article")
    assert label.startswith("stand_v2_fig3_1 (основной репозиторий") and ds is None
    for study, g, want in (("fresh", "dtcatgard_S", "data/d2dev_fig3_1"), ("fresh", "hgb_S", "data/d2dev_fig3_1"),
                           ("flash", "dtcatgard_Sf", "data/d2fdevu_fig3_1"), ("random", "dtcatgard_Sr", "data/d2rdevu_fig3_1")):
        assert P15.val_source(study, g) == (want, C.absp(want))
    v = pd.DataFrame(dict(run=[1, 1, 2, 2], y_true=[0, 0, 0, 1], p_0=[0.9, 0.2, 0.95, 0.1]))
    row = P15.threshold_row(0, v, {0.01: 0.5, 0.001: 0.9}, None)
    assert row["val_flash_windows"] is None and row["val_flash_windows_train_shapes"] is None
    assert row["fpr1"] == dict(threshold=0.5, normal_above=1, flash_above=None) and row["val_normal_windows"] == 3


@pytest.mark.skipif(not HAVE_DEV, reason="development data not present")
def test_episode_counts_equal_episodes_per_kind_on_dev():
    vals = C.sorted_frames(C.load_val("fresh", "dtcatgard_S"))[:3]
    runs = C.runs_of(vals[0])
    ep = P15.episode_counts(vals, runs)
    want = C.E.episodes_per_kind(vals)
    for kv, (num, den) in ep.items():
        assert float(np.mean(num.sum(1) / den.sum())) == pytest.approx(want[C.VARIANTS[kv]], abs=1e-12)
    r = C.boot_pooled(*ep[C.VARIANTS.index("DDoS:slow_http")], np.random.default_rng(0), 300)
    assert r["lo"] <= r["value"] <= r["hi"]


@pytest.mark.skipif(not HAVE_DEV, reason="development data not present")
def test_confusion_macro_f1_equals_measures_on_dev():
    v = C.sorted_frames(C.load_val("fresh", "dtcatgard_noS"))[0]
    runs = C.runs_of(v)
    num, den = P16.confusion_counts([v], runs)
    conf = num[:, 0].sum(axis=1).reshape(5, 5)
    block, label = MS.blocks_of(v)
    st = MS.block_stats(v, block, len(label), C.val_thresholds(v))
    want = MS.measures_from(st, np.ones((1, len(label))))["macro_f1"][0]
    assert P16.macro_f1(conf) == pytest.approx(want, abs=1e-12)
    assert np.allclose(den.sum(axis=1), conf.sum(axis=1))


@pytest.mark.skipif(not HAVE_DEV, reason="development data not present")
def test_visibility_parts_equal_function_on_dev():
    ds = P15.light_dataset("data/d2dev_fig3_1")
    groups = {"slow_http": C.E.KIND_GROUPS["slow_http"]}
    fn = C.U.visibility(ds, groups)
    mine = P15.visibility_part(ds, groups, np.random.default_rng(0), 200, boot=True)
    for f in C.SERVICE_FEATURE_NAMES:
        if fn["slow_http"][f] is None:
            assert mine["slow_http"][f]["value"] is None
        else:
            assert mine["slow_http"][f]["value"] == pytest.approx(fn["slow_http"][f], abs=1e-9)
            assert mine["slow_http"][f]["lo"] <= mine["slow_http"][f]["hi"]


@pytest.mark.skipif(not HAVE_DEV, reason="development data not present")
def test_saturation_flags_on_dev():
    rows = P13.crowd_table(C.absp("data/d2rdevu_fig3_1"))
    assert len(rows) == 24                                        # one realistic crowd in every run of d2rdev
    for r in rows.values():
        assert r[P13.DEFS[0]] == (r["achieved_per_session"] < 0.8 * r["session_rate"])
        assert r[P13.DEFS[1]] == (r["success_share"] < 0.99)
        assert r[P13.DEFS[2]] == (int(r["sessions_total"]) > 256)


@pytest.mark.skipif(not HAVE_DEV, reason="development data not present")
def test_conditions_and_mdd_inputs_on_dev():
    rd = C.run_dir_map("data/d2rdevu_fig3_1")
    c = C.run_conditions(next(iter(rd.values())))
    assert {"message_delay_p95_ms", "late_share", "load_1min", "gpu_mem_mib"} <= set(c)
