"""[P] 11 of the post hoc plan of article D2 (docs/article_d2/protocol_posthoc.md of the main repository, declared
13.11.2026 before any code): the cost of the agent of channel S, from the records of the runs (not from any model).

Pairs (host, run): every run of the data sets of the D2 series (meta.json -> run_dirs of d2dev, d2fresh, d2u, d2s, d2fdev,
d2ffresh, d2rdev, d2rfresh; d2fdev and d2rdev as the parts of the hashed union sets d2fdevu and d2rdevu) and the five
pilot runs with the agent (stand/scripts/d2pilot_eval.RUNS with S); deferred and technical directories are not in these
lists. Cost of a pair: 100 * (cpu_user_s + cpu_sys_s) / wall_s of traffic/svc_<host>_summary.json, by
d2pilot_eval.agent_cost itself. Connections of the pair: the median and the peak of the field `established` of the
agent's records traffic/svc_<host>.jsonl (records with an error skipped).
Per series (and all pairs together): pairs, runs, minimum, median, maximum, pairs above 3 %; Spearman's rank
correlation of the cost with the median and with the peak of `established`. Intervals (two-sided 95 % percentile):
bootstrap over the runs (all hosts of a drawn run together), 10 000 replicates, generator default_rng(20261113 + 1100),
drawn per series in the order of SERIES_ORDER and then for all pairs, one run draw per row used for the median and both
correlations. Minimum, maximum and the count above 3 % are counts of the recorded set (no interval).
Measurement outside Mininet: d2pilot/check/a1.json (shared TCP table) and a2.json (own table), the same formula.

Main mode: only on the tagged code (d2p_common.require_tag), 10 000 replicates; --dev: the pilot and the development
series only;
--selfcheck: the inputs of the pilot and the published pilot costs (results/d2pilot/summary.json) reproduced exactly.

    PYTHONPATH=src python scripts/d2p_11_agent_cost.py [--dev | --selfcheck] [--workers 24]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d2p_common as C  # noqa: E402
import d2p_runboot as R  # noqa: E402

sys.path.insert(0, str(C.ROOT / "stand" / "scripts"))
import d2pilot_eval as P  # noqa: E402

try:
    import orjson
    _loads = orjson.loads
except ImportError:                     # the same values, slower
    _loads = json.loads

ITEM = 11
PILOT_DIR = C.ROOT / "runs" / "stand" / "d2pilot"
PILOT_RUNS = tuple(f"r{seed}_{server}_{s}" for _no, seed, server, s in P.RUNS if s == "S")
PILOT_SUMMARY = C.ROOT / "results" / "d2pilot" / "summary.json"
OUTSIDE = {"a1": C.ROOT / "d2pilot" / "check" / "a1.json", "a2": C.ROOT / "d2pilot" / "check" / "a2.json"}
SERIES_ORDER = ("d2pilot",) + R.ALL_SERIES
LIMIT_PCT = 3.0


def cpu_pct(s: dict) -> float:
    """The formula of d2pilot_eval.agent_cost for one summary."""
    return 100.0 * (s["cpu_user_s"] + s["cpu_sys_s"]) / max(1e-9, s["wall_s"])


def stand_dir(run_dir: Path) -> Path:
    """The recorded run behind a replay directory of a data set (its traffic link; SOURCE.txt agrees)."""
    tr = Path(run_dir) / "traffic"
    sd = tr.resolve().parent
    src = Path(run_dir) / "SOURCE.txt"
    if src.exists() and Path(src.read_text().strip()).resolve() != sd:
        raise C.InputMismatch(f"{run_dir}: SOURCE.txt and the traffic link point to different runs")
    if sd.name != Path(run_dir).name:
        raise C.InputMismatch(f"{run_dir}: traffic of another run ({sd})")
    return sd


def established(path: Path):
    """(sha256, records without error, records with error, unreadable lines, median, peak) of `established`."""
    raw = path.read_bytes()
    vals, err, bad = [], 0, 0
    for line in raw.splitlines():
        if not line.strip():
            continue
        try:
            r = _loads(line)
        except ValueError:
            bad += 1
            continue
        if "error" in r:
            err += 1
            continue
        v = r.get("established")
        if v is None:
            bad += 1
            continue
        vals.append(v)
    a = np.asarray(vals, dtype=np.float64)
    return (hashlib.sha256(raw).hexdigest(), len(vals), err, bad,
            float(np.median(a)) if len(a) else None, float(a.max()) if len(a) else None)


def run_task(args):
    """Pairs of one run and the sha256 of the files read."""
    series, sdir = args
    sdir = Path(sdir)
    cost = P.agent_cost(str(sdir))
    rows, hashes = [], {}
    for h, c in sorted(cost.items(), key=lambda kv: (len(kv[0]), kv[0])):
        sp = sdir / "traffic" / f"svc_{h}_summary.json"
        hashes[str(sp)] = hashlib.sha256(sp.read_bytes()).hexdigest()
        jp = sdir / "traffic" / f"svc_{h}.jsonl"
        sha, n, err, bad, med, peak = established(jp)
        hashes[str(jp)] = sha
        rows.append(dict(series=series, run=sdir.name, host=h, cpu_pct=c["cpu_pct"], ticks=c["ticks"], errors=c["errors"],
                         wall_s=c["wall_s"], records=n, error_records=err, unreadable_lines=bad, est_median=med,
                         est_peak=peak))
    if not rows:
        raise C.InputMismatch(f"{sdir}: no agent summaries")
    return rows, hashes


def series_runs(series: str, dev: bool) -> list:
    if series == "d2pilot":
        return [PILOT_DIR / n for n in PILOT_RUNS]
    return [stand_dir(rd) for rd in R.series_run_dirs(series, dev)]


def collect(series_list, dev: bool, workers: int):
    """(pairs, {record file: sha256}) of the runs of the series."""
    tasks = [(s, str(d)) for s in series_list for d in series_runs(s, dev)]
    if workers <= 1:
        out = [run_task(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            out = list(ex.map(run_task, tasks, chunksize=2))
    rows, hashes = [], {}
    for rs, hs in out:
        rows += rs
        hashes.update(hs)
    return rows, hashes


def write_hashes(hashes: dict, path: Path) -> None:
    """The sha256 of every agent file read (summaries and records), one line each; the list is an input of the summary."""
    path.write_text("".join(f"{h}  {C.rel(p)}\n" for p, h in sorted(hashes.items(), key=lambda kv: C.rel(kv[0]))),
                    encoding="utf-8")
    C.record_input(path)


def weighted_median(values_sorted: np.ndarray, w_sorted: np.ndarray) -> float:
    """np.median of the sample in which the sorted value i appears w_sorted[i] times (integer weights)."""
    cw = np.cumsum(w_sorted)
    n = int(round(cw[-1]))
    if n <= 0:
        return float("nan")
    if n % 2:
        return float(values_sorted[np.searchsorted(cw, (n + 1) // 2)])
    return float(0.5 * (values_sorted[np.searchsorted(cw, n // 2)] + values_sorted[np.searchsorted(cw, n // 2 + 1)]))


def describe(rows: list, gen: np.random.Generator, n_boot: int) -> dict:
    cpu = np.array([r["cpu_pct"] for r in rows], dtype=np.float64)
    runs = sorted({(r["series"], r["run"]) for r in rows})
    pos = {k: i for i, k in enumerate(runs)}
    ri = np.array([pos[(r["series"], r["run"])] for r in rows], dtype=np.int64)
    rr = gen.integers(0, len(runs), (n_boot, len(runs)))
    W = C.run_weights(rr, len(runs))
    order = np.argsort(cpu, kind="stable")
    med_reps = np.array([weighted_median(cpu[order], W[b][ri][order]) for b in range(n_boot)])
    out = dict(pairs=len(rows), runs=len(runs), min=float(cpu.min()), max=float(cpu.max()),
               median=R.interval(float(np.median(cpu)), med_reps), above_3_pct=int((cpu > LIMIT_PCT).sum()),
               errors_total=int(sum(r["errors"] for r in rows)),
               unreadable_lines_total=int(sum(r["unreadable_lines"] for r in rows)))
    for key in ("est_median", "est_peak"):
        ok = np.array([r[key] is not None for r in rows])
        y = np.array([r[key] if r[key] is not None else np.nan for r in rows], dtype=np.float64)
        sp = R.Spearman(cpu[ok], y[ok], ri[ok])
        out[f"spearman_cpu_{key}"] = dict(R.interval(sp.value(), sp.replicates(W)), pairs=int(ok.sum()))
    out["established_median_range"] = [float(np.nanmin([r["est_median"] for r in rows if r["est_median"] is not None])),
                                       float(np.nanmax([r["est_median"] for r in rows if r["est_median"] is not None]))]
    out["established_peak_max"] = float(max(r["est_peak"] for r in rows if r["est_peak"] is not None))
    return out


def outside_mininet() -> dict:
    """a1.json, a2.json: tracked and unchanged in git, the cost by the same formula."""
    out = {}
    for k, p in OUTSIDE.items():
        if not C.git("ls-files", "--", C.rel(p)):
            raise C.InputMismatch(f"{C.rel(p)}: not in git (declared to be committed with the plan, section 1)")
        if C.git("status", "--porcelain", "--", C.rel(p)):
            raise C.InputMismatch(f"{C.rel(p)}: differs from the committed file")
        s = json.loads(p.read_text())
        C.record_input(p)
        # the conditions as the journal of 04.11 10:31 records them (docs/article_d2/log.md; protocol_pilot.md, section 10)
        out[k] = dict(cpu_pct=cpu_pct(s), wall_s=s["wall_s"], ticks=s["ticks"], errors=s["errors"],
                      table={"a1": "общая таблица TCP машины (tcp_ehash_entries 524 288, tcp_child_ehash_entries 0)",
                             "a2": "своя таблица пространства имён на 1024 ячейки (tcp_child_ehash_entries 1024)"}[k])
    return out


def selfcheck(rows: list) -> C.Check:
    """The pilot's published costs of every host of the five runs with the agent and their maximum (G3)."""
    chk = C.Check("цена агента в пилоте (results/d2pilot/summary.json)")
    pub = json.loads(PILOT_SUMMARY.read_text())
    C.record_input(PILOT_SUMMARY)
    got = {}
    for r in rows:
        if r["series"] == "d2pilot":
            got[(r["run"], r["host"])] = r["cpu_pct"]
    for name in PILOT_RUNS:
        seed, server, s = name[1:].split("_")
        cost = pub["runs"][f"{seed}|{server}|{s}"]["cost"]
        chk.equal(f"{name}: hosts", sorted(cost), sorted(h for (n, h) in got if n == name))
        for h, c in cost.items():
            chk.close(f"{name} {h} cpu_pct", got.get((name, h)), c["cpu_pct"], 0.0)
    chk.close("cpu_max_pct", max(got.values()), pub["cpu_max_pct"], 0.0)
    return chk


def report_md(res: dict) -> str:
    f = lambda x, nd=2: "—" if x is None else f"{x:.{nd}f}".replace(".", ",")   # noqa: E731
    iv = lambda d, nd=2: f"{f(d['value'], nd)} [{f(d['lo'], nd)}; {f(d['hi'], nd)}]"   # noqa: E731
    L = ["# [П] 11. Цена агента канала S", "",
         "Доля ядра агента на пару «хост, прогон»: 100 · (cpu_user_s + cpu_sys_s) / wall_s (`d2pilot_eval.agent_cost`). "
         "Прогоны — `meta.json → run_dirs` наборов серий и пять прогонов пилота с агентом. Интервалы — бутстреп по прогонам, "
         f"{res['n_boot']} повторов. Соединения — поле `established` отсчётов агента.", "",
         "| Серия | Пар | Прогонов | Мин., % | Медиана, % | Макс., % | Пар выше 3 % | Спирмен с медианой established | Спирмен с пиком established |",
         "|---|---|---|---|---|---|---|---|---|"]
    for s, d in res["series"].items():
        L.append(f"| {s} | {d['pairs']} | {d['runs']} | {f(d['min'])} | {iv(d['median'])} | {f(d['max'])} | {d['above_3_pct']} | "
                 f"{iv(d['spearman_cpu_est_median'], 3)} | {iv(d['spearman_cpu_est_peak'], 3)} |")
    a = res["all"]
    L.append(f"| все | {a['pairs']} | {a['runs']} | {f(a['min'])} | {iv(a['median'])} | {f(a['max'])} | {a['above_3_pct']} | "
             f"{iv(a['spearman_cpu_est_median'], 3)} | {iv(a['spearman_cpu_est_peak'], 3)} |")
    L += ["", "Замер вне Mininet (5 с, `d2pilot/check`):", "", "| Файл | Таблица TCP | Доля ядра, % | wall, с | Отсчётов |",
          "|---|---|---|---|---|"]
    for k, d in res["outside_mininet"].items():
        L.append(f"| {k}.json | {d['table']} | {f(d['cpu_pct'])} | {f(d['wall_s'], 3)} | {d['ticks']} |")
    L += ["", f"Все пары — `{res['pairs_file']}`."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    C.add_args(ap)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 1) - 8))
    a = ap.parse_args()
    if a.selfcheck:
        rows, _h = collect(("d2pilot",), True, a.workers)
        chk = selfcheck(rows)
        print(chk.md())
        chk.raise_if_failed()
        return 0
    C.require_tag(a.dev)
    C.require_boot(a.dev, a.boot)
    series_list = ("d2pilot",) + (R.DEV_SERIES if a.dev else R.ALL_SERIES)
    rows, hashes = collect(series_list, a.dev, a.workers)
    chk = selfcheck(rows)
    chk.raise_if_failed()
    name = "dev_summary" if a.dev else "summary"
    write_hashes(hashes, C.OUT(ITEM) / f"{name}_records_sha256.txt")
    gen = C.rng(ITEM)
    res = dict(series={}, n_boot=a.boot, limit_pct=LIMIT_PCT, pilot_runs=list(PILOT_RUNS))
    for s in series_list:
        res["series"][s] = describe([r for r in rows if r["series"] == s], gen, a.boot)
    res["all"] = describe(rows, gen, a.boot)
    res["outside_mininet"] = outside_mininet()
    res["selfcheck"] = chk.result()
    pairs = C.OUT(ITEM) / f"{name}_pairs.csv"
    import pandas as pd
    pd.DataFrame(rows).to_csv(pairs, index=False)
    res["pairs_file"] = C.rel(pairs)
    C.write_summary(ITEM, res, report_md(res), name=name, mode="dev" if a.dev else "main", n_boot=a.boot)
    print(report_md(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
