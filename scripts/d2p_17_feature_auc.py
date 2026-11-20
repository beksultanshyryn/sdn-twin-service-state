"""[P] 17 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md of the main repository, declared
13.11.2026 before any code): the AUC of every feature on the pair "realistic flash crowd, attack that mimics it", d2rfresh.

Unit: the tick. Positives: the ticks of the attack DDoS:mimic_flood (tick end t0 + (tick + 1) * 0.1 s in
[attack_start, attack_end)) on the victim host of the episode. Negatives: the ticks of the realistic flash crowd
(flash_sessions, tick end in [flash_start, flash_end)) on its server host. Features, each where its mask is set:
the 14 features of channel S of that host (service_x); the 16 node features of that host; the 16 node features of its
switch; the 9 edge features of the link switch -> host and of the link host -> switch (the switch and the links from
the edge list of the data set). All values are given, a feature without values on one side as "—".
AUC: the probability that a value of the attack exceeds one of the crowd, ties one half (pooled over the runs).
Interval: two-sided 95 % percentile interval of the bootstrap over the runs (a drawn run brings its attack and its crowd
ticks), 10 000 replicates, generator default_rng(20261113 + 1700), one run draw for all features.

Main mode: only on the tagged code (d2p_common.require_tag), 10 000 replicates. --dev: d2rdev (development data), where
no attack mimics a
crowd: the attack is replaced by DDoS:http_flood on its victim (a test of the code path, not a measure of the plan).
--selfcheck: sha256 of the data set and of the scenario logs only (no published numbers to reproduce).

    PYTHONPATH=src python scripts/d2p_17_feature_auc.py [--dev | --selfcheck]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402
import d2p_runboot as R  # noqa: E402
from dt_catgard.schema import EDGE_FEATURE_NAMES, NODE_FEATURE_NAMES, SERVICE_FEATURE_NAMES  # noqa: E402

ITEM = 17
MAIN = dict(series="d2rfresh", pos_kind="DDoS:mimic_flood", neg_shape="flash_sessions")
DEV = dict(series="d2rdev", pos_kind="DDoS:http_flood", neg_shape="flash_sessions")
KEYS = ("node_x", "node_mask", "edge_x", "edge_mask", "service_x", "service_mask", "edge_index")
GROUPS = (("service", "S хоста"), ("host", "узел хоста"), ("switch", "узел коммутатора"),
          ("edge_sw_host", "ребро коммутатор → хост"), ("edge_host_sw", "ребро хост → коммутатор"))


def topology_maps(meta: dict, edge_index: np.ndarray) -> dict:
    """{host index: (switch index, edge switch -> host, edge host -> switch)} from the edge list of the data set."""
    roles = R.roles(meta)
    src, dst = edge_index
    out = {}
    for h, role in enumerate(roles):
        if role != "host":
            continue
        up = [e for e in range(len(src)) if src[e] == h and roles[dst[e]] == "switch"]
        if len(up) != 1:
            raise C.InputMismatch(f"host {meta['node_names'][h]}: {len(up)} links to a switch")
        sw = int(dst[up[0]])
        down = [e for e in range(len(src)) if src[e] == sw and dst[e] == h]
        if len(down) != 1:
            raise C.InputMismatch(f"host {meta['node_names'][h]}: {len(down)} links from its switch")
        out[h] = (sw, int(down[0]), int(up[0]))
    return out


def columns(arr: dict, group: str, rows: np.ndarray, h: int, topo: dict):
    """(values (n, F), mask (n, F)) of one feature group at the rows for host h."""
    sw, e_down, e_up = topo[h]
    if group == "service":
        return arr["service_x"][rows, h, :], arr["service_mask"][rows, h, :]
    if group == "host":
        return arr["node_x"][rows, h, :], arr["node_mask"][rows, h, :]
    if group == "switch":
        return arr["node_x"][rows, sw, :], arr["node_mask"][rows, sw, :]
    e = e_down if group == "edge_sw_host" else e_up
    return arr["edge_x"][rows, e, :], arr["edge_mask"][rows, e, :]


def feature_names(group: str):
    return {"service": SERVICE_FEATURE_NAMES, "host": NODE_FEATURE_NAMES, "switch": NODE_FEATURE_NAMES,
            "edge_sw_host": EDGE_FEATURE_NAMES, "edge_host_sw": EDGE_FEATURE_NAMES}[group]


def collect(arr: dict, runs: list, sc: dict, meta: dict, pos_kind: str, neg_shape: str):
    """Per (group, feature): positive and negative values with their run positions; the episodes used per run."""
    names = meta["node_names"]
    topo = topology_maps(meta, arr["edge_index"])
    vals = {(g, f): ([], [], [], []) for g, _ in GROUPS for f in feature_names(g)}     # pos, pos run, neg, neg run
    used = []
    for i, (r, rd) in enumerate(runs):
        sel = np.flatnonzero(arr["run_id"] == r)
        t0, eps, crowds = sc[r]
        te = R.tick_end_abs(arr["tick"][sel], t0)
        sides = [(0, ep["victim"], ep["start"], ep["end"]) for ep in eps if ep["kind"] == pos_kind and ep["victim"] in names]
        sides += [(2, cr["server"], cr["start"], cr["end"]) for cr in crowds if cr["shape"] == neg_shape
                  and cr["server"] in names]
        used.append(dict(run=Path(rd).name, attack_victims=[s[1] for s in sides if s[0] == 0],
                         crowd_servers=[s[1] for s in sides if s[0] == 2]))
        for side, host, a, b in sides:
            rows = sel[(te >= a) & (te < b)]
            h = names.index(host)
            for g, _ in GROUPS:
                x, m = columns(arr, g, rows, h, topo)
                for j, f in enumerate(feature_names(g)):
                    v = x[m[:, j], j].astype(np.float64)
                    vals[(g, f)][side].append(v)
                    vals[(g, f)][side + 1].append(np.full(len(v), i, dtype=np.int64))
    cat = lambda xs, dt: np.concatenate(xs) if xs else np.zeros(0, dt)   # noqa: E731
    out = {k: (cat(p, np.float64), cat(pr, np.int64), cat(n, np.float64), cat(nr, np.int64))
           for k, (p, pr, n, nr) in vals.items()}
    return out, used


def aucs(vals: dict, n_runs: int, W: np.ndarray) -> list:
    rows = []
    for (g, f), (p, pr, n, nr) in vals.items():
        npos, nneg = np.bincount(pr, minlength=n_runs), np.bincount(nr, minlength=n_runs)
        row = dict(group=g, feature=f, pos_values=int(len(p)), neg_values=int(len(n)),
                   pos_runs=int((npos > 0).sum()), neg_runs=int((nneg > 0).sum()))
        if not len(p) or not len(n):
            row.update(value=None, lo=None, hi=None)
        else:
            U = R.pair_counts(p, pr, n_runs, n, nr, n_runs)
            row.update(R.interval(float(R.auc_weighted(U, npos, nneg)[0]), R.auc_weighted(U, npos, nneg, W, W)))
        rows.append(row)
    return rows


def report_md(res: dict) -> str:
    L = ["# [П] 17. AUC каждого признака: атака под толпу против реалистичной толпы", "",
         f"Серия `{res['series']}`; положительные — такты `{res['pos_kind']}` у хоста-жертвы, отрицательные — такты "
         f"`{res['neg_shape']}` у хоста-сервера; единица — такт; интервал — бутстреп по прогонам, {res['n_boot']} повторов. "
         f"Прогонов с атакой {res['runs_with_attack']}, с толпой {res['runs_with_crowd']} из {res['runs']}.", ""]
    if res.get("dev_substitute"):
        L += [f"**Режим --dev:** атаки под толпу в данных разработки нет; вместо неё `{res['pos_kind']}` — проверка кода, "
              "не мера плана.", ""]
    for g, title in GROUPS:
        L += [f"## {title}", "", "| Признак | AUC | 95 % интервал | значений: атака / толпа |", "|---|---|---|---|"]
        for r in res["rows"]:
            if r["group"] != g:
                continue
            if r["value"] is None:
                L.append(f"| {r['feature']} | — | — | {r['pos_values']} / {r['neg_values']} |")
            else:
                L.append(f"| {r['feature']} | {r['value']:.3f} | [{r['lo']:.3f}; {r['hi']:.3f}] | "
                         f"{r['pos_values']} / {r['neg_values']} |")
        L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    a = ap.parse_args()
    plan = DEV if a.dev else MAIN
    if a.selfcheck:
        R.guard(plan["series"], a.dev)
        R.verify_dataset(plan["series"])
        n = R.verify_scenarios(R.series_run_dirs(plan["series"], a.dev))
        print(f"{plan['series']}: data set as in the freeze manifest; scenario logs {n}")
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    arr, runs, meta = R.load_series(plan["series"], KEYS + ("labels",), a.dev)
    sc = R.scenarios(runs)
    vals, used = collect(arr, runs, sc, meta, plan["pos_kind"], plan["neg_shape"])
    gen = C.rng(ITEM)
    W = C.run_weights(gen.integers(0, len(runs), (a.boot, len(runs))), len(runs))
    res = dict(series=plan["series"], pos_kind=plan["pos_kind"], neg_shape=plan["neg_shape"], n_boot=a.boot,
               runs=len(runs), runs_with_attack=sum(bool(u["attack_victims"]) for u in used),
               runs_with_crowd=sum(bool(u["crowd_servers"]) for u in used), dev_substitute=bool(a.dev),
               rows=aucs(vals, len(runs), W), episodes=used)
    C.write_summary(ITEM, res, report_md(res), name="dev_summary" if a.dev else "summary",
                    mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report_md(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
