"""Training set of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md, section 2): the
union of d2dev (36 runs) and d2rdev (24 runs, every episode in a random order), in this order, as data/d2rdevu_fig3_1;
d2fdev is not part of it. Run ids of d2rdev follow those of d2dev; run_dirs list both series' replay directories;
d2_build.json merges the two build reports. Built without DTCG_SERVICE (the group Service kept apart).

    python scripts/d2r_union.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

if os.environ.get("DTCG_SERVICE"):
    raise SystemExit("build the data set without DTCG_SERVICE")
TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
from dt_catgard.data.store import TickDataset  # noqa: E402

PARTS = ("data/d2dev_fig3_1", "data/d2rdev_fig3_1")
OUT = "data/d2rdevu_fig3_1"


def main() -> int:
    parts, reports = [], []
    offset = 0
    for d in PARTS:
        ds = TickDataset.load(str(TREE / d))
        if ds.service_x is None:
            raise SystemExit(f"{d}: no group Service")
        ds.run_id = ds.run_id + offset
        offset = int(ds.run_id.max()) + 1
        parts.append(ds)
        reports.append(json.loads((TREE / d / "d2_build.json").read_text()))
    u = TickDataset.concat(parts)
    u.meta.update(source="stand", topology="fig3_1", tick_ms=100,
                  run_dirs=[r for p in parts for r in p.meta["run_dirs"]], series=[p.meta.get("series") for p in parts],
                  parts=list(PARTS))
    if len(set(Path(r).name for r in u.meta["run_dirs"])) != len(u.meta["run_dirs"]):
        raise SystemExit("run names repeat across the two series")
    u.save(str(TREE / OUT))
    rep = dict(parts=list(PARTS), runs_in=[x for r in reports for x in r["runs_in"]],
               runs_out={k: v for r in reports for k, v in r["runs_out"].items()},
               present={k: v for r in reports for k, v in r["present"].items()},
               n_ticks=u.n_ticks, fingerprint=u.fingerprint(), class_counts=u.class_counts())
    (TREE / OUT / "d2_build.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(f"saved {u.n_ticks} ticks from {len(rep['runs_in'])} runs to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
