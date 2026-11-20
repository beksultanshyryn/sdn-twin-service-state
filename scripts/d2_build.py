"""Data set of a series of article D2 (docs/article_d2/protocol_series.md, sections 2 and 8; clarification 2 of the decision
log), with the pipeline of the v2 data set and of the earlier fresh sets (scripts/article_build_fresh.sh
of the main repository): every run's raw recording (snapshots.jsonl.gz) is replayed with the ideal collector timing
into runs/article_d2/replay/<series>/rNNNN/ (a copy of scenario.jsonl, a link to the run's traffic/ directory for
channel S, the replayed telemetry run_replay.jsonl, replay.log), checked with configs/stand_offline.yaml
(check_stand_offline_replay.json), and the data set is built from the replayed telemetry with configs/d2_series.yaml
(twin and telemetry blocks of configs/stand_offline.yaml). The recordings stay as they are.

Runs are the sub-directories rNNNN of the series directory, in seed order; runs moved aside by the runner
(rNNNN.incomplete_*, rNNNN.failed_*) are not runs of the series. A run enters when: run_end and no discard in its
scenario log, its check.json (the testbed's live check, as in v2) not FAIL, its svc_check.json PASS, and the check of
its replay not FAIL. Built without DTCG_SERVICE (the group Service kept apart, TickDataset.service_x); the meta lists the
runs (run_dirs, the replay directories) and a report d2_build.json is written next to the data set (runs in and out with
the reasons, share of ticks with the whole group present on every host).

    python scripts/d2_build.py runs/stand/d2dev data/d2dev_fig3_1 [--jobs 8] [--only r1401 r1402]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if os.environ.get("DTCG_SERVICE"):
    raise SystemExit("build the data set without DTCG_SERVICE")
TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
from dt_catgard.config import load_config  # noqa: E402
from dt_catgard.data.stand import build_from_recording  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402

PY = str(Path.home() / "DT-CATGARD" / ".venv" / "bin" / "python")
CHECK = "check_stand_offline_replay.json"


def live_verdict(d: Path):
    sc = d / "scenario.jsonl"
    if not (sc.exists() and (d / "snapshots.jsonl.gz").exists()):
        return "no scenario.jsonl / snapshots.jsonl.gz"
    kinds = {json.loads(x).get("event") for x in open(sc, encoding="utf-8") if x.strip()}
    if "discard" in kinds or "run_end" not in kinds:
        return "discarded" if "discard" in kinds else "no run_end"
    if not (d / "check.json").exists() or json.loads((d / "check.json").read_text()).get("verdict") == "FAIL":
        return "check.json missing or FAIL"
    if not (d / "svc_check.json").exists() or json.loads((d / "svc_check.json").read_text()).get("verdict") != "PASS":
        return "svc_check.json missing or not PASS"
    return None


def topology_of(run: Path) -> str:
    """Topology name of a run (fig3_1, scaled_10x50, ...) from its run_start; the D2 series with unseen variants
    adds 10 x 50 (docs/article_d2/protocol_unseen.md); fig3_1 runs are built as before."""
    for x in open(run / "scenario.jsonl", encoding="utf-8"):
        e = json.loads(x)
        if e.get("event") == "run_start":
            return str(e.get("topology") or "fig3_1")
    return "fig3_1"


def replay(src: Path, dst: Path) -> str:
    """Replay and check one run (skipped when its replay check exists); returns the verdict of the replay check."""
    if (dst / CHECK).exists():
        return json.loads((dst / CHECK).read_text()).get("verdict", "?")
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "scenario.jsonl", dst / "scenario.jsonl")
    (dst / "SOURCE.txt").write_text(str(src) + "\n")
    if not (dst / "traffic").exists():
        (dst / "traffic").symlink_to(src / "traffic", target_is_directory=True)
    env = dict(os.environ, PYTHONPATH=str(TREE / "src"))
    env.pop("DTCG_SERVICE", None)
    with open(dst / "replay.log", "w") as log:
        subprocess.run(["nice", "-n", "10", PY, "-m", "dt_catgard.collector.service", "--replay", str(src / "snapshots.jsonl.gz"),
                        "--out", str(dst / "run_replay.jsonl"), "--scenario", str(src / "scenario.jsonl"), "--topology", topology_of(src),
                        "--timestamp", "grid", "--replay-ideal-collector"], cwd=TREE, env=env, stdout=log, stderr=subprocess.STDOUT)
    with open(dst / CHECK.replace(".json", ".txt"), "w") as log:
        subprocess.run(["nice", "-n", "10", PY, "-m", "dt_catgard.cli", "check-run", "--config", "configs/stand_offline.yaml",
                        "--telemetry", str(dst / "run_replay.jsonl"), "--scenario", str(dst / "scenario.jsonl"),
                        "--topology", topology_of(src), "--out", str(dst / CHECK)], cwd=TREE, env=env, stdout=log,
                       stderr=subprocess.STDOUT)
    return json.loads((dst / CHECK).read_text()).get("verdict", "?") if (dst / CHECK).exists() else "no check"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("series")
    ap.add_argument("out")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--only", nargs="*", default=None, help="these runs only (a trial of the pipeline)")
    a = ap.parse_args()
    series, out = Path(a.series).resolve(), Path(a.out)
    rdir = TREE / "runs" / "article_d2" / "replay" / series.name
    runs = sorted((p for p in series.iterdir() if p.is_dir() and re.fullmatch(r"r\d{4}", p.name)), key=lambda p: p.name)
    if a.only:
        runs = [p for p in runs if p.name in a.only]
    aside = sorted(p.name for p in series.iterdir() if p.is_dir() and not re.fullmatch(r"r\d{4}", p.name))
    report = dict(series=str(series), replay_dir=str(rdir), runs_in=[], runs_out={}, moved_aside=aside, present={},
                  replay_verdicts={})
    ok = []
    for d in runs:
        why = live_verdict(d)
        if why:
            report["runs_out"][d.name] = why
            print(f"skip {d.name}: {why}")
        else:
            ok.append(d)
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        verdicts = dict(zip([d.name for d in ok], ex.map(lambda d: replay(d, rdir / d.name), ok)))
    report["replay_verdicts"] = verdicts
    cfg = load_config(str(TREE / "configs" / "d2_series.yaml"))
    parts = []
    for d in ok:
        if verdicts[d.name] not in ("OK", "CHECK"):
            report["runs_out"][d.name] = f"replay check {verdicts[d.name]}"
            print(f"skip {d.name}: replay check {verdicts[d.name]}")
            continue
        r = rdir / d.name
        ds = build_from_recording(cfg, str(r / "run_replay.jsonl"), str(r / "scenario.jsonl"), topology_of(d),
                                  log=lambda s: None)
        if ds.service_x is None:
            report["runs_out"][d.name] = "no channel S records"
            print(f"skip {d.name}: no channel S records")
            continue
        ds.run_id[:] = len(parts)
        ds.meta.update(run_dir=str(r))
        hosts = [i for i, n in enumerate(ds.meta["node_names"]) if n.startswith("h")]
        report["present"][d.name] = round(float(ds.service_mask[:, hosts, :].all(axis=2).mean()), 5)
        parts.append(ds)
        report["runs_in"].append(d.name)
        print(f"{d.name}: {ds.n_ticks} ticks, replay check {verdicts[d.name]}, group Service on all hosts in "
              f"{report['present'][d.name]:.4f} of them")
    if not parts:
        raise SystemExit(f"no run of {series} passed the checks")
    ds = TickDataset.concat(parts)
    ds.meta.update(source="stand", topology=parts[0].meta.get("topology", "fig3_1"), tick_ms=100,
                   run_dirs=[p.meta["run_dir"] for p in parts],
                   series=str(series), telemetry="run_replay.jsonl (ideal collector timing)",
                   config="configs/d2_series.yaml")
    ds.save(str(out))
    report.update(n_ticks=ds.n_ticks, fingerprint=ds.fingerprint(), class_counts=ds.class_counts())
    (out / "d2_build.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"saved {ds.n_ticks} ticks from {len(parts)} runs to {out}; out: {report['runs_out'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
