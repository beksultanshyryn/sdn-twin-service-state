"""[P] 17, [P] 18 and the time features of [P] 4 of the post hoc plan of article D2 (scripts/d2p_17_feature_auc.py,
d2p_18_s_distributions.py, d2p_04t_time_features.py): selection of ticks, hosts, switches and links, exclusions, tick
values and minutes; small runs on development data. Synthetic data and development data only; run without
DTCG_SERVICE."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import spearmanr

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)
for p in (os.path.join(REPO, "src"), os.path.join(REPO, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
import d2p_04t_time_features as T  # noqa: E402
import d2p_17_feature_auc as F17  # noqa: E402
import d2p_18_s_distributions as F18  # noqa: E402
import d2p_runboot as R  # noqa: E402

NAMES = ["c0", "s1", "s2", "s3", "h1", "h2", "h3", "h4", "h5", "h6"]
META = dict(topology="fig3_1", node_names=NAMES)
# edge list of fig3_1 as the data sets store it
EDGES = np.array([[4, 1, 5, 1, 6, 2, 7, 2, 8, 3, 9, 3, 1, 2, 2, 3, 0, 1, 0, 2, 0, 3],
                  [1, 4, 1, 5, 2, 6, 2, 7, 3, 8, 3, 9, 2, 1, 3, 2, 1, 0, 2, 0, 3, 0]])


def synthetic(n_per_run=200, runs=(7, 9)):
    """Two runs of ticks 0 ... n-1 whose values encode (tick, node or edge, column); masks all set."""
    rid = np.repeat(np.array(runs, dtype=np.int32), n_per_run)
    tick = np.tile(np.arange(n_per_run, dtype=np.int32), len(runs))
    T_ = len(rid)
    code = lambda n, c: (tick[:, None, None] * 10000 + np.arange(n)[None, :, None] * 100   # noqa: E731
                         + np.arange(c)[None, None, :]).astype(np.float32)
    arr = dict(run_id=rid, tick=tick, labels=np.zeros(T_, dtype=np.int64), edge_index=EDGES,
               node_x=code(10, 16), node_mask=np.ones((T_, 10, 16), bool),
               edge_x=code(22, 9), edge_mask=np.ones((T_, 22, 9), bool),
               service_x=code(10, 14), service_mask=np.ones((T_, 10, 14), bool))
    return arr, [(r, Path(f"/x/d2rfresh/r{r}")) for r in runs]


def test_topology_maps_fig3_1():
    topo = F17.topology_maps(META, EDGES)
    assert topo[4] == (1, 1, 0) and topo[7] == (2, 7, 6) and topo[9] == (3, 11, 10)
    assert sorted(topo) == [4, 5, 6, 7, 8, 9]


def test_collect_positive_and_negative_ticks():
    arr, runs = synthetic()
    t0 = 1000.0
    # attack on h2 from tick 10 to tick 19 (tick end in [t0 + 1.1, t0 + 2.1)); crowd served by h5 at ticks 50 ... 59
    sc = {7: (t0, [dict(kind="DDoS:mimic_flood", victim="h2", start=t0 + 1.1, end=t0 + 2.1)],
              [dict(shape="flash_sessions", server="h5", start=t0 + 5.1, end=t0 + 6.1),
               dict(shape="flash_crowd", server="h1", start=t0 + 8.1, end=t0 + 9.1)]),
          9: (t0, [dict(kind="DDoS:http_flood", victim="h3", start=t0 + 1.1, end=t0 + 2.1)], [])}
    vals, used = F17.collect(arr, runs, sc, META, "DDoS:mimic_flood", "flash_sessions")
    assert used[0]["attack_victims"] == ["h2"] and used[0]["crowd_servers"] == ["h5"] and not used[1]["attack_victims"]
    p, pr, n, nr = vals[("service", "svc_busy")]
    j = 3                                                        # svc_busy
    assert np.array_equal(p, np.arange(10, 20) * 10000 + 5 * 100 + j) and set(pr) == {0}
    assert np.array_equal(n, np.arange(50, 60) * 10000 + 8 * 100 + j) and set(nr) == {0}
    p, _pr, n, _nr = vals[("switch", "rule_age")]                 # h2 on s1 (node 1), h5 on s3 (node 3)
    assert np.array_equal(p % 10000, np.full(10, 1 * 100 + 13)) and np.array_equal(n % 10000, np.full(10, 3 * 100 + 13))
    p, _pr, n, _nr = vals[("edge_sw_host", "packet_rate")]        # s1 -> h2 is edge 3, s3 -> h5 is edge 9
    assert set(p % 10000) == {3 * 100 + 3} and set(n % 10000) == {9 * 100 + 3}
    p, _pr, n, _nr = vals[("edge_host_sw", "packet_rate")]        # h2 -> s1 is edge 2, h5 -> s3 is edge 8
    assert set(p % 10000) == {2 * 100 + 3} and set(n % 10000) == {8 * 100 + 3}
    rows = F17.aucs(vals, 2, np.ones((3, 2)))
    r = next(x for x in rows if x["group"] == "service" and x["feature"] == "svc_busy")
    assert r["value"] == 0.0 and r["pos_values"] == 10 and r["neg_values"] == 10      # attack ticks earlier: smaller


def test_kept_ticks_18():
    arr, runs = synthetic(n_per_run=1000, runs=(1,))
    arr["labels"][100:200] = 1                                   # an episode at ticks 100 ... 199
    t0 = 0.0
    sc = {1: (t0, [dict(kind="DDoS:syn", victim="h1", start=10.1, end=20.1)],
              [dict(shape="flash_crowd", server="h2", start=70.1, end=80.1)])}
    k = F18.kept_ticks(arr, runs, sc)
    m = k["mask"]
    assert not m[100:200].any()                                  # attack
    assert not m[200:600].any() and m[600]                        # 40 s after the end: ticks 200 ... 599
    assert not m[700:800].any() and m[800]                        # crowd; its tail stays
    assert k["normal"] == 900 and k["removed_tail"] == 400 and k["removed_crowd"] == 100 and k["kept"] == 400
    vals = F18.feature_values(arr, runs, R.roles(dict(META)), m)
    v, ri = vals[0]
    assert len(v) == 400 * 6 and set(((v % 10000) // 100).astype(int)) == {4, 5, 6, 7, 8, 9}   # hosts only
    arr["service_mask"][:, 4, 0] = False
    v, _ = F18.feature_values(arr, runs, R.roles(dict(META)), m)[0]
    assert len(v) == 400 * 5


def test_tick_values_and_minutes_04t():
    arr, runs = synthetic(n_per_run=1300, runs=(3,))
    arr["node_mask"][:, :, :] = False
    arr["node_mask"][:, 1:4, 13] = True                          # rule_age on the three switches
    arr["node_mask"][:5, :, 13] = False                          # no switch in the first five ticks
    v, ok = T.tick_values(arr, "node", "rule_age")
    assert not ok[:5].any() and ok[5:].all()
    assert np.allclose(v[5:], arr["tick"][5:] * 10000 + 2 * 100 + 13)      # median of nodes 1, 2, 3
    mins = T.per_minute(v[ok], arr["tick"][ok].astype(np.int64), np.zeros(int(ok.sum()), dtype=np.int64))
    assert [m["minute"] for m in mins] == [0, 1, 2] and [m["ticks"] for m in mins] == [595, 600, 100]
    assert mins[1]["median"] == np.median(np.arange(600, 1200)) * 10000 + 213


def test_spearman_replicates_ones_equal_point():
    gen = np.random.default_rng(1)
    t = np.tile(np.arange(300), 4)
    ri = np.repeat(np.arange(4), 300)
    x = t * 0.01 + gen.normal(size=len(t))
    sp = R.Spearman(x, t, ri)
    assert abs(sp.value() - spearmanr(x, t).statistic) < 1e-12
    assert np.allclose(sp.replicates(np.ones((3, 4))), sp.value())


def test_04t_selfcheck_first_stops_before_the_count(monkeypatch):
    """Finding 3: the self-check runs before any series is read and a mismatch stops the script before anything is
    written (stubs only: nothing is read)."""
    calls = []
    bad = T.C.Check("t")
    bad.close("x", 1.0, 2.0)
    monkeypatch.setattr(T, "selfcheck", lambda *a, **k: (calls.append("selfcheck"), bad)[1])
    monkeypatch.setattr(T, "series_result", lambda *a, **k: calls.append("series"))
    monkeypatch.setattr(T.C, "write_summary", lambda *a, **k: calls.append("write"))
    monkeypatch.setattr(sys, "argv", ["d2p_04t_time_features.py", "--dev", "--boot", "10", "--workers", "1"])
    with pytest.raises(T.C.InputMismatch):
        T.main()
    assert calls == ["selfcheck"]


def test_04t_main_mode_takes_only_10000(monkeypatch):
    """Finding 4: the main mode refuses another --boot before the self-check (the tag check stubbed; nothing is read)."""
    monkeypatch.setattr(T.C, "require_tag", lambda dev: None)
    monkeypatch.setattr(T, "selfcheck", lambda *a, **k: pytest.fail("the self-check was reached"))
    monkeypatch.setattr(sys, "argv", ["d2p_04t_time_features.py", "--boot", "300"])
    with pytest.raises(SystemExit, match="10000 bootstrap replicates"):
        T.main()


# d2fdev and d2rdev resolve to the union sets d2fdevu, d2rdevu (scripts/d2p_runboot.SERIES); scenario logs are read
# from the run directories
@pytest.mark.skipif(not (all(os.path.exists(os.path.join(REPO, "data", d, f))
                             for d in ("d2dev_fig3_1", "d2fdevu_fig3_1", "d2rdevu_fig3_1")
                             for f in ("meta.json", "ticks.npz"))
                         and all(os.path.isdir(os.path.join(REPO, "runs", "stand", s))
                                 for s in ("d2dev", "d2fdev", "d2rdev"))),
                    reason="development data sets and records of d2dev, d2fdev, d2rdev not present")
def test_dev_runs_small_boot():
    """The three items end to end on development data with 200 replicates (functions only, nothing written)."""
    gen = np.random.default_rng(0)
    d = {s: F18.load(s, True) for s in ("d2dev", "d2fdev")}
    q = F18.quantiles(d["d2fdev"]["values"])
    assert q["svc_busy"]["values"] > 0 and q["svc_busy"]["q50"] is not None
    a = F18.auc_against(d["d2fdev"], d["d2dev"], gen, 200)
    assert all(v["value"] is None or 0.0 <= v["value"] <= 1.0 for v in a.values())
    arr, runs, meta = R.load_series("d2rdev", F17.KEYS + ("labels",), True)
    vals, used = F17.collect(arr, runs, R.scenarios(runs), meta, "DDoS:http_flood", "flash_sessions")
    assert sum(bool(u["crowd_servers"]) for u in used) == 24
    rows = F17.aucs(vals, len(runs), np.ones((2, len(runs))))
    assert len(rows) == 14 + 16 + 16 + 9 + 9
    out = T.series_result("d2fdev", True, np.random.default_rng(0), 200, 1)
    assert set(out["features"]) == {f"{k}:{n}" for k, n in T.FEATURES}
    with pytest.raises(SystemExit):
        T.series_result("d2ffresh", True, np.random.default_rng(0), 10, 1)
