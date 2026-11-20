"""Application of the frozen models of the D2 series (manifest bf28dd3, results/article_d2/freeze/manifest.json) to the data
sets of the series with unseen variants (docs/article_d2/protocol_unseen.md, section 7), run once by scripts/d2u_open.sh
after the commit of freeze 2. --variant S runs with DTCG_SERVICE=1 (models with the group Service), --variant noS without
it. Every model file and its validation predictions are checked against the manifest of the models, the files of the
data set against the manifest of freeze 2. Predictions: <out>/<dataset>/<group>/<k>.npz, at the precision of the recorded
validation predictions (article.fresh_eval.as_recorded), as in the D2 series.

    DTCG_SERVICE=1 PYTHONPATH=src python scripts/d2u_apply.py --variant S --dataset d2u [--device cuda]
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

# deviation 3 of the series (decision log, 07.11): the boosting and the autoencoder take a vector of the statistics of
# every node of a window, whose length is tied to the 10 nodes of fig3_1 (970 features; 6610 at 10 x 50), so they are
# not applied to another topology; the graph models are
NOT_TRANSFERABLE = {"d2s": ("hgb_S", "hgb_noS", "ae_S")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("S", "noS"))
    ap.add_argument("--dataset", required=True, choices=("d2u", "d2s"))
    ap.add_argument("--models", default="results/article_d2/freeze/manifest.json")
    ap.add_argument("--freeze", default="results/article_d2/unseen/freeze/manifest.json")
    ap.add_argument("--out", default="results/article_d2/unseen/predictions")
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args()
    if SERVICE_ON != (a.variant == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    fz = json.load(open(TREE / a.freeze))
    if sha256(TREE / a.models) != fz["models_manifest"]["sha256"]:
        raise SystemExit(f"{a.models}: sha256 differs from the one recorded by freeze 2")
    man = json.load(open(TREE / a.models))
    ds = fz["datasets"][a.dataset]
    for f, h in ds["files"].items():
        if sha256(TREE / ds["dir"] / f) != h:
            raise SystemExit(f"{ds['dir']}/{f}: sha256 differs from freeze 2")
    for g, entries in man["models"].items():
        if any(e["service"] != (a.variant == "S") for e in entries):
            continue
        if g in NOT_TRANSFERABLE.get(a.dataset, ()):
            print(f"{a.dataset} {g}: not applied (input tied to the topology of training, deviation 3)", flush=True)
            continue
        for k, e in enumerate(entries):
            d = Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]
            for f, h in e["files"].items():
                if sha256(d / f) != h:
                    raise SystemExit(f"{d / f}: sha256 differs from the manifest of the models")
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            if sha256(vp) != e["val_sha256"]:
                raise SystemExit(f"{vp}: sha256 differs from the manifest of the models")
            cache = TREE / a.out / a.dataset / g / f"{k:02d}.npz"
            if cache.exists():
                continue
            df = as_recorded(apply_model(str(d), str(TREE / ds["dir"]), None, a.device))
            cache.parent.mkdir(parents=True, exist_ok=True)
            part = cache.with_name(cache.stem + ".part.npz")
            np.savez_compressed(part, **{c: df[c].to_numpy() for c in df.columns})
            part.replace(cache)
            print(f"{time.strftime('%H:%M:%S')} {a.dataset} {g} #{k}: {len(df)} windows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
