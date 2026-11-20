"""Article D2, series with flash crowds in training (docs/article_d2/protocol_flash.md, section 7, step 1): the plans of
d2fdev and d2ffresh and the flash crowd from half of the hosts."""
import importlib.util
import json
import os
import random
import sys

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
    names = ("traffic", "attacks", "run_scenario")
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


def test_plan_flash_dev(mods):
    R, A = mods["run_scenario"], mods["attacks"]
    for seed, i in ((1901, 0), (1912, 11), (1999, 98)):
        plan, kinds = R.plan_flash_dev(seed, i, 30.0)
        base_plan, base_kinds = R.plan_v2_weak(seed, i, 30.0)
        assert plan[:len(base_plan)] == base_plan and kinds[:len(base_kinds)] == base_kinds
        assert plan[len(base_plan):] == [(A.FLASH, 1410.0, 60.0), (A.FLASH, 1530.0, 60.0)]
        assert kinds[len(base_kinds):] == ["flash_crowd", "flash_crowd"]
        assert 1200.0 + 120.0 <= 1410.0 - 60.0 and 1530.0 + 60.0 + 60.0 == R.FLASH_DEV_RUN_S


def test_plan_flash_fresh(mods):
    R = mods["run_scenario"]
    orders = set()
    for seed in (2001, 2002, 2024, 2099):
        plan, kinds = R.plan_flash_fresh(seed, 30.0)
        order = list(R.FLASH_FRESH_EPISODES)
        random.Random(seed).shuffle(order)
        assert kinds == [k for _, k, _ in order] and len(plan) == 8
        t = 30.0
        for (cls, start, d), (c2, _, d2) in zip(plan, order):
            t += 60.0
            assert cls == c2 and abs(start - t) < 1e-6 and d == d2
            t += d
        assert abs(t + 60.0 - R.FLASH_FRESH_RUN_S) < 1e-6
        orders.add(tuple(kinds))
    assert len(orders) > 1


def test_flash_half(mods):
    A = mods["attacks"]
    inv = _inventory()
    hosts = set(inv["hosts"])
    for seed in range(40):
        full = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind="flash_crowd")
        half = A.plan_episode(A.FLASH, inv, random.Random(seed), 60.0, kind="flash_half")
        assert set(full.attackers) == hosts - {full.victim} and full.params["kind"] == "flash_crowd"
        assert half.victim == full.victim and half.params["rate_rps"] == full.params["rate_rps"]
        assert len(half.attackers) == 3 and set(half.attackers) < hosts - {half.victim}
        assert half.params["kind"] == "flash_half" and 100 <= half.params["rate_rps"] <= 600
