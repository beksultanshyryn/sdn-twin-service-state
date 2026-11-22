"""[P] 11 of the post hoc plan of article D2 (scripts/d2p_11_agent_cost.py): the agent cost of a pair, the connections
from the agent's records, the summaries per series; the published pilot costs reproduced. Synthetic records, the pilot
and development runs only; run without DTCG_SERVICE."""
import glob
import json
import os
import sys

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    pytest.skip("the post hoc scripts run without DTCG_SERVICE and DTCG_DROP_FEATURES", allow_module_level=True)
for p in (os.path.join(REPO, "src"), os.path.join(REPO, "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
import d2p_11_agent_cost as A  # noqa: E402

# records of the testbed, outside git: present on the testbed machine, absent in a fresh checkout (CI)
def _pilot_run_complete(r: str) -> bool:
    """Every host of the pilot run has its agent summary and its records (six hosts of fig. 3.1)."""
    tr = os.path.join(REPO, "runs", "stand", "d2pilot", r, "traffic")
    return (len(glob.glob(os.path.join(tr, "svc_h?_summary.json"))) == 6
            and len(glob.glob(os.path.join(tr, "svc_h?.jsonl"))) == 6)


HAVE_PILOT = (all(_pilot_run_complete(r) for r in A.PILOT_RUNS)
              and os.path.exists(os.path.join(REPO, "results", "d2pilot", "summary.json")))
HAVE_D2DEV = os.path.exists(os.path.join(REPO, "data", "d2dev_fig3_1", "meta.json"))
HAVE_OUTSIDE = all(os.path.exists(str(p)) for p in A.OUTSIDE.values())


def fake_run(tmp_path, name, hosts):
    """A run directory with traffic/svc_<h>_summary.json and svc_<h>.jsonl; hosts: {h: (summary, [established])}."""
    tr = tmp_path / name / "traffic"
    tr.mkdir(parents=True)
    for h, (summ, est) in hosts.items():
        (tr / f"svc_{h}_summary.json").write_text(json.dumps(summ))
        lines = [json.dumps({"t": 1.0 + 0.1 * i, "states": {"established": e} if e else {}, "established": e})
                 for i, e in enumerate(est)]
        lines.insert(1, json.dumps({"t": 0.5, "error": "sock_diag"}))
        (tr / f"svc_{h}.jsonl").write_text("\n".join(lines) + "\n{\"t\": 9.9, \"stat")      # cut last line
    return tmp_path / name


def test_run_task_cost_and_connections(tmp_path):
    s1 = {"cpu_user_s": 1.0, "cpu_sys_s": 2.0, "wall_s": 100.0, "ticks": 1000, "errors": 1, "pid": 1}
    s2 = {"cpu_user_s": 0.5, "cpu_sys_s": 0.5, "wall_s": 50.0, "ticks": 500, "errors": 0, "pid": 2}
    d = fake_run(tmp_path, "r9001", {"h1": (s1, [0, 4, 6, 10]), "h10": (s2, [3, 3, 3])})
    rows, hashes = A.run_task(("x", str(d)))
    by = {r["host"]: r for r in rows}
    assert [r["host"] for r in rows] == ["h1", "h10"]
    assert by["h1"]["cpu_pct"] == A.P.agent_cost(str(d))["h1"]["cpu_pct"] == A.cpu_pct(s1) == 3.0
    assert by["h1"]["est_median"] == 5.0 and by["h1"]["est_peak"] == 10.0 and by["h1"]["records"] == 4
    assert by["h1"]["error_records"] == 1 and by["h1"]["unreadable_lines"] == 1
    assert by["h10"]["cpu_pct"] == 2.0 and by["h10"]["est_median"] == 3.0
    assert len(hashes) == 4


def test_weighted_median_equals_numpy():
    gen = np.random.default_rng(2)
    for _ in range(50):
        v = np.sort(gen.normal(size=gen.integers(1, 30)))
        w = gen.integers(0, 4, len(v))
        if w.sum() == 0:
            continue
        assert abs(A.weighted_median(v, w) - np.median(np.repeat(v, w))) < 1e-12


def test_describe_counts_and_intervals():
    gen = np.random.default_rng(4)
    rows = []
    for r in range(8):
        for h in range(6):
            est = float(gen.integers(10, 200))
            rows.append(dict(series="s", run=f"r{r}", host=f"h{h}", cpu_pct=1.5 + est / 100 + 0.1 * gen.normal(),
                             errors=0, unreadable_lines=0, est_median=est, est_peak=est * 2))
    d = A.describe(rows, np.random.default_rng(0), 500)
    cpu = np.array([r["cpu_pct"] for r in rows])
    assert d["pairs"] == 48 and d["runs"] == 8 and d["min"] == cpu.min() and d["max"] == cpu.max()
    assert d["median"]["value"] == float(np.median(cpu)) and d["above_3_pct"] == int((cpu > 3.0).sum())
    sp = d["spearman_cpu_est_median"]
    assert sp["value"] > 0.8 and sp["lo"] <= sp["value"] <= sp["hi"]


@pytest.mark.skipif(not HAVE_PILOT, reason="records of the pilot (runs/stand/d2pilot) not present")
def test_pilot_costs_reproduced():
    rows, _h = A.collect(("d2pilot",), True, 1)
    assert len(rows) == 30 and {r["run"] for r in rows} == set(A.PILOT_RUNS)
    chk = A.selfcheck(rows)
    assert chk.failed == 0 and chk.result()["compared"] == 5 * 7 + 1


@pytest.mark.skipif(not HAVE_D2DEV, reason="development data set d2dev not present")
def test_dev_series_runs_resolve_to_records():
    dirs = A.series_runs("d2dev", True)
    assert len(dirs) == 36 and dirs[0] == A.C.ROOT / "runs" / "stand" / "d2dev" / "r1401"
    with pytest.raises(SystemExit):
        A.series_runs("d2rfresh", True)


@pytest.mark.skipif(not HAVE_OUTSIDE, reason="check files of the pilot (d2pilot/check/a1.json, a2.json) not present")
def test_outside_mininet():
    out = A.outside_mininet()
    assert round(out["a1"]["cpu_pct"], 2) == 7.18 and round(out["a2"]["cpu_pct"], 2) == 1.73
