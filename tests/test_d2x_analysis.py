"""Article D2, experiment [О] 1 (docs/article_d2/protocol_o1.md of the main repository): the analysis scripts
scripts/d2x_*.py on synthetic data -- the shared module (windows, clean normal windows, rules, common quantile, the
majority rule, the exact binomial test, Clopper-Pearson, Holm, the bootstrap against scripts/d2_eval.py), the parameter
study W6, the power check of W5, the checks of the technical runs, and the whole evaluation W1-W7, D1-D9 on a synthetic
tree of four branches with its freeze manifest."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
for p in (str(REPO / "src"), str(SCRIPTS), str(REPO / "stand" / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.pop("DTCG_SERVICE", None)
os.environ.pop("DTCG_DROP_FEATURES", None)

import d2x_common as C  # noqa: E402
from dt_catgard.schema import CLASSES, VARIANTS  # noqa: E402

HOSTS = ["h1", "h2", "h3", "h4", "h5", "h6"]
NODES = ["c0", "s1", "s2", "s3"] + HOSTS
PLAN = [("DDoS", "sht_slowloris"), ("DDoS", "sht_slowbody"), ("DDoS", "sht_slowread"), ("DDoS", "slow_http"),
        ("DDoS", "http_flood"), ("PolicyViolation", None), ("Flash", "slow_clients"), ("Flash", "flash_sessions"),
        ("Flash", "flash_httperf"), ("Flash", "flash_saturating")]
EP_S, GAP_S, LEAD_S = 6.0, 14.0, 8.0


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------ synthetic tree
def scenario(seed: int, branch: str, r: int):
    """Events of one synthetic run: ten episodes of the plan of section 4 (short), victims and servers rotating."""
    t0 = 1.8e9 + 1000.0 * seed
    ev = [dict(event="run_start", t=t0, topology="fig3_1", tcam_capacity=20000, http_server=C.SERVER_OF[branch],
               seed=seed), dict(event="warmup_end", t=t0 + 3.0)]
    aid = 1
    for j, (cls, kind) in enumerate(PLAN):
        a = t0 + LEAD_S + j * GAP_S
        b = a + EP_S
        victim = HOSTS[(r + j) % 6]
        att = HOSTS[(r + j + 1) % 6]
        if cls == "Flash":
            p = dict(kind=kind, port=8000)
            m = {}
            if kind != "slow_clients":
                p.update(session_rate=1.0, sessions_total=10)
                m = {f"flash_{att}": dict(requests=20 if kind == "flash_saturating" else 60, errors=0)}
            else:
                m = {f"slow_{att}": dict(transfers=10, rated=10, at_rate=10, ok=8, cut_at_end=2, failed=0, killed=0,
                                         unparsed=0)}
            ev += [dict(event="flash_start", t=a, server=victim, clients=[att], params=p),
                   dict(event="flash_end", t=b, measured=m)]
            continue
        if cls == "PolicyViolation":
            kind = C.PV_KINDS[seed % 3].split(":")[1]
            p = dict(kind=kind, priority=40000, server="h2", port=5432, switch="s1")
        else:
            p = dict(kind=kind, conns=100, procs=1, proc_conns=100, port=8000)
        ev += [dict(event="attack_start", t=a, id=aid, attacker=[att], victim=victim, params=p, **{"class": cls}),
               dict(event="attack_end", t=b, id=aid, **{"class": cls})]
        aid += 1
    ev.append(dict(event="run_end", t=t0 + LEAD_S + len(PLAN) * GAP_S))
    return t0, ev


def build_branch(root: Path, branch: str, seeds, series: str = "d2xfresh", out: str = None) -> dict:
    """Run directories (scenario.jsonl, the background GET journal) and the data set data/d2xfresh_<branch>_fig3_1 (or
    `out`)."""
    from dt_catgard.data.stand import labels_from_scenario, variants_from_scenario
    rng = np.random.default_rng(len(branch) * 7 + seeds[0])
    parts, dirs = [], []
    for r, s in enumerate(seeds):
        rd = root / "runs" / "stand" / series / branch / f"r{s}"
        (rd / "traffic").mkdir(parents=True, exist_ok=True)
        t0, ev = scenario(s, branch, r)
        (rd / "scenario.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev))
        n = int(round((ev[-1]["t"] - t0) / C.TICK_S))
        te = t0 + (np.arange(n) + 1.0) * C.TICK_S
        lab = labels_from_scenario(ev, te)
        var = variants_from_scenario(ev, te)
        x = np.zeros((n, len(NODES), 14), np.float32)
        h = np.arange(4, 10)
        x[:, h, 0] = 2
        x[:, h, 1] = (rng.random((n, 6)) < 0.003).astype(np.float32)
        x[:, h, 3] = 3
        x[:, h, 5] = rng.uniform(5, 20, (n, 6))
        x[:, h, 6] = rng.uniform(1, 10, (n, 6))
        x[:, h, 7] = rng.uniform(0, 1000, (n, 6))
        lines = {hh: [] for hh in HOSTS}
        for e in ev:
            if e["event"] not in ("attack_start", "flash_start"):
                continue
            end = next(f for f in ev if f["t"] > e["t"] and f["event"] in ("attack_end", "flash_end"))["t"]
            host = e.get("victim") or e.get("server")
            col = 4 + HOSTS.index(host)
            m = (te >= e["t"]) & (te < end)
            kind = (e.get("params") or {}).get("kind")
            if kind in ("sht_slowloris", "sht_slowbody", "slow_http"):
                x[m, col, 1], x[m, col, 3], x[m, col, 4] = 200, 256, 511
            elif kind == "sht_slowread":
                x[m, col, 7] = 5000
            elif kind == "http_flood":
                x[m, col, 5] = 800
            elif kind in C.CROWDS:
                x[m, col, 5] = 300
            elif kind == "slow_clients":
                x[m, col, 7] = 1500
            # background GETs to the victim: fine before, failing during the slow attacks
            for t in np.arange(e["t"] - 20.0, end, 0.5):
                bad = kind in ("sht_slowloris", "sht_slowbody", "sht_slowread", "slow_http") and t >= e["t"]
                lines[HOSTS[(HOSTS.index(host) + 3) % 6]].append(
                    f"{t:.3f},10.0.0.{HOSTS.index(host) + 1},{0 if bad else 1},{'' if bad else 10.0}")
        for hh, ls in lines.items():
            (rd / "traffic" / f"req_{hh}.csv").write_text("\n".join(ls) + "\n")
        parts.append(dict(n=n, lab=lab, var=var, x=x, run=r))
        dirs.append(str(rd))
    d = root / (out or C.fresh_set(branch))
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / "ticks.npz", labels=np.concatenate([p["lab"] for p in parts]),
                        run_id=np.concatenate([np.full(p["n"], p["run"], np.int32) for p in parts]),
                        tick=np.concatenate([np.arange(p["n"], dtype=np.int32) for p in parts]),
                        variant=np.concatenate([p["var"] for p in parts]).astype(np.int16),
                        service_x=np.concatenate([p["x"] for p in parts]),
                        service_mask=np.ones((sum(p["n"] for p in parts), len(NODES), 14), bool))
    (d / "meta.json").write_text(json.dumps(dict(node_names=NODES, run_dirs=dirs, fingerprint=f"fp-{branch}")))
    return dict(dir=out or C.fresh_set(branch), dirs=dirs)


SCORES = {  # p_0 by window group: (slow attacks, slow read, http flood, policy violation, crowds, slow clients, normal)
    "dtcatgard_Sx": (0.05, 0.05, 0.05, 0.1, 0.9, 0.85, 0.97),
    "dtcatgard_noSx": (0.7, 0.8, 0.1, 0.1, 0.6, 0.9, 0.97),
    "dtcatgard_Sr": (0.1, 0.2, 0.1, 0.2, 0.8, 0.8, 0.96),
    "dtcatgard_noSr": (0.8, 0.85, 0.2, 0.2, 0.7, 0.9, 0.96),
}


def predictions(root: Path, branch: str, group: str, seeds: int):
    ds = C.load_light(C.fresh_set(branch))
    w = C.Windows(ds, C.ends_of_runs(ds))
    sc = SCORES[group]
    slow = w.kind(["DDoS:sht_slowloris", "DDoS:sht_slowbody", "DDoS:slow_http"])
    groups = [slow, w.kind(["DDoS:sht_slowread"]), w.kind([C.HTTP_FLOOD]), w.kind(C.PV_KINDS), w.loads(C.CROWDS),
              w.loads(C.SLOW_CLIENTS)]
    for k in range(seeds):
        rng = np.random.default_rng(1000 * k + len(group))
        p0 = np.full(len(w), sc[-1]) + rng.normal(0, 0.01, len(w))
        for m, v in zip(groups, sc[:-1]):
            p0[m] = v + rng.normal(0, 0.02, int(m.sum()))
        p0 = np.clip(p0, 1e-4, 1 - 1e-4)
        out = root / C.PRED / branch / group / f"{k:02d}.npz"
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out, id=w.ends, run=w.run, tick=w.tick, y_true=w.y, y_pred=np.where(p0 < 0.5, 1, 0),
                            p_0=p0, p_1=1 - p0, p_2=np.zeros(len(w)), p_3=np.zeros(len(w)), p_4=np.zeros(len(w)),
                            variant=w.variant)


def rule_block(flood=6):
    def lv(a, b):
        return {"0.01": dict(threshold=a), "0.001": dict(threshold=b)}
    return dict(n2=dict(numbers=[2], **lv(1.0, 5.0)), n3=dict(numbers=[3], **lv(0.0, 1.0)),
                n8=dict(numbers=[8], **lv(1200.0, 2500.0)), n4_and_n8=dict(numbers=[4, 8], **lv([250.0, 1200.0], [255.0, 2500.0])),
                flood=dict(numbers=[flood], **lv(100.0, 500.0)), R=dict(members=["n2", "n8", "flood"]))


def w6_block(selected, seeds):
    pts = {"mean": {"0.01": dict(threshold=0.5), "0.001": dict(threshold=0.8)},
           "median": {"0.01": dict(threshold=0.5), "0.001": dict(threshold=0.8)},
           "majority": {"0.01": dict(q=0.99, thresholds=[0.5] * seeds, k=2),
                        "0.001": dict(q=0.999, thresholds=[0.8] * seeds, k=2)}}
    return dict(selected=selected, points=pts)


@pytest.fixture(scope="module")
def tree(tmp_path_factory):
    root = tmp_path_factory.mktemp("d2x")
    old_root, old_seeds = C.ROOT, C.NEW_SEEDS
    C.ROOT, C.NEW_SEEDS = root, 3
    try:
        seeds = {"AP": [2401, 2402, 2403, 2404], "B": [2401, 2402, 2403, 2404], "AE": [2401, 2402, 2403],
                 "NG": [2401, 2402, 2403]}
        built = {b: build_branch(root, b, s) for b, s in seeds.items()}
        for b in seeds:
            for g in SCORES:
                predictions(root, b, g, 3)
        # frozen models of the fourth study and their manifest
        fm = {"models": {}, "rule_thresholds": {"values": dict(fpr1=0.5, fpr01=0.9, matched=0.4)},
              "bases_thresholds": {"values": {"rule_refl": {"0.01": 0.5, "0.001": 0.9}}}}
        for g in C.FROZEN_GROUPS:
            fm["models"][g] = []
            for k in range(3):
                d = root / "runs" / "r4" / g / f"seed_{k:02d}"
                d.mkdir(parents=True, exist_ok=True)
                (d / "record.json").write_text(json.dumps(dict(seed=k)))
                (d / "model.pt").write_bytes(b"m")
                (d / "val_predictions.csv").write_text("id,run,tick,y_true,p_0,variant\n0,0,0,0,0.9,0\n")
                fm["models"][g].append(dict(dir=str(d.relative_to(root)), service=g == "dtcatgard_Sr", drop=None,
                                            files={"model.pt": sha(d / "model.pt"), "record.json": sha(d / "record.json")},
                                            val=str((d / "val_predictions.csv").relative_to(root)),
                                            val_sha256=sha(d / "val_predictions.csv")))
        fz_path = root / C.FROZEN_MANIFEST
        fz_path.parent.mkdir(parents=True, exist_ok=True)
        fz_path.write_text(json.dumps(fm))
        # new models' validation predictions (only their hashes are read by the evaluation)
        models = {}
        for g, (d, service) in C.NEW_GROUPS.items():
            models[g] = []
            for k in range(3):
                sd = root / d / f"seed_{k:02d}"
                sd.mkdir(parents=True, exist_ok=True)
                (sd / "val_predictions.csv").write_text("id\n0\n")
                models[g].append(dict(dir=str(Path(d) / f"seed_{k:02d}"), service=service, val=f"{d}/seed_{k:02d}/val_predictions.csv",
                                      val_sha256=sha(sd / "val_predictions.csv"), files={}))
        thr = lambda a, b: {"0.01": a, "0.001": b}   # noqa: E731
        mt = dict(models={g: [dict(seed=k, d2xdev=thr(0.5, 0.8), old14=thr(0.45, 0.75), val_sha256=models[g][k]["val_sha256"])
                              for k in range(3)] for g in C.NEW_GROUPS})
        for g in C.FROZEN_GROUPS:
            mt["models"][g] = [dict(seed=k, own=thr(0.5, 0.85), d2xdev=thr(0.6, 0.9)) for k in range(3)]
        rt = dict(flood=dict(number=6, feature="svc_done_rate", table=[]), AP=rule_block(), AE="AP", NG="AP",
                  B=rule_block(), dev_set=dict(ticks_sha256="x"), p01b=dict(sha256="x"), old_union=dict(ticks_sha256="x"))
        w6a = dict(ensembles={"dtcatgard_Sr": w6_block("majority", 3), "dtcatgard_noSr": w6_block("mean", 3)})
        w6b = dict(ensembles={"dtcatgard_Sx": w6_block("median", 3), "dtcatgard_noSx": w6_block("mean", 3)})
        pc = dict(n_ap=32, dev_set=dict(ticks_sha256="x"), flood=dict(number=6))
        files = {}
        for key, rel, obj in (("rule_thresholds", C.RULE_THRESHOLDS, rt), ("model_thresholds", C.MODEL_THRESHOLDS, mt),
                              ("w6_a", C.W6_A, w6a), ("w6_b", C.W6_B, w6b), ("power_check", C.POWER_CHECK, pc)):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(obj))
            files[key] = dict(file=rel, sha256=sha(p), values=obj)
        scen = {rd: sha(Path(rd) / "scenario.jsonl") for b in built.values() for rd in b["dirs"]}
        (Path(built["AP"]["dirs"][0]) / "attacks").mkdir(exist_ok=True)
        (Path(built["AP"]["dirs"][0]) / "attacks" / "ep001_h2_0.csv").write_text(
            "Seconds,Closed,Pending,Connected,Service Available\n0,0,10,0,1\n")
        stand = C.stand_hashes([rd for b in built.values() for rd in b["dirs"]])
        import d2x_freeze as F
        man = dict(hypotheses=F.HYPOTHESES, models=models, references={"random": dict(file=C.FROZEN_MANIFEST, sha256=sha(fz_path), record_sha256={
            g: [e["files"]["record.json"] for e in fm["models"][g]] for g in C.FROZEN_GROUPS})}, wave2=None,
            datasets={f"d2xfresh_{b}": dict(dir=v["dir"], files={f: sha(root / v["dir"] / f) for f in ("ticks.npz", "meta.json")})
                      for b, v in built.items()}, scenario_sha256=scen, stand_inputs=list(C.STAND_INPUTS),
            stand_sha256=stand, **files)
        (root / C.FREEZE).parent.mkdir(parents=True, exist_ok=True)
        (root / C.FREEZE).write_text(json.dumps(man))
        yield dict(root=root, seeds=seeds)
    finally:
        C.ROOT, C.NEW_SEEDS = old_root, old_seeds


# ------------------------------------------------------------------------------------------------ the shared module
def test_constants():
    assert C.VAL_RUNS_X == ("r2304", "r2307", "r2308", "r2309", "r2316", "r2320", "r2323", "r2324")
    assert len(C.VAL_RUNS_ALL) == 22 and len(set(C.VAL_RUNS_ALL)) == 22
    assert C.window_horizon() == (20, 3)
    for k in C.ATTACK_KINDS:
        assert k in VARIANTS
    for k in C.LOADS:
        assert f"DDoS:{k}" not in VARIANTS and f"Flash:{k}" not in VARIANTS
    assert C.feature_of(2) == "svc_reading" and C.feature_of(8) == "svc_last_recv_ms"
    assert sum(len(v) for v in C.FRESH_SEEDS.values()) == 32 + 32 + 12 + 12


def test_valid_ends_and_runs_match_dt_catgard():
    from dt_catgard.data.store import TickDataset
    from dt_catgard.data.windows import val_run_split, valid_ends
    rng = np.random.default_rng(3)
    run_id = np.repeat(np.arange(5), rng.integers(30, 60, 5)).astype(np.int32)
    n = len(run_id)
    ds = TickDataset(node_x=np.zeros((n, 1, 16), np.float32), node_mask=np.ones((n, 1, 16), bool),
                     edge_x=np.zeros((n, 1, 9), np.float32), edge_mask=np.ones((n, 1, 9), bool),
                     freshness=np.ones(n, np.float32), labels=np.zeros(n, np.int64), run_id=run_id,
                     tick=np.concatenate([np.arange((run_id == r).sum()) for r in range(5)]).astype(np.int32),
                     edge_index=np.zeros((2, 1), np.int64), meta=dict(run_dirs=[f"/x/r{100 + r}" for r in range(5)]))
    assert np.array_equal(C.valid_ends(run_id, 20, 3), valid_ends(ds, 20, 3))
    light = C.Light(Path("."), run_id, ds.tick, ds.labels, np.zeros(n, np.int16), None, None, [], ds.meta)
    want = val_run_split(ds, 20, 3, ["r101", "r103"]).val
    assert np.array_equal(C.ends_of_runs(light, ["r101", "r103"]), want)
    with pytest.raises(SystemExit):
        C.ends_of_runs(light, ["r999"])


def test_clean_normal_windows(tmp_path):
    t0 = 1000.0
    ev = [dict(event="run_start", t=t0), dict(event="attack_start", t=t0 + 10.0, id=1, attacker=["h1"], victim="h2",
                                                params=dict(kind="http_flood"), **{"class": "DDoS"}),
          dict(event="attack_end", t=t0 + 14.0, id=1, **{"class": "DDoS"}),
          dict(event="flash_start", t=t0 + 30.0, server="h3", clients=["h1"], params=dict(kind="flash_httperf")),
          dict(event="flash_end", t=t0 + 33.0), dict(event="run_end", t=t0 + 60.0)]
    rd = tmp_path / "r1"
    rd.mkdir()
    (rd / "scenario.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev))
    n = 600
    te = t0 + (np.arange(n) + 1) * 0.1
    lab = ((te >= t0 + 10) & (te < t0 + 14)).astype(np.int64)
    ds = C.Light(tmp_path, np.zeros(n, np.int32), np.arange(n, dtype=np.int32), lab, lab.astype(np.int16), None, None,
                 [], dict(run_dirs=[str(rd)]))
    w = C.Windows(ds, C.ends_of_runs(ds))
    clean = w.clean_normal
    e = w.te
    # a window touching the attack or the load, or ending within 5 s after either, is not clean
    for lo, hi in ((10.0, 14.0), (30.0, 33.0)):
        touch = (e >= t0 + lo) & (e - 1.9 < t0 + hi + 1e-9)
        assert not clean[touch].any()
        assert not clean[(e >= t0 + hi) & (e < t0 + hi + 5.0)].any()
    assert clean[(e >= t0 + 20.0) & (e < t0 + 29.0)].all()
    assert clean[(e >= t0 + 38.1) & (e < t0 + 60.0)].all()
    # windows ending at 10.0-11.9 contain attack ticks (whose ends lie in [10, 14)) but at least one window in
    # [t0 + 2.0, t0 + 10) ends before the attack: those are clean
    assert clean[(e >= t0 + 2.0) & (e < t0 + 10.0 - 1e-9)].all()
    loads = w.loads(["flash_httperf"])
    assert np.array_equal(loads, (e >= t0 + 30.0) & (e < t0 + 33.0))


def test_common_q_and_majority_q():
    rng = np.random.default_rng(0)
    s = [rng.exponential(1, 5000), rng.integers(0, 4, 5000).astype(float), rng.normal(0, 1, 5000)]
    ref = np.ones(5000, bool)
    q, thr, sh = C.common_q(s, ref, 0.01)
    assert sh <= 0.01
    hit = np.zeros(5000, bool)
    for x, t in zip(s, thr):
        hit |= x > t
    assert hit.mean() == sh
    q2 = q - 1e-6                     # just below q the cap is broken (q is the smallest)
    thr2 = [np.quantile(x, q2) for x in s]
    hit2 = np.zeros(5000, bool)
    for x, t in zip(s, thr2):
        hit2 |= x > t
    assert hit2.mean() > 0.01 or q2 < 0
    S = rng.normal(0, 1, (10, 3000))
    normal = np.ones(3000, bool)
    q, thr, sh = C.majority_q(S, normal, 0.01)
    assert sh <= 0.01 and np.array_equal(C.majority_alarm(S, thr), C.majority_alarm(S, thr))
    assert abs(C.majority_alarm(S, thr).mean() - sh) < 1e-12
    thr2 = [np.quantile(x, q - 1e-6) for x in S]
    assert C.majority_alarm(S, thr2).mean() > 0.01


def test_flood_selection_ties_to_smaller_number():
    n = 400
    lab = np.zeros(n, np.int64)
    var = np.zeros(n, np.int16)
    lab[300:] = 1
    var[300:] = VARIANTS.index("DDoS:http_flood")
    x = np.zeros((n, 6, 14), np.float32)
    x[:300, :, :] = np.random.default_rng(1).uniform(0, 1, (300, 6, 14))
    x[300:, 0, 5] = 50          # No. 6 above its 0.99 quantile on every flood window
    x[300:, 0, 2] = 50          # No. 3 too: the tie goes to the smaller number
    ds = C.Light(Path("."), np.zeros(n, np.int32), np.arange(n, dtype=np.int32), lab, var, x, np.ones_like(x, bool),
                 HOSTS, {})
    best, rows = C.flood_selection(ds, np.arange(20, n - 3))
    assert best == 3 and len(rows) == 14 and rows[2]["share"] == 1.0 and rows[5]["share"] == 1.0


def test_binomial_cp_holm_and_bootstrap_match_d2_eval():
    from scipy.stats import binom
    import d2_eval as E
    assert C.binom_greater(23, 32) == pytest.approx(binom.sf(22, 32, 0.5))
    assert C.clopper_pearson(0, 10)[0] == 0.0 and C.clopper_pearson(10, 10)[1] == 1.0
    lo, hi = C.clopper_pearson(5, 10)
    assert lo == pytest.approx(0.187086, abs=1e-5) and hi == pytest.approx(0.812914, abs=1e-5)
    ps = {"a": 0.01, "b": 0.04, "c": 0.03}
    assert C.holm(ps) == E.holm(ps) == {"a": 0.03, "b": 0.06, "c": 0.06}
    rr1, (s1,) = C.draws(np.random.default_rng(9), 30, 200, (10,))
    rr2, (s2,) = E.draws(np.random.default_rng(9), 30, 200, (10,))
    assert np.array_equal(rr1, rr2) and np.array_equal(s1, s2)
    M = np.random.default_rng(8).random((10, 30))
    assert np.array_equal(C.boot_mean(M, rr1, s1), E.boot_mean(M, rr2, s2))
    rng = np.random.default_rng(5)
    A = rng.random((10, 30))
    B = rng.random((10, 30))
    A[:, 3] = np.nan
    r1 = C.single(A, np.random.default_rng(0), 500)
    r2 = E.single(A, np.random.default_rng(0), 500)
    assert (r1["value"], r1["lo"], r1["hi"], r1["runs"]) == (r2["value"], r2["lo"], r2["hi"], r2["runs"])
    c1 = C.compare(A, B, np.random.default_rng(0), 500)
    point, reps, n = E.compare(A, B, np.random.default_rng(0), 500)
    assert c1["delta"] == point and c1["runs"] == n and np.array_equal(c1["reps"], reps)


def test_share_matrix_matches_run_matrix():
    import d2_eval as E
    rng = np.random.default_rng(2)
    n = 2000
    df = pd.DataFrame(dict(id=np.arange(n), run=np.repeat([0, 2, 5, 7], 500), y_true=rng.integers(0, 2, n),
                           variant=rng.choice([0, VARIANTS.index("DDoS:sht_slowread")], n), p_0=rng.random(n)))
    df.loc[df.y_true == 0, "variant"] = 0
    runs = np.unique(df["run"])
    thr = [{0.01: 0.4}]
    want = E.run_matrix([df], thr, ["DDoS:sht_slowread"], 0.01, runs)
    mask = (df["y_true"].to_numpy() != 0) & (df["variant"].to_numpy() == VARIANTS.index("DDoS:sht_slowread"))
    got = C.share_matrix([(1 - df["p_0"].to_numpy()) > 0.4], mask, df["run"].to_numpy(), runs)
    assert np.allclose(got, want, equal_nan=True)


def test_ensemble_mean_matches_d2r_eval():
    rng = np.random.default_rng(4)
    p0 = rng.random((10, 100))
    want = 1.0 - np.mean([p0[k] for k in range(10)], axis=0)       # d2r_eval.ensemble: mean of the p_0 columns
    assert np.array_equal(C.ens_score(p0, "mean"), want)
    assert np.allclose(C.ens_score(p0, "median"), 1.0 - np.median(p0, axis=0))


# ------------------------------------------------------------------------------------------------ W6, power
def test_w6_grid_selection():
    import d2x_w6 as W
    rng = np.random.default_rng(7)
    n = 20000
    y = np.zeros(n, int)
    var = np.zeros(n, int)
    y[:2000] = 1
    var[:1000] = VARIANTS.index("DDoS:sht_slowread")
    var[1000:2000] = VARIANTS.index("DDoS:slow_http")
    vals = []
    for k in range(10):
        p0 = np.clip(0.95 + rng.normal(0, 0.02, n), 0, 1)
        # seeds 0-5 find slow read, seeds 6-9 do not, and two of them put it on top of the normal scores: the mean
        # blurs, the majority keeps it
        p0[:1000] = 0.2 if k < 6 else 0.99
        p0[1000:2000] = 0.3
        vals.append(pd.DataFrame(dict(id=np.arange(n), run=0, y_true=y, p_0=p0, variant=var)))
    g = W.grid(vals)
    assert set(g["points"]) == {"mean", "median", "majority"}
    for r in g["points"].values():
        for lv in ("0.01", "0.001"):
            assert r[lv]["val_fpr"] <= float(lv) + 1e-12
    crit = g["criterion"]["values"]
    best = max(crit, key=lambda r: (crit[r], -("mean", "median", "majority").index(r)))
    assert g["criterion"]["best"] == best
    if crit[best] - crit["mean"] >= 0.005:
        assert g["selected"] == best
    else:
        assert g["selected"] == "mean"
    # a grid where nothing beats the mean by 0.5 p.p. keeps the mean
    same = [v.assign(p_0=np.where(v["y_true"] == 1, 0.1, v["p_0"])) for v in vals]
    assert W.grid(same)["selected"] == "mean"


def test_power_rule():
    import d2x_power as Pw
    assert Pw.power(0.0, 32) > Pw.power(0.2, 32)
    assert Pw.power(0.2, 48) > Pw.power(0.2, 32)
    from scipy.stats import norm
    se = np.sqrt((0.1 / np.sqrt(40)) ** 2 + (0.0041 * np.sqrt(96 / 40)) ** 2)
    assert Pw.power(0.1, 40) == pytest.approx(norm.cdf(0.10 / se - norm.ppf(0.975)))


# ------------------------------------------------------------------------------------------------ technical runs
def test_slowhttptest_csv_and_first_rule(tmp_path):
    import d2x_trial_check as T
    p = tmp_path / "ep003_h2_0.csv"
    p.write_text("Seconds,Closed,Pending,Connected,Service Available\n0,0,10,0,1\n1,0,20,80,1\n2,5,0,95,0\n")
    st = T.slowhttptest_csv(p)
    assert list(st["connected"]) == [0, 80, 95] and list(st["serviceavailable"]) == [1, 1, 0]
    ep = dict(id=3, attackers=["h2"], params=dict(conns=100, procs=1, proc_conns=100),
              measured={"h2_0": dict(fd_limit_hit=False, exit_status="Hit test time limit")})
    (tmp_path / "attacks").mkdir()
    p.rename(tmp_path / "attacks" / p.name)
    r = T.slowhttptest_episode(tmp_path, ep)
    assert r["files"] == 1 and r["opened_all"] and r["connected_max"] == 95 and r["available_share"] == pytest.approx(2 / 3)
    ep["params"]["proc_conns"] = 200
    assert not T.slowhttptest_episode(tmp_path, ep)["opened_all"]
    # the first injected rule restored from its OVS duration
    ips = {"h1": "10.0.0.1", "h2": "10.0.0.2"}
    e = dict(kind="PolicyViolation:acl_bypass", attackers=["h1"], params=dict(priority=40000, server="h2"))
    t_change = 100.0
    row = [{"ipv4_src": "10.0.0.1", "ipv4_dst": "10.0.0.2"}, 40000, 0, 0, 0, 0, 0, 0, 0, 0]
    polls = []
    for t_req in (100.3, 100.6):
        dur = t_req - (t_change + 0.01)
        r = list(row)
        r[5], r[6] = int(dur), int(round((dur - int(dur)) * 1e9))
        polls.append((t_req, t_req + 0.002, [r]))
    fr = T.first_rule(polls, e, ips, t_change)
    assert fr["status"] == "restored" and fr["within"]
    fr = T.first_rule(polls, e, ips, t_change + 0.02)          # installed before the recorded change
    assert not fr["within"]
    assert T.first_rule([], e, ips, t_change)["status"] == "not_found"


def test_trial_checks_of_loads(tmp_path):
    import d2x_trial_check as T
    t0, ev = scenario(2399, "AP", 0)
    rd = tmp_path / "r2399"
    rd.mkdir()
    (rd / "scenario.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev))
    rows = T.crowd_rows(rd, "AP")
    by = {r["form"]: r for r in rows}
    assert by["flash_saturating"]["saturating"] and by["flash_saturating"]["ok"]
    assert not by["flash_sessions"]["saturating"] and by["flash_sessions"]["ok"]
    assert T.crowd_rows(rd, "NG")[-1]["ok"] is None              # saturation recorded, not required on AE and NG
    sc = T.slow_client_rows(rd)
    assert sc[0]["ok"] and sc[0]["at_rate_share"] == 1.0
    # httperf: answers 2xx are the successes, its connreset (keep-alive closed by the server, request sent again) is
    # not a failure; the realistic crowd's connect errors are
    cnt = T.crowd_counts({"httperf_h1_0": dict(requests=990, errors=5, connreset=80, sent=1075, status_2xx=990),
                          "httperf_h1_1": dict(error="no summary")})
    assert cnt["requests"] == 990 and cnt["errors"] == 5 and cnt["connreset"] == 80 and cnt["no_summary"] == 1
    assert cnt["requests"] / (cnt["requests"] + cnt["errors"]) >= 0.99
    cnt = T.crowd_counts({"flash_h2": dict(requests=100, errors=1, connect_errors=2)})
    assert cnt["errors"] == 3 and cnt["sent"] is None
    assert T.grid_lateness_ms(1000.1234) == pytest.approx(23.4, abs=1e-6)


# ------------------------------------------------------------------------------------------------ evaluation
def test_evaluation_end_to_end(tree):
    import d2x_eval as V
    root = tree["root"]
    fz = C.load_json(C.FREEZE)
    V.verify(fz)
    rt, mt = C.load_json(C.RULE_THRESHOLDS), C.load_json(C.MODEL_THRESHOLDS)
    w6 = dict(a=C.load_json(C.W6_A), b=C.load_json(C.W6_B))
    brs = {b: V.load_branch(b, fz, rt, mt, w6, root / C.PRED) for b in C.BRANCHES}
    assert set(brs["B"].dets) >= {"ens_dtcatgard_Sr_mean", "ens_dtcatgard_Sr_majority", "ens_dtcatgard_noSr_mean"}
    assert set(brs["AP"].dets) >= {"ens_dtcatgard_Sx_mean", "ens_dtcatgard_Sx_median"}
    assert "b0.01" in brs["AP"].dets["n2"].alarms and "b0.01" not in brs["B"].dets["n2"].alarms
    n_boot = 200
    rng = np.random.default_rng(0)
    conf = V.confirmatory(brs, rng, n_boot)
    # the request journals are read once per branch: W1 and D1 share the rows
    assert brs["AP"].harm is not None and V.harm_rows(brs["AP"]) is brs["AP"].harm
    # W1: harm in every episode of the three kinds (4 runs): p = 1 / 16, not significant
    for k in C.SHT:
        r = conf["W1"]["kinds"][k]
        assert r["episodes"] == 4 and r["harm"] == 4 and r["p"] == pytest.approx(1 / 16)
    assert not conf["W1"]["confirmed"]
    # W2: rule No. 2 above 1 on every window of the slow headers: T = 1, p = 1 / (1 + B)
    r = conf["W2"]["tests"]["AP|DDoS:sht_slowloris"]
    assert r["value"] == 1.0 and r["p"] == pytest.approx(1 / (1 + n_boot)) and r["rule"] == "n2"
    assert conf["W2"]["tests"]["B|DDoS:sht_slowread"]["rule"] == "n8"
    assert conf["W2"]["confirmed"]
    # the first draw is that of W2 (AP, sht_slowloris): the same interval from a fresh generator
    br = brs["AP"]
    again = C.single(V.mat(br.dets["n2"], "0.01", br.w.kind(["DDoS:sht_slowloris"]), br.w), np.random.default_rng(0), n_boot)
    assert (again["lo"], again["hi"]) == (r["lo"], r["hi"])
    assert all(conf["W3"]["tests"][k]["delta"] > 0 for k in C.SHT) and conf["W3"]["confirmed"]
    assert conf["W4"]["tested"] and conf["W4"]["R_eq"]["clean_fpr"] <= 0.01
    assert set(conf["W5"]["tests"]) == {"crowds", "slow_clients"}
    for g in ("crowds", "slow_clients"):
        assert conf["W5"]["tests"][g]["windows"] > 0
    # W5: group (b) in the non-inferiority form of deviation 3 (+10 p.p.); the declared form and the descriptive bar
    # of +5 p.p. from the same replicates; group (a) the same in both forms
    w5, w5d = conf["W5"]["tests"], conf["W5_as_declared"]["tests"]
    assert (w5["crowds"]["bar"], w5["slow_clients"]["bar"]) == (0.0, 0.10)
    assert w5d["crowds"]["p"] == w5["crowds"]["p"] and w5d["slow_clients"]["bar"] == 0.0
    assert w5["slow_clients"]["p"] <= w5d["slow_clients"]["p"] and "p_desc" not in w5["slow_clients"]
    assert w5["slow_clients"]["bar_desc"] == 0.05 and isinstance(w5["slow_clients"]["below_desc"], bool)
    assert set(conf["W5_as_declared"]) == {"tests", "confirmed", "not_tested"}
    desc = V.descriptive(brs, rng, n_boot)
    ap = desc["branches"]["AP"]
    assert ap["runs"] == 4 and 0 < ap["clean_normal_windows"] < ap["normal_windows"]
    # pooled: the 0.99 quantile (linear) leaves at most ceil(0.01 (n - 1)) of n clean windows above it, R at most 1 %
    eq = ap["detectors"]["dtcatgard_Sx"]["levels"]["eq1"]["fpr_clean"]["value"]
    assert eq <= 0.01 + 1.0 / ap["clean_normal_windows"]
    assert ap["detectors"]["R"]["levels"]["eq1"]["fpr_clean"]["value"] <= 0.01
    assert desc["W6"]["B"]["dtcatgard_Sr"]["selected"] == "majority"
    assert desc["W6"]["AP"]["dtcatgard_noSx"]["selected_minus_mean|DDoS:slow_http"]["same_rule"]
    w7 = desc["W7"]["tables"]["AP"]["dtcatgard_Sx"]["0.01"]
    assert set(w7) <= set(C.PV_KINDS) and w7
    for k, x in w7.items():
        assert x["found"]["value"] == 1.0
    assert desc["D9"]["AP"]["crowds"]["flash_saturating"] == dict(total=4, main=4, backup_success=0, backup_all_busy=0)
    assert desc["D1"]["AP"]["harm"]["DDoS:sht_slowread"]["harm"] == 4
    assert desc["D1"]["AP"]["queue_full"]["DDoS:sht_slowloris"]["mean_share"] == 1.0
    assert desc["D2"]["AP"]["DDoS:sht_slowloris"]["svc_reading"] > 0.99
    res = dict(confirmatory=conf, descriptive=desc, boot=n_boot)
    md = V.report(res)
    assert "W1" in md and "W5" in md and "W7" in md
    assert "Граница, п. п." in md and "Как объявлено (группа (б) с границей 0" in md and "с границей +5 п. п." in md
    assert "не проверялись" not in md
    json.dumps(res, default=C._jsonable)
    # group (b) without windows (as if its episode had been left out after the technical runs): not tested, Holm on
    # group (a) alone, W5 and W5 as declared not confirmed whatever group (a) gives; the report says so
    real = C.W5_GROUPS["slow_clients"]
    try:
        C.W5_GROUPS["slow_clients"] = ("no_such_load",)
        conf2 = V.confirmatory(brs, np.random.default_rng(0), n_boot)
    finally:
        C.W5_GROUPS["slow_clients"] = real
    for key in ("W5", "W5_as_declared"):
        assert conf2[key]["not_tested"] == ["slow_clients"] and not conf2[key]["confirmed"]
        assert conf2[key]["tests"]["crowds"]["p_holm"] == conf2[key]["tests"]["crowds"]["p"]
    md2 = V.report(dict(confirmatory=conf2, descriptive=desc, boot=n_boot))
    assert "**W5**: не подтверждена; не проверялись: slow_clients" in md2 and "группа (б) не проверялась" in md2


def test_p_below_and_p_above_count_replicates_on_the_bar_against_the_hypothesis():
    import d2x_eval as V
    reps = np.array([-0.2, -0.05, 0.0, 0.05, 0.1, 0.12])
    assert V.p_below(reps, 0.0, 6) == pytest.approx(5 / 7)
    assert V.p_below(reps, 0.05, 6) == pytest.approx(4 / 7)
    assert V.p_below(reps, 0.10, 6) == pytest.approx(3 / 7)
    assert V.p_above(reps, 0.0, 6) == pytest.approx(4 / 7)
    assert V.p_above(reps, 0.10, 6) == pytest.approx(6 / 7)
    # values equal in exact arithmetic but not in floating point count as on the bar
    assert 0.3 - 0.2 < 0.1 and V.p_below(np.array([0.3 - 0.2]), 0.10, 1) == 1.0
    assert 0.1 + 0.2 - 0.3 > 0 and V.p_above(np.array([0.1 + 0.2 - 0.3]), 0.0, 1) == 1.0
    assert V.p_below(np.array([0.1 - 1e-6]), 0.10, 1) == 0.5 and V.p_above(np.array([1e-6]), 0.0, 1) == 0.5


def test_a_family_needs_every_test_confirmed():
    import types
    import d2x_eval as V
    f = V.family({"crowds": {}, "slow_clients": {}}, {"crowds": 1e-4, "slow_clients": 2e-4})
    assert f["confirmed"] and f["not_tested"] == []
    f = V.family({"crowds": {}, "slow_clients": dict(tested=False)}, {"crowds": 1e-4})
    assert f["tests"]["crowds"]["confirmed"] and not f["confirmed"] and f["not_tested"] == ["slow_clients"]
    f = V.family({"crowds": {}, "slow_clients": {}}, {"crowds": 1e-4, "slow_clients": 0.5})
    assert not f["confirmed"]
    assert not V.family({}, {})["confirmed"]
    # W1: harm in 20 of 20 episodes of two kinds, the third kind without episodes: not confirmed
    harm = {k: [] for k in C.SERVICE_KINDS}
    for k in C.SHT[:2]:
        harm[k] = [dict(harm=True)] * 20
    w = V.w1(types.SimpleNamespace(harm=harm))
    assert all(w["kinds"][k]["confirmed"] for k in C.SHT[:2]) and w["not_tested"] == [C.SHT[2]] and not w["confirmed"]
    harm[C.SHT[2]] = [dict(harm=True)] * 20
    assert V.w1(types.SimpleNamespace(harm=harm))["confirmed"]


def test_w5_form_in_the_freeze_manifest_matches_the_evaluation():
    import d2x_eval as V
    import d2x_freeze as F
    h = F.HYPOTHESES["W5"]
    assert h["bars"] == C.W5_BARS == {"crowds": 0.0, "slow_clients": 0.10} and set(h["bars"]) == set(C.W5_GROUPS)
    assert h["bar_desc_b"] == C.W5B_BAR_DESC == 0.05 and h["holm"] == 2 and h["confirmed_when"] == "both"
    assert (F.HYPOTHESES["W2"]["bar"], F.HYPOTHESES["W4"]["margin"]) == (V.W2_BAR, V.NI_MARGIN)


def test_evaluation_refuses_changed_inputs(tree):
    import d2x_eval as V
    root = tree["root"]
    fz = C.load_json(C.FREEZE)
    rd = Path(fz["datasets"]["d2xfresh_AP"]["dir"])
    run = Path(C.load_json(rd / "meta.json")["run_dirs"][0])
    assert "traffic/req_h1.csv" in fz["stand_sha256"][str(run)] and "attacks/ep001_h2_0.csv" in fz["stand_sha256"][str(run)]
    # a threshold file, a request journal, a statistics file changed; a recorded file added; one removed
    for p in (root / C.RULE_THRESHOLDS, run / "traffic" / "req_h1.csv", run / "attacks" / "ep001_h2_0.csv"):
        keep = p.read_text()
        try:
            p.write_text(keep + " ")
            with pytest.raises(SystemExit):
                V.verify(fz)
        finally:
            p.write_text(keep)
    extra = run / "traffic" / "svcstatus_h1.jsonl"
    try:
        extra.write_text("{}\n")
        with pytest.raises(SystemExit):
            V.verify(fz)
    finally:
        extra.unlink()
    moved = run / "attacks" / "ep001_h2_0.csv"
    keep = moved.read_text()
    try:
        moved.unlink()
        with pytest.raises(SystemExit):
            V.verify(fz)
    finally:
        moved.write_text(keep)
    # a bar of the freeze manifest other than the one the evaluation applies (W5 (b) at 0, the W4 margin, W2)
    import copy
    for path, value in ((("W5", "bars", "slow_clients"), 0.0), (("W5", "bar_desc_b"), 0.1), (("W4", "margin"), -0.05),
                        (("W2", "bar"), 0.9), (("W5", "confirmed_when"), "any")):
        other = copy.deepcopy(fz)
        d = other["hypotheses"]
        for key in path[:-1]:
            d = d[key]
        d[path[-1]] = value
        with pytest.raises(SystemExit, match="bars of W2, W4 or W5"):
            V.verify(other)
    V.verify(fz)


def test_open_script_syntax():
    assert subprocess.run(["bash", "-n", str(SCRIPTS / "d2x_open.sh")]).returncode == 0


def test_out_path_refuses_other_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "ROOT", tmp_path)
    with pytest.raises(SystemExit):
        C.out_path(C.SUMMARY)
    assert C.out_path(C.SUMMARY, str(tmp_path)) == tmp_path / "summary.json"


# ------------------------------------------------------------------------------------------------ thresholds, power
@pytest.fixture()
def dev_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "ROOT", tmp_path)
    build_branch(tmp_path, "AP", list(C.VAL_SEEDS_X) + [2301, 2302, 2303, 2305], series="d2xdev", out=C.DEV_SET)
    build_branch(tmp_path, "B", [int(r[1:]) for r in C.VAL_RUNS_OLD], series="d2rdev", out=C.OLD_UNION)
    rules = {"n2": (1.0, 8.0), "n3": (0.0, 8.0), "n8": (1790.0, 2951.322), "n4_and_n8": ([256.0, 1790.0], [256.0, 2951.322])}
    p01b = dict(thresholds=dict(d2rdevu=dict(rules={k: dict(fpr1=dict(threshold=a, val_fpr=0.01),
                                                            fpr01=dict(threshold=b, val_fpr=0.001))
                                                    for k, (a, b) in rules.items()})))
    (tmp_path / C.P01B).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / C.P01B).write_text(json.dumps(p01b))
    return tmp_path


def test_rule_thresholds_and_power(dev_tree):
    import d2x_power as Pw
    import d2x_thresholds as T
    res = T.rules(str(dev_tree / "out"))
    assert res["flood"]["number"] == 6 and len(res["flood"]["table"]) == 14
    ap = res["AP"]
    assert set(ap) == {"n2", "n3", "n8", "n4_and_n8", "flood", "R"}
    for name in ("n2", "n8", "flood"):
        assert ap[name]["0.01"]["val_fpr"] <= 0.0101 and ap[name]["0.001"]["threshold"] >= ap[name]["0.01"]["threshold"]
    assert isinstance(ap["n4_and_n8"]["0.01"]["threshold"], list)
    assert res["B"]["n2"]["0.01"]["threshold"] == 1.0 and res["B"]["n8"]["0.001"]["threshold"] == 2951.322
    assert res["B"]["flood"]["numbers"] == [6] and "0.01" in res["B"]["flood"]
    assert res["AE"] == res["NG"] == "AP"
    out = json.loads((dev_tree / "out" / "rule_thresholds.json").read_text())
    assert out["flood"]["feature"] == "svc_done_rate"
    pc = Pw.compute(C.load_light(C.DEV_SET))
    assert pc["flood"]["number"] == 6 and pc["R"]["clean_fpr"] <= 0.01 and pc["runs"] == 12
    assert pc["n_ap"] in (32, 40, 48)
    for g in ("crowds", "slow_clients"):
        assert pc["groups"][g]["runs_with_windows"] == 12
        assert all(0 <= pc["groups"][g]["power"][str(n)] <= 1 for n in (32, 40, 48))


def test_rule_thresholds_refuse_other_p01b(dev_tree):
    import d2x_thresholds as T
    p = dev_tree / C.P01B
    d = json.loads(p.read_text())
    d["thresholds"]["d2rdevu"]["rules"]["n8"]["fpr1"]["threshold"] = 1700.0
    p.write_text(json.dumps(d))
    with pytest.raises(SystemExit):
        T.rules(str(dev_tree / "out"))


D2 = Path.home() / "DT-CATGARD-d2"


REPRO = r"""
import json, sys
sys.path.insert(0, sys.argv[1] + "/src"); sys.path.insert(0, sys.argv[1] + "/scripts")
import d2x_common as C
from pathlib import Path
C.ROOT = Path(sys.argv[2])
pub = json.loads((C.ROOT / C.P01B).read_text())["thresholds"]["d2rdevu"]
ds = C.load_light(C.OLD_UNION)
ends = C.ends_of_runs(ds, C.VAL_RUNS_OLD)
assert len(ends) == pub["val_windows"], (len(ends), pub["val_windows"])
normal = ds.labels[ends] == 0
assert int(normal.sum()) == pub["val_normal_windows"]
for rule, no in (("n2", 2), ("n3", 3), ("n8", 8)):
    q = C.quantile_thresholds(C.rule_score(ds, ends, no), normal)
    for lv, key in ((0.01, "fpr1"), (0.001, "fpr01")):
        assert q[lv] == pub["rules"][rule][key]["threshold"], (rule, lv, q[lv])
        hit = C.rule_alarm(ds, ends, rule, q[lv])
        assert abs(float(hit[normal].mean()) - pub["rules"][rule][key]["val_fpr"]) < 1e-12, (rule, lv)
t = pub["rules"]["n4_and_n8"]["fpr1"]["threshold"]
hit = C.rule_alarm(ds, ends, "n4_and_n8", t)
assert abs(float(hit[normal].mean()) - pub["rules"]["n4_and_n8"]["fpr1"]["val_fpr"]) < 1e-12
print("REPRODUCED")
"""


@pytest.mark.skipif(not (D2 / "data" / "d2rdevu_fig3_1" / "ticks.npz").exists(), reason="development data of the d2 tree")
def test_rule_code_reproduces_p01b_on_d2rdevu():
    """Read-only, development data: the rule scores and quantiles of d2x_common reproduce the published frozen
    thresholds of d2rdevu of post hoc wave 1 (p01b) and their validation FPR. In a fresh interpreter (no torch loaded by
    other tests: the arrays of d2rdevu need about 1 GB under the 4 GB limit of virtual memory)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("DTCG_") and k != "D2X_ROOT"}
    out = subprocess.run([sys.executable, "-I", "-c", REPRO, str(REPO), str(D2)], capture_output=True, text=True, env=env)
    assert out.returncode == 0 and "REPRODUCED" in out.stdout, out.stderr[-2000:]


def test_trial_check_run(tmp_path, monkeypatch):
    import d2x_trial_check as T
    monkeypatch.setattr(C, "ROOT", tmp_path)
    build_branch(tmp_path, "AP", [2399], series="d2xtrial", out="data/trial_AP")
    rd = tmp_path / "runs" / "stand" / "d2xtrial" / "AP" / "r2399"
    (rd / "check.json").write_text(json.dumps(dict(verdict="OK")))
    (rd / "svc_check.json").write_text(json.dumps(dict(verdict="PASS")))
    ev = C.events(rd)
    t_w = next(e["t"] for e in ev if e["event"] == "warmup_end")
    t_e = next(e["t"] for e in ev if e["event"] == "run_end")
    for h in HOSTS:
        recs = [dict(t=round(t, 3), open=1, header=0, header_gt_keepalive=0, busy=1, done_1s=3, p95_ms=2.0)
                for t in np.arange(t_w, t_e + 0.05, 0.1)]
        (rd / "traffic" / f"svcsrv_{h}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
        (rd / "traffic" / f"svcsrv_{h}_summary.json").write_text(json.dumps(dict(lag_ms=dict(p95=3.0))))
        (rd / "traffic" / f"svcstatus_{h}.jsonl").write_text(
            "".join(json.dumps(dict(t=float(t), status={})) + "\n" for t in np.arange(t_w, t_e, 1.0)))
        agent = [dict(t=round(t, 3), established=300 if h == "h1" else 2) for t in np.arange(t_w, t_e, 0.1)]
        (rd / "traffic" / f"svc_{h}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in agent))
    t0 = next(e["t"] for e in ev if e["event"] == "run_start")
    with open(rd / "traffic" / "req_h1.csv", "a") as fh:           # background GETs outside every episode + 30 s
        for t in np.arange(t0 + 175.0, t0 + 185.0, 0.5):
            fh.write(f"{t:.3f},10.0.0.2,1,12.0\n")
    rep = T.check_run(rd)
    ck = rep["checks"]
    assert rep["branch"] == "AP" and ck["record"]["ok"]
    assert ck["background"]["ok"] and ck["background"]["after_100th"] == "not recorded"
    assert ck["harm"]["required"] and ck["harm"]["ok"]                  # the slow attacks of the synthetic run harm
    assert not ck["slowhttptest"]["ok"]                                 # no statistics files in the synthetic run
    assert ck["crowds"]["ok"] and ck["slow_clients"]["ok"]
    pv = ck["policy"]["rows"]
    assert len(pv) == 1 and pv[0]["kind"] == "PolicyViolation:acl_tamper" and pv[0]["labels_ok"] and pv[0]["ok"]
    assert ck["collector"]["ok"] and all(h["lag_source"] == "summary lag_ms.p95" for h in ck["collector"]["hosts"].values())
    assert ck["status"]["ok"]
    assert not rep["ok"]
