"""Freeze of article D2 (docs/article_d2/protocol_series.md, section 7): the manifest results/article_d2/freeze/manifest.json
with the sha256 of every model file, its validation predictions and extra files, of the bases' thresholds, of the
files of the data sets d2dev and d2fresh, of the code (src/, scripts/d2_*, stand/scripts/d2_*, configs/d2_series.yaml)
and the git head. The fresh series is read here only for the sha256 of its files. The manifest is committed (the
freeze commit) before scripts/d2_open.sh, which refuses to run otherwise.

    python scripts/d2_freeze.py [--out results/article_d2/freeze/manifest.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
MAIN = Path.home() / "DT-CATGARD"
R = "runs/article_d2"
D = "d2dev_fig3_1"
# group: (directory of the seeds, number of seeds, model files, with S)
GROUPS = {
    "dtcatgard_S": (f"{R}/S/{D}/dtcatgard", 10, ["model.pt"], True),
    "dtcatgard_noS": (f"{R}/noS/{D}/dtcatgard", 10, ["model.pt"], False),
    "lowo_S": (f"{R}/lowo_S/{D}/dtcatgard", 5, ["model.pt"], True),
    "lowo_noS": (f"{R}/lowo_noS/{D}/dtcatgard", 5, ["model.pt"], False),
    "hgb_S": (f"{R}/S/{D}/hgb_twin", 5, ["model.pkl"], True),
    "hgb_noS": (f"{R}/noS/{D}/hgb_twin", 5, ["model.pkl"], False),
    "ae_S": (f"{R}/S/{D}/ae_twin", 5, ["model.pt", "ae_ref.npz"], True),
}
DATASETS = {"d2dev": "data/d2dev_fig3_1", "d2fresh": "data/d2fresh_fig3_1"}
THRESHOLDS = "results/article_d2/bases_thresholds.json"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/article_d2/freeze/manifest.json")
    a = ap.parse_args()
    models = {}
    for g, (d, n, files, service) in GROUPS.items():
        models[g] = []
        for k in range(n):
            sd = TREE / d / f"seed_{k:02d}"
            for f in files + ["val_predictions.csv", "record.json"]:
                if not (sd / f).exists():
                    raise SystemExit(f"missing {sd / f}: train every model first (scripts/d2_train.py)")
            models[g].append(dict(dir=str(sd.relative_to(TREE)), service=service,
                                  files={f: sha256(sd / f) for f in files}, val=str((sd / "val_predictions.csv").relative_to(TREE)),
                                  val_sha256=sha256(sd / "val_predictions.csv")))
    art = json.load(open(MAIN / "results/article/freeze/manifest.json"))["models"]["dtcatgard"]
    models["article"] = []
    for e in art:
        sd = MAIN / e["dir"]
        if sha256(sd / e["file"]) != e["sha256"]:
            raise SystemExit(f"{sd}: the frozen stock-server model changed")
        models["article"].append(dict(dir=str(sd), service=False, files={e["file"]: e["sha256"]}, val=str(MAIN / e["val"]),
                                      val_sha256=sha256(MAIN / e["val"])))
    data = {}
    for name, d in DATASETS.items():
        p = TREE / d
        if not (p / "ticks.npz").exists():
            raise SystemExit(f"missing data set {p}")
        data[name] = dict(dir=d, files={f: sha256(p / f) for f in ("ticks.npz", "meta.json", "d2_build.json")})
    code = {}
    for pat in ("src/**/*.py", "scripts/d2_*", "stand/scripts/d2_*", "configs/d2_series.yaml", "stand/mininet/*.py"):
        for p in sorted(TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                code[str(p.relative_to(TREE))] = sha256(p)
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    thr = TREE / THRESHOLDS
    man = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol="docs/article_d2/protocol_series.md (main, 6d9074b)",
               git_head_before_freeze_commit=head, models=models, datasets=data,
               bases_thresholds=dict(file=THRESHOLDS, sha256=sha256(thr), values=json.loads(thr.read_text())),
               code_sha256=code)
    out = TREE / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"{out}: {sum(len(v) for v in models.values())} models in {len(models)} groups, sha256 {sha256(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
