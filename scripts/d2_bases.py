"""Bases of article D2 without training (docs/article_d2/protocol_series.md, section 4), as predictions in the format of
the models (id, run, tick, y_true, y_pred, p_0 ... p_4, variant; score = 1 - p_0):

  rule_s        a window is an attack when at its last tick some host has at least 128 busy handlers (half of
                MaxRequestWorkers) or an accept queue of at least 256 (half of ListenBacklog); score 0 or 1;
  rule_refl     score of a window = the largest over hosts of udp_noports + icmp_unreach at its last tick, as s / (1 + s);
                thresholds of FPR 1 % and 0.1 % from the normal windows of the validation runs of d2dev;
  binding       a window is an attack when, in the last flow table each switch reported at or before the end of its
                last tick, an ingress switch holds a reactive entry flagged "ingress" in its cookie whose in_port is
                the port of a host and whose ipv4_src is not that host's address (runs/stand/inventory_fig3_1.json);
                score 0 or 1.
The decision y_pred (attack = class 1, DDoS) is score > threshold of FPR 1 %; the binary rules use 0.5. Thresholds:
results/article_d2/bases_thresholds.json (rule_refl from d2dev, written by --thresholds).

    PYTHONPATH=src python scripts/d2_bases.py --thresholds             # d2dev validation -> thresholds
    PYTHONPATH=src python scripts/d2_bases.py --apply data/d2fresh_fig3_1 --out results/article_d2/fresh/predictions
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if os.environ.get("DTCG_SERVICE"):
    raise SystemExit("run the bases without DTCG_SERVICE (they read the group Service from service_x)")
TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "stand" / "ryu_app"))
from dt_catgard.collector.ofbin import b64decode, decode_rows  # noqa: E402
from dt_catgard.config import load_config  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.data.windows import val_run_split, valid_ends  # noqa: E402
from dt_catgard.schema import N_CLASSES, NORMAL, SERVICE_FEATURE_NAMES  # noqa: E402
import dtcg_common as C  # noqa: E402

TICK_S = 0.1
BUSY_MIN, QUEUE_MIN = 128, 256
INVENTORY = TREE / "runs" / "stand" / "inventory_fig3_1.json"
THRESHOLDS = TREE / "results" / "article_d2" / "bases_thresholds.json"
COL = {n: j for j, n in enumerate(SERVICE_FEATURE_NAMES)}


def hosts_of(ds: TickDataset):
    return [i for i, n in enumerate(ds.meta["node_names"]) if n.startswith("h")]


def rule_s(ds: TickDataset, ends: np.ndarray) -> np.ndarray:
    h = hosts_of(ds)
    x, m = ds.service_x[ends][:, h], ds.service_mask[ends][:, h]
    busy = np.where(m[..., COL["svc_busy"]], x[..., COL["svc_busy"]], 0.0)
    queue = np.where(m[..., COL["svc_accept_queue"]], x[..., COL["svc_accept_queue"]], 0.0)
    return ((busy >= BUSY_MIN) | (queue >= QUEUE_MIN)).any(axis=1).astype(float)


def rule_refl(ds: TickDataset, ends: np.ndarray) -> np.ndarray:
    h = hosts_of(ds)
    x, m = ds.service_x[ends][:, h], ds.service_mask[ends][:, h]
    s = sum(np.where(m[..., COL[c]], x[..., COL[c]], 0.0) for c in ("udp_noports", "icmp_unreach")).max(axis=1)
    return s / (1.0 + s)


def _spoofed_series(run_dir: Path, inv: dict):
    """{switch: (times, spoofed?)}: for every flow table a switch reported, whether an ingress reactive entry from a host
    port carries a source address other than that host's."""
    port_ip = {(v["switch"], int(v["port"])): v["ip"] for v in inv["hosts"].values()}
    out = {}
    cache = {}
    with gzip.open(run_dir / "snapshots.jsonl.gz", "rt") as fh:
        for line in fh:
            try:
                snap = json.loads(line)["snapshot"]
            except (ValueError, KeyError):
                continue
            for sw in snap.get("switches", []):
                if "flows_of" not in sw:
                    continue
                rows, cache[sw["name"]] = decode_rows(b64decode(sw["flows_of"]), cache.get(sw["name"]))
                bad = False
                for r in rows:
                    match, cookie = r[0], r[2]
                    if C.cookie_kind(cookie) != C.KIND_REACTIVE or not (int(cookie) & 1):
                        continue
                    ip = port_ip.get((sw["name"], int(match.get("in_port", -1))))
                    if ip is not None and match.get("ipv4_src") not in (None, ip):
                        bad = True
                        break
                t, b = out.setdefault(sw["name"], ([], []))
                t.append(float(sw.get("flows_t") or snap["timestamp"]))
                b.append(bad)
    return {k: (np.array(t), np.array(b)) for k, (t, b) in out.items()}


def _binding_run(rd: str, ticks: np.ndarray) -> np.ndarray:
    rd = Path(rd)
    src = Path((rd / "SOURCE.txt").read_text().strip()) if (rd / "SOURCE.txt").exists() else rd   # replay -> recording
    ev = [json.loads(x) for x in open(rd / "scenario.jsonl", encoding="utf-8") if x.strip()]
    start = next(e for e in ev if e["event"] == "run_start")
    t0 = float(start["t"])
    topo = str(start.get("topology") or "fig3_1")             # 10 x 50: the inventory of that topology
    inv = json.load(open(INVENTORY if topo == "fig3_1" else INVENTORY.with_name(f"inventory_{topo}.json")))
    t_end = t0 + (ticks.astype(np.float64) + 1.0) * TICK_S
    hit = np.zeros(len(ticks), bool)
    for t, b in _spoofed_series(src, inv).values():
        idx = np.searchsorted(t, t_end, side="right") - 1
        hit |= (idx >= 0) & b[np.clip(idx, 0, None)]
    return hit


def binding(ds: TickDataset, ends: np.ndarray, workers: int = 8) -> np.ndarray:
    from concurrent.futures import ProcessPoolExecutor
    score = np.zeros(len(ends))
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    sels = [np.flatnonzero(ds.run_id[ends] == run_ids[k]) for k in range(len(run_ids))]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_binding_run, rd, ds.tick[ends[sel]]) for rd, sel in zip(ds.meta["run_dirs"], sels) if len(sel)]
        for sel, f in zip([s for s in sels if len(s)], futs):
            score[sel] = f.result()
    return score


BASES = {"rule_s": rule_s, "rule_refl": rule_refl, "binding": binding}


def frame(ds: TickDataset, ends: np.ndarray, score: np.ndarray, thr: float) -> pd.DataFrame:
    p0 = 1.0 - score
    df = pd.DataFrame({"id": ends, "run": ds.run_id[ends], "tick": ds.tick[ends], "y_true": ds.labels[ends],
                       "y_pred": np.where(score > thr, 1, NORMAL)})
    df["p_0"] = p0
    for c in range(1, N_CLASSES):
        df[f"p_{c}"] = score if c == 1 else 0.0
    if ds.variant is not None:
        df["variant"] = ds.variant[ends].astype(int)
    return df


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--thresholds", action="store_true", help="thresholds of rule_refl from the d2dev validation runs")
    ap.add_argument("--apply", default=None, help="data set directory to apply the bases to")
    ap.add_argument("--out", default=None, help="with --apply: directory of the predictions (<base>/00.npz)")
    ap.add_argument("--thr-file", default=str(THRESHOLDS), help="file of the thresholds (written by --thresholds)")
    a = ap.parse_args()
    thr_file = Path(a.thr_file)
    cfg = load_config(str(TREE / "configs" / "d2_series.yaml"))
    W, H = cfg.telemetry.window, cfg.telemetry.horizon
    if a.thresholds:
        dev = TickDataset.load(str(TREE / "data" / cfg.data.dataset))
        sp = val_run_split(dev, W, H, cfg.data.split.val_runs)
        val = sp.val[dev.labels[sp.val] == NORMAL]
        s = rule_refl(dev, val)
        thr = {"rule_s": {"0.01": 0.5, "0.001": 0.5}, "binding": {"0.01": 0.5, "0.001": 0.5},
               "rule_refl": {"0.01": float(np.quantile(s, 0.99)), "0.001": float(np.quantile(s, 0.999))},
               "rule_refl_val_normal_windows": int(len(val)), "dataset": cfg.data.dataset,
               "dataset_fingerprint": dev.fingerprint()}
        thr_file.parent.mkdir(parents=True, exist_ok=True)
        thr_file.write_text(json.dumps(thr, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(thr))
    if a.apply:
        thr = json.loads(thr_file.read_text())
        ds = TickDataset.load(a.apply)
        ends = valid_ends(ds, W, H)
        out = Path(a.out)
        for name, fn in BASES.items():
            df = frame(ds, ends, fn(ds, ends), thr[name]["0.01"])
            p = out / name / "00.npz"
            p.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(p, **{c: df[c].to_numpy() for c in df.columns})
            print(f"{name}: {len(df)} windows, called attack {float((df['y_pred'] != NORMAL).mean()):.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
