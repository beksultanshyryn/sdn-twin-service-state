"""Check (a') of the article D2 series (docs/article_d2/protocol_series.md, section 8, step 2; deviation 1 of the decision
log: part 1 on the 5 pilot runs with the agents on).

  1. The group Service merges onto the ticks of each pilot run with channel S: for every host, the share of ticks with
     all 14 features present is at least 0.99.
  2. With the group off, the data set of v2 run r01 built by this tree equals the one built by the code of f5614b6
     (25 features, masks, labels, kinds; largest difference at most 1e-6).
  3. Optionally (--trial DIR ...): part 1 on the technical runs as well.

Each build runs in its own process with its own PYTHONPATH and without DTCG_SERVICE. Writes d2series/check_a/check_a.json.

    python stand/scripts/d2_check_a.py [--trial runs/stand/d2trial/r1498 ...]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

TREE = Path(__file__).resolve().parents[2]
MAIN = Path.home() / "DT-CATGARD"
PY = str(MAIN / ".venv" / "bin" / "python")
PILOT = ["r1301_current_S", "r1302_bounded_S", "r1302_current_S", "r1303_bounded_S", "r1301_bounded_S"]
BASE = "f5614b6"
MIN_SHARE = 0.99

BUILD = """
import sys
from dt_catgard.config import Config
from dt_catgard.data.stand import build_from_recording
r, out = sys.argv[1], sys.argv[2]
ds = build_from_recording(Config(), r + "/run.jsonl", r + "/scenario.jsonl", log=lambda s: None)
ds.save(out)
"""


def build(src: Path, run: Path, out: Path) -> None:
    env = dict(os.environ, PYTHONPATH=str(src))
    env.pop("DTCG_SERVICE", None)
    r = subprocess.run([PY, "-c", BUILD, str(run), str(out)], env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"build of {run} with {src} failed:\n{r.stderr[-2000:]}")


def part1(run: Path, tmp: Path) -> dict:
    out = tmp / ("p1_" + run.name)
    build(TREE / "src", run, out)
    z = np.load(out / "ticks.npz")
    meta = json.loads((out / "meta.json").read_text())
    if "service_mask" not in z.files:
        return dict(run=str(run), ok=False, error="no group Service")
    names = meta["node_names"]
    m = z["service_mask"]
    hosts = {n: float(m[:, i, :].all(axis=1).mean()) for i, n in enumerate(names) if n.startswith("h")}
    return dict(run=str(run), ticks=int(m.shape[0]), hosts=hosts, ok=min(hosts.values()) >= MIN_SHARE)


def part2(tmp: Path) -> dict:
    run = MAIN / "runs" / "stand" / "v2" / "r01"
    base = tmp / "src_base"
    base.mkdir()
    a = subprocess.run(f"git -C {MAIN} archive {BASE} src | tar -x -C {base}", shell=True, capture_output=True, text=True)
    if a.returncode:
        raise SystemExit(f"git archive {BASE} failed: {a.stderr}")
    build(TREE / "src", run, tmp / "p2_new")
    build(base / "src", run, tmp / "p2_base")
    new, old = np.load(tmp / "p2_new" / "ticks.npz"), np.load(tmp / "p2_base" / "ticks.npz")
    keys = sorted(old.files)
    rep = dict(run=str(run), base=BASE, keys=keys, extra_keys=sorted(set(new.files) - set(old.files)), diff={})
    ok = not rep["extra_keys"] and set(new.files) >= set(old.files)
    for k in keys:
        x, y = new[k], old[k]
        if x.shape != y.shape:
            rep["diff"][k] = f"shape {x.shape} vs {y.shape}"
            ok = False
            continue
        if x.dtype.kind == "f":
            fin = np.isfinite(y)
            d = float(np.max(np.abs(np.where(fin, x, 0) - np.where(fin, y, 0)))) if x.size else 0.0
            same_nan = bool(np.array_equal(np.isfinite(x), fin))
            rep["diff"][k] = d
            ok &= d <= 1e-6 and same_nan
        else:
            eq = bool(np.array_equal(x, y))
            rep["diff"][k] = 0 if eq else "differs"
            ok &= eq
    rep["ok"] = bool(ok)
    return rep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", nargs="*", default=[])
    ap.add_argument("--out", default=str(TREE / "d2series" / "check_a"))
    a = ap.parse_args()
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as t:
        tmp = Path(t)
        p1 = [part1(TREE / "runs" / "stand" / "d2pilot" / r, tmp) for r in PILOT]
        p3 = [part1(Path(r).resolve(), tmp) for r in a.trial]
        p2 = part2(tmp)
    rep = dict(part1=p1, part2=p2, trial=p3,
               ok=all(r["ok"] for r in p1) and p2["ok"] and all(r["ok"] for r in p3))
    name = "check_a_trial.json" if a.trial else "check_a.json"
    (od / name).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    for r in p1 + p3:
        print(f"{Path(r['run']).name}: {'да' if r['ok'] else 'НЕТ'}  "
              + ", ".join(f"{h} {v:.4f}" for h, v in r.get("hosts", {}).items()) + (f" {r.get('error')}" if r.get("error") else ""))
    print(f"v2 r01 без группы против {BASE}: {'да' if p2['ok'] else 'НЕТ'}  {p2['diff']}  лишние ключи {p2['extra_keys']}")
    print(f"(а′): {'пройдена' if rep['ok'] else 'НЕ пройдена'}  -> {od / name}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
