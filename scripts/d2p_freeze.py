"""Freeze of wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main repository,
section 1, step 3: "заморозка post hoc ... коммит. Только после него применение к свежим наборам и оценка").

  thresholds   results/article_d2/posthoc/thresholds.json: for every new model and seed the thresholds of FPR 1 % and
               0.1 % on the normal windows of its validation predictions (measures.val_thresholds) with the numbers of
               validation windows; for the groups trained on d2rdevu also the matched-cost threshold (d2r_common.
               matched_threshold: at most 10 % of the validation flash-crowd windows of both training shapes above it)
               and the ensembles of their seeds (d2r_eval.ensemble: mean p_0 of validation). Development data only.
  manifest     results/article_d2/posthoc/freeze/manifest.json: sha256 of every new model (model.pt / model.pkl,
               record.json, ae_ref.npz), of its validation predictions, of the search points and summaries of the
               boosting, of thresholds.json, of the four freeze manifests of the D2 studies and of the record.json of
               the frozen models wave 2 applies again, of the data sets (training and fresh), of the copies
               (data/posthoc), of the scenario logs, of the code and configurations, and the git head. Checks first
               (each stops the freeze): every model is there; its training set is the frozen one as its process loaded
               it (dataset_fingerprint with its DTCG_SERVICE and DTCG_DROP_FEATURES); its split digest is the one of
               its configuration (validation runs, data.split.exclude_flash_train); its scaler is the refit on that
               training part with exactly its dropped features masked (data.store.check_drop against the refit without
               the drop); the boosting and the autoencoder were trained on the full input (train.baseline_inputs: full;
               4985 features with S, 3585 without, by metrics.json / ae_ref.npz); the boosting of the declared form with
               configuration 16; the exclusion of the realistic crowd found crowds of every excluded shape and dropped
               training windows; every DT-CATGARD and boosting model and every point of the search was trained by the
               code of the tag d2posthoc2 (record.json -> code: a commit whose src/, scripts/ and configs/ equal the
               tag's, no tracked file changed at the start; the autoencoder's record has no code field and is listed as
               not checked); the copies were built from the current fresh data sets by the d2p_mask_sets.py of the tag.

    python scripts/d2p_freeze.py thresholds
    python scripts/d2p_freeze.py manifest
Run without DTCG_SERVICE and DTCG_DROP_FEATURES (the checks start one process per variant with its own).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run the freeze without DTCG_SERVICE and DTCG_DROP_FEATURES")
TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from d2p_w2common import (CODE_TAG, CONFIG, DEV, FREEZE, FRESH, FROZEN, FROZEN_MANIFESTS, GROUPS, MASK_BASES,  # noqa: E402
                          N_SEARCH, ROOT, SEARCH, THRESHOLDS, absp, copy_dir, copy_variants, load_json, model_dir,
                          search_dir, sha256)

N_FEATURES = {True: 4985, False: 3585}           # full input of the twin, fig3_1 (plan, section 6)
CAP = 0.10                                         # matched cost: 10 % of the validation flash-crowd windows
TRAIN_SHAPES = ("flash_crowd", "flash_sessions")    # d2r_common.TRAIN_SHAPES


def rel(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(Path(p).resolve())


def val_flash(val: pd.DataFrame, dataset: str) -> np.ndarray:
    from d2r_common import flash_masks
    return flash_masks(val, absp(DEV[dataset]), TRAIN_SHAPES)["all"]


def seed_thresholds(val: pd.DataFrame, dataset: str) -> dict:
    """{"0.01", "0.001"[, "matched"]} and the numbers of validation windows behind them."""
    from dt_catgard.article.measures import val_thresholds
    from d2r_common import matched_threshold
    t = {str(k): v for k, v in val_thresholds(val).items()}
    out = dict(thresholds=t, normal_windows=int((val["y_true"] == 0).sum()), windows=int(len(val)))
    if dataset == "d2rdevu_fig3_1":
        fl = val_flash(val, dataset)
        t["matched"] = matched_threshold(1.0 - val["p_0"].to_numpy()[fl], CAP)
        out["flash_windows"] = int(fl.sum())
    return out


def thresholds() -> int:
    out = {}
    for g, d in GROUPS.items():
        rows, vals = [], []
        for k in range(d["seeds"]):
            vp = absp(model_dir(g, k)) / "val_predictions.csv"
            if not vp.exists():
                raise SystemExit(f"missing {vp}: train first (scripts/d2p_train.py)")
            v = pd.read_csv(vp)
            vals.append(v)
            rows.append(dict(seed=k, val=rel(vp), val_sha256=sha256(vp), **seed_thresholds(v, d["dataset"])))
        out[g] = dict(seeds=rows)
        if d["dataset"] == "d2rdevu_fig3_1":                   # ensembles of the fourth study's variants
            vs = [v.sort_values("id", kind="stable").reset_index(drop=True) for v in vals]
            for v in vs[1:]:
                if not np.array_equal(v["id"].to_numpy(), vs[0]["id"].to_numpy()):
                    raise SystemExit(f"{g}: validation windows differ between seeds")
            ve = vs[0].copy()
            ve["p_0"] = np.mean([v["p_0"].to_numpy() for v in vs], axis=0)
            out[g]["ensemble"] = seed_thresholds(ve, d["dataset"])
    res = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), cap=CAP, train_shapes=list(TRAIN_SHAPES), groups=out)
    p = absp(THRESHOLDS)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(f"{p}: thresholds of {sum(len(v['seeds']) for v in out.values())} models, sha256 {sha256(p)}")
    return 0


# ------------------------------------------------------------------------------------------ checks of the training
CHECK = r"""
import json, os, sys
sys.path.insert(0, {src!r})
from dt_catgard.config import load_config
from dt_catgard.data.store import TickDataset, check_drop
from dt_catgard.data.windows import Scaler, exclude_train_ticks, flash_ticks, val_run_split
req = json.loads(sys.argv[1])
drop = os.environ.get("DTCG_DROP_FEATURES") or None
cfg = load_config(req["config"])
ds = TickDataset.load(req["dataset"])                        # as the model's process loaded it
fp = ds.fingerprint()
w, h, s = cfg.telemetry.window, cfg.telemetry.horizon, cfg.data.split
split = val_run_split(ds, w, h, s.val_runs, s.purge)
excl = sorted(req.get("exclude_flash_train") or [])
info = {{}}
if excl:
    bad, found = flash_ticks(ds, excl, cfg.telemetry.tick_ms / 1000.0)
    split, n = exclude_train_ticks(split, bad, "exclude_flash_train=" + ",".join(excl))
    info = dict(flash_crowds_found=found, flash_ticks=int(bad.sum()), flash_train_windows_dropped=n)
os.environ.pop("DTCG_DROP_FEATURES", None)
full = TickDataset.load(req["dataset"]) if drop else ds     # the same data without the drop: the expected scaler
expected = Scaler.fit(full, split.part_ticks("train"), cfg.data.scaling.signed_log, cfg.data.scaling.clip).to_dict()
out = dict(fingerprint=fp, split_digest=split.digest(), n_train=int(len(split.train)), n_val=int(len(split.val)),
           val_runs=list(s.val_runs), records={{}}, **info)
for path in req["records"]:
    rec = json.load(open(path))
    # the autoencoder's record has no data set fingerprint (article.baselines.run_ae): its split digest and its scaler,
    # refitted here on the frozen data set, stand for it
    r = dict(fingerprint_ok=rec.get("dataset_fingerprint", fp) == fp, fingerprint_in_record="dataset_fingerprint" in rec,
             split_ok=rec.get("split_digest") == split.digest(),
             val_runs_ok=list(rec["config"]["data"]["split"]["val_runs"]) == list(s.val_runs))
    try:
        r["drop"] = check_drop(rec["scaler"], drop, expected)
        r["scaler_ok"] = True
    except ValueError as e:
        r["scaler_ok"], r["error"] = False, str(e)
    out["records"][path] = r
print("RESULT " + json.dumps(out))
"""


def exclusion_of(sets) -> tuple:
    """The shapes of data.split.exclude_flash_train in a group's --set options, read as the CLI reads them (YAML)."""
    import yaml
    out = ()
    for x in sets or ():
        if x.startswith("data.split.exclude_flash_train="):
            v = yaml.safe_load(x.split("=", 1)[1])
            out = tuple(str(k) for k in (v if isinstance(v, list) else [v]) if k is not None)
    return out


def combos() -> dict:
    """{(training set, S, drop, exclusion): [record.json paths]} of every new model and every search point."""
    out = {}
    for g, d in GROUPS.items():
        excl = exclusion_of(d.get("sets", ()))
        key = (d["dataset"], d["service"], d["drop"], excl)
        for k in range(d["seeds"]):
            out.setdefault(key, []).append(str(absp(model_dir(g, k)) / "record.json"))
        if g in SEARCH:
            for i in range(N_SEARCH):
                out.setdefault(key, []).append(str(absp(search_dir(g)) / f"c{i:02d}" / "seed_00" / "record.json"))
    return out


def run_check(dataset: str, service: bool, drop, excl, recs: list) -> dict:
    """One process with the DTCG_SERVICE and DTCG_DROP_FEATURES of the models: the fingerprint of the training set as they
    loaded it, the split of the configuration, the expected scaler, and the check of every record."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("DTCG_")}
    if service:
        env["DTCG_SERVICE"] = "1"
    if drop:
        env["DTCG_DROP_FEATURES"] = drop
    req = dict(config=str(TREE / CONFIG[dataset]), dataset=str(absp(DEV[dataset])), records=recs,
               exclude_flash_train=list(excl))
    r = subprocess.run([sys.executable, "-I", "-c", CHECK.format(src=str(TREE / "src")), json.dumps(req)],
                       capture_output=True, text=True, env=env)
    line = next((x for x in r.stdout.splitlines() if x.startswith("RESULT ")), None)
    if r.returncode or line is None:
        raise SystemExit(f"check of {dataset} (S {service}, drop {drop}, exclusion {excl}) failed:\n{r.stderr[-2000:]}")
    return json.loads(line[len("RESULT "):])


def check_training() -> dict:
    report = {}
    for (dataset, service, drop, excl), recs in combos().items():
        res = run_check(dataset, service, drop, excl, recs)
        for path, c in res["records"].items():
            bad = [k for k in ("fingerprint_ok", "split_ok", "val_runs_ok", "scaler_ok") if not c[k]]
            if bad:
                raise SystemExit(f"{path}: {', '.join(bad)} {c.get('error', '')}")
        if excl:                     # the exclusion found crowds of every shape and dropped training windows (3.8)
            found = res.get("flash_crowds_found") or {}
            if any(int(found.get(k, 0)) <= 0 for k in excl) or int(res.get("flash_train_windows_dropped", 0)) <= 0:
                raise SystemExit(f"{dataset} exclusion {excl}: crowds found {found}, training windows dropped "
                                 f"{res.get('flash_train_windows_dropped')} -- the exclusion did not act")
        key = f"{dataset}|{'S' if service else 'noS'}|{drop or '-'}|{','.join(excl) or '-'}"
        report[key] = {k: v for k, v in res.items() if k != "records"} | dict(models=len(recs))
        print(f"checked {key}: {len(recs)} records, split {res['split_digest'][:12]}, fingerprint {res['fingerprint'][:12]}",
              flush=True)
    return report


def git_out(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "--no-optional-locks", "-C", str(TREE), *args], capture_output=True)


def tag_commit(tag: str = CODE_TAG) -> str:
    r = git_out("rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}")
    out = r.stdout.decode().strip()
    if r.returncode or not out:
        raise SystemExit(f"no tag {tag}: the freeze checks the code of every model against it")
    return out


def tag_file_sha256(path: str, ref: str) -> str:
    """sha256 of a file as committed at ref (git show <ref>:<path>)."""
    r = git_out("show", f"{ref}:{path}")
    if r.returncode:
        raise SystemExit(f"{path} is not in {ref}: {r.stderr.decode().strip()}")
    return hashlib.sha256(r.stdout).hexdigest()


def check_code(paths, ref_commit: str, tag: str = CODE_TAG) -> dict:
    """Code review of 13.11.2026, 3.5: every model was trained by the code of the tag. record.json -> code
    (dt_catgard.utils.repro.git_revision when the training started) has to name a commit whose src/, scripts/ and
    configs/ equal those of the tag (git diff --quiet; HEAD may move by commits of results during the queue) with no
    tracked file of the tree changed (dirty false). The autoencoder's record (article.baselines.run_ae) has no code
    field: such a record of an ae_twin directory is listed as not checked, of any other model it stops the freeze."""
    same, bad, unchecked, n = {}, [], [], 0
    for p in paths:
        p = Path(p)
        rec = json.loads(p.read_text())
        code = rec.get("code")
        if code is None:
            (unchecked if "ae_twin" in p.parts else bad).append(f"{rel(p)}: no code field in record.json")
            continue
        c = str(code.get("commit") or "")
        if c not in same:
            same[c] = bool(c) and git_out("diff", "--quiet", ref_commit, c, "--", "src", "scripts", "configs").returncode == 0
        n += 1
        why = ([] if same[c] else [f"commit {c[:12] or '?'}: src/, scripts/ or configs/ differ from the tag {tag}"]) + \
              ([] if code.get("dirty") is False else ["tracked files of the tree changed when the training started"])
        if why:
            bad.append(f"{rel(p)}: " + "; ".join(why))
    if bad:
        raise SystemExit(f"{len(bad)} models not trained by the code of the tag {tag}:\n" + "\n".join(bad[:40]))
    return dict(tag=tag, tag_commit=ref_commit, training_commits=sorted(same), records_checked=n,
                not_checked_no_code_field=sorted(unchecked))


def entry(g: str, k: int) -> dict:
    d = GROUPS[g]
    sd = absp(model_dir(g, k))
    files = {f: sha256(sd / f) for f in ("model.pt", "model.pkl", "record.json", "ae_ref.npz") if (sd / f).exists()}
    if "record.json" not in files or not ({"model.pt", "model.pkl"} & set(files)):
        raise SystemExit(f"{sd}: model or record.json missing")
    rec = json.loads((sd / "record.json").read_text())
    e = dict(dir=model_dir(g, k), service=d["service"], drop=d["drop"], model=d["model"], dataset=d["dataset"],
             files=files, val=f"{model_dir(g, k)}/val_predictions.csv", val_sha256=sha256(sd / "val_predictions.csv"),
             split_digest=rec.get("split_digest"), dataset_fingerprint=rec.get("dataset_fingerprint"),
             temperature=rec.get("temperature"), epsilon=rec.get("epsilon"))
    cfg = rec.get("config") or {}
    if d["model"] in ("hgb_twin", "ae_twin"):
        if cfg.get("train", {}).get("baseline_inputs") != "full":
            raise SystemExit(f"{sd}: train.baseline_inputs is not full")
        if d["model"] == "hgb_twin":
            n = json.loads((sd / "metrics.json").read_text())["training"]["n_features"]
            if g not in SEARCH:                   # the declared form: configuration 16 (the finals: search_block)
                from d2p_train import hgb_conf
                if rec.get("params") != hgb_conf():
                    raise SystemExit(f"{sd}: params {rec.get('params')} are not configuration 16")
        else:
            n = int(len(np.load(sd / "ae_ref.npz")["mu"]))      # run_ae writes no feature count to metrics.json
        if n != N_FEATURES[d["service"]]:
            raise SystemExit(f"{sd}: {n} input features, expected {N_FEATURES[d['service']]}")
        e["n_features"] = n
    else:
        if bool(rec.get("service")) != d["service"]:
            raise SystemExit(f"{sd}: record.json service {rec.get('service')}, expected {d['service']}")
        if d.get("sets") and "model.use_graph=false" in d["sets"] and cfg["model"]["use_graph"]:
            raise SystemExit(f"{sd}: model.use_graph is not false")
        if d.get("sets") and any(x.startswith("data.split.exclude_flash") for x in d["sets"]) \
                and not cfg["data"]["split"].get("exclude_flash_train"):
            raise SystemExit(f"{sd}: data.split.exclude_flash_train not set")
    return e


def search_block(g: str) -> dict:
    sd = absp(search_dir(g))
    summ = sd / "summary.json"
    if not summ.exists():
        raise SystemExit(f"missing {summ}: the selection of the search (scripts/d2p_train.py)")
    s = json.loads(summ.read_text())
    if len(s["rows"]) != N_SEARCH or sum(bool(r["selected"]) for r in s["rows"]) != 1:
        raise SystemExit(f"{summ}: not {N_SEARCH} points with one selected")
    points = []
    for i in range(N_SEARCH):
        p = sd / f"c{i:02d}" / "seed_00"
        n = json.loads((p / "metrics.json").read_text())["training"]["n_features"]
        if n != N_FEATURES[GROUPS[g]["service"]]:
            raise SystemExit(f"{p}: {n} input features")
        points.append(dict(index=i, dir=rel(p), record_sha256=sha256(p / "record.json"),
                           model_sha256=sha256(p / "model.pkl"), val_sha256=sha256(p / "val_predictions.csv")))
    sel = next(r for r in s["rows"] if r["selected"])
    final = [json.loads((absp(model_dir(g, k)) / "record.json").read_text()).get("params") for k in range(GROUPS[g]["seeds"])]
    if any(f != sel["config"] for f in final):
        raise SystemExit(f"{g}: the final models were not trained with the selected configuration c{sel['index']:02d}")
    return dict(summary=rel(summ), summary_sha256=sha256(summ), selected=sel["index"], selected_config=sel["config"],
                points=points)


def dataset_files(d: str) -> dict:
    p = absp(d)
    return {f: sha256(p / f) for f in ("ticks.npz", "meta.json", "d2_build.json", "copy.json") if (p / f).exists()}


def manifest() -> int:
    t0 = time.time()
    thr = absp(THRESHOLDS)
    if not thr.exists():
        raise SystemExit(f"missing {thr}: run `d2p_freeze.py thresholds` first")
    tvals = json.loads(thr.read_text())
    models = {g: [entry(g, k) for k in range(d["seeds"])] for g, d in GROUPS.items()}
    for g, lst in models.items():                       # thresholds.json from the same validation predictions
        for e, t in zip(lst, tvals["groups"][g]["seeds"]):
            if e["val_sha256"] != t["val_sha256"]:
                raise SystemExit(f"{g}: thresholds.json was computed from other validation predictions")
    search = {g: search_block(g) for g in SEARCH}
    ref = tag_commit()
    code_check = check_code([p for recs in combos().values() for p in recs], ref)
    training = check_training()
    frozen = {}
    for f in FROZEN_MANIFESTS:
        frozen[f] = dict(sha256=sha256(f))
    applied = {}
    for g, f in FROZEN.items():
        lst = load_json(f)["models"][g]
        applied[g] = dict(manifest=f, record_sha256=[sha256(absp(e["dir"]) / "record.json") for e in lst],
                          model_sha256=[e["files"] for e in lst])
        for e in lst:                                    # the frozen files as their manifest recorded them
            for fn, h in e["files"].items():
                if sha256(absp(e["dir"]) / fn) != h:
                    raise SystemExit(f"{e['dir']}/{fn}: sha256 differs from {f}")
    data = {name: dict(dir=d, files=dataset_files(d)) for name, d in list(DEV.items()) + list(FRESH.items())}
    copies = {}
    script_sha = tag_file_sha256("scripts/d2p_mask_sets.py", ref)       # the copies were built by the code of the tag
    for base in MASK_BASES:
        src = dataset_files(FRESH[base])
        for fam, vs in copy_variants().items():
            for v in vs:
                d = copy_dir(base, v)
                if not (absp(d) / "copy.json").exists():
                    raise SystemExit(f"missing copy {d}: scripts/d2p_mask_sets.py build --base {base} --family {fam}")
                info = json.loads((absp(d) / "copy.json").read_text())
                if info["source_sha256"]["ticks.npz"] != src["ticks.npz"] or info["files"]["ticks.npz"] != sha256(absp(d) / "ticks.npz"):
                    raise SystemExit(f"{d}: built from another source or changed since")
                if info.get("script_sha256") != script_sha:
                    raise SystemExit(f"{d}: built by another scripts/d2p_mask_sets.py than the one of the tag {CODE_TAG}")
                copies[f"{base}__{v}"] = dict(dir=d, base=base, family=fam, variant=v, files=dataset_files(d))
    scen = {}
    for d in list(DEV.values()) + list(FRESH.values()):
        for rd in load_json(f"{d}/meta.json")["run_dirs"]:
            scen[str(rd)] = sha256(Path(rd) / "scenario.jsonl")
    code = {}
    for pat in ("src/**/*.py", "scripts/d2*", "configs/*.yaml"):
        for p in sorted(TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                code[str(p.relative_to(TREE))] = sha256(p)
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"),
               protocol="docs/article_d2/protocol_posthoc.md (main repository, declared 13.11.2026, sha256 afaac468...)",
               models=models, search=search, thresholds=dict(file=THRESHOLDS, sha256=sha256(thr)), training=training,
               code_of_models=code_check, copies_script_sha256=script_sha,
               frozen_manifests=frozen, frozen_applied=applied, datasets=data, copies=copies, scenario_sha256=scen,
               code_sha256=code, git_head_before_freeze_commit=head)
    out = absp(FREEZE)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"{out}: {sum(len(v) for v in models.values())} new models, {len(copies)} copies, sha256 {sha256(out)} "
          f"({time.time() - t0:.0f} s)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("thresholds", "manifest"))
    a = ap.parse_args()
    return thresholds() if a.mode == "thresholds" else manifest()


if __name__ == "__main__":
    sys.exit(main())
