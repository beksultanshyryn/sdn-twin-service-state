# Service State in an SDN Digital Twin: Slow Attacks and Flash Crowds

Code, freeze manifests, and evaluation summaries for the paper:

> **Service state in an SDN digital twin: slow attacks and flash crowds**
> Bexultan Shyryn, Ainur Zhumadillayeva, Nurzhigit Ongalov, Nazym Alimbekova

## Repository structure

- `src/dt_catgard/`: SDN digital twin state builder, channel-S service-state integration (16 base node features + 14 channel-S host socket/kernel/server features + 9 edge features at 10 Hz), temporal graph detector (`EdgeGAT` + dilated causal `TCN` + `BiLSTM`), baselines, and calibration.
- `stand/`: Mininet 2.3.0 / Open vSwitch 3.3.9 / Ryu 4.34 testbed runner (`stand/scripts/run_stand.sh`, options in its header), host channel-S agent (`stand/mininet/svcstate.py`), traffic and flash-crowd generators, slow-DoS and application-layer attack generators (`slowhttptest`, `httperf`, slow HTTP, HTTP flood, policy violations), real-server wrappers (Apache 2.4.58 `prefork` and `event`, `nginx` 1.24.0, bounded reference server), record checks of channel S (`stand/scripts/d2_svc_check.py`, `stand/scripts/d2_check_a.py`), the pilot evaluation (`stand/scripts/d2pilot_eval.py`), CPU cost measurement scripts (`stand/scripts/o2_*`), and environment checks (`stand/scripts/check_env.sh`, `stand/scripts/preflight.sh`).
- `scripts/`: dataset compilation, model training, threshold freezing, single-opening evaluation, and post-hoc analysis scripts (`d2_*.py`, `d2u_*.py`, `d2f_*.py`, `d2r_*.py`, `d2x_*.py`, `d2p_*.py`, `d2x_power.py`).
- `configs/`: testbed and model configuration files.
- `results/article_d2/`: pre-opening freeze manifests (`*/freeze/manifest.json`), frozen validation thresholds (`*thresholds.json`), power calculations (`power_*.json`), and single-opening evaluation summaries (`*/summary.json`, `*/summary.md`).
- `tests/`: property and unit test suite.

## Mapping of Table 4 series to dataset folders

The compiled 10 Hz synchronous telemetry datasets (`ticks.npz`, `meta.json`, `d2_build.json`) are archived on Zenodo at **https://doi.org/10.5281/zenodo.25371626** (`10.5281/zenodo.25371626`), together with the scenario log of every run, and map to the series in Table 4 of the paper as follows:

| Table 4 series | Dataset folder (`data/<folder>/`) | Topology | Runs (seeds) | 10 Hz ticks | Role |
|---|---|---|---|---|---|
| Main study, development | `d2dev_fig3_1` | 10 nodes (3 switches, 6 hosts) | 36 (1401–1436) | 486,776 | Training (28 runs) and validation (8 runs) |
| Main study, fresh | `d2fresh_fig3_1` | 10 nodes (3 switches, 6 hosts) | 36 (1501–1536) | 486,788 | Fresh test of the main study (`results/article_d2/fresh/`) |
| Second study, fresh | `d2u_fig3_1` | 10 nodes (3 switches, 6 hosts) | 24 (1601–1624) | 230,963 | Fresh test of unseen variants and flash crowds (`results/article_d2/unseen/`) |
| Second study, 61 nodes | `d2s_scaled_10x50` | 61 nodes (10 switches, 50 hosts) | 10 (1701–1710) | 135,464 | Transfer to a larger topology (descriptive) |
| Third study, development | `d2fdev_fig3_1` | 10 nodes (3 switches, 6 hosts) | 12 (1901–1912) | 194,652 | Added to `d2dev_fig3_1` for third-study training |
| Third study, fresh | `d2ffresh_fig3_1` | 10 nodes (3 switches, 6 hosts) | 24 (2001–2024) | 288,528 | Fresh test of the third study (`results/article_d2/flash/`) |
| Fourth study, development | `d2rdev_fig3_1` | 10 nodes (3 switches, 6 hosts) | 24 (2101–2124) | 363,915 | Added to `d2dev_fig3_1` for fourth-study training |
| Fourth study, fresh | `d2rfresh_fig3_1` | 10 nodes (3 switches, 6 hosts) | 96 (2201–2296) | 1,384,488 | Fresh test of the fourth study (`results/article_d2/random/`) |
| Fifth study, development | `d2xdev_AP_fig3_1` | 10 nodes (3 switches, 6 hosts), Apache `prefork` | 24 (2301–2324) | 375,047 | Added to `d2dev_fig3_1` + `d2rdev_fig3_1` for fifth-study training (16) and validation (8) |
| Fifth study, fresh (Apache `prefork`) | `d2xfresh_AP_fig3_1` | 10 nodes, Apache 2.4.58 `prefork` | 32 (2401–2432) | 500,069 | Confirmatory fresh test on stock Apache `prefork` (`results/article_d2/o1/`) |
| Fifth study, fresh (bounded server) | `d2xfresh_B_fig3_1` | 10 nodes, bounded HTTP server | 32 (2401–2432) | 499,950 | Paired fresh test on the bounded server (`results/article_d2/o1/`) |
| Fifth study, fresh (Apache `event`) | `d2xfresh_AE_fig3_1` | 10 nodes, Apache 2.4.58 `event` | 12 (2401–2412) | 187,494 | Descriptive fresh test on Apache `event` (`results/article_d2/o1/`) |
| Fifth study, fresh (`nginx`) | `d2xfresh_NG_fig3_1` | 10 nodes, `nginx` 1.24.0 | 12 (2401–2412) | 187,483 | Descriptive fresh test on `nginx` 1.24.0 (`results/article_d2/o1/`) |

## Environment and tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Notes on this release

- Every file under `src/`, `stand/`, `scripts/` and `configs/` is byte-identical to the frozen code of the fifth study, and its SHA-256 value in `results/article_d2/o1/freeze/manifest.json` matches (the Ryu application in `stand/ryu_app/` is not listed there), except for sixteen files changed after the freeze. In ten of them the wording of comments, docstrings, one error message and one summary heading was changed: `configs/d2_series.yaml` and `scripts/d2_apply.py`, `d2_build.py`, `d2_eval.py`, `d2_freeze.py`, `d2p_15_tables.py`, `d2p_20_onset.py`, `d2p_common.py`, `d2p_episodes.py` and `d2p_train.py`. In the other six, `scripts/d2f_open.sh`, `d2p_wave2.sh`, `d2r_open.sh`, `d2x_open.sh`, `d2x_train.py` and `stand/scripts/o2_agent.py`, the commands that stopped, started or queried two other services of the machine that used the GPU were removed together with their names. Nothing these files compute changed, and their frozen versions are available from the corresponding author on request. The manifest also lists modules of the frozen tree that the experiments of this paper do not use. They are not included here, so the `dtcg` commands that need them (`ablation`, `ablation-removal`, `latency`, `robustness`, `response`, `response-stand`, `online-stand`, `online`, `report`, `significance`, `figures`) do not run. The manifests of the earlier studies record the code at their own freezes.
- In `results/article_d2/o2/summary.json` the lists of other processes running on the machine during the measurement were removed, and there and in `o2/summary.md` the states of the two services; the measured values are unchanged. The lines naming the two services were removed from `results/article_d2/flash/open_log.txt`, `o1/open_log.txt`, `random/open_log.txt` and `posthoc/apply_log.txt`. In `results/article_d2/power_series.md`, `results/article_d2/fresh/summary.md` and `results/article_d2/fresh/open_log.txt` a phrase or a heading was reworded; their values are unchanged.
- Many comments and messages in the code and many summaries and logs under `results/` are in Russian. Some of them refer to the study protocols and decision logs under `docs/`, to `stand/README.md` or to `ЗАПУСК.md` (the run instructions of the testbed), which are not part of this release.
- The study protocols and the decision logs are available from the corresponding author on request.
