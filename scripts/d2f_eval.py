"""Evaluation of the D2 series with flash crowds in training (docs/article_d2/protocol_flash.md, section 4), run once by
scripts/d2f_open.sh after the models were applied (scripts/d2f_apply.py) and the bases computed on d2ffresh. Functions of
scripts/d2_eval.py and d2u_eval.py (run measure, two-level bootstrap, Holm, flash-crowd windows).

Groups: the new models dtcatgard_Sf and dtcatgard_noSf (trained with flash crowds), the frozen groups of the D2 series and
the bases. Measure of a run: the mean over the seeds of the share of a group's windows above the seed's frozen threshold of
FPR 1 %. Two-level bootstrap, 10 000 replicates, numpy default_rng(0), in this order: F1, F2 (slow HTTP, HTTP flood, slow
POST, slow read), then the descriptive measures.
  F1: windows of the flash crowds of both shapes; the difference of the share called an attack, Sf minus noSf;
      confirmed when the 95th percentile of delta* is below +10 p.p.
  F2: delta > 0 per kind, Sf minus noSf, p = (1 + #{delta* <= 0}) / (1 + replicates), Holm over the four, alpha 0.05.

    PYTHONPATH=src python scripts/d2f_eval.py [--boot 10000]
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
import d2u_eval as U  # noqa: E402
from dt_catgard.article.measures import block_stats, blocks_of, measures_from, val_thresholds  # noqa: E402
from dt_catgard.data.store import TickDataset  # noqa: E402
from dt_catgard.schema import VARIANTS  # noqa: E402

NEW = ["dtcatgard_Sf", "dtcatgard_noSf"]
F2_KINDS = {"slow_http": ["DDoS:slow_http"], "http_flood": ["DDoS:http_flood"], "slow_post": ["DDoS:slow_post"],
            "slow_read": ["DDoS:slow_read"]}
GROUPS_K = dict(F2_KINDS, reflection_np=["DDoS:reflection_np"], pulse_feint=["DDoS:pulse_feint"])
NI_MARGIN = 0.10


def load(fz: dict, pred_dir: Path):
    entries = dict(fz["models"])
    entries.update(json.load(open(TREE / fz["reference_models"]["file"]))["models"])
    order = NEW + [g for g in E.MODEL_GROUPS if g in entries]
    preds, thr = {}, {}
    for g in order:
        if not (pred_dir / g).is_dir():     # code review 08.11: every group is applied to d2ffresh, none is skipped
            raise SystemExit(f"{g}: no predictions in {pred_dir}")
        preds[g], thr[g] = [], []
        for k, e in enumerate(entries[g]):
            z = np.load(pred_dir / g / f"{k:02d}.npz", allow_pickle=False)
            preds[g].append(pd.DataFrame({c: z[c] for c in E.COLS}).sort_values("id", kind="stable").reset_index(drop=True))
            vp = Path(e["val"]) if Path(e["val"]).is_absolute() else TREE / e["val"]
            thr[g].append(val_thresholds(pd.read_csv(vp)))
    bthr = fz["bases_thresholds"]["values"]
    for b in E.BASES:
        z = np.load(pred_dir / b / "00.npz", allow_pickle=False)
        preds[b] = [pd.DataFrame({c: z[c] for c in E.COLS}).sort_values("id", kind="stable").reset_index(drop=True)]
        thr[b] = [{lv: float(bthr[b][str(lv)]) for lv in E.LEVELS}]
    ids = preds["dtcatgard_Sf"][0]["id"].to_numpy()
    for g, lst in preds.items():
        for df in lst:
            if not np.array_equal(df["id"].to_numpy(), ids):
                raise SystemExit(f"{g}: other windows than dtcatgard_Sf")
    return preds, thr


def flash_masks(ds: TickDataset, df0: pd.DataFrame) -> dict:
    """{shape: window mask} for flash_crowd, flash_half and both together (flash_start ... the next flash_end)."""
    run_ids = list(dict.fromkeys(ds.run_id.tolist()))
    run, tick = df0["run"].to_numpy(), df0["tick"].to_numpy().astype(np.float64)
    out = {"flash_crowd": np.zeros(len(df0), bool), "flash_half": np.zeros(len(df0), bool)}
    for k, rd in enumerate(ds.meta["run_dirs"]):
        ev = sorted((json.loads(x) for x in open(Path(rd) / "scenario.jsonl", encoding="utf-8") if x.strip()),
                    key=lambda e: e["t"])
        t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
        sel = run == run_ids[k]
        te = t0 + (tick[sel] + 1.0) * 0.1
        start = None
        for e in ev:
            if e["event"] == "flash_start":
                start = e
            elif e["event"] == "flash_end" and start is not None:
                shape = (start.get("params") or {}).get("kind", "flash_crowd")
                m = out.setdefault(shape, np.zeros(len(df0), bool))
                inside = (te >= float(start["t"])) & (te < float(e["t"]))
                cur = m[sel]
                m[sel] = cur | inside
                start = None
    out["both"] = out["flash_crowd"] | out["flash_half"]
    return out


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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", default="results/article_d2/flash/freeze/manifest.json")
    ap.add_argument("--predictions", default="results/article_d2/flash/predictions")
    ap.add_argument("--out", default="results/article_d2/flash")
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    fz = json.load(open(TREE / a.freeze))
    preds, thr = load(fz, TREE / a.predictions)
    groups = [g for g in NEW + E.MODEL_GROUPS + E.BASES if g in preds]
    df0 = preds["dtcatgard_Sf"][0]
    runs = np.unique(df0["run"].to_numpy())
    ds = TickDataset.load(str(TREE / fz["datasets"]["d2ffresh"]["dir"]))
    fm = flash_masks(ds, df0)
    rng = np.random.default_rng(0)
    point, reps, n = E.compare(U.flash_matrix(preds["dtcatgard_Sf"], thr["dtcatgard_Sf"], fm["both"], runs),
                               U.flash_matrix(preds["dtcatgard_noSf"], thr["dtcatgard_noSf"], fm["both"], runs), rng, a.boot)
    f1 = dict(delta=point, upper_one_sided_95=float(np.percentile(reps, 95)), lo=float(np.percentile(reps, 2.5)),
              hi=float(np.percentile(reps, 97.5)), margin=NI_MARGIN, runs=n, flash_windows=int(fm["both"].sum()),
              confirmed=bool(np.percentile(reps, 95) < NI_MARGIN))
    f2, ps = {}, {}
    for v, kinds in F2_KINDS.items():
        point, reps, n = E.compare(E.run_matrix(preds["dtcatgard_Sf"], thr["dtcatgard_Sf"], kinds, 0.01, runs),
                                   E.run_matrix(preds["dtcatgard_noSf"], thr["dtcatgard_noSf"], kinds, 0.01, runs), rng, a.boot)
        ps[v] = (1 + int((reps <= 0).sum())) / (1 + a.boot)
        f2[v] = dict(delta=point, lo=float(np.percentile(reps, 2.5)), hi=float(np.percentile(reps, 97.5)), p=ps[v], runs=n)
    ph = E.holm(ps)
    for v in f2:
        f2[v].update(p_holm=ph[v], confirmed=bool(ph[v] < 0.05))
    flash = {shape: {g: E.single(U.flash_matrix(preds[g], thr[g], m, runs), rng, a.boot) for g in groups}
             for shape, m in (("flash_crowd", fm["flash_crowd"]), ("flash_half", fm["flash_half"]), ("both", fm["both"]))}
    per_kind = {g: {"1": {}, "0.1": {}} for g in groups}
    for g in groups:
        for lv, tag in zip(E.LEVELS, ("1", "0.1")):
            for kname in VARIANTS[1:]:
                per_kind[g][tag][kname] = E.single(E.run_matrix(preds[g], thr[g], [kname], lv, runs), rng, a.boot)
            for gname, ks in GROUPS_K.items():
                per_kind[g][tag][gname] = E.single(E.run_matrix(preds[g], thr[g], ks, lv, runs), rng, a.boot)
    table = measures(preds, thr, df0, runs, groups, rng, a.boot)
    b = json.loads((TREE / fz["datasets"]["d2ffresh"]["dir"] / "d2_build.json").read_text())
    pres = list(b["present"].values())
    res = dict(F1=f1, F2=f2, flash_alarms=flash, per_kind=per_kind, table=table,
               episodes_per_kind={g: E.episodes_per_kind(preds[g]) for g in groups},
               visibility=U.visibility(ds, GROUPS_K), runs=int(len(runs)), windows=int(len(df0)), boot=a.boot,
               service_present=dict(min=float(min(pres)), mean=float(np.mean(pres)), runs=len(pres)))
    od = TREE / a.out
    od.mkdir(parents=True, exist_ok=True)
    (od / "summary.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    (od / "summary.md").write_text(report(res), encoding="utf-8")
    print(report(res))
    return 0


def report(o: dict) -> str:
    pp = lambda x: "—" if x is None else f"{100 * x:.1f}"   # noqa: E731
    yes = lambda b: "да" if b else "нет"                     # noqa: E731
    f1 = o["F1"]
    L = ["# Статья Д2, серия с флеш-толпами в обучении: итоги", "",
         f"`d2ffresh`: прогонов {o['runs']}, окон {o['windows']}, окон флеш-толп {f1['flash_windows']}; бутстреп {o['boot']} "
         "повторов (прогоны, затем seed). Новые модели — `dtcatgard_Sf`, `dtcatgard_noSf` (обучены с флеш-толпами).", "",
         "## F1 (главная): флеш-толпы обеих форм, «не хуже» на 10 п. п.", "",
         f"Доля окон с тревогой: с S {pp(o['flash_alarms']['both']['dtcatgard_Sf']['value'])} %, без S "
         f"{pp(o['flash_alarms']['both']['dtcatgard_noSf']['value'])} %; разность {pp(f1['delta'])} п. п., верхняя граница "
         f"одностороннего 95 % интервала {pp(f1['upper_one_sided_95'])} п. п. (граница +{pp(f1['margin'])}): "
         f"**{'подтверждена' if f1['confirmed'] else 'не подтверждена'}**.", "",
         "## F2: сохранение выигрыша, с S минус без S (обе обучены с флеш-толпами), FPR 1 %", "",
         "| Вид | Прогонов | Разность, п. п. | 95 % интервал | p | p по Холму | Подтверждён |", "|---|---|---|---|---|---|---|"]
    for v, r in o["F2"].items():
        L.append(f"| {v} | {r['runs']} | {pp(r['delta'])} | [{pp(r['lo'])}; {pp(r['hi'])}] | {r['p']:.4f} | {r['p_holm']:.4f} | {yes(r['confirmed'])} |")
    L += ["", f"**F2**: {'подтверждена' if all(r['confirmed'] for r in o['F2'].values()) else 'не подтверждена'} "
          "(подтверждена, если подтверждены все четыре вида).", "",
          "## Описательно: тревоги на флеш-толпах и доля найденных окон, FPR 1 %", "",
          "| Модель | флеш-толпа со всех | с половины | обе | " + " | ".join(GROUPS_K) + " |",
          "|---|---|---|---|" + "---|" * len(GROUPS_K)]
    for g in o["per_kind"]:
        fa = o["flash_alarms"]
        L.append(f"| {g} | {pp(fa['flash_crowd'][g]['value'])} | {pp(fa['flash_half'][g]['value'])} | {pp(fa['both'][g]['value'])} | "
                 + " | ".join(pp(o["per_kind"][g]["1"][k]["value"]) for k in GROUPS_K) + " |")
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
