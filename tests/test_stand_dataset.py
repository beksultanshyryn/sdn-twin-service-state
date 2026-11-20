import json

import numpy as np

from dt_catgard.config import Config
from dt_catgard.data.stand import build_from_recording, labels_from_scenario
from dt_catgard.schema import CLASSES, N_EDGE_FEATURES, N_NODE_FEATURES
from dt_catgard.topology import Topology


def test_labels_from_scenario_intervals():
    events = [dict(event="run_start", t=100.0), dict(event="warmup_end", t=130.0),
              dict(event="attack_start", t=140.0, **{"class": "DDoS"}),
              dict(event="attack_end", t=150.0, **{"class": "DDoS"})]
    tick_end = 100.0 + 0.1 * np.arange(1, 600)
    lab = labels_from_scenario(events, tick_end)
    assert lab[(tick_end >= 140) & (tick_end < 150)].tolist() == [CLASSES.index("DDoS")] * int(
        ((tick_end >= 140) & (tick_end < 150)).sum())
    assert (lab[tick_end < 140] == 0).all() and (lab[tick_end >= 150] == 0).all()


def test_build_from_recording(tmp_path):
    topo = Topology.fig3_1()
    t0 = 1_700_000_000.0
    tel = tmp_path / "run.jsonl"
    with tel.open("w") as fh:
        for k in range(400):
            nv = np.ones((topo.n_nodes, N_NODE_FEATURES)).tolist()
            ev = np.ones((topo.n_edges, N_EDGE_FEATURES)).tolist()
            ev[0][0] = None
            fh.write(json.dumps(dict(seq=k, tick=k, timestamp=t0 + (k + 1) * 0.1, received_at=t0 + (k + 1) * 0.1 + 0.003,
                                     node_values=nv, edge_values=ev)) + "\n")
    sc = tmp_path / "scenario.jsonl"
    with sc.open("w") as fh:
        for e in (dict(event="run_start", t=t0), dict(event="warmup_end", t=t0 + 10.0),
                  dict(event="attack_start", t=t0 + 20.0, **{"class": "ControlPlaneFlood"}),
                  dict(event="attack_end", t=t0 + 30.0, **{"class": "ControlPlaneFlood"}),
                  dict(event="run_end", t=t0 + 40.0)):
            fh.write(json.dumps(e) + "\n")
    ds = build_from_recording(Config(), str(tel), str(sc), "fig3_1", str(tmp_path / "ds"), log=lambda *_: None)
    assert ds.n_ticks == 400 - 99            # ticks ending before warm-up end are dropped
    assert (ds.labels == CLASSES.index("ControlPlaneFlood")).sum() == 100
    assert ds.freshness.min() > 0.9


def _write_run(d, t0, delay_s=0.003, n=400, attack=("ControlPlaneFlood", 20.0, 30.0), end=True, bump=None):
    """A recorded run: n telemetry messages (all ones; `bump(k, nv, ev)` may change them) and a
    scenario log with one attack episode."""
    topo = Topology.fig3_1()
    d.mkdir(parents=True, exist_ok=True)
    with (d / "run.jsonl").open("w") as fh:
        for k in range(n):
            nv = np.ones((topo.n_nodes, N_NODE_FEATURES))
            ev = np.ones((topo.n_edges, N_EDGE_FEATURES))
            if bump is not None:
                bump(k, nv, ev)
            fh.write(json.dumps(dict(seq=k, tick=k, timestamp=t0 + (k + 1) * 0.1,
                                     received_at=t0 + (k + 1) * 0.1 + delay_s,
                                     node_values=nv.tolist(), edge_values=ev.tolist())) + "\n")
    cls, a, b = attack
    events = [dict(event="run_start", t=t0), dict(event="warmup_end", t=t0 + 10.0),
              dict(event="attack_start", t=t0 + a, **{"class": cls}), dict(event="attack_end", t=t0 + b, **{"class": cls})]
    if end:
        events.append(dict(event="run_end", t=t0 + 40.0))
    with (d / "scenario.jsonl").open("w") as fh:
        for e in events:
            fh.write(json.dumps(e) + "\n")


def test_check_recording_signature_and_deadline(tmp_path):
    from dt_catgard.data.check import check_recording
    from dt_catgard.schema import NODE_INDEX
    topo = Topology.fig3_1()
    ci = topo.index[topo.controller]
    t0 = 1_700_000_000.0

    def bump(k, nv, ev):        # Packet-In rate of the controller x5 during the attack (ticks 200..299)
        if 200 <= k < 300:
            nv[ci, NODE_INDEX["packet_in_rate"]] = 5.0

    _write_run(tmp_path / "ok", t0, bump=bump)
    rep = check_recording(Config(), str(tmp_path / "ok" / "run.jsonl"), str(tmp_path / "ok" / "scenario.jsonl"),
                          log=lambda *_: None)
    assert rep["verdict"] != "FAIL" and rep["twin"]["missing_share"] == 0.0
    assert rep["message_delay_ms"]["late_share"] == 0.0
    rows = {r["feature"]: r for r in rep["attack_signatures"]["ControlPlaneFlood"]}
    assert rows["packet_in_rate"]["moved"] and not rows["cpu_util"]["moved"]
    # every message 120 ms after its tick end: past the 50 ms deadline -> FAIL with the reason
    _write_run(tmp_path / "late", t0, delay_s=0.12)
    rep = check_recording(Config(), str(tmp_path / "late" / "run.jsonl"), str(tmp_path / "late" / "scenario.jsonl"),
                          log=lambda *_: None)
    assert rep["verdict"] == "FAIL" and rep["message_delay_ms"]["late_share"] == 1.0
    assert any("deadline" in e for e in rep["errors"])


def test_build_from_runs_skips_unusable_runs(tmp_path):
    from dt_catgard.data.stand import build_from_runs
    t0 = 1_700_000_000.0
    _write_run(tmp_path / "r01", t0)
    _write_run(tmp_path / "r02", t0 + 1000.0, attack=("DDoS", 15.0, 25.0))
    _write_run(tmp_path / "r03", t0 + 2000.0, end=False)                      # interrupted: no run_end
    _write_run(tmp_path / "r04", t0 + 3000.0)
    (tmp_path / "r04" / "check.json").write_text(json.dumps(dict(verdict="FAIL", errors=["x"])))
    logs = []
    ds = build_from_runs(Config(), str(tmp_path), "fig3_1", str(tmp_path / "ds"), log=logs.append)
    assert sorted(np.unique(ds.run_id).tolist()) == [0, 1]
    assert (ds.labels == CLASSES.index("DDoS")).sum() == 100
    assert any("r03" in m for m in logs) and any("r04" in m and "FAIL" in m for m in logs)
    ds = build_from_runs(Config(), str(tmp_path), "fig3_1", None, log=logs.append, include_failed=True)
    assert len(np.unique(ds.run_id)) == 3


def test_check_reports_broken_background_traffic(tmp_path):
    """Agents' stats next to the scenario log: almost all TCP flows failed -> FAIL with the reason."""
    from dt_catgard.data.check import check_recording, traffic_summary
    t0 = 1_700_000_000.0
    _write_run(tmp_path / "r", t0)
    tdir = tmp_path / "r" / "traffic"
    tdir.mkdir()
    (tdir / "stats_h1.json").write_text(json.dumps(dict(started={"tcp": 50, "http": 50, "udp": 10},
                                                        failed={"tcp": 49, "http": 50},
                                                        sent_bytes={"udp": 1000}, sink={"udp_bytes": 0})))
    tr = traffic_summary(str(tdir))
    assert tr["tcp_failed_share"] == 0.99 and tr["udp_delivered_share"] == 0.0
    rep = check_recording(Config(), str(tmp_path / "r" / "run.jsonl"), str(tmp_path / "r" / "scenario.jsonl"),
                          log=lambda *_: None)
    assert rep["verdict"] == "FAIL" and any("TCP / HTTP flows failed" in e for e in rep["errors"])


def test_check_expects_ddos_features_by_kind(tmp_path):
    """An ICMP flood from one host moves the packet rate only; a spoofed SYN flood the source entropy at
    the victim and the failed-handshake share, not the link rates (its packets, a new 5-tuple each, mostly
    stop at the ingress switch: no rule yet, Packet-In rate limit)."""
    from dt_catgard.data.check import check_recording
    t0 = 1_700_000_000.0
    for kind, want in (("icmp", ["packet_rate"]),
                       ("syn_spoof", ["src_entropy", "failed_handshake_share"])):
        d = tmp_path / kind
        _write_run(d, t0, attack=("DDoS", 20.0, 30.0))
        lines = [json.loads(x) for x in (d / "scenario.jsonl").read_text().splitlines()]
        for e in lines:
            if e["event"] == "attack_start":
                e.update(params={"kind": kind}, attacker=["h1"])
        (d / "scenario.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
        rep = check_recording(Config(), str(d / "run.jsonl"), str(d / "scenario.jsonl"), log=lambda *_: None)
        assert [r["feature"] for r in rep["attack_signatures"]["DDoS"]] == want


def test_prepare_holds_out_the_later_recordings(tmp_path):
    """data.split.test_from = "r03": runs r03 and later are the test part, r01-r02 train and validate."""
    from dt_catgard.config import load_config
    from dt_catgard.data.stand import build_from_runs
    from dt_catgard.training.runner import prepare
    t0 = 1_700_000_000.0
    for k in range(1, 5):
        _write_run(tmp_path / "s" / f"r{k:02d}", t0 + 1000.0 * k)
    build_from_runs(Config(), str(tmp_path / "s"), "fig3_1", str(tmp_path / "data" / "holdout"), log=lambda *_: None)
    cfg = load_config("configs/stand.yaml", {"paths.data_dir": str(tmp_path / "data"), "paths.runs_dir": str(tmp_path / "runs"),
                                             "data.dataset": "holdout", "data.split.test_from": "r03"})
    prep = prepare(cfg, log=lambda *_: None)
    sp = json.loads((prep.root / "common" / "split.json").read_text())
    assert [p.split("/")[-1] for p in sp["test_run_dirs"]] == ["r03", "r04"] and sp["test_from"] == "r03"
    assert set(prep.ds.run_id[prep.split.test].tolist()) == {2, 3}
    assert set(prep.ds.run_id[np.concatenate([prep.split.train, prep.split.val])].tolist()) == {0, 1}
