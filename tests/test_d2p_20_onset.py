"""Post hoc analysis of article D2, item [П] 20 (addendum 1 of the plan, docs/article_d2/protocol_posthoc_add1.md of the
main repository): scripts/d2p_20_onset.py on synthetic scenario logs and windows (the matching of the plan, the gap
ticks on the boundaries of ticks, the labellings A and B, the delay and the window before the episode from t_plan, the
share of the false alarms on the gap windows) and on development data (small samples: the plan of every development run,
the onsets of the validation episodes of d2dev, one episode of the definition check, the items on the dev stand-in of
d2dev with two groups). No fresh series is read. Run without DTCG_SERVICE and DTCG_DROP_FEATURES (d2p_common refuses
them)."""
import argparse
import gzip
import importlib
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.join(REPO, "scripts"))

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)

import d2p_20_onset as M  # noqa: E402
import d2p_common as C  # noqa: E402
import d2p_episodes as P  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from  # noqa: E402
from dt_catgard.schema import CLASSES, VARIANTS  # noqa: E402

T0 = 1_800_000_000.0          # run 1 (on the 0.1 s grid, exact in float)
T1 = T0 + 10_000.0            # run 2
HAVE_DEV = os.path.exists(os.path.join(REPO, "data", "d2dev_fig3_1", "ticks.npz"))
dev_only = pytest.mark.skipif(not HAVE_DEV, reason="development data sets not present")


def ev_start(i, t, cls, kind, **kw):
    return dict(event="attack_start", id=i, t=t, attacker=["h4"], victim="h2", **{"class": cls},
                params=dict(kind=kind, switch="s1", server="h2", priority=30010, **kw))


def ev_end(i, t, cls):
    return dict(event="attack_end", id=i, t=t, **{"class": cls})


def run1_events():
    """Plan: acl_bypass at 100.0 s (on a tick end) with attack_start at 100.5 s (on a tick end too), rewrite_tunnel at
    200.05 s (inside a tick) with attack_start 200.57 s, a flash crowd at 300 s, mirror at 400 s, syn at 500 s."""
    plan = [["PolicyViolation", 100.0, 30.0], ["PolicyViolation", 200.05, 30.0], ["Flash", 300.0, 20.0],
            ["PolicyViolation", 400.0, 20.0], ["DDoS", 500.0, 20.0]]
    kinds = ["acl_bypass", "rewrite_tunnel", "flash_crowd", "mirror", "syn"]
    return [dict(event="run_start", t=T0, plan=plan, kinds=kinds, topology="fig3_1"),
            dict(event="warmup_end", t=T0 + 30),
            ev_start(1, T0 + 100.5, "PolicyViolation", "acl_bypass"), ev_end(1, T0 + 130.5, "PolicyViolation"),
            ev_start(2, T0 + 200.57, "PolicyViolation", "rewrite_tunnel"), ev_end(2, T0 + 230.57, "PolicyViolation"),
            dict(event="flash_start", t=T0 + 300.01, server="h5", clients=["h1"], params=dict(kind="flash_crowd")),
            dict(event="flash_end", t=T0 + 320.0, server="h5"),
            ev_start(3, T0 + 400.02, "PolicyViolation", "mirror"), ev_end(3, T0 + 420.0, "PolicyViolation"),
            ev_start(4, T0 + 500.0, "DDoS", "syn"), ev_end(4, T0 + 520.0, "DDoS"),
            dict(event="run_end", t=T0 + 600)]


def run2_events():
    """Plan: acl_tamper at 50.0 s, attack_start at 50.53 s (six gap ticks: ends 50.0 ... 50.5)."""
    return [dict(event="run_start", t=T1, plan=[["PolicyViolation", 50.0, 20.0]], kinds=["acl_tamper"],
                 topology="fig3_1"),
            dict(event="warmup_end", t=T1 + 30),
            ev_start(1, T1 + 50.53, "PolicyViolation", "acl_tamper"), ev_end(1, T1 + 70.0, "PolicyViolation"),
            dict(event="run_end", t=T1 + 100)]


def write_run(d, events):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "scenario.jsonl"), "w", encoding="utf-8") as fh:
        for e in events:
            fh.write(json.dumps(e) + "\n")


def labels_of(events, te):
    y, v = np.zeros(len(te), np.int64), np.zeros(len(te), np.int64)
    st = {}
    for e in events:
        if e["event"] == "attack_start":
            st[e["id"]] = e
        elif e["event"] == "attack_end":
            s = st[e["id"]]
            m = (te >= s["t"]) & (te < e["t"])
            y[m] = CLASSES.index(s["class"])
            v[m] = VARIANTS.index(f"{s['class']}:{s['params']['kind']}")
    return y, v


@pytest.fixture()
def synth(tmp_path):
    """Two runs (600 s and 100 s), every tick a window (id = global tick index); predictions of two equal seeds:
    alarms (y_pred = PolicyViolation, 1 - p_0 = 0.95) on run 1 ticks 1001 ... 1303 (the third gap window of acl_bypass
    to the end of the episode, ticks 1004 ... 1303), ticks 2007 ... 2304 (rewrite_tunnel, ticks 2005 ... 2304, from its
    third recorded window), tick 3000 (normal); on run 2 tick 498 (the window before t_plan of acl_tamper) and ticks
    505 ... 698 (its recorded windows)."""
    ev = [run1_events(), run2_events()]
    dirs = []
    for k, e in enumerate(ev):
        d = str(tmp_path / f"r{k + 1:04d}")
        write_run(d, e)
        dirs.append(d)
    n = (6000, 1000)
    ticks = np.concatenate([np.arange(n[0]), np.arange(n[1])])
    run = np.concatenate([np.zeros(n[0], np.int64), np.ones(n[1], np.int64)])
    t0 = np.where(run == 0, T0, T1)
    te = t0 + (ticks + 1.0) * 0.1
    y = np.zeros(len(ticks), np.int64)
    var = np.zeros(len(ticks), np.int64)
    for k, e in enumerate(ev):
        m = run == k
        y[m], var[m] = labels_of(e, te[m])
    ds = tmp_path / "ds"
    ds.mkdir()
    np.savez(ds / "ticks.npz", run_id=run.astype(np.int32), tick=ticks.astype(np.int32), labels=y,
             variant=var.astype(np.int16))
    (ds / "meta.json").write_text(json.dumps(dict(run_dirs=dirs, node_names=["c0", "s1", "h1", "h2"])))
    hit = np.zeros(len(ticks), bool)
    r1, r2 = run == 0, run == 1
    hit |= r1 & (ticks >= 1001) & (ticks <= 1303)
    hit |= r1 & (ticks >= 2007) & (ticks <= 2304)
    hit |= r1 & (ticks == 3000)
    hit |= r2 & ((ticks == 498) | ((ticks >= 505) & (ticks <= 698)))
    df = pd.DataFrame(dict(id=np.arange(len(ticks)), run=run, tick=ticks, y_true=y,
                           y_pred=np.where(hit, CLASSES.index("PolicyViolation"), 0),
                           p_0=np.where(hit, 0.05, 0.99), variant=var))
    for c in range(1, 5):
        df[f"p_{c}"] = (1.0 - df["p_0"]) * (1.0 if c == 4 else 0.0)
    df = df[list(C.E.COLS)]
    thr = {0.01: 0.5, 0.001: 0.9}
    return dict(ds=ds, df=df, te=te, thr=thr, dirs=dirs)


# ----------------------------------------------------------------------------------------------------- the plan
def test_plan_records_match(tmp_path):
    d = str(tmp_path / "r0001")
    write_run(d, run1_events())
    t0, recs = M.plan_records(d)
    assert t0 == T0 and [r["event"] for r in recs] == ["attack_start"] * 2 + ["flash_start"] + ["attack_start"] * 2
    assert [r["kind"] for r in recs] == ["PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel",
                                          "Flash:flash_crowd", "PolicyViolation:mirror", "DDoS:syn"]
    assert recs[0]["t_plan"] == T0 + 100.0 and recs[0]["t_record"] - recs[0]["t_plan"] == pytest.approx(0.5)
    assert recs[1]["t_plan"] == T0 + 200.05 and [r["id"] for r in recs] == [1, 2, None, 3, 4]
    # a plan logged as text is read as well
    e = run1_events()
    e[0]["plan"] = str(e[0]["plan"])
    write_run(str(tmp_path / "r0002"), e)
    assert [r["t_plan"] for r in M.plan_records(str(tmp_path / "r0002"))[1]] == [r["t_plan"] for r in recs]


@pytest.mark.parametrize("change, msg", [
    (lambda e: e[0]["kinds"].__setitem__(0, "rewrite_tunnel"), "kind 'rewrite_tunnel' of run_start"),
    (lambda e: e[0]["plan"][2].__setitem__(0, "DDoS"), "class 'DDoS' of the plan"),
    (lambda e: e.pop(4), "5 plan lines, 4 records"),                   # the record of rewrite_tunnel is missing
    (lambda e: e.insert(1, dict(event="run_start", t=T0 + 1, plan=[], kinds=[])), "2 records run_start"),
    (lambda e: e[0].pop("kinds"), "without a plan and kinds"),
])
def test_plan_records_stop(tmp_path, change, msg):
    e = run1_events()
    change(e)
    d = str(tmp_path / "r0001")
    write_run(d, e)
    with pytest.raises(M.PlanMismatch, match=msg):
        M.plan_records(d)


def test_at_or_after_tolerance():
    t = T0 + 77.7
    assert M.at_or_after(np.array([t, t - 5e-7, t - 2e-6, t + 0.1]), t).tolist() == [True, True, False, True]


def test_plan_structure_collects_the_errors_of_every_run(tmp_path):
    """Finding 1 of the review of 13.11: the matching of the plan on the scenario log of every run of a data set, the
    scenario logs only; the error of a run is collected, the other runs are still counted."""
    good, bad_kind, no_start, extra = (str(tmp_path / f"r000{k}") for k in range(1, 5))
    write_run(good, run1_events())
    e = run1_events()
    e[0]["kinds"][1] = "acl_bypass"                                  # the plan says acl_bypass, the record rewrite_tunnel
    write_run(bad_kind, e)
    e = run2_events()
    e = [x for x in e if x["event"] != "attack_start"]               # an episode that did not start
    write_run(no_start, e)
    e = run1_events()
    e.insert(-1, dict(event="flash_start", t=T0 + 590.0, server="h5", clients=["h1"], params=dict(kind="flash_crowd")))
    write_run(extra, e)                                              # a second flash_start, not in the plan
    ds = tmp_path / "ds"
    ds.mkdir()
    (ds / "meta.json").write_text(json.dumps(dict(run_dirs=[good, bad_kind, no_start, extra])))
    ps = M.plan_structure(ds)
    assert ps["runs"] == 4 and ps["records"] == 5 and len(ps["errors"]) == 3
    assert ps["episodes_three"] == {"PolicyViolation:acl_bypass": 1, "PolicyViolation:rewrite_tunnel": 1,
                                    "PolicyViolation:acl_tamper": 0}
    assert "r0002: plan line 1: kind 'acl_bypass'" in ps["errors"][0]
    assert "r0003: 1 plan lines, 0 records" in ps["errors"][1] and "r0004: 5 plan lines, 6 records" in ps["errors"][2]


def test_matched_episodes_stops_on_an_episode_without_its_record(tmp_path):
    """Two episodes with one id: the first one has no record attack_start of its id and time (the structural stop of
    onsets, now also run on the scenario logs by plan_structure)."""
    e = [dict(event="run_start", t=T1, plan=[["PolicyViolation", 50.0, 20.0], ["PolicyViolation", 80.0, 10.0]],
              kinds=["acl_tamper", "acl_tamper"], topology="fig3_1"),
         ev_start(1, T1 + 50.53, "PolicyViolation", "acl_tamper"), ev_end(1, T1 + 70.0, "PolicyViolation"),
         ev_start(1, T1 + 80.52, "PolicyViolation", "acl_tamper"), ev_end(1, T1 + 90.0, "PolicyViolation"),
         dict(event="run_end", t=T1 + 100)]
    d = str(tmp_path / "r0001")
    write_run(d, e)
    assert len(M.plan_records(d)[1]) == 2
    with pytest.raises(M.PlanMismatch, match="r0001: episode 1 has no matched record attack_start"):
        M.matched_episodes(d)


# ----------------------------------------------------------------------------------------------------- onsets
def test_gap_ticks_on_tick_boundaries(synth):
    df, ds, te = synth["df"], synth["ds"], synth["te"]
    ons = M.onsets(M.slim(df), ds)
    tab = ons.tab
    assert list(tab["kind"]) == ["PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel",
                                 "PolicyViolation:acl_tamper"]
    assert list(tab["gap_windows"]) == [5, 5, 6]
    assert tab["lag_s"].tolist() == pytest.approx([0.5, 0.52, 0.53])
    run, tick = df["run"].to_numpy(), df["tick"].to_numpy()
    # acl_bypass: t_plan = 100.0 s is the end of tick 999 (included), attack_start = 100.5 s the end of tick 1004
    # (the first attack tick, not a gap tick)
    g1 = np.flatnonzero(ons.gap & (run == 0) & (tick < 1500))
    assert tick[g1].tolist() == [999, 1000, 1001, 1002, 1003]
    assert df["y_true"].to_numpy()[np.flatnonzero((run == 0) & (tick == 1004))[0]] == CLASSES.index("PolicyViolation")
    # rewrite_tunnel: t_plan 200.05 s inside tick 1999 (end 200.0): the gap ticks end at 200.1 ... 200.5
    g2 = np.flatnonzero(ons.gap & (run == 0) & (tick > 1500))
    assert tick[g2].tolist() == [2000, 2001, 2002, 2003, 2004] and te[g2].min() >= T0 + 200.05
    # acl_tamper of run 2: ends 50.0 ... 50.5 before attack_start 50.53
    g3 = np.flatnonzero(ons.gap & (run == 1))
    assert tick[g3].tolist() == [499, 500, 501, 502, 503, 504]
    assert ons.gap.sum() == 16 and (df["y_true"].to_numpy()[ons.gap] == 0).all()
    assert set(ons.gap_variant[ons.gap]) == {VARIANTS.index(k) for k in M.THREE}
    # mirror, the flash crowd and syn get no gap windows; the corrected windows start at the first gap window
    for e in range(3):
        assert ons.cor[e][0] == np.flatnonzero(ons.gap_variant == VARIANTS.index(tab["kind"][e]))[0]
        assert np.array_equal(ons.cor[e][len(ons.cor[e]) - len(ons.rec[e]):], ons.rec[e])


def test_onsets_stop_on_overlap(synth, tmp_path):
    """A gap window carrying an attack label (an episode ending after the next one's t_plan) stops the count."""
    e = run1_events()                       # an earlier episode (udp, 90.0 ... 100.3 s) reaching into the gap
    e.insert(2, ev_start(9, T0 + 90.0, "DDoS", "udp"))
    e.insert(3, ev_end(9, T0 + 100.3, "DDoS"))
    e[0]["plan"].insert(0, ["DDoS", 90.0, 10.0])
    e[0]["kinds"].insert(0, "udp")
    write_run(synth["dirs"][0], e)
    df = synth["df"].copy()
    m = (df["run"] == 0).to_numpy()
    te = synth["te"][m]
    y, v = labels_of(e, te)
    df.loc[m, "y_true"], df.loc[m, "variant"] = y, v
    with pytest.raises(C.InputMismatch, match="gap window carries an attack label"):
        M.onsets(M.slim(df), synth["ds"])


@pytest.mark.parametrize("end, stops", [(99.95, True), (99.85, False)])
def test_onsets_stop_when_the_window_before_the_gap_is_policy_violation(synth, end, stops):
    """Finding 4 of the review of 13.11: an episode of another kind of policy violation (mirror, 90.0 ... end s) ends
    less than a tick before t_plan = 100.0 s of acl_bypass: the window before its first gap window (tick 998, end 99.9 s)
    is labelled PolicyViolation, and in B the relabelled gap would join its block; ending at 99.85 s it does not."""
    e = run1_events()
    e.insert(2, ev_start(9, T0 + 90.0, "PolicyViolation", "mirror"))
    e.insert(3, ev_end(9, T0 + end, "PolicyViolation"))
    e[0]["plan"].insert(0, ["PolicyViolation", 90.0, end - 90.0])
    e[0]["kinds"].insert(0, "mirror")
    write_run(synth["dirs"][0], e)
    df = synth["df"].copy()
    m = (df["run"] == 0).to_numpy()
    y, v = labels_of(e, synth["te"][m])
    df.loc[m, "y_true"], df.loc[m, "variant"] = y, v
    ref = M.slim(df)
    tick = ref["tick"].to_numpy()
    assert (ref["y_true"].to_numpy()[m & (tick == 998)][0] == CLASSES.index("PolicyViolation")) == stops
    if stops:
        with pytest.raises(C.InputMismatch, match=r"r0001 episode 1 PolicyViolation:acl_bypass: the window before its "
                                                  r"first gap window \(id 998\) is labelled PolicyViolation"):
            M.onsets(ref, synth["ds"])
    else:
        assert M.onsets(ref, synth["ds"]).gap.sum() == 16


# ----------------------------------------------------------------------------------------------------- labellings
def test_labellings_and_delay_from_t_plan(synth):
    df, ds, thr = synth["df"], synth["ds"], synth["thr"]
    ref = M.slim(df)
    ons = M.onsets(ref, ds)
    runs = np.unique(ref["run"].to_numpy())
    labs = M.labellings(ref, ons, np.zeros(len(ref), bool), runs)
    pa, pb = labs["A"].frame(df), labs["B"].frame(df)
    assert len(pa) == len(df) - 16 and len(pb) == len(df)
    assert (pb["y_true"].to_numpy()[ons.gap] == CLASSES.index("PolicyViolation")).all()
    assert np.array_equal(pb["variant"].to_numpy()[ons.gap], ons.gap_variant[ons.gap])
    assert not np.isin(pa["id"].to_numpy(), df["id"].to_numpy()[ons.gap]).any()
    # B: the block of acl_bypass starts at its first gap window (tick 999); A: the normal block ends before tick 999
    bB, _ = blocks_of(pb)
    first_gap = int(np.flatnonzero(ons.gap)[0])
    assert bB[first_gap] == bB[ons.rec[0][0]] and bB[first_gap - 1] != bB[first_gap]
    eps = np.arange(len(ons.tab))
    ov = M.a_override(labs, ons, eps)
    st = {}
    for name in ("published", "B", "A"):
        lab = labs[name]
        st[name] = M.table_stats(lab.frame(df), lab, thr)
    for ba, bb in ov:
        st["A"]["ep"][ba] = st["B"]["ep"][bb]
    m = {name: M.table_measures(st[name], np.ones((1, labs[name].nb))) for name in M.LABS}
    # detected at argmax: acl_bypass, rewrite_tunnel, acl_tamper (mirror and syn have no alarm)
    # recorded delays 0.0, 0.2, 0.0 -> median 0.0; from t_plan 0.2, 0.7, 0.6 -> median 0.6, p95 0.7
    assert m["published"]["delay_median_s"][0] == pytest.approx(0.0)
    assert m["A"]["delay_median_s"][0] == pytest.approx(0.6) and m["B"]["delay_median_s"][0] == pytest.approx(0.6)
    assert m["A"]["delay_p95_s"][0] == pytest.approx(0.7) and m["B"]["delay_p95_s"][0] == pytest.approx(0.7)
    # alarms per hour: three alarm series in the normal blocks of the published labels (gap of acl_bypass, tick 3000,
    # tick 498 of run 2), two in A and B (the gap windows are no longer normal)
    hours = {name: st[name]["alarm"][:, 1].sum() / 3600.0 for name in M.LABS}
    assert m["published"]["alarms_per_hour"][0] * hours["published"] == pytest.approx(3)
    assert m["A"]["alarms_per_hour"][0] * hours["A"] == pytest.approx(2)
    assert m["B"]["alarms_per_hour"][0] == pytest.approx(m["A"]["alarms_per_hour"][0])
    # FPR: 5 false alarms in the published labels, 2 in A and B (equal normal windows); outside the crowds: the windows
    # of the flash crowd are not removed here (no crowd mask), so both FPR agree
    n_norm = {name: int((labs[name].y == 0).sum()) for name in M.LABS}
    assert m["published"]["fpr_at_fpr1"][0] == pytest.approx(5 / n_norm["published"])
    assert m["A"]["fpr_at_fpr1"][0] == pytest.approx(2 / n_norm["A"]) and n_norm["A"] == n_norm["B"]
    assert m["A"]["fpr_outside_at_fpr1"][0] == pytest.approx(m["A"]["fpr_at_fpr1"][0])


def test_window_before_and_first_from_t_plan(synth):
    df, ds = synth["df"], synth["ds"]
    ref = M.slim(df)
    ons = M.onsets(ref, ds)
    hit = df["y_pred"].to_numpy() != 0
    out = {}
    for v, pos in (("recorded", ons.rec), ("corrected", ons.cor)):
        first = np.array([p[0] for p in pos])
        prev = P.previous_window(ref, first)
        assert np.array_equal(prev, first - 1)
        out[v] = P.episode_alarms(hit, pos, prev)
    # acl_bypass: recorded first window has an alarm and so has the window before (a gap window); from t_plan neither
    # rewrite_tunnel: no alarm before; acl_tamper: an alarm on the window before t_plan (tick 498), none on the gap
    assert out["recorded"]["first"].tolist() == [1, 0, 1] and out["recorded"]["before"].tolist() == [1, 0, 0]
    assert out["corrected"]["first"].tolist() == [0, 0, 0] and out["corrected"]["before"].tolist() == [0, 0, 1]
    assert out["recorded"]["delay"].tolist() == pytest.approx([0.0, 0.2, 0.0])
    assert out["corrected"]["delay"].tolist() == pytest.approx([0.2, 0.7, 0.6])


class FakeSeries:
    """The duck type of d2p_20_onset.Series on the synthetic windows (one model group of two equal seeds, one rule)."""
    study = "fresh"

    def __init__(self, synth):
        self.ds_dir, self.df, self.thr = synth["ds"], synth["df"], synth["thr"]

    def groups(self):
        return ["dtcatgard_S", "rule_s"]

    def load(self, g):
        n = 2 if g == "dtcatgard_S" else 1
        return [self.df.copy() for _ in range(n)], [dict(self.thr) for _ in range(n)]

    def crowds(self, ref):
        return np.zeros(len(ref), bool)


def test_series_block_on_synthetic_windows(synth):
    out = M.series_block(FakeSeries(synth), np.random.default_rng(1), 40)
    assert out["gap_windows"] == 16 and out["three_kinds"] == list(M.THREE)
    assert {k: r["windows"] for k, r in out["gap"].items()} == {**{k: w for k, w in zip(M.THREE, (5, 5, 6))}, "all": 16}
    assert out["gap"]["all"]["episodes"] == 3 and out["gap"]["all"]["runs"] == 2
    n_norm = int((synth["df"]["y_true"] == 0).sum())
    assert out["gap"]["all"]["share_of_normal"]["value"] == pytest.approx(16 / n_norm)
    # false alarms of the published labels: 3 of 5 on gap windows (all levels: 1 - p_0 = 0.95 above both thresholds)
    for lv in ("argmax", "0.01", "0.001"):
        r = out["fa_gap"]["dtcatgard_S"][lv]
        assert r["value"] == pytest.approx(0.6) and r["in_gap"] == 3 and r["false_alarms"] == 5
        assert r["lo"] <= 0.6 + 1e-12 and 0.6 - 1e-12 <= r["hi"]
    p9 = out["p9"]["dtcatgard_S"]["levels"]["argmax"]
    rec = {k: p9[k]["recorded"] for k in M.THREE}
    cor = {k: p9[k]["corrected"] for k in M.THREE}
    assert [rec[k]["delay_median_s"]["value"] for k in M.THREE] == pytest.approx([0.0, 0.2, 0.0])
    assert [cor[k]["delay_median_s"]["value"] for k in M.THREE] == pytest.approx([0.2, 0.7, 0.6])
    assert [rec[k]["before"]["value"] for k in M.THREE] == [1.0, 0.0, 0.0]
    assert [cor[k]["before"]["value"] for k in M.THREE] == [0.0, 0.0, 1.0]
    assert all(cor[k]["found"]["value"] == 1.0 and cor[k]["episodes"] == 1 for k in M.THREE)
    # B: the gap windows join the windows of the kind: acl_bypass 300 recorded + 5 gap windows, alarms on 1001 ... 1303
    kb = out["kinds_B"]["dtcatgard_S"]["0.01"]
    assert kb["PolicyViolation:acl_bypass"]["value"] == pytest.approx((1303 - 1001 + 1) / (300 + 5))
    assert kb["PolicyViolation:rewrite_tunnel"]["value"] == pytest.approx((2304 - 2007 + 1) / (300 + 5))
    assert kb["PolicyViolation:acl_tamper"]["value"] == pytest.approx((698 - 505 + 1) / (194 + 6))
    t = out["table"]["dtcatgard_S"]
    assert t["A"]["delay_median_s"]["value"] == pytest.approx(0.6) and t["published"]["delay_median_s"]["value"] == 0.0
    assert t["A"]["fpr_at_fpr1"]["value"] == pytest.approx(t["B"]["fpr_at_fpr1"]["value"])
    assert out["windows_A"] == len(synth["df"]) - 16 and out["windows_B"] == len(synth["df"])
    assert set(out["table"]) == {"dtcatgard_S", "rule_s"} and out["p9"]["rule_s"]["seeds"] == 1


def test_series_block_without_the_three_kinds(synth, tmp_path):
    """No episode of the three kinds: no gap windows, one labelling, items 2-4 empty."""
    e = run1_events()
    e = [x for x in e if not (x.get("params") or {}).get("kind") in ("acl_bypass", "rewrite_tunnel")
         and x.get("id") not in (1, 2)]
    e[0] = dict(e[0], plan=e[0]["plan"][2:], kinds=e[0]["kinds"][2:])
    write_run(synth["dirs"][0], e)
    write_run(synth["dirs"][1], [dict(event="run_start", t=T1, plan=[], kinds=[]), dict(event="run_end", t=T1 + 100)])
    df = synth["df"].copy()
    te = synth["te"]
    for k, ev in enumerate((e, [])):
        m = (df["run"] == k).to_numpy()
        y, v = labels_of(ev, te[m])
        df.loc[m, "y_true"], df.loc[m, "variant"] = y, v
    s = dict(synth, df=df)
    out = M.series_block(FakeSeries(s), np.random.default_rng(2), 20)
    assert out["gap_windows"] == 0 and out["three_kinds"] == [] and list(out["table"]["dtcatgard_S"]) == ["published"]
    assert out["p9"] == {} and out["kinds_B"] == {} and out["fa_gap"] == {}


def test_boot_ratio():
    num = np.array([[1.0, 0.0, 2.0], [0.0, 0.0, 3.0]])
    den = np.array([[2.0, 0.0, 4.0], [1.0, 0.0, 3.0]])
    r = M.boot_ratio(num, den, np.random.default_rng(3), 200)
    assert r["value"] == pytest.approx(np.mean([3 / 6, 3 / 4])) and r["seeds"] == pytest.approx([0.5, 0.75])
    assert r["in_gap"] == pytest.approx(3.0) and r["false_alarms"] == pytest.approx(5.0)
    assert 0.0 <= r["lo"] <= r["value"] <= r["hi"] <= 1.0
    z = M.boot_ratio(np.zeros((2, 3)), np.zeros((2, 3)), np.random.default_rng(3), 50)
    assert z["value"] is None


def test_published_kind():
    pub = {"per_kind": {"m": {"1": {"k": dict(value=0.5, lo=0.4, hi=0.6, runs=3)},
                              "0.1": {"k": dict(value=0.2, lo=0.1, hi=0.3, runs=3)}},
                        "r": {"matched": {"k": dict(value=0.9, lo=0.8, hi=1.0, runs=2)}}}}
    assert M.published_kind(pub, "m", 0.01, "k")["value"] == 0.5 and M.published_kind(pub, "m", 0.001, "k")["runs"] == 3
    assert M.published_kind(pub, "r", "matched", "k")["value"] == 0.9 and M.published_kind(pub, "x", 0.01, "k") is None


def test_item_2_published_next_to_the_recorded_version(synth):
    """Finding 5 of the review of 13.11: the published [П] 9 stands next to the recorded version of its groups, and the
    point values are compared (counts exactly, the five statistics within 1e-9); a difference or a missing kind is
    reported (the main mode stops on it)."""
    out0 = M.series_block(FakeSeries(synth), np.random.default_rng(5), 30)
    lv0 = out0["p9"]["dtcatgard_S"]["levels"]
    assert out0["p9"]["dtcatgard_S"]["published_kinds"] is None and M.p9_mismatches(out0) == []
    pub9 = {"groups": {"dtcatgard_S": {"seeds": 2, "levels": {lv: {k: json.loads(json.dumps(dv[k]["recorded"]))
                                                                   for k in dv} for lv, dv in lv0.items()}}}}
    out = M.series_block(FakeSeries(synth), np.random.default_rng(6), 30, pub9=pub9)
    cell = out["p9"]["dtcatgard_S"]["levels"]["argmax"]["PolicyViolation:acl_bypass"]
    assert set(cell) == {"recorded", "corrected", "published"} and "published" not in out["p9"]["rule_s"]["levels"]["argmax"][
        "PolicyViolation:acl_bypass"]
    assert out["p9"]["dtcatgard_S"]["published_kinds"]["argmax"] == list(M.THREE) and M.p9_mismatches(out) == []
    md = M.report(dict(series={"fresh": out}), "dev")
    assert "| dtcatgard_S | argmax | acl_bypass | 1 | опубликовано |" in md and "| rule_s | argmax | acl_bypass | 1 | по записи |" in md
    pub9["groups"]["dtcatgard_S"]["levels"]["0.01"]["PolicyViolation:acl_tamper"]["first"]["value"] = 0.25
    pub9["groups"]["dtcatgard_S"]["levels"]["0.001"]["PolicyViolation:rewrite_tunnel"]["episodes"] = 2
    del pub9["groups"]["dtcatgard_S"]["levels"]["argmax"]["PolicyViolation:acl_bypass"]
    bad = M.p9_mismatches(M.series_block(FakeSeries(synth), np.random.default_rng(7), 30, pub9=pub9))
    assert any("0.01 PolicyViolation:acl_tamper: first 1.0 != 0.25" in b for b in bad)
    assert any("0.001 PolicyViolation:rewrite_tunnel: episodes 1 != 2" in b for b in bad)
    assert any("argmax: kinds" in b for b in bad) and any("argmax PolicyViolation:acl_bypass: no cell" in b for b in bad)


# ----------------------------------------------------------------------------------------------------- definition check
def _rule(first, lo, hi, prio=30010):
    return dict(first=first, priority=prio, lo=lo, hi=hi, polls=3)


def test_judge_episode_takes_the_first_rule_alone():
    """Finding 2 of the review of 13.11: the first rule is judged on its own bounds whatever the second one shows; a
    missing, inconsistent or doubled first rule is not restored (counted apart)."""
    tp = 1000.0
    ok, late, bad = _rule(True, tp + 0.005, tp + 0.009), _rule(False, tp + 0.045, tp + 0.060, 30000), _rule(False, tp + 0.02, tp + 0.01)
    j = M.judge_episode([ok, bad], tp)
    assert j["first"] == "restored" and j["within"] and not j["all_rules_restored"] and not j["within_all"]
    j = M.judge_episode([ok, late], tp)
    assert j["within"] and j["all_rules_restored"] and not j["within_all"] and j["first_is_earliest"]
    assert M.judge_episode([late], tp)["first"] == "not_found"
    assert M.judge_episode([_rule(True, tp + 0.03, tp + 0.02), ok | dict(first=False)], tp)["first"] == "inconsistent"
    assert M.judge_episode([ok, dict(ok, lo=tp + 0.006)], tp)["first"] == "ambiguous"
    j = M.judge_episode([_rule(True, tp - 0.002, tp + 0.004), late], tp)
    assert j["restored"] and not j["within"]                               # installed before t_plan
    assert not M.judge_episode([_rule(True, tp + 0.04, tp + 0.051)], tp)["within"]


def test_summarize_definition_counts_the_unrestored_apart():
    tp = 0.0
    def row(name, rules, series="d2dev"):
        return dict(run=name, id=1, series=series, d2dev=series == "d2dev", **M.judge_episode(rules, tp))
    good = row("r1", [_rule(True, 0.005, 0.01), _rule(False, 0.02, 0.03)])
    nf = row("r2", [_rule(False, 0.02, 0.03)], "d2rdev")
    inc = row("r3", [_rule(True, 0.03, 0.02), _rule(False, 0.02, 0.03)], "d2rdev")
    d = M.summarize_definition([good, nf, inc])
    assert d["ok"] and d["episodes"] == 3 and d["restored"] == 1 and d["within"] == 1
    assert d["not_found"] == 1 and d["inconsistent"] == 1 and d["ambiguous"] == 0
    assert d["not_restored"] == ["r2#1 (not_found)", "r3#1 (inconsistent)"]
    assert d["by_series"]["d2rdev"]["restored"] == 0 and d["d2dev_only"]["within"] == 1
    assert not M.summarize_definition([nf, inc])["ok"]                     # no first rule restored: the count stops
    late = row("r4", [_rule(True, 0.04, 0.06)])
    assert not M.summarize_definition([good, late, nf])["ok"]


def test_injected_marks_the_first_command():
    inv = {"hosts": {"h4": {"ip": "10.0.0.4"}, "h2": {"ip": "10.0.0.2"}, "h9": {"ip": "10.0.0.9"}}}
    def r(prio, src, dst, table=0, cookie=0):
        return [{"ipv4_src": src, "ipv4_dst": dst}, prio, cookie, 0, 0, 1, 0, 0, 0, table, [], []]
    rows = [r(30010, "10.0.0.4", "10.0.0.2"), r(30000, "10.0.0.4", "10.0.0.2"), r(30000, "10.0.0.9", "10.0.0.2"),
            r(30010, "10.0.0.4", "10.0.0.2", table=1), r(30010, "10.0.0.4", "10.0.0.2", cookie=7)]
    ep = dict(kind="PolicyViolation:acl_bypass", attackers=["h4"], params=dict(priority=30010, server="h2"))
    assert [(x[1], f) for x, f in M.injected(rows, ep, inv)] == [(30010, True), (30000, False)]
    rows = [r(30005, "10.0.0.2", "10.0.0.4"), r(30005, "10.0.0.4", "10.0.0.2"), r(30000, "10.0.0.4", "10.0.0.2")]
    ep = dict(kind="PolicyViolation:rewrite_tunnel", attackers=["h4"], params=dict(priority=30005, server="h2"))
    assert [(x[0]["ipv4_src"], f) for x, f in M.injected(rows, ep, inv)] == [("10.0.0.2", False), ("10.0.0.4", True)]


def _snap_line(ts, flows_t=None):
    sw = dict(name="s1", flows_t=ts - 0.01 if flows_t is None else flows_t, flows_reply_ms=2.0,
              flows=[dict(match={"ipv4_src": "10.0.0.4", "ipv4_dst": "10.0.0.2"}, priority=30010, cookie=0,
                          packet_count=0, byte_count=0, duration_sec=0, duration_nsec=5_000_000, idle_timeout=0,
                          hard_timeout=0, table_id=0, actions=[], out_ports=[])])
    return json.dumps(dict(received_at=ts + 0.03, snapshot=dict(format="t", timestamp=ts, collected_at=ts + 0.02,
                                                                 switches=[sw]))) + "\n"


def test_scan_snapshots_reads_to_the_end_and_checks_zcat(tmp_path):
    """Finding 3 of the review of 13.11: a late timestamp does not end the reading (the polls after it are kept and the
    disorder is counted); a damaged file (zcat exit code), a line without a timestamp and snapshots that end before the
    last window stop."""
    f = tmp_path / "snapshots.jsonl.gz"
    ts = [100.0, 100.1, 103.0, 100.2, 100.3, 104.0, 105.0]              # 103.0 lies after the window, out of order
    with gzip.open(f, "wt") as fh:
        fh.writelines(_snap_line(t) for t in ts)
    polls, info = M.scan_snapshots(f, [(99.95, 100.35, "s1"), (103.5, 104.5, "s1")])
    assert [round(p[0] + 0.01, 3) for p in polls["0"]] == [100.0, 100.1, 100.2, 100.3] and len(polls["1"]) == 1
    assert info == dict(lines=7, out_of_order=2) and polls["0"][0][1] == pytest.approx(100.0 - 0.01 + 0.002)
    with pytest.raises(C.InputMismatch, match="before the end"):
        M.scan_snapshots(f, [(99.95, 105.6, "s1")])
    with gzip.open(tmp_path / "long.jsonl.gz", "wt") as fh:      # a file long enough to be cut inside the stream
        fh.writelines(_snap_line(100.0 + 0.1 * k) for k in range(400))
    raw = (tmp_path / "long.jsonl.gz").read_bytes()
    (tmp_path / "cut.jsonl.gz").write_bytes(raw[: len(raw) // 2])
    with pytest.raises(C.InputMismatch, match="zcat exited with [1-9]"):
        M.scan_snapshots(tmp_path / "cut.jsonl.gz", [(99.95, 100.35, "s1")])
    with gzip.open(tmp_path / "nots.jsonl.gz", "wt") as fh:
        fh.writelines([_snap_line(100.0), json.dumps(dict(other=1)) + "\n", _snap_line(101.0)])
    with pytest.raises(C.InputMismatch, match="line 2 has no timestamp"):
        M.scan_snapshots(tmp_path / "nots.jsonl.gz", [(99.95, 100.35, "s1")])


# ----------------------------------------------------------------------------------------------------- modes
def run_script(*args):
    env = {k: v for k, v in os.environ.items() if k not in ("DTCG_SERVICE", "DTCG_DROP_FEATURES")}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=os.path.join(REPO, "src"), CUDA_VISIBLE_DEVICES="")
    return subprocess.run([sys.executable, os.path.join(REPO, "scripts", "d2p_20_onset.py"), *args], cwd=REPO, env=env,
                          capture_output=True, text=True, timeout=300)


def test_main_mode_refused_before_the_tag():
    if C.code_tag_at_head() == M.TAG:
        pytest.skip("the tag of the main mode is on HEAD: the main mode would run")
    p = run_script()
    assert p.returncode != 0 and f"only at the tag {M.TAG}" in p.stderr
    p = run_script("--boot", "10")
    assert p.returncode != 0 and "10000 bootstrap replicates" in p.stderr
    p = run_script("--only", "fresh")
    assert p.returncode != 0 and "--only only with --dev" in p.stderr


def test_main_mode_refuses_an_existing_summary(tmp_path, monkeypatch):
    (tmp_path / "p20").mkdir()
    (tmp_path / "p20" / "summary.json").write_text("{}")
    monkeypatch.setattr(C, "POSTHOC", tmp_path)
    monkeypatch.setattr(C, "code_tag_at_head", lambda tags=None, allowed=None: M.TAG)
    monkeypatch.setattr(sys, "argv", ["d2p_20_onset.py"])
    with pytest.raises(SystemExit, match="exists"):
        M.main()


def test_main_mode_refuses_out_dir(tmp_path):
    """Finding 9 of the review of 13.11: the main mode takes no --out-dir (its guard against a second count looks only
    at results/article_d2/posthoc/p20)."""
    p = run_script("--out-dir", str(tmp_path))
    assert p.returncode != 0 and "--out-dir only with --selfcheck or --dev" in p.stderr
    assert not any(tmp_path.iterdir())


def test_tag_of_the_main_mode():
    assert M.TAGS == ("d2posthoc3",) and M.TAG not in C.CODE_TAGS and C.CODE_TAGS == ("d2posthoc1", "d2posthoc1b")
    assert C.rng(M.ITEM).bit_generator.state == np.random.default_rng(20261113 + 2000).bit_generator.state


def _state(tags, dirty=()):
    return lambda: dict(commit="0" * 40, describe="t", tags_at_head=list(tags), dirty=list(dirty))


def test_tags_of_wave_1_and_of_item_20_do_not_cross(tmp_path, monkeypatch):
    """Finding 6 of the review of 13.11: require_tag takes the tags of the item (by default CODE_TAGS of wave 1);
    write_summary names the tag of the item on HEAD (code_state stubbed: no git state is read)."""
    for tags, wave1, item20 in ((["d2posthoc3"], False, True), (["d2posthoc1"], True, False),
                                (["d2posthoc1b", "d2posthoc3"], True, True), ([], False, False)):
        monkeypatch.setattr(C, "code_state", _state(tags))
        for allowed, ok in ((None, wave1), (M.TAGS, item20)):
            if ok:
                C.require_tag(False, allowed)
            else:
                with pytest.raises(SystemExit, match="none of the tags " + ("d2posthoc1, d2posthoc1b" if allowed is None
                                                                             else "d2posthoc3")):
                    C.require_tag(False, allowed)
    monkeypatch.setattr(C, "POSTHOC", tmp_path)
    monkeypatch.setattr(C, "code_state", _state(["d2posthoc3"]))
    p = C.write_summary("99test", dict(x=1), md="# t\n", name="t", mode="main", allowed=M.TAGS)
    assert json.loads(p.read_text())["meta"]["code_tag"] == "d2posthoc3"
    p = C.write_summary("99test", dict(x=1), md="# t\n", name="u", mode="main")
    assert json.loads(p.read_text())["meta"]["code_tag"] is None


def _no_data(monkeypatch):
    """Every reader of the data raises: a main mode refused by the tag reads nothing."""
    def boom(*a, **k):
        raise AssertionError("data read")
    for name in ("verify_frozen", "load_group", "load_preds", "load_val", "published", "scenario_events",
                 "verify_predictions", "dataset_dir"):
        monkeypatch.setattr(C, name, boom)
    monkeypatch.setattr(P.Source, "verify", boom)


@pytest.mark.parametrize("name", ["d2p_09_delay", "d2p_02_matched", "d2p_08_guard"])
def test_wave_1_main_mode_refused_at_d2posthoc3(name, monkeypatch):
    """Finding 6: a script of wave 1 (through d2p_episodes.main_flow or with require_tag in its main) does not run its
    main mode at the tag d2posthoc3 on a clean HEAD, and reads no data."""
    mod = importlib.import_module(name)
    monkeypatch.setattr(C, "tags_at_head", lambda: ["d2posthoc3"])
    monkeypatch.setattr(C, "dirty_files", lambda: [])
    _no_data(monkeypatch)
    monkeypatch.setattr(sys, "argv", [f"{name}.py"])
    before = dict(C.INPUTS)
    with pytest.raises(SystemExit, match="none of the tags d2posthoc1, d2posthoc1b is on HEAD"):
        mod.main()
    assert C.INPUTS == before


def test_item_20_main_mode_refused_at_d2posthoc1(monkeypatch):
    """Finding 6: [П] 20 does not run its main mode at d2posthoc1 (nor at d2posthoc1b) on a clean HEAD, and reads no
    data; its main_flow gate refuses as well."""
    monkeypatch.setattr(C, "dirty_files", lambda: [])
    _no_data(monkeypatch)
    before = dict(C.INPUTS)
    for tag in ("d2posthoc1", "d2posthoc1b"):
        monkeypatch.setattr(C, "tags_at_head", lambda tag=tag: [tag])
        monkeypatch.setattr(sys, "argv", ["d2p_20_onset.py"])
        with pytest.raises(SystemExit, match="only at the tag d2posthoc3"):
            M.main()
        with pytest.raises(SystemExit, match="none of the tags d2posthoc3 is on HEAD"):
            P.require_mode(argparse.Namespace(selfcheck=False, dev=False), M.TAGS)
    assert C.INPUTS == before
    monkeypatch.setattr(C, "tags_at_head", lambda: ["d2posthoc3"])
    assert P.require_mode(argparse.Namespace(selfcheck=False, dev=False), M.TAGS) == "main"


# ----------------------------------------------------------------------------------------------------- development data
@dev_only
def test_plan_of_every_development_run():
    lags = {}
    for ds in M.DEV_SETS:
        for rd in C.run_dirs(ds):
            t0, recs = M.plan_records(rd)
            for r in recs:
                lags.setdefault(r["kind"], []).append(r["t_record"] - r["t_plan"])
    for k in M.THREE:
        assert len(lags[k]) >= 20 and 0.5 < min(lags[k]) and max(lags[k]) < 0.6, (k, min(lags[k]), max(lags[k]))
    others = [x for k, v in lags.items() if k not in M.THREE for x in v]
    assert min(others) >= 0.0 and max(others) < 0.31
    for ds in M.DEV_SETS:                       # the same matching as the self-check runs on the fresh series
        ps = M.plan_structure(ds)
        assert ps["errors"] == [] and ps["runs"] == len(C.run_dirs(ds)) and min(ps["episodes_three"].values()) > 0


@dev_only
def test_onsets_on_validation_of_d2dev():
    ds = "data/d2dev_fig3_1"
    v = C.load_val("fresh", "dtcatgard_S")[0]
    ref = M.slim(P.as_frame(v))
    ons = M.onsets(ref, C.absp(ds))
    tab = ons.tab
    assert len(tab) == 12 and tab["kind"].value_counts().to_dict() == {k: 4 for k in M.THREE}
    assert set(tab["run_name"]) <= {"r1410", "r1420", "r1423", "r1425", "r1431", "r1432", "r1433", "r1434"}
    assert tab["gap_windows"].between(5, 6).all() and (0.5 < tab["lag_s"]).all() and (tab["lag_s"] < 0.6).all()
    assert (ref["y_true"].to_numpy()[ons.gap] == 0).all()
    first_rec = np.array([r[0] for r in ons.rec])
    prev = P.previous_window(ref, first_rec)
    assert ons.gap[prev].all()                       # the published "window before" is a gap window
    assert all(ons.cor[e][0] == ons.rec[e][0] - tab["gap_windows"][e] for e in range(len(tab)))


@dev_only
def test_definition_check_on_one_episode():
    d = M.definition_check(only=[("r1410", 1)])
    assert d["episodes"] == 1 and d["restored"] == 1 and d["ok"] and d["d2dev_only"]["within"] == 1
    assert d["not_restored"] == [] and d["by_series"]["d2dev"]["within"] == 1 and d["first_is_earliest"] == 1
    assert d["scans"]["r1410"]["lines"] > 10_000 and d["scans"]["r1410"]["out_of_order"] == 0
    row = d["rows"][0]
    assert row["kind"] == "PolicyViolation:acl_bypass" and row["rules"] == 2 and row["within"] and row["within_all"]
    assert row["first"] == "restored" and row["series"] == "d2dev" and row["all_rules_restored"]
    for b in row["bounds"]:
        assert 0.0 <= b["lo_s"] <= b["hi_s"] <= M.DEF_WINDOW_S and b["polls"] >= 1 and b["consistent"]
    # the first rule (the bypass rule, priority 30010) before the shadow rule (30000): the change of the table
    assert [b["priority"] for b in row["bounds"]] == [30010, 30000] and row["bounds"][0]["hi_s"] < row["bounds"][1]["lo_s"]
    assert [b["first"] for b in row["bounds"]] == [True, False]


@dev_only
def test_items_on_the_dev_stand_in_of_d2dev():
    class Two(M.Series):
        def groups(self):
            return ["dtcatgard_S", "rule_s"]
    ser = Two("fresh", dev=True)
    out = M.series_block(ser, np.random.default_rng(4), 30)
    assert out["three_kinds"] == list(M.THREE) and out["gap_windows"] > 50
    # the recorded version of [П] 9 equals d2p_09_delay on the episode table of the same windows
    import d2p_09_delay as D9
    dfs, thrs = ser.load("dtcatgard_S")
    df0 = dfs[0]
    idx, tab = P.episode_table(df0, ser.ds_dir)
    pos = P.episode_positions(idx, len(tab))
    prev = P.previous_window(df0, np.array([p[0] if len(p) else -1 for p in pos], dtype=np.int64))
    for lv in ("argmax", 0.01):
        per_seed = [P.episode_alarms(D9.hits(df, t, lv), pos, prev) for df, t in zip(dfs, thrs)]
        for k in M.THREE:
            e_k = np.flatnonzero((tab["kind"] == k).to_numpy() & (tab["windows"].to_numpy() > 0))
            runs_k, rp = np.unique(tab["run"].to_numpy()[e_k], return_inverse=True)
            want = D9.summarize(per_seed, e_k, rp, len(runs_k), np.random.default_rng(0), 1)
            got = out["p9"]["dtcatgard_S"]["levels"][str(lv)][k]["recorded"]
            for stat in D9.STATS:
                assert got[stat]["value"] == pytest.approx(want[stat]["value"], abs=1e-12, nan_ok=True)
            cor = out["p9"]["dtcatgard_S"]["levels"][str(lv)][k]["corrected"]
            assert cor["before"]["value"] <= got["before"]["value"]
    # the published labels: the table equals block_stats / measures_from on the frames as the openings compute it
    block, label = blocks_of(df0)
    pts = [measures_from(block_stats(df, block, len(label), t), np.ones((1, len(label)))) for df, t in zip(dfs, thrs)]
    t = out["table"]["dtcatgard_S"]
    for m in ("macro_f1", "fpr_at_fpr1", "alarms_per_hour", "delay_median_s"):
        assert t["published"][m]["value"] == pytest.approx(np.nanmean([p[m][0] for p in pts]), abs=1e-12)
    assert t["A"]["fpr_at_fpr1"]["value"] == pytest.approx(t["B"]["fpr_at_fpr1"]["value"])
    assert t["A"]["alarms_per_hour"]["value"] == pytest.approx(t["B"]["alarms_per_hour"]["value"])
    assert t["A"]["alarms_per_hour"]["value"] < t["published"]["alarms_per_hour"]["value"]
    assert t["A"]["delay_median_s"]["value"] == pytest.approx(t["B"]["delay_median_s"]["value"])
