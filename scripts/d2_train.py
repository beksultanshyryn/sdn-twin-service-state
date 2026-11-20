"""Training of the models of article D2 on the development set d2dev (docs/article_d2/protocol_series.md, section 4).

Every job is one process with PYTHONPATH=src of this tree; the variant "with S" runs with DTCG_SERVICE=1 and its own
runs directory (the scaler of 30 node features), the variant "without S" without it:
  dtcatgard_noS, dtcatgard_S   DT-CATGARD, seeds 0-9           runs/article_d2/{noS,S}/d2dev_fig3_1/dtcatgard/seed_XX
  lowo_noS, lowo_S             DT-CATGARD without the four weak kinds (data.split.exclude_variants), seeds 0-4,
                               runs/article_d2/lowo_{noS,S}/d2dev_fig3_1/dtcatgard/seed_XX
  hgb_noS, hgb_S               gradient boosting on window aggregates, configuration 16 of the article's search
                               (results/article/search/hgb_full.json of the main repository), seeds 0-4, .../hgb_twin
  ae_S                         autoencoder on normal windows, inputs with S, parameters of the article's ae_twin
                               (its record.json), seeds 0-4, runs/article_d2/S/d2dev_fig3_1/ae_twin/seed_XX
The model and training blocks come from configs/d2_series.yaml. A job whose record.json exists is skipped (a rerun
resumes). GPU jobs run --gpu at a time, CPU jobs (gradient boosting) --cpu at a time, both queues together. Logs:
runs/article_d2/logs/<job>.log; a line per start and end in runs/article_d2/logs/train.log.

    python scripts/d2_train.py [--gpu 3] [--cpu 1] [--only dtcatgard_S hgb_S ...] [--dry]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
MAIN = Path.home() / "DT-CATGARD"
PY = str(MAIN / ".venv" / "bin" / "python")
CONFIG = "configs/d2_series.yaml"
DATASET = "d2dev_fig3_1"
WEAK = "[DDoS:slow_http,DDoS:http_flood,DDoS:reflection,DDoS:pulse]"
ROOT = "runs/article_d2"

TRAIN_ONE = """
import json, sys
from dt_catgard.config import load_config
from dt_catgard.training.runner import prepare
from dt_catgard.article.search import train_one
model, name, seed, runs_dir, conf = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], json.loads(sys.argv[5])
cfg = load_config("%s", {"paths.runs_dir": runs_dir, "train.save_models": True})
prep = prepare(cfg)
train_one(prep, model, conf, seed, name, cfg.train.epochs)
""" % CONFIG


def hgb_conf() -> dict:
    rows = json.load(open(MAIN / "results/article/search/hgb_full.json"))["rows"]
    sel = [r for r in rows if r.get("selected")]
    assert len(sel) == 1 and sel[0]["index"] == 16, "the article's selected configuration is number 16"
    return sel[0]["config"]


def ae_conf() -> dict:
    return json.load(open(MAIN / "runs/article/stand_v2_fig3_1/ae_twin/seed_00/record.json"))["params"]


def jobs():
    out = []
    for var in ("noS", "S"):
        for k in range(10):
            out.append(dict(group=f"dtcatgard_{var}", name=f"dtcatgard_{var}_s{k:02d}", gpu=True, service=var == "S",
                            done=f"{ROOT}/{var}/{DATASET}/dtcatgard/seed_{k:02d}/record.json",
                            argv=["-m", "dt_catgard", "train", "--config", CONFIG, "--seed-start", str(k), "--seeds", "1",
                                  "--set", f"paths.runs_dir={ROOT}/{var}"]))
    for var in ("noS", "S"):
        for k in range(5):
            out.append(dict(group=f"lowo_{var}", name=f"lowo_{var}_s{k:02d}", gpu=True, service=var == "S",
                            done=f"{ROOT}/lowo_{var}/{DATASET}/dtcatgard/seed_{k:02d}/record.json",
                            argv=["-m", "dt_catgard", "train", "--config", CONFIG, "--seed-start", str(k), "--seeds", "1",
                                  "--set", f"paths.runs_dir={ROOT}/lowo_{var}", f"data.split.exclude_variants={WEAK}"]))
    for var in ("noS", "S"):
        for k in range(5):
            out.append(dict(group=f"hgb_{var}", name=f"hgb_{var}_s{k:02d}", gpu=False, service=var == "S",
                            done=f"{ROOT}/{var}/{DATASET}/hgb_twin/seed_{k:02d}/record.json",
                            argv=["-c", TRAIN_ONE, "hgb", "hgb_twin", str(k), f"{ROOT}/{var}", json.dumps(hgb_conf())]))
    for k in range(5):
        out.append(dict(group="ae_S", name=f"ae_S_s{k:02d}", gpu=True, service=True,
                        done=f"{ROOT}/S/{DATASET}/ae_twin/seed_{k:02d}/record.json",
                        argv=["-c", TRAIN_ONE, "ae", "ae_twin", str(k), f"{ROOT}/S", json.dumps(ae_conf())]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpu", type=int, default=3)
    ap.add_argument("--cpu", type=int, default=1)
    ap.add_argument("--only", nargs="*", default=None, help="job groups, e.g. dtcatgard_S hgb_S")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    os.chdir(TREE)
    logs = Path(ROOT) / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs() if (a.only is None or j["group"] in a.only) and not Path(j["done"]).exists()]
    print(f"{len(todo)} jobs to run: " + ", ".join(sorted({j['group'] for j in todo})))
    if a.dry:
        for j in todo:
            print(("S   " if j["service"] else "noS ") + ("gpu " if j["gpu"] else "cpu ") + j["name"])
        return 0
    master = open(logs / "train.log", "a", encoding="utf-8")

    def note(msg):
        line = f"{time.strftime('%d.%m %H:%M:%S')} {msg}"
        print(line, flush=True)
        master.write(line + "\n")
        master.flush()

    running, failed = [], []
    queue = list(todo)
    while queue or running:
        for p, j, fh in list(running):
            if p.poll() is not None:
                fh.close()
                running.remove((p, j, fh))
                ok = p.returncode == 0 and Path(j["done"]).exists()
                note(f"{'done' if ok else 'FAILED'} {j['name']} (exit {p.returncode})")
                if not ok:
                    failed.append(j["name"])
        for kind, limit in (("gpu", a.gpu), ("cpu", a.cpu)):
            while limit > sum(1 for _, j, _ in running if j["gpu"] == (kind == "gpu")):
                nxt = next((j for j in queue if j["gpu"] == (kind == "gpu")), None)
                if nxt is None:
                    break
                queue.remove(nxt)
                env = dict(os.environ, PYTHONPATH=str(TREE / "src"))
                env.pop("DTCG_SERVICE", None)
                if nxt["service"]:
                    env["DTCG_SERVICE"] = "1"
                fh = open(logs / f"{nxt['name']}.log", "a", encoding="utf-8")
                p = subprocess.Popen([PY] + nxt["argv"], cwd=TREE, env=env, stdout=fh, stderr=subprocess.STDOUT)
                running.append((p, nxt, fh))
                note(f"start {nxt['name']} ({'S' if nxt['service'] else 'noS'}, {kind})")
        time.sleep(5)
    note(f"all jobs finished; failed: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
