"""Freeze of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, section 8): the
manifest results/article_d2/o1/freeze/manifest.json, after the training, the parameter study (b), the thresholds of the
rules and the choice of the flood feature, and the build of the data sets of d2xfresh; committed before
scripts/d2x_open.sh. The pattern of scripts/d2r_freeze.py.

Recorded: the sha256 of the new models (model.pt, record.json, validation predictions); of the files of the recorded
runs of d2xfresh that the evaluation reads (d2x_common.STAND_INPUTS: the stand's scenario logs, request journals,
statistics of slowhttptest, records of the collector, the bounded server and the status pages, summaries); the reference to the manifest
of the fourth study (commit 7c80880; its sha256, equal to the file of that commit, and the sha256 of the record.json of
its models dtcatgard_Sr and dtcatgard_noSr); the rule thresholds (AP by d2xdev, B by d2rdevu) and the flood feature; the
thresholds of the models; the chosen ensemble rules (a) and (b) with the tables of the grid on validation; the power
check of W5 with N of branch AP; the sha256 of the data sets (d2xdevu, d2xdev, d2xfresh of the four branches, d2rdevu)
and of the scenario logs of their runs; the bases of wave 2 of the post hoc analysis when their freeze is committed
before this one (decision 12; else null with the reason); the code (src, scripts/d2*, stand/scripts, stand/mininet with
the templates of the server configurations, configs) and the git head; the families of the hypotheses and the line of
the protocol.
Checks (each stops the freeze): every new model is there, was trained on the frozen union as its process loads it
(dataset_fingerprint with its DTCG_SERVICE), with the declared data set and 22 validation runs, the blocks of the
configuration of configs/d2_random.yaml, one split digest for all, the time features seen in training, by a commit
whose src/ and configs/ equal HEAD's and with no tracked file changed at its start; the thresholds, the parameter study
and the power check were computed from the same files (sha256); the manifest of the fourth study is the file of
commit 7c80880 and the record.json of its models match it.

    python scripts/d2x_freeze.py
"""
from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
import time
from pathlib import Path

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run the freeze without DTCG_SERVICE and DTCG_DROP_FEATURES (the checks start one process per variant)")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402

CONFIG_BLOCKS = ("model", "train", "telemetry", "twin", "calibration", "ensemble", "data")
DATA_FILES = ("ticks.npz", "meta.json", "d2_build.json")
HYPOTHESES = {
    "W1": dict(branch="AP", measure="share of episodes with harm by G1 of the pilot", kinds=list(C.SHT), test="exact "
               "one-sided binomial h > 0.5, Clopper-Pearson 95 %", holm=3, confirmed_when="all three"),
    "W2": dict(branch="AP and B", measure="mean over runs of the share of windows above the rule's validation threshold "
               "of FPR 1 %", rule=dict(C.W2_RULE), bar=0.80, test="bootstrap over runs", holm=6,
               confirmed_when="all six"),
    "W3": dict(branch="AP", measure="with S minus without S, validation FPR 1 %", kinds=list(C.SHT), test="two-level "
               "bootstrap, delta > 0", holm=3, confirmed_when="all three"),
    "W4": dict(branch="AP", measure="DT-CATGARD with S minus rule set R on HTTP-flood windows, equal actual FPR 1 %",
               margin=-0.10, test="5th percentile of delta* above -10 p.p.", holm=1),
    "W5": dict(branch="AP", measure="DT-CATGARD with S minus R on crowds (three forms) and slow clients, equal actual "
               "FPR 1 %", groups={k: list(v) for k, v in C.W5_GROUPS.items()},
               test="two-level bootstrap; group (a) crowds delta < 0, group (b) slow clients delta < +10 p.p.",
               bars=dict(C.W5_BARS), holm=len(C.W5_GROUPS), confirmed_when="both",
               deviation_3="group (b) in the non-inferiority form, decided by the author on 16.11.2026 before training, "
                           "freeze and opening (docs/article_d2/o1_clarifications.md); declared: delta < 0",
               as_declared="group (b) at 0, Holm on 2, confirmed when both; reported beside",
               bar_desc_b=C.W5B_BAR_DESC, bar_desc_b_test="95th percentile of delta* below +5 p.p., as the -5 p.p. of W4"),
    "alpha": C.ALPHA, "boot": C.N_BOOT, "generator": "numpy default_rng(0)", "order": "W1, W2, W3, W4, W5, then W6-W8 "
             "and descriptive", "families": "confirmed only when every test of the family is tested and confirmed",
    "ties": "a replicate or percentile within 1e-12 of a bar counts as on it, against the hypothesis"}


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(C.TREE), *args], capture_output=True, text=True)


def data_files(d: str) -> dict:
    p = C.absp(d)
    if not (p / "ticks.npz").exists():
        raise SystemExit(f"missing data set {p}")
    return {f: C.sha256(p / f) for f in DATA_FILES}


def fingerprint(service: bool) -> str:
    """Fingerprint of the union as a process with (or without) DTCG_SERVICE=1 loads it (the group Service joins
    node_x, so each kind of model has its own)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("DTCG_")}
    if service:
        env["DTCG_SERVICE"] = "1"
    code = (f"import sys; sys.path.insert(0, {str(C.TREE / 'src')!r}); from dt_catgard.data.store import TickDataset; "
            f"print(TickDataset.load({str(C.absp(C.UNION))!r}).fingerprint())")
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, env=env)
    if out.returncode:
        raise SystemExit(f"fingerprint of {C.UNION} (service {service}): {out.stderr[-500:]}")
    return out.stdout.strip().splitlines()[-1]


def norm(x):
    return json.loads(json.dumps(x))


def expected_blocks() -> dict:
    """The blocks of configs/d2_random.yaml with the data set and the validation runs set as scripts/d2x_train.py sets
    them (cfg.to_dict, as record.json keeps it)."""
    from dt_catgard.config import load_config
    cfg = load_config(str(C.TREE / C.CONFIG), {"data.dataset": C.UNION_NAME, "data.split.val_runs": list(C.VAL_RUNS_ALL)})
    d = cfg.to_dict() if hasattr(cfg, "to_dict") else dataclasses.asdict(cfg)
    return {b: norm(d[b]) for b in CONFIG_BLOCKS}


def check_code(commits: set) -> dict:
    out = {}
    for c in sorted(commits):
        if git("cat-file", "-e", f"{c}^{{commit}}").returncode:
            raise SystemExit(f"commit {c} of a model is not in this repository")
        same = git("diff", "--quiet", c, "HEAD", "--", "src", "configs").returncode == 0
        if not same:
            raise SystemExit(f"src/ or configs/ of HEAD differ from the commit {c} that trained a model")
        out[c] = dict(src_configs_equal_head=same)
    return out


def new_models() -> tuple:
    from d2r_freeze import check_drop
    fps = {s: fingerprint(s) for s in (False, True)}
    blocks = expected_blocks()
    models, commits, digests = {}, set(), set()
    for g, (d, service) in C.NEW_GROUPS.items():
        models[g] = []
        for k in range(C.NEW_SEEDS):
            sd = C.absp(d) / f"seed_{k:02d}"
            for f in ("model.pt", "val_predictions.csv", "record.json"):
                if not (sd / f).exists():
                    raise SystemExit(f"missing {sd / f}: train every model first (scripts/d2x_train.py)")
            rec = json.loads((sd / "record.json").read_text())
            cfg = rec["config"]
            if bool(rec.get("service")) != service:
                raise SystemExit(f"{sd}: record.json service {rec.get('service')}, expected {service}")
            if rec.get("dataset_fingerprint") != fps[service]:
                raise SystemExit(f"{sd}: trained on another data set than the frozen {C.UNION}")
            if cfg["data"]["dataset"] != C.UNION_NAME or list(cfg["data"]["split"]["val_runs"]) != list(C.VAL_RUNS_ALL):
                raise SystemExit(f"{sd}: data set or validation runs differ from the declaration")
            for b, want in blocks.items():
                if norm(cfg[b]) != want:
                    raise SystemExit(f"{sd}: block {b} of the configuration differs from {C.CONFIG} with the data set and "
                                     "validation runs of the experiment")
            code = rec.get("code") or {}
            if not code.get("commit") or code.get("dirty"):
                raise SystemExit(f"{sd}: trained by uncommitted code (record.json code {code})")
            commits.add(code["commit"])
            digests.add(rec.get("split_digest"))
            check_drop(sd, None)
            rel = str(Path(d) / f"seed_{k:02d}")
            models[g].append(dict(dir=rel, service=service, drop=None,
                                  files={f: C.sha256(sd / f) for f in ("model.pt", "record.json")},
                                  val=f"{rel}/val_predictions.csv", val_sha256=C.sha256(sd / "val_predictions.csv"),
                                  dataset_fingerprint=rec["dataset_fingerprint"], split_digest=rec.get("split_digest"),
                                  code_commit=code["commit"], temperature=rec.get("temperature"),
                                  epsilon=rec.get("epsilon")))
    if len(digests) != 1:
        raise SystemExit(f"the new models have {len(digests)} split digests")
    return models, check_code(commits), fps


def reference() -> dict:
    """The manifest of the fourth study: the file of commit 7c80880, the record.json of its models as it records them."""
    import hashlib
    want = subprocess.run(["git", "-C", str(C.TREE), "show", f"{C.FROZEN_COMMIT}:{C.FROZEN_MANIFEST}"], capture_output=True)
    if want.returncode:
        raise SystemExit(f"{C.FROZEN_MANIFEST} is not in commit {C.FROZEN_COMMIT}")
    h = C.sha256(C.FROZEN_MANIFEST)
    if hashlib.sha256(want.stdout).hexdigest() != h:
        raise SystemExit(f"{C.FROZEN_MANIFEST} differs from the file of commit {C.FROZEN_COMMIT}")
    man = C.load_json(C.FROZEN_MANIFEST)["models"]
    rec = {}
    for g in C.FROZEN_GROUPS:
        rec[g] = []
        for e in man[g]:
            got = C.sha256(C.absp(e["dir"]) / "record.json")
            if got != e["files"]["record.json"]:
                raise SystemExit(f"{e['dir']}/record.json differs from the manifest {C.FROZEN_COMMIT}")
            rec[g].append(got)
    return dict(file=C.FROZEN_MANIFEST, commit=C.FROZEN_COMMIT, sha256=h, record_sha256=rec)


def wave2() -> tuple:
    """The bases of wave 2 when their freeze manifest and thresholds are committed (tracked and unchanged at HEAD)."""
    for f in (C.WAVE2_MANIFEST, C.WAVE2_THRESHOLDS):
        if not C.absp(f).exists():
            return None, f"{f} does not exist"
        if git("ls-files", "--error-unmatch", f).returncode or git("diff", "--quiet", "HEAD", "--", f).returncode:
            return None, f"{f} is not committed"
    man = C.load_json(C.WAVE2_MANIFEST)["models"]
    tv = C.load_json(C.WAVE2_THRESHOLDS)["groups"]
    groups = [g for g in C.WAVE2_BASES if g in man]
    if not groups:
        return None, "no base of [П] 1 (в) in the wave 2 manifest"
    rec = {g: [C.sha256(C.absp(e["dir"]) / "record.json") for e in man[g]] for g in groups}
    for g in groups:
        for e, t in zip(man[g], tv[g]["seeds"]):
            if e["val_sha256"] != t["val_sha256"]:
                raise SystemExit(f"wave 2 {g}: thresholds.json from other validation predictions")
    commit = git("log", "-1", "--format=%H %cI", "--", C.WAVE2_MANIFEST).stdout.strip()
    return dict(file=C.WAVE2_MANIFEST, sha256=C.sha256(C.WAVE2_MANIFEST), thresholds_file=C.WAVE2_THRESHOLDS,
                thresholds_sha256=C.sha256(C.WAVE2_THRESHOLDS), commit=commit, groups=groups, record_sha256=rec), None


def check_outputs(models: dict) -> dict:
    """The thresholds, the parameter study and the power check exist and were computed from the frozen files."""
    out = {}
    for key, rel in (("rule_thresholds", C.RULE_THRESHOLDS), ("model_thresholds", C.MODEL_THRESHOLDS),
                     ("w6_a", C.W6_A), ("w6_b", C.W6_B), ("power_check", C.POWER_CHECK)):
        if not C.absp(rel).exists():
            raise SystemExit(f"missing {rel}")
        out[key] = dict(file=rel, sha256=C.sha256(rel), values=C.load_json(rel))
    dev_sha = C.sha256(C.absp(C.DEV_SET) / "ticks.npz")
    for key in ("rule_thresholds", "power_check"):
        if out[key]["values"]["dev_set"]["ticks_sha256"] != dev_sha:
            raise SystemExit(f"{key}: computed from another d2xdev data set")
    rt = out["rule_thresholds"]["values"]
    if rt["p01b"]["sha256"] != C.sha256(C.P01B):
        raise SystemExit("rule_thresholds.json: computed from another p01b summary")
    if rt["old_union"]["ticks_sha256"] != C.sha256(C.absp(C.OLD_UNION) / "ticks.npz"):
        raise SystemExit("rule_thresholds.json: the flood thresholds of B from another d2rdevu")
    if out["power_check"]["values"]["flood"]["number"] != rt["flood"]["number"]:
        raise SystemExit("the power check chose another flood feature than the thresholds")
    mt = out["model_thresholds"]["values"]["models"]
    for g, lst in models.items():
        for e, t in zip(lst, mt[g]):
            if e["val_sha256"] != t["val_sha256"]:
                raise SystemExit(f"model_thresholds.json: {g} from other validation predictions")
    for g in C.FROZEN_GROUPS:
        for t in mt[g]:
            if C.sha256(C.absp(t["dev_pred"])) != t["dev_pred_sha256"]:
                raise SystemExit(f"{t['dev_pred']}: changed after the thresholds")
    for g, lst in out["w6_b"]["values"]["inputs"].items():
        for e, x in zip(models[g], lst):
            if e["val_sha256"] != x["val_sha256"]:
                raise SystemExit(f"w6_b.json: {g} from other validation predictions")
    man = C.load_json(C.FROZEN_MANIFEST)["models"]
    for g, lst in out["w6_a"]["values"]["inputs"].items():
        for e, x in zip(man[g], lst):
            if e["val_sha256"] != x["val_sha256"]:
                raise SystemExit(f"w6_a.json: {g} from other validation predictions")
    return out


def main() -> int:
    if C.ROOT != C.TREE.resolve():
        raise SystemExit("the freeze runs in the tree of the series only (D2X_ROOT must not be set)")
    t0 = time.time()
    models, code_of_models, fps = new_models()
    ref = reference()
    w2, why = wave2()
    outputs = check_outputs(models)
    data = {"d2xdevu": dict(dir=C.UNION, files=data_files(C.UNION)), "d2xdev_AP": dict(dir=C.DEV_SET, files=data_files(C.DEV_SET)),
            "d2rdevu": dict(dir=C.OLD_UNION, files=data_files(C.OLD_UNION))}
    for b in C.BRANCHES:
        data[f"d2xfresh_{b}"] = dict(dir=C.fresh_set(b), files=data_files(C.fresh_set(b)))
    scen = {}
    for name, d in data.items():
        if name in ("d2xdevu", "d2rdevu"):
            continue
        for rd in C.load_json(f"{d['dir']}/meta.json")["run_dirs"]:
            scen[str(rd)] = C.sha256(Path(rd) / "scenario.jsonl")
    # the files of the recorded runs of d2xfresh that the evaluation reads (d2x_common.STAND_INPUTS)
    stand = C.stand_hashes([rd for b in C.BRANCHES for rd in C.load_json(f"{C.fresh_set(b)}/meta.json")["run_dirs"]])
    ap_runs = len(C.load_json(f"{C.fresh_set('AP')}/meta.json")["run_dirs"])
    code = {}
    for pat in ("src/**/*.py", "scripts/d2*", "stand/scripts/*", "stand/mininet/**/*", "configs/*.yaml"):
        for p in sorted(C.TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                code[str(p.relative_to(C.TREE))] = C.sha256(p)
    head = git("rev-parse", "HEAD").stdout.strip()
    man = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol=C.PROTOCOL, hypotheses=HYPOTHESES,
               models=models, code_of_models=code_of_models, union_fingerprints={"noS": fps[False], "S": fps[True]},
               references={"random": ref}, wave2=w2, wave2_absent_reason=why, **outputs,
               ensemble_rules={"a": {g: v["selected"] for g, v in outputs["w6_a"]["values"]["ensembles"].items()},
                               "b": {g: v["selected"] for g, v in outputs["w6_b"]["values"]["ensembles"].items()}},
               flood_feature=outputs["rule_thresholds"]["values"]["flood"]["feature"],
               n_ap=dict(planned=outputs["power_check"]["values"]["n_ap"], runs_in_data_set=ap_runs),
               datasets=data, scenario_sha256=scen, stand_inputs=list(C.STAND_INPUTS), stand_sha256=stand,
               code_sha256=code, git_head_before_freeze_commit=head)
    out = C.absp(C.FREEZE)
    C.write_json(out, man)
    print(f"{out}: {sum(len(v) for v in models.values())} new models, wave 2 bases "
          f"{'none (' + why + ')' if w2 is None else ', '.join(w2['groups'])}, sha256 {C.sha256(out)} "
          f"({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
