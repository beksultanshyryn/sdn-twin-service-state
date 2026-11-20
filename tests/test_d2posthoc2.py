"""Article D2, post hoc analysis, wave 2 (docs/article_d2/protocol_posthoc.md of the main repository, sections 5 and 6):
the code of the training queue, the changes of src/ (split option exclude_flash_train, the boosting's low-memory fit,
application in parts, a substituted scaler, the data cache, the generalised check of dropped features), the copies of
data sets for [П] 1 (д) and [П] 14, the freeze checks and the evaluation on development stand-ins.

Development data only (d2dev, d2rdevu, d2fdevu and the frozen models' validation predictions of ~/DT-CATGARD-d2, read
only); no fresh series is read or applied to; no GPU (CUDA_VISIBLE_DEVICES is empty in every subprocess)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
SRC, SCRIPTS = REPO / "src", REPO / "scripts"
D2 = Path(os.environ.get("D2P_TEST_DATA_ROOT", str(Path.home() / "DT-CATGARD-d2")))
PY = sys.executable
needs_d2 = pytest.mark.skipif(not (D2 / "data" / "d2dev_fig3_1" / "ticks.npz").exists(),
                              reason="development data of article D2 not available")
# files of the main repository that scripts/d2p_train.py reads (hgb_conf, ae_conf); runs/ is outside git
MAIN = Path(os.environ.get("D2P_MAIN", str(Path.home() / "DT-CATGARD")))
needs_main = pytest.mark.skipif(
    not ((MAIN / "results/article/search/hgb_full.json").exists()
         and (MAIN / "runs/article/stand_v2_fig3_1/ae_twin/seed_00/record.json").exists()),
    reason="configurations of the article baselines in the main repository not available")
TINY_N = 3000


def run_py(code, root=None, service=False, extra=None, timeout=3600):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(root or D2))
    if service:
        env["DTCG_SERVICE"] = "1"
    env.update(extra or {})
    r = subprocess.run([PY, "-c", code], env=env, capture_output=True, text=True, timeout=timeout)
    assert r.returncode == 0, r.stdout[-4000:] + "\n" + r.stderr[-6000:]
    return r.stdout


def _insert_paths():
    for p in (str(SRC), str(SCRIPTS)):
        if p not in sys.path:
            sys.path.insert(0, p)


def tiny_subset(src_dir: Path, out_dir: Path, runs, n: int) -> None:
    """A development data set cut to the first n ticks of the named runs (run ids renumbered, meta run_dirs kept)."""
    z = np.load(src_dir / "ticks.npz")
    meta = json.loads((src_dir / "meta.json").read_text())
    names = [Path(d).name for d in meta["run_dirs"]]
    ids = list(dict.fromkeys(z["run_id"].tolist()))
    parts = [np.flatnonzero(z["run_id"] == ids[names.index(r)])[:n] for r in runs]
    rows = np.concatenate(parts)
    T = len(z["run_id"])
    arr = {k: (z[k][rows] if z[k].ndim and z[k].shape[0] == T else z[k]) for k in z.files}
    arr["run_id"] = np.concatenate([np.full(len(p), i, np.int32) for i, p in enumerate(parts)])
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_dir / "ticks.npz", **arr)
    meta2 = dict(meta, run_dirs=[meta["run_dirs"][names.index(r)] for r in runs], n_ticks=int(len(rows)))
    (out_dir / "meta.json").write_text(json.dumps(meta2))


@pytest.fixture(scope="module")
def tiny_root(tmp_path_factory):
    if not (D2 / "data" / "d2dev_fig3_1" / "ticks.npz").exists():
        pytest.skip("development data of article D2 not available")
    root = tmp_path_factory.mktemp("d2p2root")
    tiny_subset(D2 / "data" / "d2dev_fig3_1", root / "data" / "d2dev_fig3_1", ["r1401", "r1402", "r1410"], TINY_N)
    tiny_subset(D2 / "data" / "d2rdevu_fig3_1", root / "data" / "d2rdevu_fig3_1", ["r2105", "r2104", "r2102"], TINY_N)
    return root


TEST_SETS = {"d2dev_fig3_1": ["train.epochs=1", "train.device=cpu", "data.split.val_runs=[r1410]"],
             "d2rdevu_fig3_1": ["train.epochs=1", "train.device=cpu", "data.split.val_runs=[r2102]"]}
DRIVER = r"""
import json, os, subprocess, sys
import d2p_train as T
js = {j["name"]: j for j in T.jobs(test_sets=json.loads(sys.argv[1]))}
T.check_targets(list(js.values()))
for name in sys.argv[2:]:
    j = js[name]
    env = T.job_env(j, 0)
    env["CUDA_VISIBLE_DEVICES"] = ""
    r = subprocess.run([sys.executable, *j["argv"]], cwd=T.ROOT, env=env, capture_output=True, text=True)
    ok = r.returncode == 0 and (T.ROOT / j["done"]).exists()
    print(json.dumps(dict(name=name, ok=ok, dir=j.get("dir"))))
    if not ok:
        sys.stderr.write(r.stdout[-3000:] + r.stderr[-6000:])
        sys.exit(1)
"""
TINY_JOBS = ["onlyS_d2dev_s00", "nograph_S_d2dev_s00", "nosessions_noS_d2rdevu_s00", "hgb_full_S_s00", "hgb_full_noS_s00",
             "ae_full_S_s00"]


@pytest.fixture(scope="module")
def tiny_trained(tiny_root):
    """The real job commands of the queue for a few jobs, on the tiny data sets, on the CPU (1 epoch)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(tiny_root), D2P_PYTHON=PY)
    out = subprocess.run([PY, "-c", DRIVER, json.dumps(TEST_SETS), *TINY_JOBS], capture_output=True, text=True,
                         timeout=5400, env=env)
    assert out.returncode == 0, out.stdout[-3000:] + out.stderr[-8000:]
    return tiny_root


# ---------------------------------------------------------------------------------------------------- fast checks
def test_feature_lists_match_schema():
    code = """
import json, d2p_w2common as W
from dt_catgard import schema as s
from dt_catgard.data.stand import _SERVICE_SOURCE
print(json.dumps(dict(node=list(s.NODE_FEATURE_NAMES), edge=list(s.EDGE_FEATURE_NAMES), svc=list(s.SERVICE_FEATURE_NAMES),
                      src={k: v[0] for k, v in _SERVICE_SOURCE.items()}, base=list(W.BASE_NODE), wedge=list(W.EDGE),
                      wsvc=list(W.SERVICE), only=W.ONLY_S, dserver=W.DROP_SERVER, dagent=W.DROP_AGENT, time=W.TIME)))
"""
    off = json.loads(run_py(code).strip().splitlines()[-1])
    on = json.loads(run_py(code, service=True).strip().splitlines()[-1])
    assert off["node"] == off["base"] and off["edge"] == off["wedge"] and off["svc"] == off["wsvc"]
    assert on["node"] == off["base"] + off["svc"]
    assert len(off["only"].split(",")) == 25 and all(x.split(":")[1] in off["base"] + off["edge"] for x in off["only"].split(","))
    server = {k for k, v in off["src"].items() if v == "server"}
    agent = {k for k, v in off["src"].items() if v == "agent"}
    assert {x.split(":")[1] for x in off["dserver"].split(",")} == server and len(server) == 5
    assert {x.split(":")[1] for x in off["dagent"].split(",")} == agent and len(agent) == 9
    _insert_paths()
    import d2r_common
    assert off["time"] == d2r_common.DROP


def test_split_tag_digest_backward_compatible(tmp_path):
    _insert_paths()
    import hashlib
    from dt_catgard.data.windows import Split, _exclude
    tr, va = np.arange(30, 90), np.arange(120, 150)
    sp = Split(tr, va, va.copy(), 20, 3)
    h = hashlib.sha256()
    for a in (tr, va, va):
        h.update(np.asarray(a, dtype=np.int64).tobytes())
    h.update(b"20,3")
    assert sp.digest() == h.hexdigest()                  # the earlier formula, without a tag
    sp.save(str(tmp_path / "a.npz"))
    assert "tag" not in np.load(tmp_path / "a.npz").files and Split.load(str(tmp_path / "a.npz")).digest() == sp.digest()
    tagged = Split(tr, va, va.copy(), 20, 3, "exclude_flash_train=flash_sessions")
    assert tagged.digest() != sp.digest()
    tagged.save(str(tmp_path / "b.npz"))
    assert Split.load(str(tmp_path / "b.npz")).digest() == tagged.digest()
    bad = np.zeros(200, bool)
    bad[70] = True
    out, dropped = _exclude(tagged, bad)
    assert out.tag == tagged.tag and dropped["train"] > 0 and dropped["val"] == 0


def _write_scenario(path: Path, t0: float, events):
    path.mkdir(parents=True, exist_ok=True)
    with open(path / "scenario.jsonl", "w") as fh:
        fh.write(json.dumps(dict(event="run_start", t=t0)) + "\n")
        for e in events:
            fh.write(json.dumps(e) + "\n")


def test_flash_ticks_and_exclude_train_synthetic(tmp_path):
    _insert_paths()
    from dt_catgard.data.store import TickDataset
    from dt_catgard.data.windows import exclude_train_ticks, flash_ticks, val_run_split
    n = 400
    t0 = 1000.0
    _write_scenario(tmp_path / "r1", t0, [dict(event="flash_start", t=t0 + 10.0, params=dict(kind="flash_sessions")),
                                          dict(event="flash_end", t=t0 + 15.0),
                                          dict(event="flash_start", t=t0 + 20.0, params=dict(kind="flash_crowd")),
                                          dict(event="flash_end", t=t0 + 25.0)])
    _write_scenario(tmp_path / "r2", t0, [])
    T, N, E = 2 * n, 10, 3
    ds = TickDataset(node_x=np.zeros((T, N, 16), np.float32), node_mask=np.ones((T, N, 16), bool),
                     edge_x=np.zeros((T, E, 9), np.float32), edge_mask=np.ones((T, E, 9), bool),
                     freshness=np.ones(T, np.float32), labels=np.zeros(T, np.int64),
                     run_id=np.repeat([0, 1], n).astype(np.int32), tick=np.tile(np.arange(n), 2).astype(np.int32),
                     edge_index=np.zeros((2, E), np.int64), meta=dict(run_dirs=[str(tmp_path / "r1"), str(tmp_path / "r2")]))
    bad, found = flash_ticks(ds, ["flash_sessions"])
    te = (ds.tick + 1.0) * 0.1
    want = (ds.run_id == 0) & (te >= 10.0 - 1e-9) & (te < 15.0 - 1e-9)
    assert found == {"flash_sessions": 1} and np.array_equal(bad, want) and bad.sum() == 50
    sp = val_run_split(ds, 20, 3, ["r2"])
    out, dropped = exclude_train_ticks(sp, bad, "exclude_flash_train=flash_sessions")
    assert np.array_equal(out.val, sp.val) and np.array_equal(out.test, sp.test)
    touch = np.array([bad[max(e - 19, 0):e + 4].any() for e in sp.train])
    assert dropped == int(touch.sum()) and np.array_equal(out.train, sp.train[~touch])
    first_bad, last_bad = np.flatnonzero(bad)[[0, -1]]
    assert (last_bad + 20) in out.train and (last_bad + 19) not in out.train       # the tail after the crowd is kept
    assert (first_bad - 4) in out.train and (first_bad - 3) not in out.train      # the target touches the crowd
    assert out.digest() != sp.digest() and out.tag == "exclude_flash_train=flash_sessions"


def test_check_drop_generalised():
    _insert_paths()
    from dt_catgard.data.store import check_drop
    sc = dict(node_mu=[0.5] * 16, node_sd=[2.0] * 16, edge_mu=[1.0] * 9, edge_sd=[3.0] * 9)
    sc["node_mu"][13], sc["node_sd"][13] = 0.0, 1.0                  # rule_age masked in training
    exp = dict(node_mu=[0.5] * 16, node_sd=[2.0] * 16, edge_mu=[1.0] * 9, edge_sd=[3.0] * 9)
    exp["node_mu"][13] = 7.0
    r = check_drop(sc, "node:rule_age", exp)
    assert r["dropped"] == ["node:rule_age"] and r["vacuous"] == []
    with pytest.raises(ValueError):
        check_drop(sc, "node:mem_util", exp)                     # listed but seen
    with pytest.raises(ValueError):
        check_drop(sc, None, exp)                                # not listed but masked: differs from the refit
    with pytest.raises(ValueError):
        check_drop(sc, "node:no_such")
    assert check_drop(sc, "node:rule_age")["dropped"] == ["node:rule_age"]


@needs_d2
def test_check_drop_on_frozen_records():
    code = f"""
import json
from dt_catgard.data.store import check_drop
D2 = {str(D2)!r}
TIME = "node:rule_age,node:mem_util,edge:flow_duration,edge:packets_per_flow,edge:bytes_per_flow"
nt = json.load(open(D2 + "/runs/article_d2/random/S_notime/d2rdevu_fig3_1/dtcatgard/seed_00/record.json"))["scaler"]
full = json.load(open(D2 + "/runs/article_d2/random/S/d2rdevu_fig3_1/dtcatgard/seed_00/record.json"))["scaler"]
r = check_drop(nt, TIME, full)                      # the same training part: the other features exactly as the full model
assert len(r["dropped"]) == 5
try:
    check_drop(full, TIME)
    raise SystemExit("a model that saw the time features passed")
except ValueError:
    pass
print("ok")
"""
    assert run_py(code, service=True).strip().endswith("ok")


def test_hgb_low_memory_identical(monkeypatch):
    _insert_paths()
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.feature_selection import VarianceThreshold
    from sklearn.pipeline import make_pipeline
    import dt_catgard.article.baselines as B
    rng = np.random.default_rng(0)
    x = rng.normal(size=(3000, 97)).astype(np.float32)
    x[:, ::7] = 1.0                                           # constant columns
    x[:, 3] = np.round(x[:, 3])                               # a few distinct values
    y = rng.integers(0, 5, 3000)
    kw = dict(class_weight="balanced", random_state=0, early_stopping=False, learning_rate=0.3, max_leaf_nodes=31,
              l2_regularization=1.0, max_iter=30, min_samples_leaf=100)
    a = make_pipeline(VarianceThreshold(0.0), HistGradientBoostingClassifier(**kw)).fit(x, y)
    monkeypatch.setattr(B, "VT_BLOCK", 16)                    # several blocks and a tail of one column merged
    assert 97 % 16 == 1
    b = make_pipeline(VarianceThreshold(0.0), HistGradientBoostingClassifier(**kw))
    B._fit_low_memory(b, x, y)
    va, vb = a.steps[0][1], b.steps[0][1]
    assert np.array_equal(va.get_support(), vb.get_support())
    assert np.allclose(va.variances_, vb.variances_, rtol=1e-12, atol=0)
    xt = rng.normal(size=(500, 97)).astype(np.float32)
    assert np.array_equal(a.predict_proba(xt), b.predict_proba(xt)) and np.array_equal(a.predict_proba(x), b.predict_proba(x))


@needs_main
def test_train_jobs_listing():
    code = r"""
import json
from pathlib import Path
import d2p_train as T, d2p_w2common as W
from dt_catgard.article.apply import kind_of
from dt_catgard.article.search import space
js = T.jobs()
cls = {}
for j in js:
    cls[j["cls"]] = cls.get(j["cls"], 0) + 1
kinds = {}
for j in js:
    if j.get("dir") and "/search/" not in j["dir"]:
        parts = Path(j["dir"]).parts
        assert parts[:3] == ("runs", "article_d2", "posthoc") and parts[-1].startswith("seed_"), j["dir"]
        kinds[parts[-2]] = kind_of(Path(j["dir"]))
seeds = {g: sum(1 for j in js if j.get("dir") in {W.model_dir(g, k) for k in range(d["seeds"])}) for g, d in W.GROUPS.items()}
env = {j["name"]: (j["service"], j["drop"], j["sets"]) for j in js}
T.check_targets(js)
fake = dict(js[0], done="runs/article_d2/S/d2dev_fig3_1/dtcatgard/seed_00/record.json", cls="gpu")
try:
    T.check_targets([fake]); refused = False
except SystemExit:
    refused = True
print(json.dumps(dict(cls=cls, kinds=kinds, seeds=seeds, refused=refused, c16=T.hgb_conf() == space("hgb")[16],
                      onlyS=env["onlyS_d2dev_s00"][:2], halfa=env["halfS_agent_d2dev_s00"][1],
                      nog=env["nograph_noS_d2dev_s00"], nos=env["nosessions_S_d2rdevu_s00"],
                      deps=[len(j["deps"]) for j in js if j["name"].startswith("hgbselect")],
                      final_deps=sorted({d for j in js if j["name"].startswith("hgbfinal") for d in j["deps"]}))))
"""
    out = json.loads(run_py(code, root=D2 if D2.exists() else REPO).strip().splitlines()[-1])
    assert out["cls"] == {"gpu": 80, "hgb": 60, "aux": 2, "prep": 4}
    assert out["kinds"] == {"dtcatgard": "dtcatgard", "hgb_twin": "sklearn", "ae_twin": "ae"}
    assert out["seeds"] == {g: d["seeds"] for g, d in _groups().items()}
    assert out["refused"] and out["c16"]
    assert out["onlyS"][0] is True and len(out["onlyS"][1].split(",")) == 25
    assert "svc_reading" in out["halfa"] and "svc_established" not in out["halfa"]
    assert out["nog"][0] is False and "model.use_graph=false" in out["nog"][2]
    assert "data.split.exclude_flash_train=[flash_sessions]" in out["nos"][2] and out["nos"][0] is True
    assert out["deps"] == [20, 20] and len(out["final_deps"]) == 2


def _groups():
    _insert_paths()
    import d2p_w2common as W
    return W.GROUPS


def test_plan_counts_of_groups():
    g = _groups()
    seeds = {k: v["seeds"] for k, v in g.items()}
    assert seeds["onlyS"] == seeds["onlyS_r"] == 10
    assert all(seeds[k] == 5 for k in seeds if k not in ("onlyS", "onlyS_r"))
    assert g["onlyS"]["apply"] == ("d2fresh", "d2u", "d2ffresh", "d2rfresh", "d2s")
    assert "d2s" in g["nograph_S"]["apply"] and "d2s" not in g["halfS_agent"]["apply"]
    assert all("d2s" not in g[k]["apply"] for k in g if k.startswith(("hgb", "ae")))
    assert g["notime_Sf"]["apply"] == ("d2ffresh", "d2rfresh", "d2u") and g["nosessions_Sr"]["apply"] == ("d2rfresh",)


def test_apply_jobs_listing():
    code = r"""
import json
import d2p_apply as A
c = {}
for v in ("S", "noS"):
    for k in ("all", "dtcatgard", "bases"):
        js = A.jobs({}, v, k)
        c[f"{v}/{k}"] = len(js)
        if k == "all":
            keys = [(j["group"], j["key"]) for j in js]
            for i in range(1, len(js)):             # the seeds of a group on one set follow each other
                if keys[i] == keys[i - 1]:
                    assert js[i]["seed"] == js[i - 1]["seed"] + 1
            c[f"{v}/items"] = sorted({j["item"] for j in js})
            c[f"{v}/renorm"] = sum(j["renorm"] for j in js)
            c[f"{v}/ctl"] = sum(1 for j in js if j["item"] == "ctl")
            assert all(j["key"].endswith("__intact") and j.get("control") for j in js if j["item"] == "ctl")
print(json.dumps(c))
"""
    c = json.loads(run_py(code, root=REPO).strip().splitlines()[-1])
    # 750 applications of the plan with S and 145 without; with S also 20 control applications (code review of
    # 13.11.2026, 3.7: frozen dtcatgard_S on d2fresh and dtcatgard_Sr on d2rfresh as they are, 10 seeds each)
    assert c["S/all"] == 770 and c["noS/all"] == 145
    assert c["S/bases"] == 60 and c["noS/bases"] == 60 and c["S/dtcatgard"] == 710 and c["noS/dtcatgard"] == 85
    assert c["S/items"] == ["14", "16b", "1a", "1d", "1e", "1g", "1v", "6.1", "6.2", "6.3", "7m", "ctl"]
    assert c["S/renorm"] == 10 and c["noS/renorm"] == 10 and c["S/ctl"] == 20 and c["noS/ctl"] == 0


def test_apply_records_lock_and_cache(tmp_path):
    """d2p_apply (code review of 13.11.2026, 3.2 and 3.6): a file is recorded once over all record files, a file that
    exists counts as done only with a matching record, and a second process with the same files stops at its start."""
    code = r"""
import json, subprocess, sys
from pathlib import Path
import d2p_apply as A
out = Path(sys.argv[1])
A.record_output(out, "S_bases", "d2u/x/00.npz", "aaa")
A.record_output(out, "S_all", "d2u/x/00.npz", "bbb")          # the same file recorded again by another process
recs = {p.name: json.loads(p.read_text()) for p in out.glob("sha256_*.json")}
f = out / "d2u" / "g" / "00.npz"
f.parent.mkdir(parents=True)
f.write_bytes(b"prediction")
j = dict(key="d2u", group="g", seed=0)
done = {"d2u/g/00.npz": A.sha256(f)}
cached = A.apply_one(j, "cpu", out, done, "S_bases")
A.take_process_lock(out, "S", "bases")
second = subprocess.run([sys.executable, "-c", "import sys, d2p_apply as A; from pathlib import Path; "
                         "A.take_process_lock(Path(sys.argv[1]), 'S', 'all')", str(out)], capture_output=True, text=True)
other = subprocess.run([sys.executable, "-c", "import sys, d2p_apply as A; from pathlib import Path; "
                        "A.take_process_lock(Path(sys.argv[1]), 'S', 'dtcatgard')", str(out)], capture_output=True, text=True)
print(json.dumps(dict(recs=recs, merged=A.recorded(out), cached=cached, second=second.returncode,
                      second_msg=second.stderr.strip().splitlines()[-1] if second.stderr.strip() else "",
                      other=other.returncode)))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(tmp_path), DTCG_SERVICE="1")
    r = subprocess.run([PY, "-c", code, str(tmp_path / "pred")], env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["recs"] == {"sha256_S_bases.json": {}, "sha256_S_all.json": {"d2u/x/00.npz": "bbb"}}
    assert o["merged"] == {"d2u/x/00.npz": "bbb"} and o["cached"] == "cached"
    assert o["second"] != 0 and "running" in o["second_msg"] and o["other"] == 0


def test_apply_noise_control_compare(tmp_path):
    """d2p_apply control applications (code review of 13.11.2026, 3.7), on synthetic files (no fresh data): the
    differences with the saved prediction are counted (largest |dp|, windows with a difference, decisions changed by
    argmax and at the thresholds of FPR 1 % / 0.1 %), and a reference that cannot be verified is written down, never a
    refusal."""
    code = r"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, pandas as pd
import d2p_apply as A
t = Path(sys.argv[1])
rng = np.random.default_rng(0)
n = 5000
cols = dict(id=np.arange(n)[::-1].copy(), y_pred=np.zeros(n, np.int64))
p0 = rng.uniform(0.5, 1.0, n)
cols.update(p_0=p0, p_1=1 - p0, p_2=np.zeros(n), p_3=np.zeros(n), p_4=np.zeros(n))
ref = t / "opening" / "dtcatgard_S" / "00.npz"
ref.parent.mkdir(parents=True)
np.savez_compressed(ref, **cols)
man = t / "pred_sha256.txt"
man.write_text(f"{hashlib.sha256(ref.read_bytes()).hexdigest()}  {ref}\n")
val = t / "val.csv"
pd.DataFrame(dict(id=np.arange(n), y_true=np.zeros(n, int), p_0=rng.uniform(0.5, 1.0, n))).to_csv(val, index=False)
A.OPENING_PRED = {"d2fresh": str(t / "opening")}
A.PRED_MANIFEST, A.PRED_MANIFEST_SHA256 = str(man), hashlib.sha256(man.read_bytes()).hexdigest()
new = dict(cols)
order = np.argsort(new["id"])                    # the same windows in another row order
new = {k: v[order].copy() for k, v in new.items()}
new["p_0"][[10, 20, 30]] += 1e-6
new["y_pred"][40] = 2
new["p_0"][50] = 0.0                             # score 1.0: above every threshold
newp = t / "new.npz"
np.savez_compressed(newp, **new)
j = dict(control="d2fresh", group="dtcatgard_S", seed=0, val=str(val))
same = A.control_compare(j, ref)
diff = A.control_compare(j, newp)
A.PRED_MANIFEST_SHA256 = "0" * 64
unverified = A.control_compare(j, newp)
print(json.dumps(dict(same=same, diff=diff, unverified=unverified)))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(tmp_path))
    r = subprocess.run([PY, "-c", code, str(tmp_path)], env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["same"]["same_windows"] and o["same"]["max_abs_dp"] == 0 and o["same"]["windows_changed"] == 0
    assert o["same"]["decisions_changed"] == 0 and set(o["same"]["threshold_decisions_changed"].values()) == {0}
    d = o["diff"]
    assert d["windows_changed"] == 4 and d["decisions_changed"] == 1 and d["max_abs_dp"] > 0.4
    assert d["threshold_decisions_changed"]["0.01"] >= 1 and d["threshold_decisions_changed"]["0.001"] >= 1
    assert o["unverified"]["verified"] is False and o["unverified"]["same_windows"] is False


def test_freeze_code_check_and_exclusion(tmp_path):
    """d2p_freeze (code review of 13.11.2026, 3.5, 3.13): a record trained by a commit with the code of the reference
    passes, one of a commit with other code or with changed tracked files, or a DT-CATGARD record without the code
    field, stops the freeze; an autoencoder record without it is listed as not checked; the exclusion option is read
    as YAML."""
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    base = "9b971c1"                                 # the branch point of wave 2: src/ and scripts/ differ from HEAD
    recs = {"ok/dtcatgard/seed_00": dict(code=dict(commit=head, dirty=False)),
            "old/dtcatgard/seed_00": dict(code=dict(commit=base, dirty=False)),
            "dirty/hgb_twin/seed_00": dict(code=dict(commit=head, dirty=True)),
            "nocode/dtcatgard/seed_00": dict(),
            "ae/ae_twin/seed_00": dict()}
    for name, rec in recs.items():
        (tmp_path / name).mkdir(parents=True)
        (tmp_path / name / "record.json").write_text(json.dumps(rec))
    code = r"""
import json, sys
import d2p_freeze as F
root, head = sys.argv[1], sys.argv[2]
p = lambda n: f"{root}/{n}/record.json"
ok = F.check_code([p("ok/dtcatgard/seed_00"), p("ae/ae_twin/seed_00")], head)
res = dict(ok=ok)
for bad in ("old/dtcatgard/seed_00", "dirty/hgb_twin/seed_00", "nocode/dtcatgard/seed_00"):
    try:
        F.check_code([p("ok/dtcatgard/seed_00"), p(bad)], head)
        res[bad] = "passed"
    except SystemExit as e:
        res[bad] = str(e)
res["sha_head"] = F.tag_file_sha256("scripts/d2p_mask_sets.py", head)
res["excl"] = [F.exclusion_of(["data.split.exclude_flash_train=[flash_sessions]"]),
               F.exclusion_of(["data.split.exclude_flash_train=[flash_sessions, flash_half]", "model.use_graph=false"]),
               F.exclusion_of(["model.use_graph=false"])]
print(json.dumps(res))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="")
    r = subprocess.run([PY, "-c", code, str(tmp_path), head], env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["ok"]["records_checked"] == 1 and o["ok"]["training_commits"] == [head]
    assert len(o["ok"]["not_checked_no_code_field"]) == 1 and "ae_twin" in o["ok"]["not_checked_no_code_field"][0]
    assert "differ from the tag" in o["old/dtcatgard/seed_00"]
    assert "tracked files" in o["dirty/hgb_twin/seed_00"] and "no code field" in o["nocode/dtcatgard/seed_00"]
    import hashlib
    blob = subprocess.run(["git", "-C", str(REPO), "show", f"{head}:scripts/d2p_mask_sets.py"], capture_output=True).stdout
    assert o["sha_head"] == hashlib.sha256(blob).hexdigest()
    assert o["excl"] == [["flash_sessions"], ["flash_sessions", "flash_half"], []]


@needs_d2
def test_exclude_flash_train_refuses_without_crowds(tiny_root, tmp_path):
    """[П] 6 (2) (code review of 13.11.2026, 3.8): prepare() stops when no crowd of an excluded shape is found (d2dev has
    no realistic crowds) instead of training without the exclusion under its name."""
    code = r"""
import sys
from dt_catgard.config import load_config
from dt_catgard.training.runner import prepare
cfg = load_config(sys.argv[1], {"paths.runs_dir": sys.argv[2], "data.split.val_runs": ["r1410"],
                                "data.split.exclude_flash_train": ["flash_sessions"]})
try:
    prepare(cfg, log=lambda s: None)
    print("RESULT trained")
except SystemExit as e:
    print("RESULT " + str(e))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="")
    r = subprocess.run([PY, "-c", code, str(REPO / "configs" / "d2_series.yaml"), str(tmp_path / "runs")], env=env,
                       capture_output=True, text=True, timeout=1800, cwd=str(tiny_root))
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    line = next(x for x in r.stdout.splitlines() if x.startswith("RESULT "))
    assert "no crowd of a listed shape" in line and "'flash_sessions': 0" in line, line


@needs_d2
def test_eval_verify_inputs_dev():
    """d2p_eval2 (code review of 13.11.2026, 3.4): the first step of the main mode checks the data sets and the scenario
    logs it reads against the post hoc freeze manifest -- here on a manifest of d2dev alone (development data): it
    passes and records the inputs; a changed sha256, a run without its scenario log in the manifest or a missing data
    set stop it."""
    code = r"""
import copy, json, sys
from pathlib import Path
import d2p_eval2 as V
C = V.C
V.DEV, V.FRESH = {"d2dev_fig3_1": "data/d2dev_fig3_1"}, {}
d = "data/d2dev_fig3_1"
files = {f: C.sha256(V.absp(d) / f) for f in ("ticks.npz", "meta.json", "d2_build.json") if (V.absp(d) / f).exists()}
rds = V.load_json(f"{d}/meta.json")["run_dirs"]
fz = dict(datasets={"d2dev_fig3_1": dict(dir=d, files=files)},
          scenario_sha256={str(rd): C.sha256(Path(rd) / "scenario.jsonl") for rd in rds})
V.verify_inputs(fz)
res = dict(ok=True, inputs=sum(1 for k in C.INPUTS if k.endswith(("scenario.jsonl", "ticks.npz", "meta.json"))))
for name, f in (("sha", lambda z: z["datasets"]["d2dev_fig3_1"]["files"].__setitem__("meta.json", "0" * 64)),
                ("log", lambda z: z["scenario_sha256"].pop(str(rds[3]))),
                ("log_sha", lambda z: z["scenario_sha256"].__setitem__(str(rds[5]), "0" * 64)),
                ("set", lambda z: z["datasets"].pop("d2dev_fig3_1"))):
    z = copy.deepcopy(fz)
    f(z)
    try:
        V.verify_inputs(z)
        res[name] = "passed"
    except SystemExit as e:
        res[name] = str(e)
print(json.dumps(res))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=str(SCRIPTS), CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(D2))
    r = subprocess.run([PY, "-c", code], env=env, capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["ok"] and o["inputs"] >= 38, o
    assert "sha256 differs" in o["sha"] and "no scenario log" in o["log"] and "sha256 differs" in o["log_sha"], o
    assert "has no data set" in o["set"], o


@needs_d2
def test_calibration_7m_scheme_matches_item7():
    """[П] 7 part M (code review of 13.11.2026, 3.1): the calibration bootstrap of d2p_eval2 is the scheme of the main pair
    of [П] 7 (scripts/d2p_07_d2s.part_b of wave 1): on the same frames with the same generator every threshold of the
    three samples of the pair, every point value, the interval with the threshold recomputed in each replicate and the
    one with the threshold kept fixed are equal (development stand-in: validation predictions of the frozen
    dtcatgard_S on the 8 validation runs of d2dev, pair = the first two)."""
    code = r"""
import json
import numpy as np
import d2p_eval2 as V
import d2p_07_d2s as W1
C = V.C
src = V.Source(dev=True)
dfs = src.standin("dtcatgard_S", "d2fresh")[0]
df0 = dfs[0]
runs = C.runs_of(df0)
nm = C.run_name_map(V.absp(V.DEV["d2dev_fig3_1"]))
names = [nm[int(r)] for r in runs]
pair = tuple(sorted(names)[:2])
mine = V.calib_block({"m": dfs}, df0, runs, names, pair, np.random.default_rng(123), 300)
w1 = W1.part_b({"m": (dfs, None)}, ["m"], [], df0, runs, names, pair, np.random.default_rng(123), 300)
cal_ids = runs[[names.index(p) for p in pair]]
vt = V.calib_thresholds(dfs, cal_ids)            # measures.val_thresholds on the normal windows of the pair
n = bad = 0
for lv, tag in (("fpr1", "1"), ("fpr01", "0.1")):
    main = w1["models"]["m"]["levels"][tag]["main"]
    n += 1
    bad += mine["m"][lv]["thresholds"]["ab"] != [t[0.01 if lv == "fpr1" else 0.001] for t in vt]
    for c in ("aa", "bb", "ab"):
        n += 1
        bad += mine["m"][lv]["thresholds"][c] != main["thresholds"][c]
    for name, iv in main["interval"].items():
        m = mine["m"][lv]["measures"][name]
        for k1, want in (("value", main["point"][name]), ("lo", iv["lo"]), ("hi", iv["hi"]),
                         ("fixed_lo", iv["fixed_lo"]), ("fixed_hi", iv["fixed_hi"]), ("runs", iv["runs"])):
            n += 1
            bad += m[k1] != want
print(json.dumps(dict(compared=n, differing=int(bad), measures=len(mine["m"]["fpr1"]["measures"]))))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=str(SCRIPTS), CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(D2))
    r = subprocess.run([PY, "-c", code], env=env, capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["differing"] == 0 and o["compared"] > 100 and o["measures"] > 10, o


@needs_d2
def test_role_groups_and_calibration():
    code = r"""
import numpy as np, pandas as pd
import d2p_eval2 as V
ep = dict(victim="h3", attackers=["h1", "h2"])
assert V.role_of("mask_drop_h3", ep) == "victim_without_S"
assert V.role_of("mask_drop_h1", ep) == "attacker_only_without_S"
assert V.role_of("mask_drop_h5", ep) == "all_with_S"
assert V.role_of("mask_only_h3", ep) == "victim_only_with_S" and V.role_of("mask_only_h1", ep) == "victim_without_S"
rng = np.random.default_rng(1)
df = pd.DataFrame(dict(id=np.arange(2000), run=np.repeat([0, 1, 2, 3], 500), y_true=np.zeros(2000, int), p_0=rng.random(2000)))
th = V.calib_thresholds([df], np.array([0, 1]))[0]
s = 1.0 - df["p_0"].to_numpy()[:1000]
assert th[0.01] == float(np.quantile(s, 0.99)) and th[0.001] == float(np.quantile(s, 0.999))
print("ok")
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=str(SCRIPTS), CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(D2))
    r = subprocess.run([PY, "-c", code], env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and r.stdout.strip().endswith("ok"), r.stdout[-2000:] + r.stderr[-4000:]


# ---------------------------------------------------------------------------------------------------- real data
@needs_d2
def test_frozen_fingerprints_splits_scalers_unchanged():
    """The modified src/ reproduces, for the configurations of the frozen models, their data set fingerprint, split
    digest and scaler exactly (d2p_freeze's check, the one the post hoc freeze runs on the new models)."""
    code = r"""
import json, sys
import d2p_freeze as F
from d2p_w2common import TIME
D2 = sys.argv[1]
cases = [("d2dev_fig3_1", True, None, (), ["S/d2dev_fig3_1/dtcatgard/seed_00", "S/d2dev_fig3_1/hgb_twin/seed_00",
                                           "S/d2dev_fig3_1/ae_twin/seed_00"]),
         ("d2dev_fig3_1", False, None, (), ["noS/d2dev_fig3_1/dtcatgard/seed_00", "noS/d2dev_fig3_1/hgb_twin/seed_00"]),
         ("d2fdevu_fig3_1", True, None, (), ["flash/S/d2fdevu_fig3_1/dtcatgard/seed_00"]),
         ("d2rdevu_fig3_1", True, TIME, (), ["random/S_notime/d2rdevu_fig3_1/dtcatgard/seed_00"]),
         ("d2rdevu_fig3_1", True, None, (), ["random/S/d2rdevu_fig3_1/dtcatgard/seed_00"]),
         ("d2rdevu_fig3_1", False, None, (), ["random/noS/d2rdevu_fig3_1/dtcatgard/seed_00"])]
out = {}
for ds, svc, drop, excl, recs in cases:
    res = F.run_check(ds, svc, drop, excl, [f"{D2}/runs/article_d2/{r}/record.json" for r in recs])
    out[f"{ds}|{svc}|{bool(drop)}"] = {p.split("article_d2/")[1]: c for p, c in res["records"].items()}
print(json.dumps(out))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(D2))
    r = subprocess.run([PY, "-c", code, str(D2)], env=env, capture_output=True, text=True, timeout=3600)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-6000:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    for case, recs in out.items():
        for path, c in recs.items():
            assert c["fingerprint_ok"] and c["split_ok"] and c["val_runs_ok"] and c["scaler_ok"], (case, path, c)
            if "ae_twin" not in path:
                assert c["fingerprint_in_record"], path
    assert out["d2rdevu_fig3_1|True|True"]["random/S_notime/d2rdevu_fig3_1/dtcatgard/seed_00/record.json"]["drop"]["dropped"]


@needs_d2
def test_exclude_flash_train_d2rdevu(tmp_path):
    """[П] 6 (2) on the real union d2rdevu: prepare() with data.split.exclude_flash_train=[flash_sessions] keeps the
    validation of the frozen split, drops exactly the training windows that touch a realistic crowd (input or target),
    keeps the tail after it, and records the option in the split digest and split.json."""
    code = r"""
import json, sys
import numpy as np
from dt_catgard.config import load_config
from dt_catgard.training.runner import prepare
from dt_catgard.data.windows import Split
import d2r_common as RC
D2, out = sys.argv[1], sys.argv[2]
cfg = load_config(sys.argv[3], {"paths.runs_dir": out, "data.split.exclude_flash_train": ["flash_sessions"]})
prep = prepare(cfg, log=lambda s: None)
frozen = Split.load(D2 + "/runs/article_d2/random/noS/d2rdevu_fig3_1/common/split.npz")
sj = json.load(open(out + "/d2rdevu_fig3_1/common/split.json"))
ds = prep.ds
bad = np.zeros(ds.n_ticks, bool)                  # the realistic crowds read independently (d2r_common)
ids = list(dict.fromkeys(ds.run_id.tolist()))
for k, rd in enumerate(ds.meta["run_dirs"]):
    t0, flash = RC.scenario(rd)
    rows = np.flatnonzero(ds.run_id == ids[k])
    te = t0 + (ds.tick[rows] + 1.0) * 0.1
    for a, b, kind in flash:
        if kind == "flash_sessions":
            bad[rows[(te >= a) & (te < b)]] = True
cs = np.concatenate([[0], np.cumsum(bad)])
touch = (cs[frozen.train + 4] - cs[frozen.train - 19]) > 0
sp = prep.split
after = []
for e in np.flatnonzero(np.diff(bad.astype(int)) == -1):      # last tick of every crowd
    after.append(bool((e + 20) in set(sp.train.tolist())) if (e + 20) in set(frozen.train.tolist()) else None)
print(json.dumps(dict(val_same=bool(np.array_equal(sp.val, frozen.val)), test_same=bool(np.array_equal(sp.test, frozen.test)),
                      train_subset=bool(np.isin(sp.train, frozen.train).all()), dropped=int(touch.sum()),
                      n_dropped=int(len(frozen.train) - len(sp.train)), reported=sj["flash_train_windows_dropped"],
                      touching_left=int(((cs[sp.train + 4] - cs[sp.train - 19]) > 0).sum()),
                      tail_kept=[a for a in after if a is not None], digest_differs=sp.digest() != frozen.digest(),
                      tag=sp.tag, crowds=sj["flash_crowds_found"], json_digest=sj["digest"] == sp.digest())))
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=f"{SRC}{os.pathsep}{SCRIPTS}", CUDA_VISIBLE_DEVICES="")
    r = subprocess.run([PY, "-c", code, str(D2), str(tmp_path / "runs"), str(REPO / "configs" / "d2_random.yaml")],
                       env=env, capture_output=True, text=True, timeout=3600, cwd=str(D2))
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-6000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["val_same"] and o["test_same"] and o["train_subset"] and o["digest_differs"] and o["json_digest"]
    assert o["dropped"] == o["n_dropped"] == o["reported"] > 0 and o["touching_left"] == 0
    assert o["tail_kept"] and all(o["tail_kept"]) and o["tag"] == "exclude_flash_train=flash_sessions"
    assert o["crowds"]["flash_sessions"] == 24


@needs_d2
def test_tiny_training_jobs(tiny_trained):
    root = tiny_trained
    W = _groups()
    d = lambda g: root / {"onlyS": "runs/article_d2/posthoc/onlyS/d2dev_fig3_1/dtcatgard/seed_00",
                          "nograph": "runs/article_d2/posthoc/nograph_S/d2dev_fig3_1/dtcatgard/seed_00",
                          "nos": "runs/article_d2/posthoc/nosessions_noS/d2rdevu_fig3_1/dtcatgard/seed_00",
                          "hgbS": "runs/article_d2/posthoc/full_S/d2dev_fig3_1/hgb_twin/seed_00",
                          "hgbN": "runs/article_d2/posthoc/full_noS/d2dev_fig3_1/hgb_twin/seed_00",
                          "aeS": "runs/article_d2/posthoc/full_S/d2dev_fig3_1/ae_twin/seed_00"}[g]   # noqa: E731
    rec = json.loads((d("onlyS") / "record.json").read_text())
    assert rec["service"] is True and len(rec["scaler"]["node_mu"]) == 30
    code = f"""
import json
from dt_catgard.data.store import check_drop
import d2p_w2common as W
rec = json.load(open({str(d("onlyS") / "record.json")!r}))
print(json.dumps(check_drop(rec["scaler"], W.ONLY_S)))
"""
    assert len(json.loads(run_py(code, service=True).strip().splitlines()[-1])["dropped"]) == 25
    assert json.loads((d("nograph") / "record.json").read_text())["config"]["model"]["use_graph"] is False
    rn = json.loads((d("nos") / "record.json").read_text())
    sj = json.loads((d("nos").parents[1] / "common" / "split.json").read_text())
    assert rn["config"]["data"]["split"]["exclude_flash_train"] == ["flash_sessions"]
    # each of the three runs logs one realistic crowd (the validation run r2102 too: it stays in validation)
    assert sj["flash_train_windows_dropped"] > 0 and sj["flash_crowds_found"] == {"flash_sessions": 3}
    assert rn["split_digest"] == sj["digest"]
    for g, n in (("hgbS", 4985), ("hgbN", 3585)):
        m = json.loads((d(g) / "metrics.json").read_text())
        r = json.loads((d(g) / "record.json").read_text())
        assert m["training"]["n_features"] == n and r["config"]["train"]["baseline_inputs"] == "full"
        assert r["config"]["train"]["hgb_low_memory"] is True and r["params"]["max_iter"] == 400
    assert len(np.load(d("aeS") / "ae_ref.npz")["mu"]) == 4985
    assert W["hgb_full_S"]["model"] == "hgb_twin"
    # the records the freeze checks for the code of the tag (3.5): DT-CATGARD and boosting carry git_revision, the
    # autoencoder none; check_code against the recorded commit passes exactly when no tracked file was changed then
    paths = [str(d(g) / "record.json") for g in ("onlyS", "nograph", "nos", "hgbS", "hgbN", "aeS")]
    codes = [json.loads(Path(p).read_text()).get("code") for p in paths]
    assert all(c and len(c["commit"]) == 40 and isinstance(c["dirty"], bool) for c in codes[:5]) and codes[5] is None
    code = f"""
import json
import d2p_freeze as F
paths, commit = {paths!r}, {codes[0]["commit"]!r}
try:
    r = F.check_code(paths, commit)
    print("RESULT " + json.dumps(dict(passed=True, checked=r["records_checked"], unchecked=len(r["not_checked_no_code_field"]))))
except SystemExit as e:
    print("RESULT " + json.dumps(dict(passed=False, why=str(e))))
"""
    out = json.loads(next(x for x in run_py(code).splitlines() if x.startswith("RESULT "))[len("RESULT "):])
    if any(c["dirty"] for c in codes[:5]):            # trained from a work tree with uncommitted changes
        assert not out["passed"] and "tracked files" in out["why"], out
    else:
        assert out["passed"] and out["checked"] == 5 and out["unchecked"] == 1, out


@needs_d2
def test_apply_parts_cache_and_scaler(tiny_trained):
    """Boosting and autoencoder applied in parts equal the application in one piece (every column, every window); the
    data cache gives the same frames; a substituted scaler equal to the model's gives the same frames, the refit of
    [П] 7 part M (every tick of named runs) is Scaler.fit on those ticks and changes the scores."""
    root = tiny_trained
    code = f"""
import json
import numpy as np, pandas as pd
from pathlib import Path
from dt_catgard.article.apply import apply_model
from dt_catgard.data.store import TickDataset
from dt_catgard.data.windows import Scaler
import d2p_apply as A
root = Path({str(root)!r})
data = str(root / "data/d2dev_fig3_1")
res = {{}}
for name in ("full_S/d2dev_fig3_1/hgb_twin/seed_00", "full_S/d2dev_fig3_1/ae_twin/seed_00"):
    md = str(root / "runs/article_d2/posthoc" / name)
    a = apply_model(md, data)
    b = apply_model(md, data, chunk=4096)
    cache = {{}}
    c1 = apply_model(md, data, chunk=5000, cache=cache)
    c2 = apply_model(md, data, chunk=5000, cache=cache)
    res[name] = dict(windows=len(a), parts=int(-(-len(a) // 4096)), same=bool(all(np.array_equal(a[c].to_numpy(), b[c].to_numpy()) for c in a.columns)),
                     cached=bool(all(np.array_equal(a[c].to_numpy(), c2[c].to_numpy()) and np.array_equal(a[c].to_numpy(), c1[c].to_numpy()) for c in a.columns)))
fz = {str(D2)!r} + "/runs/article_d2/S/d2dev_fig3_1/dtcatgard/seed_00"
rec = json.load(open(fz + "/record.json"))
base = apply_model(fz, data)
same = apply_model(fz, data, scaler=Scaler.from_dict(rec["scaler"]))
sc, n = A.renorm_scaler(Path(fz), Path(data), runs=("r1401", "r1402"))
ds = TickDataset.load(data)
ids = list(dict.fromkeys(ds.run_id.tolist()))
ticks = np.flatnonzero(np.isin(ds.run_id, ids[:2]))
ref = Scaler.fit(ds, ticks, rec["config"]["data"]["scaling"]["signed_log"], rec["config"]["data"]["scaling"]["clip"])
ren = apply_model(fz, data, scaler=sc)
res["scaler"] = dict(same=bool(all(np.array_equal(base[c].to_numpy(), same[c].to_numpy()) for c in base.columns)),
                     refit=sc.to_dict() == ref.to_dict(), ticks=n == len(ticks), differs_from_model=sc.to_dict() != rec["scaler"],
                     ids=bool(np.array_equal(ren["id"].to_numpy(), base["id"].to_numpy())),
                     scores_change=bool(not np.allclose(ren["p_0"].to_numpy(), base["p_0"].to_numpy())))
print(json.dumps(res))
"""
    out = json.loads(run_py(code, root=root, service=True).strip().splitlines()[-1])
    for name in ("full_S/d2dev_fig3_1/hgb_twin/seed_00", "full_S/d2dev_fig3_1/ae_twin/seed_00"):
        assert out[name]["parts"] > 1 and out[name]["same"] and out[name]["cached"], out[name]
    assert all(out["scaler"].values()), out["scaler"]


@needs_d2
def test_mask_and_corrupt_copies(tiny_root, tmp_path):
    """Copies of a development set: without corruption every array equals the source byte for byte; the masks take
    channel S from the named hosts only; the corruptions behave as declared (delay shifts the records, independent loss
    is nested by p with one generator, bursts empty the first seconds of every 10 s, total loss masks everything)."""
    code = f"""
import json, sys
import numpy as np
from pathlib import Path
import d2p_mask_sets as M
out = Path({str(tmp_path / "copies")!r})
class A: pass
a = A(); a.base = "d2dev"; a.out_root = str(out); a.family = "mask"; a.only = ["mask_drop_h3", "mask_only_h3"]
M.build(a)
a.family = "corrupt"; a.only = ["delay_0.5", "loss_0.5", "loss_0.9", "burst_2of10", "loss_all"]
M.build(a)
src = M.base_dir("d2dev")
arr = M.load_arrays(src)
meta = json.loads((src / "meta.json").read_text())
x0, m0, st = M.rebuild_service(src, meta, arr["run_id"], arr["tick"], dict(kind="none"), arr["service_x"].shape[1])
M.write_copy(out / "d2dev" / "none", arr, x0, m0, meta, dict(variant="none"))
def load(v):
    z = np.load(out / "d2dev" / v / "ticks.npz")
    return {{k: z[k] for k in z.files}}
res = {{}}
none = load("none")
res["none_bytes"] = all(none[k].dtype == arr[k].dtype and none[k].shape == arr[k].shape and none[k].tobytes() == arr[k].tobytes() for k in arr) and sorted(none) == sorted(arr)
cols = M.host_columns(meta)
others = [c for h, c in cols.items() if h != 3]
d3, o3 = load("mask_drop_h3"), load("mask_only_h3")
res["mask_rest_bytes"] = all(d3[k].tobytes() == arr[k].tobytes() for k in arr if not k.startswith("service"))
res["drop_h3"] = bool(not d3["service_mask"][:, cols[3]].any() and not d3["service_x"][:, cols[3]].any()
                      and d3["service_mask"][:, others].tobytes() == arr["service_mask"][:, others].tobytes()
                      and d3["service_x"][:, others].tobytes() == arr["service_x"][:, others].tobytes())
res["only_h3"] = bool(not o3["service_mask"][:, others].any() and o3["service_mask"][:, cols[3]].tobytes() == arr["service_mask"][:, cols[3]].tobytes())
l5, l9, la = load("loss_0.5")["service_mask"], load("loss_0.9")["service_mask"], load("loss_all")["service_mask"]
res["nested"] = bool((l9 <= l5).all() and (l5 <= arr["service_mask"]).all() and l9.mean() < l5.mean() < arr["service_mask"].mean())
res["loss_all"] = bool(not la.any())
dl = load("delay_0.5")
ids = list(dict.fromkeys(arr["run_id"].tolist()))
n = M.delay_ticks(dict(kind="delay", delay_s=0.5))
exact = n == 5
for k in range(len(ids)):                 # tick k of the copy = tick k - 5 of the set, byte for byte
    rows = np.flatnonzero(arr["run_id"] == ids[k])
    a_, b_ = rows[n:], rows[:len(rows) - n]
    exact = exact and dl["service_x"][a_].tobytes() == arr["service_x"][b_].tobytes() \
        and dl["service_mask"][a_].tobytes() == arr["service_mask"][b_].tobytes()
res["delay_exact"] = bool(exact)
bu = load("burst_2of10")["service_mask"]
inburst = np.zeros(len(arr["run_id"]), bool)
for k, rd in enumerate(meta["run_dirs"]):
    rows = np.flatnonzero(arr["run_id"] == ids[k])
    t0 = M._run_start(Path(rd))
    te = M.tick_end_of(t0, arr["tick"][rows])
    ph = np.mod(te - t0, 10.0)
    inburst[rows] = (ph >= 0.35) & (ph < 1.95)
res["burst_masked"] = bool(not bu[inburst][:, list(cols.values())].any())
res["burst_share"] = float(bu[:, list(cols.values())].mean())
cj = json.loads((out / "d2dev" / "loss_0.5" / "copy.json").read_text())
res["copy_json"] = cj["params"] == dict(kind="loss", p=0.5) and cj["records_kept"] < cj["records"]
print(json.dumps(res))
"""
    out = json.loads(run_py(code, root=tiny_root).strip().splitlines()[-1])
    assert out["none_bytes"] and out["mask_rest_bytes"] and out["drop_h3"] and out["only_h3"], out
    assert out["nested"] and out["loss_all"] and out["burst_masked"] and out["copy_json"], out
    assert out["delay_exact"], out


@needs_d2
def test_rebuild_identity_full_d2dev():
    """The rebuild of channel S from the raw records reproduces service_x and service_mask of the whole d2dev byte for
    byte (the check d2p_mask_sets.py makes before writing a corrupted copy of a fresh set)."""
    code = """
import d2p_mask_sets as M
class A: pass
a = A(); a.base = "d2dev"
raise SystemExit(M.verify(a))
"""
    assert "equals" in run_py(code, root=D2)


@needs_d2
def test_delay_and_burst_exact_full_d2dev():
    """[П] 14 on the whole d2dev (code review of 13.11.2026, 3.3). Every delay of the grid (0.1, 0.2, 0.5, 1, 2, 5 s):
    in every run the copy holds at tick k exactly, byte for byte, what the data set holds at tick k - d/0.1; on three
    runs every tick (the first d/0.1 too) equals data/stand.service_arrays, the build's own code, at the end of tick
    k - d/0.1. Bursts of 2 and 5 s in every 10 s: a record is lost exactly when its time from run_start, computed in
    decimal from the raw JSON text (run_start on the 100 ms grid), lies in the first L s of a period of 10 s."""
    code = r"""
import json
from decimal import Decimal
from pathlib import Path
import numpy as np
import d2p_mask_sets as M
from dt_catgard.data.build import make_topology
from dt_catgard.data.stand import service_arrays
src = M.base_dir("d2dev")
arr = M.load_arrays(src)
meta = json.loads((src / "meta.json").read_text())
sx, sm, run_id, tick = arr["service_x"], arr["service_mask"], arr["run_id"], arr["tick"]
ids = list(dict.fromkeys(run_id.tolist()))
topo = make_topology(meta.get("topology", "fig3_1"))
names = list(meta["node_names"])
cache = {}
res = dict(delays={}, bursts={})
for d in M.DELAYS:
    n = M.delay_ticks(dict(kind="delay", delay_s=d))
    x, m, _ = M.rebuild_service(src, meta, run_id, tick, dict(kind="delay", delay_s=d), sx.shape[1], cache=cache)
    exact = contiguous = own = 0
    for k in range(len(ids)):
        rows = np.flatnonzero(run_id == ids[k])
        contiguous += int(np.all(np.diff(tick[rows]) == 1))
        a, b = rows[n:], rows[:len(rows) - n]
        exact += int(x[a].tobytes() == sx[b].tobytes() and m[a].tobytes() == sm[b].tobytes())
    for k in (0, len(ids) // 2, len(ids) - 1):
        rd = Path(meta["run_dirs"][k])
        rows = np.flatnonzero(run_id == ids[k])
        ox, om = service_arrays(rd, topo.node_names, topo.roles,
                                M.tick_end_of(M._run_start(rd), tick[rows].astype(np.int64) - n))
        own += int(ox.tobytes() == x[rows].tobytes() and om.tobytes() == m[rows].tobytes())
    res["delays"][str(d)] = dict(n=n, exact=exact, contiguous=contiguous, own=own, runs=len(ids))
for L in M.BURSTS:
    params = dict(kind="burst", lost_s=L, period_s=M.BURST_PERIOD_S)
    total = mism = edge = 0
    for k, rd in enumerate(meta["run_dirs"]):
        rd = Path(rd)
        t0 = M._run_start(rd)
        t0d = next(Decimal(e["t"]) for e in (json.loads(x, parse_float=Decimal) for x in open(rd / "scenario.jsonl")
                                             if x.strip()) if e["event"] == "run_start")
        t0g = t0d.quantize(Decimal("0.1"))
        assert abs(t0d - t0g) < Decimal("1e-6"), (rd, t0d)
        for i in sorted(cache[k]):
            for kind, fn in (("agent", f"svc_{names[i]}.jsonl"), ("server", f"svcsrv_{names[i]}.jsonl")):
                t = cache[k][i][kind][0]
                keep = M.keep_mask(t, t0, params, None)
                recs = []
                for line in open(rd / "traffic" / fn, encoding="utf-8"):
                    line = line.strip()
                    if line:
                        try:
                            recs.append(Decimal(json.loads(line, parse_float=Decimal).get("t", 0)))
                        except ValueError:
                            continue
                recs.sort(key=float)                      # the order of d2p_mask_sets.parse_run (stable, by t)
                assert len(recs) == len(t)
                ph = [((r - t0g) % 10 + 10) % 10 for r in recs]
                want = np.array([p >= Decimal(str(L)) for p in ph])
                total += len(t)
                mism += int((keep != want).sum())
                edge += sum(1 for p in ph if p == 0 or p == Decimal(str(L)))
    res["bursts"][str(L)] = dict(records=total, mismatches=mism, on_a_boundary=edge)
print(json.dumps(res))
"""
    out = json.loads(run_py(code, root=D2).strip().splitlines()[-1])
    assert set(out["delays"]) == {"0.1", "0.2", "0.5", "1.0", "2.0", "5.0"}
    for d, r in out["delays"].items():
        assert r["n"] == round(float(d) / 0.1) and r["exact"] == r["contiguous"] == r["runs"] == 36 and r["own"] == 3, (d, r)
    for L, r in out["bursts"].items():
        assert r["records"] > 5_000_000 and r["mismatches"] == 0 and r["on_a_boundary"] > 0, (L, r)


@needs_d2
def test_eval_dev_end_to_end(tmp_path):
    """The evaluation on development stand-ins (validation predictions of frozen models of the same development set
    under the new groups' names; nothing fresh): every item runs, identical stand-ins give differences of exactly 0."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DTCG_", "D2P_"))}
    env.update(PYTHONPATH=str(SCRIPTS), CUDA_VISIBLE_DEVICES="", D2P_ROOT=str(D2))
    r = subprocess.run([PY, str(SCRIPTS / "d2p_eval2.py"), "--dev", "--out-dir", str(tmp_path), "--boot", "200",
                        "--items", "1a", "1v", "1g", "1e", "6", "1d", "14", "7m"], env=env, capture_output=True,
                       text=True, timeout=5400)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-6000:]
    s = json.loads((tmp_path / "p01a" / "summary.json").read_text())
    d = s["d2fresh"]["diffs"]["onlyS - dtcatgard_S"]["fpr1"]["kinds"]
    assert d and all(v["delta"] == 0.0 for v in d.values() if v["delta"] is not None)
    assert "ens_onlyS_r" in s["d2rfresh"]["groups"] and "matched" in s["d2rfresh"]["groups"]["onlyS_r"]
    assert s["p2_onlyS_r"]["validation"][-1]["model"] == "ensemble"
    assert s["d2rfresh"]["groups"]["onlyS_r"]["fpr1"]["crowds"]           # the crowds of d2rdevu validation
    q = json.loads((tmp_path / "p01d" / "summary.json").read_text())
    for base in ("d2fresh", "d2rfresh"):
        g = q[base]["groups"]
        assert set(g) == {"drop:victim_without_S", "drop:attacker_only_without_S", "drop:all_with_S",
                          "only:victim_only_with_S", "only:victim_without_S"}
        for grp in g.values():
            for kd in grp.values():
                for lv in kd.values():
                    assert lv["masked_minus_intact"]["delta"] in (0.0, None)
        assert sum(q[base]["episodes_per_group"]["drop:victim_without_S"].values()) > 0
    v = json.loads((tmp_path / "p01v" / "summary.json").read_text())
    assert "hgb_full_S - hgb_full_noS" in v["d2fresh"]["pairs"]
    six = json.loads((tmp_path / "p06" / "summary.json").read_text())
    assert set(six) >= {"6.1", "6.2", "6.2_p2", "6.3", "meta"}
    f = json.loads((tmp_path / "p14" / "summary.json").read_text())
    assert set(f["d2fresh"]["variants"]) == set(_variants_corrupt()) and "ensemble" in f["d2rfresh"]["variants"]["loss_0.5"]
    m = json.loads((tmp_path / "p07m" / "summary.json").read_text())      # [П] 7 part M, identical stand-ins
    assert len(m["calibration_runs"]) == 2 and len(m["evaluation_runs"]) == 6 and m["meta"]["n_boot"] == 200
    for g in ("dtcatgard_S", "dtcatgard_noS"):
        r_ = m["groups"][g]
        for lv in ("fpr1", "fpr01"):
            a_, b_ = r_["renormalised"][lv]["measures"], r_["without_renormalisation"][lv]["measures"]
            assert set(a_) == set(m["measures"]) and all(a_[k]["value"] == b_[k]["value"] for k in a_)
            assert r_["renormalised"][lv]["thresholds"] == r_["without_renormalisation"][lv]["thresholds"]
            assert all(a_[k]["lo"] is not None and a_[k]["fixed_lo"] is not None for k in ("fpr_pooled", "fpr_per_run"))
            d_ = r_["renormalised - without_renormalisation"][lv]
            assert all(v["delta"] == 0.0 for v in d_.values() if v["delta"] is not None)


def _variants_corrupt():
    _insert_paths()
    import d2p_w2common as W
    return W.copy_variants()["corrupt"]
