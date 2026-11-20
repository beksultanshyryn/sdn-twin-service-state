"""Post hoc analysis of article D2, wave 1, part B (docs/article_d2/protocol_posthoc.md of the main repository): the helpers
of scripts/d2p_episodes.py on synthetic data -- episodes and windows from scenario logs, the early / late split, the
first 20 s, the guard interval, the window before an episode, the alarms of an episode, the weighted quantile of the
delay (measures.measures_from), the weighted Spearman correlation (scipy on the expanded sample), the binned ROC (the
pAUC of measures._roc_measures, the full AUC of sklearn on the binned scores), the refusal of the main mode before the tag.
Run without DTCG_SERVICE (d2p_common refuses it)."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.join(REPO, "scripts"))

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)

import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from  # noqa: E402
from dt_catgard.schema import CLASSES, VARIANTS  # noqa: E402

T0 = 1_800_000_000.0


def _write_run(d, events):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "scenario.jsonl"), "w", encoding="utf-8") as fh:
        for e in events:
            fh.write(json.dumps(e) + "\n")


@pytest.fixture()
def synth(tmp_path):
    """Two runs of 1000 s; run 0: slow_http 100-140 s (early, 3 attackers), http_flood 990-1050 s (late), a flash crowd
    500-560 s; run 1: slow_http 950-970 s (late), acl_bypass 300-330 s."""
    runs = []
    ev0 = [dict(event="run_start", t=T0), dict(event="warmup_end", t=T0 + 30),
           dict(event="attack_start", id=1, t=T0 + 100, attacker=["h2", "h3", "h4"], victim="h1", **{"class": "DDoS"},
                params=dict(kind="slow_http", conns=100)),
           dict(event="attack_end", id=1, t=T0 + 140, **{"class": "DDoS"},
                measured={"h2": dict(open_max=100, connections=300), "h3": dict(open_max=90, connections=280),
                          "h4": dict(open_max=50, connections=100)}),
           dict(event="flash_start", t=T0 + 500, server="h5", clients=["h1"], params=dict(kind="flash_crowd")),
           dict(event="flash_end", t=T0 + 560, server="h5", measured={}),
           dict(event="attack_start", id=2, t=T0 + 990, attacker=["h6"], victim="h1", **{"class": "DDoS"},
                params=dict(kind="http_flood", conns=15)),
           dict(event="attack_end", id=2, t=T0 + 1050, **{"class": "DDoS"}, measured={"h6": dict(connections=15)}),
           dict(event="run_end", t=T0 + 1100)]
    ev1 = [dict(event="run_start", t=T0 + 5000), dict(event="warmup_end", t=T0 + 5030),
           dict(event="attack_start", id=1, t=T0 + 5300, attacker=["h2"], victim="h4", **{"class": "PolicyViolation"},
                params=dict(kind="acl_bypass")),
           dict(event="attack_end", id=1, t=T0 + 5330, **{"class": "PolicyViolation"}),
           dict(event="attack_start", id=2, t=T0 + 5950, attacker=["h3", "h5"], victim="h2", **{"class": "DDoS"},
                params=dict(kind="slow_http", conns=60)),
           dict(event="attack_end", id=2, t=T0 + 5970, **{"class": "DDoS"},
                measured={"h3": dict(open_max=60, connections=61)}),
           dict(event="run_end", t=T0 + 6100)]
    for k, ev in enumerate((ev0, ev1)):
        d = str(tmp_path / f"r{k + 1}")
        _write_run(d, ev)
        runs.append(d)
    # ticks: run 0 and 1, ticks 300..10999 (0.1 s each, the end of tick k at t0 + (k + 1) * 0.1)
    ticks = np.concatenate([np.arange(300, 11000), np.arange(300, 11000)])
    run_id = np.concatenate([np.zeros(10700, int), np.ones(10700, int)]).astype(np.int32)
    t0 = np.where(run_id == 0, T0, T0 + 5000)
    te = t0 + (ticks + 1.0) * 0.1
    labels = np.zeros(len(ticks), np.int64)
    variant = np.zeros(len(ticks), np.int16)
    for k, ev in enumerate((ev0, ev1)):
        st = {}
        for e in ev:
            if e["event"] == "attack_start":
                st[e["id"]] = e
            elif e["event"] == "attack_end":
                s = st[e["id"]]
                m = (run_id == k) & (te >= s["t"]) & (te < e["t"])
                labels[m] = CLASSES.index(s["class"])
                variant[m] = VARIANTS.index(f"{s['class']}:{s['params']['kind']}")
    ds = tmp_path / "ds"
    ds.mkdir()
    sx = np.zeros((len(ticks), 4, 14), np.float32)
    sm = np.ones((len(ticks), 4, 14), bool)
    np.savez(ds / "ticks.npz", run_id=run_id, tick=ticks.astype(np.int32), labels=labels, variant=variant,
             service_x=sx, service_mask=sm)
    (ds / "meta.json").write_text(json.dumps(dict(run_dirs=runs, node_names=["c0", "s1", "h1", "h2"])))
    df = pd.DataFrame(dict(id=np.arange(len(ticks)), run=run_id, tick=ticks, y_true=labels, variant=variant.astype(int)))
    return dict(ds=ds, df=df, te=te)


def test_episode_table(synth):
    idx, tab = P.episode_table(synth["df"], synth["ds"])
    assert list(tab["kind"]) == ["DDoS:slow_http", "DDoS:http_flood", "PolicyViolation:acl_bypass", "DDoS:slow_http"]
    assert list(tab["early"]) == [True, False, True, False]
    r0 = tab.iloc[0]
    assert r0["conns_planned"] == 300 and r0["open_max_sum"] == 240 and r0["open_max_n"] == 3
    assert r0["connections_sum"] == 680 and abs(r0["duration"] - 40) < 1e-6
    r3 = tab.iloc[3]
    assert r3["conns_planned"] == 120 and r3["open_max_sum"] == 60 and r3["open_max_n"] == 1 and r3["n_attackers"] == 2
    assert np.isnan(tab.iloc[2]["conns_planned"]) and np.isnan(tab.iloc[2]["open_max_sum"])
    # windows of the episodes = the labelled windows, 400 windows in 40 s
    assert np.array_equal(idx >= 0, synth["df"]["y_true"].to_numpy() != 0)
    assert int(tab.iloc[0]["windows"]) == 400 and int(tab.iloc[3]["windows"]) == 200


def test_first_seconds_and_guard(synth):
    df, te = synth["df"], synth["te"]
    idx, tab = P.episode_table(df, synth["ds"])
    first = P.first_seconds_mask(te, idx, tab, 20.0)
    assert int((first & (idx == 0)).sum()) == 200 and int((first & (idx == 3)).sum()) == 200
    g = P.guard_mask(df, te, tab, 10.0, P.SLOW_KINDS)
    # after the two slow_http episodes: 100 windows each, normal
    assert int(g.sum()) == 200 and not (df["y_true"].to_numpy()[g] != 0).any()
    g_any = P.guard_mask(df, te, tab, 10.0, None)
    assert int(g_any.sum()) == 400
    assert not P.guard_mask(df, te, tab, 0.0, None).any()
    rows = np.flatnonzero(g & (df["run"].to_numpy() == 0))
    assert te[rows].min() >= T0 + 140 and te[rows].max() < T0 + 150


def test_previous_window_and_alarms(synth):
    df = synth["df"]
    idx, tab = P.episode_table(df, synth["ds"])
    pos = P.episode_positions(idx, len(tab))
    first = np.array([p[0] for p in pos])
    prev = P.previous_window(df, first)
    assert np.array_equal(prev, first - 1)
    hit = np.zeros(len(df), bool)
    hit[pos[0][5]] = True              # episode 0: first alarm on its 6th window -> 0.5 s
    hit[pos[1][0]] = True              # episode 1: alarm on its first window
    hit[prev[2]] = True                # episode 2: alarm just before it, none inside
    al = P.episode_alarms(hit, pos, prev)
    assert al["found"].tolist() == [1, 1, 0, 0]
    assert al["delay"][0] == pytest.approx(0.5) and al["delay"][1] == 0.0 and np.isnan(al["delay"][2])
    assert al["first"].tolist() == [0, 1, 0, 0] and al["before"].tolist() == [0, 0, 1, 0]
    # the first window of a run has no window before it
    df2 = df.iloc[np.r_[0:10, 10700:10710]].reset_index(drop=True)
    assert P.previous_window(df2, np.array([0, 10])).tolist() == [-1, -1]


def test_weighted_quantile_matches_measures():
    rng = np.random.default_rng(1)
    n = 40
    rows = []
    for b in range(n):                  # 40 one-window-run episodes, each followed by a normal stretch
        k = int(rng.integers(1, 30))
        called = np.zeros(k, int)
        if rng.random() < 0.8:
            called[int(rng.integers(0, k)):] = 1
        rows += [(b, 1, c) for c in called] + [(b, 0, 0)] * 3
    df = pd.DataFrame(rows, columns=["run", "y_true", "y_pred"])
    df["id"] = np.arange(len(df))
    df["tick"] = df["id"]
    df["p_0"] = np.where(df["y_pred"] == 1, 0.1, 0.9)
    for c in range(1, 5):
        df[f"p_{c}"] = (1 - df["p_0"]) / 4
    block, label = blocks_of(df)
    st = block_stats(df, block, len(label), {0.01: 0.5, 0.001: 0.5})
    first_block = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    run_of_block = df["run"].to_numpy()[first_block]
    W = rng.integers(0, 3, (50, n)).astype(float)[:, run_of_block]
    W[0] = 1.0
    ref = measures_from(st, W)
    ep = st["ep"]
    det = np.flatnonzero(np.isfinite(ep[:, 3]) & (ep[:, 0] > 0))
    for q, name in ((0.5, "delay_median_s"), (0.95, "delay_p95_s")):
        got = P.weighted_quantile(ep[det, 3], W[:, det], q)
        ok = W[:, det].sum(axis=1) > 0
        assert np.allclose(got[ok], ref[name][ok])


def test_spearman_weighted_matches_scipy():
    from scipy.stats import spearmanr
    rng = np.random.default_rng(2)
    x = rng.integers(0, 6, 25).astype(float)          # ties
    y = rng.random(25)
    y[:5] = y[0]
    assert P.spearman_weighted(x, y)[0] == pytest.approx(spearmanr(x, y).correlation)
    W = rng.integers(0, 4, (30, 25)).astype(float)
    got = P.spearman_weighted(x, y, W)
    for b in range(30):
        rep = np.repeat(np.arange(25), W[b].astype(int))
        want = spearmanr(x[rep], y[rep]).correlation if len(np.unique(x[rep])) > 1 and len(np.unique(y[rep])) > 1 else np.nan
        assert (np.isnan(got[b]) and np.isnan(want)) or got[b] == pytest.approx(want)


def test_roc_areas_match_measures_and_sklearn():
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(3)
    neg = rng.beta(1, 30, 5000)
    pos = rng.beta(3, 3, 700)
    bn, bp = P.score_bins(neg), P.score_bins(pos)
    hn = np.bincount(bn, minlength=P.N_BINS)[None, :]
    hp = np.bincount(bp, minlength=P.N_BINS)[None, :]
    areas = P.roc_areas(hn, hp)
    auc = roc_auc_score(np.r_[np.zeros(len(bn)), np.ones(len(bp))], np.r_[bn, bp])
    assert areas[1.0][0] == pytest.approx(auc, abs=1e-12)
    # pAUC as measures._roc_measures on one run with these windows
    df = pd.DataFrame(dict(run=0, y_true=np.r_[np.zeros(len(neg), int), np.ones(len(pos), int)]))
    df = df.sample(frac=1.0, random_state=0).reset_index(drop=True)
    s = np.zeros(len(df))
    s[df["y_true"].to_numpy() == 0] = neg
    s[df["y_true"].to_numpy() == 1] = pos
    df["id"] = np.arange(len(df))
    df["tick"] = df["id"]
    df["p_0"] = 1 - s
    for c in range(1, 5):
        df[f"p_{c}"] = s / 4
    df["y_pred"] = (s > 0.5).astype(int)
    block, label = blocks_of(df)
    m = measures_from(block_stats(df, block, len(label), {0.01: 0.5, 0.001: 0.5}), np.ones((1, len(label))))
    assert areas[0.01][0] == pytest.approx(m["pauc_fpr1"][0], abs=1e-6)
    assert areas[0.001][0] == pytest.approx(m["pauc_fpr0.1"][0], abs=1e-6)


def test_selfcheck_failure_leaves_no_green_result(tmp_path):
    """Finding 7: a failed self-check writes its result (or the exception) over the selfcheck.json of an earlier run,
    then stops; a passed one writes its result (stubs only: nothing is read)."""
    a = argparse.Namespace(selfcheck=True, dev=False, boot=C.N_BOOT, out_dir=str(tmp_path))
    d = tmp_path / "p99test"
    d.mkdir()
    green = '{"selfcheck": {"check": "old", "compared": 5, "failed": 0, "rows": []}}'
    (d / "selfcheck.json").write_text(green)
    (d / "selfcheck.md").write_text("green")
    bad = C.Check("t")
    bad.close("x", 1.0, 2.0)
    stop = lambda *x: pytest.fail("the computation was reached")   # noqa: E731
    with pytest.raises(C.InputMismatch):
        P.main_flow("99test", a, bad.result, stop, stop)
    assert json.loads((d / "selfcheck.json").read_text())["selfcheck"]["failed"] == 1
    assert "green" not in (d / "selfcheck.md").read_text()
    (d / "selfcheck.json").write_text(green)

    def boom():
        raise C.InputMismatch("sha256 differs")
    with pytest.raises(C.InputMismatch):
        P.main_flow("99test", a, boom, stop, stop)
    assert "sha256 differs" in json.loads((d / "selfcheck.json").read_text())["selfcheck"]["error"]
    ok = C.Check("t")
    ok.close("x", 1.0, 1.0)
    assert P.main_flow("99test", a, ok.result, stop, stop) == 0
    assert json.loads((d / "selfcheck.json").read_text())["selfcheck"]["failed"] == 0


def test_main_mode_stops_on_a_failed_selfcheck(tmp_path, monkeypatch):
    """Plan, section 1: in the main mode a mismatch stops the script before the new measures (the tag check stubbed;
    the computation is a stub that fails the test if reached)."""
    monkeypatch.setattr(C, "require_tag", lambda dev: None)
    bad = C.Check("t")
    bad.close("x", 1.0, 2.0)
    stop = lambda *x: pytest.fail("the computation was reached")   # noqa: E731
    a = argparse.Namespace(selfcheck=False, dev=False, boot=C.N_BOOT, out_dir=str(tmp_path))
    with pytest.raises(C.InputMismatch):
        P.main_flow("99test", a, bad.result, stop, stop)
    assert not (tmp_path / "p99test").exists()


def test_main_mode_refuses_before_tag():
    a = argparse.Namespace(selfcheck=False, dev=False)
    cs = C.code_state()
    if C.code_tag_at_head(cs["tags_at_head"]) is not None and not cs["dirty"]:
        pytest.skip("the tree is at the tag")
    with pytest.raises(SystemExit):
        P.require_mode(a)
    assert P.require_mode(argparse.Namespace(selfcheck=True, dev=False)) == "selfcheck"
    assert P.require_mode(argparse.Namespace(selfcheck=False, dev=True)) == "dev"
    with pytest.raises(SystemExit):
        P.require_mode(argparse.Namespace(selfcheck=True, dev=True))
