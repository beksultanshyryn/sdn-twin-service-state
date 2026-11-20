"""Evaluation of the D2 series with unseen variants (docs/article_d2/protocol_unseen.md, sections 5 and 7), run once by
scripts/d2u_open.sh after the frozen models were applied (scripts/d2u_apply.py) and the bases computed
(scripts/d2_bases.py --apply) on d2u and d2s. Functions of scripts/d2_eval.py (run measure, two-level bootstrap, Holm).

Measure of a run: the mean over the seeds of a model of the share of a group's windows in the run whose score
1 - p(normal) is above the seed's frozen threshold of FPR 1 %. Two-level bootstrap: runs with replacement, then the
seeds of each model with replacement; 10 000 replicates; numpy default_rng(0), drawn in this order: U1 slow POST, U1
slow read (the variants of the Holm family, freeze 2), U2, then the descriptive measures of d2u and of d2s.
  U1: delta > 0 per variant, p = (1 + #{delta* <= 0}) / (1 + replicates), Holm, alpha 0.05.
  U2: windows of the flash crowd (last tick inside its interval, from the scenario log); the difference of the share
      called an attack, with S minus without S; confirmed when the 95th percentile of delta* is below +10 p.p.

    PYTHONPATH=src python scripts/d2u_eval.py [--boot 10000]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if os.environ.get("DTCG_SERVICE"):
    raise SystemExit("run the evaluation without DTCG_SERVICE")
TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
import d2_eval as E  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from, val_thresholds  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.schema import NORMAL, SERVICE_FEATURE_NAMES, VARIANTS  # noqa: E402

U_GROUPS = {"slow_post": ["DDoS:slow_post"], "slow_read": ["DDoS:slow_read"], "reflection_np": ["DDoS:reflection_np"],
            "pulse_feint": ["DDoS:pulse_feint"], "slow_http": ["DDoS:slow_http"]}
S_GROUPS = E.KIND_GROUPS
NI_MARGIN = 0.10


def load(models: dict, fz: dict, pred_dir: Path):
    """Predictions of every model group present (on d2s the boosting and the autoencoder are absent: deviation 3)."""
    preds, thr = {}, {}
    for g in E.MODEL_GROUPS:
        if not (pred_dir / g).is_dir():
            continue
        preds[g], thr[g] = [], []
        for k, e in enumerate(models["models"][g]):
            z = np.load(pred_dir / g / f"{k:02d}.npz", allow_pickle=False)
            preds[g].append(pd.DataFrame({c: z[c] for c in E.COLS}).sort_values("id", kind="stable").reset_index(drop=True))
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            thr[g].append(val_thresholds(pd.read_csv(vp)))
    bthr = fz["bases_thresholds"]["values"]
    for b in E.BASES:
        z = np.load(pred_dir / b / "00.npz", allow_pickle=False)
        preds[b] = [pd.DataFrame({c: z[c] for c in E.COLS}).sort_values("id", kind="stable").reset_index(drop=True)]
        thr[b] = [{lv: float(bthr[b][str(lv)]) for lv in E.LEVELS}]
    ids = preds["dtcatgard_S"][0]["id"].to_numpy()
    for g, lst in preds.items():
        for df in lst:
            if not np.array_equal(df["id"].to_numpy(), ids):
                raise SystemExit(f"{g}: other windows than dtcatgard_S")
    return preds, thr


def flash_mask(ds: TickDataset, df0: pd.DataFrame) -> np.ndarray:
    """Window ends whose last tick lies inside a flash crowd of their run (flash_start ... flash_end)."""
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    run, tick = df0["run"].to_numpy(), df0["tick"].to_numpy().astype(np.float64)
    mask = np.zeros(len(df0), bool)
    for k, rd in enumerate(ds.meta["run_dirs"]):
        ev = [json.loads(x) for x in open(Path(rd) / "scenario.jsonl", encoding="utf-8") if x.strip()]
        t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
        starts = [float(e["t"]) for e in ev if e["event"] == "flash_start"]
        ends = [float(e["t"]) for e in ev if e["event"] == "flash_end"]
        sel = run == run_ids[k]
        t_end = t0 + (tick[sel] + 1.0) * 0.1
        inside = np.zeros(sel.sum(), bool)
        for a, b in zip(starts, ends):
            inside |= (t_end >= a) & (t_end < b)
        mask[sel] = inside
    return mask


def flash_matrix(dfs, thrs, mask, runs, level=0.01):
    out = np.full((len(dfs), len(runs)), np.nan)
    size = int(runs.max()) + 1
    for s, (df, t) in enumerate(zip(dfs, thrs)):
        run = df["run"].to_numpy()
        hit = (1.0 - df["p_0"].to_numpy()) > t[level]
        num = np.bincount(run[mask], weights=hit[mask], minlength=size)[runs]
        den = np.bincount(run[mask], minlength=size)[runs]
        out[s] = np.where(den > 0, num / np.maximum(den, 1), np.nan)
    return out


def groups_of(preds):
    return [g for g in E.MODEL_GROUPS + E.BASES if g in preds]


def measures_table(preds, thr, df0, runs, rng, n_boot):
    block, label = blocks_of(df0)
    nb = len(label)
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    run_of_block = np.searchsorted(runs, df0["run"].to_numpy()[first])
    rr = rng.integers(0, len(runs), (n_boot, len(runs)))
    counts = np.zeros((n_boot, len(runs)))
    np.add.at(counts, (np.repeat(np.arange(n_boot), len(runs)), rr.ravel()), 1.0)
    W, ones, table = counts[:, run_of_block], np.ones((1, nb)), {}
    for g in groups_of(preds):
        st = [block_stats(df, block, nb, t) for df, t in zip(preds[g], thr[g])]
        reps_s, pts = [measures_from(s, W) for s in st], [measures_from(s, ones) for s in st]
        sd = rng.integers(0, len(st), (n_boot, len(st)))
        table[g] = {}
        for m in E.MEASURES:
            R = np.stack([r[m] for r in reps_s], axis=1)
            v = np.take_along_axis(R, sd, axis=1).mean(axis=1)
            table[g][m] = dict(value=float(np.nanmean([p[m][0] for p in pts])), lo=float(np.nanpercentile(v, 2.5)),
                               hi=float(np.nanpercentile(v, 97.5)), seeds=len(st))
    return table


def visibility(ds: TickDataset, groups: dict) -> dict:
    from sklearn.metrics import roc_auc_score
    names = ds.meta["node_names"]
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    pos = {g: {j: [] for j in range(len(SERVICE_FEATURE_NAMES))} for g in groups}
    neg = {g: {j: [] for j in range(len(SERVICE_FEATURE_NAMES))} for g in groups}
    for k, rd in enumerate(ds.meta["run_dirs"]):
        rows = np.flatnonzero(ds.run_id == run_ids[k])
        ev = [json.loads(x) for x in open(Path(rd) / "scenario.jsonl", encoding="utf-8") if x.strip()]
        t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
        ends = {e["id"]: float(e["t"]) for e in ev if e["event"] == "attack_end"}
        t_end = t0 + (ds.tick[rows].astype(np.float64) + 1.0) * 0.1
        normal = rows[ds.labels[rows] == NORMAL]
        for e in ev:
            if e["event"] != "attack_start" or e.get("class") != "DDoS" or e.get("victim") not in names:
                continue
            kind = f"DDoS:{(e.get('params') or {}).get('kind')}"
            g = next((g for g, ks in groups.items() if kind in ks), None)
            if g is None or e["id"] not in ends:
                continue
            h = names.index(e["victim"])
            inside = rows[(t_end >= float(e["t"])) & (t_end < ends[e["id"]])]
            for j in range(len(SERVICE_FEATURE_NAMES)):
                pos[g][j].append(ds.service_x[inside, h, j][ds.service_mask[inside, h, j]])
                neg[g][j].append(ds.service_x[normal, h, j][ds.service_mask[normal, h, j]])
    out = {}
    for g in groups:
        out[g] = {}
        for j, f in enumerate(SERVICE_FEATURE_NAMES):
            p = np.concatenate(pos[g][j]) if pos[g][j] else np.array([])
            n = np.concatenate(neg[g][j]) if neg[g][j] else np.array([])
            out[g][f] = (None if not len(p) or not len(n) else
                         float(roc_auc_score(np.r_[np.ones(len(p)), np.zeros(len(n))], np.r_[p, n])))
    return out


def per_kind(preds, thr, runs, groups, rng, n_boot):
    out = {g: {"1": {}, "0.1": {}} for g in groups_of(preds)}
    for g in out:
        for lv, tag in zip(E.LEVELS, ("1", "0.1")):
            for kname in VARIANTS[1:]:
                out[g][tag][kname] = E.single(E.run_matrix(preds[g], thr[g], [kname], lv, runs), rng, n_boot)
            for gname, ks in groups.items():
                out[g][tag][gname] = E.single(E.run_matrix(preds[g], thr[g], ks, lv, runs), rng, n_boot)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="results/article_d2/freeze/manifest.json")
    ap.add_argument("--freeze", default="results/article_d2/unseen/freeze/manifest.json")
    ap.add_argument("--predictions", default="results/article_d2/unseen/predictions")
    ap.add_argument("--out", default="results/article_d2/unseen")
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    models, fz = json.load(open(TREE / a.models)), json.load(open(TREE / a.freeze))
    rng = np.random.default_rng(0)
    res = {}
    # d2u: U1, U2 (confirmatory, in the declared order), then descriptive
    preds, thr = load(models, fz, TREE / a.predictions / "d2u")
    df0 = preds["dtcatgard_S"][0]
    runs = np.unique(df0["run"].to_numpy())
    mat = lambda g, kinds, lv=0.01: E.run_matrix(preds[g], thr[g], kinds, lv, runs)   # noqa: E731
    u1, ps = {}, {}
    for v in ("slow_post", "slow_read"):
        if v not in fz["u1_variants"]:
            continue
        point, reps, n = E.compare(mat("dtcatgard_S", U_GROUPS[v]), mat("dtcatgard_noS", U_GROUPS[v]), rng, a.boot)
        ps[v] = (1 + int((reps <= 0).sum())) / (1 + a.boot)
        u1[v] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), p=ps[v], runs=n)
    ph = E.holm(ps)
    for v in u1:
        u1[v].update(p_holm=ph[v], confirmed=bool(ph[v] < 0.05))
    ds_u = TickDataset.load(str(TREE / fz["datasets"]["d2u"]["dir"]))
    fm = flash_mask(ds_u, df0)
    point, reps, n = E.compare(flash_matrix(preds["dtcatgard_S"], thr["dtcatgard_S"], fm, runs),
                               flash_matrix(preds["dtcatgard_noS"], thr["dtcatgard_noS"], fm, runs), rng, a.boot)
    u2 = dict(delta=point, upper_one_sided_95=float(np.percentile(reps, 95)), lo=float(np.percentile(reps, 2.5)),
              hi=float(np.percentile(reps, 97.5)), margin=NI_MARGIN, runs=n, flash_windows=int(fm.sum()),
              confirmed=bool(np.percentile(reps, 95) < NI_MARGIN))
    res["d2u"] = dict(U1=u1, U2=u2, runs=int(len(runs)), windows=int(len(df0)),
                      table=measures_table(preds, thr, df0, runs, rng, a.boot),
                      per_kind=per_kind(preds, thr, runs, U_GROUPS, rng, a.boot),
                      flash_alarms={g: E.single(flash_matrix(preds[g], thr[g], fm, runs), rng, a.boot)
                                    for g in groups_of(preds)},
                      episodes_per_kind={g: E.episodes_per_kind(preds[g]) for g in groups_of(preds)},
                      visibility=visibility(ds_u, U_GROUPS))
    # d2s (10 x 50, transfer): descriptive
    preds, thr = load(models, fz, TREE / a.predictions / "d2s")
    df0 = preds["dtcatgard_S"][0]
    runs = np.unique(df0["run"].to_numpy())
    diffs = {}
    for g in ("slow_http", "http_flood", "floods"):
        point, reps, n = E.compare(E.run_matrix(preds["dtcatgard_S"], thr["dtcatgard_S"], S_GROUPS[g], 0.01, runs),
                                   E.run_matrix(preds["dtcatgard_noS"], thr["dtcatgard_noS"], S_GROUPS[g], 0.01, runs),
                                   rng, a.boot)
        diffs[g] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), runs=n)
    ds_s = TickDataset.load(str(TREE / fz["datasets"]["d2s"]["dir"]))
    res["d2s"] = dict(differences=diffs, runs=int(len(runs)), windows=int(len(df0)),
                      table=measures_table(preds, thr, df0, runs, rng, a.boot),
                      per_kind=per_kind(preds, thr, runs, S_GROUPS, rng, a.boot),
                      visibility=visibility(ds_s, S_GROUPS))
    for name in ("d2u", "d2s"):
        b = json.loads((TREE / fz["datasets"][name]["dir"] / "d2_build.json").read_text())
        pres = list(b["present"].values())
        res[name]["service_present"] = dict(min=float(min(pres)), mean=float(np.mean(pres)), runs=len(pres))
    res.update(boot=a.boot, u1_family=fz["u1_variants"])
    od = TREE / a.out
    od.mkdir(parents=True, exist_ok=True)
    (od / "summary.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    (od / "summary.md").write_text(report(res), encoding="utf-8")
    print(report(res))
    return 0


def report(o: dict) -> str:
    pp = lambda x: "—" if x is None else f"{100 * x:.1f}"   # noqa: E731
    yes = lambda b: "да" if b else "нет"                     # noqa: E731
    u, s = o["d2u"], o["d2s"]
    L = ["# Статья Д2, серия с невиданными вариантами: итоги", "",
         f"`d2u`: прогонов {u['runs']}, окон {u['windows']}; `d2s` (10 × 50): прогонов {s['runs']}, окон {s['windows']}; "
         f"бутстреп {o['boot']} повторов (прогоны, затем seed). Семейство U1: {', '.join(o['u1_family'])}.", "",
         "## U1 (главная): доля найденных окон при FPR 1 %, DT-CATGARD с S минус без S", "",
         "| Вариант | Прогонов | Разность, п. п. | 95 % интервал | p | p по Холму | Подтверждён |", "|---|---|---|---|---|---|---|"]
    for v, r in u["U1"].items():
        L.append(f"| {v} | {r['runs']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | {r['p']:.4f} | {r['p_holm']:.4f} | "
                 f"{yes(r['confirmed'])} |")
    u2 = u["U2"]
    L += ["", f"**U1**: {'подтверждена' if u['U1'] and all(r['confirmed'] for r in u['U1'].values()) and len(u['U1']) == 2 else 'не подтверждена'} "
          "(подтверждена, если подтверждены оба варианта).", "",
          "## U2 (специфичность): флеш-толпа, «не хуже» на 10 п. п.", "",
          f"Окон флеш-толпы {u2['flash_windows']}, прогонов {u2['runs']}. Разность доли окон с тревогой (с S минус без S) "
          f"{pp(u2['delta'])} п. п., верхняя граница одностороннего 95 % интервала {pp(u2['upper_one_sided_95'])} п. п. "
          f"(граница +{pp(u2['margin'])}): **{'подтверждена' if u2['confirmed'] else 'не подтверждена'}**.", "",
          "## Описательно, `d2u`: доля найденных окон по вариантам, FPR 1 %", "",
          "| Модель | " + " | ".join(U_GROUPS) + " | тревоги на флеш-толпе |", "|---|" + "---|" * (len(U_GROUPS) + 1)]
    for g, t in u["per_kind"].items():
        L.append(f"| {g} | " + " | ".join(pp(t["1"][k]["value"]) for k in U_GROUPS) + f" | {pp(u['flash_alarms'][g]['value'])} |")
    L += ["", "## Описательно, `d2s` (10 × 50, перенос моделей fig3_1)", "",
          "| Группа | Прогонов | Разность с S минус без S, п. п. | 95 % интервал |", "|---|---|---|---|"]
    for g, r in s["differences"].items():
        L.append(f"| {g} | {r['runs']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] |")
    L += ["", "| Модель | macro-F1 `d2u` | macro-F1 `d2s` | TPR 1 % `d2s` | FPR 1 % `d2s` |", "|---|---|---|---|---|"]
    for g in u["table"]:
        tu, ts = u["table"][g], s["table"].get(g)
        if ts is None:      # not applied to 10 x 50 (deviation 3)
            L.append(f"| {g} | {pp(tu['macro_f1']['value'])} | не применяется | — | — |")
            continue
        L.append(f"| {g} | {'—' if g in E.BASES else pp(tu['macro_f1']['value'])} | {'—' if g in E.BASES else pp(ts['macro_f1']['value'])} | "
                 f"{pp(ts['tpr_at_fpr1']['value'])} | {pp(ts['fpr_at_fpr1']['value'])} |")
    L += ["", "## Видимость канала S, `d2u` (AUC по отсчётам жертвы)", "",
          "| Признак | " + " | ".join(U_GROUPS) + " |", "|---|" + "---|" * len(U_GROUPS)]
    for f in SERVICE_FEATURE_NAMES:
        L.append(f"| {f} | " + " | ".join("—" if u["visibility"][g][f] is None else f"{u['visibility'][g][f]:.3f}" for g in U_GROUPS) + " |")
    L += ["", f"Такты со всей группой «Сервис» у всех хостов: `d2u` от {pp(u['service_present']['min'])} %, "
          f"`d2s` от {pp(s['service_present']['min'])} %."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
