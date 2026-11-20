"""Evaluation of article D2 on the fresh series (docs/article_d2/protocol_series.md, sections 5 and 7), run once by
scripts/d2_open.sh after the models were applied (scripts/d2_apply.py) and the bases computed (scripts/d2_bases.py
--apply). It reads the predictions, the validation predictions of every model (its thresholds), the bases' thresholds
and, for the visibility of channel S and the share of ticks with it, the fresh data set.

Kind groups: slow_http, http_flood, floods (DDoS:syn, syn_spoof, udp, udp_fixed, icmp, windows pooled), reflection,
pulse. Measure of a run: the mean over the seeds of a model of the share of the group's windows in the run whose score
1 - p(normal) is above the seed's threshold of FPR 1 %; runs without the group are skipped. Two-level bootstrap: runs of
the fresh series with replacement, then the seeds of each model with replacement (independently for the two models of
a comparison); 10 000 replicates; numpy default_rng(0), drawn in this order: S1 slow_http, S1 http_flood, S5, then the
descriptive measures.
  S1: delta > 0 for each kind; p = (1 + #{delta* <= 0}) / (1 + replicates); Holm over the two kinds at 0.05.
  S5: confirmed when the 5th percentile of delta* is above -5 p.p.
Descriptive (two-sided 95 % percentile intervals): the general measures (article.measures
block_stats / measures_from, block weights = multiplicity of the block's run in the run draw) for every model group and
base; TPR per kind at FPR 1 % and 0.1 %; episodes detected per kind (point, mean over seeds); S2-S4 tables; visibility
of channel S (AUC of each feature: the victim's ticks in the episodes of a kind group against the same host's normal
ticks of the same runs); the share of ticks with the whole group present.

    PYTHONPATH=src python scripts/d2_eval.py [--boot 10000]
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
from dt_catgard.article.measures import block_stats, blocks_of, measures_from, val_thresholds  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.schema import NORMAL, SERVICE_FEATURE_NAMES, VARIANTS  # noqa: E402

KIND_GROUPS = {"slow_http": ["DDoS:slow_http"], "http_flood": ["DDoS:http_flood"],
               "floods": ["DDoS:syn", "DDoS:syn_spoof", "DDoS:udp", "DDoS:udp_fixed", "DDoS:icmp"],
               "reflection": ["DDoS:reflection"], "pulse": ["DDoS:pulse"]}
MODEL_GROUPS = ["dtcatgard_S", "dtcatgard_noS", "lowo_S", "lowo_noS", "hgb_S", "hgb_noS", "ae_S", "article"]
BASES = ["rule_s", "rule_refl", "binding"]
MEASURES = ["macro_f1", "mcc", "tpr_at_fpr1", "fpr_at_fpr1", "tpr_at_fpr0.1", "fpr_at_fpr0.1", "episodes_detected_half",
            "episodes_detected_any", "delay_median_s", "delay_p95_s", "alarms_per_hour"]
LEVELS = (0.01, 0.001)
COLS = ("id", "run", "tick", "y_true", "y_pred", "p_0", "p_1", "p_2", "p_3", "p_4", "variant")
NI_MARGIN = 0.05


def kind_idx(names):
    return [VARIANTS.index(n) for n in names]


def load(man: dict, pred_dir: Path):
    preds, thr = {}, {}
    for g in MODEL_GROUPS:
        preds[g], thr[g] = [], []
        for k, e in enumerate(man["models"][g]):
            z = np.load(pred_dir / g / f"{k:02d}.npz", allow_pickle=False)
            preds[g].append(pd.DataFrame({c: z[c] for c in COLS}).sort_values("id", kind="stable").reset_index(drop=True))
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            thr[g].append(val_thresholds(pd.read_csv(vp)))
    bthr = man["bases_thresholds"]["values"]
    for b in BASES:
        z = np.load(pred_dir / b / "00.npz", allow_pickle=False)
        preds[b] = [pd.DataFrame({c: z[c] for c in COLS}).sort_values("id", kind="stable").reset_index(drop=True)]
        thr[b] = [{lv: float(bthr[b][str(lv)]) for lv in LEVELS}]
    ids = preds["dtcatgard_S"][0]["id"].to_numpy()
    for g, lst in preds.items():
        for df in lst:
            if not np.array_equal(df["id"].to_numpy(), ids):
                raise SystemExit(f"{g}: other windows than dtcatgard_S")
    return preds, thr


def run_matrix(dfs, thrs, kinds, level, runs):
    """(seeds, runs) share of the windows of the kinds detected at the threshold of the level; NaN without them."""
    out = np.full((len(dfs), len(runs)), np.nan)
    ki = kind_idx(kinds)
    size = int(runs.max()) + 1
    for s, (df, t) in enumerate(zip(dfs, thrs)):
        y, v, run = df["y_true"].to_numpy(), df["variant"].to_numpy(), df["run"].to_numpy()
        sel = (y != NORMAL) & np.isin(v, ki)
        hit = (1.0 - df["p_0"].to_numpy()) > t[level]
        num = np.bincount(run[sel], weights=hit[sel], minlength=size)[runs]
        den = np.bincount(run[sel], minlength=size)[runs]
        out[s] = np.where(den > 0, num / np.maximum(den, 1), np.nan)
    return out


def boot_mean(M: np.ndarray, rr: np.ndarray, sd: np.ndarray) -> np.ndarray:
    """Per replicate: the mean over the drawn seeds sd (B, S) of the mean over the drawn runs rr (B, R) of M (S, R)."""
    rm = M[:, rr].mean(axis=2).T
    return np.take_along_axis(rm, sd, axis=1).mean(axis=1)


def draws(rng, n_runs, n_boot, seed_counts):
    rr = rng.integers(0, n_runs, (n_boot, n_runs))
    return rr, [rng.integers(0, s, (n_boot, s)) for s in seed_counts]


def compare(A, B, rng, n_boot):
    ok = ~np.isnan(A[0]) & ~np.isnan(B[0])
    A, B = A[:, ok], B[:, ok]
    rr, (sa, sb) = draws(rng, A.shape[1], n_boot, (A.shape[0], B.shape[0]))
    reps = boot_mean(A, rr, sa) - boot_mean(B, rr, sb)
    point = float(np.mean(A.mean(axis=0) - B.mean(axis=0)))
    return point, reps, int(ok.sum())


def single(M, rng, n_boot):
    ok = ~np.isnan(M[0])
    M = M[:, ok]
    if not ok.any():
        return dict(value=None, lo=None, hi=None, runs=0)
    rr, (sd,) = draws(rng, M.shape[1], n_boot, (M.shape[0],))
    reps = boot_mean(M, rr, sd)
    return dict(value=float(M.mean()), lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)),
                runs=int(ok.sum()))


def holm(ps: dict) -> dict:
    order = sorted(ps, key=ps.get)
    m, out, run = len(ps), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


def episodes_per_kind(dfs):
    """{kind: share of its episodes (blocks) with at least half of the windows called an attack}, mean over seeds."""
    acc = {}
    for df in dfs:
        block, _ = blocks_of(df)
        called = (df["y_pred"].to_numpy() != NORMAL).astype(float)
        share = np.bincount(block, weights=called) / np.bincount(block)
        y, v = df["y_true"].to_numpy(), df["variant"].to_numpy()
        for kv in np.unique(v[y != NORMAL]):
            b = np.unique(block[(v == kv) & (y != NORMAL)])
            acc.setdefault(VARIANTS[int(kv)], []).append(float(np.mean(share[b] >= 0.5)))
    return {k: float(np.mean(x)) for k, x in acc.items()}


def visibility(ds: TickDataset) -> dict:
    from sklearn.metrics import roc_auc_score
    names = ds.meta["node_names"]
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    pos = {g: {j: [] for j in range(len(SERVICE_FEATURE_NAMES))} for g in KIND_GROUPS}
    neg = {g: {j: [] for j in range(len(SERVICE_FEATURE_NAMES))} for g in KIND_GROUPS}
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
            g = next((g for g, ks in KIND_GROUPS.items() if kind in ks), None)
            if g is None or e["id"] not in ends:
                continue
            h = names.index(e["victim"])
            inside = rows[(t_end >= float(e["t"])) & (t_end < ends[e["id"]])]
            for j in range(len(SERVICE_FEATURE_NAMES)):
                m_in, m_n = ds.service_mask[inside, h, j], ds.service_mask[normal, h, j]
                pos[g][j].append(ds.service_x[inside, h, j][m_in])
                neg[g][j].append(ds.service_x[normal, h, j][m_n])
    out = {}
    for g in KIND_GROUPS:
        out[g] = {}
        for j, f in enumerate(SERVICE_FEATURE_NAMES):
            p = np.concatenate(pos[g][j]) if pos[g][j] else np.array([])
            n = np.concatenate(neg[g][j]) if neg[g][j] else np.array([])
            out[g][f] = (None if not len(p) or not len(n) else
                         float(roc_auc_score(np.r_[np.ones(len(p)), np.zeros(len(n))], np.r_[p, n])))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="results/article_d2/freeze/manifest.json")
    ap.add_argument("--predictions", default="results/article_d2/fresh/predictions")
    ap.add_argument("--dataset", default="d2fresh")
    ap.add_argument("--out", default="results/article_d2/fresh")
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    man = json.load(open(TREE / a.manifest))
    preds, thr = load(man, TREE / a.predictions)
    df0 = preds["dtcatgard_S"][0]
    runs = np.unique(df0["run"].to_numpy())
    rng = np.random.default_rng(0)
    mat = lambda g, kinds, lv=0.01: run_matrix(preds[g], thr[g], kinds, lv, runs)   # noqa: E731

    # S1 and S5 (confirmatory), in the declared order
    s1, ps = {}, {}
    for g in ("slow_http", "http_flood"):
        point, reps, n = compare(mat("dtcatgard_S", KIND_GROUPS[g]), mat("dtcatgard_noS", KIND_GROUPS[g]), rng, a.boot)
        ps[g] = (1 + int((reps <= 0).sum())) / (1 + a.boot)
        s1[g] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), p=ps[g], runs=n)
    ph = holm(ps)
    for g in s1:
        s1[g].update(p_holm=ph[g], confirmed=bool(ph[g] < 0.05))
    point, reps, n = compare(mat("dtcatgard_S", KIND_GROUPS["floods"]), mat("dtcatgard_noS", KIND_GROUPS["floods"]),
                             rng, a.boot)
    s5 = dict(delta=point, lower_one_sided_95=float(np.percentile(reps, 5)), lo=float(np.percentile(reps, 2.5)),
              hi=float(np.percentile(reps, 97.5)), margin=-NI_MARGIN, runs=n,
              confirmed=bool(np.percentile(reps, 5) > -NI_MARGIN))

    # descriptive: measures of the article with run-level block weights
    block, label = blocks_of(df0)
    nb = len(label)
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    run_of_block = np.searchsorted(runs, df0["run"].to_numpy()[first])
    rr = rng.integers(0, len(runs), (a.boot, len(runs)))
    counts = np.zeros((a.boot, len(runs)))
    np.add.at(counts, (np.repeat(np.arange(a.boot), len(runs)), rr.ravel()), 1.0)
    W = counts[:, run_of_block]
    ones = np.ones((1, nb))
    table = {}
    for g in MODEL_GROUPS + BASES:
        st = [block_stats(df, block, nb, t) for df, t in zip(preds[g], thr[g])]
        reps_s = [measures_from(s, W) for s in st]
        pts = [measures_from(s, ones) for s in st]
        sd = rng.integers(0, len(st), (a.boot, len(st)))
        table[g] = {}
        for m in MEASURES:
            R = np.stack([r[m] for r in reps_s], axis=1)
            v = np.take_along_axis(R, sd, axis=1).mean(axis=1)
            table[g][m] = dict(value=float(np.nanmean([p[m][0] for p in pts])), lo=float(np.nanpercentile(v, 2.5)),
                               hi=float(np.nanpercentile(v, 97.5)), seeds=len(st))
    per_kind = {g: {lv: {} for lv in ("1", "0.1")} for g in MODEL_GROUPS + BASES}
    for g in MODEL_GROUPS + BASES:
        for lv, tag in zip(LEVELS, ("1", "0.1")):
            for kname in VARIANTS[1:]:
                per_kind[g][tag][kname] = single(mat(g, [kname], lv), rng, a.boot)
            for gname, ks in KIND_GROUPS.items():
                per_kind[g][tag][gname] = single(mat(g, ks, lv), rng, a.boot)
    episodes = {g: episodes_per_kind(preds[g]) for g in MODEL_GROUPS + BASES}

    ds = TickDataset.load(str(TREE / man["datasets"][a.dataset]["dir"]))
    vis = visibility(ds)
    build = json.loads((TREE / man["datasets"][a.dataset]["dir"] / "d2_build.json").read_text())
    pres = list(build["present"].values())
    out = dict(S1=s1, S5=s5, table=table, per_kind=per_kind, episodes_per_kind=episodes, visibility=vis,
               service_present=dict(min=float(min(pres)), mean=float(np.mean(pres)), runs=len(pres)),
               runs=int(len(runs)), boot=a.boot, windows=int(len(df0)))
    od = TREE / a.out
    od.mkdir(parents=True, exist_ok=True)
    (od / "summary.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    (od / "summary.md").write_text(report(out), encoding="utf-8")
    print(report(out))
    return 0


def report(o: dict) -> str:
    pp = lambda x: "—" if x is None else f"{100 * x:.1f}"   # noqa: E731
    yes = lambda b: "да" if b else "нет"                     # noqa: E731
    L = ["# Статья Д2: свежая серия, итоги", "",
         f"Прогонов {o['runs']}, окон {o['windows']}, бутстреп {o['boot']} повторов (прогоны, затем seed).", "",
         "## S1 (главная): доля найденных окон при FPR 1 %, DT-CATGARD с S минус без S", "",
         "| Вид | Прогонов | Разность, п. п. | 95 % интервал | p | p по Холму | Подтверждена |", "|---|---|---|---|---|---|---|"]
    for g, r in o["S1"].items():
        L.append(f"| {g} | {r['runs']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | {r['p']:.4f} | "
                 f"{r['p_holm']:.4f} | {yes(r['confirmed'])} |")
    s5 = o["S5"]
    L += ["", f"**S1**: {'подтверждена' if all(r['confirmed'] for r in o['S1'].values()) else 'не подтверждена'} "
          "(подтверждена, если подтверждены оба вида).", "",
          "## S5 (контроль): флуды, «не хуже» на 5 п. п.", "",
          f"Разность {pp(s5['delta'])} п. п., нижняя граница одностороннего 95 % интервала {pp(s5['lower_one_sided_95'])} п. п. "
          f"(граница {pp(s5['margin'])}), прогонов {s5['runs']}: **{'подтверждена' if s5['confirmed'] else 'не подтверждена'}**.", "",
          "## Описательно: общие меры", "",
          "| Модель | macro-F1 | TPR 1 % | FPR 1 % | TPR 0,1 % | FPR 0,1 % | эпизоды (половина) | тревог в час |",
          "|---|---|---|---|---|---|---|---|"]
    for g, t in o["table"].items():
        f = lambda m: f"{pp(t[m]['value'])} [{pp(t[m]['lo'])}; {pp(t[m]['hi'])}]"   # noqa: E731
        L.append(f"| {g} | {f('macro_f1') if g not in BASES else '—'} | {f('tpr_at_fpr1')} | {pp(t['fpr_at_fpr1']['value'])} | "
                 f"{f('tpr_at_fpr0.1')} | {pp(t['fpr_at_fpr0.1']['value'])} | {pp(t['episodes_detected_half']['value'])} | "
                 f"{t['alarms_per_hour']['value']:.1f} |")
    L += ["", "## Описательно: доля найденных окон по группам видов, FPR 1 %", "",
          "| Модель | " + " | ".join(KIND_GROUPS) + " |", "|---|" + "---|" * len(KIND_GROUPS)]
    for g, t in o["per_kind"].items():
        L.append(f"| {g} | " + " | ".join(pp(t["1"][k]["value"]) for k in KIND_GROUPS) + " |")
    L += ["", "S2 — slow_http и http_flood у `ae_S`, `lowo_S`, `lowo_noS`; S3 — reflection у `dtcatgard_S`, "
          "`dtcatgard_noS`, `rule_refl`, `binding`; S4 — pulse у `lowo_S` и `lowo_noS` (таблица выше, интервалы и эпизоды — "
          "`summary.json`).", "", "## Видимость канала S (AUC по отсчётам жертвы)", "",
          "| Признак | " + " | ".join(KIND_GROUPS) + " |", "|---|" + "---|" * len(KIND_GROUPS)]
    for f in SERVICE_FEATURE_NAMES:
        L.append(f"| {f} | " + " | ".join("—" if o["visibility"][g][f] is None else f"{o['visibility'][g][f]:.3f}"
                                           for g in KIND_GROUPS) + " |")
    sp = o["service_present"]
    L += ["", f"Такты, где у всех хостов есть вся группа «Сервис»: от {pp(sp['min'])} % до среднего {pp(sp['mean'])} % "
          f"по {sp['runs']} прогонам."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
