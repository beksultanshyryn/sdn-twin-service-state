"""Training queue of wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main
repository, declared 13.11.2026: sections 1 (step 3), 5 and 12). Development data only; nothing is applied to a fresh
series here.

Every model goes to runs/article_d2/posthoc/<variant>/<data set>/{dtcatgard|hgb_twin|ae_twin}/seed_XX (the last level
keeps its earlier name: article.apply.kind_of reads the model type from it; variants differ by <variant>). The frozen
models' directories are never written (checked against the four freeze manifests before anything starts).

  variant                data set         model        S    seeds  what (plan item)
  onlyS                  d2dev_fig3_1     dtcatgard    yes  0-9    [П] 1 (а) the 16 base node and 9 edge features dropped
  onlyS                  d2rdevu_fig3_1   dtcatgard    yes  0-9    [П] 1 (а) the same on the union of the fourth study
  full_S / full_noS      d2dev_fig3_1     hgb_twin     y/n  0-4    [П] 1 (в) boosting on the full input of the twin
                                                                   (train.baseline_inputs: full), configuration 16
  full_S / full_noS      d2dev_fig3_1     ae_twin      y/n  0-4    [П] 1 (в) autoencoder on the full input
  full_search_S / _noS   d2dev_fig3_1     search/hgb_full/cNN  0   [П] 1 (в) the 20 configurations of article/search.py,
                                          + hgb_twin   y/n  0-4    selection by its rule, the selected one on seeds 0-4
  halfS_agent            d2dev_fig3_1     dtcatgard    yes  0-4    [П] 1 (г) features of the agent only (Nos 1, 5, 8-14)
  halfS_server           d2dev_fig3_1     dtcatgard    yes  0-4    [П] 1 (г) features of the server only (Nos 2, 3, 4, 6, 7)
  nograph_S / _noS       d2dev_fig3_1     dtcatgard    y/n  0-4    [П] 1 (е) model.use_graph=false
  notime_S / _noS        d2fdevu_fig3_1   dtcatgard    y/n  0-4    [П] 6 (1) without the five time features
  nosessions_S / _noS    d2rdevu_fig3_1   dtcatgard    y/n  0-4    [П] 6 (2) data.split.exclude_flash_train=[flash_sessions]
  notime_S / _noS        d2dev_fig3_1     dtcatgard    y/n  0-4    [П] 6 (3) without the five time features
and the copies of the fresh data sets for [П] 1 (д) and [П] 14 (scripts/d2p_mask_sets.py; built, nothing applied).

Scheduling. One queue, three classes: GPU jobs (DT-CATGARD, autoencoder) by video memory (--vram-gb, an estimate per
job; at most 4 at a time on d2rdevu with S), boosting jobs strictly one at a time (--hgb 1; train.hgb_low_memory, an
estimate of about 40 GB peak with S), copies (--prep) one or two at a time; every start also has to fit the memory
budget (--ram-gb), and a waiting boosting job keeps its memory reserved against new GPU jobs. A job whose record.json
(the copies: copy.json) exists is skipped, so a rerun resumes; an unfinished directory of a failed job is moved aside
(<dir>.failed_<time>) before its next attempt. Logs: runs/article_d2/posthoc/logs/<job>.log (with the peak RSS of the
job at its end) and train.log (a line per start and end, times by the clock).

Paths: the code (src, configs, scripts) is this tree; data/, runs/ and results/ are under D2P_ROOT (default: this tree --
in production the tree ~/DT-CATGARD-d2 after the merge of the branch). Run without DTCG_SERVICE and DTCG_DROP_FEATURES
(each job sets them).

    python scripts/d2p_train.py --dry
    python scripts/d2p_train.py [--vram-gb 22.5] [--ram-gb 88] [--hgb 1] [--prep 2] [--only onlyS@d2dev hgb ...]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
if os.environ.get("DTCG_SERVICE") or os.environ.get("DTCG_DROP_FEATURES"):
    raise SystemExit("run the queue without DTCG_SERVICE and DTCG_DROP_FEATURES: every job sets its own")
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(TREE / "scripts"))
from d2p_w2common import (CONFIG, DROP_AGENT, DROP_SERVER, FROZEN_MANIFESTS, GROUPS, ONLY_S, POST, ROOT,  # noqa: E402
                          TIME)

MAIN = Path(os.environ.get("D2P_MAIN", str(Path.home() / "DT-CATGARD")))
PY = os.environ.get("D2P_PYTHON", str(MAIN / ".venv" / "bin" / "python"))
LOGS = f"{POST}/logs"
SHORT = {"d2dev_fig3_1": "d2dev", "d2fdevu_fig3_1": "d2fdevu", "d2rdevu_fig3_1": "d2rdevu"}
SESSIONS = "data.split.exclude_flash_train=[flash_sessions]"
# estimates per job (video memory GB, memory GB, hours at the usual concurrency), from the training journals of the D2
# studies (runs/article_d2/*/logs/train.log, docs/article_d2/log.md) and the measurements in the code report
EST_DT = {("d2dev_fig3_1", True): (3.4, 10, 1.6), ("d2dev_fig3_1", False): (3.0, 8, 1.5),
          ("d2fdevu_fig3_1", True): (4.3, 13, 2.8), ("d2fdevu_fig3_1", False): (3.6, 10, 2.8),
          ("d2rdevu_fig3_1", True): (5.2, 16, 2.9), ("d2rdevu_fig3_1", False): (4.3, 12, 3.5)}
EST_AE = {True: (10.0, 42, 0.15), False: (7.5, 32, 0.12)}
EST_HGB = {True: (0.0, 48, 1.0), False: (0.0, 36, 0.75)}
EST_HGB_SEARCH = {True: (0.0, 48, 0.6), False: (0.0, 36, 0.45)}
EST_PREP = {"d2fresh": (0.0, 7, 0.4), "d2rfresh": (0.0, 13, 1.0)}
CAP_D2RDEVU_S = 4       # not more than 4 jobs at a time on d2rdevu with S: a decision of this queue (memory), not of the plan

TRAIN_ONE = """
import json, sys
from dt_catgard.config import load_config
from dt_catgard.training.runner import prepare
from dt_catgard.article.search import train_one
model, name, seed, runs_dir, conf, config, sets = (sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4],
                                                    json.loads(sys.argv[5]), sys.argv[6], json.loads(sys.argv[7]))
over = {"paths.runs_dir": runs_dir, "train.save_models": True, "train.baseline_inputs": "full"}
over.update(sets)
cfg = load_config(config, over)
prep = prepare(cfg)
train_one(prep, model, conf, seed, name, cfg.train.epochs)
"""
# runs a job and writes the peak resident memory of its process at the end of the job log
WRAP = ("import resource, subprocess, sys; r = subprocess.call(sys.argv[1:]); "
        "print('peak_rss_gb %.2f' % (resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1e6), flush=True); "
        "sys.exit(r)")


def hgb_conf() -> dict:
    """Configuration 16 of the earlier boosting search (protocol_series.md, section 4; scripts/d2_train.hgb_conf),
    checked to be point 16 of article.search.space('hgb')."""
    from dt_catgard.article.search import space
    rows = json.load(open(MAIN / "results/article/search/hgb_full.json"))["rows"]
    sel = [r for r in rows if r.get("selected")]
    assert len(sel) == 1 and sel[0]["index"] == 16, "the article's selected configuration is number 16"
    assert space("hgb")[16] == sel[0]["config"], "configuration 16 is point 16 of article.search.space('hgb')"
    return sel[0]["config"]


def ae_conf() -> dict:
    """Parameters of the article's ae_twin (scripts/d2_train.ae_conf)."""
    return json.load(open(MAIN / "runs/article/stand_v2_fig3_1/ae_twin/seed_00/record.json"))["params"]


def _cfg(dataset: str) -> str:
    return str(TREE / CONFIG[dataset])


def dt_job(variant: str, dataset: str, seed: int, service: bool, drop=None, sets=(), item="", test_sets=None):
    rd = f"{POST}/{variant}"
    vram, ram, hours = EST_DT[(dataset, service)]
    return dict(name=f"{variant}_{SHORT[dataset]}_s{seed:02d}", group=f"{variant}@{SHORT[dataset]}", cls="gpu",
                model="dtcatgard", item=item, variant=variant, dataset=dataset, seed=seed, service=service, drop=drop,
                sets=list(sets), dir=f"{rd}/{dataset}/dtcatgard/seed_{seed:02d}",
                done=f"{rd}/{dataset}/dtcatgard/seed_{seed:02d}/record.json", deps=[],
                argv=["-m", "dt_catgard", "train", "--config", _cfg(dataset), "--seed-start", str(seed), "--seeds", "1",
                      "--set", f"paths.runs_dir={rd}", *sets, *(test_sets or {}).get(dataset, ())],
                vram=vram, ram=ram, hours=hours, cap=(dataset == "d2rdevu_fig3_1" and service))


def base_job(model: str, variant: str, seed: int, service: bool, test_sets=None):
    import yaml
    dataset = "d2dev_fig3_1"
    rd = f"{POST}/{variant}"
    name = "hgb_twin" if model == "hgb" else "ae_twin"
    sets = {"train.hgb_low_memory": True} if model == "hgb" else {}
    sets.update({k: yaml.safe_load(v) for k, v in (x.split("=", 1) for x in (test_sets or {}).get(dataset, ()))})
    conf = hgb_conf() if model == "hgb" else ae_conf()
    vram, ram, hours = (EST_HGB if model == "hgb" else EST_AE)[service]
    return dict(name=f"{model}_{variant}_s{seed:02d}", group=f"{model}@{variant}", cls="hgb" if model == "hgb" else "gpu",
                model=name, item="1v", variant=variant, dataset=dataset, seed=seed, service=service, drop=None,
                sets=sorted(f"{k}={v}" for k, v in sets.items()), dir=f"{rd}/{dataset}/{name}/seed_{seed:02d}",
                done=f"{rd}/{dataset}/{name}/seed_{seed:02d}/record.json", deps=[],
                argv=["-c", TRAIN_ONE, model, name, str(seed), rd, json.dumps(conf), _cfg("d2dev_fig3_1"),
                      json.dumps(sets)],
                vram=vram, ram=ram, hours=hours, cap=False)


def search_argv(rd: str, phase: str, extra, test_sets=None):
    return ["-m", "dt_catgard.article.search", "--model", "hgb", "--inputs", "full", "--phase", phase, *extra,
            "--config", _cfg("d2dev_fig3_1"), "--set", "data.dataset=d2dev_fig3_1", f"paths.runs_dir={rd}",
            "paths.results_dir=results/article_d2/posthoc", "train.save_models=true", "train.hgb_low_memory=true",
            *(test_sets or {}).get("d2dev_fig3_1", ())]


def search_jobs(service: bool, test_sets=None):
    """The 20 configurations of article.search.space('hgb') on seed 0 (one job each, as the parallel parts of
    article/search.py --configs), the selection by its rule (a plain --phase search call: trains nothing, writes
    search/hgb_full/summary.json with every point), and the selected configuration on seeds 0-4 (--phase final)."""
    from dt_catgard.article.search import space
    var = "full_search_S" if service else "full_search_noS"
    rd = f"{POST}/{var}"
    root = f"{rd}/d2dev_fig3_1"
    out = []
    vram, ram, hours = EST_HGB_SEARCH[service]
    points = []
    for i in range(len(space("hgb"))):
        done = f"{root}/search/hgb_full/c{i:02d}/seed_00/record.json"
        points.append(done)
        out.append(dict(name=f"hgbsearch_{var}_c{i:02d}", group=f"hgbsearch@{var}", cls="hgb", model="search/hgb_full",
                        item="1v", variant=var, dataset="d2dev_fig3_1", seed=0, service=service, drop=None,
                        sets=["train.hgb_low_memory=true"], dir=f"{root}/search/hgb_full/c{i:02d}/seed_00", done=done,
                        deps=[], argv=search_argv(rd, "search", ["--configs", str(i)], test_sets),
                        vram=vram, ram=ram, hours=hours, cap=False, config_index=i))
    summary = f"{root}/search/hgb_full/summary.json"
    out.append(dict(name=f"hgbselect_{var}", group=f"hgbsearch@{var}", cls="aux", model="search/hgb_full", item="1v",
                    variant=var, dataset="d2dev_fig3_1", seed=0, service=service, drop=None, sets=[], dir=None,
                    done=summary, deps=points, argv=search_argv(rd, "search", [], test_sets), vram=0.0, ram=12,
                    hours=0.05, cap=False))
    h16 = EST_HGB[service]
    for k in range(5):
        out.append(dict(name=f"hgbfinal_{var}_s{k:02d}", group=f"hgbfinal@{var}", cls="hgb", model="hgb_twin",
                        item="1v", variant=var, dataset="d2dev_fig3_1", seed=k, service=service, drop=None,
                        sets=["train.hgb_low_memory=true"], dir=f"{root}/hgb_twin/seed_{k:02d}",
                        done=f"{root}/hgb_twin/seed_{k:02d}/record.json", deps=[summary],
                        argv=search_argv(rd, "final", ["--seeds", str(k)], test_sets), vram=0.0, ram=h16[1],
                        hours=h16[2], cap=False))
    return out


PREP = {"d2fresh": ("mask", "corrupt"), "d2rfresh": ("mask", "corrupt")}


def prep_jobs():
    out = []
    for base, fams in PREP.items():
        for fam in fams:
            _, ram, hours = EST_PREP[base]
            out.append(dict(name=f"copies_{base}_{fam}", group=f"copies@{base}", cls="prep", model=None,
                            item="1d" if fam == "mask" else "14", variant=fam, dataset=base, seed=None, service=False,
                            drop=None, sets=[], dir=None, done=f"data/posthoc/{base}/{fam}.done.json", deps=[],
                            argv=[str(TREE / "scripts" / "d2p_mask_sets.py"), "build", "--base", base, "--family", fam],
                            vram=0.0, ram=ram, hours=hours, cap=False))
    return out


def jobs(test_sets=None):
    """Every job of wave 2 in the order of priority within its class (GPU: the longest trainings first, the
    autoencoders -- short, but about 42 GB of memory with S -- last; boosting: the declared configuration 16, then the
    search of both variants interleaved, then the selected configuration)."""
    out = []
    for k in range(10):
        out.append(dt_job("onlyS", "d2rdevu_fig3_1", k, True, ONLY_S, item="1a", test_sets=test_sets))
    for svc in (True, False):
        var = "nosessions_S" if svc else "nosessions_noS"
        out += [dt_job(var, "d2rdevu_fig3_1", k, svc, None, [SESSIONS], item="6.2", test_sets=test_sets) for k in range(5)]
    for svc in (True, False):
        var = "notime_S" if svc else "notime_noS"
        out += [dt_job(var, "d2fdevu_fig3_1", k, svc, TIME, item="6.1", test_sets=test_sets) for k in range(5)]
    for k in range(10):
        out.append(dt_job("onlyS", "d2dev_fig3_1", k, True, ONLY_S, item="1a", test_sets=test_sets))
    out += [dt_job("halfS_agent", "d2dev_fig3_1", k, True, DROP_SERVER, item="1g", test_sets=test_sets) for k in range(5)]
    out += [dt_job("halfS_server", "d2dev_fig3_1", k, True, DROP_AGENT, item="1g", test_sets=test_sets) for k in range(5)]
    for svc in (True, False):
        var = "notime_S" if svc else "notime_noS"
        out += [dt_job(var, "d2dev_fig3_1", k, svc, TIME, item="6.3", test_sets=test_sets) for k in range(5)]
    for svc in (True, False):
        var = "nograph_S" if svc else "nograph_noS"
        out += [dt_job(var, "d2dev_fig3_1", k, svc, None, ["model.use_graph=false"], item="1e", test_sets=test_sets)
                for k in range(5)]
    for svc in (True, False):
        var = "full_S" if svc else "full_noS"
        out += [base_job("ae", var, k, svc, test_sets) for k in range(5)]
    for svc in (True, False):
        var = "full_S" if svc else "full_noS"
        out += [base_job("hgb", var, k, svc, test_sets) for k in range(5)]
    out += search_jobs(True, test_sets) + search_jobs(False, test_sets)
    # the search jobs of both variants interleaved (S, noS, S, ...), the finals after them
    hgb = [j for j in out if j["cls"] in ("hgb", "aux")]
    main16 = [j for j in hgb if j["group"].startswith("hgb@")]
    srch = [j for j in hgb if j["group"].startswith("hgbsearch@")]
    s_s, s_n = [j for j in srch if j["service"]], [j for j in srch if not j["service"]]
    inter = [x for pair in zip(s_s, s_n) for x in pair]
    final = [j for j in hgb if j["group"].startswith("hgbfinal@")]
    out = [j for j in out if j["cls"] not in ("hgb", "aux")] + main16 + inter + final
    out += prep_jobs()
    names = [j["name"] for j in out]
    assert len(names) == len(set(names)), "job names repeat"
    from d2p_w2common import model_dir
    dirs = {j["dir"] for j in out if j.get("dir")}
    for g, d in GROUPS.items():                      # every model of the registry has its job
        for k in range(d["seeds"]):
            assert model_dir(g, k) in dirs, f"no job for {g} seed {k}"
    return out


def frozen_dirs() -> list:
    """Model directories of the four freeze manifests of the D2 studies (absolute)."""
    out = []
    for f in FROZEN_MANIFESTS:
        p = ROOT / f
        if not p.exists():
            continue
        man = json.loads(p.read_text())
        groups = dict(man.get("models") or {})
        if "models_manifest" in man and (ROOT / man["models_manifest"]["file"]).exists():
            groups.update(json.loads((ROOT / man["models_manifest"]["file"]).read_text())["models"])
        for lst in groups.values():
            for e in lst:
                d = Path(e["dir"])
                out.append((d if d.is_absolute() else ROOT / d).resolve())
    return out


def check_targets(todo: list) -> None:
    """Every output lies under runs/article_d2/posthoc/ (copies: data/posthoc/) and no frozen model directory is touched."""
    post, data = (ROOT / POST).resolve(), (ROOT / "data" / "posthoc").resolve()
    frozen = frozen_dirs()
    for j in todo:
        target = (ROOT / j["done"]).resolve()
        base = data if j["cls"] == "prep" else post
        if base not in target.parents:
            raise SystemExit(f"{j['name']}: output {target} outside {base}")
        for d in frozen:
            if d == target.parent or d in target.parents or target.parent in d.parents:
                raise SystemExit(f"{j['name']}: output {target} touches the frozen model directory {d}")


def mem_available_gb() -> float:
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1e6
    return 0.0


def job_env(j: dict, hgb_threads: int) -> dict:
    env = dict(os.environ, PYTHONPATH=str(TREE / "src"))
    for k in ("DTCG_SERVICE", "DTCG_DROP_FEATURES"):
        env.pop(k, None)
    if j["service"]:
        env["DTCG_SERVICE"] = "1"
    if j["drop"]:
        env["DTCG_DROP_FEATURES"] = j["drop"]
    if j["cls"] == "hgb" and hgb_threads:
        env["OMP_NUM_THREADS"] = str(hgb_threads)
    return env


def move_aside(j: dict) -> None:
    """A directory left by a failed attempt (no record.json) goes aside before the next attempt."""
    if not j.get("dir"):
        return
    d = ROOT / j["dir"]
    if d.exists() and not (ROOT / j["done"]).exists():
        dst = d.with_name(d.name + time.strftime(".failed_%Y%m%d_%H%M%S"))
        shutil.move(str(d), str(dst))


def peak_of(log: Path):
    try:
        for line in reversed(log.read_text(errors="replace").splitlines()[-20:]):
            if line.startswith("peak_rss_gb "):
                return float(line.split()[1])
    except OSError:
        pass
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vram-gb", type=float, default=22.5, help="video memory budget of the GPU jobs (estimates)")
    ap.add_argument("--ram-gb", type=float, default=None, help="memory budget of all jobs (default: available - 6, <= 88)")
    ap.add_argument("--hgb", type=int, default=1, help="boosting jobs at a time (the plan: one)")
    ap.add_argument("--prep", type=int, default=2, help="copy-building jobs at a time")
    ap.add_argument("--hgb-threads", type=int, default=28, help="OMP_NUM_THREADS of a boosting job (0: all)")
    ap.add_argument("--only", nargs="*", default=None, help="job groups, variants or classes (gpu, hgb, prep)")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.hgb != 1:
        print("!! --hgb other than 1: the plan runs the boosting jobs strictly one at a time")
    os.chdir(ROOT)
    every = jobs()

    def wanted(j):
        if a.only is None:
            return True
        return any(o in (j["group"], j["variant"], j["cls"], j["name"]) or j["group"].startswith(o + "@") for o in a.only)
    todo = [j for j in every if wanted(j) and not (ROOT / j["done"]).exists()]
    check_targets(every)
    ram_budget = a.ram_gb if a.ram_gb is not None else max(8.0, min(88.0, mem_available_gb() - 6.0))
    print(f"{len(todo)} of {len(every)} jobs to run; budgets: video memory {a.vram_gb} GB, memory {ram_budget:.0f} GB")
    if a.dry:
        for j in todo:
            env = ("S" if j["service"] else "noS") + (f" drop={j['drop'][:40]}..." if j["drop"] else "")
            print(f"{j['cls']:4s} {j['name']:34s} {env:28s} vram {j['vram']:4.1f} ram {j['ram']:3.0f} ~{j['hours']:.2f} h "
                  f"-> {j['done']}" + (f"  after {len(j['deps'])} jobs" if j["deps"] else ""))
        gh = sum(j["hours"] for j in todo if j["cls"] == "gpu")
        hh = sum(j["hours"] for j in todo if j["cls"] == "hgb")
        print(f"job-hours: GPU {gh:.0f} (about {gh / 4.3:.0f} h of wall time at 4-5 jobs at a time), boosting {hh:.0f} "
              "(one at a time)")
        return 0
    logs = ROOT / LOGS
    logs.mkdir(parents=True, exist_ok=True)
    master = open(logs / "train.log", "a", encoding="utf-8")

    def note(msg):
        line = f"{time.strftime('%d.%m %H:%M:%S')} {msg}"
        print(line, flush=True)
        master.write(line + "\n")
        master.flush()
    note(f"=== d2p_train: {len(todo)} jobs, video memory {a.vram_gb} GB, memory {ram_budget:.0f} GB, boosting threads "
         f"{a.hgb_threads or 'all'}")
    running, failed, queue = [], [], list(todo)
    limits = {"gpu": 10 ** 6, "hgb": a.hgb, "prep": a.prep, "aux": 1}
    done_of = {x["done"]: x["name"] for x in every}
    for j in todo:
        if j["ram"] > ram_budget or (j["cls"] == "gpu" and j["vram"] > a.vram_gb):
            raise SystemExit(f"{j['name']} alone does not fit the budgets (memory {j['ram']} GB, video {j['vram']} GB)")
    while queue or running:
        for p, j, fh in list(running):
            if p.poll() is not None:
                fh.close()
                running.remove((p, j, fh))
                ok = p.returncode == 0 and (ROOT / j["done"]).exists()
                pk = peak_of(logs / f"{j['name']}.log")
                note(f"{'done' if ok else 'FAILED'} {j['name']} (exit {p.returncode}"
                     + (f", peak {pk:.1f} GB" if pk is not None else "") + ")")
                if not ok:
                    failed.append(j["name"])
        for j in list(queue):          # a job waiting for a failed one does not run in this pass
            if any(done_of.get(d) in failed for d in j["deps"] if not (ROOT / d).exists()):
                queue.remove(j)
                failed.append(j["name"])
                note(f"SKIPPED {j['name']}: a job it waits for failed")
        if not running and queue and not any(all((ROOT / d).exists() for d in j["deps"]) for j in queue):
            for j in queue:
                failed.append(j["name"])
                note(f"SKIPPED {j['name']}: waits for jobs outside this run (--only) that are not done")
            queue = []
        used_vram = sum(j["vram"] for _, j, _ in running)
        used_ram = sum(j["ram"] for _, j, _ in running)
        n_cls = {c: sum(1 for _, j, _ in running if j["cls"] == c) for c in limits}
        n_cap = sum(1 for _, j, _ in running if j["cap"])
        ready = [j for j in queue if all((ROOT / d).exists() for d in j["deps"])]
        hgb_wait = next((j for j in ready if j["cls"] == "hgb"), None)
        reserve = hgb_wait["ram"] if hgb_wait is not None and n_cls["hgb"] < a.hgb else 0.0
        for j in ready:
            c = j["cls"]
            if n_cls[c] >= limits[c] or used_ram + j["ram"] > ram_budget:
                continue
            if c == "gpu":
                if used_vram + j["vram"] > a.vram_gb or (j["cap"] and n_cap >= CAP_D2RDEVU_S):
                    continue
                if used_ram + j["ram"] + reserve > ram_budget:
                    continue
            if c == "prep" and used_ram + j["ram"] + reserve > ram_budget:
                continue
            queue.remove(j)
            move_aside(j)
            fh = open(logs / f"{j['name']}.log", "a", encoding="utf-8")
            env = job_env(j, a.hgb_threads)
            fh.write(f"=== {time.strftime('%d.%m %H:%M:%S')} {j['name']} ({'S' if j['service'] else 'noS'}"
                     f"{', drop ' + j['drop'] if j['drop'] else ''}{', ' + ' '.join(j['sets']) if j['sets'] else ''}"
                     f"{', OMP_NUM_THREADS ' + env['OMP_NUM_THREADS'] if 'OMP_NUM_THREADS' in env else ''})\n")
            fh.flush()
            p = subprocess.Popen([PY, "-c", WRAP, PY, *j["argv"]], cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
            running.append((p, j, fh))
            used_vram += j["vram"]
            used_ram += j["ram"]
            n_cls[c] += 1
            n_cap += int(j["cap"])
            if j is hgb_wait:
                reserve = 0.0
            note(f"start {j['name']} ({c}, {'S' if j['service'] else 'noS'}; video memory {used_vram:.1f} GB, "
                 f"memory {used_ram:.0f} GB by estimate)")
        time.sleep(5)
    note(f"=== d2p_train: all jobs finished; failed: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
