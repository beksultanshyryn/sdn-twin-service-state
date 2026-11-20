"""Training of the new models of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository,
section 6.1): DT-CATGARD with S (DTCG_SERVICE=1, runs/article_d2/o1/S) and without S (runs/article_d2/o1/noS) on the
union d2xdevu_fig3_1 (d2dev, d2rdev, d2xdev in this order; scripts/d2x_union.py), seeds 0-9 each; the pattern of
scripts/d2r_train.py. Configuration: configs/d2_random.yaml (the model, training, telemetry, twin and calibration blocks
of configs/stand_offline.yaml, as for the models of the D2, F and R series) with the data set, the 22 validation runs
(the 8 of d2xdev and the 14 of the fourth study, d2x_common.VAL_RUNS_ALL) and the runs directory set on the command line
(--set); record.json keeps the whole configuration, and scripts/d2x_freeze.py checks it. Temperature and epsilon come
from the validation part, as before. Each job is one process with PYTHONPATH=src of this tree; a job whose record.json
exists is skipped. --gpu jobs at a time. Logs: runs/article_d2/o1/logs/<job>.log and train.log.

GPU services as in the fourth study (protocol, section 5, conditions 1): before the first job rebooter.service, then
llama-server.service and rerank-server.service are stopped (a no-op when they are stopped already) and the times are
written to train.log; they are NOT started again here -- they stay stopped for the whole work of the series and
scripts/d2x_open.sh starts them at its very end. The free memory of the GPU is checked after the stop (at least
--min-free-mib). Refuses to start while a series of the testbed is being recorded.

    python scripts/d2x_train.py [--gpu 5] [--services stop|keep] [--dry]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402

PY = str(Path.home() / "DT-CATGARD" / ".venv" / "bin" / "python")
LOGS = f"{C.O1_RUNS}/logs"
SERVICES_FIRST = ("rebooter.service",)
SERVICES = ("llama-server.service", "rerank-server.service")
RECORDING = "d2x_run.sh|run_series.sh|stand/scripts/run_stand.sh|d2series_run.sh|d2u_run.sh|d2f_run.sh|d2r_run.sh"


def overrides(sub: str) -> list:
    return [f"data.dataset={C.UNION_NAME}", "data.split.val_runs=[" + ", ".join(C.VAL_RUNS_ALL) + "]",
            f"paths.runs_dir={C.O1_RUNS}/{sub}", f"paths.results_dir={C.OUT}"]


def jobs():
    out = []
    for group, (d, service) in C.NEW_GROUPS.items():
        sub = "S" if service else "noS"
        for k in range(C.NEW_SEEDS):
            out.append(dict(name=f"{group}_s{k:02d}", group=group, service=service,
                            done=f"{d}/seed_{k:02d}/record.json",
                            argv=["-m", "dt_catgard", "train", "--config", C.CONFIG, "--seed-start", str(k), "--seeds", "1",
                                  "--set", *overrides(sub)]))
    out.sort(key=lambda j: (j["service"], j["name"]))         # without S first, as in scripts/d2r_train.py
    return out


def gpu_free_mib() -> int:
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else 0


def stop_services(note) -> None:
    note("=== d2xtrain: остановка служб видеокарты")
    if subprocess.run(["sudo", "systemctl", "stop", *SERVICES_FIRST]).returncode == 0:
        note("rebooter.service остановлена")
    if subprocess.run(["sudo", "systemctl", "stop", *SERVICES]).returncode == 0:
        note("llama-server.service и rerank-server.service остановлены")
    time.sleep(5)
    used = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
                          capture_output=True, text=True).stdout.strip()
    note(f"видеокарта: {used}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpu", type=int, default=5)
    ap.add_argument("--services", choices=("stop", "keep"), default="stop",
                    help="stop: stop the GPU services first (never started again here); keep: leave them as they are")
    ap.add_argument("--min-free-mib", type=int, default=16000)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if C.ROOT != C.TREE.resolve():
        raise SystemExit("d2x_train.py trains in this tree only (D2X_ROOT must not be set)")
    os.chdir(C.TREE)
    todo = [j for j in jobs() if not Path(j["done"]).exists()]
    print(f"{len(todo)} jobs to run")
    if a.dry:
        for j in todo:
            print(("S   " if j["service"] else "noS ") + j["name"] + " " + " ".join(j["argv"]))
        return 0
    if subprocess.run(["pgrep", "-f", RECORDING], capture_output=True).returncode == 0:
        raise SystemExit("a series of the testbed is being recorded: training does not start")
    if not (C.TREE / C.UNION / "ticks.npz").exists():
        raise SystemExit(f"missing {C.UNION}: run scripts/d2x_union.py first")
    logs = Path(LOGS)
    logs.mkdir(parents=True, exist_ok=True)
    master = open(logs / "train.log", "a", encoding="utf-8")

    def note(msg):
        line = f"{time.strftime('%d.%m %H:%M:%S')} {msg}"
        print(line, flush=True)
        master.write(line + "\n")
        master.flush()

    if a.services == "stop":
        stop_services(note)
    free = gpu_free_mib()
    if free < a.min_free_mib:
        note(f"!!! видеопамять занята (свободно {free} МиБ < {a.min_free_mib}): обучение не начато")
        return 1
    running, failed, queue = [], [], list(todo)
    while queue or running:
        for p, j, fh in list(running):
            if p.poll() is not None:
                fh.close()
                running.remove((p, j, fh))
                ok = p.returncode == 0 and Path(j["done"]).exists()
                note(f"{'done' if ok else 'FAILED'} {j['name']} (exit {p.returncode})")
                if not ok:
                    failed.append(j["name"])
        while queue and len(running) < a.gpu:
            nxt = queue.pop(0)
            env = {k: v for k, v in os.environ.items() if not k.startswith("DTCG_SERVICE") and k != "DTCG_DROP_FEATURES"}
            env["PYTHONPATH"] = str(C.TREE / "src")
            if nxt["service"]:
                env["DTCG_SERVICE"] = "1"
            fh = open(logs / f"{nxt['name']}.log", "a", encoding="utf-8")
            running.append((subprocess.Popen([PY] + nxt["argv"], cwd=C.TREE, env=env, stdout=fh, stderr=subprocess.STDOUT),
                            nxt, fh))
            note(f"start {nxt['name']} ({'S' if nxt['service'] else 'noS'})")
        time.sleep(5)
    note(f"all jobs finished; failed: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
