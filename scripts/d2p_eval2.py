"""Evaluation of wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main repository,
sections 2 and 5), run once by scripts/d2p_wave2.sh after the application (scripts/d2p_apply.py). Every number is
descriptive (point value and a two-sided 95 % interval; no p-values): new models by seed -- the two-level bootstrap of
section 2 (runs jointly with replacement, seeds of each model independently; d2p_common.boot_two_level / kind_block /
share_block), ensembles over the runs only; 10 000 replicates; generator default_rng(20261113 + 100 N) per item, the
calls in the order of this script.

Items (summaries in results/article_d2/posthoc/<pNN>/summary.{json,md}):
  1a  [П] 1 (а) "only S": d2dev models on d2fresh (main), d2u, d2ffresh, d2rfresh, d2s; d2rdevu models and their
      ensemble on d2rfresh with the matched cost and the table of [П] 2;
  1v  [П] 1 (в) boosting (configuration 16 and after the search) and autoencoder on the full input: d2fresh (main), d2u,
      d2ffresh, d2rfresh; every one of the 20 points of the search on validation; the earlier rows (970 flow features)
      beside them;
  1g  [П] 1 (г) halves of S; 1e [П] 1 (е) without message passing (and on d2s);
  1d  [П] 1 (д) incomplete deployment of S: frozen dtcatgard_S on the masked copies of d2fresh, dtcatgard_Sr on those of
      d2rfresh, episodes in the groups of the plan (each group pooled over the six variants of its kind; the run measure
      pools the windows of the six variants of a run), next to the same episodes without the mask;
  6   [П] 6 (1)-(3);  7m [П] 7 part M (renormalised d2s, thresholds by r1701 and r1702, measures on the other eight runs,
      next to the predictions without the renormalisation; the scheme of the main pair of [П] 7, see below);
  14  [П] 14 delay and loss of the S records (frozen thresholds), differences with the intact channel;
  16b [П] 16, second half: the fourth study's models and ensembles on d2fresh, confusion matrices.
Measures of a model on a set (as the rows of its study): the article's measures (block bootstrap of d2_eval), share of
windows above the threshold per kind present and per kind group at FPR 1 % and 0.1 % (and the matched cost, its maximum
with FPR 1 %, for the fourth study), actual FPR over all normal windows and outside the flash crowds (both aggregations
of section 2), alarms on the flash crowds per shape, episodes detected (point); differences with the frozen models "with
S" and "without S" of the study and, for pairs of a variant, with S minus without S.

Inputs (plan, section 1): the main mode first checks the data sets it reads (fresh and development sets) and every
scenario log of their runs against the post hoc freeze manifest (datasets, scenario_sha256), then thresholds.json, the
validation predictions of the new models, the predictions d2p_apply recorded and the thresholds of the ensembles.

[П] 7 part M (item 7m) follows the main pair of [П] 7 (scripts/d2p_07_d2s.py of wave 1, part B; plan, section 2: "в
каждом повторе бутстрепа порог пересчитывается на выборке повтора"): per seed the thresholds of FPR 1 % and 0.1 % on the
normal windows of the calibration pair for its three samples drawn with replacement (aa = r1701 twice, bb = r1702 twice,
ab = both; np.quantile of 1 - p_0 as measures.val_thresholds); the point values at ab on the other eight runs; in every
replicate the sample of the pair is drawn, then the runs and the seeds. Measures, in this order: the kinds with windows
(schema.VARIANTS order), the kind groups of d2_eval.KIND_GROUPS with a kind present, the actual FPR pooled over the
windows, the actual FPR as the mean of the run shares. Next to every interval, as a supplement, the interval with the
threshold of the pair kept fixed (ab, the same draws). Generator default_rng(20261113 + 700), drawn in this order: for
group in (dtcatgard_S, dtcatgard_noS): for side in (renormalised, without_renormalisation): for level in (0.01, 0.001):
for measure: the sample of the pair gen.integers(0, 2, (B, 2)), then the evaluation runs with windows of the measure and
the seeds (d2_eval.draws) -- no draw for a measure without windows; then the difference renormalised minus without: for
level, for measure: one sample of the pair and one run draw for both sides, the seeds of each side (d2_eval.draws with
two seed counts).

    PYTHONPATH=src python scripts/d2p_eval2.py [--items 1a 1v ...]          # on the tagged code (d2posthoc2) only
    PYTHONPATH=src python scripts/d2p_eval2.py --dev --out-dir /tmp/x        # development stand-ins (tests)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run the evaluation without DTCG_SERVICE and DTCG_DROP_FEATURES")
TREE = Path(__file__).resolve().parents[1]
if str(TREE / "scripts") not in sys.path:
    sys.path.insert(0, str(TREE / "scripts"))
# the shared module of the post hoc analysis (wave 1) is imported first: it puts the src/ of its own tree in front and
# checks that dt_catgard comes from there (in production it is this tree; a work tree without it uses the one of
# ~/DT-CATGARD-d2, whose src/ then serves this evaluation -- it reads predictions and needs no change of src/)
try:
    import d2p_common as C
except ModuleNotFoundError:
    sys.path.insert(1, os.environ.get("D2P_COMMON_DIR", str(Path.home() / "DT-CATGARD-d2" / "scripts")))
    import d2p_common as C
import d2_eval as E  # noqa: E402
import d2r_common as RC  # noqa: E402
import d2r_eval as RE  # noqa: E402
from d2p_w2common import (CODE_TAG, DEV, FREEZE, FRESH, GROUPS, MASK_BASES, PRED, RENORM_RUNS, SEARCH,  # noqa: E402
                          THRESHOLDS, absp, copy_variants, load_json, search_dir, sha256)
from dt_catgard.article.measures import val_thresholds  # noqa: E402
from dt_catgard.schema import CLASSES, NORMAL, VARIANTS  # noqa: E402

STUDY = {"d2fresh": "fresh", "d2u": "d2u", "d2ffresh": "flash", "d2rfresh": "random", "d2s": "d2s"}
REF = {"fresh": "dtcatgard_S", "d2u": "dtcatgard_S", "flash": "dtcatgard_Sf", "random": "dtcatgard_Sr", "d2s": "dtcatgard_S"}
PAIR = {"fresh": ("dtcatgard_S", "dtcatgard_noS"), "flash": ("dtcatgard_Sf", "dtcatgard_noSf"),
        "random": ("dtcatgard_Sr", "dtcatgard_noSr")}
OLD_FLOW = ("hgb_S", "hgb_noS", "ae_S")              # the earlier rows of the bases (970 flow features)
R1_KINDS = ("DDoS:slow_http", "DDoS:slow_post", "DDoS:slow_read")
F2_KINDS = ("DDoS:slow_http", "DDoS:http_flood", "DDoS:slow_post", "DDoS:slow_read")
S1_KINDS = ("DDoS:slow_http", "DDoS:http_flood")
D_KINDS = {"d2fresh": ("DDoS:slow_http", "DDoS:http_flood"),
           "d2rfresh": ("DDoS:slow_http", "DDoS:http_flood", "DDoS:slow_post", "DDoS:slow_read")}
LEVEL_NAME = {0.01: "fpr1", 0.001: "fpr01", "matched": "matched", "max": "max_fpr1_matched"}
# development stand-ins (--dev): the validation predictions of a frozen group trained on the same data set
DEV_SET = {"d2fresh": "d2dev_fig3_1", "d2rfresh": "d2rdevu_fig3_1", "d2ffresh": "d2fdevu_fig3_1"}
DEV_FROZEN = {"d2dev_fig3_1": ("fresh", "dtcatgard_S"), "d2rdevu_fig3_1": ("random", "dtcatgard_Sr"),
              "d2fdevu_fig3_1": ("flash", "dtcatgard_Sf")}
DEV_STANDIN = {"hgb_full_S": "hgb_S", "hgb_full_noS": "hgb_noS", "ae_full_S": "ae_S", "ae_full_noS": "ae_S",
               "hgb_fullsearch_S": "hgb_S", "hgb_fullsearch_noS": "hgb_noS"}


def lv_name(lv) -> str:
    return LEVEL_NAME[lv]


def sort_frame(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values("id", kind="stable").reset_index(drop=True)


# ------------------------------------------------------------------------------------------- inputs
def verify_inputs(fz: dict) -> None:
    """Plan, section 1 ("каждый скрипт первым делом сверяет sha256 своих входов с манифестами"): every data set the
    evaluation reads -- the fresh sets (windows, run order, run directories, episodes) and the development sets (flash
    crowds of validation, ensembles) -- and every scenario log of their runs against the post hoc freeze manifest
    (datasets, scenario_sha256); also that the manifest lists each of them and every run of their meta.json. A
    difference stops the evaluation; the checked files go into meta.inputs."""
    need = {name: d for name, d in list(DEV.items()) + list(FRESH.items())}
    have = {name: d["dir"] for name, d in fz["datasets"].items()}
    for name, d in need.items():
        if have.get(name) != d:
            raise SystemExit(f"the post hoc freeze manifest has no data set {name} ({d})")
    for name, d in fz["datasets"].items():
        for f, h in d["files"].items():
            p = absp(d["dir"]) / f
            if C.sha256(p) != h:
                raise SystemExit(f"{d['dir']}/{f}: sha256 differs from the post hoc freeze manifest")
            C.record_input(p, h)
        for rd in load_json(f"{d['dir']}/meta.json")["run_dirs"]:
            if str(rd) not in fz["scenario_sha256"]:
                raise SystemExit(f"{rd}: no scenario log in the post hoc freeze manifest")
    for rd, h in fz["scenario_sha256"].items():
        p = Path(rd) / "scenario.jsonl"
        if C.sha256(p) != h:
            raise SystemExit(f"{p}: sha256 differs from the post hoc freeze manifest")
        C.record_input(p, h)


# ------------------------------------------------------------------------------------------- sources of predictions
class Source:
    """(frames per seed, thresholds per seed) of a group on a set. Main mode: new groups from
    results/article_d2/posthoc/predictions/<set>/<group>/<k>.npz with the thresholds of thresholds.json (recomputed from
    the validation predictions recorded in the freeze manifest and compared); frozen groups on a fresh set from the
    saved predictions of their opening (d2p_common.load_group, sha256 against predictions_sha256.txt), on the copies of
    wave 2 from the predictions of d2p_apply with their frozen thresholds. --dev: everything from the validation
    predictions of frozen models of the same development set (no fresh data)."""

    def __init__(self, dev: bool):
        self.dev = dev
        self.thr_cache = {}
        if not dev:
            self.fz = load_json(FREEZE)
            C.record_input(absp(FREEZE))
            verify_inputs(self.fz)                 # first step (plan, section 1): data sets and scenario logs
            if sha256(THRESHOLDS) != self.fz["thresholds"]["sha256"]:
                raise SystemExit(f"{THRESHOLDS}: sha256 differs from the freeze manifest")
            self.thr = load_json(THRESHOLDS)["groups"]
            C.record_input(absp(THRESHOLDS))
            self.pred_sha = {}                    # sha256 of the files d2p_apply wrote (one record per process)
            for man in sorted(absp(PRED).glob("sha256_*.json")):
                self.pred_sha.update(json.loads(man.read_text()))

    def load_pred(self, key: str, group: str, k: int) -> pd.DataFrame:
        p = absp(PRED) / key / group / f"{k:02d}.npz"
        want = self.pred_sha.get(f"{key}/{group}/{k:02d}.npz")
        if want is None or sha256(p) != want:
            raise SystemExit(f"{p}: not recorded by d2p_apply or changed since")
        C.record_input(p, want)
        return RE.frame(np.load(p, allow_pickle=False))

    # -- thresholds
    def _thr_dict(self, t: dict) -> dict:
        out = {0.01: float(t["0.01"]), 0.001: float(t["0.001"])}
        if "matched" in t:
            out["matched"] = float(t["matched"])
            out["max"] = max(out[0.01], out["matched"])
        return out

    def _dev_thresholds(self, val: pd.DataFrame, dataset: str) -> dict:
        t = {str(k): v for k, v in val_thresholds(val).items()}
        if dataset == "d2rdevu_fig3_1":
            fl = RC.flash_masks(val, absp(DEV[dataset]), RC.TRAIN_SHAPES)["all"]
            t["matched"] = RC.matched_threshold(1.0 - val["p_0"].to_numpy()[fl], RE.CAP)
        return self._thr_dict(t)

    def new_thresholds(self, group: str):
        """Per seed, from thresholds.json, recomputed from the validation predictions (recorded in the manifest)."""
        if group in self.thr_cache:
            return self.thr_cache[group]
        d = GROUPS[group]
        out, vals = [], []
        for k, e in enumerate(self.fz["models"][group]):
            vp = absp(e["val"])
            if sha256(vp) != e["val_sha256"]:
                raise SystemExit(f"{vp}: sha256 differs from the freeze manifest")
            C.record_input(vp, e["val_sha256"])
            v = pd.read_csv(vp)
            vals.append(v)
            rec = self._dev_thresholds(v, d["dataset"])
            got = self._thr_dict(self.thr[group]["seeds"][k]["thresholds"])
            if any(abs(rec[x] - got[x]) > 0 for x in got):
                raise SystemExit(f"{group} seed {k}: thresholds.json differs from its validation predictions")
            out.append(got)
        self.thr_cache[group] = (out, vals)
        return out, vals

    # -- frames
    def new(self, group: str, key: str):
        d = GROUPS[group]
        if self.dev:
            return self.standin(group, key)
        thrs, _ = self.new_thresholds(group)
        return [self.load_pred(key, group, k) for k in range(d["seeds"])], thrs

    def new_ensemble(self, group: str, key: str, dfs=None):
        """Ensemble of a group trained on d2rdevu (d2r_eval.ensemble: mean p_0...p_4, class by the largest mean)."""
        dfs = dfs if dfs is not None else self.new(group, key)[0]
        if self.dev:
            vals = self.dev_vals(group)
        else:
            vals = self.new_thresholds(group)[1]
        e, t = RE.ensemble(dfs, vals, absp(DEV["d2rdevu_fig3_1"]))
        t = dict(t)
        if not self.dev:                  # the thresholds of the ensemble frozen in thresholds.json, compared exactly
            got = self._thr_dict(self.thr[group]["ensemble"]["thresholds"])
            if any(t[x] != got[x] for x in (0.01, 0.001, "matched")):
                raise SystemExit(f"{group}: the thresholds of the ensemble differ from thresholds.json")
        t["max"] = max(t[0.01], t["matched"])
        return e, t

    def frozen(self, group: str, key: str):
        if self.dev:
            return self.standin(group, key)
        study = STUDY[key]
        dfs, thrs = C.load_group(study, group)
        return dfs, [self._with_max(t) for t in thrs]

    def frozen_ensemble(self, name: str, key: str):
        if self.dev:
            g = C.ENSEMBLES[name]
            dfs = self.standin(g, key)[0]
            e, t = RE.ensemble(dfs, self.dev_vals(g), absp(DEV["d2rdevu_fig3_1"]))
        else:
            e, t = C.ensemble("random", name)
        t = dict(t)
        t["max"] = max(t[0.01], t["matched"])
        return e, t

    def frozen_on(self, group: str, study: str, key: str):
        """A frozen group applied by d2p_apply to a set of wave 2 (copies, d2s__renorm, d2fresh for [П] 16), with the
        thresholds of its own validation (frozen, not recomputed)."""
        if self.dev:
            return self.standin(group, key.split("__")[0])
        thrs = [self._with_max(t) for t in C.thresholds(study, group)]
        return [self.load_pred(key, group, k) for k in range(len(thrs))], thrs

    @staticmethod
    def _with_max(t: dict) -> dict:
        t = dict(t)
        if "matched" in t:
            t["max"] = max(t[0.01], t["matched"])
        return t

    # -- development stand-ins
    @staticmethod
    def standin_group(group: str) -> str:
        """The frozen group whose validation predictions stand in for a group in --dev: the boosting and autoencoder
        rows of the main study for the bases, the frozen model of the same training set and the same side of channel S
        for a new DT-CATGARD group, a frozen group for itself."""
        if group in DEV_STANDIN:
            return DEV_STANDIN[group]
        if group in GROUPS:
            d = GROUPS[group]
            study = DEV_FROZEN[d["dataset"]][0]
            return PAIR[study][0] if d["service"] else PAIR[study][1]
        return group

    def dev_vals(self, group: str) -> list:
        g = self.standin_group(group)
        study = next(s for s in ("fresh", "flash", "random") if g in C.entries(s))
        out = []
        for v in C.load_val(study, g):
            v = sort_frame(v)
            if "variant" not in v.columns:          # the bases' validation files have no kind column
                dataset = next(d for d, (st, _) in DEV_FROZEN.items() if st == study) if g not in GROUPS else None
                var = self._variants(dataset or "d2dev_fig3_1")
                v = v.assign(variant=var[v["id"].to_numpy()].astype(int))
            out.append(v)
        return out

    def _variants(self, dataset: str) -> np.ndarray:
        if not hasattr(self, "_var"):
            self._var = {}
        if dataset not in self._var:
            self._var[dataset] = np.load(absp(DEV[dataset]) / "ticks.npz")["variant"]
        return self._var[dataset]

    def standin(self, group: str, key: str):
        dataset = DEV_SET[key]
        vals = self.dev_vals(group)
        return vals, [self._dev_thresholds(v, dataset) for v in vals]


# ------------------------------------------------------------------------------------------- context of a set
class Ctx:
    """Windows of a set (the reference frame), its runs, kinds, normal windows, flash crowds."""

    def __init__(self, df0: pd.DataFrame, key: str, ds_dir: Path, study=None):
        self.key, self.df0, self.ds_dir, self.study = key, df0, ds_dir, study
        self.runs = C.runs_of(df0)
        y, v = df0["y_true"].to_numpy(), df0["variant"].to_numpy()
        present = sorted(set(v[y != NORMAL].tolist()) - {0})
        self.kinds = {VARIANTS[i]: [VARIANTS[i]] for i in present}
        for gname, ks in E.KIND_GROUPS.items():          # kind groups of the main study (S1, S5) where present
            have = [k for k in ks if VARIANTS.index(k) in present]
            if len(ks) > 1 and have:
                self.kinds[f"group:{gname}"] = list(ks)
        self.normal = C.normal_mask(df0)
        fm = RC.flash_masks(df0, ds_dir, C.ALL_SHAPES)
        self.crowds = {s: m for s, m in fm.items() if m.any()}
        self.outside = self.normal & ~fm["all"]

    def check(self, dfs) -> None:
        ids = self.df0["id"].to_numpy()
        for df in dfs:
            if not np.array_equal(df["id"].to_numpy(), ids):
                raise SystemExit(f"{self.key}: predictions hold other windows than the reference")


def levels_of(*thr_lists) -> tuple:
    lv = [0.01, 0.001]
    if all(all("matched" in t for t in tl) for tl in thr_lists):
        lv += ["matched", "max"]
    return tuple(lv)


def values(dfs, thrs, ctx: Ctx, gen, table: bool = True) -> dict:
    """Measures of one model (seeds) or one ensemble on a set."""
    ctx.check(dfs)
    runs = ctx.runs
    out = {}
    for lv in levels_of(thrs):
        blk = dict(kinds={n: C.kind_block(dfs, thrs, ks, runs, lv, gen) for n, ks in ctx.kinds.items()},
                   fpr={"all_normal": C.share_block(dfs, thrs, ctx.normal, runs, lv, gen),
                        "outside_crowds": C.share_block(dfs, thrs, ctx.outside, runs, lv, gen)},
                   crowds={s: C.share_block(dfs, thrs, m, runs, lv, gen) for s, m in ctx.crowds.items()})
        out[lv_name(lv)] = blk
    out["episodes_half"] = E.episodes_per_kind(dfs)
    if table:
        thr2 = [{0.01: t[0.01], 0.001: t[0.001]} for t in thrs]
        out["table"] = RE.measures({"g": dfs}, {"g": thr2}, ctx.df0, runs, ["g"], gen, C.N_BOOT)["g"]
    out["seeds"] = len(dfs)
    return out


def diff(A, B, ctx: Ctx, gen) -> dict:
    """A - B (each (frames, thresholds)) on the same windows: kinds by the run measure, FPR and crowd alarms by the run
    mean and pooled; two-level bootstrap (one-seed sides: over the runs)."""
    (da, ta), (db, tb) = A, B
    ctx.check(da)
    ctx.check(db)
    runs = ctx.runs
    out = {}
    for lv in levels_of(ta, tb):
        def pair(mask):
            per_run = C.boot_two_level(C.mask_matrix(da, ta, mask, runs, lv), gen, C.mask_matrix(db, tb, mask, runs, lv))
            na, den = C.count_matrix(da, ta, mask, runs, lv)
            nb, _ = C.count_matrix(db, tb, mask, runs, lv)
            return dict(per_run=per_run, pooled=C.boot_pooled_diff(na, den, nb, gen))
        out[lv_name(lv)] = dict(
            kinds={n: C.boot_two_level(C.run_matrix(da, ta, ks, lv, runs), gen, C.run_matrix(db, tb, ks, lv, runs))
                   for n, ks in ctx.kinds.items()},
            fpr={"all_normal": pair(ctx.normal), "outside_crowds": pair(ctx.outside)},
            crowds={s: pair(m) for s, m in ctx.crowds.items()})
    return out


def make_ctx(src: Source, key: str) -> Ctx:
    if src.dev:
        dataset = DEV_SET[key]
        study, g = DEV_FROZEN[dataset]
        df0 = sort_frame(C.load_val(study, g)[0])
        return Ctx(df0, key, absp(DEV[dataset]))
    study = STUDY[key]
    df0 = C.load_preds(study, REF[study])[0]
    return Ctx(df0, key, C.dataset_dir(study), study)


def keys_of(src: Source, group: str) -> list:
    keys = list(GROUPS[group]["apply"])
    if src.dev:
        keys = [k for k in keys if DEV_SET.get(k) == GROUPS[group]["dataset"]]
    return keys


def comparators(group: str, key: str) -> list:
    """Frozen "with S" / "without S" models of the group's study available on the set (on d2u and d2s the third study's
    models were never applied: the main study's are used there)."""
    study = GROUPS[group]["study"]
    if study == "flash" and key in ("d2ffresh", "d2rfresh"):
        return list(PAIR["flash"])
    if study == "random":
        return list(PAIR["random"])
    return list(PAIR["fresh"])


# ------------------------------------------------------------------------------------------- generic item
def group_item(src: Source, groups: list, gen, extra_frozen=(), ensembles: bool = False) -> dict:
    """Values of every group on every set of section 5, its differences with the frozen comparators and, for a pair of
    a variant, with S minus without S; ensembles of the groups trained on d2rdevu."""
    out = {}
    for key in dict.fromkeys(k for g in groups for k in keys_of(src, g)):
        ctx = make_ctx(src, key)
        res = dict(groups={}, frozen={}, diffs={}, pairs={})
        cache = {}
        for g in groups:
            if key not in keys_of(src, g):
                continue
            cache[g] = src.new(g, key)
            res["groups"][g] = values(*cache[g], ctx, gen)
            if ensembles and GROUPS[g]["dataset"] == "d2rdevu_fig3_1":
                e, t = src.new_ensemble(g, key, cache[g][0])
                cache[f"ens_{g}"] = ([e], [t])
                res["groups"][f"ens_{g}"] = values([e], [t], ctx, gen)
        fro = {}
        for g in list(dict.fromkeys([c for g in cache if g in GROUPS for c in comparators(g, key)] + list(extra_frozen))):
            try:
                fro[g] = src.frozen(g, key)
            except (KeyError, FileNotFoundError, SystemExit) as exc:
                if src.dev:
                    continue
                raise SystemExit(f"{g} on {key}: {exc}")
            res["frozen"][g] = values(*fro[g], ctx, gen)
        if ensembles and key == "d2rfresh":
            for name in ("ens_Sr", "ens_noSr"):
                e, t = src.frozen_ensemble(name, key)
                fro[name] = ([e], [t])
                res["frozen"][name] = values([e], [t], ctx, gen)
        for g, A in cache.items():
            base = g[4:] if g.startswith("ens_") else g
            comps = comparators(base, key)
            if g.startswith("ens_"):
                comps = ["ens_Sr", "ens_noSr"]
            for c in comps:
                if c in fro:
                    res["diffs"][f"{g} - {c}"] = diff(A, fro[c], ctx, gen)
        for g in cache:
            p = GROUPS.get(g, {}).get("pair")
            if p and p in cache:
                res["pairs"][f"{g} - {p}"] = diff(cache[g], cache[p], ctx, gen)
                if f"ens_{g}" in cache and f"ens_{p}" in cache:
                    res["pairs"][f"ens_{g} - ens_{p}"] = diff(cache[f"ens_{g}"], cache[f"ens_{p}"], ctx, gen)
        out[key] = res
    return out


def p2_table(src: Source, group: str, gen) -> dict:
    """[П] 2 for a group trained on d2rdevu (per seed and ensemble): on its validation (development data) the shares of
    normal windows outside the crowds, of all normal windows and of the crowd windows above the matched-cost threshold;
    on d2rfresh at the matched cost, FPR 1 %, 0.1 % and the larger of FPR 1 % and the matched cost: crowd alarms (all
    shapes and per shape), normal windows outside the crowds and all, the kinds of R1."""
    key = "d2rfresh"
    ctx = make_ctx(src, key)
    dfs, thrs = src.new(group, key)
    vals = src.dev_vals(group) if src.dev else src.new_thresholds(group)[1]
    dev_dir = absp(DEV["d2rdevu_fig3_1"])
    val_rows = []
    vs = [sort_frame(v) for v in vals]
    ve = vs[0].copy()
    ve["p_0"] = np.mean([v["p_0"].to_numpy() for v in vs], axis=0)
    e, te = src.new_ensemble(group, key, dfs)
    for name, v, t in [(f"seed {k}", vs[k], thrs[k]) for k in range(len(vs))] + [("ensemble", ve, te)]:
        fm = RC.flash_masks(v, dev_dir, C.ALL_SHAPES)
        score = 1.0 - v["p_0"].to_numpy()
        normal = v["y_true"].to_numpy() == NORMAL
        above = score > t["matched"]
        val_rows.append(dict(model=name, threshold=t["matched"], normal_outside=float(above[normal & ~fm["all"]].mean()),
                             normal_all=float(above[normal].mean()),
                             crowds={s: float(above[m].mean()) for s, m in fm.items() if m.any()},
                             windows=dict(normal=int(normal.sum()), crowds=int(fm["all"].sum()))))
    fresh = {}
    kinds = {k.split(":")[1]: [k] for k in R1_KINDS}
    for name, (d, t) in (("seeds", (dfs, thrs)), ("ensemble", ([e], [te]))):
        fresh[name] = {}
        for lv in (0.01, 0.001, "matched", "max"):
            fresh[name][lv_name(lv)] = dict(
                crowds={s: C.share_block(d, t, m, ctx.runs, lv, gen) for s, m in ctx.crowds.items()},
                normal_outside=C.share_block(d, t, ctx.outside, ctx.runs, lv, gen),
                normal_all=C.share_block(d, t, ctx.normal, ctx.runs, lv, gen),
                kinds={n: C.kind_block(d, t, ks, ctx.runs, lv, gen) for n, ks in kinds.items()})
    return dict(validation=val_rows, fresh=fresh)


# ------------------------------------------------------------------------------------------- items
def item_1a(src, gen):
    out = group_item(src, ["onlyS", "onlyS_r"], gen, ensembles=True)
    if not src.dev or "d2rfresh" in out:
        out["p2_onlyS_r"] = p2_table(src, "onlyS_r", gen)
    return out


def item_1v(src, gen):
    groups = ["hgb_full_S", "hgb_full_noS", "ae_full_S", "ae_full_noS", "hgb_fullsearch_S", "hgb_fullsearch_noS"]
    out = group_item(src, groups, gen, extra_frozen=() if src.dev else OLD_FLOW)
    search = {}
    for g in SEARCH:
        p = absp(search_dir(g)) / "summary.json"
        if p.exists():
            C.record_input(p)
            s = json.loads(p.read_text())
            search[g] = [dict(index=r["index"], config=r["config"], val_macro_f1=r["val_macro_f1"], val_fpr=r["val_fpr"],
                              meets_fpr=r["meets_fpr"], selected=r["selected"]) for r in s["rows"]]
        elif not src.dev:
            raise SystemExit(f"missing {p}")
    out["search"] = search
    return out


def item_1g(src, gen):
    return group_item(src, ["halfS_agent", "halfS_server"], gen)


def item_1e(src, gen):
    return group_item(src, ["nograph_S", "nograph_noS"], gen)


def item_6(src, gen):
    return {"6.1": group_item(src, ["notime_Sf", "notime_noSf"], gen),
            "6.2": group_item(src, ["nosessions_Sr", "nosessions_noSr"], gen, ensembles=True),
            "6.2_p2": p2_table(src, "nosessions_Sr", gen),
            "6.3": group_item(src, ["notime_S", "notime_noS"], gen)}


def role_of(variant: str, ep: dict) -> str:
    """Group of an episode in a variant of [П] 1 (д). 'drop' variants (S taken from h_i): the victim is h_i ->
    victim_without_S; an attacker is h_i and the victim another host -> attacker_only_without_S; else all_with_S.
    'only' variants (S kept only at h_i): the victim is h_i -> victim_only_with_S; else victim_without_S."""
    kind, h = variant.split("_")[1], f"h{variant.rsplit('h', 1)[1]}"
    if kind == "drop":
        if ep["victim"] == h:
            return "victim_without_S"
        return "attacker_only_without_S" if h in (ep.get("attackers") or []) else "all_with_S"
    return "victim_only_with_S" if ep["victim"] == h else "victim_without_S"


def role_groups(ctx: Ctx, variants_: list) -> tuple:
    """({variant: group name of every window ("" outside episodes)}, episodes, {variant: group of every episode})."""
    idx, eps = C.episode_index(ctx.df0, ctx.ds_dir)
    labels, per_ep = {}, {}
    for v in variants_:
        names = [role_of(v, ep) for ep in eps]
        per_ep[v] = names
        labels[v] = np.array([names[i] if i >= 0 else "" for i in idx], dtype=object)
    return labels, eps, per_ep


class Pooled:
    """Per (group of a kind, kind of attack, level): the windows of the kind in episodes of the group, summed over the
    variants of its kind per run and seed -- num (seeds, runs), den (runs) -- for the masked and the intact
    predictions; the variants are added one at a time, so that the frames of one variant only are held."""

    def __init__(self, ctx: Ctx, n_seeds: int):
        self.ctx, self.size = ctx, int(ctx.runs.max()) + 1
        self.y, self.var = ctx.df0["y_true"].to_numpy(), ctx.df0["variant"].to_numpy()
        self.run = ctx.df0["run"].to_numpy()
        self.n = n_seeds
        self.acc = {}

    def add(self, key, sel: np.ndarray, dfs, thrs, lv, which: str) -> None:
        num, den = self.acc.setdefault((key, lv, which), (np.zeros((self.n, self.size)), np.zeros(self.size)))
        den += np.bincount(self.run[sel], minlength=self.size)
        for s, (df, t) in enumerate(zip(dfs, thrs)):
            hit = (1.0 - df["p_0"].to_numpy()) > t[lv]
            num[s] += np.bincount(self.run[sel], weights=hit[sel], minlength=self.size)

    def matrix(self, key, lv, which: str) -> np.ndarray:
        num, den = self.acc[(key, lv, which)]
        runs = self.ctx.runs
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(den[runs] > 0, num[:, runs] / np.maximum(den[runs], 1), np.nan)


GROUP_NAMES = {"drop": ("victim_without_S", "attacker_only_without_S", "all_with_S"),
               "only": ("victim_only_with_S", "victim_without_S")}


def item_1d(src, gen):
    out = {}
    fam = copy_variants()["mask"]
    for base, g in MASK_BASES.items():
        if src.dev and base not in DEV_SET:
            continue
        study = STUDY[base]
        ctx = make_ctx(src, base)
        intact, thrs = src.frozen(g, base)
        labels, eps, per_ep = role_groups(ctx, fam)
        pool = Pooled(ctx, len(thrs))
        y, var = ctx.df0["y_true"].to_numpy(), ctx.df0["variant"].to_numpy()
        res = dict(groups={}, fpr={}, episodes_per_group={})
        for v in fam:                                    # one variant's frames at a time
            kind = v.split("_")[1]
            masked = src.frozen_on(g, study, f"{base}__{v}")[0]
            ctx.check(masked)
            for gname in GROUP_NAMES[kind]:
                for kd in D_KINDS[base]:
                    sel = (y != NORMAL) & (var == VARIANTS.index(kd)) & (labels[v] == gname)
                    for lv in (0.01, 0.001):
                        pool.add((kind, gname, kd), sel, masked, thrs, lv, "masked")
                        pool.add((kind, gname, kd), sel, intact, thrs, lv, "intact")
            res["fpr"][v] = {lv_name(lv): C.share_block(masked, thrs, ctx.normal, ctx.runs, lv, gen)
                             for lv in (0.01, 0.001)}
            del masked
        for kind, names in GROUP_NAMES.items():
            vs = [v for v in fam if v.split("_")[1] == kind]
            for gname in names:
                key = f"{kind}:{gname}"
                res["groups"][key] = {}
                # episode-variant pairs in the group (an episode counts once in every variant it falls into the group)
                res["episodes_per_group"][key] = {kd: int(sum(1 for v in vs for ep, n in zip(eps, per_ep[v])
                                                              if n == gname and ep["kind"] == kd)) for kd in D_KINDS[base]}
                for kd in D_KINDS[base]:
                    res["groups"][key][kd] = {}
                    for lv in (0.01, 0.001):
                        Mm = pool.matrix((kind, gname, kd), lv, "masked")
                        Mi = pool.matrix((kind, gname, kd), lv, "intact")
                        res["groups"][key][kd][lv_name(lv)] = dict(masked=C.single_full(Mm, gen),
                                                                   intact=C.single_full(Mi, gen),
                                                                   masked_minus_intact=C.boot_two_level(Mm, gen, Mi))
        res["fpr"]["intact"] = {lv_name(lv): C.share_block(intact, thrs, ctx.normal, ctx.runs, lv, gen)
                                for lv in (0.01, 0.001)}
        out[base] = res
    return out


def calib_thresholds(dfs, cal: np.ndarray) -> list:
    """Per seed, thresholds of FPR 1 % and 0.1 % on the normal windows of the calibration runs (measures.val_thresholds
    on those windows)."""
    out = []
    for df in dfs:
        sel = np.isin(df["run"].to_numpy(), cal)
        out.append(val_thresholds(df[sel]))
    return out


def subset(dfs, keep: np.ndarray) -> list:
    return [df[keep].reset_index(drop=True) for df in dfs]


CAL_SAMPLES = {"aa": (0, 0), "bb": (1, 1), "ab": (0, 1)}      # the calibration pair drawn with replacement


def measures_7m(df0: pd.DataFrame) -> dict:
    """{name: kinds} of [П] 7 (scripts/d2p_07_d2s.measures_of): the kinds with windows in schema.VARIANTS order, then
    every kind group of d2_eval.KIND_GROUPS with a kind present."""
    y, v = df0["y_true"].to_numpy(), df0["variant"].to_numpy()
    kinds = [VARIANTS[int(k)] for k in sorted(np.unique(v[y != NORMAL])) if int(k) > 0]
    out = {k: [k] for k in kinds}
    for g, ks in C.KIND_GROUPS.items():
        if any(k in kinds for k in ks):
            out[g] = list(ks)
    return out


def _run_counts(score, t, masks: dict, run_pos, R) -> dict:
    """{name: (windows above t per run, windows per run)} of every measure mask ("__normal__": the normal windows)."""
    hit = score > t
    return {n: (np.bincount(run_pos[m], weights=hit[m], minlength=R), np.bincount(run_pos[m], minlength=R).astype(float))
            for n, m in masks.items()}


def _cal_point(nums, den, ev, name) -> float:
    """Point value over the evaluation runs ev (scripts/d2p_07_d2s.part_b, evaluate): a kind -- mean over the seeds of
    the mean over the runs with its windows (d2_eval.single); FPR pooled over the windows; FPR as the mean of the run
    shares."""
    if name == "fpr_pooled":
        return float(np.mean(nums[:, ev].sum(axis=1) / den[ev].sum()))
    if name == "fpr_per_run":
        return float((nums[:, ev] / np.maximum(den[ev], 1)).mean())
    ok = ev[den[ev] > 0]
    return None if not len(ok) else float((nums[:, ok] / den[ok]).mean())


def _cal_reps(nums, d, rr, sd, name) -> np.ndarray:
    """Replicates of one measure over the evaluation runs with windows (columns of nums, d) for the run draws rr and the
    seed draws sd (d2_eval.boot_mean; pooled FPR: the run multiplicities as weights, d2p_common.boot_pooled)."""
    if name == "fpr_pooled":
        w = C.run_weights(rr, len(d))
        per_seed = (w @ nums.T) / np.maximum(w @ d, 1e-12)[:, None]
        return np.take_along_axis(per_seed, sd, axis=1).mean(axis=1)
    return E.boot_mean(nums / d, rr, sd)


def _pct2(reps) -> dict:
    reps = np.asarray(reps, float)
    if not np.isfinite(reps).any():
        return dict(lo=None, hi=None)
    return dict(lo=float(np.nanpercentile(reps, 2.5)), hi=float(np.nanpercentile(reps, 97.5)))


def calib_block(sides: dict, df0: pd.DataFrame, runs: np.ndarray, names: list, pair, gen, n_boot: int) -> dict:
    """[П] 7 part M by the scheme of the main pair of [П] 7 (module docstring; scripts/d2p_07_d2s.part_b): sides
    {name: frames per seed on the windows of df0, every run}. For every side and level: the thresholds of the three
    samples of the pair per seed, the point values at ab on the other runs, the interval with the threshold recomputed
    on the replicate's sample of the pair (lo, hi) and with the threshold of the pair kept fixed (fixed_lo, fixed_hi).
    With two sides also their difference (first minus second): one sample of the pair and one run draw for both sides,
    the seeds of each side independently."""
    R = len(runs)
    run_pos = np.searchsorted(runs, df0["run"].to_numpy())
    normal = C.normal_mask(df0)
    meas = measures_7m(df0)
    masks = {n: C.kind_mask(df0, ks) for n, ks in meas.items()}
    masks["__normal__"] = normal
    order = list(meas) + ["fpr_pooled", "fpr_per_run"]
    pos = {n: i for i, n in enumerate(names)}
    cal = (pos[pair[0]], pos[pair[1]])
    ev = np.array([r for r in range(R) if r not in cal])
    counts, out = {}, {}
    for side, dfs in sides.items():
        for df in dfs:
            if not np.array_equal(df["id"].to_numpy(), df0["id"].to_numpy()):
                raise SystemExit(f"[П] 7 part M, {side}: predictions hold other windows than the reference")
        scores = [1.0 - df["p_0"].to_numpy() for df in dfs]
        snorm = [[s[normal & (run_pos == r)] for r in range(R)] for s in scores]
        out[side] = {}
        for lv in C.LEVELS:
            thr = {c: [float(np.quantile(np.concatenate([snorm[s][cal[i]] for i in ij]), 1.0 - lv)) for s in range(len(dfs))]
                   for c, ij in CAL_SAMPLES.items()}
            counts[side, lv] = {c: [_run_counts(scores[s], thr[c][s], masks, run_pos, R) for s in range(len(dfs))]
                                for c in CAL_SAMPLES}
            out[side][lv_name(lv)] = dict(thresholds=thr, measures={})

    def nums_den(side, lv, c, name):
        key = "__normal__" if name.startswith("fpr") else name
        cc = counts[side, lv][c]
        return np.stack([x[key][0] for x in cc]), cc[0][key][1]

    def choose(reps_by_sample, which):
        reps = np.stack(reps_by_sample, axis=1)                          # (B, 3): aa, bb, ab
        return reps[np.arange(len(reps)), which], reps[:, 2]

    for side in sides:                                                   # every side alone
        for lv in C.LEVELS:
            res = out[side][lv_name(lv)]["measures"]
            for name in order:
                nums, den = nums_den(side, lv, "ab", name)
                seeds_pt = [_cal_point(nums[s:s + 1], den, ev, name) for s in range(len(nums))]
                r = dict(value=_cal_point(nums, den, ev, name), seeds=seeds_pt)
                ok = ev[den[ev] > 0]
                if not len(ok):
                    res[name] = dict(r, lo=None, hi=None, fixed_lo=None, fixed_hi=None, runs=0)
                    continue
                draw = gen.integers(0, 2, (n_boot, 2))
                which = np.where(draw[:, 0] == draw[:, 1], np.where(draw[:, 0] == 0, 0, 1), 2)     # aa, bb, ab
                rr, (sd,) = E.draws(gen, len(ok), n_boot, (len(nums),))
                reps = [_cal_reps(nums_den(side, lv, c, name)[0][:, ok], den[ok], rr, sd, name) for c in CAL_SAMPLES]
                rec, fixed = choose(reps, which)
                fx = _pct2(fixed)
                res[name] = dict(r, runs=int(len(ok)), **_pct2(rec), fixed_lo=fx["lo"], fixed_hi=fx["hi"])
    if len(sides) == 2:                                                  # first side minus second
        a, b = list(sides)
        dname = f"{a} - {b}"
        out[dname] = {}
        for lv in C.LEVELS:
            res = out[dname][lv_name(lv)] = {}
            for name in order:
                na, den = nums_den(a, lv, "ab", name)
                nb, _ = nums_den(b, lv, "ab", name)
                pa, pb = _cal_point(na, den, ev, name), _cal_point(nb, den, ev, name)
                r = dict(delta=None if pa is None or pb is None else pa - pb)
                ok = ev[den[ev] > 0]
                if not len(ok):
                    res[name] = dict(r, lo=None, hi=None, fixed_lo=None, fixed_hi=None, runs=0)
                    continue
                draw = gen.integers(0, 2, (n_boot, 2))
                which = np.where(draw[:, 0] == draw[:, 1], np.where(draw[:, 0] == 0, 0, 1), 2)
                rr, (sa, sb) = E.draws(gen, len(ok), n_boot, (len(na), len(nb)))
                ra, fa = choose([_cal_reps(nums_den(a, lv, c, name)[0][:, ok], den[ok], rr, sa, name) for c in CAL_SAMPLES],
                                which)
                rb, fb = choose([_cal_reps(nums_den(b, lv, c, name)[0][:, ok], den[ok], rr, sb, name) for c in CAL_SAMPLES],
                                which)
                fx = _pct2(fa - fb)
                res[name] = dict(r, runs=int(len(ok)), **_pct2(ra - rb), fixed_lo=fx["lo"], fixed_hi=fx["hi"])
    return out


def item_7m(src, gen):
    """[П] 7 part M (plan, section 5): the frozen dtcatgard_S and dtcatgard_noS on d2s with the normalisation refitted
    on r1701 and r1702 (application of d2p_apply, set d2s__renorm) next to their saved predictions without it (the
    opening of the second study), thresholds by the calibration pair, measures on the other eight runs -- the scheme of
    the main pair of [П] 7 (module docstring). --dev: the validation predictions of the frozen models on d2dev (8 runs)
    stand in for both sides (identical: every difference is 0), the pair is its first two runs by number."""
    if src.dev:
        dataset = "d2dev_fig3_1"
        df0 = src.dev_vals("dtcatgard_S")[0]
        nm = C.run_name_map(absp(DEV[dataset]))
        runs = C.runs_of(df0)
        names = [nm[int(r)] for r in runs]
        pair = tuple(sorted(names)[:2])
        sides_of = {g: (lambda g=g: {"renormalised": src.standin(g, "d2fresh")[0],
                                     "without_renormalisation": src.standin(g, "d2fresh")[0]})
                    for g in ("dtcatgard_S", "dtcatgard_noS")}
    else:
        df0 = C.load_preds("d2s", REF["d2s"])[0]
        runs = C.runs_of(df0)
        names = C.run_names("d2s", runs)
        pair = tuple(RENORM_RUNS)
        sides_of = {g: (lambda g=g: {"renormalised": src.frozen_on(g, "fresh", "d2s__renorm")[0],
                                     "without_renormalisation": C.load_preds("d2s", g)})
                    for g in ("dtcatgard_S", "dtcatgard_noS")}
    if any(p not in names for p in pair):
        raise SystemExit(f"[П] 7 part M: calibration runs {pair} not among the runs of the set")
    keep = ~np.isin(np.array(names), pair)
    ev_names = [n for n, k in zip(names, keep) if k]
    ev_ids = runs[keep]
    sel = np.isin(df0["run"].to_numpy(), ev_ids)
    out = dict(calibration_runs=list(pair), evaluation_runs=ev_names, measures=list(measures_7m(df0)) +
               ["fpr_pooled", "fpr_per_run"], scheme="d2p_07_d2s.part_b (main pair of [П] 7)", groups={})
    for g, get in sides_of.items():
        sides = get()
        res = calib_block(sides, df0, runs, names, pair, gen, C.N_BOOT)
        for side, dfs in sides.items():
            res[side]["episodes_half"] = E.episodes_per_kind(subset(dfs, sel))
        out["groups"][g] = res
    return out


def item_14(src, gen):
    out = {}
    fam = copy_variants()["corrupt"]
    for base, g in MASK_BASES.items():
        if src.dev and base not in DEV_SET:
            continue
        study = STUDY[base]
        ctx = make_ctx(src, base)
        intact = src.frozen(g, base)
        res = dict(intact=values(*intact, ctx, gen, table=False), variants={})
        ens_intact = src.frozen_ensemble("ens_Sr", base) if base == "d2rfresh" else None
        if ens_intact is not None:
            res["intact_ensemble"] = values([ens_intact[0]], [ens_intact[1]], ctx, gen, table=False)
        for v in fam:
            cor = src.frozen_on(g, study, f"{base}__{v}")
            r = dict(values=values(*cor, ctx, gen, table=False), minus_intact=diff(cor, intact, ctx, gen))
            if ens_intact is not None:
                vals = src.dev_vals(g) if src.dev else C.load_val("random", g)
                e, t = RE.ensemble(cor[0], vals, absp(DEV["d2rdevu_fig3_1"]))
                t = dict(t)
                t["max"] = max(t[0.01], t["matched"])
                r["ensemble"] = dict(values=values([e], [t], ctx, gen, table=False),
                                     minus_intact=diff(([e], [t]), ([ens_intact[0]], [ens_intact[1]]), ctx, gen))
            res["variants"][v] = r
        out[base] = res
    return out


def confusion(dfs) -> dict:
    mats = []
    for df in dfs:
        m = np.zeros((len(CLASSES), len(CLASSES)), dtype=np.int64)
        np.add.at(m, (df["y_true"].to_numpy(), df["y_pred"].to_numpy()), 1)
        mats.append(m)
    rows = [m / np.maximum(m.sum(axis=1, keepdims=True), 1) for m in mats]
    return dict(classes=list(CLASSES), counts=[m.tolist() for m in mats], row_share_mean=np.mean(rows, axis=0).tolist())


def item_16b(src, gen):
    if src.dev:
        return {}
    key = "d2fresh"
    ctx = make_ctx(src, key)
    out = dict(groups={})
    for g in ("dtcatgard_Sr", "dtcatgard_noSr", "dtcatgard_Sr_notime"):
        dfs, thrs = src.frozen_on(g, "random", key)
        thr2 = [{0.01: t[0.01], 0.001: t[0.001]} for t in thrs]          # no matched cost on d2fresh (no crowds)
        out["groups"][g] = dict(values=values(dfs, thr2, ctx, gen), confusion=confusion(dfs))
        e, t = RE.ensemble(dfs, C.load_val("random", g), absp(DEV["d2rdevu_fig3_1"]))
        out["groups"][f"ens_{g}"] = dict(values=values([e], [{0.01: t[0.01], 0.001: t[0.001]}], ctx, gen),
                                         confusion=confusion([e]))
    return out


ITEMS = {"1a": item_1a, "1v": item_1v, "1g": item_1g, "1e": item_1e, "1d": item_1d, "6": item_6, "7m": item_7m,
         "14": item_14, "16b": item_16b}


# ------------------------------------------------------------------------------------------- report
def pct(x) -> str:
    return "—" if x is None else f"{100 * x:.1f}"


def ci(d: dict, key="value") -> str:
    if d is None or d.get(key) is None:
        return "—"
    return f"{pct(d[key])} [{pct(d.get('lo'))}; {pct(d.get('hi'))}]"


def md_groups(title: str, res: dict) -> list:
    L = [f"## {title}", ""]
    for key, r in res.items():
        if not isinstance(r, dict) or "groups" not in r:
            continue
        kinds = []
        for g in list(r["groups"]) + list(r["frozen"]):
            blk = (r["groups"].get(g) or r["frozen"].get(g))["fpr1"]["kinds"]
            kinds += [k for k in blk if k not in kinds]
        show = [k for k in kinds if k.startswith("group:") or k in F2_KINDS + R1_KINDS][:8]
        L += [f"### {key}", "", "| Модель | " + " | ".join(show) + " | FPR (все) | FPR (вне толп) | толпы |",
              "|---|" + "---|" * (len(show) + 3)]
        for g in list(r["groups"]) + list(r["frozen"]):
            b = (r["groups"].get(g) or r["frozen"].get(g))["fpr1"]
            cr = b["crowds"].get("all", {}).get("per_run") if b["crowds"] else None
            L.append(f"| {g} | " + " | ".join(ci(b["kinds"].get(k)) for k in show) +
                     f" | {ci(b['fpr']['all_normal']['pooled'])} | {ci(b['fpr']['outside_crowds']['pooled'])} | {ci(cr)} |")
        if r["diffs"] or r["pairs"]:
            L += ["", "| Разность (FPR 1 %) | " + " | ".join(show) + " |", "|---|" + "---|" * len(show)]
            for name, dd in list(r["diffs"].items()) + list(r["pairs"].items()):
                L.append(f"| {name} | " + " | ".join(ci(dd["fpr1"]["kinds"].get(k), "delta") for k in show) + " |")
        L.append("")
    return L


def report(item: str, res: dict) -> str:
    L = [f"# Post hoc, волна 2, пункт {item}", "",
         "Описательно (post hoc): точечное значение и двусторонний 95 % интервал; все значения, разности и все seed — в "
         "`summary.json`. Доля окон выше порога при FPR 1 % (пороги — по валидации данных разработки).", ""]
    if item in ("1a", "1v", "1g", "1e"):
        L += md_groups(item, {k: v for k, v in res.items() if k not in ("search", "p2_onlyS_r")})
    if item == "1v" and res.get("search"):
        for g, rows in res["search"].items():
            L += [f"## Поиск, {g}: все 20 точек на валидации", "", "| № | конфигурация | macro-F1 | FPR | FPR ≤ 1 % | выбрана |",
                  "|---|---|---|---|---|---|"]
            for r in rows:
                L.append(f"| {r['index']} | `{json.dumps(r['config'])}` | {r['val_macro_f1']:.4f} | {r['val_fpr']:.4f} | "
                         f"{'да' if r['meets_fpr'] else 'нет'} | {'да' if r['selected'] else ''} |")
            L.append("")
    if item == "6":
        for sub in ("6.1", "6.2", "6.3"):
            L += md_groups(sub, res.get(sub) or {})
    if item == "7m" and res.get("groups"):
        L += [f"## Калибровка по паре {', '.join(res['calibration_runs'])}; оценка на {len(res['evaluation_runs'])} прогонах",
              "", "Схема основной пары [П] 7: интервал — бутстреп по прогонам оценки и seed с пересчётом порога на выборке "
              "повтора (пара калибровки с возвращением); «фикс.» — порог пары без пересчёта.", "",
              "| Модель | Строка | FPR | Мера | Значение | 95 % интервал | фикс. |", "|---|---|---|---|---|---|---|"]
        for g, r in res["groups"].items():
            for side, by_lv in r.items():
                for lv, blk in by_lv.items():
                    if lv == "episodes_half":
                        continue
                    ms = blk["measures"] if "measures" in blk else blk
                    for name, m in ms.items():
                        v = m.get("value", m.get("delta"))
                        L.append(f"| {g} | {side} | {lv} | {name} | {pct(v)} | [{pct(m.get('lo'))}; {pct(m.get('hi'))}] | "
                                 f"[{pct(m.get('fixed_lo'))}; {pct(m.get('fixed_hi'))}] |")
    return "\n".join(L) + "\n"


def require_tag2(dev: bool) -> None:
    """The main mode runs on the code of the tag d2posthoc2: src/, scripts/ and configs/ of HEAD equal those of the tag
    (the commit of the freeze comes after the tag and adds results only) and nothing there is changed or untracked."""
    if dev:
        return
    import subprocess
    root = str(C.ROOT)
    if subprocess.run(["git", "-C", root, "rev-parse", "-q", "--verify", f"refs/tags/{CODE_TAG}"],
                      capture_output=True).returncode:
        raise SystemExit(f"main mode: no tag {CODE_TAG}; --dev for the tests")
    if subprocess.run(["git", "-C", root, "diff", "--quiet", CODE_TAG, "HEAD", "--", "src", "scripts", "configs"]).returncode:
        raise SystemExit(f"main mode: src/, scripts/ or configs/ of HEAD differ from the tag {CODE_TAG}")
    cs = C.code_state()
    if cs["dirty"]:
        raise SystemExit("main mode: scripts/ or src/ differ from the tagged code:\n" + "\n".join(cs["dirty"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", nargs="*", default=list(ITEMS))
    ap.add_argument("--dev", action="store_true", help="development stand-ins instead of the fresh sets (tests)")
    ap.add_argument("--out-dir", default=None, help="--dev: where the summaries go (never results/ of the tree)")
    ap.add_argument("--boot", type=int, default=None, help="--dev only: fewer replicates")
    a = ap.parse_args()
    require_tag2(a.dev)
    if a.dev:
        if not a.out_dir:
            raise SystemExit("--dev needs --out-dir")
        C.POSTHOC = Path(a.out_dir).resolve()
        if a.boot:
            C.N_BOOT = a.boot
    elif a.boot:
        raise SystemExit("--boot only with --dev (the plan: 10 000 replicates)")
    src = Source(a.dev)
    for item in a.items:
        gen = C.rng(item)
        res = ITEMS[item](src, gen)
        C.write_summary(item, res, report(item, res), mode="dev" if a.dev else "main", n_boot=C.N_BOOT,
                        extra_meta=dict(wave=2, code_tag=CODE_TAG, freeze=None if a.dev else sha256(FREEZE)))
        print(f"{item}: written to {C.OUT(item)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
