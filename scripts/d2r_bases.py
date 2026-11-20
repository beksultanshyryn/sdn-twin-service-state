"""The rule on channel S with thresholds from validation, base of the D2 series with flash crowds at random places
(docs/article_d2/protocol_random.md, section 3). Score of a window: at its last tick, the largest over the hosts of
max(busy handlers / 256, accept queue / 511), the fractions of the limits of the bounded server (the rule_s of the D2
series fires at one half of them). Thresholds on the validation windows of d2rdevu_fig3_1:
  fpr1, fpr01   the 0.99 and 0.999 quantiles of the score on the normal windows (flash crowds included);
  matched       the smallest threshold with at most 10 % of the flash-crowd windows of validation above it.

    PYTHONPATH=src python scripts/d2r_bases.py --thresholds        # -> results/article_d2/random/rule_thresholds.json
    PYTHONPATH=src python scripts/d2r_bases.py --apply data/d2rfresh_fig3_1 --out results/article_d2/random/predictions
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if os.environ.get("DTCG_SERVICE"):
    raise SystemExit("run without DTCG_SERVICE (the data sets keep the group Service apart)")
TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
from d2_bases import COL, frame, hosts_of  # noqa: E402
from d2r_common import DATASET, TRAIN_SHAPES, flash_masks, matched_threshold  # noqa: E402
from dt_catgard.config import load_config  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.data.windows import val_run_split, valid_ends  # noqa: E402
from dt_catgard.schema import NORMAL  # noqa: E402

THRESHOLDS = TREE / "results" / "article_d2" / "random" / "rule_thresholds.json"
BUSY_LIMIT, QUEUE_LIMIT = 256.0, 511.0


def rule_s_val(ds: TickDataset, ends: np.ndarray) -> np.ndarray:
    h = hosts_of(ds)
    x, m = ds.service_x[ends][:, h], ds.service_mask[ends][:, h]
    busy = np.where(m[..., COL["svc_busy"]], x[..., COL["svc_busy"]], 0.0) / BUSY_LIMIT
    queue = np.where(m[..., COL["svc_accept_queue"]], x[..., COL["svc_accept_queue"]], 0.0) / QUEUE_LIMIT
    return np.maximum(busy, queue).max(axis=1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--thresholds", action="store_true")
    ap.add_argument("--apply", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--freeze", default="results/article_d2/random/freeze/manifest.json",
                    help="with --apply: the thresholds are those of the freeze manifest, checked against its file")
    a = ap.parse_args()
    cfg = load_config(str(TREE / "configs" / "d2_random.yaml"))
    W, H = cfg.telemetry.window, cfg.telemetry.horizon
    if a.thresholds:
        path = TREE / "data" / DATASET
        dev = TickDataset.load(str(path))
        sp = val_run_split(dev, W, H, cfg.data.split.val_runs)
        val = sp.val
        s = 1.0 - (1.0 - rule_s_val(dev, val))  # the evaluation compares 1 - p_0 = 1 - (1 - s): ties compare alike
        df = pd.DataFrame({"run": dev.run_id[val], "tick": dev.tick[val]})
        fm = flash_masks(df, path, TRAIN_SHAPES)["all"]
        normal = dev.labels[val] == NORMAL
        thr = dict(fpr1=float(np.quantile(s[normal], 0.99)), fpr01=float(np.quantile(s[normal], 0.999)),
                   matched=matched_threshold(s[fm]), val_normal_windows=int(normal.sum()),
                   val_flash_windows=int(fm.sum()), dataset=DATASET, dataset_fingerprint=dev.fingerprint())
        THRESHOLDS.parent.mkdir(parents=True, exist_ok=True)
        THRESHOLDS.write_text(json.dumps(thr, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(thr))
    if a.apply:
        from d2_freeze import sha256
        rt = json.loads((TREE / a.freeze).read_text())["rule_thresholds"]
        if sha256(TREE / rt["file"]) != rt["sha256"]:
            raise SystemExit(f"{rt['file']}: sha256 differs from the freeze manifest")
        thr = rt["values"]
        ds = TickDataset.load(a.apply)
        ends = valid_ends(ds, W, H)
        df = frame(ds, ends, rule_s_val(ds, ends), thr["fpr1"])
        p = Path(a.out) / "rule_s_val" / "00.npz"
        p.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(p, **{c: df[c].to_numpy() for c in df.columns})
        print(f"rule_s_val: {len(df)} windows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
