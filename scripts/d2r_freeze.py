"""Freeze of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md, section 5): the manifest
results/article_d2/random/freeze/manifest.json with the sha256 of the files of the new models (DT-CATGARD with and without
S, 10 seeds each, and the ablation with S without the time features, 5 seeds: model.pt, record.json and the validation
predictions), of the manifests of the frozen models of the flash series (427c47d) and of the D2 series (bf28dd3) with the
record.json of their models as they are at this freeze, of the thresholds of the rule on S (validation of d2rdevu) and of
the bases of the D2 series, of the data sets d2rdevu and d2rfresh, of the code, and the git head. Committed before
scripts/d2r_open.sh.

    python scripts/d2r_freeze.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "scripts"))
from d2_freeze import sha256  # noqa: E402
from d2r_common import DATASET, GROUPS  # noqa: E402

TIME_NODE = ("rule_age", "mem_util")
TIME_EDGE = ("flow_duration", "packets_per_flow", "bytes_per_flow")

DATASETS = {"d2rdevu": f"data/{DATASET}", "d2rfresh": "data/d2rfresh_fig3_1"}
REFERENCES = {"flash": "results/article_d2/flash/freeze/manifest.json", "d2": "results/article_d2/freeze/manifest.json"}
RULE = "results/article_d2/random/rule_thresholds.json"
BASES = "results/article_d2/bases_thresholds.json"


def entry_dir(e: dict) -> Path:
    return Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]


def check_drop(sd: Path, drop) -> None:
    """The scaler of record.json shows whether the five time features were seen in training: an ablation model must have
    them fully masked (mu 0, sd 1), every other model must have seen them (mu not 0)."""
    sys.path.insert(0, str(TREE / "src"))
    from dt_catgard.schema import EDGE_FEATURE_NAMES, NODE_FEATURE_NAMES
    sc = json.loads((sd / "record.json").read_text())["scaler"]
    cols = [("node", NODE_FEATURE_NAMES.index(f)) for f in TIME_NODE] + [("edge", EDGE_FEATURE_NAMES.index(f)) for f in TIME_EDGE]
    for part, j in cols:
        mu, s = float(sc[f"{part}_mu"][j]), float(sc[f"{part}_sd"][j])
        if drop and not (mu == 0.0 and s == 1.0):
            raise SystemExit(f"{sd}: an ablation model whose {part} feature {j} was seen in training")
        if not drop and mu == 0.0:
            raise SystemExit(f"{sd}: a model whose {part} feature {j} was not seen in training")


def fingerprint(env: dict) -> str:
    """Fingerprint of d2rdevu as a process with the given DTCG_* variables loads it (the group Service and the drop
    change node_x, so each kind of model has its own)."""
    import os
    import subprocess
    e = {k: v for k, v in os.environ.items() if not k.startswith("DTCG_")}
    e.update(env)
    code = (f"import sys; sys.path.insert(0, {str(TREE / 'src')!r}); from dt_catgard.data.store import TickDataset; "
            f"print(TickDataset.load({str(TREE / DATASETS['d2rdevu'])!r}).fingerprint())")
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, env=e)
    if out.returncode:
        raise SystemExit(f"fingerprint of d2rdevu ({env}): {out.stderr[-500:]}")
    return out.stdout.strip().splitlines()[-1]


def check_training(models: dict) -> None:
    """Each new model was trained on the frozen d2rdevu (its fingerprint as the model's process loaded it) with the
    validation runs of the configuration; the rule's thresholds come from the same data set."""
    sys.path.insert(0, str(TREE / "src"))
    from dt_catgard.config import load_config
    val_runs = list(load_config(str(TREE / "configs" / "d2_random.yaml")).data.split.val_runs)
    fps = {}
    for g, lst in models.items():
        for e in lst:
            env = {"DTCG_SERVICE": "1"} if e["service"] else {}
            if e["drop"]:
                env["DTCG_DROP_FEATURES"] = e["drop"]
            key = tuple(sorted(env.items()))
            if key not in fps:
                fps[key] = fingerprint(env)
            rec = json.loads((TREE / e["dir"] / "record.json").read_text())
            if rec.get("dataset_fingerprint") != fps[key]:
                raise SystemExit(f"{e['dir']}: trained on another data set than the frozen d2rdevu")
            if list(rec["config"]["data"]["split"]["val_runs"]) != val_runs:
                raise SystemExit(f"{e['dir']}: validation runs differ from configs/d2_random.yaml")
    rule = json.loads((TREE / RULE).read_text())
    if rule.get("dataset_fingerprint") != fps.get((), fingerprint({})):
        raise SystemExit(f"{RULE}: thresholds of another data set than the frozen d2rdevu")


def main() -> int:
    models = {}
    for g, (d, service, drop, seeds) in GROUPS.items():
        models[g] = []
        for k in range(seeds):
            sd = TREE / d / f"seed_{k:02d}"
            for f in ("model.pt", "val_predictions.csv", "record.json"):
                if not (sd / f).exists():
                    raise SystemExit(f"missing {sd / f}: train every model first (scripts/d2r_train.py)")
            check_drop(sd, drop)
            models[g].append(dict(dir=str(sd.relative_to(TREE)), service=service, drop=drop,
                                  files={"model.pt": sha256(sd / "model.pt"), "record.json": sha256(sd / "record.json")},
                                  val=str((sd / "val_predictions.csv").relative_to(TREE)),
                                  val_sha256=sha256(sd / "val_predictions.csv")))
    refs = {}
    for name, f in REFERENCES.items():
        ref = json.loads((TREE / f).read_text())["models"]
        refs[name] = dict(file=f, sha256=sha256(TREE / f),
                          record_sha256={g: [sha256(entry_dir(e) / "record.json") for e in lst] for g, lst in ref.items()})
    for f in (RULE, BASES):
        if not (TREE / f).exists():
            raise SystemExit(f"missing {f}")
    check_training(models)
    data = {}
    for name, d in DATASETS.items():
        p = TREE / d
        if not (p / "ticks.npz").exists():
            raise SystemExit(f"missing data set {p}")
        data[name] = dict(dir=d, files={f: sha256(p / f) for f in ("ticks.npz", "meta.json", "d2_build.json")})
    scen = {}
    for d in DATASETS.values():
        for rd in json.loads((TREE / d / "meta.json").read_text())["run_dirs"]:
            scen[str(rd)] = sha256(Path(rd) / "scenario.jsonl")
    code = {}
    for pat in ("src/**/*.py", "scripts/d2*", "stand/scripts/d2_*", "configs/*.yaml", "stand/mininet/*.py"):
        for p in sorted(TREE.glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                code[str(p.relative_to(TREE))] = sha256(p)
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol="docs/article_d2/protocol_random.md (main, 7e30a6b)",
               models=models, references=refs,
               rule_thresholds=dict(file=RULE, sha256=sha256(TREE / RULE), values=json.loads((TREE / RULE).read_text())),
               bases_thresholds=dict(file=BASES, sha256=sha256(TREE / BASES), values=json.loads((TREE / BASES).read_text())),
               datasets=data, scenario_sha256=scen, git_head_before_freeze_commit=head, code_sha256=code)
    out = TREE / "results/article_d2/random/freeze/manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"{out}: {sum(len(v) for v in models.values())} new models, sha256 {sha256(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
