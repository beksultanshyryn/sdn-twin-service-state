"""Post hoc analysis of article D2, wave 1, part B (docs/article_d2/protocol_posthoc.md of the main repository): the scripts
d2p_01b_rules, d2p_05_early_late, d2p_07_d2s, d2p_08_guard and d2p_09_delay on development data only (the dev stand-ins:
validation predictions of the frozen models on d2dev, d2fdevu and d2rdevu, the rules on the same windows, the scenario
logs of the development runs), with few bootstrap replicates. No fresh series is read: the data sets and predictions
of the openings are not loaded here, and the sha256 checks (which hash them) are left to the scripts' own modes.
Run without DTCG_SERVICE (d2p_common refuses it)."""
import argparse
import importlib
import json
import os
import sys

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.join(REPO, "scripts"))

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)
if not os.path.exists(os.path.join(REPO, "data", "d2dev_fig3_1", "ticks.npz")):
    pytest.skip("development data sets not present", allow_module_level=True)

import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from  # noqa: E402

NB = 200


@pytest.fixture(scope="module")
def fresh_dev():
    return P.Source("fresh", dev=True)


@pytest.fixture(scope="module")
def random_dev():
    return P.Source("random", dev=True)


@pytest.fixture(scope="module")
def flash_dev():
    return P.Source("flash", dev=True)


def test_dev_sources_are_development_data(fresh_dev, random_dev):
    for src in (fresh_dev, random_dev):
        assert src.dev and "dev" in src.ds_dir.name and "fresh" not in src.ds_dir.name
        dfs, thrs = src.group(C.PAIRS[src.model_study][0])
        assert len(dfs) == 10 and all(0.01 in t and 0.001 in t for t in thrs)
        assert np.isin(dfs[0]["run"].to_numpy(), C.run_ids(src.ds_dir)).all()
    assert C.MATCHED in random_dev.group("dtcatgard_Sr")[1][0]


def test_p05_parts_on_dev(fresh_dev):
    import d2p_05_early_late as M
    gen = np.random.default_rng(5)
    a = M.part_a(fresh_dev, gen, NB)
    df0 = fresh_dev.group("dtcatgard_S")[0][0]
    for kind, d1 in a["parts"].items():
        km = C.kind_mask(df0, [kind])
        for lv in ("1", "0.1"):
            whole = d1["episode"][lv]
            assert whole["early"]["windows"] + whole["late"]["windows"] == int(km.sum())
            for part in ("early", "late"):
                r = whole[part]
                assert d1["first20"][lv][part]["windows"] <= r["windows"]
                if r["runs"]:
                    assert r["delta"] == pytest.approx(r["S"]["value"] - r["noS"]["value"], abs=1e-12)
                    assert r["lo"] <= r["delta"] + 1e-12 and r["delta"] - 1e-12 <= r["hi"]


def test_p05_episodes_on_dev(random_dev):
    import d2p_05_early_late as M
    b = M.part_b(random_dev, np.random.default_rng(6), NB)
    assert b["episodes"] and b["below_256"]["episodes"] == len(b["episodes"])
    for model, d in b["spearman"].items():
        for x, r in d.items():
            assert r["rho"] is None or -1.0 <= r["rho"] <= 1.0
    e = b["episodes"][0]
    assert e["conns_planned"] == e["conns_param"] * e["n_attackers"]


def test_p08_guard_on_dev(fresh_dev):
    import d2p_08_guard as M
    out = M.series(fresh_dev, np.random.default_rng(8), NB)
    df0 = fresh_dev.group("dtcatgard_S")[0][0]
    normal = C.normal_mask(df0)
    for g in M.groups_of("fresh"):
        dfs, thrs = fresh_dev.group(g)
        for lv, tag in ((0.01, "1"), (0.001, "0.1")):
            want = float(np.mean([((1.0 - df["p_0"].to_numpy()) > t[lv])[normal].mean() for df, t in zip(dfs, thrs)]))
            for v in M.GVARIANTS:
                assert out["groups"][g]["fpr"][tag][v]["0.0"]["pooled"]["value"] == pytest.approx(want, abs=1e-12)
    for v in M.GVARIANTS:
        ex = [out["excluded"][v][str(G)] for G in P.GUARD_GRID]
        assert ex[0] == 0 and all(b >= a for a, b in zip(ex, ex[1:]))
    assert out["excluded"]["any"]["60.0"] >= out["excluded"]["slow"]["60.0"]
    r = out["rules"]["rule_s"]
    assert len(r["fpr_by_run"]) == out["runs"] and 0.0 <= r["inside_60s"]["any"]["value"] <= 1.0


def test_p09_delay_on_dev(fresh_dev):
    import d2p_09_delay as M
    out = M.series(fresh_dev, np.random.default_rng(9), NB)
    for g in ("dtcatgard_S", "dtcatgard_noS", "rule_s"):
        dfs, thrs = fresh_dev.group(g)
        df0 = dfs[0]
        block, label = blocks_of(df0)
        ms = [measures_from(block_stats(df, block, len(label), {lv: t[lv] for lv in C.LEVELS}), np.ones((1, len(label))))
              for df, t in zip(dfs, thrs)]
        r = out["groups"][g]["levels"]["argmax"]["all"]
        assert r["delay_median_s"]["value"] == pytest.approx(np.nanmean([m["delay_median_s"][0] for m in ms]), abs=1e-9)
        assert r["delay_p95_s"]["value"] == pytest.approx(np.nanmean([m["delay_p95_s"][0] for m in ms]), abs=1e-9)
        assert r["found"]["value"] == pytest.approx(np.nanmean([m["episodes_detected_any"][0] for m in ms]), abs=1e-12)
        kinds = [k for k in out["groups"][g]["levels"]["0.01"] if k != "all"]
        assert sum(out["groups"][g]["levels"]["0.01"][k]["episodes"] for k in kinds) == r["episodes"]


def test_p09_ensembles_and_matched_on_dev(random_dev):
    import d2p_09_delay as M
    out = M.series(random_dev, np.random.default_rng(10), NB)
    assert set(out["groups"]["ens_Sr"]["levels"]) == {"argmax", "0.01", "0.001", "matched"}
    assert set(out["groups"]["rule_s"]["levels"]) == {"argmax", "0.01", "0.001"}
    assert out["groups"]["ens_Sr"]["seeds"] == 1 and out["groups"]["dtcatgard_Sr"]["seeds"] == 10


@pytest.mark.parametrize("name", ["d2p_08_guard", "d2p_09_delay"])
def test_report_on_the_result_of_the_main_mode(name, fresh_dev, flash_dev, random_dev, tmp_path, monkeypatch):
    """Failure of 13.11.2026 at the tag d2posthoc1: in the main mode d2p_episodes.main_flow puts the self-check result
    (Check.result(): check, compared, failed, rows) into the result under "selfcheck" before report(), and report() of
    [П] 8 and 9 took every top-level key for a series (KeyError 'runs' / 'groups'); --dev has no self-check and passed.
    Here main_flow runs in the main mode on series() of the four series on the dev stand-ins (d2u in dev is the d2dev of
    fresh), with the tag check, the self-check and the computation stubbed: nothing fresh is read, no main count runs.
    One cell of each script also takes the empty branch of the bootstrap (value, lo, hi None)."""
    M = importlib.import_module(name)
    srcs = {"fresh": fresh_dev, "d2u": fresh_dev, "flash": flash_dev, "random": random_dev}
    gen = np.random.default_rng(M.ITEM)
    out = {st: M.series(srcs[st], gen, NB) for st in M.SERIES}
    empty = dict(value=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None, runs=0, windows=0)
    if M.ITEM == 8:
        out["fresh"]["groups"]["rule_s"]["fpr"]["1"]["slow"]["60.0"]["pooled"] = empty
        out["random"]["rules"]["rule_s_val"]["inside_60s"]["slow"] = empty
    else:
        out["fresh"]["groups"]["rule_s"]["levels"]["0.01"]["all"]["delay_median_s"] = dict(value=None, lo=None, hi=None)
    series_md = M.report(out, "main")                  # the series alone, the form of --dev
    monkeypatch.setattr(C, "require_tag", lambda dev: None)
    ok = C.Check("stub of the self-check")
    ok.close("x", 1.0, 1.0)
    a = argparse.Namespace(selfcheck=False, dev=False, boot=C.N_BOOT, out_dir=str(tmp_path))
    assert P.main_flow(M.ITEM, a, ok.result, lambda mode, n_boot: out, M.report) == 0
    d = tmp_path / C.item_tag(M.ITEM)
    js = json.loads((d / "summary.json").read_text())
    md = (d / "summary.md").read_text()
    assert js["meta"]["mode"] == "main" and js["selfcheck"]["failed"] == 0 and set(M.SERIES) <= set(js)
    assert md.startswith(series_md) and "## Сверка: stub of the self-check" in md and "## `selfcheck`" not in md
    assert all(f"## `{st}`" in md for st in M.SERIES) and "—" in series_md


def test_p07_on_dev(fresh_dev):
    import d2p_07_d2s as M
    models = ["dtcatgard_S", "lowo_S"]
    loaded = P.align({g: fresh_dev.group(g) for g in models + ["rule_s"]}, True)
    df0 = loaded["dtcatgard_S"][0][0]
    runs = C.runs_of(df0)
    names = [C.run_name_map(fresh_dev.ds_dir)[int(r)] for r in runs]
    pair = tuple(sorted(names)[:2])
    a = M.part_a(loaded, models, df0, runs, np.random.default_rng(7), NB)
    b = M.part_b(loaded, models, ["rule_s"], df0, runs, names, pair, np.random.default_rng(7), NB)
    for g in models:
        for name, r in a[g].items():
            assert 0.0 <= r["auc"]["value"] <= 1.0 and r["pauc_fpr0.1"]["value"] <= r["auc"]["value"] + 1e-12
    # the main pair: thresholds of seed 0 by hand, TPR of one kind on the other runs
    dfs, _ = loaded["dtcatgard_S"]
    s = 1.0 - dfs[0]["p_0"].to_numpy()
    run_pos = np.searchsorted(runs, df0["run"].to_numpy())
    nrm = C.normal_mask(df0)
    pa, pb = sorted(names)[:2]
    ia, ib = names.index(pa), names.index(pb)
    thr = float(np.quantile(s[nrm & np.isin(run_pos, [ia, ib])], 0.99))
    assert b["models"]["dtcatgard_S"]["levels"]["1"]["main"]["thresholds"]["ab"][0] == pytest.approx(thr, abs=0)
    assert len(b["pairs"]) == len(runs) * (len(runs) - 1) // 2
    ds = b["models"]["dtcatgard_S"]["levels"]["1"]["pairs"]["fpr_pooled"]
    assert ds["min"] <= ds["median"] <= ds["max"] and ds["pairs"] == len(b["pairs"])


def test_p01b_thresholds_on_dev():
    import d2p_01b_rules as M
    chk = C.Check("dev thresholds")
    M.check_thresholds(chk)            # the frozen thresholds of rule_refl and rule_s_val reproduced on development data
    assert chk.failed == 0 and chk.rows
    vt = M.val_thresholds("d2dev")
    n = vt["val_normal_windows"]
    for rule, d in vt["rules"].items():
        assert d["fpr1"]["val_fpr"] <= 0.01 + 1.0 / n and d["fpr01"]["val_fpr"] <= 0.001 + 1.0 / n
    vr = M.val_thresholds("d2rdevu")
    for rule in ("n2", "n3", "n8"):
        assert "matched" in vr["rules"][rule] and vr["rules"][rule]["matched"]["val_flash_alarms"] <= 0.10 + 1e-12
    assert "matched" not in vr["rules"]["n4_and_n8"]


def test_p01b_series_on_dev():
    import d2p_01b_rules as M
    vr = M.val_thresholds("d2rdevu")
    out = M.series("random", vr, np.random.default_rng(1), NB, dev=True)
    assert out["shapes"] == ["flash_crowd", "flash_sessions"] and out["crowd_windows"]["all"] > 0
    r = out["rules"]["n2"]["fpr1"]
    assert 0.0 <= r["fpr_all"]["pooled"]["value"] <= 1.0 and "all" in r["crowds"]
    assert set(out["rules"]["n2"]) == {"fpr1", "fpr01", "matched"} and set(out["rules"]["n4_and_n8"]) == {"fpr1", "fpr01"}
