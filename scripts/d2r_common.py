"""Shared pieces of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md): the names of the
model groups, the features of the ablation, and the windows of flash crowds and episodes read from the scenario logs."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

TICK_S = 0.1
ROOT = "runs/article_d2/random"
DATASET = "d2rdevu_fig3_1"
FRESH = "data/d2rfresh_fig3_1"
DROP = "node:rule_age,node:mem_util,edge:flow_duration,edge:packets_per_flow,edge:bytes_per_flow"
# group -> (runs directory of its seeds, with S, DTCG_DROP_FEATURES or None, seeds)
GROUPS = {"dtcatgard_Sr": (f"{ROOT}/S/{DATASET}/dtcatgard", True, None, 10),
          "dtcatgard_noSr": (f"{ROOT}/noS/{DATASET}/dtcatgard", False, None, 10),
          "dtcatgard_Sr_notime": (f"{ROOT}/S_notime/{DATASET}/dtcatgard", True, DROP, 5)}
FLASH_SHAPES = ("flash_crowd", "flash_half", "flash_sessions")
TRAIN_SHAPES = ("flash_crowd", "flash_sessions")


@lru_cache(maxsize=None)
def _scenario(run_dir: str) -> tuple:
    """(t0, flash intervals [(start, end, shape)]) of one run from its scenario.jsonl."""
    ev = sorted((json.loads(x) for x in open(Path(run_dir) / "scenario.jsonl", encoding="utf-8") if x.strip()),
                key=lambda e: e["t"])
    t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
    flash, start = [], None
    for e in ev:
        if e["event"] == "flash_start":
            start = e
        elif e["event"] == "flash_end" and start is not None:
            flash.append((float(start["t"]), float(e["t"]), (start.get("params") or {}).get("kind", "flash_crowd")))
            start = None
    return t0, tuple(flash)


def scenario(run_dir) -> tuple:
    return _scenario(str(run_dir))


@lru_cache(maxsize=None)
def _run_order(dataset_dir: str) -> tuple:
    return tuple(dict.fromkeys(np.load(Path(dataset_dir) / "ticks.npz")["run_id"].tolist()))


def run_order(dataset_dir) -> list:
    """Run ids of a data set in the order of its meta run_dirs."""
    return list(_run_order(str(dataset_dir)))


def flash_masks(df: pd.DataFrame, dataset_dir, shapes=FLASH_SHAPES) -> dict:
    """{shape: mask, 'all': mask over the given shapes} of the windows of a prediction frame (columns run, tick) whose
    last tick lies inside a flash crowd (flash_start ... the next flash_end), as in the evaluations of the D2 series."""
    meta = json.loads((Path(dataset_dir) / "meta.json").read_text())
    ids = run_order(dataset_dir)
    run, tick = df["run"].to_numpy(), df["tick"].to_numpy().astype(np.float64)
    out = {s: np.zeros(len(df), bool) for s in shapes}
    for k, rd in enumerate(meta["run_dirs"]):
        sel = run == ids[k]
        if not sel.any():
            continue
        t0, flash = scenario(rd)
        te = t0 + (tick[sel] + 1.0) * TICK_S
        for a, b, shape in flash:
            if shape in out:
                m = out[shape][sel]
                out[shape][sel] = m | ((te >= a) & (te < b))
    out["all"] = np.logical_or.reduce([out[s] for s in shapes])
    return out


def matched_threshold(scores_flash: np.ndarray, cap: float = 0.10) -> float:
    """The smallest threshold at which at most `cap` of the given flash-crowd windows score above it."""
    s = np.sort(np.asarray(scores_flash, dtype=np.float64))
    if len(s) == 0:
        raise ValueError("no flash-crowd windows for the matched-cost threshold")
    k = int(np.floor(cap * len(s)))          # at most k windows may stay above
    return float(s[len(s) - k - 1]) if k < len(s) else float(s[0] - 1e-12)
