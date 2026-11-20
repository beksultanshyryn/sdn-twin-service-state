"""Article D2, series with flash crowds at random places (docs/article_d2/protocol_random.md, section 7, step 1): the plans
of d2rdev and d2rfresh, the sessions of the realistic flash crowd and of the mimicking attack, the pages of the bounded
server, the new attack kind and the feature drop of the ablation."""
import importlib.util
import json
import os
import random
import sys

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MN = os.path.join(REPO, "stand", "mininet")
SRC = os.path.join(REPO, "src")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(MN, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mods():
    sys.path.insert(0, MN)
    names = ("traffic", "attacks", "run_scenario", "attackgen", "flowgen")
    try:
        out = {n: _load(n) for n in names}
        yield out
    finally:
        sys.path.remove(MN)
        for n in names:
            sys.modules.pop(n, None)


def _inventory():
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.collector.inventory import build_inventory, topology_from_args
        return json.loads(json.dumps(build_inventory(topology_from_args("fig3_1"))))
    finally:
        sys.path.remove(SRC)


def test_plan_rdev(mods):
    R, A = mods["run_scenario"], mods["attacks"]
    first_third = 0
    for seed in range(2101, 2125):
        plan, kinds, length = R.plan_rdev(seed, seed - 2101, 30.0)
        base, base_kinds = R.plan_v2_weak(seed, seed - 2101, 30.0)
        assert len(plan) == len(base) + 3 and sorted(map(str, kinds)) == sorted(map(str, base_kinds + ["flash_crowd",
                                                                                                    "flash_crowd",
                                                                                                    A.SESSIONS_KIND]))
        t = 30.0
        for cls, start, d in plan:
            t += R.RANDOM_GAP_S
            assert abs(start - t) < 1e-3
            t += d
        assert abs(length - (t + R.RANDOM_GAP_S)) < 1e-3
        flash = [start for (cls, start, _) in plan if cls == A.FLASH]
        assert len(flash) == 3
        first_third += any(s < length / 3 for s in flash)
    assert first_third >= 6     # flash crowds are not kept at the end of the run


def test_plan_rfresh(mods):
    R, A = mods["run_scenario"], mods["attacks"]
    orders = set()
    for seed in (2201, 2202, 2296, 2299):
        plan, kinds, length = R.plan_rfresh(seed, 30.0)
        assert len(plan) == 10 and abs(length - R.RFRESH_RUN_S) < 1e-9
        assert sorted(kinds) == sorted(k for _, k, _ in R.RFRESH_EPISODES)
        orders.add(tuple(kinds))
    assert len(orders) > 1
    assert ("DDoS", A.MIMIC_KIND, 60.0) in R.RFRESH_EPISODES


def test_plan_sessions(mods):
    A = mods["attacks"]
    inv = _inventory()
    hosts = set(inv["hosts"])
    for seed in range(40):
        f = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind=A.SESSIONS_KIND)
        m = A.plan_episode("DDoS", inv, random.Random(seed), 60.0, kind=A.MIMIC_KIND)
        assert f.cls == A.FLASH and m.cls == "DDoS"
        for ep in (f, m):
            p = ep.params
            assert set(ep.attackers) == hosts - {ep.victim}
            assert 100 <= p["rate_rps"] <= 600 and 0.5 <= p["session_rate"] <= 2.0
            assert p["sessions_total"] == max(len(ep.attackers), round(p["rate_rps"] / p["session_rate"]))
            assert sum(p["sessions_by_client"]) == p["sessions_total"] and len(p["sessions_by_client"]) == len(ep.attackers)
            assert max(p["sessions_by_client"]) - min(p["sessions_by_client"]) <= 1
        assert f.params["paths"] == "zipf" and m.params["paths"] == "big"
        assert f.params["kind"] == A.SESSIONS_KIND and m.params["kind"] == A.MIMIC_KIND
        # the dense flash crowd draws as before
        a = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind="flash_crowd")
        b = A._plan_flash(inv, random.Random(seed), 60.0)
        assert a.params == b.params and a.victim == b.victim


def test_sessions_mode_and_pages(mods):
    G, F = mods["attackgen"], mods["flowgen"]
    a = G.parser().parse_args(["sessions", "--sessions", "5", "--rate", "1.5", "--paths", "big", "--dst", "10.0.0.1"])
    assert a.mode == "sessions" and a.sessions == 5 and a.paths == "big" and "sessions" in G.MODES
    assert F._page_of(b"GET /p2?u=1 HTTP/1.1\r\nHost: x\r\n\r\n").endswith(b"x" * 40000)
    assert F._page_of(b"GET /p2?u=1 HTTP/1.1\r\n").startswith(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
                                                             b"Content-Length: 40000")
    assert F._page_of(b"GET /index.html HTTP/1.1\r\n") is F._RESPONSE
    assert F._page_of(b"GET /?r=7 HTTP/1.1\r\n") is F._RESPONSE


def test_variant_and_drop(monkeypatch):
    sys.path.insert(0, SRC)
    try:
        from dt_catgard.data.store import TickDataset
        from dt_catgard.schema import EDGE_FEATURE_NAMES, NODE_FEATURE_NAMES, VARIANTS
        # append only: experiment [O] 1 appends its kinds after this one (tests/test_d2x_episodes.py)
        assert VARIANTS.index("DDoS:mimic_flood") == 24 and VARIANTS.index("DDoS:pulse_feint") == 23
        path = os.path.join(REPO, "data", "d2fdiag_orig_fig3_1")
        if not os.path.exists(os.path.join(path, "ticks.npz")):
            pytest.skip("diagnosis data set not built")
        monkeypatch.setenv("DTCG_DROP_FEATURES", "node:rule_age,edge:flow_duration")
        ds = TickDataset.load(path)
        j, e = NODE_FEATURE_NAMES.index("rule_age"), EDGE_FEATURE_NAMES.index("flow_duration")
        assert not ds.node_mask[:, :, j].any() and not np.any(ds.node_x[:, :, j])
        assert not ds.edge_mask[:, :, e].any() and not np.any(ds.edge_x[:, :, e])
        monkeypatch.setenv("DTCG_DROP_FEATURES", "node:no_such")
        with pytest.raises(ValueError):
            TickDataset.load(path)
    finally:
        sys.path.remove(SRC)
