"""[P] 18 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md of the main repository, declared
13.11.2026 before any code): the distributions of the 14 features of channel S in the normal state, without models.

Ticks: normal ticks (label Normal) whose end t0 + (tick + 1) * 0.1 s lies neither inside a flash crowd of any shape
([flash_start, flash_end)) nor in the 40 s after the end of any attack episode ([attack_end, attack_end + 40 s)); the tail
after a crowd stays in. Values: service_x of all hosts together where service_mask is set (raw values of the data set).
Series d2fresh, d2u, d2ffresh, d2rfresh and d2dev. Per feature: the median, the 90th and the 99th percentile
(numpy.quantile, linear) of all hosts together; the AUC "series against d2fresh" (the probability that a value of the
series exceeds one of d2fresh, ties one half) with a two-sided 95 % percentile interval of the bootstrap over the runs:
the runs of the series and the runs of d2fresh drawn with replacement independently, 10 000 replicates, generator
default_rng(20261113 + 1800), per compared series in the order of COMPARE (its runs, then the runs of d2fresh), one draw
per series for all 14 features. No interval for the quantiles (the item gives one only for the AUC).

Main mode: only on the tagged code (d2p_common.require_tag), 10 000 replicates. --dev: development series only, d2dev in
the place of
d2fresh (d2fdev, d2rdev against d2dev). --selfcheck: sha256 of the data sets only (no published numbers to reproduce).

    PYTHONPATH=src python scripts/d2p_18_s_distributions.py [--dev | --selfcheck]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402
import d2p_runboot as R  # noqa: E402
from dt_catgard.schema import NORMAL, SERVICE_FEATURE_NAMES  # noqa: E402

ITEM = 18
TAIL_S = 40.0
QUANTILES = (0.5, 0.9, 0.99)
MAIN = dict(series=("d2fresh", "d2u", "d2ffresh", "d2rfresh", "d2dev"), ref="d2fresh",
            compare=("d2u", "d2ffresh", "d2rfresh", "d2dev"))
DEV = dict(series=("d2dev", "d2fdev", "d2rdev"), ref="d2dev", compare=("d2fdev", "d2rdev"))
KEYS = ("service_x", "service_mask", "labels")


def kept_ticks(arr: dict, runs: list, sc: dict) -> dict:
    """Mask of the normal ticks outside the crowds and outside the 40 s after the episodes; counts of what was removed."""
    lab, tick, rid = arr["labels"], arr["tick"], arr["run_id"]
    keep = lab == NORMAL
    n_normal = int(keep.sum())
    in_crowd = np.zeros(len(lab), bool)
    in_tail = np.zeros(len(lab), bool)
    for r, _d in runs:
        sel = np.flatnonzero(rid == r)
        t0, eps, crowds = sc[r]
        te = R.tick_end_abs(tick[sel], t0)
        c = np.zeros(len(sel), bool)
        for cr in crowds:
            c |= (te >= cr["start"]) & (te < cr["end"])
        t = np.zeros(len(sel), bool)
        for ep in eps:
            t |= (te >= ep["end"]) & (te < ep["end"] + TAIL_S)
        in_crowd[sel], in_tail[sel] = c, t
    out = keep & ~in_crowd & ~in_tail
    return dict(mask=out, normal=n_normal, removed_crowd=int((keep & in_crowd).sum()),
                removed_tail=int((keep & ~in_crowd & in_tail).sum()), kept=int(out.sum()))


def feature_values(arr: dict, runs: list, roles: list, kept: np.ndarray) -> list:
    """Per feature (schema order): (values of all hosts together, run position of every value)."""
    hosts = [i for i, r in enumerate(roles) if r == "host"]
    ri = R.run_index(arr["run_id"][kept], runs)
    sx = arr["service_x"][kept][:, hosts, :]
    sm = arr["service_mask"][kept][:, hosts, :]
    rib = np.broadcast_to(ri[:, None], sm.shape[:2])
    out = []
    for j in range(len(SERVICE_FEATURE_NAMES)):
        m = sm[:, :, j]
        out.append((sx[:, :, j][m].astype(np.float64), rib[m].astype(np.int64)))
    return out


def load(series: str, dev: bool) -> dict:
    arr, runs, meta = R.load_series(series, KEYS, dev)
    sc = R.scenarios(runs)
    k = kept_ticks(arr, runs, sc)
    vals = feature_values(arr, runs, R.roles(meta), k["mask"])
    return dict(runs=runs, ticks=k, values=vals)


def quantiles(vals: list) -> dict:
    out = {}
    for f, (v, _ri) in zip(SERVICE_FEATURE_NAMES, vals):
        q = np.quantile(v, QUANTILES) if len(v) else [None] * len(QUANTILES)
        out[f] = dict(values=int(len(v)), **{f"q{int(round(100 * p))}": (None if x is None else float(x))
                                               for p, x in zip(QUANTILES, q)})
    return out


def auc_against(x: dict, ref: dict, gen: np.random.Generator, n_boot: int) -> dict:
    """AUC of every feature, series x against the reference, bootstrap over the runs of both (independently)."""
    rx, rf = len(x["runs"]), len(ref["runs"])
    wx = C.run_weights(gen.integers(0, rx, (n_boot, rx)), rx)
    wf = C.run_weights(gen.integers(0, rf, (n_boot, rf)), rf)
    out = {}
    for f, (vx, ix), (vf, i_f) in zip(SERVICE_FEATURE_NAMES, x["values"], ref["values"]):
        if not len(vx) or not len(vf):
            out[f] = dict(value=None, lo=None, hi=None)
            continue
        U = R.pair_counts(vx, ix, rx, vf, i_f, rf)
        nx, nf = np.bincount(ix, minlength=rx), np.bincount(i_f, minlength=rf)
        out[f] = R.interval(float(R.auc_weighted(U, nx, nf)[0]), R.auc_weighted(U, nx, nf, wx, wf))
    return out


def report_md(res: dict) -> str:
    f = lambda x, nd=3: "—" if x is None else f"{x:.{nd}g}"   # noqa: E731
    ser = list(res["series"])
    L = ["# [П] 18. Распределения признаков S в норме", "",
         f"Нормальные такты вне толп и вне {TAIL_S:g} с после любого эпизода, все хосты вместе (`service_x` с маской). "
         f"AUC — серия против `{res['ref']}`, интервал — бутстреп по прогонам обеих серий, {res['n_boot']} повторов.", "",
         "| Серия | Прогонов | Нормальных тактов | Убрано: толпы | Убрано: 40 с после эпизодов | Оставлено |",
         "|---|---|---|---|---|---|"]
    for s in ser:
        t = res["series"][s]["ticks"]
        L.append(f"| {s} | {res['series'][s]['runs']} | {t['normal']} | {t['removed_crowd']} | {t['removed_tail']} | {t['kept']} |")
    L += ["", "Медиана / 90-й / 99-й процентиль:", "", "| Признак | " + " | ".join(ser) + " |", "|---|" + "---|" * len(ser)]
    for feat in SERVICE_FEATURE_NAMES:
        cells = []
        for s in ser:
            q = res["series"][s]["quantiles"][feat]
            cells.append(f"{f(q['q50'])} / {f(q['q90'])} / {f(q['q99'])}")
        L.append(f"| {feat} | " + " | ".join(cells) + " |")
    cmp_ = list(res["auc"])
    L += ["", f"AUC «серия против {res['ref']}»:", "", "| Признак | " + " | ".join(cmp_) + " |", "|---|" + "---|" * len(cmp_)]
    for feat in SERVICE_FEATURE_NAMES:
        cells = []
        for s in cmp_:
            a = res["auc"][s][feat]
            cells.append("—" if a["value"] is None else f"{a['value']:.3f} [{a['lo']:.3f}; {a['hi']:.3f}]")
        L.append(f"| {feat} | " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    a = ap.parse_args()
    plan = DEV if a.dev else MAIN
    if a.selfcheck:
        for s in plan["series"]:
            R.guard(s, a.dev)
            R.verify_dataset(s)
        print(f"data sets of {', '.join(plan['series'])}: sha256 as in the freeze manifests")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    data = {s: load(s, a.dev) for s in plan["series"]}
    gen = C.rng(ITEM)
    res = dict(ref=plan["ref"], n_boot=a.boot, tail_s=TAIL_S, quantiles=list(QUANTILES), series={}, auc={})
    for s in plan["series"]:
        d = data[s]
        res["series"][s] = dict(runs=len(d["runs"]), ticks={k: v for k, v in d["ticks"].items() if k != "mask"},
                                quantiles=quantiles(d["values"]))
    for s in plan["compare"]:
        res["auc"][s] = auc_against(data[s], data[plan["ref"]], gen, a.boot)
    C.write_summary(ITEM, res, report_md(res), name="dev_summary" if a.dev else "summary",
                    mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report_md(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
