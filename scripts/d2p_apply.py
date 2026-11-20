"""Application of wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main repository,
sections 1 (step 3) and 5), run by scripts/d2p_wave2.sh after the commit of the post hoc freeze. Refuses to run when
results/article_d2/posthoc/freeze/manifest.json or thresholds.json is not committed, when src/, scripts/ or configs/
differ from the commit or from the code the manifest recorded, or when a file differs from its manifest (new models,
validation predictions, frozen models by their own manifests, data sets, copies).

Jobs (predictions go to results/article_d2/posthoc/predictions/<set>/<group>/<k>.npz, at the precision of the recorded
validation predictions, article.fresh_eval.as_recorded; a rerun after a technical failure resumes):
  new models       every group of d2p_w2common.GROUPS on the fresh sets of section 5 (boosting and autoencoder in parts
                   of 200 000 windows, article.apply chunk);
  control          frozen dtcatgard_S on d2fresh and frozen dtcatgard_Sr on d2rfresh as they are (set <base>__intact):
                   the reference of [П] 1 (д) and [П] 14 without the mask and without the corruption applied again on
                   this machine; every file is compared with the saved predictions of the opening (sha256 against
                   results/article_d2/posthoc/predictions_sha256.txt) and the largest difference is written to the log
                   and to predictions/noise_<variant>_<kinds>.json -- a measure of the run-to-run noise of the
                   application on the GPU (index_add_ of the graph layers is not deterministic on CUDA), never a
                   refusal (code review of 13.11.2026, 3.7). The evaluation does not read these files;
  [П] 1 (д)        frozen dtcatgard_S on the 12 masked copies of d2fresh, frozen dtcatgard_Sr on those of d2rfresh;
  [П] 14           the same models on the 13 corrupted copies of each;
  [П] 7 part M     frozen dtcatgard_S and dtcatgard_noS on d2s with the normalisation refitted on every tick of r1701
                   and r1702 (Scaler.fit with the model's signed_log and clip; saved next to the predictions); the
                   weights, temperature and ε are the model's (set d2s__renorm);
  [П] 16, 2nd half frozen dtcatgard_Sr, dtcatgard_noSr, dtcatgard_Sr_notime on d2fresh.

Files and their sha256 (code review of 13.11.2026, 3.2 and 3.6): a prediction is written to <k>.part.npz, its sha256 is
recorded under the final name in predictions/sha256_<variant>_<kinds>.json (one record per file over all these
files, under an exclusive lock of predictions/.sha256.lock), and only then the file is renamed to <k>.npz. A file
counts as done only when it exists and its sha256 equals its record; otherwise it is computed again. One process per
variant and family of files (dtcatgard models, bases) at a time: a second one stops at the start (lock
predictions/.apply_<variant>_<family>.lock, released by the kernel when the process ends).

    DTCG_SERVICE=1 python scripts/d2p_apply.py --variant S [--device cuda] [--kinds dtcatgard|bases|all] [--check-only]
    python scripts/d2p_apply.py --variant noS [--device cuda] [--kinds ...]
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
from d2p_w2common import (CHUNK, FREEZE, FRESH, FROZEN, GROUPS, MASK_BASES, PRED, RENORM_RUNS, ROOT, THRESHOLDS,  # noqa: E402
                          absp, copy_dir, copy_variants, load_json, model_dir, sha256)
from dt_catgard.schema import SERVICE_ON  # noqa: E402

BASE_MODELS = ("hgb_twin", "ae_twin")
# saved predictions of the openings (manifest of the post hoc plan, its sha256 written in the plan, section 2): the
# reference of the control applications
OPENING_PRED = {"d2fresh": "results/article_d2/fresh/predictions", "d2rfresh": "results/article_d2/random/predictions"}
PRED_MANIFEST = "results/article_d2/posthoc/predictions_sha256.txt"
PRED_MANIFEST_SHA256 = "f59f38262f68bbba76036df84f53c9fa7eaabbd5ab6d8365bf12576b77c3ea15"


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "--no-optional-locks", "-C", str(TREE), *args], capture_output=True, text=True)


def require_commit(fz: dict) -> None:
    """The post hoc freeze is committed, the code is the code of the commit and of the manifest."""
    for f in (FREEZE, THRESHOLDS):
        if git("ls-files", "--error-unmatch", f).returncode:
            raise SystemExit(f"{f} is not committed: application only after the freeze commit")
    if git("diff", "--quiet", "HEAD", "--", FREEZE, THRESHOLDS, "src", "scripts", "configs").returncode:
        raise SystemExit("src/, scripts/, configs/ or the freeze differ from the commit: application refused")
    if git("ls-files", "--others", "--exclude-standard", "--", "src", "scripts", "configs").stdout.strip():
        raise SystemExit("untracked files in src/, scripts/ or configs/: application refused")
    now = {}
    for pat in ("src/**/*.py", "scripts/d2*", "configs/*.yaml"):
        for p in sorted(TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                now[str(p.relative_to(TREE))] = sha256(p)
    if now != fz["code_sha256"]:
        diff = sorted(set(now) ^ set(fz["code_sha256"]) | {k for k in now if fz["code_sha256"].get(k) != now[k]})
        raise SystemExit("the code differs from the code of the freeze manifest: " + ", ".join(diff[:10]))


def verify_entry(e: dict) -> None:
    d = absp(e["dir"])
    for f, h in e["files"].items():
        if sha256(d / f) != h:
            raise SystemExit(f"{d / f}: sha256 differs from its manifest")
    if sha256(absp(e["val"])) != e["val_sha256"]:
        raise SystemExit(f"{e['val']}: sha256 differs from its manifest")


def verify(fz: dict, variant: str) -> None:
    if sha256(THRESHOLDS) != fz["thresholds"]["sha256"]:
        raise SystemExit(f"{THRESHOLDS}: sha256 differs from the freeze manifest")
    for f, v in fz["frozen_manifests"].items():
        if sha256(f) != v["sha256"]:
            raise SystemExit(f"{f}: sha256 differs from the post hoc freeze manifest")
    for g, lst in fz["models"].items():
        if lst[0]["service"] == (variant == "S"):
            for e in lst:
                verify_entry(e)
    for g, a in fz["frozen_applied"].items():
        for e, h in zip(load_json(FROZEN[g])["models"][g], a["record_sha256"]):
            verify_entry(e)
            if sha256(absp(e["dir"]) / "record.json") != h:
                raise SystemExit(f"{e['dir']}/record.json: sha256 differs from the post hoc freeze manifest")
    for block in ("datasets", "copies"):
        for name, d in fz[block].items():
            for f, h in d["files"].items():
                if sha256(absp(d["dir"]) / f) != h:
                    raise SystemExit(f"{d['dir']}/{f}: sha256 differs from the post hoc freeze manifest")


def jobs(fz: dict, variant: str, kinds: str) -> list:
    """(item, group, seed, model dir, drop, data set dir, set key, options) of this variant."""
    svc = variant == "S"
    out = []
    for g, d in GROUPS.items():
        if d["service"] != svc:
            continue
        base = d["model"] in BASE_MODELS
        if (kinds == "dtcatgard" and base) or (kinds == "bases" and not base):
            continue
        for key in d["apply"]:                 # the seeds of a group on one set one after another: the data set and
            for k in range(d["seeds"]):        # its window tensors are loaded once (article.apply cache)
                out.append(dict(item=d["item"], group=g, seed=k, dir=model_dir(g, k), drop=d["drop"], data=FRESH[key],
                                key=key, chunk=CHUNK if base else None, renorm=False))
    if kinds == "bases":
        return out
    frozen = {g: load_json(FROZEN[g])["models"][g] for g in FROZEN}
    if svc:
        for base, g in MASK_BASES.items():           # control: the reference set as it is, applied again (3.7)
            for k, e in enumerate(frozen[g]):
                out.append(dict(item="ctl", group=g, seed=k, dir=e["dir"], drop=e.get("drop"), data=FRESH[base],
                                key=f"{base}__intact", chunk=None, renorm=False, control=base, val=e["val"]))
        for base, g in MASK_BASES.items():
            for fam, vs in copy_variants().items():
                for v in vs:
                    for k, e in enumerate(frozen[g]):
                        out.append(dict(item="1d" if fam == "mask" else "14", group=g, seed=k, dir=e["dir"],
                                        drop=e.get("drop"), data=copy_dir(base, v), key=f"{base}__{v}", chunk=None,
                                        renorm=False))
    for g in ("dtcatgard_S",) if svc else ("dtcatgard_noS",):              # [П] 7 part M
        for k, e in enumerate(frozen[g]):
            out.append(dict(item="7m", group=g, seed=k, dir=e["dir"], drop=None, data=FRESH["d2s"], key="d2s__renorm",
                            chunk=None, renorm=True))
    for g in ("dtcatgard_Sr", "dtcatgard_Sr_notime") if svc else ("dtcatgard_noSr",):   # [П] 16, second half
        for k, e in enumerate(frozen[g]):
            out.append(dict(item="16b", group=g, seed=k, dir=e["dir"], drop=e.get("drop"), data=FRESH["d2fresh"],
                            key="d2fresh", chunk=None, renorm=False))
    for j in out:
        if frozen.get(j["group"]) is not None and (j["drop"] or None) != (frozen[j["group"]][j["seed"]].get("drop") or None):
            raise SystemExit(f"{j['group']}: drop differs from its manifest")
    return out


def renorm_scaler(model_dir_: Path, dataset_dir: Path, runs=RENORM_RUNS):
    """[П] 7 part M: the scaler of the model's configuration (signed_log, clip) fitted on every tick of r1701 and r1702
    of the data set (as training fits it on every tick of its training part)."""
    from dt_catgard.article.apply import config_of
    from dt_catgard.data.store import TickDataset
    from dt_catgard.data.windows import Scaler
    rec = json.loads((model_dir_ / "record.json").read_text())
    cfg = config_of(rec)
    ds = TickDataset.load(str(dataset_dir))
    names = [Path(str(d)).name for d in ds.meta["run_dirs"]]
    ids = list(dict.fromkeys(ds.run_id.tolist()))
    sel = [ids[names.index(r)] for r in runs]
    ticks = np.flatnonzero(np.isin(ds.run_id, sel))
    return Scaler.fit(ds, ticks, cfg.data.scaling.signed_log, cfg.data.scaling.clip), int(len(ticks))


CACHE: dict = {}          # the data set of the previous application (article.apply_model cache)
LOCKS: list = []          # open lock files of this process (released by the kernel when it ends)


def families(kinds: str) -> tuple:
    return ("dtcatgard", "bases") if kinds == "all" else (kinds,)


def take_process_lock(out_dir: Path, variant: str, kinds: str) -> None:
    """One process per variant and family of files at a time (code review of 13.11.2026, 3.2): an exclusive lock that
    is never waited for -- a second process with the same files stops here."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for fam in families(kinds):
        fh = open(out_dir / f".apply_{variant}_{fam}.lock", "a+")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"another d2p_apply.py --variant {variant} with the {fam} files is running: not started")
        fh.seek(0)
        fh.truncate()
        fh.write(f"{os.getpid()} {time.strftime('%d.%m %H:%M:%S')}\n")
        fh.flush()
        LOCKS.append(fh)


@contextlib.contextmanager
def records_lock(out_dir: Path):
    """Exclusive lock around every read-modify-write of the sha256 records (the GPU and the bases' processes write at
    the same time, each its own record file, and a file is recorded in one of them only)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / ".sha256.lock", "a+") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def recorded(out_dir: Path) -> dict:
    """{path relative to the predictions directory: sha256} over every record file (each written atomically)."""
    out = {}
    for man in sorted(out_dir.glob("sha256_*.json")):
        out.update(json.loads(man.read_text()))
    return out


def _write_json(path: Path, d: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(d, indent=0, sort_keys=True) + "\n")
    tmp.replace(path)


def record_output(out_dir: Path, tag: str, rel: str, h: str) -> None:
    """sha256 h of the prediction file rel (relative to the predictions directory) in sha256_<tag>.json; an earlier
    record of the same file in another record file is removed, so that the evaluation (which reads them all) finds one
    record per file."""
    with records_lock(out_dir):
        for man in sorted(out_dir.glob("sha256_*.json")):
            if man.name != f"sha256_{tag}.json":
                d = json.loads(man.read_text())
                if rel in d:
                    del d[rel]
                    _write_json(man, d)
        man = out_dir / f"sha256_{tag}.json"
        d = json.loads(man.read_text()) if man.exists() else {}
        d[rel] = h
        _write_json(man, d)


def control_compare(j: dict, path: Path) -> dict:
    """Control application (3.7): the file against the saved prediction of the same model and seed at the opening
    (sha256 against the post hoc manifest of the saved predictions): largest |difference| of p_0 ... p_4, windows with
    any difference, windows whose decision changed (y_pred, and the score 1 - p_0 above the frozen thresholds of FPR 1 %
    and 0.1 % of the seed, measures.val_thresholds on its validation predictions). Never a refusal: a reference that
    cannot be verified is written down as such."""
    from dt_catgard.article.measures import val_thresholds
    import pandas as pd
    ref = f"{OPENING_PRED[j['control']]}/{j['group']}/{j['seed']:02d}.npz"
    man = absp(PRED_MANIFEST)
    want = {}
    if man.exists() and sha256(man) == PRED_MANIFEST_SHA256:
        for line in man.read_text().splitlines():
            if line.strip():
                h, p = line.split(None, 1)
                want[p.strip()] = h
    if want.get(ref) is None or not absp(ref).exists() or sha256(ref) != want[ref]:
        return dict(reference=ref, same_windows=False, verified=False,
                    error=f"the reference or {PRED_MANIFEST} is missing or differs from its sha256")
    a, b = np.load(path, allow_pickle=False), np.load(absp(ref), allow_pickle=False)
    oa, ob = np.argsort(a["id"], kind="stable"), np.argsort(b["id"], kind="stable")
    if not np.array_equal(a["id"][oa], b["id"][ob]):
        return dict(reference=ref, same_windows=False, verified=True, windows=int(len(oa)),
                    windows_reference=int(len(ob)))
    probs = [f"p_{c}" for c in range(5)]
    dp = np.stack([np.abs(a[c][oa] - b[c][ob]) for c in probs], axis=1)
    out = dict(reference=ref, same_windows=True, verified=True, windows=int(len(oa)), max_abs_dp=float(dp.max()),
               max_abs_dp0=float(dp[:, 0].max()), windows_changed=int((dp > 0).any(axis=1).sum()),
               decisions_changed=int((a["y_pred"][oa] != b["y_pred"][ob]).sum()))
    th = val_thresholds(pd.read_csv(absp(j["val"])))       # the validation file was checked by verify()
    sa, sb = 1.0 - a["p_0"][oa], 1.0 - b["p_0"][ob]
    out["threshold_decisions_changed"] = {str(f): int(((sa > t) != (sb > t)).sum()) for f, t in th.items()}
    return out


def apply_one(j: dict, device: str, out_dir: Path, done: dict, tag: str) -> str:
    from dt_catgard.article.apply import apply_model
    from dt_catgard.article.fresh_eval import as_recorded
    from dt_catgard.data.store import check_drop
    rel = f"{j['key']}/{j['group']}/{j['seed']:02d}.npz"
    cache = out_dir / rel
    if cache.exists():
        if done.get(rel) is not None and sha256(cache) == done[rel]:
            return "cached"
        print(f"{time.strftime('%d.%m %H:%M:%S')} {rel}: exists without a matching sha256 record -- computed again",
              flush=True)
        cache.unlink()
    d = absp(j["dir"])
    rec = json.loads((d / "record.json").read_text())
    if j["drop"]:
        os.environ["DTCG_DROP_FEATURES"] = j["drop"]
    try:
        check_drop(rec["scaler"], j["drop"])         # the listed features were masked in training (generalised check)
        scaler = None
        if j["renorm"]:
            scaler, n = renorm_scaler(d, absp(j["data"]))
            sp = out_dir / j["key"] / j["group"] / f"{j['seed']:02d}_scaler.json"
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(dict(runs=list(RENORM_RUNS), ticks=n, scaler=scaler.to_dict())) + "\n")
        df = as_recorded(apply_model(str(d), str(absp(j["data"])), None, device, scaler=scaler, chunk=j["chunk"],
                                     cache=CACHE))
    finally:
        os.environ.pop("DTCG_DROP_FEATURES", None)
    cache.parent.mkdir(parents=True, exist_ok=True)
    part = cache.with_name(cache.stem + ".part.npz")
    np.savez_compressed(part, **{c: df[c].to_numpy() for c in df.columns})
    h = sha256(part)
    record_output(out_dir, tag, rel, h)            # the record first: a file under its final name always has one
    part.replace(cache)
    done[rel] = h
    return f"{len(df)} windows"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("S", "noS"))
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--kinds", default="all", choices=("all", "dtcatgard", "bases"),
                    help="dtcatgard: DT-CATGARD models (GPU); bases: boosting and autoencoder of [П] 1 (в)")
    ap.add_argument("--only", nargs="*", default=None, help="items (1a, 1v, 1g, 1e, 1d, 6.1, 6.2, 6.3, 7m, 14, 16b) or groups")
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    if SERVICE_ON != (a.variant == "S"):
        raise SystemExit("--variant S runs with DTCG_SERVICE=1, --variant noS without it")
    if os.environ.get("DTCG_DROP_FEATURES"):
        raise SystemExit("run without DTCG_DROP_FEATURES: the jobs set it themselves")
    fz = load_json(FREEZE)
    require_commit(fz)
    verify(fz, a.variant)
    todo = [j for j in jobs(fz, a.variant, a.kinds) if a.only is None or j["item"] in a.only or j["group"] in a.only]
    print(f"{time.strftime('%d.%m %H:%M:%S')} {a.variant} ({a.kinds}): checks passed, {len(todo)} applications", flush=True)
    if a.check_only:
        return 0
    out_dir = absp(PRED)
    tag = f"{a.variant}_{a.kinds}"
    take_process_lock(out_dir, a.variant, a.kinds)
    done = recorded(out_dir)
    noise_path = out_dir / f"noise_{tag}.json"
    noise = json.loads(noise_path.read_text()) if noise_path.exists() else {}
    for j in todo:
        t0 = time.time()
        r = apply_one(j, a.device, out_dir, done, tag)
        if r != "cached":
            print(f"{time.strftime('%d.%m %H:%M:%S')} [{j['item']}] {j['key']} {j['group']} #{j['seed']}: {r} "
                  f"({time.time() - t0:.0f} s)", flush=True)
        if j.get("control"):
            rel = f"{j['key']}/{j['group']}/{j['seed']:02d}.npz"
            c = control_compare(j, out_dir / rel)
            noise[rel] = dict(c, device=a.device, time=time.strftime("%Y-%m-%d %H:%M:%S %z"))
            _write_json(noise_path, noise)
            if c["same_windows"]:
                print(f"{time.strftime('%d.%m %H:%M:%S')} [ctl] {rel} against the opening: max |dp| {c['max_abs_dp']:.3g} "
                      f"(p_0 {c['max_abs_dp0']:.3g}), windows with a difference {c['windows_changed']} of {c['windows']}, "
                      f"decisions changed {c['decisions_changed']} (argmax), "
                      f"{c['threshold_decisions_changed']} (thresholds of FPR 1 % / 0.1 %)", flush=True)
            elif not c["verified"]:
                print(f"{time.strftime('%d.%m %H:%M:%S')} [ctl] {rel}: not compared -- {c['error']}", flush=True)
            else:
                print(f"{time.strftime('%d.%m %H:%M:%S')} [ctl] {rel}: other windows than the opening "
                      f"({c['windows']} against {c['windows_reference']})", flush=True)
    ctl = [v for k, v in noise.items() if v.get("same_windows")]
    if ctl:
        print(f"{time.strftime('%d.%m %H:%M:%S')} [ctl] {len(ctl)} control applications: largest |dp| "
              f"{max(v['max_abs_dp'] for v in ctl):.3g}, decisions changed at most {max(v['decisions_changed'] for v in ctl)} "
              f"windows ({noise_path.name})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
