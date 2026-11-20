"""Data sets of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, section 5): one
data set per series and branch with the pipeline of the D2 series, scripts/d2_build.py runs/stand/<series>/<branch>
data/<series>_<branch>_fig3_1 (replay with the ideal collector timing, check with configs/stand_offline.yaml,
d2_build.py:66-85), run as it is in a child process. d2xdev has the branch AP only; d2xfresh has AP, AE, NG and B.

Before the build every run directory rNNNN of the branch is checked to be a run of that branch: run_start.http_server
is the server of the branch (apache-prefork, apache-event, nginx, bounded); a run of another server stops the build.
The replay directories of d2_build.py are runs/article_d2/replay/<branch>/rNNNN (it names them by the last part of the
series path); the seeds of d2xdev (2301-2324) and d2xfresh (2401-2448) do not overlap, so neither do their replays.
Built without DTCG_SERVICE (the group Service kept apart), as every data set of the D2 series.

    python scripts/d2x_build.py d2xdev [--jobs 6]
    python scripts/d2x_build.py d2xfresh [--branches AP AE NG B] [--jobs 6]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("build the data sets without DTCG_SERVICE and DTCG_DROP_FEATURES")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402

PY = str(Path.home() / "DT-CATGARD" / ".venv" / "bin" / "python")
SERIES = {"d2xdev": ("AP",), "d2xfresh": C.BRANCHES}


def check_branch(series: str, branch: str) -> list:
    """Run directories of the branch with their server; stops when one names another server than the branch."""
    d = C.absp(C.series_dir(series, branch))
    if not d.is_dir():
        raise SystemExit(f"no series directory {d}")
    runs = sorted(p for p in d.iterdir() if p.is_dir() and re.fullmatch(r"r\d{4}", p.name))
    bad = []
    for r in runs:
        sc = r / "scenario.jsonl"
        if not sc.exists():
            continue                        # d2_build.py reports it as not entering
        start = next((json.loads(x) for x in open(sc, encoding="utf-8") if '"run_start"' in x), None)
        srv = (start or {}).get("http_server")
        if srv != C.SERVER_OF[branch]:
            bad.append(f"{r.name}: http_server {srv!r}")
    if bad:
        raise SystemExit(f"{series}/{branch}: runs of another server than {C.SERVER_OF[branch]}: {'; '.join(bad)}")
    return [r.name for r in runs]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("series", choices=tuple(SERIES))
    ap.add_argument("--branches", nargs="*", default=None)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    if C.ROOT != C.TREE.resolve():
        raise SystemExit("d2x_build.py builds data sets in this tree only (D2X_ROOT must not be set)")
    branches = tuple(a.branches or SERIES[a.series])
    for b in branches:
        if b not in SERIES[a.series]:
            raise SystemExit(f"{a.series} has no branch {b}")
    for b in branches:
        runs = check_branch(a.series, b)
        out = f"data/{a.series}_{b}_fig3_1"
        print(f"{a.series}/{b}: {len(runs)} run directories -> {out}", flush=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith("DTCG_")}
        rc = subprocess.run([PY, "-I", str(C.TREE / "scripts" / "d2_build.py"), C.series_dir(a.series, b), out,
                             "--jobs", str(a.jobs)], cwd=C.TREE, env=env).returncode
        if rc:
            raise SystemExit(f"d2_build.py failed for {a.series}/{b} (exit {rc})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
