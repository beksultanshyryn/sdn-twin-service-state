"""Evaluation of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, section 7), run
once by scripts/d2x_open.sh after the models were applied to d2xfresh (scripts/d2x_apply.py --target fresh); the rules
on channel S are computed here from the fresh data sets. Every input is checked against the freeze manifest first
(--check-only: only that).

Definitions (section 7). A window is 20 ticks (2 s); its score 1 - p_0; the windows of an episode or a legitimate load
are those whose last tick lies in its interval. Clean normal windows: normal windows none of whose 20 ticks lies in an
attack episode or a load, ending at least 5 s after the end of every episode and load (d2x_common.Windows.clean_normal).
Measure of a run: the share of the windows of a group in the run above the threshold; models: the mean over the seeds;
ensembles and rules: one value. Thresholds "by validation": section 6 (results/article_d2/o1/{model,rule}_thresholds.json;
new models: the 8 validation runs of d2xdev for AP, AE, NG and the 14 earlier ones for B; frozen models: their own; rules:
d2xdev for AP, AE, NG and the frozen d2rdevu values for B). Thresholds "at equal actual FPR 1 %" (level eq1): for every
model and seed the 0.99 quantile of its scores on the clean normal windows of the fresh series of its branch; for the
rule set R the smallest common quantile q of its three scores with at most 1 % of those windows alarmed
(d2x_common.common_q); computed once, never in the replicates; only the clean normal windows set them.
Bootstrap: 10 000 replicates, numpy default_rng(0); models two-level (runs with replacement, then the seeds of each
model), ensembles and rules over the runs (d2x_common.single / compare, the draws of d2_eval). Two-sided 95 %
percentile intervals; one-sided p = (1 + replicates against the hypothesis) / (1 + 10 000). A replicate or percentile
within TIE (1e-12) of a bar counts as lying on it, that is against the hypothesis: values equal in exact arithmetic
can differ by rounding. Holm within W1-W5 each.

Confirmatory, in this order (W1 draws nothing):
  W1  AP: share of the episodes of sht_slowloris, sht_slowbody, sht_slowread with harm by criterion G1 of the pilot
      (stand/scripts/d2pilot_eval.episode_harm); exact one-sided binomial test of h > 0.5, Clopper-Pearson 95 %; Holm on 3.
  W2  AP and B: rule No. 2 on sht_slowloris and sht_slowbody, No. 8 on sht_slowread, threshold of FPR 1 % by
      validation; T > 0.80, bootstrap over the runs; Holm on 6 (draws: AP then B, the kinds in this order).
  W3  AP: DT-CATGARD with S minus without S (new models), validation FPR 1 %; delta > 0, two-level; Holm on 3.
  W4  AP: DT-CATGARD with S minus R on the HTTP-flood windows, eq1; confirmed when the 5th percentile of delta* > -10 p.p.
  W5  AP: the same on group (a) crowds of the three forms together, delta < 0, and group (b) slow clients, delta < +10
      p.p. (deviation 3, docs/article_d2/o1_clarifications.md: decided by the author on 16.11.2026 before training,
      freeze and opening; declared delta < 0), eq1; Holm on 2, confirmed when both. From the same replicates, no draw
      of their own: the declared form ("as declared": group (b) at 0, W5 by the declared rule) and, descriptive, group
      (b) at +5 p.p. as the -5 p.p. of W4 (the 95th percentile of delta* below +5 p.p.).
Then descriptive (W6, W7, D1-D9 and the descriptive rows of W1-W5), drawn in the order of descriptive() below.
A kind or group without windows (an episode left out after the technical runs, section 11) is reported as not tested
and Holm runs on the rest; a family is confirmed only when all of its tests are (section 7: all three, all six, both),
so with a test left out it is not.
The bars of W2, W4 and W5 are checked against the families of hypotheses of the freeze manifest before any measure.

    PYTHONPATH=src python scripts/d2x_eval.py [--boot 10000] [--check-only] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run the evaluation without DTCG_SERVICE and DTCG_DROP_FEATURES")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent / "stand" / "scripts"))
import d2x_common as C  # noqa: E402

LV1, LV01 = C.lv_key(0.01), C.lv_key(0.001)
NI_MARGIN = -0.10
NI_MARGIN_DESC = -0.05
W2_BAR = 0.80
TIE = 1e-12                 # a replicate or percentile within TIE of a bar counts as on it, against the hypothesis
FULL_QUEUE = 511            # ListenBacklog of AP, AE, B and the backlog of nginx on Linux
BUSY_ALL = 256              # MaxRequestWorkers of prefork and of the bounded server
REQUEST_FIELDS = {2: "header", 3: "header_gt_keepalive", 4: "busy"}     # D3: server fields of features 2, 3, 4
SERVICE_MAX_AGE_S = 0.2     # dt_catgard.data.stand.SERVICE_MAX_AGE_S


# ------------------------------------------------------------------------------------------------ inputs
def verify(fz: dict) -> None:
    """The data sets, scenario logs, the files of the recorded runs (d2x_common.STAND_INPUTS), thresholds, parameter
    study, models' validation predictions and referenced manifests that the evaluation reads, against the freeze
    manifest; run before any measure (and by --check-only)."""
    for name, d in fz["datasets"].items():
        for f, h in d["files"].items():
            if C.sha256(C.absp(d["dir"]) / f) != h:
                raise SystemExit(f"{d['dir']}/{f}: sha256 differs from the freeze manifest")
    for rd, h in fz["scenario_sha256"].items():
        if C.sha256(Path(rd) / "scenario.jsonl") != h:
            raise SystemExit(f"{rd}/scenario.jsonl: sha256 differs from the freeze manifest")
    # the files of the recorded runs the evaluation reads: every run of the data sets listed, no file added, removed or
    # changed since the freeze
    if list(fz.get("stand_inputs") or []) != list(C.STAND_INPUTS):
        raise SystemExit("the list of the recorded files of the freeze manifest differs from d2x_common.STAND_INPUTS")
    stand = fz["stand_sha256"]
    for b in C.BRANCHES:
        for rd in C.load_json(fz["datasets"][f"d2xfresh_{b}"]["dir"] + "/meta.json")["run_dirs"]:
            if str(C.stand_dir(rd)) not in stand:
                raise SystemExit(f"{rd}: its recorded files are not in the freeze manifest")
    for sd, files in stand.items():
        if C.stand_files(sd) != sorted(files):
            raise SystemExit(f"{sd}: recorded files added or removed since the freeze")
        for f, h in files.items():
            if C.sha256(Path(sd) / f) != h:
                raise SystemExit(f"{sd}/{f}: sha256 differs from the freeze manifest")
    for key in ("rule_thresholds", "model_thresholds", "w6_a", "w6_b", "power_check"):
        if C.sha256(C.absp(fz[key]["file"])) != fz[key]["sha256"]:
            raise SystemExit(f"{fz[key]['file']}: sha256 differs from the freeze manifest")
    for lst in fz["models"].values():
        for e in lst:
            if C.sha256(C.absp(e["val"])) != e["val_sha256"]:
                raise SystemExit(f"{e['val']}: sha256 differs from the freeze manifest")
    ref = fz["references"]["random"]
    if C.sha256(C.absp(ref["file"])) != ref["sha256"]:
        raise SystemExit(f"{ref['file']}: sha256 differs from the freeze manifest")
    man = C.load_json(ref["file"])["models"]
    for g in C.FROZEN_GROUPS:
        for k, e in enumerate(man[g]):
            if C.sha256(C.absp(e["val"])) != e["val_sha256"]:
                raise SystemExit(f"{e['val']}: sha256 differs from the manifest 7c80880")
            if C.sha256(C.absp(e["dir"]) / "record.json") != ref["record_sha256"][g][k]:
                raise SystemExit(f"{e['dir']}/record.json: sha256 differs from the freeze manifest")
    w2 = fz.get("wave2")
    if w2:
        for key in ("file", "thresholds_file"):
            if C.sha256(C.absp(w2[key])) != w2[key.replace("file", "sha256")]:
                raise SystemExit(f"{w2[key]}: sha256 differs from the freeze manifest")
    # the bars this evaluation applies are those the freeze manifest records (W5 with deviation 3)
    h = fz["hypotheses"]
    if (h["W2"]["bar"], h["W4"]["margin"], h["W5"]["bars"], h["W5"]["bar_desc_b"], h["W5"]["holm"],
            h["W5"]["confirmed_when"]) != (W2_BAR, NI_MARGIN, C.W5_BARS, C.W5B_BAR_DESC, len(C.W5_GROUPS), "both"):
        raise SystemExit("the bars of W2, W4 or W5 in the freeze manifest differ from those of this evaluation")


def load_pred(path: Path, w: C.Windows) -> tuple:
    """(p_0, argmax decision != normal) of one saved prediction file, sorted by window id and checked to hold the
    windows, labels and kinds of the data set; the other columns are not kept (memory)."""
    z = np.load(path, allow_pickle=False)
    order = np.argsort(z["id"], kind="stable")
    ids = z["id"][order]
    if not np.array_equal(ids, w.ends):
        raise SystemExit(f"{path}: other windows than the data set")
    if not (np.array_equal(z["y_true"][order], w.y) and np.array_equal(z["variant"][order], w.variant)):
        raise SystemExit(f"{path}: labels or kinds differ from the data set")
    return z["p_0"][order].astype(np.float64), z["y_pred"][order] != 0


@dataclass
class Det:
    """A detector on the windows of one branch: per level a list of alarm arrays (one per seed); the scores and the
    argmax decisions of models; extra information (thresholds actually used)."""
    name: str
    kind: str
    alarms: Dict[str, List[np.ndarray]]
    info: dict = field(default_factory=dict)

    @property
    def seeds(self) -> int:
        return len(next(iter(self.alarms.values())))


@dataclass
class Branch:
    name: str
    ds: C.Light
    w: C.Windows
    dets: Dict[str, Det]
    dirs: Dict[int, Path]          # run id -> recorded run directory
    harm: Optional[dict] = None    # criterion G1 per episode of the attacks on the service (harm_rows, once)


def model_det(name: str, preds: List[tuple], thr: List[dict], w: C.Windows,
              extra: Optional[Dict[str, List[dict]]] = None) -> Det:
    """preds: per seed (p_0, argmax decision). Levels: argmax, 0.01 and 0.001 by validation, eq1 on the clean normal
    windows; extra: {prefix: per seed thresholds} -> levels <prefix>0.01, <prefix>0.001."""
    if len(preds) != len(thr):
        raise SystemExit(f"{name}: {len(preds)} prediction files, {len(thr)} thresholds")
    clean = w.clean_normal
    scores = [1.0 - p0 for p0, _ in preds]
    eq = [C.level_threshold(s, clean, 0.01) for s in scores]
    al = {"argmax": [yp for _, yp in preds],
          LV1: [s > float(t[LV1]) for s, t in zip(scores, thr)], LV01: [s > float(t[LV01]) for s, t in zip(scores, thr)],
          C.EQ: [s > t for s, t in zip(scores, eq)]}
    for prefix, tl in (extra or {}).items():
        for lv in (LV1, LV01):
            al[prefix + lv] = [s > float(t[lv]) for s, t in zip(scores, tl)]
    return Det(name, "model", al, dict(eq_thresholds=eq, val_thresholds=thr, extra=extra or {}))


def rule_dets(ds: C.Light, w: C.Windows, own: dict, transfer: Optional[dict], frozen4: dict) -> Dict[str, Det]:
    """The rules of section 6.3 on the windows of a branch. own: the rule thresholds of the branch; transfer: the
    thresholds of d2rdevu on AP, AE, NG (levels b0.01, b0.001); frozen4: the thresholds of the earlier rules on S
    (rule_s_val of the fourth study, rule_refl of the D2 series)."""
    clean = w.clean_normal
    nos = sorted({2, 3, 4, 5, 8, 13, 14, own["flood"]["numbers"][0]})
    sc = {n: C.rule_score(ds, w.ends, n) for n in nos}
    out = {}
    single = {"n2": 2, "n3": 3, "n8": 8, "flood": own["flood"]["numbers"][0]}
    for name, n in single.items():
        al = {lv: [sc[n] > float(own[name][lv]["threshold"])] for lv in (LV1, LV01)}
        info = dict(numbers=[n], thresholds={lv: own[name][lv]["threshold"] for lv in (LV1, LV01)})
        if name != "n3":
            q, thr, sh = C.common_q([sc[n]], clean, 0.01)
            al[C.EQ] = [sc[n] > thr[0]]
            info["eq"] = dict(q=q, thresholds=thr, clean_fpr=sh)
        if transfer is not None:
            tn = transfer[name]["numbers"][0]
            if tn != n:
                raise SystemExit(f"rule {name}: feature {tn} of d2rdevu, {n} here")
            for lv in (LV1, LV01):
                al["b" + lv] = [sc[n] > float(transfer[name][lv]["threshold"])]
        out[name] = Det(name, "rule", al, info)
    hv4, hv8 = C.host_values(ds, w.ends, 4), C.host_values(ds, w.ends, 8)

    def double(t):
        return ((hv4 > float(t[0])) & (hv8 > float(t[1]))).any(axis=1)
    al = {lv: [double(own["n4_and_n8"][lv]["threshold"])] for lv in (LV1, LV01)}
    if transfer is not None:
        for lv in (LV1, LV01):
            al["b" + lv] = [double(transfer["n4_and_n8"][lv]["threshold"])]
    out["n4_and_n8"] = Det("n4_and_n8", "rule", al)
    members = [sc[2], sc[8], sc[single["flood"]]]

    def any_of(ts):
        hit = np.zeros(len(w), bool)
        for s, t in zip(members, ts):
            hit |= s > float(t)
        return hit
    al = {lv: [any_of([own[m][lv]["threshold"] for m in ("n2", "n8", "flood")])] for lv in (LV1, LV01)}
    q, thr, sh = C.common_q(members, clean, 0.01)
    al[C.EQ] = [any_of(thr)]
    if transfer is not None:
        for lv in (LV1, LV01):
            al["b" + lv] = [any_of([transfer[m][lv]["threshold"] for m in ("n2", "n8", "flood")])]
    out["R"] = Det("R", "rule", al, dict(numbers=[2, 8, single["flood"]], eq=dict(q=q, thresholds=thr, clean_fpr=sh)))
    # the earlier rules on S at their own thresholds: rule_s (fixed limits, d2_bases.py:43, 53-58), rule_s_val
    # (max(busy / 256, queue / 511), d2r_bases.py:35-43; the fourth study's thresholds), rule_refl (udp_noports +
    # icmp_unreach as s / (1 + s), thresholds of d2dev); the score is compared as the openings compared 1 - p_0
    busy, queue = C.host_values(ds, w.ends, 4), C.host_values(ds, w.ends, 5)
    rs = ((busy >= 128) | (queue >= 256)).any(axis=1)
    out["rule_s"] = Det("rule_s", "rule", {lv: [rs] for lv in (LV1, LV01)})
    sv = np.maximum(busy / 256.0, queue / 511.0).max(axis=1)
    sv = 1.0 - (1.0 - sv)
    rv = frozen4["rule_s_val"]
    out["rule_s_val"] = Det("rule_s_val", "rule", {LV1: [sv > float(rv["fpr1"])], LV01: [sv > float(rv["fpr01"])]})
    s = (C.host_values(ds, w.ends, 13) + C.host_values(ds, w.ends, 14)).max(axis=1)
    s = 1.0 - (1.0 - s / (1.0 + s))
    rr = frozen4["rule_refl"]
    out["rule_refl"] = Det("rule_refl", "rule", {LV1: [s > float(rr["0.01"])], LV01: [s > float(rr["0.001"])]})
    return out


def ensemble_dets(prefix: str, preds: List[tuple], block: dict) -> Dict[str, Det]:
    """W6 on fresh windows: the rule "mean" and the chosen one with their validation thresholds (or q)."""
    p0 = np.stack([x for x, _ in preds])
    out = {}
    for rule in dict.fromkeys(("mean", block["selected"])):
        al = {}
        for lv in (LV1, LV01):
            rec = block["points"][rule][lv]
            al[lv] = [C.majority_alarm(1.0 - p0, rec["thresholds"], rec["k"]) if rule == "majority"
                      else C.ens_score(p0, rule) > float(rec["threshold"])]
        out[f"{prefix}_{rule}"] = Det(f"{prefix}_{rule}", "ensemble", al, dict(rule=rule, selected=block["selected"]))
    return out


def load_branch(b: str, fz: dict, rt: dict, mt: dict, w6: dict, pred_dir: Path) -> Branch:
    ds = C.load_light(fz["datasets"][f"d2xfresh_{b}"]["dir"])
    w = C.Windows(ds, C.ends_of_runs(ds))
    dets: Dict[str, Det] = {}
    new_part = "old14" if b == "B" else "d2xdev"
    frames = {}
    for g in list(C.NEW_GROUPS) + list(C.FROZEN_GROUPS):
        n = C.NEW_SEEDS if g in C.NEW_GROUPS else len(mt["models"][g])
        frames[g] = [load_pred(pred_dir / b / g / f"{k:02d}.npz", w) for k in range(n)]
        if g in C.NEW_GROUPS:
            dets[g] = model_det(g, frames[g], [r[new_part] for r in mt["models"][g]], w)
        else:
            dets[g] = model_det(g, frames[g], [r["own"] for r in mt["models"][g]], w,
                                {"x": [r["d2xdev"] for r in mt["models"][g]]})
    w2 = fz.get("wave2")
    if b == "B" and w2:
        tv = C.load_json(w2["thresholds_file"])["groups"]
        for g in w2["groups"]:
            fl = [load_pred(pred_dir / b / g / f"{k:02d}.npz", w) for k in range(len(tv[g]["seeds"]))]
            dets[g] = model_det(g, fl, [s["thresholds"] for s in tv[g]["seeds"]], w)
            dets[g].kind = "base"
    own = rt["B"] if b == "B" else rt["AP"]
    frozen4 = dict(rule_s_val=C.load_json(C.FROZEN_MANIFEST)["rule_thresholds"]["values"],
                   rule_refl=C.load_json(C.FROZEN_MANIFEST)["bases_thresholds"]["values"]["rule_refl"])
    dets.update(rule_dets(ds, w, own, None if b == "B" else rt["B"], frozen4))
    if b == "B":
        for g in C.FROZEN_GROUPS:
            dets.update(ensemble_dets(f"ens_{g}", frames[g], w6["a"]["ensembles"][g]))
    if b == "AP":
        for g in C.NEW_GROUPS:
            dets.update(ensemble_dets(f"ens_{g}", frames[g], w6["b"]["ensembles"][g]))
    dirs = {rid: C.stand_dir(rd) for rid, rd in w.dirs.items()}
    return Branch(b, ds, w, dets, dirs)


# ------------------------------------------------------------------------------------------------ measures
def mat(det: Det, level: str, mask: np.ndarray, w: C.Windows) -> np.ndarray:
    return C.share_matrix(det.alarms[level], mask, w.run, w.runs)


def boot1(det: Det, level: str, mask: np.ndarray, w: C.Windows, rng, n_boot: int) -> dict:
    return C.drop_reps(C.single(mat(det, level, mask, w), rng, n_boot))


def harm_rows(br: Branch) -> Dict[str, List[dict]]:
    """Criterion G1 of the pilot for every episode of an attack on the service (d2x_common.SERVICE_KINDS) in the runs
    of a branch (stand/scripts/d2pilot_eval); the request journals are read once per branch, W1 and D1 share it."""
    if br.harm is None:
        import d2pilot_eval as H
        out: Dict[str, List[dict]] = {k: [] for k in C.SERVICE_KINDS}
        for rid, sd in br.dirs.items():
            info = H.run_info(str(sd))
            req = H.requests(str(sd), info["t0"])
            for ep in info["eps"]:
                k = f"{ep['cls']}:{ep['kind']}"
                if k in out:
                    out[k].append(dict(H.episode_harm(req, ep, info["ip"]), run=sd.name))
        br.harm = out
    return br.harm


def w1(br: Branch) -> dict:
    rows = harm_rows(br)
    res, ps = {}, {}
    for k in C.SHT:
        n, h = len(rows[k]), sum(r["harm"] for r in rows[k])
        if n == 0:
            res[k] = dict(episodes=0, tested=False)
            continue
        lo, hi = C.clopper_pearson(h, n)
        ps[k] = C.binom_greater(h, n)
        res[k] = dict(episodes=n, harm=h, share=h / n, cp_lo=lo, cp_hi=hi, p=ps[k], tested=True,
                      episodes_detail=rows[k])
    ph = C.holm(ps)
    for k in ps:
        res[k].update(p_holm=ph[k], confirmed=bool(ph[k] < C.ALPHA))
    return dict(kinds=res, confirmed=all(k in ps and res[k]["confirmed"] for k in C.SHT),
                not_tested=[k for k in C.SHT if k not in ps])


def p_below(reps: np.ndarray, bar: float, n_boot: int) -> float:
    """One-sided p of the hypothesis delta < bar: (1 + replicates with delta* >= bar) / (1 + n_boot); a replicate
    within TIE of the bar counts as on it."""
    return (1 + int((reps >= bar - TIE).sum())) / (1 + n_boot)


def p_above(reps: np.ndarray, bar: float, n_boot: int) -> float:
    """One-sided p of the hypothesis value > bar: (1 + replicates with value* <= bar) / (1 + n_boot); a replicate
    within TIE of the bar counts as on it."""
    return (1 + int((reps <= bar + TIE).sum())) / (1 + n_boot)


def family(res: dict, ps: dict) -> dict:
    """Holm over the tested members (ps); the family is confirmed only when every member (res) was tested and
    confirmed (section 7: all three, all six, both)."""
    ph = C.holm(ps)
    for k in ps:
        res[k].update(p_holm=ph[k], confirmed=bool(ph[k] < C.ALPHA))
    return dict(tests=res, confirmed=bool(res) and all(k in ps and res[k]["confirmed"] for k in res),
                not_tested=[k for k in res if k not in ps])


def confirmatory(brs: Dict[str, Branch], rng, n_boot: int) -> dict:
    ap = brs["AP"]
    out = dict(W1=w1(ap))
    # W2
    res, ps = {}, {}
    for b in ("AP", "B"):
        br = brs[b]
        for k in C.SHT:
            key = f"{b}|{k}"
            r = C.single(mat(br.dets[C.W2_RULE[k]], LV1, br.w.kind([k]), br.w), rng, n_boot)
            if r["runs"] == 0:
                res[key] = dict(C.drop_reps(r), rule=C.W2_RULE[k], tested=False)
                continue
            ps[key] = p_above(r["reps"], W2_BAR, n_boot)
            res[key] = dict(C.drop_reps(r), rule=C.W2_RULE[k], bar=W2_BAR, p=ps[key], tested=True)
    out["W2"] = family(res, ps)
    # W3
    res, ps = {}, {}
    s, n = ap.dets["dtcatgard_Sx"], ap.dets["dtcatgard_noSx"]
    for k in C.SHT:
        m = ap.w.kind([k])
        r = C.compare(mat(s, LV1, m, ap.w), mat(n, LV1, m, ap.w), rng, n_boot)
        if r["runs"] == 0:
            res[k] = dict(C.drop_reps(r), tested=False)
            continue
        ps[k] = p_above(r["reps"], 0.0, n_boot)
        res[k] = dict(C.drop_reps(r), p=ps[k], tested=True)
    out["W3"] = family(res, ps)
    # W4
    m = ap.w.kind([C.HTTP_FLOOD])
    r = C.compare(mat(s, C.EQ, m, ap.w), mat(ap.dets["R"], C.EQ, m, ap.w), rng, n_boot)
    out["W4"] = dict(C.drop_reps(r), margin=NI_MARGIN, tested=r["runs"] > 0,
                     confirmed=bool(r["runs"] > 0 and r["lower_one_sided_95"] > NI_MARGIN + TIE),
                     model_eq_thresholds=s.info["eq_thresholds"], R_eq=ap.dets["R"].info["eq"])
    # W5: group (b) in the non-inferiority form of deviation 3; the declared form and the descriptive bar of group (b)
    # come from the same replicates
    res, ps, decl, ps_decl = {}, {}, {}, {}
    for g, forms in C.W5_GROUPS.items():
        mk = ap.w.loads(forms)
        r = C.compare(mat(s, C.EQ, mk, ap.w), mat(ap.dets["R"], C.EQ, mk, ap.w), rng, n_boot)
        if r["runs"] == 0:
            res[g] = dict(C.drop_reps(r), bar=C.W5_BARS[g], tested=False, windows=int(mk.sum()))
            decl[g] = dict(bar=0.0, tested=False)
            continue
        ps[g], ps_decl[g] = p_below(r["reps"], C.W5_BARS[g], n_boot), p_below(r["reps"], 0.0, n_boot)
        res[g] = dict(C.drop_reps(r), bar=C.W5_BARS[g], p=ps[g], tested=True, windows=int(mk.sum()))
        decl[g] = dict(bar=0.0, p=ps_decl[g], tested=True)
        if g == "slow_clients":     # descriptive, as the -5 p.p. of W4: the 95th percentile of delta* below +5 p.p.
            res[g].update(bar_desc=C.W5B_BAR_DESC,
                          below_desc=bool(r["upper_one_sided_95"] < C.W5B_BAR_DESC - TIE))
    out["W5"] = family(res, ps)
    out["W5_as_declared"] = family(decl, ps_decl)
    return out


# ------------------------------------------------------------------------------------------------ descriptive
def alarms_per_hour(alarm: np.ndarray, w: C.Windows) -> float:
    """Alarm series per hour of normal time (the convention of article.measures: normal windows, consecutive ids of a
    run, without the first 5 s after an attack episode; alarmed windows with gaps of at most 2 s merged)."""
    gap = int(round(2.0 / C.TICK_S))
    tail = int(round(C.GUARD_S / C.TICK_S))
    series, normal_s = 0, 0.0
    ids, y, run = w.ends, w.y, w.run
    new = np.ones(len(ids), bool)
    new[1:] = (np.diff(ids) != 1) | (run[1:] != run[:-1]) | (y[1:] != y[:-1])
    starts = np.flatnonzero(new)
    stops = np.r_[starts[1:], len(ids)]
    prev_attack_end = {}
    for a, b in zip(starts, stops):
        if y[a] != 0:
            prev_attack_end[run[a]] = b
            continue
        lo = a + (tail if prev_attack_end.get(run[a]) == a else 0)
        c = alarm[lo:b]
        if not len(c):
            continue
        normal_s += len(c) * C.TICK_S
        idx = np.flatnonzero(c)
        series += 0 if not len(idx) else 1 + int((np.diff(idx) > gap + 1).sum())
    return float(series / (normal_s / 3600.0)) if normal_s > 0 else None


def mean_or_none(v: list) -> Optional[float]:
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None


def detector_table(br: Branch, rng, n_boot: int) -> dict:
    """Per detector and level: the share of the windows of every attack kind (mean over the runs), the actual FPR on all
    and on the clean normal windows (pooled over the windows, as fpr_at_fpr1 of the openings, and the mean over the
    runs), the alarms on the legitimate loads (each form, the crowds together; mean over the runs) and the alarms per
    hour."""
    w = br.w
    masks = {k: w.kind([k]) for k in C.ATTACK_KINDS}
    loads = {f: w.loads([f]) for f in C.LOADS}
    loads["crowds"] = w.loads(C.CROWDS)
    out = {}
    for name, det in br.dets.items():
        out[name] = dict(kind=det.kind, seeds=det.seeds, levels={})
        for lv in det.alarms:
            d = dict(kinds={k: boot1(det, lv, m, w, rng, n_boot) for k, m in masks.items()},
                     fpr_all=C.pooled_share(det.alarms[lv], w.normal, w.run, w.runs, rng, n_boot),
                     fpr_clean=C.pooled_share(det.alarms[lv], w.clean_normal, w.run, w.runs, rng, n_boot),
                     fpr_all_per_run=boot1(det, lv, w.normal, w, rng, n_boot),
                     fpr_clean_per_run=boot1(det, lv, w.clean_normal, w, rng, n_boot),
                     loads={f: boot1(det, lv, m, w, rng, n_boot) for f, m in loads.items()},
                     alarms_per_hour=mean_or_none([alarms_per_hour(a, w) for a in det.alarms[lv]]))
            out[name]["levels"][lv] = d
        if det.info.get("eq"):
            out[name]["eq"] = det.info["eq"]
    return out


def diff(br: Branch, a: str, la: str, b: str, lb: str, mask: np.ndarray, rng, n_boot: int) -> dict:
    return C.drop_reps(C.compare(mat(br.dets[a], la, mask, br.w), mat(br.dets[b], lb, mask, br.w), rng, n_boot))


def saturation(br: Branch) -> List[dict]:
    """Crowds of the branch (three forms) with the saturation flags (section 4): main -- delivered rate per session below
    0.8 of the drawn rate (requests / duration / sessions_total, scripts/d2r_trial_check.py:66-68; requests = answers
    with status 2xx, httperf's connreset not a failure, d2x_trial_check.crowd_counts); backups -- share of successful
    requests below 99 %; all 256 handlers busy at the server (svc_busy of channel S at least 256 at some tick of the
    crowd)."""
    import d2x_trial_check as T
    rows = []
    hcol = {h: i for i, h in enumerate(br.ds.hosts)}
    te = br.w.te_rows
    for rid, rd in br.w.dirs.items():
        _, _, lds = C.episodes(rd)
        rows_run = np.flatnonzero(br.ds.run_id == rid)
        for ld in lds:
            if ld["form"] not in C.CROWDS:
                continue
            p = ld["params"]
            cnt = T.crowd_counts(ld["measured"])          # 2xx answers; httperf's connreset is not a failure
            req, err = cnt["requests"], cnt["errors"]
            dur = max(1e-9, ld["end"] - ld["start"])
            r, k = p.get("session_rate"), p.get("sessions_total")
            per = req / dur / max(1, int(k)) if k else None
            sel = rows_run[(te[rows_run] >= ld["start"]) & (te[rows_run] < ld["end"])]
            j = 3                                      # svc_busy
            busy = None
            if ld["server"] in hcol and len(sel):
                h = hcol[ld["server"]]
                v = np.where(br.ds.service_mask[sel, h, j], br.ds.service_x[sel, h, j], np.nan)
                busy = None if np.all(np.isnan(v)) else float(np.nanmax(v))
            rows.append(dict(run=rid, run_name=Path(rd).name, form=ld["form"], server=ld["server"], start=ld["start"],
                             end=ld["end"], requests=req, errors=err, connreset=cnt["connreset"], sent=cnt["sent"],
                             success_share=req / max(1.0, req + err),
                             session_rate=r, sessions_total=k, delivered_per_session=per, busy_max=busy,
                             main=bool(per is not None and r is not None and per < 0.8 * float(r)),
                             backup_success=bool(req / max(1.0, req + err) < 0.99),
                             backup_all_busy=bool(busy is not None and busy >= BUSY_ALL)))
    return rows


def episode_windows(w: C.Windows, kinds) -> List[dict]:
    """Attack episodes of the kinds with the positions of their windows (by the last tick) and of the window just
    before the first one (id - 1 in the same run; -1 when there is none)."""
    out = []
    pos_of = {int(i): p for p, i in enumerate(w.ends)}
    for rid, rd in w.dirs.items():
        sel = np.flatnonzero(w.run == rid)
        for ep in C.episodes(rd)[1]:
            if ep["kind"] not in kinds:
                continue
            p = sel[(w.te[sel] >= ep["start"]) & (w.te[sel] < ep["end"])]
            if not len(p):
                continue
            q = pos_of.get(int(w.ends[p[0]]) - 1, -1)
            prev = q if q >= 0 and w.run[q] == rid else -1
            out.append(dict(run=rid, kind=ep["kind"], victim=ep["victim"], start=ep["start"], end=ep["end"],
                            pos=np.sort(p), prev=prev))
    return out


def delay_table(br: Branch, names, levels, kinds, rng, n_boot: int) -> dict:
    """Per detector, level and kind ([П] 9 conventions, d2p_09_delay.summarize): share of episodes found, median and
    95th percentile of the delay (window number of the first alarm x 0.1 s from the first window; the start of a
    policy-violation episode is the change of the table, section 2, item 6), alarm on the first window, alarm on the
    window just before; two-level bootstrap over the runs with episodes of the kind and the seeds."""
    import d2p_09_delay as D9
    import d2p_episodes as P
    eps = episode_windows(br.w, kinds)
    pos = [e["pos"] for e in eps]
    prev = np.array([e["prev"] for e in eps], dtype=np.int64)
    out = {}
    for name in names:
        det = br.dets[name]
        out[name] = {}
        for lv in levels:
            if lv not in det.alarms:
                continue
            per_seed = [P.episode_alarms(a, pos, prev) for a in det.alarms[lv]]
            out[name][lv] = {}
            for k in kinds:
                idx = np.array([i for i, e in enumerate(eps) if e["kind"] == k], dtype=np.int64)
                if not len(idx):
                    continue
                runs_k, run_pos = np.unique([eps[i]["run"] for i in idx], return_inverse=True)
                out[name][lv][k] = D9.summarize(per_seed, idx, run_pos, len(runs_k), rng, n_boot)
    return out


def queue_full(br: Branch, kinds) -> dict:
    """D1: per kind, the mean over the episodes of the share of seconds of the episode in which the accept queue of the
    victim (feature No. 5 of channel S) reached ListenBacklog 511 at some tick."""
    hcol = {h: i for i, h in enumerate(br.ds.hosts)}
    te = br.w.te_rows
    acc: Dict[str, List[float]] = {k: [] for k in kinds}
    for rid, rd in br.w.dirs.items():
        rows = np.flatnonzero(br.ds.run_id == rid)
        for ep in C.episodes(rd)[1]:
            if ep["kind"] not in acc or ep["victim"] not in hcol:
                continue
            sel = rows[(te[rows] >= ep["start"]) & (te[rows] < ep["end"])]
            if not len(sel):
                continue
            h = hcol[ep["victim"]]
            v = np.where(br.ds.service_mask[sel, h, 4], br.ds.service_x[sel, h, 4], np.nan)
            sec = np.floor(te[sel] - ep["start"]).astype(int)
            full = [bool(np.nanmax(v[sec == s]) >= FULL_QUEUE) if np.isfinite(v[sec == s]).any() else False
                    for s in np.unique(sec)]
            acc[ep["kind"]].append(float(np.mean(full)))
    return {k: dict(episodes=len(x), mean_share=float(np.mean(x)) if x else None) for k, x in acc.items()}


def auc(pos: np.ndarray, neg: np.ndarray) -> Optional[float]:
    """Mann-Whitney AUC of pos above neg, ties one half."""
    if not len(pos) or not len(neg):
        return None
    from scipy.stats import rankdata
    r = rankdata(np.r_[pos, neg])
    n1, n0 = len(pos), len(neg)
    return float((r[:n1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def visibility(br: Branch) -> dict:
    """D2: AUC of each of the 14 features of channel S (window score: the largest value over the hosts at the last
    tick) on the windows of every attack kind and of every legitimate load against the clean normal windows."""
    w = br.w
    neg = w.clean_normal
    groups = {k: w.kind([k]) for k in C.ATTACK_KINDS}
    groups.update({f: w.loads([f]) for f in C.LOADS})
    out = {g: {} for g in groups}
    for no, name in enumerate(C.feature_names(), start=1):
        s = C.rule_score(br.ds, w.ends, no)
        for g, m in groups.items():
            out[g][name] = auc(s[m], s[neg])
    return out


def _records(path: Path) -> list:
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return sorted(out, key=lambda r: r.get("t", 0.0))


def _aligned(recs: list, tick_end: np.ndarray, fld: str) -> np.ndarray:
    """Value of a field at every tick end: the last record at or before it, not older than 0.2 s, without an error
    (dt_catgard.data.stand.last_record); NaN otherwise."""
    from dt_catgard.data.stand import last_record
    t = np.array([r.get("t", 0.0) for r in recs], np.float64)
    idx = last_record(t, tick_end, SERVICE_MAX_AGE_S)
    col = np.array([np.nan if "error" in r or r.get(fld) is None else float(r[fld]) for r in recs] + [np.nan])
    return col[idx]


def agreement(br: Branch) -> dict:
    """D3 (B): the collector outside the server (svcext_<host>.jsonl) against the metrics of the bounded server
    (svcsrv_<host>.jsonl) on features No. 2, 3, 4, tick by tick: share of equal values, mean difference (outside minus
    server), Spearman rank correlation; on the normal ticks of every host and on the ticks of the victim during the
    attacks on the service."""
    from scipy.stats import spearmanr
    acc = {no: {"normal": ([], []), "attack": ([], [])} for no in REQUEST_FIELDS}
    te = br.w.te_rows
    for rid, sd in br.dirs.items():
        rows = np.flatnonzero(br.ds.run_id == rid)
        t_rows = te[rows]
        y = br.ds.labels[rows]
        eps = [e for e in C.episodes(br.w.dirs[rid])[1] if e["kind"] in C.SERVICE_KINDS]
        for h in br.ds.hosts:
            ext, srv = _records(sd / "traffic" / f"svcext_{h}.jsonl"), _records(sd / "traffic" / f"svcsrv_{h}.jsonl")
            if not ext or not srv:
                continue
            att = np.zeros(len(rows), bool)
            for e in eps:
                if e["victim"] == h:
                    att |= (t_rows >= e["start"]) & (t_rows < e["end"])
            for no, fld in REQUEST_FIELDS.items():
                a, b = _aligned(ext, t_rows, fld), _aligned(srv, t_rows, fld)
                ok = np.isfinite(a) & np.isfinite(b)
                for part, m in (("normal", ok & (y == 0)), ("attack", ok & att)):
                    acc[no][part][0].append(a[m])
                    acc[no][part][1].append(b[m])
    out = {}
    for no, parts in acc.items():
        out[C.feature_of(no)] = {}
        for part, (xa, xb) in parts.items():
            a = np.concatenate(xa) if xa else np.array([])
            b = np.concatenate(xb) if xb else np.array([])
            rho = None
            if len(a) > 2 and np.std(a) > 0 and np.std(b) > 0:
                rho = float(spearmanr(a, b).statistic)
            out[C.feature_of(no)][part] = dict(ticks=int(len(a)), equal_share=float(np.mean(a == b)) if len(a) else None,
                                               mean_diff=float(np.mean(a - b)) if len(a) else None, spearman=rho)
    return out


def status_availability(br: Branch) -> dict:
    """D4: share of the seconds of the episodes (attacks: at the victim; loads: at the server) with a record of the
    server status (svcstatus_<host>.jsonl, 1 Hz) without an error, by kind and form."""
    acc: Dict[str, List[int]] = {}
    for rid, sd in br.dirs.items():
        _, att, lds = C.episodes(br.w.dirs[rid])
        cache = {}
        for e, key, host in [(e, e["kind"], e["victim"]) for e in att] + [(l, l["form"], l["server"]) for l in lds]:
            if not host:
                continue
            if host not in cache:
                cache[host] = [r for r in _records(sd / "traffic" / f"svcstatus_{host}.jsonl")]
            recs = cache[host]
            n_exp = int(np.floor(e["end"] - e["start"]))
            got = {int(np.floor(r["t"] - e["start"])) for r in recs
                   if "error" not in r and e["start"] <= r.get("t", -1) < e["end"]}
            a = acc.setdefault(key, [0, 0])
            a[0] += min(len(got), n_exp)
            a[1] += n_exp
    return {k: dict(seconds=v[1], available_share=(v[0] / v[1]) if v[1] else None) for k, v in acc.items()}


def cost(br: Branch) -> dict:
    """D8: CPU time of the agent of channel S (traffic/svc_<host>_summary.json) and of the collector outside the server
    (traffic/svcsrv_<host>_summary.json with a real server, svcext_<host>_summary.json next to the bounded one) as a
    share of one core over the pairs (host, run), the errors and, for the collector, the largest p95 of the delay of
    its samples (lag_ms.p95)."""
    out = {}
    coll = "svcext_{}_summary.json" if br.name == "B" else "svcsrv_{}_summary.json"
    for who, pat in (("agent", "svc_{}_summary.json"), ("collector", coll)):
        v, err, lag = [], 0, []
        for sd in br.dirs.values():
            for h in br.ds.hosts:
                p = sd / "traffic" / pat.format(h)
                if not p.exists():
                    continue
                s = json.loads(p.read_text())
                v.append(100.0 * (s["cpu_user_s"] + s["cpu_sys_s"]) / max(1e-9, s["wall_s"]))
                err += int(s.get("errors", 0))
                if (s.get("lag_ms") or {}).get("p95") is not None:
                    lag.append(float(s["lag_ms"]["p95"]))
        out[who] = dict(pairs=len(v), median_pct=float(np.median(v)) if v else None,
                        min_pct=float(np.min(v)) if v else None, max_pct=float(np.max(v)) if v else None, errors=err,
                        lag_p95_ms_max=max(lag) if lag else None)
    return out


def harm_table(br: Branch) -> dict:
    """D1 / W1 descriptive: share of the episodes with harm by G1 per kind of attack on the service, Clopper-Pearson."""
    rows = harm_rows(br)
    out = {}
    for k, rs in rows.items():
        n, h = len(rs), sum(r["harm"] for r in rs)
        lo, hi = C.clopper_pearson(h, n)
        out[k] = dict(episodes=n, harm=h, share=(h / n) if n else None, cp_lo=lo, cp_hi=hi)
    return out


def slowhttptest_stats(br: Branch) -> dict:
    """W1 descriptive: the statistics of slowhttptest (CSV of -g -o attacks/epNNN_<host>_<k>, columns Seconds, Closed,
    Pending, Connected, Service Available; d2x_trial_check.slowhttptest_episode) per kind: episodes with every
    statistics file, with a process at the limit of open descriptors, with every connection opened; the median of the
    largest number of connected sockets summed over the processes of an episode; the mean share of the seconds with the
    service available by the probe (a value above 0)."""
    import d2x_trial_check as T
    acc: Dict[str, List[dict]] = {k: [] for k in C.SHT}
    for rid, sd in br.dirs.items():
        for ep in C.episodes(br.w.dirs[rid])[1]:
            if ep["kind"] in acc:
                acc[ep["kind"]].append(T.slowhttptest_episode(sd, ep))
    out = {}
    for k, rs in acc.items():
        ok = [r for r in rs if r.get("files")]
        out[k] = dict(episodes=len(rs), with_stats=len(ok), fd_limit_hit=sum(bool(r["fd_limit_hit"]) for r in rs),
                      opened_all=sum(bool(r["opened_all"]) for r in rs),
                      connected_max_median=float(np.median([r["connected_max"] for r in ok])) if ok else None,
                      closed_max_median=float(np.median([r["closed_max"] for r in ok])) if ok else None,
                      pending_max_median=float(np.median([r["pending_max"] for r in ok])) if ok else None,
                      available_share_mean=float(np.mean([r["available_share"] for r in ok
                                                          if r["available_share"] is not None])) if ok else None)
    return out


def descriptive(brs: Dict[str, Branch], rng, n_boot: int) -> dict:
    """Order of the draws: per branch (AP, AE, NG, B) the detector table; then the descriptive differences of W3, W4,
    W5, W6; then the delay tables (W7, D7) and the saturation (D9); the record measures draw nothing."""
    out = dict(branches={})
    for b, br in brs.items():
        out["branches"][b] = dict(runs=int(len(br.w.runs)), windows=int(len(br.w)),
                                  clean_normal_windows=int(br.w.clean_normal.sum()),
                                  normal_windows=int(br.w.normal.sum()), detectors=detector_table(br, rng, n_boot))
    # W3 descriptive: with S minus without S, new models (AE, NG, B at 0.01; AP at 0.001) and frozen models (all
    # branches, their own thresholds and those of d2xdev)
    w3 = {}
    for b, br in brs.items():
        w3[b] = {}
        for k in C.SHT + (C.SLOW_HTTP,):
            m = br.w.kind([k])
            d = {}
            if b != "AP":
                d["new_0.01"] = diff(br, "dtcatgard_Sx", LV1, "dtcatgard_noSx", LV1, m, rng, n_boot)
            else:
                d["new_0.001"] = diff(br, "dtcatgard_Sx", LV01, "dtcatgard_noSx", LV01, m, rng, n_boot)
            for lv in (LV1, LV01, "x" + LV1, "x" + LV01):
                d[f"frozen_{lv}"] = diff(br, "dtcatgard_Sr", lv, "dtcatgard_noSr", lv, m, rng, n_boot)
            w3[b][k] = d
    out["W3_descriptive"] = w3
    # W4 descriptive: against each rule (eq1), at validation thresholds, on B, AE, NG; margins -10 and -5 p.p.
    w4 = {}
    for b, br in brs.items():
        m = br.w.kind([C.HTTP_FLOOD])
        d = {f"vs_{r}_eq1": diff(br, "dtcatgard_Sx", C.EQ, r, C.EQ, m, rng, n_boot) for r in ("n2", "n8", "flood")}
        d["vs_R_eq1"] = diff(br, "dtcatgard_Sx", C.EQ, "R", C.EQ, m, rng, n_boot)
        d["vs_R_val"] = diff(br, "dtcatgard_Sx", LV1, "R", LV1, m, rng, n_boot)
        for x in d.values():
            x.update(above_minus10=bool(x["lower_one_sided_95"] is not None
                                        and x["lower_one_sided_95"] > NI_MARGIN + TIE),
                     above_minus5=bool(x["lower_one_sided_95"] is not None
                                       and x["lower_one_sided_95"] > NI_MARGIN_DESC + TIE))
        w4[b] = d
    out["W4_descriptive"] = w4
    # W5 descriptive: forms, saturating / non-saturating crowds (main definition), validation thresholds, model without
    # S; B with the frozen model with S, AE and NG with the new one
    sat = {b: saturation(br) for b, br in brs.items()}
    w5 = {}
    for b, br in brs.items():
        model = "dtcatgard_Sr" if b == "B" else "dtcatgard_Sx"
        sat_keys = {(r["run"], r["start"]) for r in sat[b] if r["main"]}
        groups = {f: br.w.loads([f]) for f in C.CROWDS}
        groups["crowds"] = br.w.loads(C.CROWDS)
        groups["slow_clients"] = br.w.loads(C.SLOW_CLIENTS)
        groups["crowds_saturating"] = br.w.load_rows(lambda ld: ld["form"] in C.CROWDS and (ld["run"], ld["start"]) in sat_keys)
        groups["crowds_not_saturating"] = br.w.load_rows(
            lambda ld: ld["form"] in C.CROWDS and (ld["run"], ld["start"]) not in sat_keys)
        d = {}
        for g, mk in groups.items():
            d[g] = dict(model=model, eq1=diff(br, model, C.EQ, "R", C.EQ, mk, rng, n_boot),
                        val=diff(br, model, LV1, "R", LV1, mk, rng, n_boot))
            if b == "AP":
                d[g]["noS_eq1"] = diff(br, "dtcatgard_noSx", C.EQ, "R", C.EQ, mk, rng, n_boot)
        w5[b] = d
    out["W5_descriptive"] = w5
    # W6 on the fresh series: "mean" and the chosen rule side by side (frozen ensembles on B, new ones on AP)
    w6 = {}
    for b, groups in (("B", C.FROZEN_GROUPS), ("AP", tuple(C.NEW_GROUPS))):
        br = brs[b]
        w6[b] = {}
        for g in groups:
            names = [n for n in br.dets if n.startswith(f"ens_{g}_")]
            sel = br.dets[names[-1]].info["selected"]
            d = dict(selected=sel, rows={n: out["branches"][b]["detectors"][n] for n in names})
            for k in ("DDoS:sht_slowread", C.SLOW_HTTP):
                d[f"selected_minus_mean|{k}"] = (diff(br, f"ens_{g}_{sel}", LV01, f"ens_{g}_mean", LV01, br.w.kind([k]),
                                                      rng, n_boot) if sel != "mean" else dict(delta=0.0, same_rule=True))
            w6[b][g] = d
    out["W6"] = w6
    # W7: policy violation from the change of the table; frozen models on every branch, new ones on AP
    w7 = {}
    for b, br in brs.items():
        names = list(C.FROZEN_GROUPS) + (list(C.NEW_GROUPS) if b == "AP" else [])
        w7[b] = delay_table(br, names, ("argmax", LV1, LV01), C.PV_KINDS, rng, n_boot)
    flags = []
    for b, d in w7.items():
        for name, lvs in d.items():
            for lv, ks in lvs.items():
                for k, r in ks.items():
                    v = r["before"]["value"]
                    if v is not None and v > 0.10:
                        flags.append(f"{b} {name} {lv} {k}: окно перед изменением с тревогой в {100 * v:.1f} % эпизодов")
    out["W7"] = dict(tables=w7, expectation="задержка 0,15-0,4 с при решении модели и FPR 1 %; тревога на окне перед "
                                             "изменением в 0-10 % эпизодов", above_10pct=flags)
    # D7: delay by kind, argmax and validation FPR 1 %
    d7 = {}
    for b, br in brs.items():
        names = list(C.NEW_GROUPS) + list(C.FROZEN_GROUPS) + ["n2", "n8", "flood", "R"]
        d7[b] = delay_table(br, names, ("argmax", LV1), C.ATTACK_KINDS, rng, n_boot)
    out["D7"] = d7
    # D9: saturation by branch, alarms on the saturating crowds, harm to the legitimate requests
    d9 = {}
    for b, br in brs.items():
        rows = sat[b]
        sat_keys = {(r["run"], r["start"]) for r in rows if r["main"]}
        mk = br.w.load_rows(lambda ld: ld["form"] in C.CROWDS and (ld["run"], ld["start"]) in sat_keys)
        al = {n: {lv: boot1(det, lv, mk, br.w, rng, n_boot) for lv in (LV1, C.EQ) if lv in det.alarms}
              for n, det in br.dets.items()}
        srows = [r for r in rows if r["main"]]
        d9[b] = dict(crowds={f: dict(total=sum(r["form"] == f for r in rows), main=sum(r["form"] == f and r["main"] for r in rows),
                                     backup_success=sum(r["form"] == f and r["backup_success"] for r in rows),
                                     backup_all_busy=sum(r["form"] == f and r["backup_all_busy"] for r in rows))
                             for f in C.CROWDS},
                     alarms_on_saturating=al,
                     legit_on_saturating=dict(crowds=len(srows),
                                              success_share=float(np.mean([r["success_share"] for r in srows])) if srows else None,
                                              delivered_over_rate=mean_or_none([
                                                  r["delivered_per_session"] / float(r["session_rate"]) for r in srows
                                                  if r["delivered_per_session"] is not None and r["session_rate"]])),
                     rows=rows)
    out["D9"] = d9
    # record measures (no draws): D1 harm and full queue, W1 slowhttptest statistics, D2 visibility, D3, D4, D8
    out["D1"] = {b: dict(harm=harm_table(br), queue_full=queue_full(br, C.SERVICE_KINDS)) for b, br in brs.items()}
    out["W1_slowhttptest"] = {b: slowhttptest_stats(br) for b, br in brs.items()}
    out["D2"] = {b: visibility(br) for b, br in brs.items()}
    out["D3"] = agreement(brs["B"])
    out["D4"] = {b: status_availability(br) for b, br in brs.items() if b != "B"}
    out["D8"] = {b: cost(br) for b, br in brs.items()}
    return out


# ------------------------------------------------------------------------------------------------ report
def pp(x) -> str:
    return "—" if x is None else f"{100 * x:.1f}"


def report(o: dict) -> str:
    yes = lambda v: "да" if v else "нет"            # noqa: E731
    c = o["confirmatory"]
    L = ["# Статья Д2, опыт [О] 1 с настоящими веб-серверами: итоги", "",
         f"Свежая серия `d2xfresh`: прогонов " + ", ".join(f"{b} {d['runs']}" for b, d in o["descriptive"]["branches"].items())
         + f"; бутстреп {o['boot']} повторов, `default_rng(0)`.", "",
         "## W1 (AP): вред по G1 пилота", "",
         "| Вид | Эпизодов | С вредом | Доля, % | Клоппер-Пирсон 95 % | p | p по Холму | Подтверждена |",
         "|---|---|---|---|---|---|---|---|"]
    for k, r in c["W1"]["kinds"].items():
        if not r["tested"]:
            L.append(f"| {k} | 0 | — | — | — | — | — | не проверялась |")
            continue
        L.append(f"| {k} | {r['episodes']} | {r['harm']} | {pp(r['share'])} | [{pp(r['cp_lo'])}; {pp(r['cp_hi'])}] | "
                 f"{r['p']:.4g} | {r['p_holm']:.4g} | {yes(r['confirmed'])} |")
    L += ["", f"**W1**: {'подтверждена' if c['W1']['confirmed'] else 'не подтверждена'}.", "",
          "## W2 (AP и B): порог на одном признаке S, доля окон > 0,80", "",
          "| Ветвь, вид | Правило | Прогонов | Доля, % | 95 % | p | p по Холму | Подтверждена |", "|---|---|---|---|---|---|---|---|"]
    for k, r in c["W2"]["tests"].items():
        b, kind = k.split("|")
        L.append(f"| {b}, {kind} | {r['rule']} | {r['runs']} | {pp(r['value'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | "
                 + (f"{r['p']:.4g} | {r['p_holm']:.4g} | {yes(r['confirmed'])} |" if r["tested"] else "— | — | не проверялась |"))
    L += ["", f"**W2**: {'подтверждена' if c['W2']['confirmed'] else 'не подтверждена'}.", "",
          "## W3 (AP): DT-CATGARD с S минус без S, FPR 1 % по валидации", "",
          "| Вид | Прогонов | Разность, п. п. | 95 % | p | p по Холму | Подтверждена |", "|---|---|---|---|---|---|---|"]
    for k, r in c["W3"]["tests"].items():
        L.append(f"| {k} | {r['runs']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | "
                 + (f"{r['p']:.4g} | {r['p_holm']:.4g} | {yes(r['confirmed'])} |" if r["tested"] else "— | — | не проверялась |"))
    w4 = c["W4"]
    L += ["", f"**W3**: {'подтверждена' if c['W3']['confirmed'] else 'не подтверждена'}.", "",
          "## W4 (AP): HTTP-флуд, двойник с S минус набор R при равной фактической FPR 1 %", "",
          f"Разность {pp(w4['delta'])} п. п. [{pp(w4['lo'])}; {pp(w4['hi'])}], 5-й процентиль {pp(w4['lower_one_sided_95'])} п. п. "
          f"при границе −10 п. п.: **{'подтверждена' if w4['confirmed'] else 'не подтверждена'}**. Набор R: q = "
          f"{w4['R_eq']['q']:.6f}, FPR на чистых нормальных окнах {pp(w4['R_eq']['clean_fpr'])} %.", "",
          "## W5 (AP): законные нагрузки, двойник с S минус набор R при равной фактической FPR 1 %", "",
          "Гипотеза каждой группы: разность меньше границы. Группа (б) в форме «не хуже» с границей +10 п. п. "
          "(отклонение 3, решение автора 16.11.2026 до обучения, заморозки и вскрытия); объявленная форма ниже, "
          "строкой «как объявлено».", "",
          "| Группа | Прогонов | Окон | Разность, п. п. | 95 % | Граница, п. п. | p | p по Холму | Подтверждена |",
          "|---|---|---|---|---|---|---|---|---|"]
    bar_s = lambda b: "—" if b is None else ("0" if b == 0 else f"{100 * b:+.0f}")    # noqa: E731
    for g, r in c["W5"]["tests"].items():
        L.append(f"| {g} | {r['runs']} | {r['windows']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | "
                 f"{bar_s(r.get('bar'))} | "
                 + (f"{r['p']:.4g} | {r['p_holm']:.4g} | {yes(r['confirmed'])} |" if r["tested"] else "— | — | не проверялась |"))
    dc, sb = c["W5_as_declared"], c["W5"]["tests"]["slow_clients"]
    db = dc["tests"]["slow_clients"]
    eq = {n: o["descriptive"]["branches"]["AP"]["detectors"][n]["levels"][C.EQ]["loads"]["slow_clients"]
          for n in ("dtcatgard_Sx", "R")}
    r_zero = eq["R"]["value"] == 0      # R alarms on no window of the slow clients in any run: delta_b* >= 0 always
    left = c["W5"]["not_tested"]
    L += ["", f"**W5**: {'подтверждена' if c['W5']['confirmed'] else 'не подтверждена'}"
          + (f"; не проверялись: {', '.join(left)}, а W5 требует обеих групп." if left
             else " (форма группы (б) введена до вскрытия, отклонение 3)."), ""]
    L.append("Как объявлено (группа (б) с границей 0, Холм на две группы, правило «обе»): "
             + (f"p группы (б) {db['p']:.4g}, по Холму {db['p_holm']:.4g}; " if db["tested"] else "группа (б) не проверялась; ")
             + f"W5 {'подтверждена' if dc['confirmed'] else 'не подтверждена'}"
             + (" (у R 0 % окон группы (б), разность в ней не бывает меньше 0, и объявленная форма подтвердиться не может)."
                if r_zero and db["tested"] else "."))
    if sb["tested"]:
        L.append(f"Описательно, группа (б) с границей +5 п. п., как −5 п. п. у W4: 95-й процентиль разности "
                 f"{pp(sb['upper_one_sided_95'])} п. п., {'ниже' if sb['below_desc'] else 'не ниже'} границы.")
    L += [f"Доли окон медленных законных клиентов с тревогой при равной фактической FPR 1 %: двойник с S "
          f"{pp(eq['dtcatgard_Sx']['value'])} % [{pp(eq['dtcatgard_Sx']['lo'])}; {pp(eq['dtcatgard_Sx']['hi'])}], набор R "
          f"{pp(eq['R']['value'])} % [{pp(eq['R']['lo'])}; {pp(eq['R']['hi'])}]."
          + (" У R 0 % окон, поэтому группа (б) ограничивает сверху собственную долю тревог двойника на этих клиентах."
             if r_zero else ""), ""]
    d = o["descriptive"]
    L += ["## W6: правило ансамбля на свежей серии (описательно)", ""]
    for b, groups in d["W6"].items():
        for g, r in groups.items():
            L += [f"{b}, {g}: выбрано на валидации — **{r['selected']}**.", "",
                  "| Строка | Уровень | " + " | ".join(C.ATTACK_KINDS) + " | FPR все | FPR чистые | толпы | медл. клиенты |",
                  "|---|---|" + "---|" * (len(C.ATTACK_KINDS) + 4)]
            for n, row in r["rows"].items():
                for lv, x in row["levels"].items():
                    L.append(f"| {n} | {lv} | " + " | ".join(pp(x["kinds"][k]["value"]) for k in C.ATTACK_KINDS)
                             + f" | {pp(x['fpr_all']['value'])} | {pp(x['fpr_clean']['value'])} | {pp(x['loads']['crowds']['value'])}"
                             f" | {pp(x['loads']['slow_clients']['value'])} |")
            for k in ("DDoS:sht_slowread", C.SLOW_HTTP):
                x = r[f"selected_minus_mean|{k}"]
                L.append("" if x.get("same_rule") else
                         f"\nВыбранное минус среднее, {k}, FPR 0,1 %: {pp(x['delta'])} п. п. [{pp(x['lo'])}; {pp(x['hi'])}].")
            L.append("")
    L += ["## W7: нарушение политики от изменения таблицы (описательно)", "",
          f"Ожидание: {d['W7']['expectation']}.", "",
          "| Ветвь | Модель | Уровень | Вид | Эпизодов | Найдено, % | Медиана, с | p95, с | Перед изменением, % | Первое окно, % |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for b, t in d["W7"]["tables"].items():
        for name, lvs in t.items():
            for lv, ks in lvs.items():
                for k, r in ks.items():
                    sv = lambda x: "—" if x is None else f"{x:.2f}"   # noqa: E731
                    L.append(f"| {b} | {name} | {lv} | {k.split(':')[1]} | {r['episodes']} | {pp(r['found']['value'])} | "
                             f"{sv(r['delay_median_s']['value'])} | {sv(r['delay_p95_s']['value'])} | {pp(r['before']['value'])} | "
                             f"{pp(r['first']['value'])} |")
    if d["W7"]["above_10pct"]:
        L += ["", "Доля эпизодов с тревогой на окне перед изменением выше 10 % (нужен разбор по записям): "
              + "; ".join(d["W7"]["above_10pct"]) + "."]
    L += ["", "## Детекторы по ветвям: FPR 1 % по валидации и равная фактическая FPR 1 % (описательно)", ""]
    for b, bd in d["branches"].items():
        L += [f"### {b}: прогонов {bd['runs']}, окон {bd['windows']}, чистых нормальных {bd['clean_normal_windows']}", "",
              "| Детектор | Уровень | " + " | ".join(k.split(":")[1] for k in C.ATTACK_KINDS) + " | FPR все | FPR чистые | "
              + " | ".join(C.LOADS) + " | тревог в час |", "|---|---|" + "---|" * (len(C.ATTACK_KINDS) + 3 + len(C.LOADS))]
        for n, row in bd["detectors"].items():
            for lv in (LV1, C.EQ, "x" + LV1, "b" + LV1):
                if lv not in row["levels"]:
                    continue
                x = row["levels"][lv]
                aph = x["alarms_per_hour"]
                L.append(f"| {n} | {lv} | " + " | ".join(pp(x["kinds"][k]["value"]) for k in C.ATTACK_KINDS)
                         + f" | {pp(x['fpr_all']['value'])} | {pp(x['fpr_clean']['value'])} | "
                         + " | ".join(pp(x["loads"][f]["value"]) for f in C.LOADS)
                         + f" | {'—' if aph is None or aph != aph else f'{aph:.1f}'} |")
        L.append("")
    L += ["## W3-W5 описательно: разности, п. п. [95 %]", "", "| Ветвь | Сравнение | Группа | Разность |", "|---|---|---|---|"]
    cell = lambda x: f"{pp(x.get('delta'))} [{pp(x.get('lo'))}; {pp(x.get('hi'))}]"   # noqa: E731
    for b, ks in d["W3_descriptive"].items():
        for k, row in ks.items():
            for name, x in row.items():
                L.append(f"| {b} | W3 {name} | {k.split(':')[1]} | {cell(x)} |")
    for b, row in d["W4_descriptive"].items():
        for name, x in row.items():
            L.append(f"| {b} | W4 {name} (5-й проц. {pp(x['lower_one_sided_95'])}) | http_flood | {cell(x)} |")
    for b, groups in d["W5_descriptive"].items():
        for g, row in groups.items():
            for name in ("eq1", "val", "noS_eq1"):
                if name in row:
                    L.append(f"| {b} | W5 {row['model']} − R, {name} | {g} | {cell(row[name])} |")
    L += ["", "## D1: вред по G1 по ветвям (доля эпизодов, %)", "", "| Ветвь | " + " | ".join(C.SERVICE_KINDS) + " |",
          "|---|" + "---|" * len(C.SERVICE_KINDS)]
    for b, x in d["D1"].items():
        L.append(f"| {b} | " + " | ".join(f"{pp(x['harm'][k]['share'])} ({x['harm'][k]['harm']}/{x['harm'][k]['episodes']})"
                                          for k in C.SERVICE_KINDS) + " |")
    L += ["", "## D9: насыщение толп по ветвям (основное определение)", "",
          "| Ветвь | " + " | ".join(C.CROWDS) + " |", "|---|" + "---|" * len(C.CROWDS)]
    for b, x in d["D9"].items():
        L.append(f"| {b} | " + " | ".join(f"{x['crowds'][f]['main']}/{x['crowds'][f]['total']}" for f in C.CROWDS) + " |")
    L += ["", "## D8: цена агента и сборщика, % ядра (медиана [мин; макс])", "", "| Ветвь | агент | сборщик |", "|---|---|---|"]
    for b, x in d["D8"].items():
        f = lambda r: "—" if r["median_pct"] is None else f"{r['median_pct']:.2f} [{r['min_pct']:.2f}; {r['max_pct']:.2f}]"  # noqa: E731
        L.append(f"| {b} | {f(x['agent'])} | {f(x['collector'])} |")
    L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=C.N_BOOT)
    ap.add_argument("--predictions", default=None, help="default results/article_d2/o1/predictions")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--check-only", action="store_true", help="verify the inputs against the freeze, compute nothing")
    a = ap.parse_args()
    fz = C.load_json(C.FREEZE)
    verify(fz)
    if a.check_only:
        print("evaluation inputs: checks passed")
        return 0
    if a.boot != C.N_BOOT and not a.out_dir:
        raise SystemExit(f"the summary of the experiment is computed with {C.N_BOOT} replicates")
    out_json = C.out_path(C.SUMMARY, a.out_dir)
    if out_json.exists():
        raise SystemExit(f"{out_json} exists: the series is opened once")
    rt, mt = C.load_json(fz["rule_thresholds"]["file"]), C.load_json(fz["model_thresholds"]["file"])
    w6 = dict(a=C.load_json(fz["w6_a"]["file"]), b=C.load_json(fz["w6_b"]["file"]))
    pred = Path(a.predictions) if a.predictions else C.absp(C.PRED)
    t0 = time.time()
    brs = {b: load_branch(b, fz, rt, mt, w6, pred) for b in C.BRANCHES}
    rng = np.random.default_rng(C.BOOT_SEED)
    res = dict(confirmatory=confirmatory(brs, rng, a.boot))
    res["descriptive"] = descriptive(brs, rng, a.boot)
    res.update(boot=a.boot, protocol=C.PROTOCOL, created=time.strftime("%Y-%m-%d %H:%M:%S %z"),
               freeze_sha256=C.sha256(C.absp(C.FREEZE)), seconds=round(time.time() - t0, 1),
               flood_feature=rt["flood"], n_ap_runs=int(len(brs["AP"].w.runs)),
               n_ap_planned=C.load_json(fz["power_check"]["file"])["n_ap"])
    C.write_json(out_json, res)
    md = report(res)
    out_json.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
