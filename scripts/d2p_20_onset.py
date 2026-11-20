"""Post hoc analysis of article D2, item [П] 20 (addendum 1 of the plan, docs/article_d2/protocol_posthoc_add1.md of the
main repository, declared 13.11.2026 before any code; the plan docs/article_d2/protocol_posthoc.md, sections 0, 2, 6, 7,
applies): the onset of the episodes of three kinds of policy violation (PolicyViolation acl_bypass, rewrite_tunnel,
acl_tamper).

Definitions (addendum, section 1):
  * planned onset t_plan = run_start.t + plan[i][1]: the i-th line of the plan of run_start in scenario.jsonl, matched to
    the i-th record attack_start or flash_start in time order; the kind run_start.kinds[i] must equal params.kind of the
    record, otherwise the count stops (PlanMismatch). Stops as well (not written in the addendum, structural; recorded
    before the tag as clarification 2): another number of records than of plan lines, another class than plan[i][0]
    (flash_start: the class Flash of stand/mininet/attacks.FLASH), no single run_start; and an episode of the scenario log
    without its record attack_start. The self-check runs this matching on the scenario log of every run of the five fresh
    series (plan_structure), so a structural error stops before the tag, not the main count halfway;
  * gap ticks: ticks of the run whose end lies in [t_plan; attack_start) of an episode of the three kinds; gap windows:
    windows whose last tick is a gap tick. The end of a tick is t0 + (tick + 1) * 0.1 s as in the labels of the data sets
    (data.stand.labels_from_scenario, d2p_common.window_end_time); the lower bound is taken with 1 us of tolerance (the
    float sum t0 + offset; tick ends lie on the 0.1 s grid of t0 and the plan offsets on 1 ms, so the true difference is
    0 or at least 1 ms), the upper one exactly as the labels. The count stops (onsets) when a gap window carries an attack
    label, when the window just before the first gap window is labelled PolicyViolation (in B the two blocks would join),
    when the recorded windows of an episode are not labelled with its class and kind, when its windows from t_plan are not
    consecutive, or when two episodes share gap windows; the self-check runs these stops on every fresh series (outcome
    only);
  * the check of the definition (development data only): for the episodes of acl_bypass and rewrite_tunnel of the
    validation runs (val_runs of configs/d2_series.yaml, d2_flash.yaml, d2_random.yaml together) whose first rule's
    install time is restored from the flow tables of the snapshots, it lies in [t_plan; t_plan + 0.05 s], and there is
    at least one such episode (clarification 1: the first rule, the change of the table -- the rule of the first command
    of stand/mininet/attacks.pv_flow_cmds, from the attacker to the server at the priority of the episode, table 0,
    cookie 0). The first rule is judged on its own bounds, whatever the second rule shows; the episodes whose first rule
    is not found, has inconsistent bounds or is ambiguous are counted and listed apart (not judged). Every injected
    rule, the validation runs of d2dev alone and the development series one by one are recorded next to it
    (within_all_rules, d2dev_only, by_series), not judged. The snapshots are read to the end with the exit code of zcat
    checked (scan_snapshots).
    Install time from the OVS duration of the rule: T in [flows_t - dur - 1 ms; flows_t + flows_reply_ms - dur + 1 ms]
    (flows_t: request time of the flow-stats reply, flows_reply_ms: request to reply as the Ryu app logged it,
    stand/ryu_app/dtcg_ryu.py; 1 ms: the millisecond clock of OVS), intersected over the polls of the episode switch from
    t_plan - 0.5 s to attack_start + 2 s; without flows_reply_ms the snapshot's collected_at is the upper end.

What is computed (addendum, section 2), for every opening (d2fresh, d2u, d2s, d2ffresh, d2rfresh: study keys fresh, d2u,
d2s, flash, random of d2p_common) and the groups of models, ensembles and rules of its descriptive table, at the frozen
thresholds, under three labellings:
  published -- the labels of the data sets; A (main) -- the gap windows are neither normal nor attack windows (dropped);
  B -- the gap windows belong to their episode (interval [t_plan; attack_end), label and kind of the episode).
In A and B the delay, the alarm on the first window and on the window before the episode of the three kinds count from
t_plan: the first window of the episode is its first window whose last tick ends not earlier than t_plan, the window
before it is the preceding window of the run (id - 1). The other kinds are not touched by the addendum.
  1. the descriptive table of the opening (dt_catgard.article.measures.block_stats / measures_from with the run draw as
     in scripts/d2_eval.py): macro-F1, TPR and FPR at the validation thresholds of FPR 1 % and 0.1 % (FPR over all normal
     windows, as fpr_at_fpr*, and outside the flash crowds, new columns fpr_outside_at_fpr1 / 0.1), alarms per hour, the
     median and 95th percentile of the delay at the decision of the model; the other measures of the tables of the
     openings (d2_eval.MEASURES: mcc, episodes detected half / any) stay in the json (the ROC, pAUC and ECE that
     measures_from also computes are not kept). In A the episode rows (d2_eval: detected half / any, delay) of the three
     kinds are those of their block in B, so that the delay counts from t_plan in both;
  2. the table of [П] 9 for the three kinds (scripts/d2p_09_delay.py: share of detected episodes, median and 95th
     percentile of the delay, alarm on the first window and on the window before the episode; levels argmax, FPR 1 %,
     0.1 %, matched cost where the thresholds have it), from attack_start ("recorded", the definition of [П] 9) and from
     t_plan ("corrected"), for every group of the table; for the groups of [П] 9 (d2fresh) its published values
     (posthoc/p09) stand next to them, and the main mode stops when the point values of the recorded version differ;
  3. the shares of the windows of the three kinds in B (d2_eval.run_matrix at FPR 1 % and 0.1 % [and matched]), next to
     the published per_kind;
  4. the gap windows by kind: count, episodes, runs, share among the normal windows of the published labels; the share of
     the false alarms of every group (normal windows of the published labels with an alarm) that lie on gap windows,
     at argmax, FPR 1 %, 0.1 % [, matched].
  Development data, descriptive: the gap windows among the normal validation windows of d2dev (main models), d2fdevu
  (flash models) and d2rdevu (fourth study and its ensembles) and the share of them above the frozen thresholds (and
  called an attack at argmax) of every model. The stock-server model (article, validated on stand_v2_fig3_1 of the main
  repository) and the rules (no validation predictions) are left out of this part.
Series without episodes of the three kinds have no gap windows: there A and B equal the published labels, and the
labelling is computed once (items 2-4 are empty).

Intervals (plan, section 2): two-level bootstrap for the models by seed (runs with replacement, then seeds), over the runs
for ensembles and rules; 10 000 replicates; two-sided 95 % percentile intervals; numpy default_rng(20261113 + 100 * 20).
Draw order, fixed with the tag: for series in (fresh, d2u, d2s, flash, random):
  (a) the run draw of the table (rng.integers(0, runs, (B, runs)), as the openings);
  (b) with gap windows: item 4 counts, d2p_common.boot_pooled per kind of the three present (schema.VARIANTS order), then
      all three together;
  (c) per group in the order of the opening's table: the seed draw of the table (rng.integers(0, seeds, (B, seeds)),
      shared by the three labellings); with gap windows then item 2 (per level, kind, version recorded / corrected: one
      d2_eval.draws each, d2p_09_delay.summarize), item 3 (per level, kind: one draw, d2p_common.single_full), item 4
      false alarms (per level: one draw, boot_ratio);
then the development part: per data set (d2dev, d2fdevu, d2rdevu), per model: the share of gap windows among the normal
ones (boot_pooled over the runs), then per level the share above the threshold (boot_pooled, runs and seeds).

Modes (as the scripts of wave 1, d2p_episodes.main_flow):
  --selfcheck  the matching of the plan on the scenario log of every run of the five fresh series (scenario logs only);
               sha256 of the inputs (predictions against posthoc/predictions_sha256.txt, models, validation, data sets
               against the freeze manifests); the published numbers reproduced: every point value of the descriptive
               tables of the five openings, the per_kind of the three kinds where the series has them, every point value
               of posthoc/p09 (and its episode counts), and the recorded version of item 2 by the path of the count
               against posthoc/p09; the stops of onsets on every fresh series (outcome only); then, only when all of
               these agree, the check of the definition on the development snapshots. Nothing new is computed on the
               fresh series;
  --dev        the measures on the dev stand-ins (validation predictions of the frozen models on d2dev, d2fdevu,
               d2rdevu, d2p_episodes.Source), any --boot, no tag check;
  main         only at the tag d2posthoc3 (TAGS, passed to d2p_common.require_tag; the tags of wave 1 in
               d2p_common.CODE_TAGS do not open it, nor does d2posthoc3 open the scripts of wave 1) with the code,
               configurations and tracked references clean, 10 000 replicates, without --out-dir, no summary yet in
               posthoc/p20; the self-check runs first (plan, published numbers, stops, then the definition) and stops on
               any mismatch before the measures.

    cd ~/DT-CATGARD-d2 && env -u DTCG_SERVICE -u DTCG_DROP_FEATURES PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 \
        PYTHONPATH=src ~/DT-CATGARD/.venv/bin/python scripts/d2p_20_onset.py [--selfcheck | --dev] [--out-dir DIR]
    (--out-dir only with --selfcheck or --dev)
"""
from __future__ import annotations

import argparse
import ast
import gc
import json
import re
import subprocess
import sys
import warnings
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_episodes as P  # noqa: E402
import d2p_common as C  # noqa: E402  (sets sys.path to src/ and scripts/)
import d2p_09_delay as D9  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from  # noqa: E402
from dt_catgard.schema import CLASSES, NORMAL, VARIANTS  # noqa: E402

ITEM = 20
TAG = "d2posthoc3"
TAGS = (TAG,)                         # the tags of the main mode of this item (d2p_common.require_tag(dev, TAGS))
ADDENDUM = dict(file="docs/article_d2/protocol_posthoc_add1.md (main repository, declared 13.11.2026)",
                sha256="9191810042bd8896c93af45ccf4a2d1a254c44f4c506cbf49c123fcf997c05ce")
SERIES = ("fresh", "d2u", "d2s", "flash", "random")
SERIES_NAME = {"fresh": "d2fresh", "d2u": "d2u", "d2s": "d2s", "flash": "d2ffresh", "random": "d2rfresh"}
THREE = ("PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel", "PolicyViolation:acl_tamper")
DEF_KINDS = ("PolicyViolation:acl_bypass", "PolicyViolation:rewrite_tunnel")
PV = CLASSES.index("PolicyViolation")
FLASH_CLASS = "Flash"                 # stand/mininet/attacks.FLASH: the class of a flash crowd in the plan
TOL_S = 1e-6
LABS = ("published", "A", "B")
EXTRA = ("fpr_outside_at_fpr1", "fpr_outside_at_fpr0.1")
TABLE_MEASURES = tuple(C.E.MEASURES) + EXTRA
SHOWN = ("macro_f1", "tpr_at_fpr1", "fpr_at_fpr1", "fpr_outside_at_fpr1", "tpr_at_fpr0.1", "fpr_at_fpr0.1",
         "fpr_outside_at_fpr0.1", "alarms_per_hour", "delay_median_s", "delay_p95_s")
ARGMAX = D9.ARGMAX
VERSIONS = ("recorded", "corrected")
SC_TOL = 1e-9
# definition check (addendum, section 1)
DEF_WINDOW_S = 0.05
OVS_MS = 0.001
SCAN_BEFORE_S, SCAN_AFTER_S = 0.5, 2.0
VAL_CONFIGS = ("configs/d2_series.yaml", "configs/d2_flash.yaml", "configs/d2_random.yaml")
D2DEV_VAL = ("r1410", "r1420", "r1423", "r1425", "r1431", "r1432", "r1433", "r1434")   # val_runs of d2_series.yaml (shown apart)
DEV_SETS = ("data/d2dev_fig3_1", "data/d2fdev_fig3_1", "data/d2rdev_fig3_1")
PV_ACL_PRIORITY = 30000               # stand/mininet/attacks.PV_ACL_PRIORITY: the shadow rule of acl_bypass
# development part: data set -> (study of the frozen models, validation data set)
DEV_PART = (("d2dev", "fresh", "data/d2dev_fig3_1"), ("d2fdevu", "flash", "data/d2fdevu_fig3_1"),
            ("d2rdevu", "random", "data/d2rdevu_fig3_1"))


class PlanMismatch(C.InputMismatch):
    """The plan of run_start does not match the records attack_start / flash_start of the run (addendum, section 1)."""


# ----------------------------------------------------------------------------------------------------- plan and onsets
def plan_records(run_dir) -> Tuple[float, List[dict]]:
    """(t0, the records attack_start / flash_start of a run in time order, each with its plan line i, class, kind
    'Class:kind', event, id, t_record, offset and t_plan = run_start.t + plan[i][1]). PlanMismatch when the run has not
    one run_start, the plan or kinds are missing, the numbers of plan lines and records differ, or a kind (class) of the
    plan differs from the record's params.kind (class)."""
    ev = C.scenario_events(run_dir)                 # sorted by t (stable), sha256 recorded
    name = Path(run_dir).name
    rs = [e for e in ev if e["event"] == "run_start"]
    if len(rs) != 1:
        raise PlanMismatch(f"{name}: {len(rs)} records run_start")
    rs = rs[0]
    plan, kinds = rs.get("plan"), rs.get("kinds")
    if isinstance(plan, str):
        plan = ast.literal_eval(plan)
    if not isinstance(plan, (list, tuple)) or not isinstance(kinds, (list, tuple)) or len(kinds) != len(plan):
        raise PlanMismatch(f"{name}: run_start without a plan and kinds of the same length")
    recs = [e for e in ev if e["event"] in ("attack_start", "flash_start")]
    if len(recs) != len(plan):
        raise PlanMismatch(f"{name}: {len(plan)} plan lines, {len(recs)} records attack_start / flash_start")
    t0 = float(rs["t"])
    out = []
    for i, (row, r) in enumerate(zip(plan, recs)):
        kind = (r.get("params") or {}).get("kind")
        cls = r.get("class") if r["event"] == "attack_start" else FLASH_CLASS
        if kinds[i] != kind:
            raise PlanMismatch(f"{name}: plan line {i}: kind {kinds[i]!r} of run_start, {kind!r} in the record {r['event']}")
        if row[0] != cls:
            raise PlanMismatch(f"{name}: plan line {i}: class {row[0]!r} of the plan, {cls!r} in the record {r['event']}")
        off = float(row[1])
        out.append(dict(i=i, cls=cls, kind=f"{cls}:{kind}", event=r["event"], id=r.get("id"), t_record=float(r["t"]),
                        offset=off, t_plan=t0 + off))
    return t0, out


def matched_episodes(run_dir) -> Tuple[float, List[dict], List[Tuple[dict, dict]]]:
    """plan_records of a run and every episode of its scenario log (d2p_common.episodes: attack_start with its
    attack_end) with its matched record attack_start: (t0, records, [(episode, record)]). PlanMismatch as plan_records and
    when an episode has no record attack_start of the same id and time."""
    t0, recs = plan_records(run_dir)
    by_id = {r["id"]: r for r in recs if r["event"] == "attack_start"}
    out = []
    for ep in C.episodes(run_dir)[1]:
        r = by_id.get(ep["id"])
        if r is None or r["t_record"] != ep["start"]:
            raise PlanMismatch(f"{Path(run_dir).name}: episode {ep['id']} has no matched record attack_start")
        out.append((ep, r))
    return t0, recs, out


def plan_structure(ds_dir) -> dict:
    """The matching of the plan (matched_episodes) on the scenario log of every run of a data set (meta run_dirs): the
    scenario logs only, no window and no prediction. Runs, records attack_start / flash_start (= plan lines), episodes
    of the three kinds by kind; the PlanMismatch of every run is collected (the self-check judges: a structural error
    stops the self-check, so before the tag, not the main count halfway)."""
    out = dict(runs=0, records=0, episodes_three={k: 0 for k in THREE}, errors=[])
    for rd in C.run_dirs(ds_dir):
        out["runs"] += 1
        try:
            _, recs, eps = matched_episodes(rd)
        except PlanMismatch as exc:
            out["errors"].append(str(exc))
            continue
        out["records"] += len(recs)
        for ep, _ in eps:
            if ep["kind"] in THREE:
                out["episodes_three"][ep["kind"]] += 1
    return out


@dataclass
class Onsets:
    """Episodes of the three kinds in the runs of a frame and their windows (rows of the frame, sorted by id)."""
    tab: pd.DataFrame                 # one row per episode: run, run_name, id, kind, start, end, t_plan, a, lag_s, ...
    te: np.ndarray                    # end of the last tick of every window
    gap: np.ndarray                   # gap windows
    gap_variant: np.ndarray           # variant index of the episode of every gap window, 0 elsewhere
    rec: List[np.ndarray]             # rows of every episode by [attack_start, attack_end)
    cor: List[np.ndarray]             # rows of every episode by [t_plan, attack_end)


def at_or_after(te: np.ndarray, t: float) -> np.ndarray:
    """Tick ends not earlier than t (t_plan): te >= t - 1 us (addendum, section 1; see the module docstring)."""
    return te >= t - TOL_S


def onsets(ref: pd.DataFrame, ds_dir) -> Onsets:
    """The plan of every run of the frame is matched (matched_episodes); for every episode of the three kinds: its
    t_plan, the windows by the recorded and by the corrected interval, the gap windows. Stops (InputMismatch) when a gap
    window carries an attack label (an overlap of episodes), when the window just before the first gap window (id - 1,
    same run) is labelled PolicyViolation (an episode that ended less than a tick before t_plan: in B its block and the
    relabelled gap would make one block, blocks_of), when the recorded windows of the episode are not labelled with its
    class and kind, when the windows from t_plan to the end are not consecutive, or when two episodes share gap windows."""
    te = C.window_end_time(ref, ds_dir)
    run, ids = ref["run"].to_numpy(), ref["id"].to_numpy()
    y, var = ref["y_true"].to_numpy(), ref["variant"].to_numpy()
    gap = np.zeros(len(ref), bool)
    gap_variant = np.zeros(len(ref), np.int64)
    rows, rec, cor = [], [], []
    for rid, rd in C.run_dir_map(ds_dir).items():
        sel = np.flatnonzero(run == rid)
        if not len(sel):
            continue
        _, _, eps = matched_episodes(rd)
        t = te[sel]
        for ep, r in eps:
            if ep["kind"] not in THREE:
                continue
            tp = r["t_plan"]
            w_rec = sel[(t >= ep["start"]) & (t < ep["end"])]
            w_cor = sel[at_or_after(t, tp) & (t < ep["end"])]
            w_gap = sel[at_or_after(t, tp) & (t < ep["start"])]
            vk = VARIANTS.index(ep["kind"])
            where = f"{Path(rd).name} episode {ep['id']} {ep['kind']}"
            if (y[w_gap] != NORMAL).any():
                raise C.InputMismatch(f"{where}: a gap window carries an attack label")
            if len(w_gap):
                before = P.previous_window(ref, w_gap[:1])[0]
                if before >= 0 and y[before] == PV:
                    raise C.InputMismatch(f"{where}: the window before its first gap window (id {int(ids[before])}) is "
                                          f"labelled PolicyViolation: in B the gap would join the block of the episode "
                                          f"before")
            if not ((y[w_rec] == PV).all() and (var[w_rec] == vk).all()):
                raise C.InputMismatch(f"{where}: its windows are not labelled with its class and kind")
            if len(w_cor) > 1 and (np.diff(ids[w_cor]) != 1).any():
                raise C.InputMismatch(f"{where}: the windows from t_plan to the end are not consecutive")
            if gap[w_gap].any():
                raise C.InputMismatch(f"{where}: gap windows shared with another episode")
            gap[w_gap] = True
            gap_variant[w_gap] = vk
            rows.append(dict(run=int(rid), run_name=Path(rd).name, id=ep["id"], kind=ep["kind"], start=ep["start"],
                             end=ep["end"], t_plan=tp, a=ep["a"], plan_offset=r["offset"], lag_s=ep["start"] - tp,
                             windows=int(len(w_rec)), gap_windows=int(len(w_gap)),
                             switch=(ep["params"] or {}).get("switch")))
            rec.append(w_rec)
            cor.append(w_cor)
    cols = ["run", "run_name", "id", "kind", "start", "end", "t_plan", "a", "plan_offset", "lag_s", "windows",
            "gap_windows", "switch"]
    return Onsets(pd.DataFrame(rows, columns=cols), te, gap, gap_variant, rec, cor)


# ----------------------------------------------------------------------------------------------------- labellings
@dataclass
class Labelling:
    name: str
    keep: Optional[np.ndarray]        # A: rows of the reference kept (the gap windows dropped); else None
    y: np.ndarray                     # labels of the rows of the labelling
    variant: np.ndarray
    block: np.ndarray
    nb: int
    run_of_block: np.ndarray          # column of the block's run in the sorted runs of the series
    outside: np.ndarray               # normal (in this labelling) and outside every flash crowd
    W: Optional[np.ndarray] = None    # (B, nb) block weights of the run draw
    ones: Optional[np.ndarray] = None

    def frame(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.name == "A" and self.keep is not None:
            return df.loc[self.keep].reset_index(drop=True)
        if self.name == "B":
            f = df.copy()
            f["y_true"], f["variant"] = self.y, self.variant
            return f
        return df


def labellings(ref: pd.DataFrame, ons: Onsets, in_crowd: np.ndarray, runs: np.ndarray) -> Dict[str, Labelling]:
    """The published labels, A and B on the windows of the reference frame (all frames of a series hold the same)."""
    y, var = ref["y_true"].to_numpy(), ref["variant"].to_numpy()
    out = {}
    for name in LABS:
        keep = None
        yl, vl = y, var
        if name == "A":
            keep = ~ons.gap
            yl, vl = y[keep], var[keep]
        elif name == "B":
            yl, vl = y.copy(), var.copy()
            yl[ons.gap], vl[ons.gap] = PV, ons.gap_variant[ons.gap]
        fr = pd.DataFrame({"id": ref["id"].to_numpy() if keep is None else ref["id"].to_numpy()[keep],
                           "run": ref["run"].to_numpy() if keep is None else ref["run"].to_numpy()[keep],
                           "y_true": yl})
        block, label = blocks_of(fr)
        first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
        rob = np.searchsorted(runs, fr["run"].to_numpy()[first])
        crowd = in_crowd if keep is None else in_crowd[keep]
        out[name] = Labelling(name, keep, yl, vl, block, int(len(label)), rob, (yl == NORMAL) & ~crowd)
    return out


def a_override(labs: Dict[str, Labelling], ons: Onsets, eps: np.ndarray) -> List[Tuple[int, int]]:
    """(block in A, block in B) of every episode of the three kinds (rows eps of the onset table): A takes the episode
    row (d2_eval: detected half / any, delay) of B, where the block starts at the first window from t_plan."""
    la, lb = labs["A"], labs["B"]
    pos_a = np.cumsum(la.keep) - 1
    out = []
    for e in eps:
        rec, cor = ons.rec[e], ons.cor[e]
        if not len(rec):
            continue
        ba, bb = np.unique(la.block[pos_a[rec]]), np.unique(lb.block[cor])
        if len(ba) != 1 or len(bb) != 1 or lb.y[cor[0]] != PV:
            raise C.InputMismatch(f"episode row {e}: not one block in A or B")
        out.append((int(ba[0]), int(bb[0])))
    return out


def table_stats(f: pd.DataFrame, lab: Labelling, thr: dict) -> dict:
    """block_stats of the openings plus the normal windows outside the flash crowds (all, above each threshold) per
    block."""
    st = block_stats(f, lab.block, lab.nb, {lv: thr[lv] for lv in C.LEVELS})
    score = 1.0 - f["p_0"].to_numpy()
    o = np.zeros((lab.nb, 1 + len(C.LEVELS)))
    np.add.at(o, (lab.block, 0), lab.outside.astype(float))
    for i, lv in enumerate(C.LEVELS):
        np.add.at(o, (lab.block, 1 + i), (lab.outside & (score > thr[lv])).astype(float))
    st["outside"] = o
    return st


def table_measures(st: dict, w: np.ndarray) -> Dict[str, np.ndarray]:
    m = measures_from(st, w)
    res = {k: m[k] for k in C.E.MEASURES}
    o = w @ st["outside"]
    with np.errstate(invalid="ignore", divide="ignore"):
        for i, name in enumerate(EXTRA):
            res[name] = np.where(o[:, 0] > 0, o[:, 1 + i] / np.maximum(o[:, 0], 1e-12), np.nan)
    return res


def aggregate(points: List[dict], reps: List[dict], sd: np.ndarray, measures: Sequence[str]) -> dict:
    """As the tables of the openings: the mean over the seeds of the point values; the replicate of a measure is the
    mean over the drawn seeds; two-sided 95 % percentile interval."""
    out = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for m in measures:
            R = np.stack([r[m] for r in reps], axis=1)
            v = np.take_along_axis(R, sd, axis=1).mean(axis=1)
            pv = np.array([p[m][0] for p in points], float)
            out[m] = dict(value=None if not np.isfinite(pv).any() else float(np.nanmean(pv)),
                          lo=None if not np.isfinite(v).any() else float(np.nanpercentile(v, 2.5)),
                          hi=None if not np.isfinite(v).any() else float(np.nanpercentile(v, 97.5)), seeds=len(points))
    return out


# ----------------------------------------------------------------------------------------------------- bootstrap helpers
def boot_ratio(num: np.ndarray, den: np.ndarray, gen: np.random.Generator, n_boot: int) -> dict:
    """Share pooled over the runs with a denominator of every seed (false alarms of the seed): per seed sum(num) /
    sum(den), the mean over the seeds with a share; two-level bootstrap (runs with replacement as multiplicities, then
    the seeds), one d2_eval.draws."""
    num, den = np.atleast_2d(np.asarray(num, float)), np.atleast_2d(np.asarray(den, float))
    S, R = num.shape
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        pts = np.where(den.sum(axis=1) > 0, num.sum(axis=1) / den.sum(axis=1), np.nan)
        rr, (sd,) = C.E.draws(gen, R, n_boot, (S,))
        w = C.run_weights(rr, R)
        dw = w @ den.T
        per_seed = np.where(dw > 0, (w @ num.T) / np.where(dw > 0, dw, 1.0), np.nan)
        r = np.nanmean(np.take_along_axis(per_seed, sd, axis=1), axis=1)
        val = None if not np.isfinite(pts).any() else float(np.nanmean(pts))
    return dict(value=val, **P.pct(r), runs=int(R), seeds=[None if not np.isfinite(x) else float(x) for x in pts],
                in_gap=float(num.sum(axis=1).mean()), false_alarms=float(den.sum(axis=1).mean()))


def per_run(mask: np.ndarray, run: np.ndarray, runs: np.ndarray) -> np.ndarray:
    size = int(runs.max()) + 1
    return np.bincount(run[mask], minlength=size)[runs].astype(float)


# ----------------------------------------------------------------------------------------------------- series
def table_groups(study: str) -> List[str]:
    """Groups of the descriptive table of the opening, in its order (scripts/d2_eval.py, d2u_eval.py: MODEL_GROUPS +
    BASES present; d2f_eval.py: NEW + MODEL_GROUPS + BASES; d2r_eval.py: NEW + ensembles + OLD_F + MODEL_GROUPS + BASES,
    the rule rule_s_val left out)."""
    if study == "random":
        order = C.RANDOM_GROUPS + list(C.ENSEMBLES) + C.FLASH_GROUPS + C.MAIN_GROUPS + C.BASES
    elif study == "flash":
        order = C.FLASH_GROUPS + C.MAIN_GROUPS + C.BASES
    else:
        order = C.MAIN_GROUPS + C.BASES
    ent = C.entries(study)
    return [g for g in order if g in C.BASES or g in C.ENSEMBLES or g in ent]


class Series:
    """One series: the saved fresh predictions (main mode, --selfcheck: loaded group by group, then freed) or the dev
    stand-in of d2p_episodes.Source (validation predictions on the development set of the study, aligned to the windows
    common to its groups; only the groups validated on that set and the rules computable there)."""

    def __init__(self, study: str, dev: bool = False):
        self.study, self.dev = study, dev
        self.src = P.Source(study, dev)
        self.ds_dir = self.src.ds_dir
        self._aligned = None

    def verify(self) -> None:
        self.src.verify()

    def groups(self) -> List[str]:
        g = table_groups(self.study)
        if self.dev:
            ds = P.DEV_SOURCE[self.study][1]
            g = [x for x in g if x not in P.DEV_EXCLUDE and x != "binding"
                 and (x in C.BASES or C.VAL_DATASET.get(x) == ds)]
        return g

    def _dev_group(self, g: str) -> Tuple[List[pd.DataFrame], List[dict]]:
        if g in C.BASES or g in C.RULES_R or g in C.ENSEMBLES:
            return self.src.group(g)
        vals = [with_variant(v, self.ds_dir) for v in C.load_val(self.src.model_study, g)]
        return C.sorted_frames([P.as_frame(v) for v in vals]), C.thresholds(self.src.model_study, g)

    def load(self, g: str) -> Tuple[List[pd.DataFrame], List[dict]]:
        if self.dev:
            if self._aligned is None:
                self._aligned = P.align({x: self._dev_group(x) for x in self.groups()}, True)
            return self._aligned[g]
        if g in C.ENSEMBLES:
            src = C.ENSEMBLES[g]
            e, t = C.ensemble(self.study, g, dfs=C.load_preds(self.study, src), vals=C.load_val(self.study, src))
            return [e], [t]
        return C.load_group(self.study, g)

    def crowds(self, ref: pd.DataFrame) -> np.ndarray:
        """Windows whose last tick lies in a flash crowd of any shape (d2r_common.flash_masks)."""
        return C.flash_masks(ref, self.study, C.ALL_SHAPES, ds_dir=self.ds_dir)["all"]


@lru_cache(maxsize=4)
def _ds_index(ds_dir: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    z = np.load(Path(ds_dir) / "ticks.npz")
    return z["run_id"], z["tick"], z["variant"]


def with_variant(v: pd.DataFrame, ds_dir) -> pd.DataFrame:
    """A validation frame with the column variant (development data). The validation files of hgb_twin of the D2 series
    have none: it is taken from the data set at the window id (the index of its last tick), after checking that run and
    tick there are those of the frame."""
    if "variant" in v.columns:
        return v
    run_id, tick, variant = _ds_index(str(C.absp(ds_dir)))
    ids = v["id"].to_numpy()
    if (ids.max() >= len(run_id) or not np.array_equal(run_id[ids], v["run"].to_numpy())
            or not np.array_equal(tick[ids], v["tick"].to_numpy())):
        raise C.InputMismatch(f"validation frame without variant: its ids are not ticks of {ds_dir}")
    out = v.copy()
    out["variant"] = variant[ids].astype(np.int64)
    return out


def slim(df: pd.DataFrame) -> pd.DataFrame:
    return df[["id", "run", "tick", "y_true", "variant"]].copy()


def check_ids(df: pd.DataFrame, ref_ids: np.ndarray, what: str) -> None:
    if not np.array_equal(df["id"].to_numpy(), ref_ids):
        raise C.InputMismatch(f"{what}: other windows than the reference group")


def free() -> None:
    C._val_csv.cache_clear()
    gc.collect()


def published_kind(pub: dict, g: str, lv, k: str) -> Optional[dict]:
    """per_kind of the summary of the opening for a group, level and kind (tags '1' / '0.1' of the first three
    openings, '0.01' / '0.001' / 'matched' of the fourth)."""
    pk = pub.get("per_kind", {}).get(g)
    if pk is None:
        return None
    key = str(lv) if str(lv) in pk else {"0.01": "1", "0.001": "0.1"}.get(str(lv))
    r = pk.get(key, {}).get(k)
    return None if r is None else {x: r.get(x) for x in ("value", "lo", "hi", "runs")}


def three_kinds_present(tab: pd.DataFrame) -> List[str]:
    have = set(tab.loc[tab["windows"] > 0, "kind"])
    return [k for k in VARIANTS if k in have]


def p9_windows(ref: pd.DataFrame, ons: Onsets) -> dict:
    """Item 2 (the table of [П] 9 for the three kinds), the same for series_block and the self-check: the episode rows of
    the onset table with windows (eps), the kinds present, and per version (recorded: from attack_start; corrected:
    from t_plan) the windows of every episode (pos) and the window just before its first one (prev), with the rows of
    every kind (sel_kind)."""
    tab = ons.tab
    eps = np.flatnonzero(tab["windows"].to_numpy() > 0) if len(tab) else np.zeros(0, int)
    pos = {"recorded": ons.rec, "corrected": ons.cor}
    prev = {}
    for v in VERSIONS:
        first = np.array([p[0] if len(p) else -1 for p in pos[v]], dtype=np.int64)
        prev[v] = P.previous_window(ref, first)
    kinds = three_kinds_present(tab)
    return dict(eps=eps, kinds=kinds, pos=pos, prev=prev, sel_kind={k: eps[tab["kind"].to_numpy()[eps] == k] for k in kinds})


def p9_summary(alarms: List[dict], e_k: np.ndarray, tab: pd.DataFrame, gen: np.random.Generator, n_boot: int) -> dict:
    """d2p_09_delay.summarize of the episode rows e_k of the onset table (runs with episodes of the kind)."""
    runs_k, run_pos = np.unique(tab["run"].to_numpy()[e_k], return_inverse=True)
    return D9.summarize(alarms, e_k, run_pos, len(runs_k), gen, n_boot)


P9_COUNTS = ("episodes", "runs", "seeds", "before_episodes")


def p9_compare(got: dict, want: Optional[dict]) -> List[str]:
    """Differences of the point values of one cell of item 2 (version recorded) from the published [П] 9 (posthoc/p09):
    the counts P9_COUNTS exactly, the five statistics d2p_09_delay.STATS within SC_TOL."""
    if want is None:
        return ["no cell in posthoc/p09"]
    bad = [f"{key} {got.get(key)} != {want.get(key)}" for key in P9_COUNTS if got.get(key) != want.get(key)]
    bad += [f"{st} {got[st]['value']} != {want[st]['value']}" for st in D9.STATS
            if not _same(got[st]["value"], want[st]["value"])]
    return bad


def p9_mismatches(s: dict) -> List[str]:
    """Item 2 of a computed series against posthoc/p09 (finding 5 of the review of 13.11): for every group with published
    values, every level and kind, the recorded version equals [П] 9 (p9_compare), and the kinds are those of [П] 9."""
    bad = []
    for g, d in s["p9"].items():
        pk = d.get("published_kinds")
        if pk is None:
            continue
        for lv, dk in d["levels"].items():
            want_kinds = pk.get(lv, [])
            if sorted(dk) != sorted(want_kinds):
                bad.append(f"{g} {lv}: kinds {sorted(dk)} != {sorted(want_kinds)} of posthoc/p09")
            for k, dv in dk.items():
                bad += [f"{g} {lv} {k}: {x}" for x in p9_compare(dv["recorded"], dv.get("published"))]
    return bad


def series_block(ser: Series, gen: np.random.Generator, n_boot: int, pub: Optional[dict] = None,
                 pub9: Optional[dict] = None) -> dict:
    """Items 1-4 of one series (module docstring; draw order (a)-(c)). pub: the summary of the opening (item 1, item 3);
    pub9: the series of posthoc/p09/summary.json (item 2: its values stand next to the recorded version of its groups)."""
    groups = ser.groups()
    frames0, _ = ser.load(groups[0])
    ref = slim(frames0[0])
    del frames0
    ref_ids = ref["id"].to_numpy()
    runs = np.unique(ref["run"].to_numpy())
    ons = onsets(ref, ser.ds_dir)
    tab = ons.tab
    kinds = three_kinds_present(tab)
    has_gap = bool(ons.gap.any())
    crowd = ser.crowds(ref)
    labs = labellings(ref, ons, crowd, runs)
    use = list(LABS) if has_gap else ["published"]
    # (a) the run draw of the table
    rr = gen.integers(0, len(runs), (n_boot, len(runs)))
    counts = C.run_weights(rr, len(runs))
    for name in use:
        lab = labs[name]
        lab.W = counts[:, lab.run_of_block]
        lab.ones = np.ones((1, lab.nb))
    run_ref = ref["run"].to_numpy()
    normal_p = ref["y_true"].to_numpy() == NORMAL
    w9 = p9_windows(ref, ons)
    eps = w9["eps"]
    out = dict(series=SERIES_NAME[ser.study], runs=int(len(runs)), windows=int(len(ref)), three_kinds=kinds,
               gap_windows=int(ons.gap.sum()), labellings=use if has_gap else ["published (= A = B: no gap windows)"],
               onsets=tab.to_dict(orient="records"), groups=groups, table={}, p9={}, kinds_B={}, fa_gap={})
    # (b) item 4: the gap windows by kind
    if has_gap:
        gk = {}
        den = per_run(normal_p, run_ref, runs)
        for k in kinds + ["all"]:
            m = ons.gap if k == "all" else ons.gap & (ons.gap_variant == VARIANTS.index(k))
            sel_k = tab["kind"].isin(THREE if k == "all" else [k]).to_numpy()
            r = C.boot_pooled(per_run(m, run_ref, runs)[None, :], den, gen, n_boot)
            gk[k] = dict(windows=int(m.sum()), episodes=int(sel_k.sum()), runs=int(tab.loc[sel_k, "run"].nunique()),
                         share_of_normal=dict(value=r["value"], lo=r["lo"], hi=r["hi"]), normal_windows=int(normal_p.sum()))
        out["gap"] = gk
        override = a_override(labs, ons, eps)
        pos, prev = w9["pos"], w9["prev"]
    # (c) per group
    for g in groups:
        frames, thrs = ser.load(g)
        S = len(frames)
        levels = D9.levels_of(thrs)
        pts = {n: [] for n in use}
        reps = {n: [] for n in use}
        alarms = {lv: {v: [] for v in VERSIONS} for lv in levels}
        kind_rows = {lv: {k: [] for k in kinds} for lv in levels if lv != ARGMAX}
        fa_num = {lv: [] for lv in levels}
        fa_den = {lv: [] for lv in levels}
        for s, (df, thr) in enumerate(zip(frames, thrs)):
            check_ids(df, ref_ids, f"{SERIES_NAME[ser.study]} {g} seed {s}")
            st = {}
            for name in ("published", "B", "A") if has_gap else ("published",):
                lab = labs[name]
                f = lab.frame(df)
                st[name] = table_stats(f, lab, thr)
                if name == "A":
                    for ba, bb in override:
                        st["A"]["ep"][ba] = st["B"]["ep"][bb]
                if name == "B":
                    fB = f
            for name in use:
                reps[name].append(table_measures(st[name], labs[name].W))
                pts[name].append(table_measures(st[name], labs[name].ones))
            del st
            if has_gap:
                for lv in levels:
                    hit = D9.hits(df, thr, lv)
                    for v in VERSIONS:
                        alarms[lv][v].append(P.episode_alarms(hit, pos[v], prev[v]))
                    fa = hit & normal_p
                    fa_num[lv].append(per_run(fa & ons.gap, run_ref, runs))
                    fa_den[lv].append(per_run(fa, run_ref, runs))
                    if lv != ARGMAX:
                        for k in kinds:
                            kind_rows[lv][k].append(C.E.run_matrix([fB], [thr], [k], lv, runs)[0])
                del fB
        del frames
        free()
        sd = gen.integers(0, S, (n_boot, S))
        tg = {}
        for name in use:
            tg[name] = aggregate(pts[name], reps[name], sd, TABLE_MEASURES)
        if pub is not None:
            for m in TABLE_MEASURES:
                if m in pub["table"].get(g, {}):
                    tg["published"][m]["published"] = {k: pub["table"][g][m][k] for k in ("value", "lo", "hi")}
        out["table"][g] = tg
        if has_gap:
            p9 = {}
            pg = None if pub9 is None else pub9.get("groups", {}).get(g)
            for lv in levels:
                p9[str(lv)] = {}
                for k in kinds:
                    p9[str(lv)][k] = {v: p9_summary(alarms[lv][v], w9["sel_kind"][k], tab, gen, n_boot) for v in VERSIONS}
                    if pg is not None:              # the published [П] 9 next to the recorded version (finding 5)
                        p9[str(lv)][k]["published"] = pg["levels"].get(str(lv), {}).get(k)
            out["p9"][g] = dict(seeds=S, levels=p9, published_kinds=None if pg is None else
                                {str(lv): [k for k in THREE if k in pg["levels"].get(str(lv), {})] for lv in levels})
            kb = {}
            for lv in [x for x in levels if x != ARGMAX]:
                kb[str(lv)] = {}
                for k in kinds:
                    M = np.stack(kind_rows[lv][k])
                    r = C.single_full(M, gen, n_boot)
                    r["seeds"] = [None if np.all(np.isnan(M[i])) else float(np.nanmean(M[i])) for i in range(S)]
                    if pub is not None:
                        r["published"] = published_kind(pub, g, lv, k)
                    kb[str(lv)][k] = r
            out["kinds_B"][g] = kb
            out["fa_gap"][g] = {str(lv): boot_ratio(np.stack(fa_num[lv]), np.stack(fa_den[lv]), gen, n_boot)
                                for lv in levels}
    if has_gap:
        for name in ("A", "B"):
            out[f"windows_{name}"] = int(len(labs[name].y))
    return out


# ----------------------------------------------------------------------------------------------------- development part
def dev_groups(study: str, ds: str) -> List[str]:
    if study == "random":
        return C.RANDOM_GROUPS + list(C.ENSEMBLES)
    if study == "flash":
        return list(C.FLASH_GROUPS)
    return [g for g in C.MAIN_GROUPS if g not in P.DEV_EXCLUDE and C.VAL_DATASET.get(g) == ds]


def dev_frames(study: str, g: str, ds: str) -> Tuple[List[pd.DataFrame], List[dict]]:
    """Validation frames (development data set ds) and frozen thresholds of a model group or an ensemble."""
    if g in C.ENSEMBLES:
        vals = C.load_val(study, C.ENSEMBLES[g])
        e, t = C.ensemble(study, g, dfs=[P.as_frame(with_variant(v, ds)) for v in vals], vals=vals)
        return [e], [t]
    vals = [with_variant(v, ds) for v in C.load_val(study, g)]
    return C.sorted_frames([P.as_frame(v) for v in vals]), C.thresholds(study, g)


def dev_part(gen: np.random.Generator, n_boot: int) -> dict:
    """The gap windows among the normal validation windows and the share of them above the frozen thresholds of every
    model (addendum, section 2, last paragraph). Thresholds not recomputed."""
    out = {}
    for name, study, ds in DEV_PART:
        C.verify_frozen(study)
        res = {}
        for g in dev_groups(study, ds):
            dfs, thrs = dev_frames(study, g, ds)
            ref = dfs[0]
            for k, df in enumerate(dfs[1:], 1):
                check_ids(df, ref["id"].to_numpy(), f"{name} {g} seed {k}")
            ons = onsets(slim(ref), C.absp(ds))
            run = ref["run"].to_numpy()
            runs = np.unique(run)
            normal = ref["y_true"].to_numpy() == NORMAL
            gden = per_run(ons.gap, run, runs)
            r = C.boot_pooled(gden[None, :], per_run(normal, run, runs), gen, n_boot)
            row = dict(seeds=len(dfs), runs=int(len(runs)), normal_windows=int(normal.sum()),
                       gap_windows=int(ons.gap.sum()),
                       gap_by_kind={k: int((ons.gap & (ons.gap_variant == VARIANTS.index(k))).sum()) for k in THREE},
                       episodes=int(len(ons.tab)), share_of_normal=dict(value=r["value"], lo=r["lo"], hi=r["hi"]),
                       above={})
            for lv in D9.levels_of(thrs):
                num = np.stack([per_run(D9.hits(df, t, lv) & ons.gap, run, runs) for df, t in zip(dfs, thrs)])
                b = C.boot_pooled(num, gden, gen, n_boot)
                row["above"][str(lv)] = dict(value=b["value"], lo=b["lo"], hi=b["hi"], runs=b["runs"],
                                             seeds=[None if gden.sum() == 0 else float(num[s].sum() / gden.sum())
                                                    for s in range(len(dfs))])
            res[g] = row
            del dfs
            free()
        out[name] = res
    return out


# ----------------------------------------------------------------------------------------------------- definition check
_HEAD = re.compile(rb'"timestamp":\s*([0-9.]+)')
N_INJECTED = 2                        # stand/mininet/attacks.pv_flow_cmds: two add-flow commands in both kinds
FIRST_STATUS = ("restored", "not_found", "inconsistent", "ambiguous")


def validation_runs() -> Dict[str, Tuple[Path, str]]:
    """{run name: (replay directory, development series)} of the validation runs of the three development
    configurations; the series (d2dev, d2fdev, d2rdev) is the first of DEV_SETS whose meta lists the run."""
    from dt_catgard.config import load_config
    names = []
    for cfg in VAL_CONFIGS:
        C.record_input(C.absp(cfg))
        for n in load_config(str(C.absp(cfg))).data.split.val_runs:
            if n not in names:
                names.append(n)
    dirs = {}
    for ds in DEV_SETS:
        for d in C.run_dirs(ds):
            dirs.setdefault(Path(d).name, (Path(d), Path(ds).name.replace("_fig3_1", "")))
    missing = [n for n in names if n not in dirs]
    if missing:
        raise C.InputMismatch(f"validation runs without a run directory in {DEV_SETS}: {missing}")
    return {n: dirs[n] for n in names}


def inventory(topology: str) -> dict:
    p = C.absp("runs/stand") / f"inventory_{topology}.json"
    C.record_input(p)
    return json.loads(p.read_text())


def injected(rows: list, ep: dict, inv: dict) -> List[Tuple[list, bool]]:
    """The rules of a policy-violation episode in a decoded flow table (stand/mininet/attacks.pv_flow_cmds): table 0,
    cookie 0, the priority of the episode (acl_bypass also PV_ACL_PRIORITY, its shadow rule) and the addresses of the
    attacker and the server as source and destination. Each with first: the rule of the first command (the change of
    the table), from the attacker to the server at the priority of the episode -- the bypass rule of acl_bypass (its
    shadow rule has PV_ACL_PRIORITY), the forward rule of rewrite_tunnel (its reverse rule goes from the server)."""
    p = ep["params"] or {}
    prio = int(p["priority"])
    prios = {prio} | ({PV_ACL_PRIORITY} if ep["kind"].endswith(":acl_bypass") else set())
    hosts = inv["hosts"]
    att, srv = hosts[ep["attackers"][0]]["ip"], hosts[p["server"]]["ip"]
    out = []
    for r in rows:
        m = r[0] or {}
        if int(r[9]) == 0 and int(r[2]) == 0 and int(r[1]) in prios and {m.get("ipv4_src"), m.get("ipv4_dst")} == {att, srv}:
            out.append((r, int(r[1]) == prio and m.get("ipv4_src") == att and m.get("ipv4_dst") == srv))
    return out


def scan_snapshots(path: Path, wins: List[Tuple[float, float, str]]) -> Tuple[Dict[str, List[tuple]], dict]:
    """Stream snapshots.jsonl.gz (zcat) to its end and keep, for every window (lo, hi, switch) by its index, the flow
    tables of the switch in the snapshots whose timestamp lies in [lo, hi]: (flows_t, upper end of the reply time, rows).
    The file is read to the end, so a timestamp out of order does not end the reading (their number is returned with the
    number of lines). InputMismatch when zcat exits with an error (a damaged file; checked first, since a damaged file
    also ends in a broken line), when a line has no timestamp in its head or a line of a window is no snapshot, or when
    the snapshots end before the end of the last window (polls of an episode would be missing)."""
    from dt_catgard.collector import ofbin
    last = max(w[1] for w in wins)
    res: Dict[str, List[tuple]] = {str(i): [] for i in range(len(wins))}
    lines = back = 0
    t_max = -np.inf
    problem = None
    proc = subprocess.Popen(["zcat", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=1 << 22)
    try:
        for line in proc.stdout:
            if not line.strip():
                continue
            lines += 1
            m = _HEAD.search(line[:400])
            if not m:
                problem = problem or f"line {lines} has no timestamp in its first 400 bytes"
                continue
            ts = float(m.group(1))
            back += ts < t_max
            t_max = max(t_max, ts)
            hit = [i for i, w in enumerate(wins) if w[0] <= ts <= w[1]]
            if not hit:
                continue
            try:
                snap = json.loads(line)["snapshot"]
            except (ValueError, KeyError, TypeError) as exc:
                problem = problem or f"line {lines} is no snapshot ({type(exc).__name__})"
                continue
            for i in hit:
                sw = next((x for x in snap["switches"] if x["name"] == wins[i][2]), None)
                if sw is None or sw.get("flows_t") is None:
                    continue
                if sw.get("flows_of") is not None:
                    rows = ofbin.decode_rows(ofbin.b64decode(sw["flows_of"]))[0] if sw["flows_of"] else []
                elif isinstance(sw.get("flows"), list):
                    rows = [[f.get("match"), f.get("priority"), f.get("cookie"), f.get("packet_count"),
                             f.get("byte_count"), f.get("duration_sec"), f.get("duration_nsec"), f.get("idle_timeout"),
                             f.get("hard_timeout"), f.get("table_id"), f.get("actions"), f.get("out_ports")]
                            for f in sw["flows"]]
                else:
                    continue
                t_req = float(sw["flows_t"])
                reply = sw.get("flows_reply_ms")
                hi_t = t_req + float(reply) / 1000.0 if reply is not None else float(snap.get("collected_at") or ts)
                res[str(i)].append((t_req, hi_t, rows))
        err = proc.stderr.read().decode(errors="replace").strip()
        rc = proc.wait()
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    if rc != 0:
        raise C.InputMismatch(f"{path}: zcat exited with {rc} ({err or 'no message'})")
    if problem is not None:
        raise C.InputMismatch(f"{path}: {problem}")
    if t_max < last:
        raise C.InputMismatch(f"{path}: the snapshots end at {t_max:.3f}, before the end {last:.3f} of the last window")
    return res, dict(lines=lines, out_of_order=int(back))


def install_bounds(polls: List[tuple], ep: dict, inv: dict) -> dict:
    """Per injected rule (priority and match): the install time bounds intersected over the polls that hold it, and
    whether it is the rule of the first command (injected)."""
    rules: Dict[str, dict] = {}
    for t_req, hi_t, rows in polls:
        for r, first in injected(rows, ep, inv):
            dur = float(r[5]) + float(r[6]) / 1e9
            key = f"{int(r[1])} {json.dumps(r[0], sort_keys=True)}"
            lo, hi = t_req - dur - OVS_MS, hi_t - dur + OVS_MS
            d = rules.setdefault(key, dict(priority=int(r[1]), first=first, lo=lo, hi=hi, polls=0, lo_last=lo, hi_last=hi))
            d["lo"], d["hi"], d["polls"] = max(d["lo"], lo), min(d["hi"], hi), d["polls"] + 1
            d["lo_last"], d["hi_last"] = lo, hi
    return rules


def judge_episode(rules: List[dict], tp: float) -> dict:
    """The definition check of one episode (addendum, section 1; clarification 1 of 13.11: the first injected rule, the
    change of the table) from the bounds of its rules (install_bounds). The first rule is judged on its own bounds,
    whatever the second one shows (finding 2 of the review of 13.11): restored (found, lo <= hi), not_found,
    inconsistent (lo > hi), ambiguous (more than one rule of the first command); within: restored and in
    [t_plan; t_plan + 0.05 s]. Recorded, not judged: all_rules_restored (both commands found, all bounds consistent),
    within_all (and every rule in the window), first_is_earliest (the lower bound of the first rule is the smallest of
    the consistent rules)."""
    firsts = [r for r in rules if r["first"]]
    if not firsts:
        status = "not_found"
    elif len(firsts) > 1:
        status = "ambiguous"
    elif firsts[0]["lo"] > firsts[0]["hi"]:
        status = "inconsistent"
    else:
        status = "restored"
    f = firsts[0] if status == "restored" else None
    inside = lambda r: tp <= r["lo"] and r["hi"] <= tp + DEF_WINDOW_S          # noqa: E731
    consistent = [r for r in rules if r["lo"] <= r["hi"]]
    all_rest = len(rules) == N_INJECTED and len(consistent) == len(rules)
    return dict(first=status, restored=f is not None, within=bool(f is not None and inside(f)),
                all_rules_restored=all_rest, within_all=bool(all_rest and all(inside(r) for r in rules)),
                first_is_earliest=bool(f is not None and all(f["lo"] <= r["lo"] for r in consistent)))


def summarize_definition(rows: List[dict]) -> dict:
    """The criterion (finding 2 of the review of 13.11): every episode whose first rule is restored has it in
    [t_plan; t_plan + 0.05 s], and there is at least one such episode (none restored stops the count). The episodes whose
    first rule is not restored (not found, inconsistent, ambiguous) are counted and listed apart, not judged; the same
    counts for d2dev alone and by development series."""
    def counts(rs):
        return dict(episodes=len(rs), restored=sum(r["restored"] for r in rs), within=sum(r["within"] for r in rs),
                    **{s: sum(r["first"] == s for r in rs) for s in FIRST_STATUS[1:]},
                    all_rules_restored=sum(r["all_rules_restored"] for r in rs),
                    within_all_rules=sum(r["within_all"] for r in rs))
    rest = [r for r in rows if r["restored"]]
    return dict(ok=bool(rest) and all(r["within"] for r in rest),
                criterion="first injected rule of the episode (the change of the table) in [t_plan; t_plan + 0.05 s] in "
                          "every episode where its install time is restored, and at least one such episode",
                window_s=DEF_WINDOW_S, **counts(rows),
                not_restored=[f"{r['run']}#{r['id']} ({r['first']})" for r in rows if not r["restored"]],
                first_is_earliest=sum(r["first_is_earliest"] for r in rest),
                d2dev_only=counts([r for r in rows if r["d2dev"]]),
                by_series={s: counts([r for r in rows if r["series"] == s]) for s in sorted({r["series"] for r in rows})},
                rows=rows)


def definition_check(only: Optional[Sequence[Tuple[str, int]]] = None) -> dict:
    """Addendum, section 1: the acl_bypass and rewrite_tunnel episodes of the validation runs, the install time of the
    first injected rule in [t_plan; t_plan + 0.05 s] where it is restored (judge_episode, summarize_definition). only:
    (run name, episode id) to check (tests)."""
    rows, scans = [], {}
    want = None if only is None else {(str(r), int(i)) for r, i in only}
    for name, (rd, series) in validation_runs().items():
        if want is not None and name not in {r for r, _ in want}:
            continue
        t0, _, matched = matched_episodes(rd)
        eps = [(e, r) for e, r in matched if e["kind"] in DEF_KINDS and (want is None or (name, e["id"]) in want)]
        if not eps:
            continue
        ev = C.scenario_events(rd)
        inv = inventory(next(e for e in ev if e["event"] == "run_start").get("topology", "fig3_1"))
        sd = C.stand_dir(rd)
        snaps = sd / "snapshots.jsonl.gz"
        C.record_input(snaps)
        wins = [(r["t_plan"] - SCAN_BEFORE_S - 0.5, e["start"] + SCAN_AFTER_S + 0.5, e["params"]["switch"])
                for e, r in eps]
        polls, scans[name] = scan_snapshots(snaps, wins)
        for i, (e, r) in enumerate(eps):
            tp = r["t_plan"]
            ps = [p for p in polls[str(i)] if tp - SCAN_BEFORE_S <= p[0] <= e["start"] + SCAN_AFTER_S]
            rules = sorted(install_bounds(ps, e, inv).values(), key=lambda x: (not x["first"], x["lo"], x["hi"]))
            rows.append(dict(run=name, series=series, id=e["id"], kind=e["kind"], switch=e["params"]["switch"],
                             t_plan_rel=tp - t0, lag_s=e["start"] - tp, polls=len(ps), rules=len(rules),
                             d2dev=name in D2DEV_VAL, **judge_episode(rules, tp),
                             bounds=[dict(first=x["first"], priority=x["priority"], lo_s=x["lo"] - tp, hi_s=x["hi"] - tp,
                                          consistent=bool(x["lo"] <= x["hi"]), polls=x["polls"]) for x in rules]))
    out = summarize_definition(rows)
    out["scans"] = scans
    return out


# ----------------------------------------------------------------------------------------------------- selfcheck
def _point(fn, *args):
    """Point value of a d2p_common / d2p_09_delay bootstrap function (one throwaway replicate)."""
    return fn(*args, np.random.default_rng(0), 1)


def published_p09() -> dict:
    """posthoc/p09/summary.json, the published [П] 9 (its sha256 recorded as an input)."""
    p = C.POSTHOC / "p09" / "summary.json"
    C.record_input(p)
    return json.loads(C.absp(p).read_text())


def selfcheck() -> dict:
    """Per series: (1) the matching of the plan on the scenario logs of every run (plan_structure; scenario logs only, a
    structural error fails the self-check, so before the tag); (2) the published numbers: the descriptive table, the
    per_kind of the three kinds, posthoc/p09 by the path of [П] 9; (3) the stops of onsets on the windows of the series
    (only the outcome is kept, no count of gap windows); (4) where [П] 9 has groups and the series the three kinds, the
    recorded version of item 2 by the path of the count (p9_windows, p9_summary, p9_compare) against posthoc/p09. Then,
    only when all of these agree, the check of the definition. Nothing new is computed on the fresh series."""
    chk = C.Check("[П] 20: сопоставление плана на журналах сценария, опубликованные числа (таблицы вскрытий, per_kind "
                  "трёх видов, [П] 9 и версия «по записи» п. 2 путём счёта), остановки разметки трёх видов, затем "
                  "проверка определения")
    p09 = published_p09()
    structure = {}
    for st in SERIES:
        ser = Series(st)
        ser.verify()
        ps = plan_structure(ser.ds_dir)
        structure[SERIES_NAME[st]] = ps
        e3 = ps["episodes_three"]
        chk.equal(f"{st}: plan of run_start matched in every run, scenario logs only ({ps['runs']} runs, {ps['records']} "
                  f"records attack_start / flash_start; episodes acl_bypass {e3[THREE[0]]}, rewrite_tunnel "
                  f"{e3[THREE[1]]}, acl_tamper {e3[THREE[2]]})", ps["errors"], [])
        pub = C.published(st)
        groups = ser.groups()
        chk.equal(f"{st}: groups of the table", groups, list(pub["table"]))
        p9_groups = D9.groups_of(st) if st in p09 else []
        frames0, _ = ser.load(groups[0])
        ref = slim(frames0[0])
        del frames0
        ref_ids = ref["id"].to_numpy()
        runs = np.unique(ref["run"].to_numpy())
        idx, tab = P.episode_table(ref, ser.ds_dir)
        chk.equal(f"{st}: windows of the episodes == attack windows",
                  bool(np.array_equal(idx >= 0, ref["y_true"].to_numpy() != NORMAL)), True)
        kinds3 = [k for k in THREE if k in set(tab.loc[tab["windows"] > 0, "kind"])]
        pos = P.episode_positions(idx, len(tab))
        first_pos = np.array([p[0] if len(p) else -1 for p in pos], dtype=np.int64)
        prev = P.previous_window(ref, first_pos)
        has = tab["windows"].to_numpy() > 0
        sel = {k: np.flatnonzero(has & (tab["kind"] == k).to_numpy()) for k in P.kinds_present(ref)}
        sel["all"] = np.flatnonzero(has)
        if st in p09:
            chk.equal(f"{st}: [П] 9 episodes per kind", {k: int(len(v)) for k, v in sel.items()}, p09[st]["episodes"])
        try:                                  # (3) the stops of the count on the windows; the outcome only
            ons, err = onsets(ref, ser.ds_dir), None
        except C.InputMismatch as exc:
            ons, err = None, f"{type(exc).__name__}: {exc}"
        chk.equal(f"{st}: episodes of the three kinds and their windows, no stop of onsets", err, None)
        w9 = p9_windows(ref, ons) if ons is not None and st in p09 else None
        if w9 is not None:
            chk.equal(f"{st}: kinds of the three with windows == those of [П] 9", w9["kinds"],
                      [k for k in VARIANTS if k in THREE and k in p09[st]["episodes"]])
        block, label = blocks_of(ref)
        nb = len(label)
        ones = np.ones((1, nb))
        for g in groups + [x for x in p9_groups if x not in groups]:
            frames, thrs = ser.load(g)
            for s, df in enumerate(frames):
                check_ids(df, ref_ids, f"{st} {g} seed {s}")
            if g in groups:
                pts = [measures_from(block_stats(df, block, nb, {lv: t[lv] for lv in C.LEVELS}), ones)
                       for df, t in zip(frames, thrs)]
                for m in C.E.MEASURES:
                    v = np.array([p[m][0] for p in pts], float)
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", RuntimeWarning)
                        got = float(np.nanmean(v)) if np.isfinite(v).any() else None
                    chk.close(f"{st} table {g} {m}", got, pub["table"][g][m]["value"], SC_TOL)
                for k in kinds3:
                    for lv, tag in ((0.01, "1"), (0.001, "0.1")):
                        M = C.E.run_matrix(frames, thrs, [k], lv, runs)
                        r = _point(C.single_full, M)
                        chk.close(f"{st} per_kind {g} {tag} {k}", r["value"], pub["per_kind"][g][tag][k]["value"], SC_TOL)
                        chk.equal(f"{st} per_kind {g} {tag} {k} runs", r["runs"], pub["per_kind"][g][tag][k]["runs"])
            if g in p9_groups:
                pg = p09[st]["groups"][g]["levels"]
                for lv in D9.levels_of(thrs):
                    per_seed = [P.episode_alarms(D9.hits(df, t, lv), pos, prev) for df, t in zip(frames, thrs)]
                    for k, e_k in sel.items():
                        runs_k, run_pos = np.unique(tab["run"].to_numpy()[e_k], return_inverse=True)
                        r = _point(D9.summarize, per_seed, e_k, run_pos, len(runs_k))
                        want = pg[str(lv)][k]
                        for key in ("episodes", "before_episodes", "seeds"):
                            chk.equal(f"{st} p09 {g} {lv} {k} {key}", r[key], want[key])
                        for stat in D9.STATS:
                            chk.close(f"{st} p09 {g} {lv} {k} {stat}", r[stat]["value"], want[stat]["value"], SC_TOL)
                if w9 is not None and w9["kinds"]:          # (4) item 2, recorded, by the path of the count
                    for lv in D9.levels_of(thrs):
                        per_seed = [P.episode_alarms(D9.hits(df, t, lv), w9["pos"]["recorded"], w9["prev"]["recorded"])
                                    for df, t in zip(frames, thrs)]
                        for k in w9["kinds"]:
                            r = _point(p9_summary, per_seed, w9["sel_kind"][k], ons.tab)
                            want = p09[st]["groups"][g]["levels"].get(str(lv), {}).get(k)
                            chk.equal(f"{st} item 2 recorded {g} {lv} {k} == posthoc/p09 (counts and five statistics)",
                                      p9_compare(r, want), [])
            del frames
            free()
    res = chk.result()
    res["structure"] = structure
    if chk.failed:
        res["definition"] = dict(ok=None, skipped="plan structure or published numbers not reproduced (addendum, "
                                                  "section 4: first step)")
        return res
    d = definition_check()
    for r in d["rows"]:
        if r["restored"]:
            chk.equal(f"definition {r['run']}#{r['id']} {r['kind']}: first rule installed in [t_plan; t_plan + 0.05 s]",
                      r["within"], True)
    nr = d["not_restored"]
    chk.equal(f"definition: at least one episode whose first rule is restored ({d['restored']} of {d['episodes']}; "
              f"not restored: {d['not_found']} not found, {d['inconsistent']} inconsistent, {d['ambiguous']} ambiguous"
              f"{': ' + ', '.join(nr) if nr else ''})", d["restored"] > 0, True)
    res = chk.result()
    res["structure"] = structure
    res["definition"] = d
    return res


# ----------------------------------------------------------------------------------------------------- compute, report
def compute(mode: str, n_boot: int, only: Optional[Sequence[str]] = None) -> dict:
    gen = C.rng(ITEM)
    dev = mode == "dev"
    out = dict(addendum=ADDENDUM, series={})
    p09 = None if dev else published_p09()
    for st in SERIES:
        if only and st not in only:
            continue
        ser = Series(st, dev)
        ser.verify()
        pub = None if dev else C.published(st)
        out["series"][st] = series_block(ser, gen, n_boot, pub, None if p09 is None else p09.get(st))
        if pub is not None:                 # the published labels reproduce the published table (stop otherwise)
            bad = [(g, m) for g, d in out["series"][st]["table"].items() for m in C.E.MEASURES
                   if not _same(d["published"][m]["value"], pub["table"][g][m]["value"])]
            if bad:
                raise C.InputMismatch(f"{st}: published table not reproduced: {bad[:10]}")
            bad9 = p9_mismatches(out["series"][st])     # the recorded version of item 2 reproduces [П] 9 (finding 5)
            if bad9:
                raise C.InputMismatch(f"{st}: [П] 9 (posthoc/p09) not reproduced by the recorded version: {bad9[:10]}")
        free()
    if not only:
        out["dev_part"] = dev_part(gen, n_boot)
    return out


def _same(a, b) -> bool:
    return (a is None and b is None) or (a is not None and b is not None and abs(float(a) - float(b)) <= SC_TOL)


def report(o: dict, mode: str) -> str:
    pp = lambda x: "—" if x is None else f"{100 * x:.1f}"                     # noqa: E731
    p2 = lambda x: "—" if x is None else f"{100 * x:.2f}"                     # noqa: E731
    ss = lambda x: "—" if x is None else f"{x:.2f}"                           # noqa: E731
    iv = lambda d, f=pp: "—" if d is None or d.get("value") is None else f"{f(d['value'])} [{f(d.get('lo'))}; {f(d.get('hi'))}]"  # noqa: E731
    L = [f"# [П] 20. Начало эпизодов трёх видов нарушения политики ({mode})", "",
         "Пометка: post hoc (дополнение 1 к плану, `docs/article_d2/protocol_posthoc_add1.md`). Разметка: опубликованная, "
         "A (окна зазора не входят ни в норму, ни в атаку; основной вариант), B (окна зазора относятся к эпизоду). "
         "Задержка, первое окно и окно перед эпизодом трёх видов в A и B считаются от t_plan. 95 % интервалы бутстрепа; у "
         "опубликованной разметки — интервалы сводки вскрытия.", ""]
    for st, s in o["series"].items():
        L += [f"## `{s['series']}`", "", f"Прогонов {s['runs']}, окон {s['windows']}; эпизодов трёх видов: "
              f"{len(s['onsets'])}; окон зазора {s['gap_windows']}; разметки: {', '.join(s['labellings'])}.", ""]
        if s["onsets"]:
            lag = np.array([r["lag_s"] for r in s["onsets"]])
            L += [f"Отставание attack_start от t_plan: от {lag.min():.3f} до {lag.max():.3f} с (медиана {np.median(lag):.3f}).", ""]
        L += ["### 1. Описательная таблица", "",
              "| Модель | Разметка | macro-F1 | TPR 1 % | FPR 1 % | FPR 1 % вне толп | TPR 0,1 % | FPR 0,1 % | "
              "FPR 0,1 % вне толп | тревог в час | задержка, медиана, с | p95, с |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for g, d in s["table"].items():
            for lab, t in d.items():
                def cell(m, f=pp):
                    x = t[m].get("published", t[m]) if lab == "published" else t[m]
                    return iv(x, f)
                f1 = "—" if g in C.BASES else cell("macro_f1")          # as the tables of the openings
                L.append(f"| {g} | {lab} | {f1} | {cell('tpr_at_fpr1')} | {cell('fpr_at_fpr1', p2)} | "
                         f"{iv(t['fpr_outside_at_fpr1'], p2)} | {cell('tpr_at_fpr0.1')} | {cell('fpr_at_fpr0.1', p2)} | "
                         f"{iv(t['fpr_outside_at_fpr0.1'], p2)} | {cell('alarms_per_hour', ss)} | "
                         f"{cell('delay_median_s', ss)} | {cell('delay_p95_s', ss)} |")
        L.append("")
        if not s["three_kinds"]:
            L += ["Эпизодов трёх видов нет: пп. 2–4 пусты, A и B совпадают с опубликованной разметкой.", ""]
            continue
        L += ["### 2. Таблица [П] 9 для трёх видов", "",
              "Версии: «опубликовано» — сводка [П] 9 (`posthoc/p09`, с её интервалами; точечные значения версии от "
              "attack_start с ней совпадают, это проверяется); «по записи» — от attack_start, у групп без [П] 9; "
              "«от t_plan» — исправленная.", "",
              "| Модель | Уровень | Вид | Эпизодов | Версия | Найдено, % | Медиана, с | p95, с | На первом окне, % | "
              "Тревога до эпизода, % |", "|---|---|---|---|---|---|---|---|---|---|"]
        vname = {"published": "опубликовано", "recorded": "по записи", "corrected": "от t_plan"}
        for g, d in s["p9"].items():
            for lv, dk in d["levels"].items():
                for k, dv in dk.items():
                    for v in ("published" if dv.get("published") is not None else "recorded", "corrected"):
                        r = dv[v]
                        L.append(f"| {g} | {lv} | {k.split(':')[1]} | {r['episodes']} | {vname[v]} | {iv(r['found'])} | "
                                 f"{iv(r['delay_median_s'], ss)} | {ss(r['delay_p95_s']['value'])} | {pp(r['first']['value'])} | "
                                 f"{pp(r['before']['value'])} |")
        L += ["", "### 3. Доли окон трёх видов (опубликованная разметка и B)", "",
              "| Модель | Уровень | Вид | Опубликовано | B |", "|---|---|---|---|---|"]
        for g, d in s["kinds_B"].items():
            for lv, dk in d.items():
                for k, r in dk.items():
                    L.append(f"| {g} | {lv} | {k.split(':')[1]} | {iv(r.get('published'))} | {iv(r)} |")
        L += ["", "### 4. Окна зазора", "", "| Вид | Окон | Эпизодов | Прогонов | Доля среди нормальных окон, % |",
              "|---|---|---|---|---|"]
        for k, r in s["gap"].items():
            L.append(f"| {k} | {r['windows']} | {r['episodes']} | {r['runs']} | {iv(r['share_of_normal'], p2)} |")
        L += ["", "| Модель | Уровень | Ложных тревог (среднее по seed) | Из них на окнах зазора | Доля, % |", "|---|---|---|---|---|"]
        for g, d in s["fa_gap"].items():
            for lv, r in d.items():
                L.append(f"| {g} | {lv} | {r['false_alarms']:.1f} | {r['in_gap']:.1f} | {iv(r)} |")
        L.append("")
    if "dev_part" in o:
        L += ["## Данные разработки (описательно): окна зазора среди нормальных окон валидации", "",
              "| Набор | Модель | Нормальных окон | Окон зазора | Доля, % | Уровень | Выше порога, % |", "|---|---|---|---|---|---|---|"]
        for name, d in o["dev_part"].items():
            for g, r in d.items():
                for lv, a in r["above"].items():
                    L.append(f"| {name} | {g} | {r['normal_windows']} | {r['gap_windows']} | {iv(r['share_of_normal'], p2)} | "
                             f"{lv} | {iv(a)} |")
        L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--out-dir", default=None, help="--selfcheck or --dev only: write there instead of "
                                                    "results/article_d2/posthoc/p20")
    ap.add_argument("--only", nargs="*", default=None, choices=SERIES, help="--dev only: these series, no dev part")
    a = ap.parse_args()
    if a.only and not a.dev:
        raise SystemExit("--only only with --dev")
    if not a.selfcheck and not a.dev:
        out = C.POSTHOC / C.item_tag(ITEM) / "summary.json"
        if a.out_dir is not None:           # one count, one place (plan, section 6): its guard looks only there
            raise SystemExit(f"main mode: --out-dir only with --selfcheck or --dev; the summary goes to {C.rel(out)}")
        if a.boot != C.N_BOOT:
            raise SystemExit(f"main mode: {C.N_BOOT} bootstrap replicates (plan, section 2), not {a.boot}")
        if C.code_tag_at_head(allowed=TAGS) != TAG:
            raise SystemExit(f"main mode: only at the tag {TAG} (tags on HEAD: {C.tags_at_head() or 'none'}); "
                             f"--selfcheck before the tag or --dev on development data")
        if out.exists():
            raise SystemExit(f"main mode: {C.rel(out)} exists; the count runs once after the tag (plan, section 6)")

    return P.main_flow(ITEM, a, selfcheck, lambda mode, n_boot: compute(mode, n_boot, a.only), report, allowed=TAGS)


if __name__ == "__main__":
    sys.exit(main())
