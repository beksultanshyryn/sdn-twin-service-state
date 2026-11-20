"""Shared module of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main repository,
declared 13.11.2026 before any code; sections 1, 2 and 6). Owner of this module: wave 1, part A. The other scripts of
the post hoc analysis import from it; the interface below is only extended, never changed.

What it gives:
  * ROOT, OUT(item) -> results/article_d2/posthoc/pNN/ (created), rng(item) -> default_rng(20261113 + 100 * N);
  * verify_predictions(paths): sha256 of every saved window-prediction file against
    results/article_d2/posthoc/predictions_sha256.txt (the manifest itself checked against the sha256 written in the
    plan); verify_frozen(study): data sets, models, validation predictions (and scenario logs, thresholds of the rules,
    referenced manifests) against the freeze manifest of the study (the logic of scripts/d2r_eval.verify, which is
    called as it is for the fourth study);
  * loaders of the saved predictions by study and group (the second study has the extra level unseen/predictions/
    {d2u,d2s}/), thresholds of FPR 1 % and 0.1 % on the normal validation windows of each seed (measures.val_thresholds),
    the matched-cost threshold of the fourth study (d2r_common.matched_threshold, 10 % of the flash-crowd windows of
    validation of both training shapes) and its ensembles (d2r_eval.ensemble: mean of p_0...p_4 over the seeds, the
    class by the largest mean);
  * window masks: kinds and episodes, flash crowds by shape, normal windows outside the crowds, parts of a series by a
    list of runs; run id -> run name;
  * bootstrap wrappers over d2_eval.boot_mean / draws / compare / single: two-level (runs with replacement jointly,
    seeds of each model independently), over the runs only (ensembles, rules), two parts of a series (runs with
    replacement inside each part), pooled shares; 10 000 replicates, two-sided 95 % percentile intervals;
  * write_summary(item, obj, md, n_boot=...): summary.json (+ .md) with the sha256 of every input read, the git commit of
    the code, the tag of the main mode on HEAD (meta.code_tag), the replicates actually used and the time;
    require_tag(dev): the main mode runs only on the tagged code (a tag of CODE_TAGS, d2posthoc1 or d2posthoc1b, among
    git tag --points-at HEAD, the code, the configurations and the tracked references clean:
    CODE_PATHS, REF_PATHS); an item outside wave 1 passes its own tags (require_tag(dev, allowed), write_summary(...,
    allowed=...); [П] 20: d2posthoc3); require_boot(dev, n_boot): the main mode only with the declared 10 000
    replicates; --dev for tests on development data;
  * selfcheck helpers: published(study) reads the summary of an opening, Check compares numbers; s1_s5_replay() and
    random_r1_replay() repeat the sequence of default_rng(0) of the openings to reproduce the intervals of S1, S5, R1
    and R1_per_seed exactly (plan, section 1).

Run without DTCG_SERVICE and DTCG_DROP_FEATURES, like scripts/d2*_eval.py (with either set, the import stops with the
reason; dt_catgard must come from this tree's src, not from the package of the main repository installed in the .venv):
    cd ~/DT-CATGARD-d2 && env -u DTCG_SERVICE -u DTCG_DROP_FEATURES PYTHONPATH=src \
        ~/DT-CATGARD/.venv/bin/python scripts/d2p_NN_<name>.py [--selfcheck | --dev]
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN_HINT = ("cd ~/DT-CATGARD-d2 && env -u DTCG_SERVICE -u DTCG_DROP_FEATURES PYTHONPATH=src "
            "~/DT-CATGARD/.venv/bin/python scripts/d2p_NN_<name>.py [--selfcheck | --dev]")
_ENV_SET = {k: os.environ[k] for k in ("DTCG_SERVICE", "DTCG_DROP_FEATURES") if os.environ.get(k)}
if _ENV_SET:
    # an explicit stop with the reason, never a silent exit: with DTCG_SERVICE=1 the data sets join channel S to node_x
    # and scripts/d2_eval.py, d2u_eval.py, d2r_eval.py refuse to import; the evaluations of the openings ran without
    # both variables, and so does every post hoc evaluation script
    raise SystemExit(f"d2p_common: the post hoc evaluation runs WITHOUT DTCG_SERVICE and DTCG_DROP_FEATURES; set now: "
                     f"{_ENV_SET}. Run: {RUN_HINT}")
for _p in (ROOT / "src", ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import dt_catgard as _pkg  # noqa: E402
if not Path(_pkg.__file__).resolve().is_relative_to((ROOT / "src").resolve()):
    raise SystemExit(f"d2p_common: dt_catgard is imported from {_pkg.__file__}, not from {ROOT / 'src'} (the .venv holds "
                     f"the package of the main repository). Run: {RUN_HINT}")
import d2_eval as E  # noqa: E402
import d2u_eval as U  # noqa: E402
import d2r_common as RC  # noqa: E402
import d2r_eval as RE  # noqa: E402
from dt_catgard.article.measures import SCORE_BINS, blocks_of, val_thresholds  # noqa: E402,F401
from dt_catgard.schema import CLASSES, NORMAL, SERVICE_FEATURE_NAMES, VARIANTS  # noqa: E402,F401

TICK_S = 0.1
N_BOOT = 10_000
SEED_BASE = 20261113
CODE_TAG = "d2posthoc1"
# tags of the main mode: d2posthoc1 and d2posthoc1b, the fix of report() of [П] 8 and 9, whose main count at d2posthoc1
# stopped in report() after the computation (13.11.2026); meta.code_tag of a summary names the tag on HEAD
CODE_TAGS = (CODE_TAG, "d2posthoc1b")
# an item outside wave 1 passes its own list (require_tag(dev, allowed), write_summary(..., allowed=...)); [П] 20 of
# addendum 1 (protocol_posthoc_add1.md) passes ("d2posthoc3",): the list above is not extended
LEVELS = (0.01, 0.001)
MATCHED = "matched"
POSTHOC = ROOT / "results" / "article_d2" / "posthoc"
PRED_MANIFEST = POSTHOC / "predictions_sha256.txt"
PRED_MANIFEST_SHA256 = "f59f38262f68bbba76036df84f53c9fa7eaabbd5ab6d8365bf12576b77c3ea15"
FIG = POSTHOC / "fig"
MAIN_GROUPS = list(E.MODEL_GROUPS)          # dtcatgard_S, dtcatgard_noS, lowo_S, lowo_noS, hgb_S, hgb_noS, ae_S, article
FLASH_GROUPS = ["dtcatgard_Sf", "dtcatgard_noSf"]
RANDOM_GROUPS = list(RE.NEW)                # dtcatgard_Sr, dtcatgard_noSr, dtcatgard_Sr_notime
BASES = list(E.BASES)                       # rule_s, rule_refl, binding (thresholds of d2dev)
RULES_R = list(RE.RULES)                    # rule_s_val (thresholds of d2rdevu, the fourth study)
ENSEMBLES = {f"ens_{v}": f"dtcatgard_{v}" for v in ("Sr", "noSr", "Sr_notime")}
KIND_GROUPS = dict(E.KIND_GROUPS)           # S1 / S5 groups of the main study
# validation data set (development data) of each group: thresholds and validation flash crowds. The stock-server
# model (group article) was validated on stand_v2_fig3_1 of the main repository (the paths of its freeze entries), not
# on d2dev: its entry here only keeps the old interface; [П] 15 labels it from the freeze entries and builds no
# flash-crowd masks for it
VAL_DATASET = dict({g: "data/d2dev_fig3_1" for g in MAIN_GROUPS + BASES},
                   **{g: "data/d2fdevu_fig3_1" for g in FLASH_GROUPS},
                   **{g: "data/d2rdevu_fig3_1" for g in RANDOM_GROUPS + RULES_R + list(ENSEMBLES)})


@dataclass(frozen=True)
class Study:
    name: str
    pred: str            # directory of the saved predictions <group>/<seed>.npz
    fresh: str           # fresh data set
    freeze: str          # freeze manifest of the study
    summary: str         # summary of the opening
    key: Optional[str]   # sub-key of the summary (second study)
    ref: str             # group whose windows the others are checked against
    shapes: Tuple[str, ...]   # flash-crowd shapes of the fresh series
    hyp_kinds: Tuple[str, ...]  # kinds of the confirmatory hypotheses of the study (variant names)


STUDIES: Dict[str, Study] = {
    "fresh": Study("fresh", "results/article_d2/fresh/predictions", "data/d2fresh_fig3_1",
                   "results/article_d2/freeze/manifest.json", "results/article_d2/fresh/summary.json", None,
                   "dtcatgard_S", (), ("DDoS:slow_http", "DDoS:http_flood")),
    "d2u": Study("d2u", "results/article_d2/unseen/predictions/d2u", "data/d2u_fig3_1",
                 "results/article_d2/unseen/freeze/manifest.json", "results/article_d2/unseen/summary.json", "d2u",
                 "dtcatgard_S", ("flash_crowd",), ("DDoS:slow_post", "DDoS:slow_read")),
    "d2s": Study("d2s", "results/article_d2/unseen/predictions/d2s", "data/d2s_scaled_10x50",
                 "results/article_d2/unseen/freeze/manifest.json", "results/article_d2/unseen/summary.json", "d2s",
                 "dtcatgard_S", (), ("DDoS:slow_http", "DDoS:http_flood")),
    "flash": Study("flash", "results/article_d2/flash/predictions", "data/d2ffresh_fig3_1",
                   "results/article_d2/flash/freeze/manifest.json", "results/article_d2/flash/summary.json", None,
                   "dtcatgard_Sf", ("flash_crowd", "flash_half"),
                   ("DDoS:slow_http", "DDoS:http_flood", "DDoS:slow_post", "DDoS:slow_read")),
    "random": Study("random", "results/article_d2/random/predictions", "data/d2rfresh_fig3_1",
                    "results/article_d2/random/freeze/manifest.json", "results/article_d2/random/summary.json", None,
                    "dtcatgard_Sr", tuple(RC.FLASH_SHAPES), ("DDoS:slow_http", "DDoS:slow_post", "DDoS:slow_read")),
}
# with S / without S pairs of each study (the models of the study itself)
PAIRS = {"fresh": ("dtcatgard_S", "dtcatgard_noS"), "d2u": ("dtcatgard_S", "dtcatgard_noS"),
         "d2s": ("dtcatgard_S", "dtcatgard_noS"), "flash": ("dtcatgard_Sf", "dtcatgard_noSf"),
         "random": ("dtcatgard_Sr", "dtcatgard_noSr")}


class InputMismatch(RuntimeError):
    """An input differs from its manifest (sha256), a manifest line is missing, or a published number is not reproduced."""


# ----------------------------------------------------------------------------------------------------- paths, rng
def item_number(item) -> int:
    """N of the plan item: 2 -> 2, '16a' -> 16, '04t' -> 4, '01b' -> 1."""
    if isinstance(item, (int, np.integer)):
        return int(item)
    m = re.match(r"\s*(\d+)", str(item))
    if not m:
        raise ValueError(f"item {item!r}: no number")
    return int(m.group(1))


def item_tag(item) -> str:
    """Directory name of the item: 2 -> p02, '16a' -> p16a, '01b' -> p01b."""
    if isinstance(item, (int, np.integer)):
        return f"p{int(item):02d}"
    s = str(item).strip()
    m = re.match(r"(\d+)(.*)", s)
    return f"p{int(m.group(1)):02d}{m.group(2)}" if m else f"p{s}"


def OUT(item) -> Path:  # noqa: N802 (name fixed by the interface)
    p = POSTHOC / item_tag(item)
    p.mkdir(parents=True, exist_ok=True)
    return p


def rng(item) -> np.random.Generator:
    """Generator of the plan item (section 2): default_rng(20261113 + 100 * N)."""
    return np.random.default_rng(SEED_BASE + 100 * item_number(item))


def rel(p) -> str:
    p = Path(p)
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p.resolve())


def absp(p) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


# ----------------------------------------------------------------------------------------------------- sha256
_SHA_CACHE: Dict[Tuple[str, int, int], str] = {}
INPUTS: Dict[str, str] = {}          # every input read and verified in this process: path -> sha256


def sha256(p) -> str:
    p = absp(p)
    st = p.stat()
    key = (str(p.resolve()), st.st_size, st.st_mtime_ns)
    if key not in _SHA_CACHE:
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        _SHA_CACHE[key] = h.hexdigest()
    return _SHA_CACHE[key]


def record_input(p, h: Optional[str] = None) -> str:
    h = h or sha256(p)
    INPUTS[rel(p)] = h
    return h


def _expect(p, want: str, what: str = "") -> None:
    got = sha256(p)
    if got != want:
        raise InputMismatch(f"{rel(p)}: sha256 {got} differs from {what or 'its manifest'} ({want})")
    record_input(p, got)


@lru_cache(maxsize=1)
def _pred_manifest() -> Dict[str, str]:
    if sha256(PRED_MANIFEST) != PRED_MANIFEST_SHA256:
        raise InputMismatch(f"{rel(PRED_MANIFEST)}: sha256 differs from the one written in the plan")
    record_input(PRED_MANIFEST)
    out = {}
    for line in PRED_MANIFEST.read_text().splitlines():
        if line.strip():
            h, path = line.split(None, 1)
            out[path.strip()] = h
    return out


def verify_predictions(paths: Iterable) -> Dict[str, str]:
    """sha256 of every saved prediction file against the post hoc manifest; InputMismatch on a difference or a file
    without a line in the manifest."""
    man = _pred_manifest()
    out = {}
    for p in paths:
        r = rel(p)
        if r not in man:
            raise InputMismatch(f"{r}: no line in {rel(PRED_MANIFEST)}")
        _expect(p, man[r], rel(PRED_MANIFEST))
        out[r] = man[r]
    return out


def _check_entry(e: dict, files: bool = True) -> None:
    vp = absp(e["val"])
    _expect(vp, e["val_sha256"])
    if files:
        d = absp(e["dir"])
        for f, h in e.get("files", {}).items():
            _expect(d / f, h, "the freeze manifest")


_VERIFIED: set = set()


def verify_frozen(study: str) -> None:
    """Data sets, models (their files), validation predictions, thresholds of the rules, referenced manifests and (fourth
    study) scenario logs against the freeze manifest of the study. scripts/d2r_eval.verify for the fourth study."""
    if study in _VERIFIED:
        return
    st = STUDIES[study]
    fz_path = absp(st.freeze)
    fz = json.loads(fz_path.read_text())
    record_input(fz_path)
    for d in fz["datasets"].values():
        for f, h in d["files"].items():
            _expect(absp(d["dir"]) / f, h, "the freeze manifest")
    _expect(absp(fz["bases_thresholds"]["file"]), fz["bases_thresholds"]["sha256"], "the freeze manifest")
    if study == "fresh":
        for lst in fz["models"].values():
            for e in lst:
                _check_entry(e)
    elif study in ("d2u", "d2s"):
        mm = fz["models_manifest"]
        _expect(absp(mm["file"]), mm["sha256"], "the freeze manifest")
        for lst in json.loads(absp(mm["file"]).read_text())["models"].values():
            for e in lst:
                _check_entry(e)
    elif study == "flash":
        for lst in fz["models"].values():
            for e in lst:
                _check_entry(e)
        ref = fz["reference_models"]
        _expect(absp(ref["file"]), ref["sha256"], "the freeze manifest")
        for g, lst in json.loads(absp(ref["file"]).read_text())["models"].items():
            for k, e in enumerate(lst):
                _check_entry(e)
                _expect(absp(e["dir"]) / "record.json", fz["reference_record_sha256"][g][k], "the freeze manifest")
    elif study == "random":
        RE.verify(fz)                       # data sets, scenario logs, rule/bases thresholds, validation, references
        for rd, h in fz["scenario_sha256"].items():
            record_input(Path(rd) / "scenario.jsonl", h)
        record_input(absp(fz["rule_thresholds"]["file"]), fz["rule_thresholds"]["sha256"])
        for lst in fz["models"].values():
            for e in lst:
                _check_entry(e)
        for ref in fz["references"].values():
            record_input(absp(ref["file"]), ref["sha256"])
            for g, lst in json.loads(absp(ref["file"]).read_text())["models"].items():
                for k, e in enumerate(lst):
                    _check_entry(e)
                    record_input(absp(e["dir"]) / "record.json", ref["record_sha256"][g][k])
    else:
        raise ValueError(study)
    _VERIFIED.add(study)


# ----------------------------------------------------------------------------------------------------- manifests
@lru_cache(maxsize=None)
def freeze_manifest(study: str) -> dict:
    return json.loads(absp(STUDIES[study].freeze).read_text())


@lru_cache(maxsize=None)
def entries(study: str) -> Dict[str, list]:
    """{model group: [manifest entry per seed]} of the groups whose predictions are saved for the study."""
    fz = freeze_manifest(study)
    if study == "fresh":
        ent = dict(fz["models"])
    elif study in ("d2u", "d2s"):
        ent = dict(json.loads(absp(fz["models_manifest"]["file"]).read_text())["models"])
    elif study == "flash":
        ent = dict(fz["models"])
        ent.update(json.loads(absp(fz["reference_models"]["file"]).read_text())["models"])
    elif study == "random":
        ent = dict(fz["models"])
        for ref in fz["references"].values():
            ent.update(json.loads(absp(ref["file"]).read_text())["models"])
    else:
        raise ValueError(study)
    pred = absp(STUDIES[study].pred)
    return {g: lst for g, lst in ent.items() if (pred / g).is_dir()}


def model_groups(study: str) -> List[str]:
    """Model groups of a study in the order of its opening script."""
    ent = entries(study)
    head = {"flash": FLASH_GROUPS, "random": RANDOM_GROUPS + FLASH_GROUPS}.get(study, [])
    return [g for g in head + MAIN_GROUPS if g in ent]


def rule_groups(study: str) -> List[str]:
    return BASES + (RULES_R if study == "random" else [])


def all_groups(study: str) -> List[str]:
    return model_groups(study) + rule_groups(study)


def n_seeds(study: str, group: str) -> int:
    if group in BASES or group in RULES_R or group in ENSEMBLES:
        return 1
    return len(entries(study)[group])


def pred_paths(study: str, group: str) -> List[Path]:
    d = absp(STUDIES[study].pred) / group
    return [d / f"{k:02d}.npz" for k in range(n_seeds(study, group))]


# ----------------------------------------------------------------------------------------------------- loaders
def frame(z) -> pd.DataFrame:
    """Prediction frame (columns d2_eval.COLS), sorted by window id, as in the openings (d2r_eval.frame)."""
    return RE.frame(z)


def load_preds(study: str, group: str, verify: bool = True) -> List[pd.DataFrame]:
    """Saved predictions of a group on the fresh windows of a study, one frame per seed; sha256 checked first."""
    paths = pred_paths(study, group)
    if verify:
        verify_predictions(paths)
    return [frame(np.load(p, allow_pickle=False)) for p in paths]


def val_dataset(group: str) -> Path:
    return absp(VAL_DATASET[group])


@lru_cache(maxsize=32)
def _val_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def load_val(study: str, group: str, verify: bool = True) -> List[pd.DataFrame]:
    """Validation predictions (development data) of the seeds of a model group; sha256 against the freeze manifest."""
    out = []
    for e in entries(study)[group]:
        vp = absp(e["val"])
        if verify:
            _expect(vp, e["val_sha256"])
        out.append(_val_csv(str(vp)))
    return out


def val_flash_mask(val: pd.DataFrame, group: str, shapes: Sequence[str] = RC.TRAIN_SHAPES) -> np.ndarray:
    """Flash-crowd windows of a validation frame (last tick inside a crowd of the given shapes) of the group's data set."""
    record_scenarios(val, val_dataset(group))
    return RC.flash_masks(val, val_dataset(group), tuple(shapes))["all"]


def seed_thresholds(val: pd.DataFrame, group: str) -> dict:
    """{0.01, 0.001[, 'matched']} of one seed: measures.val_thresholds and, for the models of the fourth study, the
    matched-cost threshold over the validation flash crowds of both training shapes (d2r_eval.load)."""
    t = dict(val_thresholds(val))
    if group in RANDOM_GROUPS:
        t[MATCHED] = RC.matched_threshold(1.0 - val["p_0"].to_numpy()[val_flash_mask(val, group)], RE.CAP)
    return t


def rule_thresholds(study: str, group: str) -> dict:
    fz = freeze_manifest(study)
    if group in BASES:
        v = fz["bases_thresholds"]["values"][group]
        return {lv: float(v[str(lv)]) for lv in LEVELS}
    if group in RULES_R:
        rv = fz["rule_thresholds"]["values"]
        return {0.01: rv["fpr1"], 0.001: rv["fpr01"], MATCHED: rv["matched"]}
    raise KeyError(group)


def thresholds(study: str, group: str, verify: bool = True) -> List[dict]:
    if group in BASES or group in RULES_R:
        return [rule_thresholds(study, group)]
    return [seed_thresholds(v, group) for v in load_val(study, group, verify)]


def load_group(study: str, group: str, verify: bool = True) -> Tuple[List[pd.DataFrame], List[dict]]:
    """(frames per seed, thresholds per seed) of a model group, a rule or an ensemble (ens_Sr, ens_noSr, ens_Sr_notime)."""
    if group in ENSEMBLES:
        e, t = ensemble(study, group)
        return [e], [t]
    if group in BASES or group in RULES_R:
        return load_preds(study, group, verify), [rule_thresholds(study, group)]
    return load_preds(study, group, verify), thresholds(study, group, verify)


def ensemble(study: str, name: str, dfs: Optional[List[pd.DataFrame]] = None,
             vals: Optional[List[pd.DataFrame]] = None) -> Tuple[pd.DataFrame, dict]:
    """Ensemble of a variant of the fourth study (d2r_eval.ensemble): mean of p_0...p_4 over the seeds on the fresh
    windows, class by the largest mean; thresholds of FPR 1 %, 0.1 % and the matched cost on the mean validation p_0."""
    if study != "random":
        raise ValueError("ensembles are defined only in the fourth study")
    g = ENSEMBLES[name]
    dfs = dfs if dfs is not None else load_preds(study, g)
    vals = vals if vals is not None else load_val(study, g)
    return RE.ensemble(dfs, vals, absp("data") / RC.DATASET)


def check_same_windows(frames: Dict[str, List[pd.DataFrame]], ref: Optional[np.ndarray] = None) -> np.ndarray:
    """All frames hold the same windows (ids) as the first one, as the openings check."""
    for g, lst in frames.items():
        for df in lst:
            ids = df["id"].to_numpy()
            if ref is None:
                ref = ids
            elif not np.array_equal(ids, ref):
                raise InputMismatch(f"{g}: other windows than the reference group")
    return ref


# ----------------------------------------------------------------------------------------------------- runs, masks
def dataset_dir(study: str) -> Path:
    return absp(STUDIES[study].fresh)


@lru_cache(maxsize=None)
def _meta(ds_dir: str) -> dict:
    return json.loads((Path(ds_dir) / "meta.json").read_text())


def run_dirs(ds_dir) -> List[str]:
    return list(_meta(str(absp(ds_dir)))["run_dirs"])


def run_ids(ds_dir) -> List[int]:
    """Run ids of a data set in the order of meta run_dirs (d2r_common.run_order)."""
    return RC.run_order(absp(ds_dir))


def run_name_map(ds_dir) -> Dict[int, str]:
    """run id -> run name (r1501, ...) of a data set."""
    return {int(i): Path(d).name for i, d in zip(run_ids(ds_dir), run_dirs(ds_dir))}


def run_dir_map(ds_dir) -> Dict[int, Path]:
    return {int(i): Path(d) for i, d in zip(run_ids(ds_dir), run_dirs(ds_dir))}


def record_scenarios(df: pd.DataFrame, ds_dir) -> None:
    """sha256 of the scenario logs that d2r_common.flash_masks reads for the runs of df (it keeps no record of them) into
    meta.inputs. The logs of d2u, d2ffresh and d2fdevu have no list in a freeze manifest: they are recorded, not checked;
    the others are also checked by verify_frozen('random')."""
    present = set(np.unique(df["run"].to_numpy()).tolist())
    for rid, rd in run_dir_map(ds_dir).items():
        if rid in present:
            record_input(Path(rd) / "scenario.jsonl")


def run_names(study: str, runs: Sequence[int]) -> List[str]:
    m = run_name_map(dataset_dir(study))
    return [m[int(r)] for r in runs]


def runs_of_names(study_or_dir, names: Iterable[str]) -> np.ndarray:
    ds = dataset_dir(study_or_dir) if study_or_dir in STUDIES else absp(study_or_dir)
    inv = {v: k for k, v in run_name_map(ds).items()}
    missing = [n for n in names if n not in inv]
    if missing:
        raise KeyError(f"runs not in {rel(ds)}: {missing}")
    return np.array(sorted(inv[n] for n in names), dtype=np.int64)


def name_range(prefix_from: str, prefix_to: str) -> List[str]:
    """['r2201', ..., 'r2267'] from 'r2201', 'r2267'."""
    a, b = int(prefix_from.lstrip("r")), int(prefix_to.lstrip("r"))
    return [f"r{k}" for k in range(a, b + 1)]


def kind_idx(kinds: Sequence[str]) -> List[int]:
    return E.kind_idx(list(kinds))


def kind_mask(df: pd.DataFrame, kinds: Sequence[str]) -> np.ndarray:
    """Attack windows of the given kinds (variant names), as d2_eval.run_matrix selects them."""
    return (df["y_true"].to_numpy() != NORMAL) & np.isin(df["variant"].to_numpy(), kind_idx(kinds))


def normal_mask(df: pd.DataFrame) -> np.ndarray:
    return df["y_true"].to_numpy() == NORMAL


ALL_SHAPES = ("flash_crowd", "flash_half", "flash_sessions")


def flash_masks(df: pd.DataFrame, study: str, shapes: Optional[Sequence[str]] = None,
                ds_dir=None) -> Dict[str, np.ndarray]:
    """{shape: mask, 'all': union} of the windows whose last tick lies in a flash crowd (d2r_common.flash_masks) of the
    fresh series of the study, or of the data set ds_dir (e.g. a validation data set); empty masks without crowds."""
    shapes = tuple(shapes) if shapes is not None else (STUDIES[study].shapes if study in STUDIES else ALL_SHAPES)
    if not shapes:
        return {"all": np.zeros(len(df), bool)}
    d = absp(ds_dir) if ds_dir is not None else dataset_dir(study)
    record_scenarios(df, d)
    return RC.flash_masks(df, d, shapes)


def outside_flash_mask(df: pd.DataFrame, study: str, ds_dir=None) -> np.ndarray:
    """Normal windows whose last tick is not inside a flash crowd of any shape (the tail after a crowd stays in)."""
    d = absp(ds_dir) if ds_dir is not None else dataset_dir(study)
    record_scenarios(df, d)
    return normal_mask(df) & ~RC.flash_masks(df, d, ALL_SHAPES)["all"]


def sorted_frames(frames: List[pd.DataFrame]) -> List[pd.DataFrame]:
    """Frames sorted by window id, checked to hold the same windows (validation frames of the seeds of a group)."""
    out = [f.sort_values("id", kind="stable").reset_index(drop=True) for f in frames]
    check_same_windows({"frames": out})
    return out


def ensemble_val(vals: List[pd.DataFrame]) -> pd.DataFrame:
    """Validation frame of an ensemble as d2r_eval.ensemble builds it (mean p_0 over the seeds; the other columns of
    the first seed); its thresholds equal those of d2r_eval.ensemble."""
    vs = sorted_frames(vals)
    ve = vs[0].copy()
    ve["p_0"] = np.mean([v["p_0"].to_numpy() for v in vs], axis=0)
    return ve


def part_mask(df: pd.DataFrame, study: str, names: Iterable[str]) -> np.ndarray:
    return np.isin(df["run"].to_numpy(), runs_of_names(study, names))


@lru_cache(maxsize=None)
def _scenario_events(run_dir: str) -> tuple:
    p = Path(run_dir) / "scenario.jsonl"
    ev = sorted((json.loads(x) for x in open(p, encoding="utf-8") if x.strip()), key=lambda e: e["t"])
    return tuple(ev)


def scenario_events(run_dir) -> List[dict]:
    record_input(Path(run_dir) / "scenario.jsonl")
    return list(_scenario_events(str(run_dir)))


def episodes(run_dir) -> Tuple[float, List[dict], List[dict]]:
    """(t0, attack episodes, flash crowds) of one run from scenario.jsonl. Episode: id, cls, kind ('Class:kind' as in
    schema.VARIANTS), victim, attackers, start, end (absolute s), a, b (from run start), params, measured. Crowd:
    shape, server, clients, start, end, a, b, params, measured."""
    ev = scenario_events(run_dir)
    t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
    eps, crowds, open_a, fs = [], [], {}, None
    for e in ev:
        if e["event"] == "attack_start":
            open_a[e["id"]] = e
        elif e["event"] == "attack_end" and e.get("id") in open_a:
            s = open_a.pop(e["id"])
            p = s.get("params") or {}
            att = s.get("attacker")
            eps.append(dict(id=s["id"], cls=s.get("class"), kind=f"{s.get('class')}:{p.get('kind')}",
                            victim=s.get("victim"), attackers=list(att) if isinstance(att, list) else ([att] if att else []),
                            start=float(s["t"]), end=float(e["t"]), a=float(s["t"]) - t0, b=float(e["t"]) - t0,
                            params=p, measured=e.get("measured") or {}))
        elif e["event"] == "flash_start":
            fs = e
        elif e["event"] == "flash_end" and fs is not None:
            p = fs.get("params") or {}
            crowds.append(dict(shape=p.get("kind", "flash_crowd"), server=fs.get("server"), clients=fs.get("clients"),
                               start=float(fs["t"]), end=float(e["t"]), a=float(fs["t"]) - t0, b=float(e["t"]) - t0,
                               params=p, measured=e.get("measured") or {}))
            fs = None
    return t0, eps, crowds


def stand_dir(run_dir) -> Path:
    """Recorded run directory (runs/stand/<series>/rNNNN) of a replay directory (its SOURCE.txt), checked to hold the
    same scenario log."""
    rd = Path(run_dir)
    src = rd / "SOURCE.txt"
    sd = Path(src.read_text().split()[0]) if src.exists() else ROOT / "runs" / "stand" / rd.parent.name / rd.name
    if (sd / "scenario.jsonl").exists() and (rd / "scenario.jsonl").exists():
        if sha256(sd / "scenario.jsonl") != sha256(rd / "scenario.jsonl"):
            raise InputMismatch(f"{sd}/scenario.jsonl differs from the replay copy {rd}/scenario.jsonl")
    return sd


def run_conditions(run_dir) -> dict:
    """Recording conditions of a run: run_info.txt (load at start 1/5/15 min, gpu use at start % and MiB) and
    check.json (message_delay_ms median, p95, late_share)."""
    sd = stand_dir(run_dir)
    out = dict(run=sd.name)
    ri = sd / "run_info.txt"
    if ri.exists():
        record_input(ri)
        for line in ri.read_text().splitlines():
            if line.startswith("load at start:"):
                v = re.findall(r"[\d.]+", line.split(":", 1)[1])
                out.update(load_1min=float(v[0]), load_5min=float(v[1]), load_15min=float(v[2]))
            elif line.startswith("gpu use at start:"):
                m = re.search(r"([\d.]+)\s*%,\s*([\d.]+)\s*MiB", line)
                if m:
                    out.update(gpu_util_pct=float(m.group(1)), gpu_mem_mib=float(m.group(2)))
    cj = sd / "check.json"
    if cj.exists():
        record_input(cj)
        md = json.loads(cj.read_text()).get("message_delay_ms") or {}
        out.update(message_delay_median_ms=md.get("median"), message_delay_p95_ms=md.get("p95"),
                   late_share=md.get("late_share"))
    return out


def window_end_time(df: pd.DataFrame, ds_dir) -> np.ndarray:
    """Absolute end time t0 + (tick + 1) * 0.1 s of every window (its last tick), by its run's scenario log."""
    out = np.full(len(df), np.nan)
    run, tick = df["run"].to_numpy(), df["tick"].to_numpy().astype(np.float64)
    for rid, rd in run_dir_map(ds_dir).items():
        sel = run == rid
        if sel.any():
            t0 = episodes(rd)[0]
            out[sel] = t0 + (tick[sel] + 1.0) * TICK_S
    return out


def episode_index(df: pd.DataFrame, ds_dir) -> Tuple[np.ndarray, List[dict]]:
    """(index into the returned episode list for every window whose last tick lies in [start, end) of an episode of its
    run, -1 elsewhere; episodes with an added 'run' id and 'run_name')."""
    te = window_end_time(df, ds_dir)
    run = df["run"].to_numpy()
    idx = np.full(len(df), -1, dtype=np.int64)
    out = []
    for rid, rd in run_dir_map(ds_dir).items():
        sel = np.flatnonzero(run == rid)
        if not len(sel):
            continue
        for ep in episodes(rd)[1]:
            inside = sel[(te[sel] >= ep["start"]) & (te[sel] < ep["end"])]
            idx[inside] = len(out)
            out.append(dict(ep, run=rid, run_name=Path(rd).name))
    return idx, out


def crowd_index(df: pd.DataFrame, ds_dir, shapes: Optional[Sequence[str]] = None) -> Tuple[np.ndarray, List[dict]]:
    """As episode_index, for the flash crowds (optionally only the given shapes)."""
    te = window_end_time(df, ds_dir)
    run = df["run"].to_numpy()
    idx = np.full(len(df), -1, dtype=np.int64)
    out = []
    for rid, rd in run_dir_map(ds_dir).items():
        sel = np.flatnonzero(run == rid)
        if not len(sel):
            continue
        for c in episodes(rd)[2]:
            if shapes is not None and c["shape"] not in shapes:
                continue
            inside = sel[(te[sel] >= c["start"]) & (te[sel] < c["end"])]
            idx[inside] = len(out)
            out.append(dict(c, run=rid, run_name=Path(rd).name))
    return idx, out


# ----------------------------------------------------------------------------------------------------- run matrices
def runs_of(df: pd.DataFrame) -> np.ndarray:
    return np.unique(df["run"].to_numpy())


def run_matrix(dfs, thrs, kinds, level, runs) -> np.ndarray:
    """(seeds, runs) share of the windows of the kinds above the seed's threshold (d2_eval.run_matrix)."""
    return E.run_matrix(dfs, thrs, list(kinds), level, runs)


def mask_matrix(dfs, thrs, mask, runs, level=0.01) -> np.ndarray:
    """(seeds, runs) share of the masked windows above the seed's threshold (d2u_eval.flash_matrix with any mask)."""
    return U.flash_matrix(dfs, thrs, mask, runs, level)


def count_matrix(dfs, thrs, mask, runs, level=0.01) -> Tuple[np.ndarray, np.ndarray]:
    """(num (seeds, runs) masked windows above the threshold, den (runs,) masked windows)."""
    size = int(np.max(runs)) + 1
    num = np.zeros((len(dfs), len(runs)))
    den = None
    for s, (df, t) in enumerate(zip(dfs, thrs)):
        run = df["run"].to_numpy()
        hit = (1.0 - df["p_0"].to_numpy()) > t[level]
        num[s] = np.bincount(run[mask], weights=hit[mask], minlength=size)[runs]
        if den is None:
            den = np.bincount(run[mask], minlength=size)[runs].astype(float)
    return num, den


# ----------------------------------------------------------------------------------------------------- bootstrap
def _pct(reps: np.ndarray) -> dict:
    return dict(lo=float(np.nanpercentile(reps, 2.5)), hi=float(np.nanpercentile(reps, 97.5)),
                lower_one_sided_95=float(np.nanpercentile(reps, 5)), upper_one_sided_95=float(np.nanpercentile(reps, 95)))


def boot_two_level(A: np.ndarray, gen: np.random.Generator, B: Optional[np.ndarray] = None,
                   n_boot: int = N_BOOT, reps: bool = False) -> dict:
    """Two-level bootstrap (runs with replacement jointly, seeds of each model independently; d2_eval.single / compare).
    A, B: (seeds, runs) with NaN where a run lacks the windows. Without B: value of A; with B: A - B over the runs that
    both have. Two-sided 95 % percentile interval and the one-sided 95 % bounds."""
    if B is None:
        return single_full(A, gen, n_boot, reps)      # the calls of d2_eval.single (draws, boot_mean), same order
    point, r, n = E.compare(A, B, gen, n_boot)
    out = dict(delta=point, runs=n, **_pct(r))
    if reps:
        out["reps"] = r
    return out


def single_full(A: np.ndarray, gen: np.random.Generator, n_boot: int = N_BOOT, reps: bool = False) -> dict:
    """d2_eval.single with the same draws (draws, boot_mean) plus the one-sided bounds and optionally the replicates."""
    ok = ~np.isnan(A[0])
    M = A[:, ok]
    if not ok.any():
        return dict(value=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None, runs=0)
    rr, (sd,) = E.draws(gen, M.shape[1], n_boot, (M.shape[0],))
    r = E.boot_mean(M, rr, sd)
    out = dict(value=float(M.mean()), runs=int(ok.sum()), **_pct(r))
    if reps:
        out["reps"] = r
    return out


def boot_runs(a: np.ndarray, gen: np.random.Generator, b: Optional[np.ndarray] = None,
              n_boot: int = N_BOOT, reps: bool = False) -> dict:
    """Bootstrap over the runs only (ensembles and rules: one 'seed'): a, b of shape (runs,) or (1, runs)."""
    A = np.atleast_2d(a)
    if A.shape[0] != 1:
        raise ValueError("boot_runs takes one row (an ensemble or a rule)")
    if b is None:
        return single_full(A, gen, n_boot, reps)
    return boot_two_level(A, gen, np.atleast_2d(b), n_boot, reps)


def boot_two_parts(M: np.ndarray, part_a: np.ndarray, part_b: np.ndarray, gen: np.random.Generator,
                   n_boot: int = N_BOOT, reps: bool = False) -> dict:
    """Second part minus first part of a series for one model (plan, [P] 19): runs with replacement inside each part,
    seeds with replacement once per replicate (the same seed models stand in both parts). M (seeds, runs); part_a,
    part_b boolean masks or column indices over the runs of M; runs without windows (NaN) are dropped first."""
    M = np.atleast_2d(M)
    ia = np.flatnonzero(part_a) if np.asarray(part_a).dtype == bool else np.asarray(part_a)
    ib = np.flatnonzero(part_b) if np.asarray(part_b).dtype == bool else np.asarray(part_b)
    ia = ia[~np.isnan(M[0, ia])]
    ib = ib[~np.isnan(M[0, ib])]
    if not len(ia) or not len(ib):
        return dict(delta=None, a=None, b=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None,
                    runs_a=int(len(ia)), runs_b=int(len(ib)))
    Ma, Mb = M[:, ia], M[:, ib]
    ra = gen.integers(0, Ma.shape[1], (n_boot, Ma.shape[1]))
    rb = gen.integers(0, Mb.shape[1], (n_boot, Mb.shape[1]))
    sd = gen.integers(0, M.shape[0], (n_boot, M.shape[0]))
    r = E.boot_mean(Mb, rb, sd) - E.boot_mean(Ma, ra, sd)
    out = dict(delta=float(Mb.mean() - Ma.mean()), a=float(Ma.mean()), b=float(Mb.mean()), runs_a=int(len(ia)),
               runs_b=int(len(ib)), **_pct(r))
    if reps:
        out["reps"] = r
    return out


def run_weights(rr: np.ndarray, n_runs: int) -> np.ndarray:
    """(B, R) run draws -> (B, R) multiplicities."""
    w = np.zeros((rr.shape[0], n_runs))
    np.add.at(w, (np.repeat(np.arange(rr.shape[0]), rr.shape[1]), rr.ravel()), 1.0)
    return w


def boot_pooled(num: np.ndarray, den: np.ndarray, gen: np.random.Generator, n_boot: int = N_BOOT,
                reps: bool = False) -> dict:
    """Share pooled over all windows (as fpr_at_fpr1 of the openings): per seed sum(num) / sum(den) over the runs, mean
    over the seeds. Two-level bootstrap: the runs with replacement (weights = multiplicities), then the seeds."""
    num = np.atleast_2d(num)
    den = np.asarray(den, dtype=float)
    keep = den > 0
    num, den = num[:, keep], den[keep]
    if not len(den):
        return dict(value=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None, runs=0, windows=0)
    point = float(np.mean(num.sum(axis=1) / den.sum()))
    rr, (sd,) = E.draws(gen, len(den), n_boot, (num.shape[0],))
    w = run_weights(rr, len(den))
    per_seed = (w @ num.T) / np.maximum(w @ den, 1e-12)[:, None]          # (B, S)
    r = np.take_along_axis(per_seed, sd, axis=1).mean(axis=1)
    out = dict(value=point, runs=int(len(den)), windows=int(den.sum()), **_pct(r))
    if reps:
        out["reps"] = r
    return out


def boot_two_parts_pooled(num: np.ndarray, den: np.ndarray, part_a, part_b, gen: np.random.Generator,
                          n_boot: int = N_BOOT, reps: bool = False) -> dict:
    """Second part minus first part of a pooled share (plan, [P] 19): runs with replacement inside each part, the seeds
    with replacement once per replicate. num (seeds, runs), den (runs,)."""
    num = np.atleast_2d(num)
    den = np.asarray(den, float)
    ia = np.flatnonzero(part_a) if np.asarray(part_a).dtype == bool else np.asarray(part_a)
    ib = np.flatnonzero(part_b) if np.asarray(part_b).dtype == bool else np.asarray(part_b)
    ia, ib = ia[den[ia] > 0], ib[den[ib] > 0]
    if not len(ia) or not len(ib):
        return dict(delta=None, a=None, b=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None,
                    runs_a=int(len(ia)), runs_b=int(len(ib)))
    na, nb, da, db = num[:, ia], num[:, ib], den[ia], den[ib]
    pa_pt, pb_pt = np.mean(na.sum(1) / da.sum()), np.mean(nb.sum(1) / db.sum())
    ra = gen.integers(0, len(ia), (n_boot, len(ia)))
    rb = gen.integers(0, len(ib), (n_boot, len(ib)))
    sd = gen.integers(0, num.shape[0], (n_boot, num.shape[0]))
    wa, wb = run_weights(ra, len(ia)), run_weights(rb, len(ib))
    qa = np.take_along_axis((wa @ na.T) / np.maximum(wa @ da, 1e-12)[:, None], sd, axis=1).mean(axis=1)
    qb = np.take_along_axis((wb @ nb.T) / np.maximum(wb @ db, 1e-12)[:, None], sd, axis=1).mean(axis=1)
    out = dict(delta=float(pb_pt - pa_pt), a=float(pa_pt), b=float(pb_pt), runs_a=int(len(ia)), runs_b=int(len(ib)),
               **_pct(qb - qa))
    if reps:
        out["reps"] = qb - qa
    return out


def share_block(dfs, thrs, mask, runs, level, gen, n_boot: int = N_BOOT) -> dict:
    """Share of the masked windows above the threshold of the level, both aggregations of the plan (section 2):
    per_run — mean over the runs of the per-run shares (as flash_alarms of the openings), pooled — over all windows
    together (as fpr_at_fpr1); each a mean over the seeds with the two-level bootstrap (one seed: over the runs), and the
    point value of every seed. Draw order: per_run, then pooled."""
    M = mask_matrix(dfs, thrs, mask, runs, level)
    num, den = count_matrix(dfs, thrs, mask, runs, level)
    out = dict(per_run=single_full(M, gen, n_boot), pooled=boot_pooled(num, den, gen, n_boot))
    with np.errstate(invalid="ignore", divide="ignore"):
        out["seeds"] = dict(per_run=[None if np.all(np.isnan(M[s])) else float(np.nanmean(M[s])) for s in range(len(dfs))],
                            pooled=[None if den.sum() == 0 else float(num[s].sum() / den.sum()) for s in range(len(dfs))])
    out["windows"] = int(den.sum())
    return out


def kind_block(dfs, thrs, kinds, runs, level, gen, n_boot: int = N_BOOT) -> dict:
    """TPR of the kinds: mean over the seeds of the run measure (d2_eval.run_matrix), two-level bootstrap, and the point
    value of every seed (mean over the runs with the kinds)."""
    M = run_matrix(dfs, thrs, kinds, level, runs)
    out = single_full(M, gen, n_boot)
    out["seeds"] = [None if np.all(np.isnan(M[s])) else float(np.nanmean(M[s])) for s in range(len(dfs))]
    return out


def boot_pooled_diff(num_a, den, num_b, gen, n_boot: int = N_BOOT, den_b=None) -> dict:
    """A - B of pooled shares, paired over the runs (the same run draw), seeds of each model independently."""
    num_a, num_b = np.atleast_2d(num_a), np.atleast_2d(num_b)
    den = np.asarray(den, float)
    den_b = den if den_b is None else np.asarray(den_b, float)
    keep = (den > 0) & (den_b > 0)
    num_a, num_b, den, den_b = num_a[:, keep], num_b[:, keep], den[keep], den_b[keep]
    if not len(den):
        return dict(delta=None, lo=None, hi=None, lower_one_sided_95=None, upper_one_sided_95=None, runs=0)
    point = float(np.mean(num_a.sum(axis=1) / den.sum()) - np.mean(num_b.sum(axis=1) / den_b.sum()))
    rr, (sa, sb) = E.draws(gen, len(den), n_boot, (num_a.shape[0], num_b.shape[0]))
    w = run_weights(rr, len(den))
    pa = np.take_along_axis((w @ num_a.T) / np.maximum(w @ den, 1e-12)[:, None], sa, axis=1).mean(axis=1)
    pb = np.take_along_axis((w @ num_b.T) / np.maximum(w @ den_b, 1e-12)[:, None], sb, axis=1).mean(axis=1)
    return dict(delta=point, runs=int(len(den)), **_pct(pa - pb))


# ----------------------------------------------------------------------------------------------------- code state
def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


def tags_at_head() -> List[str]:
    """All tags on HEAD (git tag --points-at HEAD; several tags may stand on one commit)."""
    return sorted(git("tag", "--points-at", "HEAD").split())


def code_tag_at_head(tags: Optional[Sequence[str]] = None, allowed: Optional[Sequence[str]] = None) -> Optional[str]:
    """The tag of the allowed list (allowed; by default CODE_TAGS) among the tags on HEAD (tags; by default git tag
    --points-at HEAD): the last one of the list when several stand there, None when none does."""
    have = set(tags_at_head() if tags is None else tags)
    found = [t for t in (CODE_TAGS if allowed is None else tuple(allowed)) if t in have]
    return found[-1] if found else None


# What the results of the main mode depend on besides the hashed data (plan, section 1, step 2): the code with the
# configurations it reads (dt_catgard.config, val_runs, window and horizon) and stand/scripts (d2pilot_eval of [П] 11),
# checked for changes and untracked files; the tracked references that the scripts read and check against -- freeze
# manifests, summaries of the openings, thresholds of the rules, the diagnosis of 08.11, the pilot summary and the agent
# measurements outside Mininet -- checked for changes. The outputs of the post hoc items (results/article_d2/posthoc/)
# are written by the scripts themselves and are left out.
CODE_PATHS = ("scripts", "src", "configs", "stand/scripts")
REF_PATHS = ("results/article_d2", "results/d2pilot", "d2pilot/check/a1.json", "d2pilot/check/a2.json",
             ":(exclude)results/article_d2/posthoc")


def _git_status(*args: str) -> List[str]:
    """Lines of git status --porcelain (a failing git call stops: an empty answer must not read as a clean tree)."""
    p = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", *args], capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"git status {' '.join(args)}: {p.stderr.strip()}")
    return [x for x in p.stdout.splitlines() if x.strip()]


def dirty_files() -> List[str]:
    """Changed or untracked files under CODE_PATHS and changed tracked files under REF_PATHS."""
    return _git_status("--", *CODE_PATHS) + _git_status("--untracked-files=no", "--", *REF_PATHS)


def code_state() -> dict:
    return dict(commit=git("rev-parse", "HEAD"), describe=git("describe", "--tags", "--always", "--dirty"),
                tags_at_head=tags_at_head(), dirty=dirty_files())


def require_tag(dev: bool, allowed: Optional[Sequence[str]] = None) -> None:
    """The main mode on the fresh series runs only on the tagged code (plan, section 1, step 2): a tag of the allowed list
    of the item (allowed; by default CODE_TAGS, the tags of wave 1) among the tags on HEAD (git tag --points-at HEAD),
    CODE_PATHS without changes or untracked files and the tracked files of REF_PATHS unchanged. --dev (tests on
    development data) skips the check."""
    if dev:
        return
    tags = CODE_TAGS if allowed is None else tuple(allowed)
    cs = code_state()
    if code_tag_at_head(cs["tags_at_head"], tags) is None:
        raise SystemExit(f"main mode: none of the tags {', '.join(tags)} is on HEAD {cs['commit'][:12]} (tags on "
                         f"HEAD: {cs['tags_at_head'] or 'none'}); use --selfcheck before the tag or --dev on development "
                         f"data")
    if cs["dirty"]:
        raise SystemExit(f"main mode: the code, the configurations or the tracked references ({', '.join(CODE_PATHS)}; "
                         f"{', '.join(p for p in REF_PATHS if not p.startswith(':'))}) differ from the tagged code:\n"
                         + "\n".join(cs["dirty"]))


def require_boot(dev: bool, n_boot: int, want: int = N_BOOT) -> None:
    """The main mode takes only the declared number of bootstrap replicates (plan, section 2: 10 000 everywhere); --dev
    takes any."""
    if not dev and int(n_boot) != int(want):
        raise SystemExit(f"main mode: {want} bootstrap replicates (plan, section 2), not {n_boot}; another number only "
                         f"with --dev")


def drop_summary(item, name: str = "selfcheck", root=None) -> None:
    """Remove <root or POSTHOC>/pNN/<name>.json and .md before a new check, so that a failed check (a mismatch or an
    exception) never leaves the result of an earlier run on disk."""
    d = (Path(root) if root is not None else POSTHOC) / item_tag(item)
    for ext in (".json", ".md"):
        (d / f"{name}{ext}").unlink(missing_ok=True)


def now() -> str:
    return datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return _jsonable(o.tolist())
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, float):
        return None if not np.isfinite(o) else o
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, Path):
        return str(o)
    return o


def write_summary(item, obj: dict, md: Optional[str] = None, name: str = "summary", mode: str = "main",
                  extra_meta: Optional[dict] = None, n_boot: Optional[int] = None,
                  allowed: Optional[Sequence[str]] = None) -> Path:
    """OUT(item)/<name>.json with obj and a 'meta' block (item, script, mode, generator seed, replicates, code state, time,
    sha256 of every input read in this process) and <name>.md (md or a short dump). n_boot: the bootstrap replicates
    actually used (the scripts pass their --boot); without it N_BOOT, the number of the replays of the openings that the
    self-checks repeat. allowed: the tags of the main mode of the item (as require_tag; by default CODE_TAGS): meta.code_tag
    is the one of them on HEAD."""
    od = OUT(item)
    cs = code_state()
    meta = dict(item=item_tag(item), plan="docs/article_d2/protocol_posthoc.md (main repository, declared 13.11.2026)",
                script=rel(sys.argv[0]) if sys.argv and sys.argv[0] else None, argv=sys.argv[1:], mode=mode,
                rng_seed=SEED_BASE + 100 * item_number(item), n_boot=N_BOOT if n_boot is None else int(n_boot),
                code=cs, code_tag=code_tag_at_head(cs["tags_at_head"], allowed) if mode == "main" and not cs["dirty"] else None, time=now(), inputs=dict(sorted(INPUTS.items())))
    if extra_meta:
        meta.update(extra_meta)
    out = dict(obj)
    out["meta"] = meta
    p = od / f"{name}.json"
    if mode == "main" and name == "summary" and p.exists():
        raise SystemExit(f"main mode: {rel(p)} exists; every script is run once after the tag (plan, section 6)")
    p.write_text(json.dumps(_jsonable(out), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    text = md if md is not None else f"# {item_tag(item)} ({mode})\n\n```\n{json.dumps(_jsonable(obj), indent=1, ensure_ascii=False)[:20000]}\n```\n"
    text += (f"\n\n---\nКод: {meta['code']['describe']} ({meta['code']['commit'][:12]}); режим {mode}; {meta['time']}; "
             f"входов со сверкой sha256: {len(meta['inputs'])} (список — `{name}.json`, `meta.inputs`).\n")
    (od / f"{name}.md").write_text(text, encoding="utf-8")
    return p


# ----------------------------------------------------------------------------------------------------- selfcheck
@lru_cache(maxsize=None)
def _published(study: str) -> dict:
    st = STUDIES[study]
    d = json.loads(absp(st.summary).read_text())
    return d[st.key] if st.key else d


def published(study: str) -> dict:
    """Summary of the opening of a study (record its sha256 as an input)."""
    record_input(absp(STUDIES[study].summary))
    return _published(study)


class Check:
    """Comparisons of reproduced numbers with the published ones. close(): |got - want| <= tol (None == None)."""

    def __init__(self, name: str):
        self.name, self.rows, self.failed = name, [], 0

    def close(self, what: str, got, want, tol: float = 1e-9) -> bool:
        if got is None or want is None:
            ok = got is None and want is None
        else:
            ok = bool(abs(float(got) - float(want)) <= tol)
        self.rows.append(dict(what=what, got=None if got is None else float(got),
                              want=None if want is None else float(want), ok=ok))
        self.failed += not ok
        return ok

    def equal(self, what: str, got, want) -> bool:
        ok = got == want
        self.rows.append(dict(what=what, got=_jsonable(got), want=_jsonable(want), ok=bool(ok)))
        self.failed += not ok
        return ok

    def result(self) -> dict:
        return dict(check=self.name, compared=len(self.rows), failed=self.failed, rows=self.rows)

    def raise_if_failed(self) -> None:
        if self.failed:
            bad = [r for r in self.rows if not r["ok"]][:20]
            raise InputMismatch(f"{self.name}: {self.failed} of {len(self.rows)} published numbers not reproduced: {bad}")

    def md(self) -> str:
        L = [f"## Сверка: {self.name}", "", f"Сравнено {len(self.rows)}, не совпало {self.failed}.", "",
             "| Что | Получено | В сводке | Совпало |", "|---|---|---|---|"]
        for r in self.rows:
            L.append(f"| {r['what']} | {r['got']} | {r['want']} | {'да' if r['ok'] else '**нет**'} |")
        return "\n".join(L) + "\n"


def s1_s5_replay(n_boot: int = N_BOOT, preds: Optional[dict] = None) -> dict:
    """S1 (slow_http, http_flood) and S5 of the main opening repeated with the first three calls of default_rng(0) of
    scripts/d2_eval.py (same matrices, same order): delta, intervals, p, the S5 replicates."""
    if preds is None:
        preds = {g: load_group("fresh", g) for g in PAIRS["fresh"]}
    (dS, tS), (dN, tN) = preds["dtcatgard_S"], preds["dtcatgard_noS"]
    runs = runs_of(dS[0])
    gen = np.random.default_rng(0)
    out = {}
    for g in ("slow_http", "http_flood"):
        point, reps, n = E.compare(E.run_matrix(dS, tS, KIND_GROUPS[g], 0.01, runs),
                                   E.run_matrix(dN, tN, KIND_GROUPS[g], 0.01, runs), gen, n_boot)
        out[g] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)),
                      p=(1 + int((reps <= 0).sum())) / (1 + n_boot), runs=n, reps=reps)
    point, reps, n = E.compare(E.run_matrix(dS, tS, KIND_GROUPS["floods"], 0.01, runs),
                               E.run_matrix(dN, tN, KIND_GROUPS["floods"], 0.01, runs), gen, n_boot)
    out["S5"] = dict(delta=point, lower_one_sided_95=float(np.percentile(reps, 5)), lo=float(np.percentile(reps, 2.5)),
                     hi=float(np.percentile(reps, 97.5)), upper_one_sided_95=float(np.percentile(reps, 95)), runs=n,
                     reps=reps)
    return out


def check_s1_s5(chk: Check, rep: dict) -> None:
    """Every saved number of S1 and S5 ([П] 15): delta, intervals, p, runs and, by the rules of scripts/d2_eval.py, the
    Holm p (d2_eval.holm), the margin of S5 (-d2_eval.NI_MARGIN) and both decisions."""
    pub = published("fresh")
    ph = E.holm({g: rep[g]["p"] for g in ("slow_http", "http_flood")})
    for g in ("slow_http", "http_flood"):
        for k in ("delta", "lo", "hi", "p"):
            chk.close(f"S1 {g} {k}", rep[g][k], pub["S1"][g][k], 1e-12)
        chk.equal(f"S1 {g} runs", rep[g]["runs"], pub["S1"][g]["runs"])
        chk.close(f"S1 {g} p_holm", ph[g], pub["S1"][g]["p_holm"], 1e-12)
        chk.equal(f"S1 {g} confirmed", bool(ph[g] < 0.05), pub["S1"][g]["confirmed"])
    for k in ("delta", "lower_one_sided_95", "lo", "hi"):
        chk.close(f"S5 {k}", rep["S5"][k], pub["S5"][k], 1e-12)
    chk.equal("S5 runs", rep["S5"]["runs"], pub["S5"]["runs"])
    chk.close("S5 margin", -E.NI_MARGIN, pub["S5"]["margin"], 0.0)
    chk.equal("S5 confirmed", bool(rep["S5"]["lower_one_sided_95"] > -E.NI_MARGIN), pub["S5"]["confirmed"])


def _replay_single(gen, n_runs: int, n_seeds_: int, n_boot: int) -> None:
    """Consume the draws of one d2_eval.single call (runs with the windows, seeds of the group)."""
    if n_runs > 0:
        E.draws(gen, n_runs, n_boot, (n_seeds_,))


def random_r1_replay(n_boot: int = N_BOOT, loaded: Optional[dict] = None) -> dict:
    """R1, the matched-cost thresholds of the ensembles and R1_per_seed of the fourth opening, repeated with the whole
    sequence of default_rng(0) of scripts/d2r_eval.py up to R1_per_seed (plan, section 1). The draws of the calls whose
    numbers are not checked here (R2, R3, flash alarms, per kind) depend only on the shapes of their matrices (runs with
    windows, seeds of the group), which are the same for every group of the opening (one set of windows); they are
    consumed by shape. Returns R1, R1_per_seed, ensemble_thresholds and the loaded frames."""
    st = "random"
    if loaded is None:
        loaded = {}
    for g in ("dtcatgard_Sr", "dtcatgard_noSr"):
        if g not in loaded:
            loaded[g] = load_group(st, g)
    vals = {g: load_val(st, g) for g in ("dtcatgard_Sr", "dtcatgard_noSr", "dtcatgard_Sr_notime")}
    if "dtcatgard_Sr_notime" not in loaded:
        loaded["dtcatgard_Sr_notime"] = load_group(st, "dtcatgard_Sr_notime")
    ens = {}
    for name, g in ENSEMBLES.items():
        e, t = RE.ensemble(loaded[g][0], vals[g], absp("data") / RC.DATASET)
        ens[name] = ([e], [t])
    df0 = loaded["dtcatgard_Sr"][0][0]
    runs = runs_of(df0)
    fm = RC.flash_masks(df0, dataset_dir(st), RC.FLASH_SHAPES)
    gen = np.random.default_rng(0)
    r1 = {}
    for v, kinds in RE.R1_KINDS.items():
        point, reps, n = E.compare(E.run_matrix(*ens["ens_Sr"], kinds, MATCHED, runs),
                                   E.run_matrix(*ens["ens_noSr"], kinds, MATCHED, runs), gen, n_boot)
        r1[v] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)),
                     p=(1 + int((reps <= 0).sum())) / (1 + n_boot), runs=n)
    # R2 and R3: compare of two 10-seed groups over the runs with flash windows
    n_flash_runs = {s: int((np.bincount(df0["run"].to_numpy()[fm[s]], minlength=int(runs.max()) + 1)[runs] > 0).sum())
                    for s in tuple(RC.FLASH_SHAPES) + ("all",)}
    seeds_of = {g: n_seeds(st, g) for g in model_groups(st)}
    seeds_of.update({g: 1 for g in list(ENSEMBLES) + BASES + RULES_R})
    E.draws(gen, n_flash_runs["all"], n_boot, (seeds_of["dtcatgard_Sr"], seeds_of["dtcatgard_noSr"]))     # R2
    E.draws(gen, n_flash_runs["all"], n_boot, (seeds_of["dtcatgard_Sr"], seeds_of["dtcatgard_Sf"]))      # R3
    groups = [g for g in RE.NEW + list(ENSEMBLES) + RE.OLD_F + E.MODEL_GROUPS + E.BASES + RE.RULES if g in seeds_of]
    for s in tuple(RC.FLASH_SHAPES) + ("all",):
        for g in groups:
            _replay_single(gen, n_flash_runs[s], seeds_of[g], n_boot)
    y, v, rn = df0["y_true"].to_numpy(), df0["variant"].to_numpy(), df0["run"].to_numpy()
    n_kind_runs = {}
    for k, ks in RE.KINDS.items():
        sel = (y != NORMAL) & np.isin(v, kind_idx(ks))
        n_kind_runs[k] = int((np.bincount(rn[sel], minlength=int(runs.max()) + 1)[runs] > 0).sum())
    has_matched = set(RANDOM_GROUPS) | set(ENSEMBLES) | set(RULES_R)
    for g in groups:
        levels = RE.LEVELS if g in has_matched else (0.01, 0.001)
        for _lv in levels:
            for k in RE.KINDS:
                _replay_single(gen, n_kind_runs[k], seeds_of[g], n_boot)
    r1_seed = {}
    (dS, tS), (dN, tN) = loaded["dtcatgard_Sr"], loaded["dtcatgard_noSr"]
    for v, ks in RE.R1_KINDS.items():
        pt, reps, n = E.compare(E.run_matrix(dS, tS, ks, MATCHED, runs), E.run_matrix(dN, tN, ks, MATCHED, runs), gen,
                                n_boot)
        r1_seed[v] = dict(delta=pt, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), runs=n)
    return dict(R1=r1, R1_per_seed=r1_seed, ensemble_thresholds={k: ens[k][1][0] for k in ENSEMBLES}, ensembles=ens,
                loaded=loaded)


def check_random_r1(chk: Check, rep: dict) -> None:
    pub = published("random")
    for v in RE.R1_KINDS:
        for k in ("delta", "lo", "hi", "p"):
            chk.close(f"R1 {v} {k}", rep["R1"][v][k], pub["R1"][v][k], 1e-12)
        chk.equal(f"R1 {v} runs", rep["R1"][v]["runs"], pub["R1"][v]["runs"])
        for k in ("delta", "lo", "hi"):
            chk.close(f"R1_per_seed {v} {k}", rep["R1_per_seed"][v][k], pub["R1_per_seed"][v][k], 1e-12)
    for g in ENSEMBLES:
        for lv, key in ((0.01, "0.01"), (0.001, "0.001"), (MATCHED, "matched")):
            chk.close(f"ensemble_thresholds {g} {key}", rep["ensemble_thresholds"][g][lv],
                      pub["ensemble_thresholds"][g][key], 0.0)


def add_args(ap) -> None:
    """--selfcheck (sha256 of the inputs, published numbers reproduced, nothing new), --dev (development data, no tag
    check), --boot."""
    ap.add_argument("--selfcheck", action="store_true", help="verify the inputs and reproduce the published numbers")
    ap.add_argument("--dev", action="store_true", help="run on development data (tests); no tag check")
    ap.add_argument("--boot", type=int, default=N_BOOT, help=f"bootstrap replicates (the main mode takes only {N_BOOT})")
