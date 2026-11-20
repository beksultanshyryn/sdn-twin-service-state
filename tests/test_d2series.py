"""Article D2, series (docs/article_d2/protocol_series.md, section 8, step 1): the plan "v2 and two weak episodes", the
group Service behind DTCG_SERVICE (schema, data set store), the merge of channel S onto the ticks, the split by whole
runs and the record check of channel S."""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MN = os.path.join(REPO, "stand", "mininet")
SRC = os.path.join(REPO, "src")


def _load(name, folder):
    spec = importlib.util.spec_from_file_location(name, os.path.join(folder, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def scen():
    sys.path.insert(0, MN)
    names = ("traffic", "attacks", "run_scenario")
    try:
        out = {n: _load(n, MN) for n in names}
        assert "mininet" not in sys.modules
        yield out
    finally:
        sys.path.remove(MN)
        for n in names:
            sys.modules.pop(n, None)


def test_plan_v2_weak(scen):
    R, A = scen["run_scenario"], scen["attacks"]
    for seed, index in ((1401, 0), (1402, 1), (1503, 2), (1536, 35)):
        plan, kinds = R.plan_v2_weak(seed, index, 30.0)
        v2 = R.plan_run(900.0, 30.0, seed)
        assert plan[:len(v2)] == v2
        occ = {}
        for (cls, _, _), k in zip(v2, kinds):
            assert k == A.kind_for(cls, seed, occ.get(cls, 0))
            occ[cls] = occ.get(cls, 0) + 1
        w = R.WEAK_KINDS
        assert kinds[len(v2):] == [w[index % 4], w[(index + 1) % 4]]
        extra = plan[len(v2):]
        assert [p[0] for p in extra] == ["DDoS", "DDoS"] and [p[1] for p in extra] == [990.0, 1200.0]
        assert [p[2] for p in extra] == [120.0 if k == "slow_http" else 60.0 for k in kinds[len(v2):]]
        assert v2[-1][1] + v2[-1][2] <= 895.0 + 1e-6
        assert extra[0][1] + extra[0][2] + 90.0 <= extra[1][1] and extra[1][1] + extra[1][2] + 60.0 <= R.WEAK_RUN_S
    assert R.plan_v2_weak(1, 3, 30.0)[1][-2:] == ["pulse", "slow_http"]


def _py(code, service):
    env = dict(os.environ, PYTHONPATH=SRC)
    env.pop("DTCG_SERVICE", None)
    if service:
        env["DTCG_SERVICE"] = "1"
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120)
    return r


SCHEMA_PROBE = """
import json
from dt_catgard import schema as s
print(json.dumps(dict(n=s.N_NODE_FEATURES, x=s.NODE_X_IDX.tolist(), z=s.NODE_Z_IDX.tolist(),
                      flow=s.NODE_FLOW_ONLY_IDX.tolist(), heavy=s.NODE_HEAVY_TAILED.tolist(), groups=s.group_counts(),
                      on=s.SERVICE_ON, n_svc=s.N_SERVICE_FEATURES)))
"""


def test_schema_with_and_without_service():
    off = json.loads(_py(SCHEMA_PROBE, False).stdout)
    on = json.loads(_py(SCHEMA_PROBE, True).stdout)
    assert off["n"] == 16 and not off["on"] and "service" not in off["groups"]
    assert on["n"] == 30 and on["on"] and on["groups"]["service"] == 14
    assert on["x"] == off["x"] and on["flow"] == off["flow"]
    assert on["z"] == off["z"] + list(range(16, 30))
    assert on["heavy"] == off["heavy"] + [True] * 14
    assert {k: v for k, v in on["groups"].items() if k != "service"} == off["groups"]


def _tiny_dataset(store, n_ticks=40, n_runs=4, service=True):
    rng = np.random.default_rng(0)
    T, N, E = n_ticks * n_runs, 10, 3
    kw = dict(node_x=rng.normal(size=(T, N, 16)).astype(np.float32), node_mask=np.ones((T, N, 16), bool),
              edge_x=rng.normal(size=(T, E, 9)).astype(np.float32), edge_mask=np.ones((T, E, 9), bool),
              freshness=np.ones(T, np.float32), labels=np.zeros(T, np.int64),
              run_id=np.repeat(np.arange(n_runs), n_ticks).astype(np.int32),
              tick=np.tile(np.arange(n_ticks), n_runs).astype(np.int32), edge_index=np.zeros((2, E), np.int64),
              meta=dict(run_dirs=[f"/x/r{k + 1}" for k in range(n_runs)]))
    if service:
        kw.update(service_x=rng.normal(size=(T, N, 14)).astype(np.float32),
                  service_mask=rng.random((T, N, 14)) > 0.1)
    return store.TickDataset(**kw)


def test_store_keeps_service_apart(tmp_path):
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data import store
        ds = _tiny_dataset(store)
        ds.save(str(tmp_path / "d"))
        back = store.TickDataset.load(str(tmp_path / "d"))
        assert back.node_x.shape[-1] == 16 and back.fingerprint() == ds.fingerprint()
        assert np.array_equal(back.service_x, ds.service_x) and np.array_equal(back.service_mask, ds.service_mask)
        both = store.TickDataset.concat([back, back])
        assert both.service_x.shape[0] == 2 * ds.n_ticks
        with pytest.raises(ValueError):
            store.TickDataset.concat([back, _tiny_dataset(store, service=False)])
    finally:
        sys.path.remove(SRC)
    probe = f"""
import numpy as np
from dt_catgard.data.store import TickDataset
a = TickDataset.load({str(tmp_path / 'd')!r})
z = np.load({str(tmp_path / 'd' / 'ticks.npz')!r})
assert a.node_x.shape[-1] == 30
assert np.array_equal(a.node_x, np.concatenate([z['node_x'], z['service_x']], 2))
assert np.array_equal(a.node_mask, np.concatenate([z['node_mask'], z['service_mask']], 2))
try:
    a.save({str(tmp_path / 'e')!r})
    raise SystemExit('saved with DTCG_SERVICE')
except RuntimeError:
    pass
print('ok')
"""
    r = _py(probe, True)
    assert r.stdout.strip() == "ok", r.stderr


def _write(path, rows):
    with open(path, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def test_service_merge(tmp_path):
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data.stand import service_arrays
        from dt_catgard.schema import SERVICE_FEATURE_NAMES, Role
        (tmp_path / "traffic").mkdir()
        names = ["c0", "s1", "h1", "h2"]
        roles = [Role.CONTROLLER, Role.SWITCH, Role.HOST, Role.HOST]
        t = 1000.0 + 0.1 * np.arange(20)
        inc = {"TcpExt.ListenOverflows": 0, "TcpExt.ListenDrops": 0, "TcpExt.TCPTimeouts": 2, "Tcp.RetransSegs": 3,
               "Udp.NoPorts": 4, "Icmp.OutDestUnreachs": 5}
        agent = [dict(t=round(x, 3), states={"established": 7, "syn_recv": 1, "new_syn_recv": 2}, listen_queue=9,
                      listen_max=511, established=7, last_data_recv_p50_ms=None if k == 3 else 50.0,
                      last_data_recv_p90_ms=None, bytes_received_p50=120.0, bytes_received_p90=None,
                      inc=dict(inc, **({"Tcp.RetransSegs": None} if k == 4 else {}))) for k, x in enumerate(t)]
        agent[6] = {"t": round(t[6], 3), "error": "boom"}
        del agent[10:13]                                                   # a gap of 0.3 s
        server = [dict(t=round(x, 3), open=8, header=4, header_gt_keepalive=1, busy=6, done_1s=11,
                       p95_ms=None if k == 2 else 3.5) for k, x in enumerate(t)]
        for h in ("h1", "h2"):
            _write(tmp_path / "traffic" / f"svc_{h}.jsonl", agent)
            _write(tmp_path / "traffic" / f"svcsrv_{h}.jsonl", server)
        tick_end = t + 0.05
        x, m = service_arrays(tmp_path, names, roles, tick_end)
        col = {n: j for j, n in enumerate(SERVICE_FEATURE_NAMES)}
        assert x.shape == (20, 4, 14) and not m[:, :2].any()               # controller and switch: not applicable
        h = 2
        assert x[0, h, col["svc_half_open"]] == 3 and x[0, h, col["svc_busy"]] == 6 and x[0, h, col["tcp_retrans"]] == 3
        assert m[3, h, col["svc_last_recv_ms"]] and x[3, h, col["svc_last_recv_ms"]] == 0.0      # no connections -> 0
        assert m[2, h, col["svc_p95_ms"]] and x[2, h, col["svc_p95_ms"]] == 0.0
        assert not m[4, h, col["tcp_retrans"]] and m[4, h, col["tcp_timeouts"]]                  # increment missing
        assert not m[6, h, col["svc_established"]] and m[6, h, col["svc_busy"]]                  # agent error
        assert m[10, h, col["svc_established"]]                                                   # 0.15 s old
        assert not m[11, h, col["svc_established"]] and not m[12, h, col["svc_established"]]      # 0.25, 0.35 s
        assert m[13, h, col["svc_established"]] and m[11, h, col["svc_busy"]]
        assert service_arrays(tmp_path / "nothing", names, roles, tick_end) is None
    finally:
        sys.path.remove(SRC)


def test_val_run_split():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data import store
        from dt_catgard.data.windows import val_run_split
        ds = _tiny_dataset(store, service=False)
        sp = val_run_split(ds, window=5, horizon=2, val_runs=["r2", "r4"])
        run = ds.run_id
        assert set(run[sp.val]) == {1, 3} and set(run[sp.train]) == {0, 2}
        assert np.array_equal(sp.test, sp.val)
        for ends in (sp.train, sp.val):
            assert (run[ends - 4] == run[ends]).all() and (run[ends + 2] == run[ends]).all()
        with pytest.raises(ValueError):
            val_run_split(ds, 5, 2, ["r9"])
    finally:
        sys.path.remove(SRC)


# every field of a record of svcstate.py and of flowgen.ServerMetrics: since experiment [O] 1 (protocol_o1.md, section 2,
# item 10) the check counts a record only when the data set gets every feature of channel S from it
_AGENT_REC = dict(states={}, listen_queue=0, listen_max=511, established=0, last_data_recv_p50_ms=None,
                  last_data_recv_p90_ms=None, bytes_received_p50=None, bytes_received_p90=None,
                  inc={"TcpExt.ListenOverflows": 0, "TcpExt.ListenDrops": 0, "TcpExt.TCPTimeouts": 0, "Tcp.RetransSegs": 0,
                       "Udp.NoPorts": 0, "Icmp.OutDestUnreachs": 0})
_SERVER_REC = dict(open=0, header=0, header_gt_keepalive=0, busy=0, done_1s=0, p95_ms=None)


def test_svc_check(tmp_path):
    chk = _load("d2_svc_check", os.path.join(REPO, "stand", "scripts"))
    d = tmp_path / "r1"
    (d / "traffic").mkdir(parents=True)
    _write(d / "scenario.jsonl", [dict(t=100.0, event="run_start"), dict(t=110.0, event="warmup_end"),
                                  dict(t=130.0, event="run_end")])
    t = 110.0 + 0.1 * np.arange(201)
    for h in ("h1", "h2"):
        (d / "traffic" / f"sched_{h}.json").write_text("{}")
        _write(d / "traffic" / f"svc_{h}.jsonl", [dict(t=round(x, 3), **_AGENT_REC) for x in t])
        _write(d / "traffic" / f"svcsrv_{h}.jsonl", [dict(t=round(x, 3), **_SERVER_REC) for x in t])
    assert chk.check(str(d))["verdict"] == "PASS"
    _write(d / "traffic" / "svc_h2.jsonl", [dict(t=round(x, 3), **_AGENT_REC) if k % 50 else {"t": x, "error": "e"}
                                           for k, x in enumerate(t[:195])])
    rep = chk.check(str(d))
    assert rep["verdict"] == "FAIL" and rep["hosts"]["h2"]["agent"] < 0.99 and rep["hosts"]["h1"]["agent"] == 1.0
