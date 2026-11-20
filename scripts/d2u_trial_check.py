"""Checks of section 8 of the D2 series with unseen variants (docs/article_d2/protocol_unseen.md) on the technical runs:
  2. run 1698 without attacks: share of successful GETs at least 99 %; p95 latency of the successful GETs at most twice
     the median over the runs of d2fresh of their p95 in normal periods (outside episodes and 30 s after them);
  3. run 1699: slow_post and slow_read harm the bounded server by criterion G1 of the pilot (at the victim the share of
     successful requests 20 p.p. lower, or p95 latency twice, against the 60 s before the episode); reflection_np: the
     victim's UDP NoPorts grows in most agent samples of the episode; pulse_feint: every generator sent at least 10
     bursts; the flash crowd is logged as flash_start / flash_end with no attack_start, and its requests are at least
     99 % successful;
  4. run 1799 (10 x 50): the check of channel S PASS, the whole group Service on each of the 50 hosts in at least 99 % of
     the ticks (data set built from the run's live telemetry).
Writes d2series/check_unseen/trial_check.json.

    PYTHONPATH=src python scripts/d2u_trial_check.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "stand" / "scripts"))
sys.path.insert(0, str(TREE / "scripts"))
import d2pilot_eval as P  # noqa: E402
from d2_build import topology_of  # noqa: E402
from dt_catgard.config import Config  # noqa: E402
from dt_catgard.data.stand import build_from_recording  # noqa: E402

RUNS = TREE / "runs" / "stand"


def p95_normal(run: Path):
    info = P.run_info(str(run))
    req = P.requests(str(run), info["t0"])
    m = P.normal_mask(req["t"], info["eps"])
    ok = req[m & req["ok"]]
    return (float(np.percentile(ok["lat"], 95)) if len(ok) else None), (float(req[m]["ok"].mean()) if m.any() else None)


def check_normal(run: Path) -> dict:
    p95, share = p95_normal(run)
    ref = [p95_normal(r)[0] for r in sorted((RUNS / "d2fresh").glob("r15[0-9][0-9]"))]
    ref = [x for x in ref if x is not None]
    med = float(np.median(ref))
    return dict(run=run.name, success_share=share, p95_ms=p95, d2fresh_median_p95_ms=med, d2fresh_runs=len(ref),
                ok=bool(share is not None and share >= 0.99 and p95 is not None and p95 <= 2.0 * med))


def check_unseen(run: Path) -> dict:
    info = P.run_info(str(run))
    ev = [json.loads(x) for x in open(run / "scenario.jsonl", encoding="utf-8") if x.strip()]
    req = P.requests(str(run), info["t0"])
    out = dict(run=run.name, episodes={})
    for ep in info["eps"]:
        k = ep["kind"]
        if k in ("slow_post", "slow_read", "slow_http"):
            h = P.episode_harm(req, ep, info["ip"])
            out["episodes"][k] = dict(h, ok=bool(h["harm"]) if k != "slow_http" else None)
        elif k == "reflection_np":
            recs = [json.loads(x) for x in open(run / "traffic" / f"svc_{ep['victim']}.jsonl", encoding="utf-8") if x.strip()]
            t = np.array([r.get("t", 0.0) for r in recs]) - info["t0"]
            inside = [r for r, tt in zip(recs, t) if ep["a"] <= tt < ep["b"]]
            grow = [((r.get("inc") or {}).get("Udp.NoPorts") or 0) > 0 for r in inside]
            share = float(np.mean(grow)) if grow else 0.0
            out["episodes"][k] = dict(victim=ep["victim"], port=ep["params"].get("port"), samples=len(grow),
                                      noports_growing_share=share, ok=bool(share > 0.5))
        elif k == "pulse_feint":
            end = next(e for e in ev if e["event"] == "attack_end" and e.get("id") == ep["id"])
            bursts = {a: (end.get("measured") or {}).get(a, {}).get("bursts", 0) for a in ep["attackers"]}
            out["episodes"][k] = dict(bursts=bursts, ok=bool(bursts and min(bursts.values()) >= 10))
    fs = [e for e in ev if e["event"] == "flash_start"]
    fe = [e for e in ev if e["event"] == "flash_end"]
    attack_kinds = [((e.get("params") or {}).get("kind")) for e in ev if e["event"] == "attack_start"]
    if fs and fe:
        m = fe[0].get("measured") or {}
        req_n = sum(v.get("requests", 0) for v in m.values())
        err_n = sum(v.get("errors", 0) + v.get("connect_errors", 0) for v in m.values())
        share = req_n / max(1, req_n + err_n)
        out["episodes"]["flash_crowd"] = dict(server=fs[0].get("server"), clients=len(fs[0].get("clients") or []),
                                              requests=req_n, errors=err_n, success_share=share,
                                              logged_as_attack="flash_crowd" in attack_kinds,
                                              ok=bool(share >= 0.99 and "flash_crowd" not in attack_kinds))
    else:
        out["episodes"]["flash_crowd"] = dict(ok=False, error="no flash_start / flash_end")
    need = ("slow_post", "slow_read", "reflection_np", "pulse_feint", "flash_crowd")
    out["ok"] = all(out["episodes"].get(k, {}).get("ok") for k in need)
    return out


def check_scaled(run: Path) -> dict:
    svc = json.loads((run / "svc_check.json").read_text())
    ds = build_from_recording(Config(), str(run / "run.jsonl"), str(run / "scenario.jsonl"), topology_of(run),
                              log=lambda s: None)
    hosts = {n: float(ds.service_mask[:, i, :].all(axis=1).mean())
             for i, n in enumerate(ds.meta["node_names"]) if n.startswith("h")}
    return dict(run=run.name, svc_check=svc.get("verdict"), hosts=len(hosts), lowest_share=min(hosts.values()),
                ok=bool(svc.get("verdict") == "PASS" and len(hosts) == 50 and min(hosts.values()) >= 0.99))


def main() -> int:
    rep = dict(normal=check_normal(RUNS / "d2utrial" / "r1698"), unseen=check_unseen(RUNS / "d2utrial" / "r1699"),
               scaled=check_scaled(RUNS / "d2strial" / "r1799"))
    rep["ok"] = all(rep[k]["ok"] for k in ("normal", "unseen", "scaled"))
    od = TREE / "d2series" / "check_unseen"
    od.mkdir(parents=True, exist_ok=True)
    (od / "trial_check.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
