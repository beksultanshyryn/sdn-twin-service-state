"""Post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md): the shared module scripts/d2p_common.py on
synthetic predictions and on the validation predictions of the development data (no fresh series is read)."""
import json
import os
import shutil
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

DEV_R = os.path.join(REPO, "data", "d2rdevu_fig3_1")
HAVE_DEV = os.path.exists(os.path.join(DEV_R, "ticks.npz"))


# ----------------------------------------------------------------------------------------------- synthetic frames
def synth(n_seeds=3, n_runs=6, per_run=400, seed=1, kinds=("DDoS:slow_http", "DDoS:http_flood")):
    """Frames of n_seeds models on the same windows: per run a normal stretch, then one episode of a kind."""
    g = np.random.default_rng(seed)
    rows = []
    wid = 0
    for r in range(n_runs):
        for t in range(per_run):
            attack = t >= per_run * 3 // 4
            k = kinds[r % len(kinds)] if attack else "Normal"
            rows.append((wid, r, t, 1 if attack else 0, C.VARIANTS.index(k)))
            wid += 1
    base = pd.DataFrame(rows, columns=["id", "run", "tick", "y_true", "variant"])
    out = []
    for s in range(n_seeds):
        df = base.copy()
        p_att = np.where(df["y_true"] == 1, g.beta(5, 2, len(df)), g.beta(1, 8, len(df)))
        df["p_0"] = 1 - p_att
        for c in range(1, 5):
            df[f"p_{c}"] = p_att / 4
        df["y_pred"] = np.where(p_att > 0.5, 1, 0)
        out.append(df)
    thr = [dict(C.val_thresholds(d)) for d in out]
    return out, thr


def test_rng_and_item_names():
    a = C.rng(2).integers(0, 1 << 30, 5)
    b = np.random.default_rng(20261113 + 200).integers(0, 1 << 30, 5)
    assert np.array_equal(a, b)
    assert np.array_equal(C.rng("16a").integers(0, 1 << 30, 3), np.random.default_rng(20261113 + 1600).integers(0, 1 << 30, 3))
    assert C.item_tag(2) == "p02" and C.item_tag("16a") == "p16a" and C.item_tag("01b") == "p01b"
    assert C.item_number("04t") == 4


def test_verify_predictions_rejects(tmp_path, monkeypatch):
    f = tmp_path / "x.npz"
    f.write_bytes(b"abc")
    with pytest.raises(C.InputMismatch):          # no line in the manifest
        C.verify_predictions([f])
    monkeypatch.setattr(C, "_pred_manifest", lambda: {C.rel(f): "0" * 64})
    with pytest.raises(C.InputMismatch):          # sha256 differs
        C.verify_predictions([f])
    monkeypatch.setattr(C, "_pred_manifest", lambda: {C.rel(f): C.sha256(f)})
    assert C.verify_predictions([f]) == {C.rel(f): C.sha256(f)}


def test_manifest_of_predictions_is_the_declared_one():
    assert C.sha256(C.PRED_MANIFEST) == C.PRED_MANIFEST_SHA256
    man = C._pred_manifest()
    assert len(man) == 341
    assert any(p.startswith("results/article_d2/unseen/predictions/d2s/") for p in man)


def test_run_matrix_and_blocks_match_manual():
    dfs, thr = synth()
    runs = C.runs_of(dfs[0])
    M = C.run_matrix(dfs, thr, ["DDoS:slow_http"], 0.01, runs)
    for s, (df, t) in enumerate(zip(dfs, thr)):
        for k, r in enumerate(runs):
            sel = (df["run"] == r) & (df["variant"] == C.VARIANTS.index("DDoS:slow_http")) & (df["y_true"] != 0)
            want = np.nan if not sel.any() else float(((1 - df.loc[sel, "p_0"]) > t[0.01]).mean())
            assert (np.isnan(M[s, k]) and np.isnan(want)) or abs(M[s, k] - want) < 1e-12
    kb = C.kind_block(dfs, thr, ["DDoS:slow_http"], runs, 0.01, np.random.default_rng(0), 200)
    ok = ~np.isnan(M[0])
    assert abs(kb["value"] - M[:, ok].mean()) < 1e-12 and len(kb["seeds"]) == 3
    normal = C.normal_mask(dfs[0])
    sb = C.share_block(dfs, thr, normal, runs, 0.01, np.random.default_rng(0), 200)
    pooled = np.mean([((1 - d["p_0"].to_numpy()[normal]) > t[0.01]).mean() for d, t in zip(dfs, thr)])
    assert abs(sb["pooled"]["value"] - pooled) < 1e-12
    Mn = C.mask_matrix(dfs, thr, normal, runs, 0.01)
    assert abs(sb["per_run"]["value"] - Mn.mean()) < 1e-12
    assert sb["windows"] == int(normal.sum())


def test_bootstrap_wrappers_follow_d2_eval():
    dfs, thr = synth(n_runs=8)
    runs = C.runs_of(dfs[0])
    M = C.run_matrix(dfs, thr, ["DDoS:http_flood"], 0.01, runs)
    a = C.single_full(M, np.random.default_rng(5), 500)
    b = C.E.single(M, np.random.default_rng(5), 500)
    assert a["value"] == b["value"] and a["lo"] == b["lo"] and a["hi"] == b["hi"] and a["runs"] == b["runs"]
    assert C.boot_two_level(M, np.random.default_rng(5), n_boot=500)["lo"] == b["lo"]
    A = C.run_matrix(dfs, thr, ["DDoS:http_flood"], 0.001, runs)
    d1 = C.boot_two_level(M, np.random.default_rng(9), A, 500)
    pt, reps, n = C.E.compare(M, A, np.random.default_rng(9), 500)
    assert d1["delta"] == pt and d1["lo"] == float(np.nanpercentile(reps, 2.5)) and d1["runs"] == n
    assert d1["lower_one_sided_95"] == float(np.nanpercentile(reps, 5))
    again = C.boot_two_level(M, np.random.default_rng(9), A, 500)
    assert again == d1                                            # deterministic for one seed
    other = C.boot_two_level(M, np.random.default_rng(10), A, 500)
    assert other["lo"] != d1["lo"] or other["hi"] != d1["hi"]
    r = C.boot_runs(M[:1], np.random.default_rng(3), n_boot=300)
    assert abs(r["value"] - np.nanmean(M[0])) < 1e-12


def test_bootstrap_constant_and_parts():
    M = np.full((3, 10), 0.4)
    r = C.single_full(M, np.random.default_rng(0), 100)
    assert r["lo"] == pytest.approx(0.4) and r["hi"] == pytest.approx(0.4)
    M2 = np.concatenate([np.full((3, 6), 0.2), np.full((3, 4), 0.7)], axis=1)
    p = C.boot_two_parts(M2, np.arange(6), np.arange(6, 10), np.random.default_rng(0), 200)
    assert p["delta"] == pytest.approx(0.5) and p["lo"] == pytest.approx(0.5) and p["hi"] == pytest.approx(0.5)
    assert p["runs_a"] == 6 and p["runs_b"] == 4
    num = np.array([[1, 2, 3, 4.0], [2, 2, 2, 2.0]])
    den = np.array([10, 10, 10, 10.0])
    pp = C.boot_two_parts_pooled(num, den, np.array([0, 1]), np.array([2, 3]), np.random.default_rng(0), 200)
    assert pp["a"] == pytest.approx(np.mean([3 / 20, 4 / 20])) and pp["b"] == pytest.approx(np.mean([7 / 20, 4 / 20]))
    q = C.boot_pooled(num, den, np.random.default_rng(1), 300)
    assert q["value"] == pytest.approx(np.mean([10 / 40, 8 / 40])) and q["runs"] == 4 and q["windows"] == 40
    q2 = C.boot_pooled(num, den, np.random.default_rng(1), 300)
    assert q2 == q
    z = C.boot_pooled(np.zeros((2, 3)), np.zeros(3), np.random.default_rng(1), 10)
    assert z["value"] is None


def test_pooled_diff_and_nan_runs():
    num_a = np.array([[1.0, 0, 5]])
    num_b = np.array([[0.0, 0, 1]])
    den = np.array([10.0, 0, 10])
    d = C.boot_pooled_diff(num_a, den, num_b, np.random.default_rng(0), 100)
    assert d["delta"] == pytest.approx(6 / 20 - 1 / 20) and d["runs"] == 2


@pytest.mark.skipif(not HAVE_DEV, reason="development data set d2rdevu not present")
def test_thresholds_matched_and_ensemble_on_dev():
    g = "dtcatgard_Sr"
    vals = C.sorted_frames(C.load_val("random", g))
    for v in vals[:3]:
        t = C.seed_thresholds(v, g)
        base = C.val_thresholds(v)
        assert t[0.01] == base[0.01] and t[0.001] == base[0.001]
        fm = C.val_flash_mask(v, g)
        s = 1 - v["p_0"].to_numpy()
        assert t["matched"] == C.RC.matched_threshold(s[fm], 0.10)
        assert (s[fm] > t["matched"]).mean() <= 0.10 + 1e-12
        normal = C.normal_mask(v)
        assert (s[normal] > t[0.01]).mean() <= 0.0101
    e, te = C.RE.ensemble(vals, vals, C.absp("data") / C.RC.DATASET)
    for c in range(5):
        assert np.allclose(e[f"p_{c}"].to_numpy(), np.mean([v[f"p_{c}"].to_numpy() for v in vals], axis=0))
    assert np.array_equal(e["y_pred"].to_numpy(), np.argmax(e[[f"p_{c}" for c in range(5)]].to_numpy(), axis=1))
    ve = C.ensemble_val(vals)
    t2 = C.seed_thresholds(ve, g)
    assert t2[0.01] == te[0.01] and t2[0.001] == te[0.001] and t2["matched"] == te["matched"]


@pytest.mark.skipif(not HAVE_DEV, reason="development data set d2rdevu not present")
def test_masks_on_dev():
    v = C.sorted_frames(C.load_val("random", "dtcatgard_Sr"))[0]
    fm = C.flash_masks(v, "random", ds_dir=DEV_R)
    assert set(fm) == {"flash_crowd", "flash_half", "flash_sessions", "all"}
    assert fm["all"].any() and not (fm["all"] & ~C.normal_mask(v)).any()     # crowd windows are labelled normal
    out = C.outside_flash_mask(v, "random", ds_dir=DEV_R)
    assert not (out & fm["all"]).any() and np.array_equal(out | fm["all"], C.normal_mask(v) | fm["all"])
    te = C.window_end_time(v, DEV_R)
    idx, crowds = C.crowd_index(v, DEV_R)
    assert np.array_equal(idx >= 0, fm["all"])
    for k in np.unique(idx[idx >= 0])[:20]:
        c = crowds[k]
        w = idx == k
        assert (te[w] >= c["start"]).all() and (te[w] < c["end"]).all() and (v["run"].to_numpy()[w] == c["run"]).all()
    eidx, eps = C.episode_index(v, DEV_R)
    att = v["y_true"].to_numpy() != C.NORMAL
    assert (eidx[att] >= 0).mean() > 0.95                     # attack windows lie in episodes of the scenario logs
    kinds = v["variant"].to_numpy()
    agree = np.mean([C.VARIANTS[kinds[i]] == eps[eidx[i]]["kind"] for i in np.flatnonzero(att & (eidx >= 0))[::50]])
    assert agree > 0.95
    names = C.run_name_map(DEV_R)
    assert len(names) == 60 and names[0] == "r1401" and names[59] == "r2124"
    part = C.part_mask(v, DEV_R, ["r2102", "r2103"])
    assert part.any() and set(np.unique(v["run"].to_numpy()[part])) == set(C.runs_of_names(DEV_R, ["r2102", "r2103"]))
    assert C.name_range("r2201", "r2203") == ["r2201", "r2202", "r2203"]


@pytest.mark.skipif(not os.path.exists(os.path.join(REPO, "data", "d2rfresh_fig3_1", "ticks.npz")),
                    reason="data set d2rfresh not present")
def test_fresh_parts_by_name_only():
    """The boundaries of [P] 19 resolve to 67 + 29 and 7 + 17 runs of the data sets (meta run_dirs only)."""
    for study, (a, b, na, nb) in {"random": ("r2201", "r2267", 67, 29), "flash": ("r2001", "r2007", 7, 17)}.items():
        names = set(C.run_name_map(C.dataset_dir(study)).values())
        first = set(C.name_range(a, b))
        assert len(first & names) == na and len(names - first) == nb


def test_require_tag_and_summary(tmp_path):
    C.require_tag(True)
    assert C.tags_at_head() == C.code_state()["tags_at_head"]
    if C.code_tag_at_head() is None:
        with pytest.raises(SystemExit):
            C.require_tag(False)
    item = "99test"
    try:
        p = C.write_summary(item, dict(x=np.float64(0.5), y=[np.int64(2)], z=float("nan")), md="# test\n", name="t",
                            mode="dev")
        d = json.loads(p.read_text())
        assert d["x"] == 0.5 and d["y"] == [2] and d["z"] is None
        assert d["meta"]["item"] == "p99test" and d["meta"]["rng_seed"] == 20261113 + 9900 and "commit" in d["meta"]["code"]
        assert (p.parent / "t.md").read_text().startswith("# test")
    finally:
        shutil.rmtree(C.POSTHOC / "p99test", ignore_errors=True)


def test_require_tag_takes_the_tags_of_the_list(tmp_path, monkeypatch):
    """Report fix of [П] 8 and 9 after the tag (13.11.2026): the main mode runs at d2posthoc1 or d2posthoc1b with a clean
    tree, and meta.code_tag names the tag on HEAD (code_state stubbed: no git state is read, no script runs)."""
    assert C.CODE_TAG == "d2posthoc1" and C.CODE_TAGS == ("d2posthoc1", "d2posthoc1b")

    def state(tags, dirty=()):
        return lambda: dict(commit="0" * 40, describe="t", tags_at_head=list(tags), dirty=list(dirty))
    for tags, want in ((["d2posthoc1"], "d2posthoc1"), (["d2posthoc1b", "v1"], "d2posthoc1b"),
                       (["d2posthoc1", "d2posthoc1b"], "d2posthoc1b"), ([], None), (["d2posthoc1c", "d2posthoc"], None)):
        assert C.code_tag_at_head(tags) == want
        monkeypatch.setattr(C, "code_state", state(tags))
        if want is None:
            with pytest.raises(SystemExit, match="d2posthoc1, d2posthoc1b"):
                C.require_tag(False)
            continue
        C.require_tag(False)
        monkeypatch.setattr(C, "code_state", state(tags, [" M scripts/d2p_08_guard.py"]))
        with pytest.raises(SystemExit, match="differ from the tagged code"):
            C.require_tag(False)
    monkeypatch.setattr(C, "POSTHOC", tmp_path)
    for tags, want in ((["d2posthoc1b"], "d2posthoc1b"), (["d2posthoc1"], "d2posthoc1"), (["d2posthoc1c"], None)):
        monkeypatch.setattr(C, "code_state", state(tags))
        p = C.write_summary("99test", dict(x=1), md="# t\n", name="t", mode="main")
        assert json.loads(p.read_text())["meta"]["code_tag"] == want


def test_check_helper():
    chk = C.Check("t")
    assert chk.close("a", 1.0, 1.0 + 1e-13, 1e-12) and not chk.close("b", 1.0, 1.1)
    assert chk.close("c", None, None) and not chk.close("d", None, 1.0)
    assert chk.failed == 2
    with pytest.raises(C.InputMismatch):
        chk.raise_if_failed()


# ----------------------------------------------------------------------------------------------- code review 13.11
def test_require_boot_and_n_boot_in_meta(tmp_path, monkeypatch):
    """Finding 4: the main mode takes only 10 000 replicates; meta.n_boot is the number actually used."""
    C.require_boot(True, 300)
    C.require_boot(False, C.N_BOOT)
    with pytest.raises(SystemExit):
        C.require_boot(False, 300)
    monkeypatch.setattr(C, "POSTHOC", tmp_path)
    p = C.write_summary("99test", dict(x=1), md="# t\n", name="t", mode="dev", n_boot=300)
    assert json.loads(p.read_text())["meta"]["n_boot"] == 300
    p = C.write_summary("99test", dict(x=1), md="# t\n", name="u", mode="selfcheck")
    assert json.loads(p.read_text())["meta"]["n_boot"] == C.N_BOOT


SCRIPTS_TAG_BOOT = ["d2p_02_matched.py", "d2p_03_kind_diffs.py", "d2p_04_curves.py", "d2p_13_saturation.py",
                    "d2p_15_tables.py", "d2p_16a_main_on_random.py", "d2p_19_parts.py", "d2p_04t_time_features.py",
                    "d2p_11_agent_cost.py", "d2p_17_feature_auc.py", "d2p_18_s_distributions.py"]


@pytest.mark.parametrize("script", SCRIPTS_TAG_BOOT)
def test_main_mode_checks_the_replicates_right_after_the_tag(script):
    """Finding 4, by the source (no script is run): in main() the tag check is followed at once by the check of --boot.
    The scripts of part B check it in d2p_episodes.main_flow, [П] 10 its own numbers."""
    import ast
    tree = ast.parse(open(os.path.join(REPO, "scripts", script), encoding="utf-8").read())
    body = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main").body
    at = [i for i, s in enumerate(body) if ast.unparse(s) == "C.require_tag(a.dev)"]
    assert len(at) == 1 and ast.unparse(body[at[0] + 1]) == "C.require_boot(a.dev, a.boot)"


def test_drop_summary(tmp_path):
    """Finding 7: the selfcheck files of an earlier run are removed before a new check."""
    d = tmp_path / "p99test"
    d.mkdir()
    (d / "selfcheck.json").write_text("{}")
    (d / "selfcheck.md").write_text("x")
    (d / "summary.json").write_text("{}")
    C.drop_summary("99test", root=tmp_path)
    assert not (d / "selfcheck.json").exists() and not (d / "selfcheck.md").exists() and (d / "summary.json").exists()
    C.drop_summary("99test", root=tmp_path)                       # nothing left: no error


def test_dirty_check_covers_code_configs_and_references(tmp_path, monkeypatch):
    """Finding 5: on a throwaway repository, the check of the main mode sees changes of the code, the configurations,
    stand/scripts and the tracked references, and new files of the code; not the outputs of the post hoc items, new
    results or other parts of the tree."""
    import subprocess

    def g(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                       capture_output=True)
    files = ["scripts/a.py", "src/m.py", "configs/c.yaml", "stand/scripts/e.py", "stand/mininet/x.py",
             "results/article_d2/fresh/summary.json", "results/article_d2/posthoc/p02/selfcheck.json",
             "results/d2pilot/summary.json", "d2pilot/check/a1.json", "docs/n.md"]
    for f in files:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("x")
    g("init", "-q")
    g("add", "-A")
    g("commit", "-q", "-m", "t")
    monkeypatch.setattr(C, "ROOT", tmp_path)
    assert C.dirty_files() == []
    must = ["configs/c.yaml", "stand/scripts/e.py", "results/article_d2/fresh/summary.json", "d2pilot/check/a1.json",
            "src/m.py"]
    for f in must:
        (tmp_path / f).write_text("y")
    (tmp_path / "scripts" / "new.py").write_text("z")
    for f in ("results/article_d2/posthoc/p02/selfcheck.json", "results/article_d2/posthoc/p02/summary.json",
              "results/article_d2/new.json", "stand/mininet/x.py", "docs/n.md"):
        (tmp_path / f).write_text("y")
    assert sorted(x[3:] for x in C.dirty_files()) == sorted(must + ["scripts/new.py"])


@pytest.mark.skipif(not os.path.exists(os.path.join(REPO, "data", "d2fdevu_fig3_1", "ticks.npz")),
                    reason="development data not present")
def test_flash_masks_record_the_scenario_logs():
    """Finding 6: the crowd masks record the sha256 of the scenario logs of the runs they read (development data:
    d2fdevu, whose logs have no list in a freeze manifest)."""
    ds = C.absp("data/d2fdevu_fig3_1")
    m = C.run_dir_map(ds)
    runs = [r for r, d in m.items() if d.parent.name == "d2fdev"][:2]
    df = pd.DataFrame(dict(run=[runs[0], runs[0], runs[1]], tick=[0, 9000, 5], y_true=[0, 0, 0]))
    want = {C.rel(m[r] / "scenario.jsonl") for r in runs}
    saved = dict(C.INPUTS)
    try:
        C.INPUTS.clear()
        C.flash_masks(df, "flash", ("flash_crowd", "flash_half"), ds_dir=ds)
        assert set(C.INPUTS) == want
        C.INPUTS.clear()
        C.outside_flash_mask(df, "flash", ds_dir=ds)
        assert set(C.INPUTS) == want
    finally:
        C.INPUTS.clear()
        C.INPUTS.update(saved)


def test_check_s1_s5_compares_every_saved_number():
    """Finding 9: p_holm, margin and both decisions are compared too (published numbers of the main opening only)."""
    pub = C.published("fresh")
    rep = {g: dict(pub["S1"][g]) for g in ("slow_http", "http_flood")}
    rep["S5"] = dict(pub["S5"])
    chk = C.Check("t")
    C.check_s1_s5(chk, rep)
    assert chk.failed == 0
    assert {"S1 slow_http p_holm", "S1 http_flood confirmed", "S5 margin", "S5 confirmed"} <= {r["what"] for r in chk.rows}
    rep["slow_http"]["p"] = 0.2
    chk = C.Check("t")
    C.check_s1_s5(chk, rep)
    assert {r["what"] for r in chk.rows if not r["ok"]} == {"S1 slow_http p", "S1 slow_http p_holm",
                                                            "S1 slow_http confirmed"}
