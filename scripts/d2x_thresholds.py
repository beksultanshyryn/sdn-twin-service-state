"""Thresholds of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, section 6),
development data only (written before the freeze, recorded in its manifest).

rules   -> results/article_d2/o1/rule_thresholds.json (needs only the data sets; scripts/d2x_power.py uses the same code):
  * AP, AE, NG: the rules on one feature of channel S (score of a window: the largest value of the feature over the
    hosts at its last tick, masked values as 0; [П] 1 (б)) No. 2 svc_reading and No. 8 svc_last_recv_ms, and the
    descriptive No. 3 and "No. 4 and No. 8" (host-wise, each feature at its own quantile): the 0.99 (level FPR 1 %)
    and 0.999 (0.1 %) quantiles of the scores on the normal windows of the 8 validation runs of d2xdev;
  * the flood rule: the feature of channel S with the largest share of the HTTP-flood windows of validation (d2xdev)
    above its 0.99 quantile, ties to the smaller number; all 14 printed; its thresholds as above;
  * the rule set R = {No. 2, No. 8, flood feature}: an alarm when any threshold is exceeded; its actual FPR on
    validation;
  * B: the frozen thresholds of d2rdevu of post hoc wave 1 (p01b -> thresholds.d2rdevu.rules.{n2,n3,n8,n4_and_n8}),
    checked against the values printed in the protocol (No. 2 above 1.0 and No. 8 above 1790 ms at FPR 1 %, 8.0 and
    2951.3 ms at 0.1 %); the flood feature (chosen on d2xdev) gets the quantiles of its score on the normal windows of
    the 14 validation runs of d2rdevu, as p01b took the quantiles of the other rules there.
models  -> results/article_d2/o1/model_thresholds.json (after the training and after scripts/d2x_apply.py --target dev):
  * new models (dtcatgard_Sx, dtcatgard_noSx), per seed: FPR 1 % and 0.1 % on the normal windows of the 8 validation
    runs of d2xdev (measures.val_thresholds on that part of val_predictions.csv; AP, AE, NG) and of the 14 earlier
    validation runs (B, descriptive);
  * frozen models of the fourth study (dtcatgard_Sr, dtcatgard_noSr), per seed: their own thresholds (all of their
    val_predictions.csv, as published) and the thresholds of d2xdev (their predictions on the 8 validation runs of
    d2xdev, results/article_d2/o1/dev_predictions; row "transfer", D5).

    PYTHONPATH=src python scripts/d2x_thresholds.py rules|models [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run without DTCG_SERVICE and DTCG_DROP_FEATURES (the data sets keep the group Service apart)")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2x_common as C  # noqa: E402
from dt_catgard.article.measures import val_thresholds  # noqa: E402

PRINTED_TOL = {"n2": 0.05, "n8": 0.05}      # the protocol prints 1.0, 8.0, 1790, 2951.3


def rule_block(ds: C.Light, ends: np.ndarray, flood_no: int) -> dict:
    """Thresholds of every rule at both levels on the normal windows of `ends`, with the actual FPR there."""
    normal = ds.labels[ends] == 0
    out = {}
    rules = dict(C.FEATURE_RULES, flood=(flood_no,))
    scores = {n: C.rule_score(ds, ends, n) for n in sorted({n for nos in rules.values() for n in nos})}
    for name, nos in rules.items():
        r = dict(numbers=list(nos), features=[C.feature_of(n) for n in nos])
        for lv in C.LEVELS:
            t = [C.quantile_thresholds(scores[n], normal)[lv] for n in nos]
            thr = t[0] if len(t) == 1 else t
            hit = C.rule_alarm(ds, ends, name, thr) if len(nos) == 2 else scores[nos[0]] > thr
            r[C.lv_key(lv)] = dict(threshold=thr, val_fpr=float(hit[normal].mean()))
        out[name] = r
    for lv in C.LEVELS:                       # R: any of No. 2, No. 8, flood above its threshold
        hit = np.zeros(len(ends), bool)
        for name in ("n2", "n8", "flood"):
            hit |= scores[rules[name][0]] > out[name][C.lv_key(lv)]["threshold"]
        out.setdefault("R", dict(members=["n2", "n8", "flood"]))[C.lv_key(lv)] = dict(val_fpr=float(hit[normal].mean()))
    return out


def b_block(flood_no: int) -> dict:
    """B: the frozen thresholds of d2rdevu (p01b), the flood feature's quantiles on the validation of d2rdevu."""
    p = C.load_json(C.P01B)["thresholds"]["d2rdevu"]["rules"]
    out = {}
    for name in C.FEATURE_RULES:
        r = dict(numbers=list(C.FEATURE_RULES[name]), source=f"p01b -> thresholds.d2rdevu.rules.{name}")
        for lv, key in ((0.01, "fpr1"), (0.001, "fpr01")):
            r[C.lv_key(lv)] = dict(threshold=p[name][key]["threshold"], val_fpr=p[name][key].get("val_fpr"))
        out[name] = r
    for name, printed in C.B_RULES_PRINTED.items():
        for lv, v in printed.items():
            got = float(out[name][C.lv_key(lv)]["threshold"])
            if abs(got - v) > PRINTED_TOL[name]:
                raise SystemExit(f"p01b {name} {lv}: {got} differs from the protocol's {v}")
    ds = C.load_light(C.OLD_UNION)
    ends = C.ends_of_runs(ds, C.VAL_RUNS_OLD)
    normal = ds.labels[ends] == 0
    q = C.quantile_thresholds(C.rule_score(ds, ends, flood_no), normal)
    out["flood"] = dict(numbers=[flood_no], features=[C.feature_of(flood_no)],
                        source="quantiles on the normal windows of the 14 validation runs of d2rdevu",
                        val_normal_windows=int(normal.sum()), dataset_fingerprint_meta=ds.meta.get("fingerprint"),
                        **{C.lv_key(lv): dict(threshold=t) for lv, t in q.items()})
    return out


def rules(out_dir) -> dict:
    ds = C.load_light(C.DEV_SET)
    ends = C.ends_of_runs(ds, C.VAL_RUNS_X)
    flood_no, table = C.flood_selection(ds, ends)
    res = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol=C.PROTOCOL,
               dev_set=dict(dir=C.DEV_SET, fingerprint=ds.meta.get("fingerprint"),
                            ticks_sha256=C.sha256(C.absp(C.DEV_SET) / "ticks.npz")),
               val_runs=list(C.VAL_RUNS_X), val_windows=int(len(ends)), val_normal_windows=int((ds.labels[ends] == 0).sum()),
               flood=dict(number=flood_no, feature=C.feature_of(flood_no), table=table,
                          rule="largest share of the HTTP-flood windows of validation above the feature's 0.99 quantile of "
                               "the normal windows of validation; ties to the smaller number"),
               AP=rule_block(ds, ends, flood_no))
    res["AE"] = res["NG"] = "AP"               # the thresholds of d2xdev hold for AP, AE and NG (section 6.3)
    res["B"] = b_block(flood_no)
    res["p01b"] = dict(file=C.P01B, sha256=C.sha256(C.P01B))
    res["old_union"] = dict(dir=C.OLD_UNION, ticks_sha256=C.sha256(C.absp(C.OLD_UNION) / "ticks.npz"))
    p = C.out_path(C.RULE_THRESHOLDS, out_dir)
    C.write_json(p, res)
    print(f"{p}: flood feature No. {flood_no} {C.feature_of(flood_no)}")
    for r in table:
        print(f"  No. {r['number']:2d} {r['feature']:18s} q99 {r['threshold_q99']:.6g}  share of HTTP-flood windows above "
              f"{100 * r['share']:.2f} %")
    return res


def seed_rows(val: pd.DataFrame, names: dict) -> dict:
    """Thresholds of one seed on the two parts of its validation predictions."""
    nm = val["run"].map(names)
    out = {}
    for part, runs in (("d2xdev", C.VAL_RUNS_X), ("old14", C.VAL_RUNS_OLD)):
        v = val[nm.isin(runs).to_numpy()]
        if set(v["run"].map(names)) != set(runs):
            raise SystemExit(f"validation predictions without every run of {part}")
        out[part] = dict({C.lv_key(k): t for k, t in val_thresholds(v).items()}, normal_windows=int((v["y_true"] == 0).sum()))
    return out


def models(out_dir) -> dict:
    union = C.load_light(C.UNION, service=False)
    names = C.run_name_map(union)
    res = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %z"), protocol=C.PROTOCOL,
               union=dict(dir=C.UNION, fingerprint=union.meta.get("fingerprint")), models={})
    for g, (d, _service) in C.NEW_GROUPS.items():
        rows = []
        for k in range(C.NEW_SEEDS):
            vp = C.absp(d) / f"seed_{k:02d}" / "val_predictions.csv"
            if not vp.exists():
                raise SystemExit(f"missing {vp}: train first (scripts/d2x_train.py)")
            rows.append(dict(seed=k, val=str(Path(d) / f"seed_{k:02d}" / "val_predictions.csv"), val_sha256=C.sha256(vp),
                             **seed_rows(pd.read_csv(vp), names)))
        res["models"][g] = rows
    dev = C.load_light(C.DEV_SET, service=False)
    dev_ends = C.ends_of_runs(dev, C.VAL_RUNS_X)
    man = C.load_json(C.FROZEN_MANIFEST)["models"]
    for g in C.FROZEN_GROUPS:
        rows = []
        for k, e in enumerate(man[g]):
            own = pd.read_csv(C.absp(e["val"]))
            if C.sha256(C.absp(e["val"])) != e["val_sha256"]:
                raise SystemExit(f"{e['val']}: sha256 differs from the manifest 7c80880")
            dp = C.absp(C.DEV_PRED) / g / f"{k:02d}.npz"
            if not dp.exists():
                raise SystemExit(f"missing {dp}: scripts/d2x_apply.py --target dev first")
            z = np.load(dp, allow_pickle=False)
            df = pd.DataFrame({c: z[c] for c in ("id", "run", "y_true", "p_0")}).sort_values("id", kind="stable")
            if not np.array_equal(df["id"].to_numpy(), np.sort(dev_ends)):
                raise SystemExit(f"{dp}: other windows than the 8 validation runs of d2xdev")
            rows.append(dict(seed=k, own={C.lv_key(x): t for x, t in val_thresholds(own).items()},
                             own_normal_windows=int((own["y_true"] == 0).sum()), val=e["val"], val_sha256=e["val_sha256"],
                             d2xdev={C.lv_key(x): t for x, t in val_thresholds(df).items()},
                             d2xdev_normal_windows=int((df["y_true"] == 0).sum()),
                             dev_pred=str(Path(C.DEV_PRED) / g / f"{k:02d}.npz"), dev_pred_sha256=C.sha256(dp)))
        res["models"][g] = rows
    p = C.out_path(C.MODEL_THRESHOLDS, out_dir)
    C.write_json(p, res)
    print(f"{p}: thresholds of {sum(len(v) for v in res['models'].values())} models")
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("rules", "models"))
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    (rules if a.part == "rules" else models)(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
