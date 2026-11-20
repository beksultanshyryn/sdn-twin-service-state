"""Tick-level data set: the sequence of twin states G_t with labels.

One record per tick (Δ = 100 ms), as the collector forms it (section 2.6):
node_x (T, N, 16), edge_x (T, E, 9), masks of the same shape, freshness (T,),
label (T,), run id and tick within the run. Windows W_t are views over this
array (see windows.py). Values are raw (twin output); normalisation is fitted
later on the training part only.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ..schema import (CLASSES, EDGE_FEATURE_NAMES, N_BASE_NODE_FEATURES, NODE_FEATURE_NAMES, SCHEMA_VERSION,
                      SERVICE_FEATURE_NAMES, SERVICE_ON, VARIANTS)


@dataclass
class TickDataset:
    node_x: np.ndarray        # (T, N, 16) float32
    node_mask: np.ndarray     # (T, N, 16) bool
    edge_x: np.ndarray        # (T, E, 9) float32
    edge_mask: np.ndarray     # (T, E, 9) bool
    freshness: np.ndarray     # (T,) float32
    labels: np.ndarray        # (T,) int64, index into schema.CLASSES
    run_id: np.ndarray        # (T,) int32
    tick: np.ndarray          # (T,) int32, tick within the run
    edge_index: np.ndarray    # (2, E) int64
    meta: Dict[str, Any] = field(default_factory=dict)
    # attack kind of each tick (index into VARIANTS, 0 = no attack), when the scenario logs name it
    # (attack set v2 and DDoS / policy violation of v1); None for data sets without it
    variant: Optional[np.ndarray] = None
    # article D2: the group Service (channel S) of every tick, (T, N, 14) float32 and mask, kept apart from node_x;
    # load() joins it to node_x when schema.SERVICE_ON (DTCG_SERVICE=1). None for data sets without channel S
    service_x: Optional[np.ndarray] = None
    service_mask: Optional[np.ndarray] = None

    @property
    def n_ticks(self) -> int:
        return int(self.labels.shape[0])

    @property
    def n_nodes(self) -> int:
        return int(self.node_x.shape[1])

    @property
    def n_edges(self) -> int:
        return int(self.edge_x.shape[1])

    def class_counts(self) -> Dict[str, int]:
        counts = np.bincount(self.labels, minlength=len(CLASSES))
        return {c: int(n) for c, n in zip(CLASSES, counts)}

    def fingerprint(self) -> str:
        h = hashlib.sha256()
        for arr in (self.node_x, self.edge_x, self.labels, self.run_id, self.tick):
            h.update(np.ascontiguousarray(arr).tobytes())
        return h.hexdigest()

    # ------------------------------------------------------------------ io
    def save(self, path: str) -> None:
        if SERVICE_ON:
            raise RuntimeError("data sets are written without DTCG_SERVICE (node_x would hold the group Service)")
        if os.environ.get("DTCG_DROP_FEATURES"):
            raise RuntimeError("data sets are written without DTCG_DROP_FEATURES (the dropped features would be lost)")
        p = Path(path)
        p.mkdir(parents=True, exist_ok=True)
        extra = {} if self.variant is None else {"variant": self.variant}
        if self.service_x is not None:
            extra.update(service_x=self.service_x, service_mask=self.service_mask)
        np.savez_compressed(
            p / "ticks.npz", node_x=self.node_x, node_mask=self.node_mask, edge_x=self.edge_x,
            edge_mask=self.edge_mask, freshness=self.freshness, labels=self.labels, run_id=self.run_id,
            tick=self.tick, edge_index=self.edge_index, **extra)
        meta = dict(self.meta)
        meta.update(schema_version=SCHEMA_VERSION, node_features=list(NODE_FEATURE_NAMES),
                    edge_features=list(EDGE_FEATURE_NAMES), classes=list(CLASSES),
                    n_ticks=self.n_ticks, class_counts=self.class_counts(), fingerprint=self.fingerprint())
        if self.service_x is not None:
            meta.update(service_features=list(SERVICE_FEATURE_NAMES))
        if self.variant is not None:
            names = VARIANTS
            meta.update(variants=list(names), variant_counts={names[k]: int(n) for k, n in
                                                              enumerate(np.bincount(self.variant, minlength=len(names)))
                                                              if n})
        (p / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=_json_default))

    @classmethod
    def load(cls, path: str) -> "TickDataset":
        """With DTCG_DROP_FEATURES set (article D2, series with flash crowds at random places, the ablation without the
        features that track the time of the run; docs/article_d2/protocol_random.md, section 3), the listed features
        ("node:<name>" or "edge:<name>", comma-separated) are zeroed and masked in the loaded data set."""
        p = Path(path)
        z = np.load(p / "ticks.npz")
        meta = json.loads((p / "meta.json").read_text()) if (p / "meta.json").exists() else {}
        if meta.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
            raise ValueError(f"data set schema {meta.get('schema_version')} != {SCHEMA_VERSION}")
        node_x, node_mask = z["node_x"], z["node_mask"]
        sx = z["service_x"] if "service_x" in z.files else None
        sm = z["service_mask"] if "service_mask" in z.files else None
        if SERVICE_ON:
            if sx is None:
                raise ValueError(f"{path}: DTCG_SERVICE=1 but the data set has no group Service")
            if node_x.shape[-1] != N_BASE_NODE_FEATURES:
                raise ValueError(f"{path}: node_x has {node_x.shape[-1]} columns, expected {N_BASE_NODE_FEATURES}")
            node_x = np.concatenate([node_x, sx], axis=2)
            node_mask = np.concatenate([node_mask, sm], axis=2)
        edge_x, edge_mask = z["edge_x"], z["edge_mask"]
        drop = drop_list()
        if drop:
            node_x, node_mask, edge_x, edge_mask = node_x.copy(), node_mask.copy(), edge_x.copy(), edge_mask.copy()
            for part, j, _ in drop:
                if part == "node":
                    node_x[:, :, j], node_mask[:, :, j] = 0.0, False
                else:
                    edge_x[:, :, j], edge_mask[:, :, j] = 0.0, False
        return cls(node_x=node_x, node_mask=node_mask, edge_x=edge_x, edge_mask=edge_mask,
                   freshness=z["freshness"], labels=z["labels"], run_id=z["run_id"], tick=z["tick"],
                   edge_index=z["edge_index"], meta=meta,
                   variant=z["variant"] if "variant" in z.files else None, service_x=sx, service_mask=sm)

    @classmethod
    def from_records(cls, records, labels: np.ndarray, run_id: int, edge_index: np.ndarray,
                     start: int = 0, meta: Optional[dict] = None, variant: Optional[np.ndarray] = None,
                     service: Optional[tuple] = None) -> "TickDataset":
        """service: (values (T, N, 14), mask) of the group Service for every record, sliced from start as well."""
        recs = records[start:]
        return cls(
            node_x=np.stack([r.node_x for r in recs]).astype(np.float32),
            node_mask=np.stack([r.node_mask for r in recs]).astype(bool),
            edge_x=np.stack([r.edge_x for r in recs]).astype(np.float32),
            edge_mask=np.stack([r.edge_mask for r in recs]).astype(bool),
            freshness=np.array([r.freshness for r in recs], dtype=np.float32),
            labels=np.asarray(labels[start:], dtype=np.int64),
            run_id=np.full(len(recs), run_id, dtype=np.int32),
            tick=np.array([r.tick for r in recs], dtype=np.int32),
            edge_index=edge_index,
            meta=dict(meta or {}),
            variant=None if variant is None else np.asarray(variant[start:], dtype=np.int16),
            service_x=None if service is None else np.asarray(service[0][start:], dtype=np.float32),
            service_mask=None if service is None else np.asarray(service[1][start:], dtype=bool),
        )

    @classmethod
    def concat(cls, parts) -> "TickDataset":
        parts = list(parts)
        with_s = [p.service_x is not None for p in parts]
        if any(with_s) and not all(with_s):
            raise ValueError("some runs have the group Service and some do not")
        meta = dict(parts[0].meta)
        meta["runs"] = [p.meta for p in parts]
        return cls(
            node_x=np.concatenate([p.node_x for p in parts]),
            node_mask=np.concatenate([p.node_mask for p in parts]),
            edge_x=np.concatenate([p.edge_x for p in parts]),
            edge_mask=np.concatenate([p.edge_mask for p in parts]),
            freshness=np.concatenate([p.freshness for p in parts]),
            labels=np.concatenate([p.labels for p in parts]),
            run_id=np.concatenate([p.run_id for p in parts]),
            tick=np.concatenate([p.tick for p in parts]),
            edge_index=parts[0].edge_index,
            meta=meta,
            variant=(np.concatenate([p.variant if p.variant is not None else np.zeros(p.n_ticks, dtype=np.int16)
                                     for p in parts]) if any(p.variant is not None for p in parts) else None),
            service_x=np.concatenate([p.service_x for p in parts]) if all(with_s) else None,
            service_mask=np.concatenate([p.service_mask for p in parts]) if all(with_s) else None,
        )


def drop_list(spec: Optional[str] = None) -> List[Tuple[str, int, str]]:
    """[(part "node" | "edge", column, name)] of a DTCG_DROP_FEATURES string ("node:<name>" or "edge:<name>",
    comma-separated; spec None = the environment variable). The columns follow the layout of this process: the features
    of the group Service (node:svc_*, ...) exist only with DTCG_SERVICE=1. An unknown name raises ValueError."""
    s = os.environ.get("DTCG_DROP_FEATURES", "") if spec is None else (spec or "")
    out = []
    for d in [x.strip() for x in s.split(",") if x.strip()]:
        part, _, name = d.partition(":")
        if part == "node" and name in NODE_FEATURE_NAMES:
            out.append(("node", NODE_FEATURE_NAMES.index(name), name))
        elif part == "edge" and name in EDGE_FEATURE_NAMES:
            out.append(("edge", EDGE_FEATURE_NAMES.index(name), name))
        else:
            raise ValueError(f"DTCG_DROP_FEATURES: unknown feature {d!r}")
    return out


def check_drop(scaler: Dict[str, Any], drop: Optional[str], expected: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Generalised check of the features a model saw in training, by its scaler (record.json "scaler"; article D2, post
    hoc: scripts/d2r_freeze.check_drop for any list of DTCG_DROP_FEATURES). Every listed feature must have been masked in
    the whole training part: (mu, sd) = (0, 1) exactly. With `expected` -- the scaler fitted on the same training part of
    the same data set without the drop (a refit) -- every other feature must have exactly the expected (mu, sd), i.e. it
    was seen as in the full input. Returns {"dropped": [...], "vacuous": [listed features already (0, 1) in expected]};
    raises ValueError on a mismatch. Run under the DTCG_SERVICE of the model (the column layout)."""
    items = drop_list(drop) if drop else []
    width = {"node": len(NODE_FEATURE_NAMES), "edge": len(EDGE_FEATURE_NAMES)}
    for part in ("node", "edge"):
        if len(scaler[f"{part}_mu"]) != width[part]:
            raise ValueError(f"scaler has {len(scaler[f'{part}_mu'])} {part} features, this process {width[part]} "
                             "(check under the DTCG_SERVICE of the model)")
    listed = {(p, j) for p, j, _ in items}
    for p, j, name in items:
        mu, sd = float(scaler[f"{p}_mu"][j]), float(scaler[f"{p}_sd"][j])
        if not (mu == 0.0 and sd == 1.0):
            raise ValueError(f"{p}:{name} is in the drop list but was seen in training (mu {mu}, sd {sd})")
    vacuous = []
    if expected is not None:
        for part in ("node", "edge"):
            for j in range(width[part]):
                emu, esd = float(expected[f"{part}_mu"][j]), float(expected[f"{part}_sd"][j])
                if (part, j) in listed:
                    if emu == 0.0 and esd == 1.0:
                        vacuous.append(f"{part}:{j}")
                    continue
                mu, sd = float(scaler[f"{part}_mu"][j]), float(scaler[f"{part}_sd"][j])
                if mu != emu or sd != esd:
                    raise ValueError(f"{part} feature {j} is not in the drop list but its scaler (mu {mu}, sd {sd}) "
                                     f"differs from the refit without the drop (mu {emu}, sd {esd})")
    return dict(dropped=[f"{p}:{name}" for p, _, name in items], vacuous=vacuous)


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)
