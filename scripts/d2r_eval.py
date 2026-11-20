"""Evaluation of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md, section 4), run once
by scripts/d2r_open.sh after the models were applied (scripts/d2r_apply.py) and the rules computed on d2rfresh.
Functions of scripts/d2_eval.py and d2u_eval.py (run matrices, two-level bootstrap, Holm, flash-crowd windows).

Thresholds: each model's FPR-1 % and 0.1 % thresholds on its own validation predictions (normal windows, flash crowds
included); the matched-cost threshold of a new model and seed, and of the ensemble of a new variant (mean of 1 - p_0 over
its seeds): the smallest threshold with at most 10 % of the flash-crowd windows of validation (both training shapes)
above it. Order, numpy default_rng(0), 10 000 replicates:
  R1  ensembles at the matched cost, with S minus without S, share of the windows of slow HTTP, slow POST, slow read;
      bootstrap over the runs (the ensembles are fixed); one-sided, Holm over the three, alpha 0.05; confirmed when all
      three are.
  R2  only when R1 is confirmed: flash-crowd windows of the three shapes at FPR 1 %, models with S minus without S per
      seed, two-level bootstrap; confirmed when the 95th percentile of delta* is below +10 p.p.
  R3  flash-crowd windows at FPR 1 %, the new model with S minus the model with S of the flash series, two-level
      bootstrap, one-sided (delta < 0), alpha 0.05.
then the descriptive measures.

    PYTHONPATH=src python scripts/d2r_eval.py [--boot 10000]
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
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
import d2_eval as E  # noqa: E402
import d2u_eval as U  # noqa: E402
from d2r_common import DATASET, FLASH_SHAPES, FRESH, TRAIN_SHAPES, flash_masks, matched_threshold  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from, val_thresholds  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.schema import VARIANTS  # noqa: E402

NEW = ["dtcatgard_Sr", "dtcatgard_noSr", "dtcatgard_Sr_notime"]
OLD_F = ["dtcatgard_Sf", "dtcatgard_noSf"]
R1_KINDS = {"slow_http": ["DDoS:slow_http"], "slow_post": ["DDoS:slow_post"], "slow_read": ["DDoS:slow_read"]}
KINDS = dict(R1_KINDS, http_flood=["DDoS:http_flood"], reflection_np=["DDoS:reflection_np"],
             pulse_feint=["DDoS:pulse_feint"], mimic_flood=["DDoS:mimic_flood"])
RULES = ["rule_s_val"]
NI_MARGIN, CAP = 0.10, 0.10
LEVELS = (0.01, 0.001, "matched")


def frame(z) -> pd.DataFrame:
    return pd.DataFrame({c: z[c] for c in E.COLS}).sort_values("id", kind="stable").reset_index(drop=True)


def val_flash(val: pd.DataFrame, dataset_dir: Path) -> np.ndarray:
    return flash_masks(val, dataset_dir, TRAIN_SHAPES)["all"]


def verify(fz: dict) -> None:
    """The data sets and the scenario logs that the thresholds and the flash masks read, against the freeze manifest."""
    from d2_freeze import sha256
    for name, d in fz["datasets"].items():
        for f, h in d["files"].items():
            if sha256(TREE / d["dir"] / f) != h:
                raise SystemExit(f"{d['dir']}/{f}: sha256 differs from the freeze manifest")
    for rd, h in fz["scenario_sha256"].items():
        if sha256(Path(rd) / "scenario.jsonl") != h:
            raise SystemExit(f"{rd}/scenario.jsonl: sha256 differs from the freeze manifest")
    for key in ("rule_thresholds", "bases_thresholds"):
        if sha256(TREE / fz[key]["file"]) != fz[key]["sha256"]:
            raise SystemExit(f"{fz[key]['file']}: sha256 differs from the freeze manifest")

    def edir(e):
        return Path(e["dir"]) if Path(e["dir"]).is_absolute() else TREE / e["dir"]

    def check_val(e):
        vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
        if sha256(vp) != e["val_sha256"]:
            raise SystemExit(f"{vp}: sha256 differs from its manifest")
    for lst in fz["models"].values():
        for e in lst:
            check_val(e)
    for ref in fz["references"].values():
        if sha256(TREE / ref["file"]) != ref["sha256"]:
            raise SystemExit(f"{ref['file']}: sha256 differs from the freeze manifest")
        for g, lst in json.load(open(TREE / ref["file"]))["models"].items():
            for k, e in enumerate(lst):
                check_val(e)
                if sha256(edir(e) / "record.json") != ref["record_sha256"][g][k]:
                    raise SystemExit(f"{edir(e) / 'record.json'}: sha256 differs from the freeze manifest")


def load(fz: dict, pred_dir: Path):
    """preds {group: [frame per seed]}, thr {group: [{level: threshold}]}, val {group: [validation frame]}."""
    entries = dict(fz["models"])
    for ref in fz["references"].values():
        entries.update(json.load(open(TREE / ref["file"]))["models"])
    order = NEW + OLD_F + [g for g in E.MODEL_GROUPS if g in entries]
    dev = TREE / "data" / DATASET
    preds, thr, vals = {}, {}, {}
    for g in order:
        if not (pred_dir / g).is_dir():
            raise SystemExit(f"{g}: no predictions in {pred_dir}")
        preds[g], thr[g], vals[g] = [], [], []
        for k, e in enumerate(entries[g]):
            preds[g].append(frame(np.load(pred_dir / g / f"{k:02d}.npz", allow_pickle=False)))
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            v = pd.read_csv(vp)
            t = dict(val_thresholds(v))
            if g in NEW:
                t["matched"] = matched_threshold(1.0 - v["p_0"].to_numpy()[val_flash(v, dev)], CAP)
            thr[g].append(t)
            vals[g].append(v)
    for b in E.BASES:
        preds[b] = [frame(np.load(pred_dir / b / "00.npz", allow_pickle=False))]
        thr[b] = [{lv: float(fz["bases_thresholds"]["values"][b][str(lv)]) for lv in (0.01, 0.001)}]
    rv = fz["rule_thresholds"]["values"]
    preds["rule_s_val"] = [frame(np.load(pred_dir / "rule_s_val" / "00.npz", allow_pickle=False))]
    thr["rule_s_val"] = [{0.01: rv["fpr1"], 0.001: rv["fpr01"], "matched": rv["matched"]}]
    ids = preds["dtcatgard_Sr"][0]["id"].to_numpy()
    for g, lst in preds.items():
        for df in lst:
            if not np.array_equal(df["id"].to_numpy(), ids):
                raise SystemExit(f"{g}: other windows than dtcatgard_Sr")
    return preds, thr, vals


def ensemble(dfs: list, vals: list, dev: Path):
    """The ensemble of a variant: mean p_0 over its seeds, on the fresh windows and on validation; its thresholds."""
    e = dfs[0].copy()
    probs = [f"p_{c}" for c in range(5)]
    for c in probs:
        e[c] = np.mean([d[c].to_numpy() for d in dfs], axis=0)
    e["y_pred"] = np.argmax(e[probs].to_numpy(), axis=1)
    v0 = vals[0].sort_values("id", kind="stable").reset_index(drop=True)
    vs = [v.sort_values("id", kind="stable").reset_index(drop=True) for v in vals]
    for v in vs:
        if not np.array_equal(v["id"].to_numpy(), v0["id"].to_numpy()):
            raise SystemExit("validation windows differ between seeds")
    ve = v0.copy()
    ve["p_0"] = np.mean([v["p_0"].to_numpy() for v in vs], axis=0)
    t = dict(val_thresholds(ve))
    t["matched"] = matched_threshold(1.0 - ve["p_0"].to_numpy()[val_flash(ve, dev)], CAP)
    return e, t


def measures(preds, thr, df0, runs, groups, rng, n_boot):
    block, label = blocks_of(df0)
    nb = len(label)
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    run_of_block = np.searchsorted(runs, df0["run"].to_numpy()[first])
    rr = rng.integers(0, len(runs), (n_boot, len(runs)))
    counts = np.zeros((n_boot, len(runs)))
    np.add.at(counts, (np.repeat(np.arange(n_boot), len(runs)), rr.ravel()), 1.0)
    W, ones, table = counts[:, run_of_block], np.ones((1, nb)), {}
    for g in groups:
        st = [block_stats(df, block, nb, {lv: t[lv] for lv in (0.01, 0.001)}) for df, t in zip(preds[g], thr[g])]
        reps_s, pts = [measures_from(s, W) for s in st], [measures_from(s, ones) for s in st]
        sd = rng.integers(0, len(st), (n_boot, len(st)))
        table[g] = {}
        for m in E.MEASURES:
            R = np.stack([r[m] for r in reps_s], axis=1)
            v = np.take_along_axis(R, sd, axis=1).mean(axis=1)
            table[g][m] = dict(value=float(np.nanmean([p[m][0] for p in pts])), lo=float(np.nanpercentile(v, 2.5)),
                               hi=float(np.nanpercentile(v, 97.5)), seeds=len(st))
    return table


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", default="results/article_d2/random/freeze/manifest.json")
    ap.add_argument("--predictions", default="results/article_d2/random/predictions")
    ap.add_argument("--out", default="results/article_d2/random")
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--check-only", action="store_true", help="verify the inputs against the freeze, compute nothing")
    a = ap.parse_args()
    fz = json.load(open(TREE / a.freeze))
    verify(fz)
    if a.check_only:
        print("evaluation inputs: checks passed")
        return 0
    preds, thr, vals = load(fz, TREE / a.predictions)
    dev = TREE / "data" / DATASET
    for var in ("Sr", "noSr", "Sr_notime"):
        g = f"dtcatgard_{var}"
        e, t = ensemble(preds[g], vals[g], dev)
        preds[f"ens_{var}"], thr[f"ens_{var}"] = [e], [t]
    df0 = preds["dtcatgard_Sr"][0]
    runs = np.unique(df0["run"].to_numpy())
    fm = flash_masks(df0, TREE / FRESH, FLASH_SHAPES)
    rng = np.random.default_rng(0)
    # R1
    r1, ps = {}, {}
    for v, kinds in R1_KINDS.items():
        point, reps, n = E.compare(E.run_matrix(preds["ens_Sr"], thr["ens_Sr"], kinds, "matched", runs),
                                   E.run_matrix(preds["ens_noSr"], thr["ens_noSr"], kinds, "matched", runs), rng, a.boot)
        ps[v] = (1 + int((reps <= 0).sum())) / (1 + a.boot)
        r1[v] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), p=ps[v], runs=n)
    ph = E.holm(ps)
    for v in r1:
        r1[v].update(p_holm=ph[v], confirmed=bool(ph[v] < 0.05))
    r1_ok = all(r["confirmed"] for r in r1.values())
    # R2 (counted in any case to keep the order of the random numbers; judged only when R1 is confirmed)
    point, reps, n = E.compare(U.flash_matrix(preds["dtcatgard_Sr"], thr["dtcatgard_Sr"], fm["all"], runs),
                               U.flash_matrix(preds["dtcatgard_noSr"], thr["dtcatgard_noSr"], fm["all"], runs), rng, a.boot)
    up = float(np.percentile(reps, 95))
    r2 = dict(delta=point, upper_one_sided_95=up, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)),
              margin=NI_MARGIN, runs=n, flash_windows=int(fm["all"].sum()), tested=r1_ok,
              confirmed=bool(r1_ok and up < NI_MARGIN))
    # R3
    point, reps, n = E.compare(U.flash_matrix(preds["dtcatgard_Sr"], thr["dtcatgard_Sr"], fm["all"], runs),
                               U.flash_matrix(preds["dtcatgard_Sf"], thr["dtcatgard_Sf"], fm["all"], runs), rng, a.boot)
    p3 = (1 + int((reps >= 0).sum())) / (1 + a.boot)
    r3 = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), p=p3, runs=n,
              confirmed=bool(p3 < 0.05))
    # descriptive
    groups = [g for g in NEW + ["ens_Sr", "ens_noSr", "ens_Sr_notime"] + OLD_F + E.MODEL_GROUPS + E.BASES + RULES
              if g in preds]
    flash = {s: {g: E.single(U.flash_matrix(preds[g], thr[g], fm[s], runs), rng, a.boot) for g in groups}
             for s in FLASH_SHAPES + ("all",)}
    per_kind = {}
    for g in groups:
        per_kind[g] = {}
        levels = LEVELS if all("matched" in t for t in thr[g]) else (0.01, 0.001)
        for lv in levels:
            per_kind[g][str(lv)] = {k: E.single(E.run_matrix(preds[g], thr[g], ks, lv, runs), rng, a.boot)
                                    for k, ks in KINDS.items()}
    def diff(g1, g0, ks, lv):
        pt, reps, n = E.compare(E.run_matrix(preds[g1], thr[g1], ks, lv, runs),
                                E.run_matrix(preds[g0], thr[g0], ks, lv, runs), rng, a.boot)
        return dict(delta=pt, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), runs=n)
    r1_seed = {v: diff("dtcatgard_Sr", "dtcatgard_noSr", ks, "matched") for v, ks in R1_KINDS.items()}
    http_gain = {"per_seed_fpr1": diff("dtcatgard_Sr", "dtcatgard_noSr", KINDS["http_flood"], 0.01),
                 "ensemble_matched": diff("ens_Sr", "ens_noSr", KINDS["http_flood"], "matched")}
    table = measures(preds, thr, df0, runs, [g for g in groups if g not in RULES], rng, a.boot)
    ds = TickDataset.load(str(TREE / FRESH))
    b = json.loads((TREE / FRESH / "d2_build.json").read_text())
    pres = list(b["present"].values())
    res = dict(R1=r1, R1_confirmed=r1_ok, R2=r2, R3=r3, R1_per_seed=r1_seed, http_flood_gain=http_gain, flash_alarms=flash,
               per_kind=per_kind, table=table, ensemble_thresholds={g: thr[g][0] for g in ("ens_Sr", "ens_noSr",
                                                                                           "ens_Sr_notime")},
               visibility=U.visibility(ds, KINDS), runs=int(len(runs)), windows=int(len(df0)), boot=a.boot,
               service_present=dict(min=float(min(pres)), mean=float(np.mean(pres)), runs=len(pres)))
    od = TREE / a.out
    od.mkdir(parents=True, exist_ok=True)
    (od / "summary.json").write_text(json.dumps(res, indent=1, default=float) + "\n", encoding="utf-8")
    (od / "summary.md").write_text(report(res), encoding="utf-8")
    print(report(res))
    return 0


def report(o: dict) -> str:
    pp = lambda x: "—" if x is None else f"{100 * x:.1f}"   # noqa: E731
    yes = lambda b: "да" if b else "нет"                     # noqa: E731
    r2 = o["R2"]
    L = ["# Статья Д2, серия с флеш-толпами в случайных местах: итоги", "",
         f"`d2rfresh`: прогонов {o['runs']}, окон {o['windows']}, окон флеш-толп {r2['flash_windows']}; бутстреп {o['boot']} "
         "повторов. Новые модели — `dtcatgard_Sr`, `dtcatgard_noSr` (10 seed), абляция `dtcatgard_Sr_notime` (5 seed); "
         "ансамбли — средняя по seed оценка.", "",
         "## R1 (главная): равная цена, ансамбль с S минус без S", "",
         "| Вид | Прогонов | Разность, п. п. | 95 % интервал | p | p по Холму | Подтверждён |", "|---|---|---|---|---|---|---|"]
    for v, r in o["R1"].items():
        L.append(f"| {v} | {r['runs']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | {r['p']:.4f} | {r['p_holm']:.4f} | "
                 f"{yes(r['confirmed'])} |")
    L += ["", f"**R1**: {'подтверждена' if o['R1_confirmed'] else 'не подтверждена'}.", "",
          "## R2: флеш-толпы трёх форм, «не хуже» на 10 п. п. (FPR 1 %, посеменно)", "",
          f"Разность {pp(r2['delta'])} п. п. [{pp(r2['lo'])}; {pp(r2['hi'])}], верхняя граница одностороннего 95 % интервала "
          f"{pp(r2['upper_one_sided_95'])} п. п.: **" + ("подтверждена" if r2["confirmed"] else
                                                          ("не подтверждена" if r2["tested"] else
                                                           "не проверялась (R1 не подтверждена)")) + "**.", "",
          "## R3: новая модель с S против модели с S серии F, флеш-толпы (FPR 1 %)", "",
          f"Разность {pp(o['R3']['delta'])} п. п. [{pp(o['R3']['lo'])}; {pp(o['R3']['hi'])}], p = {o['R3']['p']:.4f}: "
          f"**{'подтверждена' if o['R3']['confirmed'] else 'не подтверждена'}**.", "",
          "## Описательно: R1 посеменно (равная цена) и выигрыш S на HTTP-флуде", "",          "| Сравнение | Разность, п. п. | 95 % интервал |", "|---|---|---|"]
    for v, r in o["R1_per_seed"].items():
        L.append(f"| R1 посеменно, {v} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] |")
    for key, name in (("per_seed_fpr1", "HTTP-флуд, посеменно, FPR 1 %"), ("ensemble_matched", "HTTP-флуд, ансамбли, равная цена")):
        r = o["http_flood_gain"][key]
        L.append(f"| {name} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] |")
    L += ["", "## Описательно: тревоги на флеш-толпах по формам и найденные окна (FPR 1 %)", "",
          "| Модель | плотная | с половины | реалистичная | все | " + " | ".join(KINDS) + " |",
          "|---|---|---|---|---|" + "---|" * len(KINDS)]
    fa = o["flash_alarms"]
    for g in o["per_kind"]:
        L.append(f"| {g} | " + " | ".join(pp(fa[s][g]["value"]) for s in FLASH_SHAPES + ("all",)) + " | "
                 + " | ".join(pp(o["per_kind"][g]["0.01"][k]["value"]) for k in KINDS) + " |")
    L += ["", "Равная цена (порог по валидации, не больше 10 % тревог на флеш-толпах валидации):", "",
          "| Модель | " + " | ".join(KINDS) + " |", "|---|" + "---|" * len(KINDS)]
    for g, d in o["per_kind"].items():
        if "matched" in d:
            L.append(f"| {g} | " + " | ".join(pp(d["matched"][k]["value"]) for k in KINDS) + " |")
    L += ["", "| Модель | macro-F1 | TPR 1 % | FPR 1 % | TPR 0,1 % | FPR 0,1 % | тревог в час |", "|---|---|---|---|---|---|---|"]
    for g, t in o["table"].items():
        L.append(f"| {g} | {'—' if g in E.BASES else pp(t['macro_f1']['value'])} | {pp(t['tpr_at_fpr1']['value'])} | "
                 f"{pp(t['fpr_at_fpr1']['value'])} | {pp(t['tpr_at_fpr0.1']['value'])} | {pp(t['fpr_at_fpr0.1']['value'])} | "
                 f"{t['alarms_per_hour']['value']:.1f} |")
    sp = o["service_present"]
    L += ["", f"Такты со всей группой «Сервис» у всех хостов: от {pp(sp['min'])} % по {sp['runs']} прогонам."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
