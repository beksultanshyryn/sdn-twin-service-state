"""Checks of section 7 of the D2 series with flash crowds in training (docs/article_d2/protocol_flash.md) on the technical
runs 1999 (plan d2fdev) and 2099 (plan d2ffresh): the check of channel S PASS; every flash crowd (both shapes) logged as
flash_start / flash_end with no attack_start of its kind, its requests at least 99 % successful; in 2099 slow POST and
slow read harm the bounded server by criterion G1 of the pilot, reflection on new ports raises the victim's NoPorts in
most samples, feint pulses send at least 10 bursts per generator. Writes d2series/check_flash/trial_check.json.

    PYTHONPATH=src python scripts/d2f_trial_check.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "stand" / "scripts"))
sys.path.insert(0, str(TREE / "scripts"))
import d2u_trial_check as U  # noqa: E402

RUNS = TREE / "runs" / "stand" / "d2ftrial"


def flashes(run: Path) -> dict:
    ev = sorted((json.loads(x) for x in open(run / "scenario.jsonl", encoding="utf-8") if x.strip()), key=lambda e: e["t"])
    attack_kinds = [((e.get("params") or {}).get("kind")) for e in ev if e["event"] == "attack_start"]
    out, start = [], None
    for e in ev:
        if e["event"] == "flash_start":
            start = e
        elif e["event"] == "flash_end" and start is not None:
            m = e.get("measured") or {}
            req = sum(v.get("requests", 0) for v in m.values())
            err = sum(v.get("errors", 0) + v.get("connect_errors", 0) for v in m.values())
            kind = (start.get("params") or {}).get("kind")
            share = req / max(1, req + err)
            out.append(dict(kind=kind, clients=len(start.get("clients") or []), requests=req, errors=err,
                            success_share=share, ok=bool(share >= 0.99 and kind not in attack_kinds)))
            start = None
    return dict(flashes=out, ok=bool(out) and all(f["ok"] for f in out))


def main() -> int:
    rep = {}
    r1999, r2099 = RUNS / "r1999", RUNS / "r2099"
    svc = {r.name: json.loads((r / "svc_check.json").read_text()).get("verdict") for r in (r1999, r2099)}
    rep["svc_check"] = dict(svc, ok=all(v == "PASS" for v in svc.values()))
    rep["fdev_flash"] = flashes(r1999)
    rep["fdev_flash"]["ok"] = rep["fdev_flash"]["ok"] and len(rep["fdev_flash"]["flashes"]) == 2
    rep["ffresh_flash"] = flashes(r2099)
    rep["ffresh_flash"]["ok"] = rep["ffresh_flash"]["ok"] and sorted(f["kind"] for f in rep["ffresh_flash"]["flashes"]) == [
        "flash_crowd", "flash_half"]
    u = U.check_unseen(r2099)
    rep["ffresh_attacks"] = {k: v for k, v in u["episodes"].items() if k != "flash_crowd"}
    need = ("slow_post", "slow_read", "reflection_np", "pulse_feint")
    rep["ffresh_attacks_ok"] = all(rep["ffresh_attacks"].get(k, {}).get("ok") for k in need)
    rep["ok"] = all(rep[k]["ok"] for k in ("svc_check", "fdev_flash", "ffresh_flash")) and rep["ffresh_attacks_ok"]
    od = TREE / "d2series" / "check_flash"
    od.mkdir(parents=True, exist_ok=True)
    (od / "trial_check.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
