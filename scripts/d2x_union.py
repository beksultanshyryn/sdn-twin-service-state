"""Training set of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, section 6.1):
the union of d2dev (36 runs), d2rdev (24 runs) and d2xdev (24 runs, branch AP) in this order, as data/d2xdevu_fig3_1;
the pattern of scripts/d2r_union.py. Run ids of each part follow those of the parts before it; run_dirs list the three
series' replay directories; d2_build.json merges the three build reports. Every validation run of the experiment (the 14
of the fourth study and the 8 of d2xdev, d2x_common.VAL_RUNS_ALL) must be in the union. Built without DTCG_SERVICE
(the group Service kept apart).

    python scripts/d2x_union.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("build the data set without DTCG_SERVICE and DTCG_DROP_FEATURES")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402


def main() -> int:
    if C.ROOT != C.TREE.resolve():
        raise SystemExit("d2x_union.py builds the data set in this tree only (D2X_ROOT must not be set)")
    parts, reports = [], []
    offset = 0
    for d in C.UNION_PARTS:
        ds = TickDataset.load(str(C.TREE / d))
        if ds.service_x is None:
            raise SystemExit(f"{d}: no group Service")
        ds.run_id = ds.run_id + offset
        offset = int(ds.run_id.max()) + 1
        parts.append(ds)
        reports.append(json.loads((C.TREE / d / "d2_build.json").read_text()))
    u = TickDataset.concat(parts)
    u.meta.update(source="stand", topology="fig3_1", tick_ms=100,
                  run_dirs=[r for p in parts for r in p.meta["run_dirs"]], series=[p.meta.get("series") for p in parts],
                  parts=list(C.UNION_PARTS))
    names = [Path(r).name for r in u.meta["run_dirs"]]
    if len(set(names)) != len(names):
        raise SystemExit("run names repeat across the three series")
    missing = [v for v in C.VAL_RUNS_ALL if v not in names]
    if missing:
        raise SystemExit(f"validation runs not in the union: {missing}")
    u.save(str(C.TREE / C.UNION))
    rep = dict(parts=list(C.UNION_PARTS), runs_in=[x for r in reports for x in r["runs_in"]],
               runs_out={k: v for r in reports for k, v in r["runs_out"].items()},
               present={k: v for r in reports for k, v in r["present"].items()},
               n_ticks=u.n_ticks, fingerprint=u.fingerprint(), class_counts=u.class_counts(),
               val_runs=list(C.VAL_RUNS_ALL))
    (C.TREE / C.UNION / "d2_build.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(f"saved {u.n_ticks} ticks from {len(rep['runs_in'])} runs to {C.UNION}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
