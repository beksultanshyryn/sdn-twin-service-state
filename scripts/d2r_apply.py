"""Application of the frozen models to the fresh series d2rfresh of the D2 series with flash crowds at random places
(docs/article_d2/protocol_random.md, section 5), run by scripts/d2r_open.sh after the freeze commit: the new models
(DT-CATGARD with and without S, the ablation without the time features with DTCG_DROP_FEATURES), the frozen models of the
flash series and of the D2 series; every file is checked against its manifest first. Each model's predictions go to
results/article_d2/random/predictions/<group>/<k>.npz, at the precision of the recorded validation predictions.

    DTCG_SERVICE=1 PYTHONPATH=src python scripts/d2r_apply.py --variant S [--device cuda]
    PYTHONPATH=src python scripts/d2r_apply.py --variant noS [--device cuda]
"""
from __future__ import annotations

import argparse
import json
import os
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
from d2r_freeze import check_drop  # noqa: E402
from d2r_common import GROUPS  # noqa: E402


def entry_dir(e: dict) -> Path:
    return Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("S", "noS"))
    ap.add_argument("--freeze", default="results/article_d2/random/freeze/manifest.json")
    ap.add_argument("--out", default="results/article_d2/random/predictions")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--check-only", action="store_true", help="the checks of this variant only, nothing applied")
    a = ap.parse_args()
    if SERVICE_ON != (a.variant == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    if os.environ.get("DTCG_DROP_FEATURES"):
        raise SystemExit("run without DTCG_DROP_FEATURES: the ablation entries set it themselves")
    fz = json.load(open(TREE / a.freeze))
    groups, records = dict(fz["models"]), {}
    for name, ref in fz["references"].items():
        if sha256(TREE / ref["file"]) != ref["sha256"]:
            raise SystemExit(f"{ref['file']}: sha256 differs from the freeze manifest")
        for g, lst in json.load(open(TREE / ref["file"]))["models"].items():
            if g in groups:
                raise SystemExit(f"group {g} in two manifests")
            groups[g] = lst
            records[g] = ref["record_sha256"][g]
    ds = fz["datasets"]["d2rfresh"]
    for f, h in ds["files"].items():
        if sha256(TREE / ds["dir"] / f) != h:
            raise SystemExit(f"{ds['dir']}/{f}: sha256 differs from the freeze manifest")
    jobs = []
    for g, entries in groups.items():
        if any(e["service"] != (a.variant == "S") for e in entries):
            continue
        for k, e in enumerate(entries):
            d = entry_dir(e)
            for f, h in e["files"].items():
                if sha256(d / f) != h:
                    raise SystemExit(f"{d / f}: sha256 differs from its manifest")
            if g in records and sha256(d / "record.json") != records[g][k]:
                raise SystemExit(f"{d / 'record.json'}: sha256 differs from the freeze manifest")
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            if sha256(vp) != e["val_sha256"]:
                raise SystemExit(f"{vp}: sha256 differs from its manifest")
            if g in GROUPS:                  # the drop flag of the manifest against what the model saw in training
                check_drop(d, e.get("drop"))
            jobs.append((g, k, e, d))
    if a.check_only:
        print(f"{a.variant}: checks passed, {len(jobs)} models")
        return 0
    for g, k, e, d in jobs:
            cache = TREE / a.out / g / f"{k:02d}.npz"
            if cache.exists():
                continue
            if e.get("drop"):
                os.environ["DTCG_DROP_FEATURES"] = e["drop"]
            try:
                df = as_recorded(apply_model(str(d), str(TREE / ds["dir"]), None, a.device))
            finally:
                os.environ.pop("DTCG_DROP_FEATURES", None)
            cache.parent.mkdir(parents=True, exist_ok=True)
            part = cache.with_name(cache.stem + ".part.npz")
            np.savez_compressed(part, **{c: df[c].to_numpy() for c in df.columns})
            part.replace(cache)
            print(f"{time.strftime('%H:%M:%S')} d2rfresh {g} #{k}: {len(df)} windows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
