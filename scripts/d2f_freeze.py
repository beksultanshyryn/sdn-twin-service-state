"""Freeze of the D2 series with flash crowds in training (docs/article_d2/protocol_flash.md, section 5): the manifest
results/article_d2/flash/freeze/manifest.json with the sha256 of the files of the new models (DT-CATGARD with and without
S trained with flash crowds, 10 seeds each) and their validation predictions, of the manifest of the frozen models of the
D2 series (bf28dd3, applied for comparison) and of the bases' thresholds, of the data sets d2fdevu and d2ffresh, of the
code, and the git head. Committed before scripts/d2f_open.sh.

    python scripts/d2f_freeze.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "scripts"))
from d2_freeze import sha256  # noqa: E402

R, D = "runs/article_d2/flash", "d2fdevu_fig3_1"
GROUPS = {"dtcatgard_Sf": (f"{R}/S/{D}/dtcatgard", True), "dtcatgard_noSf": (f"{R}/noS/{D}/dtcatgard", False)}
DATASETS = {"d2fdevu": "data/d2fdevu_fig3_1", "d2ffresh": "data/d2ffresh_fig3_1"}
REFERENCE = "results/article_d2/freeze/manifest.json"
THRESHOLDS = "results/article_d2/bases_thresholds.json"


def main() -> int:
    models = {}
    for g, (d, service) in GROUPS.items():
        models[g] = []
        for k in range(10):
            sd = TREE / d / f"seed_{k:02d}"
            for f in ("model.pt", "val_predictions.csv", "record.json"):
                if not (sd / f).exists():
                    raise SystemExit(f"missing {sd / f}: train every model first (scripts/d2f_train.py)")
            models[g].append(dict(dir=str(sd.relative_to(TREE)), service=service,
                                  files={"model.pt": sha256(sd / "model.pt"), "record.json": sha256(sd / "record.json")},
                                  val=str((sd / "val_predictions.csv").relative_to(TREE)),
                                  val_sha256=sha256(sd / "val_predictions.csv")))
    # code review 08.11: apply_model takes the scaler, temperature, epsilon and config from record.json, which the
    # manifest of the D2 series (bf28dd3) does not hash; record the frozen models' record.json as they are at this freeze
    ref_records = {}
    for g, entries in json.loads((TREE / REFERENCE).read_text())["models"].items():
        ref_records[g] = [sha256((Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]) / "record.json")
                          for e in entries]
    data = {}
    for name, d in DATASETS.items():
        p = TREE / d
        if not (p / "ticks.npz").exists():
            raise SystemExit(f"missing data set {p}")
        data[name] = dict(dir=d, files={f: sha256(p / f) for f in ("ticks.npz", "meta.json", "d2_build.json")})
    code = {}
    for pat in ("src/**/*.py", "scripts/d2*", "stand/scripts/d2_*", "configs/d2_*.yaml", "stand/mininet/*.py"):
        for p in sorted(TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                code[str(p.relative_to(TREE))] = sha256(p)
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol="docs/article_d2/protocol_flash.md (main, a3ef7ca)",
               models=models, reference_models=dict(file=REFERENCE, sha256=sha256(TREE / REFERENCE)),
               reference_record_sha256=ref_records,
               bases_thresholds=dict(file=THRESHOLDS, sha256=sha256(TREE / THRESHOLDS),
                                     values=json.loads((TREE / THRESHOLDS).read_text())),
               datasets=data, git_head_before_freeze_commit=head, code_sha256=code)
    out = TREE / "results/article_d2/flash/freeze/manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"{out}: {sum(len(v) for v in models.values())} new models, sha256 {sha256(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
