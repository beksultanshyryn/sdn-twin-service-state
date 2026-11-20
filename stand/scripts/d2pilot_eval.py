"""Article D2, realism pilot (docs/article_d2/protocol_pilot.md, sections 5-6): harm of the attack episodes to the
victim's HTTP service, the success share of the background in normal periods, the cost of the service channel S and its
visibility, and the verdict G1-G3.

Per run: the episodes [a; b) of the scenario log (time from run_start); the GET journal of every host
(traffic/req_<host>.csv: send time, destination, whether the whole answer came, latency in ms); a GET is a success when
the whole answer came within 5 s. Harm of an episode: the requests to its victim sent during [a; b) against [a - 60; a);
harm when the success share fell by at least 20 pp or the 95th percentile latency of the successes at least doubled; an
episode without requests to the victim in one of the windows has no harm. Normal: requests sent at t >= 30 s outside
[a; b + 30 s) of every episode. Cost: the agents' CPU time (traffic/svc_<host>_summary.json) as a share of one core;
message_delay_ms.p95 of check.json. Visibility (descriptive): per feature of S, the AUC of the victim host's records
during [a; b) against its normal records, by kind.

Usage: python -B stand/scripts/d2pilot_eval.py RUNS_DIR [--out DIR]
       python -B stand/scripts/d2pilot_eval.py --one RUN_DIR ...      (the technical run: checks, no verdict)
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
if os.path.join(REPO, "src") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "src"))

WARMUP_S = 30.0
BEFORE_S = 60.0
AFTER_S = 30.0
OK_S = 5.0
RUNS = (  # protocol, section 4: (number in the order, seed, server, channel S)
    (1, 1301, "current", "S"), (2, 1303, "bounded", "noS"), (3, 1302, "bounded", "S"), (4, 1302, "current", "S"),
    (5, 1303, "bounded", "S"), (6, 1301, "bounded", "S"))
SVC_FEATURES = ("states.established", "states.syn_recv", "listen_queue", "last_data_recv_p50_ms",
                "last_data_recv_p90_ms", "bytes_received_p50", "bytes_received_p90", "inc.TcpExt.ListenOverflows",
                "inc.TcpExt.ListenDrops", "inc.TcpExt.TCPTimeouts", "inc.Tcp.RetransSegs", "inc.Udp.NoPorts",
                "inc.Icmp.OutDestUnreachs")
SRV_FEATURES = ("open", "header", "header_gt_keepalive", "busy", "done_1s", "p95_ms")


def _jl(path: str) -> List[Dict[str, Any]]:
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def run_info(run_dir: str) -> Dict[str, Any]:
    from dt_catgard.experiments.response_stand import inventory_for
    sc = _jl(os.path.join(run_dir, "scenario.jsonl"))
    start = next(e for e in sc if e.get("event") == "run_start")
    t0 = float(start["t"])
    ends = {e["id"]: e for e in sc if e.get("event") == "attack_end"}
    eps = []
    for e in sc:
        if e.get("event") == "attack_start" and e.get("id") in ends:
            p = e.get("params") or {}
            eps.append(dict(id=e["id"], cls=e.get("class"), kind=p.get("kind"), victim=e.get("victim"),
                            attackers=e.get("attacker"), params=p, a=float(e["t"]) - t0,
                            b=float(ends[e["id"]]["t"]) - t0))
    eps.sort(key=lambda x: x["a"])
    inv = inventory_for(start.get("topology") or "fig3_1", int(start.get("tcam_capacity") or 20000))
    return dict(t0=t0, start=start, eps=eps, inv=inv, ip={h: v["ip"] for h, v in inv["hosts"].items()})


def requests(run_dir: str, t0: float) -> np.ndarray:
    """All GETs of the run: structured array (t from run_start, dst, success, latency_ms)."""
    rows = []
    for f in sorted(glob.glob(os.path.join(run_dir, "traffic", "req_*.csv"))):
        for line in open(f):
            p = line.rstrip("\n").split(",")
            if len(p) < 4:
                continue
            lat = float(p[3]) if p[3] else np.nan
            ok = p[2] == "1" and lat <= OK_S * 1000.0
            rows.append((float(p[0]) - t0, p[1], ok, lat))
    return np.array(rows, dtype=[("t", "f8"), ("dst", "U16"), ("ok", "?"), ("lat", "f8")])


def _share(x: np.ndarray) -> Optional[float]:
    return float(x["ok"].mean()) if len(x) else None


def _p95(x: np.ndarray) -> Optional[float]:
    v = x["lat"][x["ok"]]
    return float(np.percentile(v, 95)) if len(v) else None


def episode_harm(req: np.ndarray, ep: Dict[str, Any], ip: Dict[str, str]) -> Dict[str, Any]:
    v = ip.get(ep["victim"] or "")
    to = req[req["dst"] == v] if v else req[:0]
    dur = to[(to["t"] >= ep["a"]) & (to["t"] < ep["b"])]
    bef = to[(to["t"] >= ep["a"] - BEFORE_S) & (to["t"] < ep["a"])]
    s_d, s_b, p_d, p_b = _share(dur), _share(bef), _p95(dur), _p95(bef)
    harm = False
    if len(dur) and len(bef):
        harm = (s_b - s_d >= 0.20) or (p_d is not None and p_b is not None and p_d >= 2.0 * p_b)
    return dict(kind=ep["kind"], victim=ep["victim"], a=round(ep["a"], 2), b=round(ep["b"], 2), n_during=len(dur),
                n_before=len(bef), share_during=s_d, share_before=s_b, p95_during_ms=p_d, p95_before_ms=p_b,
                harm=bool(harm), n_attackers=len(ep.get("attackers") or []), conns=ep["params"].get("conns"))


def normal_mask(t: np.ndarray, eps: List[Dict[str, Any]]) -> np.ndarray:
    m = t >= WARMUP_S
    for ep in eps:
        m &= ~((t >= ep["a"]) & (t < ep["b"] + AFTER_S))
    return m


def agent_cost(run_dir: str) -> Dict[str, Any]:
    out = {}
    for f in sorted(glob.glob(os.path.join(run_dir, "traffic", "svc_*_summary.json"))):
        h = os.path.basename(f)[len("svc_"):-len("_summary.json")]
        s = json.load(open(f))
        out[h] = dict(cpu_pct=100.0 * (s["cpu_user_s"] + s["cpu_sys_s"]) / max(1e-9, s["wall_s"]), ticks=s["ticks"],
                      errors=s["errors"], wall_s=s["wall_s"])
    return out


def _get(rec: Dict[str, Any], key: str):
    """A feature of an S record: "states.<state>" (0 when absent), "inc.<counter>" or a top-level field."""
    if key.startswith("states."):
        return (rec.get("states") or {}).get(key[len("states."):], 0)
    if key.startswith("inc."):
        return (rec.get("inc") or {}).get(key[len("inc."):])
    return rec.get(key)


def auc(pos: List[float], neg: List[float]) -> Optional[float]:
    """Mann-Whitney AUC of pos above neg, ties counted one half."""
    if not pos or not neg:
        return None
    x = np.concatenate([np.asarray(pos, float), np.asarray(neg, float)])
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x))
    i = 0
    xs = x[order]
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    n1, n0 = len(pos), len(neg)
    return float((ranks[:n1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def visibility(run_dir: str, info: Dict[str, Any]) -> Dict[str, Dict[str, Tuple[List[float], List[float]]]]:
    """Per kind and feature: (values during the episodes on the victim, normal values of the same hosts)."""
    t0, eps = info["t0"], info["eps"]
    out: Dict[str, Dict[str, Tuple[List[float], List[float]]]] = {}
    for h in {e["victim"] for e in eps if e["victim"]}:
        recs = []
        for name, feats in (("svc", SVC_FEATURES), ("svcsrv", SRV_FEATURES)):
            p = os.path.join(run_dir, "traffic", "%s_%s.jsonl" % (name, h))
            if os.path.exists(p):
                recs.append((feats, [r for r in _jl(p) if "error" not in r]))
        for feats, rs in recs:
            t = np.array([float(r["t"]) - t0 for r in rs])
            norm = normal_mask(t, eps)
            for ep in [e for e in eps if e["victim"] == h]:
                att = (t >= ep["a"]) & (t < ep["b"])
                for f in feats:
                    vals = [_get(r, f) for r in rs]
                    d = out.setdefault(ep["kind"], {}).setdefault(f, ([], []))
                    d[0].extend(float(v) for v, m in zip(vals, att) if m and v is not None)
                    d[1].extend(float(v) for v, m in zip(vals, norm) if m and v is not None)
    return out


def status_of(run_dir: str) -> str:
    p = os.path.join(run_dir, "check.json")
    if not os.path.exists(p):
        return "не дописан"
    sc = _jl(os.path.join(run_dir, "scenario.jsonl"))
    if any(e.get("event") in ("discard", "run_discarded") for e in sc) or not any(e.get("event") == "run_end" for e in sc):
        return "отброшен"
    return str(json.load(open(p)).get("verdict", "?"))


def passing(st: str) -> bool:
    return st in ("OK", "CHECK")


def f2(x, nd=2, pct=False) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    return (f"{100 * x:.{nd}f}" if pct else f"{x:.{nd}f}").replace(".", ",")


def evaluate(runs_dir: str, out_dir: str) -> int:
    res = {}
    for no, seed, server, s in RUNS:
        d = os.path.join(runs_dir, f"r{seed}_{server}_{s}")
        st = status_of(d) if os.path.isdir(d) else "нет"
        r: Dict[str, Any] = dict(no=no, seed=seed, server=server, svc=s, status=st)
        if passing(st):
            info = run_info(d)
            req = requests(d, info["t0"])
            r["episodes"] = [episode_harm(req, ep, info["ip"]) for ep in info["eps"]]
            nm = req[normal_mask(req["t"], info["eps"])]
            r["normal"] = dict(n=int(len(nm)), ok=int(nm["ok"].sum()), share=_share(nm))
            r["cost"] = agent_cost(d)
            chk = json.load(open(os.path.join(d, "check.json")))
            r["delay_p95_ms"] = (chk.get("message_delay_ms") or {}).get("p95")
            if s == "S":
                r["vis"] = visibility(d, info)
        res[(seed, server, s)] = r
    # G1: the slow HTTP episodes of runs 3 and 6
    g1_eps = [e for k in ((1302, "bounded", "S"), (1301, "bounded", "S")) for e in res[k].get("episodes", [])
              if e["kind"] == "slow_http"]
    g1 = sum(1 for e in g1_eps if e["harm"]) >= 2
    nb = [res[k]["normal"] for k in ((1303, "bounded", "noS"), (1302, "bounded", "S"), (1303, "bounded", "S"),
                                     (1301, "bounded", "S")) if "normal" in res[k]]
    g2_share = (sum(x["ok"] for x in nb) / sum(x["n"] for x in nb)) if nb and sum(x["n"] for x in nb) else None
    g2 = g2_share is not None and g2_share >= 0.99
    nc = [res[k]["normal"] for k in ((1301, "current", "S"), (1302, "current", "S")) if "normal" in res[k]]
    cur_share = (sum(x["ok"] for x in nc) / sum(x["n"] for x in nc)) if nc and sum(x["n"] for x in nc) else None
    costs = [(k, h, c["cpu_pct"]) for k, r in res.items() if r["svc"] == "S" for h, c in (r.get("cost") or {}).items()]
    cpu_max = max((c for _k, _h, c in costs), default=None)
    d_on, d_off = res[(1303, "bounded", "S")].get("delay_p95_ms"), res[(1303, "bounded", "noS")].get("delay_p95_ms")
    g3 = cpu_max is not None and cpu_max <= 3.0 and d_on is not None and d_off is not None and d_on <= 1.1 * d_off
    passed = g1 and g2 and g3
    os.makedirs(out_dir, exist_ok=True)

    def _ser(x):
        if isinstance(x, dict):
            return {str(k) if not isinstance(k, tuple) else "|".join(map(str, k)): _ser(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [_ser(v) for v in x]
        if isinstance(x, (np.floating, np.integer)):
            return x.item()
        return x
    vis_auc = {}
    for k, r in res.items():
        for kind, feats in (r.get("vis") or {}).items():
            for f, (pos, neg) in feats.items():
                vis_auc.setdefault(r["server"], {}).setdefault(kind, {}).setdefault(f, ([], []))
                vis_auc[r["server"]][kind][f][0].extend(pos)
                vis_auc[r["server"]][kind][f][1].extend(neg)
    vis_tab = {srv: {kind: {f: auc(p, n) for f, (p, n) in feats.items()} for kind, feats in kinds.items()}
               for srv, kinds in vis_auc.items()}
    for r in res.values():
        r.pop("vis", None)
    json.dump(_ser(dict(runs=res, g1=g1, g2=g2, g2_share=g2_share, current_normal_share=cur_share, g3=g3,
                        cpu_max_pct=cpu_max, delay_p95_on=d_on, delay_p95_off=d_off, passed=passed,
                        visibility_auc=vis_tab)), open(os.path.join(out_dir, "summary.json"), "w"), indent=1)
    L = ["# Статья Д2, пилот реалистичности: итог", "",
         "Протокол — `docs/article_d2/protocol_pilot.md` (объявлен 04.11.2026, коммит db9d9dd). Числа приведены как получены.",
         "", "## Критерий", "",
         f"- G1 (вред медленного HTTP ограниченному серверу, прогоны 3 и 6): вред в {sum(1 for e in g1_eps if e['harm'])} "
         f"из {len(g1_eps)} эпизодов — **{'да' if g1 else 'нет'}**.",
         f"- G2 (норма у ограниченного сервера, прогоны 2, 3, 5, 6): успешных {f2(g2_share, 2, True)} % — "
         f"**{'да' if g2 else 'нет'}**; у нынешнего сервера (прогоны 1 и 4, описательно) — {f2(cur_share, 2, True)} %.",
         f"- G3 (цена S): наибольшая доля ядра у агента — {f2(cpu_max)} %; p95 задержки сборщика с агентами "
         f"{f2(d_on)} мс против {f2(d_off)} мс без них — **{'да' if g3 else 'нет'}**.",
         "", f"**Итог: {'идём дальше (готовится объявление серий направления 2)' if passed else 'не все условия выполнены'}.**",
         "", "## Эпизоды", "",
         "| № | Seed | Сервер | S | Вид | Жертва | Атакующих | Соединений | Запросов до / во время | Успешных до / во время, % | p95 до / во время, мс | Вред |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for no, seed, server, s in RUNS:
        r = res[(seed, server, s)]
        for e in r.get("episodes", []):
            L.append(f"| {no} | {seed} | {server} | {s} | {e['kind']} | {e['victim']} | {e['n_attackers']} | "
                     f"{e['conns'] if e['conns'] is not None else '—'} | {e['n_before']} / {e['n_during']} | "
                     f"{f2(e['share_before'], 1, True)} / {f2(e['share_during'], 1, True)} | {f2(e['p95_before_ms'], 0)} / "
                     f"{f2(e['p95_during_ms'], 0)} | {'да' if e['harm'] else 'нет'} |")
        if "episodes" not in r:
            L.append(f"| {no} | {seed} | {server} | {s} | прогон: {r['status']} | | | | | | | |")
    L += ["", "## Норма и цена", "", "| № | Seed | Сервер | S | Запросов в норме | Успешных, % | Агент, % ядра (наиб. по хостам) | p95 задержки сборщика, мс |",
          "|---|---|---|---|---|---|---|---|"]
    for no, seed, server, s in RUNS:
        r = res[(seed, server, s)]
        if "normal" not in r:
            continue
        c = r.get("cost") or {}
        L.append(f"| {no} | {seed} | {server} | {s} | {r['normal']['n']} | {f2(r['normal']['share'], 2, True)} | "
                 f"{f2(max((x['cpu_pct'] for x in c.values()), default=None))} | {f2(r['delay_p95_ms'])} |")
    L += ["", "## Видимость канала S (описательно)", "",
          "AUC «отсчёты хоста-жертвы во время атаки против его отсчётов в норме»; выше 0,5 — признак растёт при атаке.", ""]
    for srv, kinds in vis_tab.items():
        L += [f"Сервер {srv}:", "", "| Признак | " + " | ".join(sorted(kinds)) + " |", "|---|" + "---|" * len(kinds)]
        feats = list(SVC_FEATURES) + list(SRV_FEATURES)
        for f in feats:
            L.append(f"| {f} | " + " | ".join(f2(kinds[k].get(f), 3) for k in sorted(kinds)) + " |")
        L.append("")
    open(os.path.join(out_dir, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def one(run_dir: str) -> Dict[str, Any]:
    """The technical run: the agents' record rate per host, the bounded server's largest number of held connections,
    the GET journal and the per-episode measures (no comparison with anything)."""
    info = run_info(run_dir)
    req = requests(run_dir, info["t0"])
    out = dict(run=os.path.basename(run_dir), status=status_of(run_dir), n_requests=int(len(req)),
               episodes=[episode_harm(req, ep, info["ip"]) for ep in info["eps"]], cost=agent_cost(run_dir))
    srv_busy = {}
    rates = {}
    for f in sorted(glob.glob(os.path.join(run_dir, "traffic", "svcsrv_*.jsonl"))):
        h = os.path.basename(f)[len("svcsrv_"):-len(".jsonl")]
        rs = _jl(f)
        srv_busy[h] = max((r["busy"] for r in rs), default=None)
    for f in sorted(glob.glob(os.path.join(run_dir, "traffic", "svc_*.jsonl"))):
        h = os.path.basename(f)[len("svc_"):-len(".jsonl")]
        rs = [r for r in _jl(f) if "error" not in r]
        if len(rs) > 1:
            rates[h] = round((len(rs) - 1) / (float(rs[-1]["t"]) - float(rs[0]["t"])), 2)
    out.update(server_busy_max=srv_busy, agent_records_per_s=rates)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default=os.path.join(REPO, "results", "d2pilot"))
    ap.add_argument("--one", action="store_true")
    a = ap.parse_args()
    if a.one:
        for d in a.runs:
            print(json.dumps(one(d), ensure_ascii=False, default=float))
        return 0
    return evaluate(a.runs[0], a.out)


if __name__ == "__main__":
    sys.exit(main())
