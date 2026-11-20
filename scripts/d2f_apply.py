"""Application to d2ffresh of the models of the D2 series with flash crowds in training and of the frozen models of the D2
series (docs/article_d2/protocol_flash.md, section 5), once, by scripts/d2f_open.sh after the freeze commit. --variant S
runs with DTCG_SERVICE=1 (the models with the group Service), --variant noS without it. Every model file and validation
predictions are checked against their manifest, the data set against the freeze manifest. Predictions:
results/article_d2/flash/predictions/<group>/<k>.npz (new groups dtcatgard_Sf, dtcatgard_noSf; frozen groups by their
names), at the precision of the recorded validation predictions.

    DTCG_SERVICE=1 PYTHONPATH=src python scripts/d2f_apply.py --variant S [--device cuda]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
from d2_apply import sha256  # noqa: E402
from dt_catgard.article.apply import apply_model  # noqa: E402
from dt_catgard.article.fresh_eval import as_recorded  # noqa: E402
from dt_catgard.schema import SERVICE_ON  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("S", "noS"))
    ap.add_argument("--freeze", default="results/article_d2/flash/freeze/manifest.json")
    ap.add_argument("--out", default="results/article_d2/flash/predictions")
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args()
    if SERVICE_ON != (a.variant == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    fz = json.load(open(TREE / a.freeze))
    ref = fz["reference_models"]
    if sha256(TREE / ref["file"]) != ref["sha256"]:
        raise SystemExit(f"{ref['file']}: sha256 differs from the freeze manifest")
    groups = dict(fz["models"])
    groups.update(json.load(open(TREE / ref["file"]))["models"])
    ds = fz["datasets"]["d2ffresh"]
    for f, h in ds["files"].items():
        if sha256(TREE / ds["dir"] / f) != h:
            raise SystemExit(f"{ds['dir']}/{f}: sha256 differs from the freeze manifest")
    ref_records = fz.get("reference_record_sha256", {})
    for g, entries in groups.items():
        if any(e["service"] != (a.variant == "S") for e in entries):
            continue
        for k, e in enumerate(entries):
            d = Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]
            for f, h in e["files"].items():
                if sha256(d / f) != h:
                    raise SystemExit(f"{d / f}: sha256 differs from its manifest")
            if g in ref_records and sha256(d / "record.json") != ref_records[g][k]:
                raise SystemExit(f"{d / 'record.json'}: sha256 differs from the freeze manifest")
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            if sha256(vp) != e["val_sha256"]:
                raise SystemExit(f"{vp}: sha256 differs from its manifest")
            cache = TREE / a.out / g / f"{k:02d}.npz"
            if cache.exists():
                continue
            df = as_recorded(apply_model(str(d), str(TREE / ds["dir"]), None, a.device))
            cache.parent.mkdir(parents=True, exist_ok=True)
            part = cache.with_name(cache.stem + ".part.npz")
            np.savez_compressed(part, **{c: df[c].to_numpy() for c in df.columns})
            part.replace(cache)
            print(f"{time.strftime('%H:%M:%S')} d2ffresh {g} #{k}: {len(df)} windows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
