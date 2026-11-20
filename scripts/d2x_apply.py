"""Application of the models of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository,
sections 6 and 8); the pattern of scripts/d2r_apply.py. The variant decides the environment: --variant S runs with
DTCG_SERVICE=1 (the models with the group Service), --variant noS without it.

--target dev (development data, before the freeze): the frozen models of the fourth study (dtcatgard_Sr,
  dtcatgard_noSr, manifest 7c80880; model.pt, record.json and the validation predictions checked by sha256 against it)
  on the windows of the 8 validation runs of d2xdev (d2x_common.VAL_RUNS_X), for their thresholds "of d2xdev" (row
  "transfer", D5) -> results/article_d2/o1/dev_predictions/<group>/<k>.npz.
--target fresh (run by scripts/d2x_open.sh after the freeze commit): every file is checked against the freeze manifest
  results/article_d2/o1/freeze/manifest.json first (the data sets of d2xfresh, the new models and their validation
  predictions, the manifest 7c80880 and the record.json of its models, the bases of wave 2 when the manifest holds
  them); then the new models (dtcatgard_Sx, dtcatgard_noSx) on the four branches AP, AE, NG, B, the frozen models of
  the fourth study on the four branches, and the bases of wave 2 of the post hoc analysis (boosting and autoencoder on
  the full input of the twin, [П] 1 (в)) on B only, when the freeze manifest records their committed freeze
  (decision 12) -> results/article_d2/o1/predictions/<branch>/<group>/<k>.npz.
Predictions are kept at the precision of the recorded validation predictions (article.fresh_eval.as_recorded); a
rerun after a technical failure resumes (an existing file is not computed again).

    DTCG_SERVICE=1 PYTHONPATH=src python scripts/d2x_apply.py --variant S --target dev|fresh [--device cuda] [--check-only]
    PYTHONPATH=src python scripts/d2x_apply.py --variant noS --target dev|fresh [--device cuda] [--check-only]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402
from dt_catgard.schema import SERVICE_ON  # noqa: E402

BASE_CHUNK = 200_000          # windows per part of the bases' application (d2p_w2common.CHUNK)


def entry_dir(e: dict) -> Path:
    return C.absp(e["dir"])


def verify_entry(e: dict, record_sha256: str = None) -> None:
    d = entry_dir(e)
    for f, h in e["files"].items():
        if C.sha256(d / f) != h:
            raise SystemExit(f"{d / f}: sha256 differs from its manifest")
    if record_sha256 is not None and C.sha256(d / "record.json") != record_sha256:
        raise SystemExit(f"{d / 'record.json'}: sha256 differs from the freeze manifest")
    if C.sha256(C.absp(e["val"])) != e["val_sha256"]:
        raise SystemExit(f"{e['val']}: sha256 differs from its manifest")


def frozen_entries(record_sha256: dict = None) -> dict:
    """{group: [entry]} of the frozen models of the fourth study, every file checked against the manifest 7c80880 (and
    the record.json against the freeze manifest of this experiment when given), the time features seen in training."""
    from d2r_freeze import check_drop
    man = C.load_json(C.FROZEN_MANIFEST)["models"]
    out = {}
    for g in C.FROZEN_GROUPS:
        out[g] = man[g]
        for k, e in enumerate(man[g]):
            if record_sha256 is None:      # dev target: record.json by the hash of the manifest 7c80880 itself
                if "record.json" not in e["files"]:
                    raise SystemExit(f"{g} #{k}: the manifest 7c80880 holds no sha256 of record.json")
            verify_entry(e, None if record_sha256 is None else record_sha256[g][k])
            check_drop(entry_dir(e), e.get("drop"))
    return out


def save(df, cache: Path) -> None:
    cache.parent.mkdir(parents=True, exist_ok=True)
    part = cache.with_name(cache.stem + ".part.npz")
    np.savez_compressed(part, **{c: df[c].to_numpy() for c in df.columns})
    part.replace(cache)


def dev_jobs(variant: str) -> list:
    ents = frozen_entries()
    return [(g, k, e, C.DEV_SET, None) for g, lst in ents.items() for k, e in enumerate(lst)
            if e["service"] == (variant == "S")]


def fresh_jobs(variant: str, fz: dict) -> list:
    if C.sha256(C.absp(C.FROZEN_MANIFEST)) != fz["references"]["random"]["sha256"]:
        raise SystemExit(f"{C.FROZEN_MANIFEST}: sha256 differs from the freeze manifest")
    for b in C.BRANCHES:
        d = fz["datasets"][f"d2xfresh_{b}"]
        for f, h in d["files"].items():
            if C.sha256(C.absp(d["dir"]) / f) != h:
                raise SystemExit(f"{d['dir']}/{f}: sha256 differs from the freeze manifest")
    svc = variant == "S"
    new = {g: lst for g, lst in fz["models"].items() if lst[0]["service"] == svc}
    for lst in new.values():
        for e in lst:
            verify_entry(e)
    frozen = {g: lst for g, lst in frozen_entries(fz["references"]["random"]["record_sha256"]).items()
              if lst[0]["service"] == svc}
    bases = {}
    w2 = fz.get("wave2")
    if w2:
        if C.sha256(C.absp(w2["file"])) != w2["sha256"]:
            raise SystemExit(f"{w2['file']}: sha256 differs from the freeze manifest")
        man = C.load_json(w2["file"])["models"]
        for g in w2["groups"]:
            if man[g][0]["service"] != svc:
                continue
            for k, e in enumerate(man[g]):
                verify_entry(e, w2["record_sha256"][g][k])
            bases[g] = man[g]
    out = []
    for b in C.BRANCHES:                    # the seeds of a group on one set one after another (apply_model cache)
        data = fz["datasets"][f"d2xfresh_{b}"]["dir"]
        for g, lst in list(new.items()) + list(frozen.items()):
            out += [(g, k, e, data, b) for k, e in enumerate(lst)]
        if b == "B":
            for g, lst in bases.items():
                out += [(g, k, e, data, b) for k, e in enumerate(lst)]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("S", "noS"))
    ap.add_argument("--target", required=True, choices=("dev", "fresh"))
    ap.add_argument("--out", default=None, help="output directory (default results/article_d2/o1/{predictions,dev_predictions})")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--check-only", action="store_true", help="the checks of this variant only, nothing applied")
    a = ap.parse_args()
    if SERVICE_ON != (a.variant == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    if os.environ.get("DTCG_DROP_FEATURES"):
        raise SystemExit("run without DTCG_DROP_FEATURES")
    if a.target == "dev":
        jobs = dev_jobs(a.variant)
        out = Path(a.out) if a.out else C.out_path(C.DEV_PRED)
    else:
        fz = C.load_json(C.FREEZE)
        jobs = fresh_jobs(a.variant, fz)
        out = Path(a.out) if a.out else C.out_path(C.PRED)
    if a.check_only:
        print(f"{a.variant} ({a.target}): checks passed, {len(jobs)} applications")
        return 0
    from dt_catgard.article.apply import apply_model
    from dt_catgard.article.fresh_eval import as_recorded
    cache_ds: dict = {}
    dev_ends = None
    for g, k, e, data, branch in jobs:
        dest = out / g / f"{k:02d}.npz" if branch is None else out / branch / g / f"{k:02d}.npz"
        if dest.exists():
            continue
        ends = None
        if a.target == "dev":
            if dev_ends is None:
                dev_ends = C.ends_of_runs(C.load_light(C.DEV_SET, service=False), C.VAL_RUNS_X)
            ends = dev_ends
        chunk = BASE_CHUNK if g in C.WAVE2_BASES else None
        df = as_recorded(apply_model(str(entry_dir(e)), str(C.absp(data)), ends, a.device, chunk=chunk, cache=cache_ds))
        save(df, dest)
        print(f"{time.strftime('%H:%M:%S')} {branch or 'd2xdev'} {g} #{k}: {len(df)} windows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
