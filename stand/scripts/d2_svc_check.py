"""Record check of channel S for runs of the article D2 series (docs/article_d2/protocol_series.md, section 2): every
host has agent records without an error and server metrics for at least 99 % of the 0.1 s samples between warmup_end
and run_end of the scenario log. Hosts are those with a traffic schedule (traffic/sched_<host>.json). Writes
svc_check.json in the run directory; exit code 0 when every run given passes, 1 otherwise.

Article D2, experiment [O] 1 (docs/article_d2/protocol_o1.md, section 2, item 10): the server's records may come from
the collector outside the server (srvext.py), which writes a line with an "error" key for a sample it could not take;
the data set takes such a line as missing in every field (src/dt_catgard/data/stand.py:130-131), so the check counts it
as missing too, as it always did for the agent. A record counts only with all its fields: the data set must get a value
from it for every feature of channel S that its file supplies. The features and their reading are taken from the data
set itself (dt_catgard.data.stand._SERVICE_SOURCE and _field), so that the check and the data set cannot drift apart: a
field that is absent, or null where the data set does not read null as 0, is missing (p95_ms, last_data_recv_p50_ms and
bytes_received_p50 may be null: no answer in the last second, no connection). The records of the earlier series have
all their fields, so their verdicts do not change.

    python stand/scripts/d2_svc_check.py <run_dir> [<run_dir> ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parents[2]
if str(TREE / "src") not in sys.path:
    sys.path.insert(0, str(TREE / "src"))          # stand scripts run with python -I
from dt_catgard.data.stand import _SERVICE_SOURCE, _field  # noqa: E402  (the data set's reading of channel S)

EVERY_S = 0.1
MIN_SHARE = 0.99
# features of channel S from each file: (field of the record, null read as 0) as the data set reads them
SOURCE_FIELDS = {kind: tuple((f, z) for k, f, z in _SERVICE_SOURCE.values() if k == kind) for kind in ("agent", "server")}


def _usable(r: dict, agent: bool) -> str:
    """"" for a record that counts, else why not ("error", "fields")."""
    if "error" in r:
        return "error"
    for f, z in SOURCE_FIELDS["agent" if agent else "server"]:
        v = _field(r, f, z)
        if v != v:                                 # NaN: the data set takes this feature of the tick as missing
            return "fields"
    return ""


def _times(path: Path, agent: bool, dropped: dict = None):
    """Times of the records that count; `dropped` (if given) gets the number of the others by reason."""
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict) or "t" not in r:
                continue
            why = _usable(r, agent)
            if why:
                if dropped is not None:
                    dropped[why] = dropped.get(why, 0) + 1
                continue
            out.append(float(r["t"]))
    return out


def check(run_dir: str) -> dict:
    d = Path(run_dir)
    ev = [json.loads(x) for x in open(d / "scenario.jsonl", encoding="utf-8") if x.strip()]
    t0 = next((float(e["t"]) for e in ev if e["event"] == "warmup_end"), None)
    t1 = next((float(e["t"]) for e in ev if e["event"] == "run_end"), None)
    rep = dict(run=d.name, min_share=MIN_SHARE, hosts={}, errors=[])
    if t0 is None or t1 is None:
        rep.update(verdict="FAIL", errors=["scenario log has no warmup_end / run_end"])
        return rep
    expected = int((t1 - t0) / EVERY_S)
    hosts = sorted((p.stem[len("sched_"):] for p in (d / "traffic").glob("sched_*.json")), key=lambda h: (len(h), h))
    if not hosts:
        rep["errors"].append("no traffic/sched_<host>.json")
    for h in hosts:
        row = {}
        for kind, name in (("agent", f"svc_{h}.jsonl"), ("server", f"svcsrv_{h}.jsonl")):
            p = d / "traffic" / name
            if not p.exists():
                row[kind] = 0.0
                rep["errors"].append(f"{h}: no {name}")
                continue
            dropped: dict = {}
            n = sum(t0 <= t <= t1 for t in _times(p, kind == "agent", dropped))
            row[kind] = round(min(1.0, n / max(expected, 1)), 5)
            if row[kind] < MIN_SHARE:
                why = ", ".join(f"{v} {'with an error' if k == 'error' else 'without all fields'}"
                                for k, v in sorted(dropped.items()))
                rep["errors"].append(f"{h}: {kind} {row[kind]:.4f} of the samples" + (f" ({why})" if why else ""))
        rep["hosts"][h] = row
    rep.update(expected_samples=expected, verdict="FAIL" if rep["errors"] else "PASS")
    return rep


def main(argv=None) -> int:
    dirs = (argv if argv is not None else sys.argv[1:])
    if not dirs:
        print(__doc__)
        return 2
    ok = True
    for r in dirs:
        rep = check(r)
        (Path(r) / "svc_check.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
        low = min((v for row in rep["hosts"].values() for v in row.values()), default=0.0)
        print(f"{rep['run']}: {rep['verdict']} (lowest share {low:.4f}){'; ' + '; '.join(rep['errors']) if rep['errors'] else ''}")
        ok &= rep["verdict"] == "PASS"
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
