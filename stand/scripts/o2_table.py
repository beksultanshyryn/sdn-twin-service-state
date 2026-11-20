"""Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10): the table of the measurement.

Reads cells.jsonl and conditions_{start,end}.json of the main part (root namespace of the machine, its TCP table) and of
the part with sudo (own namespace, a table of 4096 buckets), as stand/scripts/o2_measure.sh writes them, and writes
summary.md and summary.json:
- every cell (in the order of the run);
- per (part, collector, placement, N, f) the mean and the range over the repeats of the cost (% of one core: user + sys
  CPU time of the cell process during the call of the collector's main(), getrusage(RUSAGE_SELF) as in
  svcstate.py:180-185, over the wall time of that call; o2_agent.py cell), of the cross-check from the collector's own
  summary (which also counts the start of the interpreter), of the achieved rate (samples without an error per second)
  and of the established connections (ss before and after each cell, and the count in the collector's samples);
- the expectations E1-E7 written before the measurement (section 10) next to the measured means; a mean inside the
  stated band is "in the band"; N = 0 pools both placements (the same condition: no connections);
- the rule of section 10 for the text evaluated: E1 confirmed or not; the cost at 10^4 connections of the service port
  and 10 Hz above 10 % or not; for every N the highest frequency with a cost of at most 3 %.
Only the agent svcstate.py is compared with the expectations and the rule; the collector srvext.py, when measured, gets
its own tables. A cell enters the means when it has a cost (not skipped, no exception).

    python -I stand/scripts/o2_table.py [--main DIR] [--netns DIR] [--out DIR] [--check]

Defaults: runs/article_d2/o2/main, runs/article_d2/o2/netns and results/article_d2/o2 of this tree; an empty DIR leaves
the part out. --check: cells of a pipeline check (o2_measure.sh --check) are allowed; they are never written to
results/article_d2/o2.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [p for p in (HERE, os.path.join(TREE, "stand", "mininet"), os.path.join(TREE, "src"))
                if p not in sys.path]
import o2_agent as A  # noqa: E402

DEFAULT_MAIN = os.path.join(TREE, "runs", "article_d2", "o2", "main")
DEFAULT_NETNS = os.path.join(TREE, "runs", "article_d2", "o2", "netns")
DEFAULT_OUT = os.path.join(TREE, "results", "article_d2", "o2")
PARTS = ("main", "netns")
LIMIT_PCT = 3.0             # section 10, rule for the text: the highest frequency with a cost not above 3 %
OVER_PCT = 10.0             # section 10, rule for the text: cost at 10^4 connections of the port and 10 Hz above 10 %
E1_BAND = (6.5, 7.5)
PART_RU = {"main": "основная часть (без sudo, корневое пространство, таблица машины)",
           "netns": "часть с sudo (своё пространство, таблица 4096)"}
PART_SHORT = {"main": "основная", "netns": "sudo, 4096"}
PLACE_RU = {"service": "порт службы", "other": "другой порт", None: "без соединений"}
# Section 10, "Ожидание, записанное до замера" (estimates from the pilot records, inventory B, lines 578-592).
# placement None: N = 0 with both placements pooled; measure "increment": cost minus the measured E1.
EXPECT = (
    dict(id="E1", part="main", placement=None, n=0, hz=10, measure="cost_pct", lo=6.5, hi=7.5, expected="6,5-7,5 %"),
    dict(id="E2", part="main", placement=None, n=0, hz=1, measure="cost_pct", lo=0.6, hi=0.8, expected="0,6-0,8 %"),
    dict(id="E3", part="main", placement="service", n=1_000, hz=10, measure="cost_pct", lo=10.0, hi=12.0,
         expected="10-12 %"),
    dict(id="E3", part="main", placement="service", n=10_000, hz=10, measure="cost_pct", lo=40.0, hi=55.0,
         expected="40-55 %"),
    dict(id="E3", part="main", placement="service", n=50_000, hz=10, measure="achieved_hz", lo=4.0, hi=5.0,
         expected="не держит 10 Гц: около 4-5 Гц"),
    dict(id="E3", part="main", placement="service", n=100_000, hz=10, measure="achieved_hz", lo=2.0, hi=2.5,
         expected="не держит 10 Гц: около 2-2,5 Гц"),
    dict(id="E4", part="main", placement="service", n=10_000, hz=1, measure="cost_pct", lo=4.0, hi=6.0,
         expected="4-6 %"),
    dict(id="E4", part="main", placement="service", n=50_000, hz=1, measure="cost_pct", lo=18.0, hi=24.0,
         expected="18-24 %"),
    dict(id="E4", part="main", placement="service", n=100_000, hz=1, measure="cost_pct", lo=36.0, hi=47.0,
         expected="36-47 %"),
) + tuple(
    dict(id="E5", part="main", placement="other", n=n, hz=10, measure="increment", lo=None, hi=2.0,
         expected="прибавка к E1 не больше 1-2 п. п.") for n in (1_000, 10_000, 50_000, 100_000)
) + (
    dict(id="E6", part="netns", placement=None, n=0, hz=10, measure="cost_pct", lo=1.0, hi=2.0, expected="1-2 %"),
    dict(id="E7", part="netns", placement="service", n=1_000, hz=10, measure="cost_pct", lo=3.0, hi=6.0,
         expected="3-6 % (E3 − (E1 − E6))"),
    dict(id="E7", part="netns", placement="service", n=10_000, hz=10, measure="cost_pct", lo=33.0, hi=50.0,
         expected="33-50 % (E3 − (E1 − E6))"),
)
ORDER = dict(part={p: i for i, p in enumerate(PARTS)}, collector={c: i for i, c in enumerate(A.COLLECTORS)},
             placement={"service": 0, "other": 1})


# ------------------------------------------------------------------------------------------------------- inputs
def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(p):
    p = os.path.abspath(p)
    return os.path.relpath(p, TREE) if p.startswith(TREE + os.sep) else p


def load_part(d):
    """(cells, conditions {start, end}, input record) of one part directory; ([], {}, None) when it has no cells."""
    if not d:
        return [], {}, None
    path = os.path.join(d, "cells.jsonl")
    if not os.path.isfile(path):
        return [], {}, None
    cells, bad = [], 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                c = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if isinstance(c, dict):
                cells.append(c)
            else:
                bad += 1
    cond = {k: _read_json(os.path.join(d, "conditions_%s.json" % k)) for k in ("start", "end")}
    return cells, cond, dict(path=_rel(path), sha256=_sha256(path), cells=len(cells), unreadable_lines=bad)


# ------------------------------------------------------------------------------------------------------ measures
def usable(c):
    return isinstance(c.get("cost_pct"), (int, float)) and not c.get("skipped") and not c.get("exception")


def stats(vals):
    v = [x for x in vals if isinstance(x, (int, float)) and not isinstance(x, bool)]
    if not v:
        return None
    return dict(mean=sum(v) / len(v), min=min(v), max=max(v), k=len(v))


def select(cells, part, collector="svcstate", placement=None, n=None, hz=None):
    return [c for c in cells if usable(c) and c.get("part") == part and c.get("collector") == collector
            and (placement is None or c.get("placement") == placement) and (n is None or c.get("n") == n)
            and (hz is None or c.get("hz") == hz)]


def measured(cells, part, placement, n, hz, measure="cost_pct", collector="svcstate"):
    return stats([c.get(measure) for c in select(cells, part, collector, placement, n, hz)])


def _key(c):
    return (ORDER["part"].get(c.get("part"), 9), ORDER["collector"].get(c.get("collector"), 9),
            ORDER["placement"].get(c.get("placement"), 9), c.get("n") or 0, c.get("hz") or 0)


def groups(cells):
    """Per (part, collector, placement, N, Hz): counts and the statistics over the repeats."""
    keys = sorted({(c.get("part"), c.get("collector"), c.get("placement"), c.get("n"), c.get("hz")) for c in cells},
                  key=lambda k: _key(dict(part=k[0], collector=k[1], placement=k[2], n=k[3], hz=k[4])))
    out = []
    for part, coll, place, n, hz in keys:
        sel = [c for c in cells if (c.get("part"), c.get("collector"), c.get("placement"), c.get("n"),
                                    c.get("hz")) == (part, coll, place, n, hz)]
        good = [c for c in sel if usable(c)]
        out.append(dict(part=part, collector=coll, placement=place, n=n, hz=hz, cells=len(sel), usable=len(good),
                        cost_pct=stats([c["cost_pct"] for c in good]),
                        cost_summary_pct=stats([c.get("cost_summary_pct") for c in good]),
                        achieved_hz=stats([c.get("achieved_hz") for c in good]),
                        errors=sum(c.get("errors") or 0 for c in good),
                        est_pre=stats([c.get("est_pre") for c in sel]),
                        est_post=stats([c.get("est_post") for c in sel]),
                        agent_est=stats([(c.get("records") or {}).get("est_median") for c in good]),
                        machine_busy_pct=stats([c.get("machine_busy_pct") for c in sel]),
                        load1=stats([(c.get("load_pre") or {}).get("load1") for c in sel])))
    return out


def expectations(cells):
    e1 = measured(cells, "main", None, 0, 10)
    e6 = measured(cells, "netns", None, 0, 10)
    rows = []
    for e in EXPECT:
        r = dict(e)
        if e["measure"] == "increment":
            st = measured(cells, e["part"], e["placement"], e["n"], e["hz"])
            r["measured"] = (dict(mean=st["mean"] - e1["mean"], min=st["min"] - e1["mean"], max=st["max"] - e1["mean"],
                                  k=st["k"], cost=st, e1=e1["mean"]) if st and e1 else None)
        else:
            r["measured"] = measured(cells, e["part"], e["placement"], e["n"], e["hz"], e["measure"])
        m = r["measured"]
        r["in_band"] = (None if m is None else
                        (e["lo"] is None or m["mean"] >= e["lo"]) and (e["hi"] is None or m["mean"] <= e["hi"]))
        if e["id"] == "E7":
            e3 = measured(cells, "main", "service", e["n"], 10)
            r["by_formula"] = e3["mean"] - (e1["mean"] - e6["mean"]) if e3 and e1 and e6 else None
        rows.append(r)
    return rows


def text_rule(cells):
    """Section 10, "Правило для текста"."""
    e1 = measured(cells, "main", None, 0, 10)
    c10k = measured(cells, "main", "service", 10_000, 10)
    best = []
    for part, place in (("main", "service"), ("main", "other"), ("netns", "service")):
        for n in A.N_GRID[part]:
            costs = {hz: measured(cells, part, place, n, hz) for hz in A.FREQS_HZ}
            seen = {hz: v["mean"] for hz, v in costs.items() if v is not None}
            under = [hz for hz, v in seen.items() if v <= LIMIT_PCT]
            best.append(dict(part=part, placement=place, n=n, rule=(part, place) == ("main", "service"),
                             measured=bool(seen), highest_hz=(max(under) if under else None) if seen else None,
                             costs=seen))
    e1_ok = None if e1 is None else E1_BAND[0] <= e1["mean"] <= E1_BAND[1]
    over = None if c10k is None else c10k["mean"] > OVER_PCT
    st = []
    if e1 is None:
        st.append("E1 не измерено.")
    elif e1_ok:
        st.append("E1 подтверждается (%s %%): текст прямо говорит, что при таблице по умолчанию агент при 10 Гц стоит "
                  "около 7 %% ядра до любых соединений, а таблица на 4096 ячеек была настройкой стенда."
                  % fnum(e1["mean"]))
    else:
        st.append("E1 не подтверждается (%s %% при ожидании 6,5-7,5 %%): этой фразы правила в тексте нет; таблица идёт "
                  "как получена." % fnum(e1["mean"]))
    if c10k is None:
        st.append("Цена при 10⁴ соединений порта службы и 10 Гц не измерена.")
    elif over:
        st.append("Цена при 10⁴ соединений порта службы и 10 Гц %s %% выше 10 %%: текст называет для каждого N "
                  "наибольшую частоту с ценой не выше 3 %% (таблица ниже) и говорит, что агент с полной выгрузкой на "
                  "Python для нагруженного сервера не годится; агрегирование в ядре идёт как дальнейшая работа."
                  % fnum(c10k["mean"]))
    else:
        st.append("Цена при 10⁴ соединений порта службы и 10 Гц %s %% не выше 10 %%: вторая часть правила не "
                  "применяется; таблица наибольших частот ниже описательная." % fnum(c10k["mean"]))
    return dict(e1_pct=e1 and e1["mean"], e1_band=list(E1_BAND), e1_confirmed=e1_ok,
                cost_10k_10hz_pct=c10k and c10k["mean"], over_10_pct=over, limit_pct=LIMIT_PCT, highest_hz=best,
                statements=st)


# ------------------------------------------------------------------------------------------------------ markdown
def fnum(x, nd=2):
    return "—" if x is None else ("%.*f" % (nd, x)).replace(".", ",")


def fstat(st, nd=2):
    if not st:
        return "—"
    if st["k"] == 1 or st["min"] == st["max"]:
        return fnum(st["mean"], nd)
    return "%s [%s; %s]" % (fnum(st["mean"], nd), fnum(st["min"], nd), fnum(st["max"], nd))


def frange(st, nd=0):
    if not st:
        return "—"
    return fnum(st["min"], nd) if st["min"] == st["max"] else "%s–%s" % (fnum(st["min"], nd), fnum(st["max"], nd))


def fn(n):
    return "—" if n is None else "{:,}".format(n).replace(",", " ")


def _matrix(gs, part, coll, place, field, nd):
    rows = [g for g in gs if (g["part"], g["collector"], g["placement"]) == (part, coll, place)]
    if not rows:
        return []
    ns = sorted({g["n"] for g in rows})
    lines = ["| N | " + " | ".join("%d Гц" % hz for hz in A.FREQS_HZ) + " |", "|---|" + "---|" * len(A.FREQS_HZ)]
    for n in ns:
        cell = {g["hz"]: g for g in rows if g["n"] == n}
        lines.append("| %s | " % fn(n) + " | ".join(fstat(cell[hz][field], nd) if hz in cell else "—"
                                                    for hz in A.FREQS_HZ) + " |")
    return lines


def _cond_value(cond, *path):
    v = cond
    for k in path:
        if not isinstance(v, dict):
            return None
        v = v.get(k)
    return v


def conditions_md(conds, cells):
    parts = [p for p in PARTS if conds.get(p)]
    if not parts:
        return ["Условий нет (нет conditions_start.json)."]
    head = "| | " + " | ".join(PART_RU[p] for p in parts) + " |"
    lines = [head, "|---|" + "---|" * len(parts)]

    def row(name, fn_):
        lines.append("| %s | " % name + " | ".join(str(fn_(p)) for p in parts) + " |")

    def st(p, *k):
        return _cond_value(conds[p], "start", *k)

    def en(p, *k):
        return _cond_value(conds[p], "end", *k)

    row("Начало — конец", lambda p: "%s — %s" % (st(p, "date") or "—", en(p, "date") or "—"))
    row("Машина", lambda p: "%s; %s, %s потоков; регулятор частоты %s" % (st(p, "host"), st(p, "cpu_model"),
                                                                            st(p, "cpus"), st(p, "governor")))
    row("Ядро", lambda p: st(p, "kernel"))
    row("Таблица TCP пространства (net.ipv4.tcp_ehash_entries)",
        lambda p: st(p, "sysctl", "net.ipv4.tcp_ehash_entries"))
    row("net.ipv4.tcp_child_ehash_entries корневого пространства (в начале / в конце)",
        lambda p: "%s / %s" % (st(p, "root_tcp_child_ehash_entries"), en(p, "root_tcp_child_ehash_entries")))
    row("somaxconn; ip_local_port_range; ulimit -n", lambda p: "%s; %s; %s" % (
        st(p, "sysctl", "net.core.somaxconn"), st(p, "sysctl", "net.ipv4.ip_local_port_range"),
        "/".join(str(x) for x in (st(p, "nofile") or []))))
    row("Держатель", lambda p: st(p, "nginx"))
    row("load 1 мин перед ячейками (мин.–макс.)",
        lambda p: frange(stats([(c.get("load_pre") or {}).get("load1") for c in cells if c.get("part") == p]), 2))
    row("Занятость всех потоков машины за ячейку, % (мин.–макс.)",
        lambda p: frange(stats([c.get("machine_busy_pct") for c in cells if c.get("part") == p]), 1))
    row("Службы видеокарты (в начале / в конце)", lambda p: "; ".join(
        "%s %s / %s" % (s.split(".")[0], (st(p, "gpu", "services") or {}).get(s),
                        (en(p, "gpu", "services") or {}).get(s))
        for s in A.GPU_SERVICES))
    row("Процессы на видеокарте (в начале / в конце)", lambda p: "%s / %s" % (
        _procs(st(p, "gpu", "processes")), _procs(en(p, "gpu", "processes"))))
    row("Видеокарта (в начале)", lambda p: st(p, "gpu", "gpus"))
    row("svcstate.py, sha256", lambda p: "%s (%s)" % (
        (st(p, "code") or {}).get("stand/mininet/svcstate.py") or "",
        "как в метке d2r" if st(p, "svcstate_d2r") else "НЕ как в метке d2r"))
    row("srvext.py, sha256", lambda p: (st(p, "code") or {}).get("stand/mininet/srvext.py") or "нет файла")
    # git under sudo appends its warnings (unreadable /root/.config/git/ignore) to the describe output: the first line
    row("Код (git describe)", lambda p: (st(p, "git", "describe") or "—").splitlines()[0])
    return lines


def _procs(ps):
    if not ps:
        return "нет"
    return ", ".join("%s (%s, %s)" % (x.get("pid"), x.get("user"), x.get("used_memory")) for x in ps)


def markdown(res):
    cells, gs, ex, rule = res["cells"], res["groups"], res["expectations"], res["rule"]
    check = res["meta"]["check"]
    L = ["# [О] 2. Цена агента канала S вне Mininet" + (" (проверка конвейера, не итог)" if check else ""), ""]
    if check:
        L += ["**Проверка конвейера: малые N, короткие ячейки, один повтор. Числа не являются итогом замера.**", ""]
    L += ["Протокол: `docs/article_d2/protocol_o1.md`, разд. 10 (объявлен 14.11.2026). Агент — "
          "`stand/mininet/svcstate.py` метки d2r без правок, частота задана через `svcstate.EVERY_S`. Доля ядра — "
          "процессорное время (user + sys, `getrusage(RUSAGE_SELF)`, как в `svcstate.py:180-185`) процесса ячейки за "
          "вызов `main()` агента, делённое на время этого вызова: числитель и знаменатель за один и тот же отрезок, "
          "без запуска интерпретатора и импорта. «По сводке, %» — проверка по сводке самого агента (формула "
          "`d2pilot_eval.agent_cost`), где процессорное время считается от запуска процесса. Достигнутая частота — "
          "отсчёты без ошибок на секунду вызова. Соединения держит nginx "
          "1.24.0 в пространстве пользователя (`o2_hold.sh`), клиенты с 127.0.0.1-127.0.0.4, по одному запросу "
          "keep-alive на соединение; агент всегда смотрит порт службы 8000, «другой порт» — 8010. В таблицах — среднее "
          "по повторам и [мин.; макс.]. Таблица идёт в статью как получена, с условиями.", ""]
    L += ["## Условия", ""] + conditions_md(res["conditions"], cells) + [""]
    for coll in A.COLLECTORS:
        have = [g for g in gs if g["collector"] == coll]
        if not have:
            continue
        name = "Агент svcstate.py" if coll == "svcstate" else "Сборщик srvext.py"
        L += ["## %s: доля ядра и частота" % name, ""]
        for part in PARTS:
            for place in ("service", "other"):
                m = _matrix(gs, part, coll, place, "cost_pct", 2)
                if not m:
                    continue
                L += ["### %s, %s: доля ядра, %%" % (PART_RU[part], PLACE_RU[place]), ""] + m + [""]
                L += ["### %s, %s: достигнутая частота, Гц" % (PART_RU[part], PLACE_RU[place]), ""]
                L += _matrix(gs, part, coll, place, "achieved_hz", 2) + [""]
    L += ["## Соединения", "", "Установленные соединения на порту размещения: `ss` до и после каждой ячейки "
          "(мин.–макс. по ячейкам); «видит сборщик» — медиана поля `established` отсчётов svcstate.py или `open` "
          "отсчётов srvext.py (порт службы, мин.–макс. по ячейкам).", "",
          "| Часть | Сборщик | Размещение | N | До ячейки | После ячейки | Видит сборщик |",
          "|---|---|---|---|---|---|---|"]
    seen = []
    for g in gs:
        k = (g["part"], g["collector"], g["placement"], g["n"])
        if k in seen:
            continue
        seen.append(k)
        sel = [c for c in cells if (c.get("part"), c.get("collector"), c.get("placement"), c.get("n")) == k]
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            PART_SHORT.get(k[0], k[0]), k[1], PLACE_RU.get(k[2], k[2]), fn(k[3]),
            frange(stats([c.get("est_pre") for c in sel])), frange(stats([c.get("est_post") for c in sel])),
            frange(stats([(c.get("records") or {}).get("est_median") for c in sel if usable(c)]))))
    L += ["", "## Ожидание E1-E7 (записано до замера)", "",
          "| | Ячейка | Ожидание | Измерено | В полосе |", "|---|---|---|---|---|"]
    for r in ex:
        unit = " Гц" if r["measure"] == "achieved_hz" else (" п. п." if r["measure"] == "increment" else " %")
        cell = "%s, %s, N = %s, %d Гц" % (PART_SHORT[r["part"]], PLACE_RU[r["placement"]], fn(r["n"]), r["hz"])
        meas = fstat(r["measured"]) + unit if r["measured"] else "не измерено"
        if r["measure"] == "increment" and r["measured"]:
            meas += " (доля ядра %s %%, E1 %s %%)" % (fstat(r["measured"]["cost"]), fnum(r["measured"]["e1"]))
        if r["id"] == "E7" and r.get("by_formula") is not None:
            meas += "; по формуле из измеренных %s %%" % fnum(r["by_formula"])
        verdict = "—" if r["in_band"] is None else ("да" if r["in_band"] else "нет")
        L.append("| %s | %s | %s | %s | %s |" % (r["id"], cell, r["expected"], meas, verdict))
    L += ["", "## Правило для текста (разд. 10)", ""] + ["- " + s for s in rule["statements"]] + [""]
    L += ["Наибольшая частота с ценой не выше 3 % (среднее по повторам; «нет» — ни одна из частот 1, 2, 5, 10 Гц). "
          "Правило относится к строке «основная, порт службы»; две другие описательные.", "",
          "| N | основная, порт службы | основная, другой порт | sudo, 4096, порт службы |", "|---|---|---|---|"]
    by = {(b["part"], b["placement"], b["n"]): b for b in rule["highest_hz"]}
    for n in A.N_GRID["main"]:
        vals = []
        for part, place in (("main", "service"), ("main", "other"), ("netns", "service")):
            b = by.get((part, place, n))
            if b is None:
                vals.append("не в сетке")
            elif not b["measured"]:
                vals.append("не измерено")
            else:
                vals.append("нет" if b["highest_hz"] is None else "%d Гц" % b["highest_hz"])
        L.append("| %s | %s |" % (fn(n), " | ".join(vals)))
    bad = [c for c in cells if not usable(c)]
    L += ["", "## Все ячейки (порядок записи)", "",
          "| Часть | Сборщик | Размещение | N | Гц | Повтор | Доля ядра, % | По сводке, % | Частота, Гц "
          "| Отсчётов | Ошибок | wall, с | Соединений до / после | Видит сборщик | Занятость машины, % | load 1 мин "
          "| Примечание |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        note = c.get("skipped") or c.get("exception") or ""
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s / %s | %s | %s | %s | %s |" % (
            PART_SHORT.get(c.get("part"), c.get("part")), c.get("collector"), PLACE_RU.get(c.get("placement"),
                                                                                         c.get("placement")),
            fn(c.get("n")), c.get("hz"), c.get("rep"), fnum(c.get("cost_pct")),
            fnum(c.get("cost_summary_pct")), fnum(c.get("achieved_hz")), c.get("ticks", "—"),
            c.get("errors", "—"), fnum(c.get("wall_s"), 1), c.get("est_pre", "—"), c.get("est_post", "—"),
            fnum((c.get("records") or {}).get("est_median"), 0), fnum(c.get("machine_busy_pct"), 1),
            fnum((c.get("load_pre") or {}).get("load1")), str(note).replace("|", "/")))
    if bad:
        L += ["", "Вне средних (пропущены или с исключением): %d ячеек." % len(bad)]
    inputs = "; ".join("%s (sha256 %s…, %d ячеек)" % (v["path"], v["sha256"][:16], v["cells"])
                       for v in res["meta"]["inputs"].values())
    L += ["", "---", "Входы: %s. Сформировано %s скриптом `stand/scripts/o2_table.py` (sha256 %s…)."
          % (inputs, res["meta"]["generated"], res["meta"]["script_sha256"][:16]), ""]
    return "\n".join(L)


# --------------------------------------------------------------------------------------------------------- main
def build(parts_dirs, check=False):
    cells, conds, inputs = [], {}, {}
    for part in PARTS:
        c, cond, rec = load_part(parts_dirs.get(part))
        if rec is None:
            continue
        cells += c
        conds[part] = cond
        inputs[part] = rec
    return dict(meta=dict(protocol="docs/article_d2/protocol_o1.md, section 10", check=bool(check),
                          generated=time.strftime("%Y-%m-%d %H:%M:%S %z"), inputs=inputs,
                          script_sha256=_sha256(os.path.abspath(__file__)), limit_pct=LIMIT_PCT, over_pct=OVER_PCT),
                conditions=conds, groups=groups(cells), expectations=expectations(cells), rule=text_rule(cells),
                cells=cells)


def _inside(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root + os.sep)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="o2_table.py", description="Article D2, [O] 2: the table of the measurement")
    ap.add_argument("--main", default=DEFAULT_MAIN, help="directory of the main part ('' leaves it out)")
    ap.add_argument("--netns", default=DEFAULT_NETNS, help="directory of the part with sudo ('' leaves it out)")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="cells of a pipeline check (never into results/article_d2/o2)")
    a = ap.parse_args(argv)
    if a.check and _inside(a.out, DEFAULT_OUT):
        print("o2_table: a pipeline check is not written to %s" % _rel(DEFAULT_OUT), file=sys.stderr)
        return 1
    res = build({"main": a.main, "netns": a.netns}, check=a.check)
    if not res["cells"]:
        print("o2_table: no cells (cells.jsonl) in %s" % ", ".join(d for d in (a.main, a.netns) if d), file=sys.stderr)
        return 1
    if not a.check and any(c.get("check") for c in res["cells"]):
        print("o2_table: cells of a pipeline check are only tabled with --check and an --out outside %s"
              % _rel(DEFAULT_OUT), file=sys.stderr)
        return 1
    os.makedirs(a.out, exist_ok=True)
    for name, text in (("summary.json", json.dumps(res, indent=1, sort_keys=True, ensure_ascii=False) + "\n"),
                       ("summary.md", markdown(res))):
        path = os.path.join(a.out, name)
        tmp = "%s.tmp%d" % (path, os.getpid())
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    print("o2_table: %d cells -> %s" % (len(res["cells"]), ", ".join(_rel(os.path.join(a.out, n))
                                                                    for n in ("summary.md", "summary.json"))))
    for s in res["rule"]["statements"]:
        print("  " + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
