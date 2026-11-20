"""Training of the models of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md,
section 3): DT-CATGARD with S (DTCG_SERVICE=1, runs/article_d2/random/S) and without S (runs/article_d2/random/noS) on
the union d2rdevu_fig3_1, seeds 0-9 each, and the ablation with S without the five features that track the time of the
run (DTCG_DROP_FEATURES, runs/article_d2/random/S_notime, seeds 0-4); configs/d2_random.yaml. Each job is one process
with PYTHONPATH=src of this tree; a job whose record.json exists is skipped. --gpu jobs at a time. Logs:
runs/article_d2/random/logs/<job>.log and train.log.

    python scripts/d2r_train.py [--gpu 5] [--dry]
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
CONFIG = "configs/d2_random.yaml"
sys.path.insert(0, str(TREE / "scripts"))
from d2r_common import DATASET, DROP, ROOT  # noqa: E402


def jobs():
    out = []
    for var, sub, seeds, drop in (("noS", "noS", 10, None), ("S", "S", 10, None), ("S", "S_notime", 5, DROP)):
        for k in range(seeds):
            out.append(dict(name=f"dtcatgard_{sub}r_s{k:02d}" if drop is None else f"dtcatgard_Sr_notime_s{k:02d}",
                            service=var == "S", drop=drop,
                            done=f"{ROOT}/{sub}/{DATASET}/dtcatgard/seed_{k:02d}/record.json",
                            argv=["-m", "dt_catgard", "train", "--config", CONFIG, "--seed-start", str(k), "--seeds", "1",
                                  "--set", f"paths.runs_dir={ROOT}/{sub}"]))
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
            env.pop("DTCG_DROP_FEATURES", None)
            if nxt["service"]:
                env["DTCG_SERVICE"] = "1"
            if nxt["drop"]:
                env["DTCG_DROP_FEATURES"] = nxt["drop"]
            fh = open(logs / f"{nxt['name']}.log", "a", encoding="utf-8")
            running.append((subprocess.Popen([PY] + nxt["argv"], cwd=TREE, env=env, stdout=fh, stderr=subprocess.STDOUT),
                            nxt, fh))
            note(f"start {nxt['name']} ({'S' if nxt['service'] else 'noS'})")
        time.sleep(5)
    note(f"all jobs finished; failed: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
