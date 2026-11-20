"""Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10): stand/scripts/o2_table.py on synthetic
measurements. Every cell in the table, the means over the repeats, the expectations E1-E7 with their bands, E5 against
the measured E1, E7 by the formula, both branches of the rule for the text, cells left out of the means, and the
refusals (cells of a pipeline check, no cells)."""
import importlib.util
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "stand", "scripts")


@pytest.fixture(scope="module")
def T():
    saved = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("o2_table", os.path.join(SCRIPTS, "o2_table.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules["o2_table"] = mod
        spec.loader.exec_module(mod)
        yield mod
    finally:
        sys.path[:] = saved
        for n in ("o2_table", "o2_agent"):
            sys.modules.pop(n, None)


def model_cost(part, place, n, hz, base, per_conn, other_conn):
    """% of a core: per sample base + per connection of the service port (other port: other_conn per connection)."""
    per = (base[part] + (per_conn if place == "service" else other_conn) * n)
    return hz * per


def synth(T, parts=("main", "netns"), base=None, per_conn=0.0004, other_conn=1e-6, collector="svcstate", check=0):
    """Cells as o2_measure.sh records them; the cost of the repeats is 0.99, 1.00 and 1.01 of the model, so the mean is
    the model; above one core the agent saturates and the rate falls in proportion."""
    base = base or {"main": 0.7, "netns": 0.15}
    cells = []
    for part in parts:
        for c in T.A.grid(part, (collector,)):
            cost = model_cost(part, c["placement"], c["n"], c["hz"], base, per_conn, other_conn)
            rate = c["hz"] if cost <= 100 else c["hz"] * 100.0 / cost
            k = 1.0 + 0.01 * (c["rep"] - 2)
            cells.append(dict(c, part=part, check=check, cost_pct=min(cost, 100.0) * k, achieved_hz=rate,
                              ticks=int(rate * 60),
                              errors=0, wall_s=60.0, est_pre=c["n"], est_post=c["n"],
                              records=dict(est_median=float(c["n"] if c["placement"] == "service" else 0)),
                              cost_summary_pct=min(cost, 100.0) * k + 0.05, machine_busy_pct=10.0,
                              load_pre=dict(load1=1.5), cell="r%d_n%d_%s_%s_f%d" % (c["rep"], c["n"], c["placement"],
                                                                                   collector, c["hz"])))
    return cells


def write_part(tmp_path, name, cells, T, describe="d2x"):
    d = tmp_path / name
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "cells.jsonl", "w") as fh:
        for c in cells:
            fh.write(json.dumps(c) + "\n")
    cond = dict(date="2026-11-17 10:00:00 +0500", host="test", cpu_model="cpu", cpus=32, governor="performance",
                kernel="6.17", sysctl={"net.ipv4.tcp_ehash_entries": "524288" if name == "main" else "4096",
                                       "net.core.somaxconn": "4096", "net.ipv4.ip_local_port_range": "32768 60999"},
                root_tcp_child_ehash_entries=0 if name == "main" else 4096, nofile=[1048576, 1048576],
                nginx="nginx version: nginx/1.24.0 (Ubuntu)",
                gpu=dict(gpus="RTX", processes=[], services={s: "inactive" for s in T.A.GPU_SERVICES}),
                code={"stand/mininet/svcstate.py": T.A.SVCSTATE_D2R_SHA256, "stand/mininet/srvext.py": None},
                svcstate_d2r=True, git=dict(describe=describe))
    (d / "conditions_start.json").write_text(json.dumps(cond))
    (d / "conditions_end.json").write_text(json.dumps(dict(cond, date="2026-11-17 13:00:00 +0500")))
    return str(d)


def by_id(rows):
    out = {}
    for r in rows:
        out.setdefault(r["id"], []).append(r)
    return out


def test_groups_and_expectations_in_the_band(T):
    cells = synth(T)
    res = T.build({"main": None, "netns": None})       # nothing on disk: inputs empty
    assert res["cells"] == []
    gs = T.groups(cells)
    assert len(gs) == 5 * 4 * 2 + 3 * 4
    g = next(g for g in gs if (g["part"], g["placement"], g["n"], g["hz"]) == ("main", "service", 10_000, 10))
    assert g["cells"] == g["usable"] == 3
    assert g["cost_pct"]["mean"] == pytest.approx(47.0) and g["cost_pct"]["min"] == pytest.approx(47.0 * 0.99)
    assert g["est_pre"]["min"] == 10_000 and g["agent_est"]["mean"] == 10_000
    assert g["cost_summary_pct"]["mean"] == pytest.approx(47.05)      # the cross-check only: E1-E7 use cost_pct
    ex = T.expectations(cells)
    assert len(ex) == 16 and all(r["in_band"] is True for r in ex), [(r["id"], r["n"], r["measured"]) for r in ex
                                                                      if not r["in_band"]]
    e = by_id(ex)
    assert e["E1"][0]["measured"]["mean"] == pytest.approx(7.0) and e["E1"][0]["measured"]["k"] == 6   # N = 0 pooled
    assert e["E2"][0]["measured"]["mean"] == pytest.approx(0.7)
    assert [r["measured"]["mean"] for r in e["E3"]] == pytest.approx([11.0, 47.0, 10 * 100 / 207, 10 * 100 / 407])
    assert [r["measure"] for r in e["E3"]] == ["cost_pct", "cost_pct", "achieved_hz", "achieved_hz"]
    assert [r["measured"]["mean"] for r in e["E4"]] == pytest.approx([4.7, 20.7, 40.7])
    assert [r["measured"]["mean"] for r in e["E5"]] == pytest.approx([0.01, 0.1, 0.5, 1.0])     # increments over E1
    assert e["E6"][0]["measured"]["mean"] == pytest.approx(1.5)
    assert [r["measured"]["mean"] for r in e["E7"]] == pytest.approx([5.5, 41.5])
    assert [r["by_formula"] for r in e["E7"]] == pytest.approx([11.0 - (7.0 - 1.5), 47.0 - (7.0 - 1.5)])


def test_rule_when_the_cost_is_high(T):
    rule = T.text_rule(synth(T))
    assert rule["e1_confirmed"] is True and rule["e1_pct"] == pytest.approx(7.0)
    assert rule["over_10_pct"] is True and rule["cost_10k_10hz_pct"] == pytest.approx(47.0)
    best = {(b["part"], b["placement"], b["n"]): b for b in rule["highest_hz"]}
    # main, service: N = 0 costs 0.7, 1.4, 3.5, 7 % at 1, 2, 5, 10 Hz; N = 10^3 1.1, 2.2, 5.5, 11 %;
    # above: > 3 % already at 1 Hz
    assert [best[("main", "service", n)]["highest_hz"] for n in T.A.N_GRID["main"]] == [2, 2, None, None, None]
    assert all(best[("main", "service", n)]["measured"] and best[("main", "service", n)]["rule"]
               for n in T.A.N_GRID["main"])
    assert best[("main", "other", 100_000)]["highest_hz"] == 2 and not best[("main", "other", 0)]["rule"]
    assert [best[("netns", "service", n)]["highest_hz"] for n in T.A.N_GRID["netns"]] == [10, 5, None]
    assert "подтверждается" in rule["statements"][0] and "около 7 % ядра" in rule["statements"][0]
    assert "выше 10 %" in rule["statements"][1] and "не годится" in rule["statements"][1]


def test_rule_when_the_cost_is_low_and_e1_fails(T):
    cells = synth(T, base={"main": 0.2, "netns": 0.15}, per_conn=3e-6)
    rule = T.text_rule(cells)
    assert rule["e1_confirmed"] is False and rule["e1_pct"] == pytest.approx(2.0)
    assert rule["over_10_pct"] is False and rule["cost_10k_10hz_pct"] == pytest.approx(2.3)
    assert "не подтверждается" in rule["statements"][0] and "не выше 10 %" in rule["statements"][1]
    best = {(b["part"], b["placement"], b["n"]): b["highest_hz"] for b in rule["highest_hz"]}
    # per sample 0.2 + 3e-6 N % of a core: at 10 Hz 2.0, 2.03, 2.3, 3.5, 5.0 %
    assert [best[("main", "service", n)] for n in T.A.N_GRID["main"]] == [10, 10, 10, 5, 5]
    e = by_id(T.expectations(cells))
    assert e["E1"][0]["in_band"] is False and e["E3"][1]["in_band"] is False


def test_missing_part_and_unusable_cells(T):
    cells = synth(T, parts=("main",))
    cells[0] = dict(cells[0], skipped="clients not ready", cost_pct=None)
    cells[1] = dict(cells[1], exception="RuntimeError('x')")
    e = by_id(T.expectations(cells))
    assert e["E6"][0]["measured"] is None and e["E6"][0]["in_band"] is None
    assert all(r["measured"] is None and r["by_formula"] is None for r in e["E7"])
    rule = T.text_rule(cells)
    assert not any(b["measured"] for b in rule["highest_hz"] if b["part"] == "netns")
    gs = T.groups(cells)
    first = next(g for g in gs if (g["part"], g["placement"], g["n"], g["hz"]) ==
                 (cells[0]["part"], cells[0]["placement"], cells[0]["n"], cells[0]["hz"]))
    assert first["cells"] == 3 and first["usable"] == 2


def test_main_writes_every_cell(tmp_path, T, capsys):
    main_cells, ns_cells = synth(T, parts=("main",)), synth(T, parts=("netns",))
    main_cells += synth(T, parts=("main",), collector="srvext")[:8]
    i = next(i for i, c in enumerate(main_cells) if (c["rep"], c["n"], c["placement"], c["hz"], c["collector"]) ==
             (1, 10_000, "service", 2, "svcstate"))
    main_cells[i] = dict(main_cells[i], skipped="clients not ready", cost_pct=None)
    out = tmp_path / "out"
    warned = "d2x\nwarning: unable to access '/root/.config/git/ignore': Permission denied"     # git under sudo
    rc = T.main(["--main", write_part(tmp_path, "main", main_cells, T), "--netns",
                 write_part(tmp_path, "netns", ns_cells, T, describe=warned), "--out", str(out)])
    assert rc == 0
    res = json.load(open(out / "summary.json"))
    md = open(out / "summary.md", encoding="utf-8").read()
    assert len(res["cells"]) == len(main_cells) + len(ns_cells) and set(res["meta"]["inputs"]) == {"main", "netns"}
    assert res["meta"]["check"] is False and len(res["expectations"]) == 16 and res["rule"]["over_10_pct"] is True
    section = md.split("## Все ячейки")[1]
    rows = [ln for ln in section.splitlines() if ln.startswith("| основная |") or ln.startswith("| sudo, 4096 |")]
    assert len(rows) == len(main_cells) + len(ns_cells)
    for token in ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "Правило для текста", "Сборщик srvext.py",
                  "Вне средних (пропущены или с исключением): 1", "clients not ready", "524288", "4096",
                  "как в метке d2r", "проверка конвейера"):
        assert (token in md) == (token != "проверка конвейера"), token
    assert "7,00 [6,93; 7,07]" in md                  # E1 with both placements pooled, decimal comma
    assert "| Код (git describe) | d2x | d2x |" in md and "warning" not in md   # one table row per condition
    assert "o2_table: %d cells" % len(res["cells"]) in capsys.readouterr().out


def test_refusals(tmp_path, T, capsys):
    cells = synth(T, parts=("main",), check=1)[:16]
    d = write_part(tmp_path, "check", cells, T)
    assert T.main(["--main", d, "--netns", "", "--out", str(tmp_path / "o")]) == 1          # check cells need --check
    assert T.main(["--check", "--main", d, "--netns", "", "--out", T.DEFAULT_OUT]) == 1     # never into results
    assert not os.path.exists(os.path.join(T.DEFAULT_OUT, "summary.md")) or \
        "проверка конвейера" not in open(os.path.join(T.DEFAULT_OUT, "summary.md"), encoding="utf-8").read()
    assert T.main(["--check", "--main", d, "--netns", "", "--out", str(tmp_path / "o")]) == 0
    md = open(tmp_path / "o" / "summary.md", encoding="utf-8").read()
    assert "проверка конвейера" in md and "не являются итогом" in md
    assert T.main(["--main", str(tmp_path / "none"), "--netns", "", "--out", str(tmp_path / "p")]) == 1
    capsys.readouterr()


def test_number_format(T):
    assert T.fnum(7.0) == "7,00" and T.fnum(None) == "—" and T.fnum(1.23456, 3) == "1,235"
    assert T.fstat(dict(mean=7.0, min=6.5, max=7.5, k=3)) == "7,00 [6,50; 7,50]"
    assert T.fstat(dict(mean=7.0, min=7.0, max=7.0, k=1)) == "7,00" and T.fstat(None) == "—"
    assert T.fn(100_000) == "100 000" and T.fn(0) == "0"
