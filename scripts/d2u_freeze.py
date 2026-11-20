"""Freeze 2 of the D2 series with unseen variants (docs/article_d2/protocol_unseen.md, section 7): the models stay those of
freeze 1 (bf28dd3); this manifest, results/article_d2/unseen/freeze/manifest.json, records the sha256 of the manifest of
the models and of the bases' thresholds, of the files of the data sets d2u and d2s, of the code (src/, scripts/d2*,
stand/scripts/d2_*, stand/mininet, configs/d2_series.yaml), the git head, and the slow variants that passed the checks
before the series (they make the Holm family of U1). Committed (the commit of freeze 2) before scripts/d2u_open.sh.

    python scripts/d2u_freeze.py --u1 slow_post slow_read
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "scripts"))
from d2_freeze import sha256  # noqa: E402

DATASETS = {"d2u": "data/d2u_fig3_1", "d2s": "data/d2s_scaled_10x50"}
MODELS = "results/article_d2/freeze/manifest.json"
THRESHOLDS = "results/article_d2/bases_thresholds.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--u1", nargs="+", required=True, choices=("slow_post", "slow_read"),
                    help="slow variants that passed the checks of section 8")
    ap.add_argument("--out", default="results/article_d2/unseen/freeze/manifest.json")
    a = ap.parse_args()
    data = {}
    for name, d in DATASETS.items():
        p = TREE / d
        if not (p / "ticks.npz").exists():
            raise SystemExit(f"missing data set {p}")
        data[name] = dict(dir=d, files={f: sha256(p / f) for f in ("ticks.npz", "meta.json", "d2_build.json")})
    code = {}
    for pat in ("src/**/*.py", "scripts/d2*", "stand/scripts/d2_*", "configs/d2_series.yaml", "stand/mininet/*.py"):
        for p in sorted(TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                code[str(p.relative_to(TREE))] = sha256(p)
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"),
               protocol="docs/article_d2/protocol_unseen.md (main, 2506213)",
               models_manifest=dict(file=MODELS, sha256=sha256(TREE / MODELS)),
               bases_thresholds=dict(file=THRESHOLDS, sha256=sha256(TREE / THRESHOLDS),
                                     values=json.loads((TREE / THRESHOLDS).read_text())),
               datasets=data, u1_variants=list(a.u1), git_head_before_freeze_commit=head, code_sha256=code)
    out = TREE / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"{out}: data sets {list(data)}, U1 on {a.u1}, sha256 {sha256(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
