"""Copies of the fresh data sets for wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of
the main repository, section 5, [П] 1 (д) and [П] 14). The fresh data sets themselves are only read; every copy is a new
directory data/posthoc/<base>/<variant>/ (ticks.npz with every array of the source but service_x and service_mask,
meta.json of the source with a block posthoc_copy, copy.json: source sha256, parameters, shares of present cells). Only
channel S changes; node_x, edge_x, masks, labels, run ids and ticks are copied byte for byte. Nothing is applied here.

Family "mask" ([П] 1 (д), incomplete deployment of S): channel S masked by host number for the whole run, regardless of
the scenario -- mask_drop_h<i>: S taken from host h<i> (values 0, mask 0, as a host without records); mask_only_h<i>: S
kept only at host h<i>; i = 1...6 (12 copies).

Family "corrupt" ([П] 14, delay and loss of the S records): channel S rebuilt from the raw records traffic/svc_hN.jsonl
(agent) and traffic/svcsrv_hN.jsonl (server) of every run, repeating data/stand.py (service_arrays: the last record at
or before the tick end, a record older than 0.2 s is missing; the same reading, fields and rules), with
  delay_<d>    every record of S arrives d s later (d = 0.1, 0.2, 0.5, 1, 2, 5) and the age limit moves with it: the tick
               takes the last record with t + d <= its end, missing when older than 0.2 s by that arrival time -- old but
               present values (plan, section 12, fork 12). In exact arithmetic that is what the build takes at the tick
               n = d / 0.1 ticks earlier (t + d <= end(k) and end(k) - (t + d) <= 0.2 are t <= end(k - n) and
               end(k - n) - t <= 0.2), and it is computed so, on the integer tick grid of the run: data/stand.last_record
               at the end of tick k - n formed as the build forms tick ends. Tick k of the copy then holds exactly the
               values the data set holds at tick k - n (the first n ticks of a run: the build's selection at the n ticks
               before the first tick of the data set, from the same raw records). No sum t + d of floating numbers near
               1.8e9 s decides an equality of a record time and a tick end (code review of 13.11.2026, 3.3: a delay of
               0.2 s took a record one tick older in 2.3 % of the cells of d2dev);
  loss_<p>     every record is lost independently with probability p (0.1, 0.25, 0.5, 0.9) at the declared age limit
               0.2 s; one generator numpy default_rng(20261113) per copy, drawn in this order: runs by number (the order
               of the data set), hosts by number, the agent's records, then the server's (one uniform number per record
               in time order; a record is lost when its number is below p);
  burst_<L>of10  every record of every host is lost in the first L s of every 10 s from the start of the run (L = 2, 5):
               lost when its time from run_start, in whole milliseconds, lies in [10 m, 10 m + L) s -- the stand writes
               the record times rounded to the millisecond (stand/mininet/svcstate.py and flowgen.py: round(t, 3)) and
               run_start on the 100 ms grid (run_scenario.align_to_grid), so the comparison is exact and the float
               noise of the logged times (about 2e-7 s) decides nothing;
  loss_all     every record lost (equal to a delay above 0.2 s with the age limit kept).
Before writing, the rebuild without corruption is compared with the data set (service_x and service_mask byte for byte):
a difference stops the script.

    python scripts/d2p_mask_sets.py build --base d2fresh --family mask|corrupt [--only <variant> ...]
    python scripts/d2p_mask_sets.py verify --base d2fresh         # the rebuild without corruption against the data set
    python scripts/d2p_mask_sets.py list

D2P_ROOT: the tree with data/ (default: this tree). Run without DTCG_SERVICE and DTCG_DROP_FEATURES.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("build the copies without DTCG_SERVICE and DTCG_DROP_FEATURES")
TREE = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("D2P_ROOT", str(TREE))).resolve()
sys.path.insert(0, str(TREE / "src"))
from dt_catgard.data.stand import _SERVICE_SOURCE, SERVICE_MAX_AGE_S, _field, _read_jsonl, last_record  # noqa: E402
from dt_catgard.schema import N_SERVICE_FEATURES, SERVICE_FEATURE_NAMES, Role  # noqa: E402

BASES = {"d2fresh": "data/d2fresh_fig3_1", "d2rfresh": "data/d2rfresh_fig3_1"}
DEV_BASES = {"d2dev": "data/d2dev_fig3_1"}           # development data, for the tests
HOSTS = tuple(range(1, 7))
TICK_S = 0.1
LOSS_SEED = 20261113
DELAYS = (0.1, 0.2, 0.5, 1.0, 2.0, 5.0)
LOSSES = (0.1, 0.25, 0.5, 0.9)
BURSTS = (2.0, 5.0)
BURST_PERIOD_S = 10.0


def _num(x: float) -> str:
    return f"{x:g}"


def variants(family: str) -> dict:
    """{variant name: parameters} of a family."""
    if family == "mask":
        out = {}
        for h in HOSTS:
            out[f"mask_drop_h{h}"] = dict(kind="drop", host=h)
        for h in HOSTS:
            out[f"mask_only_h{h}"] = dict(kind="only", host=h)
        return out
    if family == "corrupt":
        out = {f"delay_{_num(d)}": dict(kind="delay", delay_s=d) for d in DELAYS}
        out.update({f"loss_{_num(p)}": dict(kind="loss", p=p) for p in LOSSES})
        out.update({f"burst_{_num(b)}of10": dict(kind="burst", lost_s=b, period_s=BURST_PERIOD_S) for b in BURSTS})
        out["loss_all"] = dict(kind="loss_all")
        return out
    raise ValueError(family)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def base_dir(base: str) -> Path:
    if base in BASES:
        return ROOT / BASES[base]
    if base in DEV_BASES:
        return ROOT / DEV_BASES[base]
    raise SystemExit(f"unknown base {base}: {', '.join(list(BASES) + list(DEV_BASES))}")


def load_arrays(src: Path) -> dict:
    z = np.load(src / "ticks.npz", allow_pickle=False)
    return {k: z[k] for k in z.files}


def host_columns(meta: dict) -> dict:
    """{host number: node index} from meta node_names (h1 ... h6 of fig3_1)."""
    names = list(meta["node_names"])
    return {h: names.index(f"h{h}") for h in HOSTS if f"h{h}" in names}


def mask_service(arrays: dict, meta: dict, params: dict) -> tuple:
    """(service_x, service_mask) with channel S masked by host number for every tick."""
    cols = host_columns(meta)
    if set(cols) != set(HOSTS):
        raise SystemExit(f"the data set has hosts {sorted(cols)}, the masks need h1-h6")
    sx, sm = arrays["service_x"].copy(), arrays["service_mask"].copy()
    gone = [cols[params["host"]]] if params["kind"] == "drop" else [cols[h] for h in HOSTS if h != params["host"]]
    sx[:, gone, :] = 0.0
    sm[:, gone, :] = False
    return sx, sm


# ------------------------------------------------------------------------------------------- rebuild of channel S
def _run_start(run_dir: Path) -> float:
    """t of the first run_start of the scenario log in file order (data/stand.build_from_recording)."""
    with open(run_dir / "scenario.jsonl", "r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                e = json.loads(line)
                if e["event"] == "run_start":
                    return e["t"]
    raise SystemExit(f"{run_dir}: no run_start")


def _roles(meta: dict) -> list:
    from dt_catgard.data.build import make_topology
    topo = make_topology(meta.get("topology", "fig3_1"))
    if list(topo.node_names) != list(meta["node_names"]):
        raise SystemExit("node names of the data set differ from its topology")
    return list(topo.roles)


def parse_run(run_dir: Path, meta: dict) -> dict:
    """{host node index: {"agent"|"server": (record times, {feature column: values})}} of one run, the records sorted by
    t as data/stand.service_arrays sorts them, every field read by data/stand._field."""
    roles = _roles(meta)
    names = list(meta["node_names"])
    tdir = run_dir / "traffic"
    out = {}
    for i, (n, r) in enumerate(zip(names, roles)):
        if (r.value if isinstance(r, Role) else r) != Role.HOST.value:
            continue
        src = {}
        for kind, path in (("agent", tdir / f"svc_{n}.jsonl"), ("server", tdir / f"svcsrv_{n}.jsonl")):
            recs = sorted(_read_jsonl(path), key=lambda rec: rec.get("t", 0.0))
            t = np.array([rec.get("t", 0.0) for rec in recs], np.float64)
            vals = {}
            for j, name in enumerate(SERVICE_FEATURE_NAMES):
                k, fld, zero = _SERVICE_SOURCE[name]
                if k == kind:
                    vals[j] = np.array([_field(rec, fld, zero) for rec in recs], np.float64)
            src[kind] = (t, vals)
        out[i] = src
    return out


def tick_end_of(t0: float, ticks: np.ndarray) -> np.ndarray:
    """End of every tick as data/stand.build_from_recording forms it: (0.0 + (tick + 1)·0.1) + t0."""
    return (0.0 + (ticks.astype(np.float64) + 1.0) * TICK_S) + t0


def delay_ticks(params: dict) -> int:
    """The delay of a copy in whole ticks (0 without delay); the delays of the plan are multiples of 0.1 s."""
    d = float(params.get("delay_s", 0.0))
    n = int(round(d / TICK_S))
    if abs(n * TICK_S - d) > 1e-9 or n < 0:
        raise SystemExit(f"delay {d} s is not a whole number of ticks of {TICK_S} s")
    return n


MS_PER_S = 1000


def offset_ms(t: np.ndarray, t0: float) -> np.ndarray:
    """Time of every record from run_start in whole milliseconds. t - t0 is exact in float64 (both near 1.8e9 s); the
    record times are written to the millisecond and run_start lies on the 100 ms grid, so the rounding only removes the
    float noise of the logged numbers (about 2e-7 s)."""
    return np.rint((np.asarray(t, np.float64) - t0) * MS_PER_S).astype(np.int64)


def keep_mask(t: np.ndarray, t0: float, params: dict, rng) -> np.ndarray:
    k = params["kind"]
    if k in ("none", "delay"):
        return np.ones(len(t), dtype=bool)
    if k == "loss":
        return rng.random(len(t)) >= params["p"]          # one draw per record, in time order
    if k == "burst":                                      # lost in [10 m, 10 m + L) s from run_start, exactly
        period, lost = int(round(params["period_s"] * MS_PER_S)), int(round(params["lost_s"] * MS_PER_S))
        return np.mod(offset_ms(t, t0), period) >= lost
    if k == "loss_all":
        return np.zeros(len(t), dtype=bool)
    raise ValueError(k)


def rebuild_service(src: Path, meta: dict, run_id: np.ndarray, tick: np.ndarray, params: dict, n_nodes: int,
                    runs=None, cache=None) -> tuple:
    """(service_x (T, N, 14) float32, service_mask, stats) of the data set rebuilt from the raw records with the
    corruption `params` ({"kind": "none"} = as built). runs: indices into meta run_dirs to rebuild (others stay 0 / 0);
    cache: {run index: parse_run(...)} reused across copies."""
    x = np.zeros((len(run_id), n_nodes, N_SERVICE_FEATURES), np.float32)
    m = np.zeros(x.shape, bool)
    ids = list(dict.fromkeys(run_id.tolist()))
    dirs = [Path(d) for d in meta["run_dirs"]]
    if len(ids) != len(dirs):
        raise SystemExit("run ids and meta run_dirs differ")
    rng = np.random.default_rng(LOSS_SEED) if params["kind"] == "loss" else None
    n_delay = delay_ticks(params)
    kept = total = 0
    for k, rd in enumerate(dirs):
        if runs is not None and k not in runs:
            continue
        rows = np.flatnonzero(run_id == ids[k])
        parsed = cache.get(k) if cache is not None else None
        if parsed is None:
            parsed = parse_run(rd, meta)
            if cache is not None:
                cache[k] = parsed
        t0 = _run_start(rd)
        # a delay of n ticks: the selection of the build at the end of tick k - n (integer tick grid, module docstring)
        te = tick_end_of(t0, tick[rows].astype(np.int64) - n_delay)
        for i in sorted(parsed):                                  # hosts by number (node order h1 ... h6)
            for kind in ("agent", "server"):
                t, vals = parsed[i][kind]
                keep = keep_mask(t, t0, params, rng)
                kept += int(keep.sum())
                total += len(t)
                idx = last_record(t[keep], te, SERVICE_MAX_AGE_S)
                for j, v in vals.items():
                    col = np.append(v[keep], np.nan)[idx]          # idx -1 -> nan
                    ok = np.isfinite(col)
                    x[rows[ok], i, j] = col[ok]                    # float64 -> float32, as data/stand.service_arrays
                    m[rows[ok], i, j] = True
    return x, m, dict(records=total, records_kept=kept)


def present_share(sm: np.ndarray, meta: dict) -> dict:
    cols = host_columns(meta)
    return {f"h{h}": float(sm[:, c, :].mean()) for h, c in sorted(cols.items())} | \
        {"hosts": float(sm[:, list(cols.values()), :].mean())}


# ------------------------------------------------------------------------------------------- copies
def write_copy(out: Path, arrays: dict, sx: np.ndarray, sm: np.ndarray, meta: dict, info: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    arr = dict(arrays)
    if arr["service_x"].shape != sx.shape or arr["service_x"].dtype != sx.dtype or arr["service_mask"].dtype != sm.dtype:
        raise SystemExit("the rebuilt channel S differs in shape or type from the source")
    arr["service_x"], arr["service_mask"] = sx, sm
    part = out / "ticks.part.npz"
    np.savez_compressed(part, **arr)
    part.replace(out / "ticks.npz")
    m = dict(meta)
    m["posthoc_copy"] = dict(info)
    (out / "meta.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    info = dict(info, files={"ticks.npz": sha256(out / "ticks.npz"), "meta.json": sha256(out / "meta.json")})
    (out / "copy.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")


def out_root(a) -> Path:
    return Path(a.out_root).resolve() if a.out_root else ROOT / "data" / "posthoc"


def check_out(out: Path, sources) -> None:
    for s in sources:
        s = s.resolve()
        if out.resolve() == s or s in out.resolve().parents or out.resolve() in s.parents:
            raise SystemExit(f"{out}: the copies never go into or over a source data set ({s})")


def build(a) -> int:
    src = base_dir(a.base)
    if a.base in DEV_BASES and not a.out_root:
        raise SystemExit("copies of development data only with --out-root (tests)")
    fam = variants(a.family)
    names = [v for v in fam if a.only is None or v in a.only]
    root = out_root(a) / a.base
    check_out(root, [ROOT / d for d in list(BASES.values()) + list(DEV_BASES.values())])
    meta = json.loads((src / "meta.json").read_text())
    src_sha = {f: sha256(src / f) for f in ("ticks.npz", "meta.json")}
    arrays = load_arrays(src)
    if "service_x" not in arrays:
        raise SystemExit(f"{src}: no channel S")
    n_nodes = arrays["service_x"].shape[1]
    cache = {}
    if a.family == "corrupt":
        t1 = time.time()
        x0, m0, _ = rebuild_service(src, meta, arrays["run_id"], arrays["tick"], dict(kind="none"), n_nodes, cache=cache)
        same = (x0.tobytes() == arrays["service_x"].tobytes()) and (m0.tobytes() == arrays["service_mask"].tobytes())
        print(f"{time.strftime('%H:%M:%S')} {a.base}: rebuild of channel S without corruption "
              f"{'equals' if same else 'DIFFERS FROM'} the data set ({time.time() - t1:.0f} s)", flush=True)
        if not same:
            raise SystemExit("the rebuild of channel S does not reproduce the data set: no copy written")
        del x0, m0
    done = {}
    for v in names:
        out = root / v
        if (out / "copy.json").exists():
            done[v] = json.loads((out / "copy.json").read_text())["files"]["ticks.npz"]
            continue
        params = fam[v]
        t1 = time.time()
        stats = {}
        if a.family == "mask":
            sx, sm = mask_service(arrays, meta, params)
        else:
            sx, sm, stats = rebuild_service(src, meta, arrays["run_id"], arrays["tick"], params, n_nodes, cache=cache)
        info = dict(base=a.base, source=str(src), source_sha256=src_sha, family=a.family, variant=v, params=params,
                    created=time.strftime("%Y-%m-%d %H:%M:%S %z"), script=str(Path(__file__).name),
                    script_sha256=sha256(Path(__file__)), present_source=present_share(arrays["service_mask"], meta),
                    present=present_share(sm, meta), **stats)
        write_copy(out, arrays, sx, sm, meta, info)
        done[v] = sha256(out / "ticks.npz")
        print(f"{time.strftime('%H:%M:%S')} {a.base}/{v}: written ({time.time() - t1:.0f} s), S present at hosts "
              f"{info['present']['hosts']:.4f} (source {info['present_source']['hosts']:.4f})", flush=True)
        del sx, sm
    if a.only is None:
        (root / f"{a.family}.done.json").write_text(json.dumps(dict(base=a.base, family=a.family, variants=done,
                                                                     source_sha256=src_sha,
                                                                     finished=time.strftime("%Y-%m-%d %H:%M:%S %z")),
                                                                indent=1) + "\n", encoding="utf-8")
    return 0


def verify(a) -> int:
    src = base_dir(a.base)
    meta = json.loads((src / "meta.json").read_text())
    arrays = load_arrays(src)
    x0, m0, st = rebuild_service(src, meta, arrays["run_id"], arrays["tick"], dict(kind="none"),
                                 arrays["service_x"].shape[1])
    same = (x0.tobytes() == arrays["service_x"].tobytes()) and (m0.tobytes() == arrays["service_mask"].tobytes())
    print(f"{a.base}: rebuild without corruption {'equals' if same else 'DIFFERS FROM'} the data set ({st})")
    return 0 if same else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("build", "verify", "list"))
    ap.add_argument("--base", default="d2fresh")
    ap.add_argument("--family", choices=("mask", "corrupt"), default="mask")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--out-root", default=None, help="instead of data/posthoc (tests on development data)")
    a = ap.parse_args()
    if a.mode == "list":
        for fam in ("mask", "corrupt"):
            for v, p in variants(fam).items():
                print(f"{fam:8s} {v:16s} {p}")
        return 0
    return build(a) if a.mode == "build" else verify(a)


if __name__ == "__main__":
    sys.exit(main())
