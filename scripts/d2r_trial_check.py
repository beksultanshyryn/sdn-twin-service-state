"""Checks of section 7 of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md) on the
technical runs 2199 (plan d2rdev) and 2299 (plan d2rfresh):
  - the check of channel S PASS in both;
  - the flash crowds stand at random places: in each run at least one attack episode comes after a flash crowd;
  - no flash crowd overlaps an attack episode (its ticks stay normal);
  - dense flash crowds: their requests at least 99 % successful;
  - realistic flash crowds: when they do not saturate the server (each session delivers at least 80 % of its drawn
    rate r, pauses and answers included) their requests are at least 99 % successful and the delivered rate per session
    lies within 0.8 r - 1.2 r (r drawn in 0.5-2 requests/s); a saturating one is recorded, not corrected (legitimate
    saturating crowds exist);
  - 2299: the mimicking attack, slow POST and slow read harm the bounded server by criterion G1 of the pilot; reflection
    on new ports and feint pulses as in the series with unseen variants.
Writes d2series/check_random/trial_check.json.

    PYTHONPATH=src python scripts/d2r_trial_check.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "stand" / "scripts"))
sys.path.insert(0, str(TREE / "scripts"))
import d2pilot_eval as P  # noqa: E402
import d2u_trial_check as U  # noqa: E402

RUNS = TREE / "runs" / "stand" / "d2rtrial"


def episodes(run: Path):
    ev = sorted((json.loads(x) for x in open(run / "scenario.jsonl", encoding="utf-8") if x.strip()), key=lambda e: e["t"])
    t0 = next(float(e["t"]) for e in ev if e["event"] == "run_start")
    attacks, flash, open_a, fs = [], [], {}, None
    for e in ev:
        if e["event"] == "attack_start":
            open_a[e["id"]] = e
        elif e["event"] == "attack_end" and e.get("id") in open_a:
            s = open_a.pop(e["id"])
            attacks.append((float(s["t"]) - t0, float(e["t"]) - t0, (s.get("params") or {}).get("kind")))
        elif e["event"] == "flash_start":
            fs = e
        elif e["event"] == "flash_end" and fs is not None:
            flash.append(dict(a=float(fs["t"]) - t0, b=float(e["t"]) - t0, params=fs.get("params") or {},
                              measured=e.get("measured") or {}))
            fs = None
    return attacks, flash


def check_run(run: Path) -> dict:
    attacks, flash = episodes(run)
    out = dict(run=run.name, flash=[])
    out["random_places"] = bool(flash and attacks and min(f["a"] for f in flash) < max(a for a, _, _ in attacks))
    out["no_overlap"] = not any(f["a"] < b and a < f["b"] for f in flash for a, b, _ in attacks)
    for f in flash:
        p, m = f["params"], f["measured"]
        req = sum(v.get("requests", 0) for v in m.values())
        err = sum(v.get("errors", 0) + v.get("connect_errors", 0) for v in m.values())
        dur = max(1e-9, f["b"] - f["a"])
        share = req / max(1, req + err)
        row = dict(kind=p.get("kind"), start_s=round(f["a"], 1), requests=req, errors=err, success_share=share,
                   target_rps=p.get("rate_rps"), achieved_rps=req / dur)
        if p.get("kind") == "flash_sessions":
            r = float(p["session_rate"])
            per = req / dur / max(1, int(p["sessions_total"]))
            saturating = per < 0.8 * r
            row.update(sessions_total=p["sessions_total"], session_rate=r, achieved_per_session=per,
                       saturating=bool(saturating), ok=bool(saturating or (share >= 0.99 and 0.8 * r <= per <= 1.2 * r)))
        else:
            row.update(ok=bool(share >= 0.99))
        out["flash"].append(row)
    svc = json.loads((run / "svc_check.json").read_text()).get("verdict")
    out["svc_check"] = svc
    out["ok"] = bool(svc == "PASS" and out["random_places"] and out["no_overlap"] and out["flash"]
                     and all(r["ok"] for r in out["flash"]))
    return out


def main() -> int:
    rep = {r: check_run(RUNS / r) for r in ("r2199", "r2299")}
    run = RUNS / "r2299"
    u = U.check_unseen(run)
    rep["r2299_attacks"] = {k: v for k, v in u["episodes"].items() if k != "flash_crowd"}
    info = P.run_info(str(run))
    req = P.requests(str(run), info["t0"])
    mimic = [ep for ep in info["eps"] if ep["kind"] == "mimic_flood"]
    rep["r2299_attacks"]["mimic_flood"] = (dict(P.episode_harm(req, mimic[0], info["ip"]),
                                                ok=bool(P.episode_harm(req, mimic[0], info["ip"])["harm"]))
                                           if mimic else dict(ok=False, error="no mimic_flood episode"))
    need = ("slow_post", "slow_read", "reflection_np", "pulse_feint", "mimic_flood")
    rep["r2299_attacks_ok"] = all(rep["r2299_attacks"].get(k, {}).get("ok") for k in need)
    rep["ok"] = bool(rep["r2199"]["ok"] and rep["r2299"]["ok"] and rep["r2299_attacks_ok"])
    od = TREE / "d2series" / "check_random"
    od.mkdir(parents=True, exist_ok=True)
    (od / "trial_check.json").write_text(json.dumps(rep, indent=1, default=float) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1, ensure_ascii=False, default=float))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
