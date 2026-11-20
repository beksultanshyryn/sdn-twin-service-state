"""Application of the frozen models of article D2 to the fresh series (docs/article_d2/protocol_series.md, section 7), run
once by scripts/d2_open.sh after the freeze commit. The variant decides the environment: --variant S runs with
DTCG_SERVICE=1 (the models with the group Service), --variant noS without it (the models without S and the 10 frozen
stock-server models). Every model file, its validation predictions and the files of the data set are
checked against the manifest. Predictions are kept as <out>/<group>/<k>.npz, at the precision of the recorded
validation predictions (article.fresh_eval.as_recorded), as for the stock-server models.

    DTCG_SERVICE=1 PYTHONPATH=src python scripts/d2_apply.py --variant S [--device cuda]
    PYTHONPATH=src python scripts/d2_apply.py --variant noS [--device cuda]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
from dt_catgard.article.apply import apply_model  # noqa: E402
from dt_catgard.article.fresh_eval import as_recorded  # noqa: E402
from dt_catgard.schema import SERVICE_ON  # noqa: E402


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("S", "noS"))
    ap.add_argument("--manifest", default="results/article_d2/freeze/manifest.json")
    ap.add_argument("--dataset", default="d2fresh")
    ap.add_argument("--out", default="results/article_d2/fresh/predictions")
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args()
    if SERVICE_ON != (a.variant == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    man = json.load(open(TREE / a.manifest))
    ds = man["datasets"][a.dataset]
    for f, h in ds["files"].items():
        if sha256(TREE / ds["dir"] / f) != h:
            raise SystemExit(f"{ds['dir']}/{f}: sha256 differs from the manifest")
    for g, entries in man["models"].items():
        if any(e["service"] != (a.variant == "S") for e in entries):
            continue
        for k, e in enumerate(entries):
            d = Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]
            for f, h in e["files"].items():
                if sha256(d / f) != h:
                    raise SystemExit(f"{d / f}: sha256 differs from the manifest")
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            if sha256(vp) != e["val_sha256"]:
                raise SystemExit(f"{vp}: sha256 differs from the manifest")
            cache = TREE / a.out / g / f"{k:02d}.npz"
            if cache.exists():
                continue
            df = as_recorded(apply_model(str(d), str(TREE / ds["dir"]), None, a.device))
            cache.parent.mkdir(parents=True, exist_ok=True)
            part = cache.with_name(cache.stem + ".part.npz")
            np.savez_compressed(part, **{c: df[c].to_numpy() for c in df.columns})
            part.replace(cache)
            print(f"{time.strftime('%H:%M:%S')} {g} #{k}: {len(df)} windows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
