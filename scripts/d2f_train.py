"""Training of the models of the D2 series with flash crowds in training (docs/article_d2/protocol_flash.md, section 3):
DT-CATGARD with S (DTCG_SERVICE=1, runs/article_d2/flash/S) and without S (runs/article_d2/flash/noS) on the union
d2fdevu_fig3_1, seeds 0-9 each, configs/d2_flash.yaml. Each job is one process with PYTHONPATH=src of this tree; a job
whose record.json exists is skipped. --gpu jobs at a time. Logs: runs/article_d2/flash/logs/<job>.log and train.log.

    python scripts/d2f_train.py [--gpu 5] [--dry]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
PY = str(Path.home() / "DT-CATGARD" / ".venv" / "bin" / "python")
CONFIG = "configs/d2_flash.yaml"
DATASET = "d2fdevu_fig3_1"
ROOT = "runs/article_d2/flash"


def jobs():
    out = []
    for var in ("noS", "S"):
        for k in range(10):
            out.append(dict(name=f"dtcatgard_{var}f_s{k:02d}", service=var == "S",
                            done=f"{ROOT}/{var}/{DATASET}/dtcatgard/seed_{k:02d}/record.json",
                            argv=["-m", "dt_catgard", "train", "--config", CONFIG, "--seed-start", str(k), "--seeds", "1",
                                  "--set", f"paths.runs_dir={ROOT}/{var}"]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpu", type=int, default=5)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    os.chdir(TREE)
    logs = Path(ROOT) / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs() if not Path(j["done"]).exists()]
    print(f"{len(todo)} jobs to run")
    if a.dry:
        for j in todo:
            print(("S   " if j["service"] else "noS ") + j["name"])
        return 0
    master = open(logs / "train.log", "a", encoding="utf-8")

    def note(msg):
        line = f"{time.strftime('%d.%m %H:%M:%S')} {msg}"
        print(line, flush=True)
        master.write(line + "\n")
        master.flush()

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
            env = dict(os.environ, PYTHONPATH=str(TREE / "src"))
            env.pop("DTCG_SERVICE", None)
            if nxt["service"]:
                env["DTCG_SERVICE"] = "1"
            fh = open(logs / f"{nxt['name']}.log", "a", encoding="utf-8")
            running.append((subprocess.Popen([PY] + nxt["argv"], cwd=TREE, env=env, stdout=fh, stderr=subprocess.STDOUT),
                            nxt, fh))
            note(f"start {nxt['name']} ({'S' if nxt['service'] else 'noS'})")
        time.sleep(5)
    note(f"all jobs finished; failed: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
