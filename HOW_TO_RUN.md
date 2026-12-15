# How to run

Short guide for running the code. The full technical guide (every experiment, results folder, mapping from report
numbers to scripts) is [docs/USAGE.md](docs/USAGE.md). Project overview: [README.md](README.md).

## 1. What you need

| | |
|---|---|
| Python | 3.12 |
| Simulator | MuJoCo 3.4 and MyoAssist, pinned to commit `b1baf69` (step 2) |
| Frozen human walking policy | **not included**, it is not our work (A. Lind-Thomsen and A. M. Ellegaard, <https://github.com/anders-lind/Prostetichs_RL_training>). Put it in `assets/walking_policy` (must contain `session_config.json` and the model checkpoint). Only the simulator experiments (steps 4 to 6) need it |
| Hardware | CPU is enough for everything below, no GPU needed |

## 2. Install

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -e .                                   # installs MyoAssist and MuJoCo into the venv
git clone https://github.com/neumovelab/myoassist.git myoassist   # the simulation scripts run from this clone
git -C myoassist checkout b1baf69da59dc6728515d0977cbc8fbf00b9225a
```

## 3. Check the code (no simulator, a few seconds)

```bash
python -m unittest discover -s tests -p "*_unit.py" -t .
```

84 unit tests. Tests that need PyTorch or the simulator are skipped if these are not installed.

## 4. Evaluate the trained models (needs the walking policy)

All simulator scripts run **from the MyoAssist clone**, with this project on `PYTHONPATH` (the walking policy's saved
configuration uses paths relative to the clone):

```bash
P=$PWD                                  # this project's folder
cd myoassist
export PYTHONPATH=.:$P
PY=$P/.venv/bin/python
```

The trained weights of the main run are in `weights/full_run1/` (P2, P3 per controller, C3 PPO policies). This runs
the estimator x controller x condition matrix with them, without any training:

```bash
$PY $P/scripts/run_matrix.py --env sim --session $P/assets/walking_policy --out $P/results/my_run --peak 0.3 \
    --p2-weights $P/weights/full_run1/p2_tcn.pt --p3-dir $P/weights/full_run1 \
    --c3-weights $P/weights/full_run1/c3_ppo.zip \
    --c3-weights-pattern "$P/weights/full_run1/c3_{perception}.zip" --seeds 10 \
    --conditions nominal,noisy,dropout,delay,harsh
$PY $P/scripts/analyze_matrix.py $P/results/my_run        # tables, statistics, figures
```

Result: `results/my_run/summary.csv` (one row per episode), `tables/`, `figures/`. A fall is pelvis height < 0.7 m.
Conditions: `nominal`, `noisy`, `dropout`, `delay`, `harsh` (definitions in `scripts/run_matrix.py`).
For a quick test add `--seeds 2 --conditions nominal`.

## 4b. Signal figure (needs a run folder with logs)

```bash
python scripts/signal_figs_sensors.py --run-dir results/my_run --condition delay --seed 3 --controller c1_gait --out fig.png   # P1, P2, P3 with C1
python scripts/signal_figs_sensors.py --run-dir results/my_run --condition nominal --seed 3 --perception p3_aware --out fig.png # P3 with C1, C2, C3
```

Both plot only episodes that exist in the run folder; choose a condition and seed in which the plotted episodes are successful.

## 5. Train everything from scratch (needs the walking policy, hours)

```bash
# (in the MyoAssist clone, as in step 4)
$PY $P/scripts/run_pipeline.py --preset quick --session $P/assets/walking_policy --out $P/results/quick   # minutes, only checks that it works
$PY $P/scripts/run_pipeline.py --preset full  --session $P/assets/walking_policy --out $P/results/full    # the real experiment
```

The pipeline does: data, P2, C3, P3 (once per controller), matrix, statistics, videos. The single steps are listed in
[docs/USAGE.md](docs/USAGE.md#running-the-steps-by-hand); `scripts/run_extra*.sh` produce the extra robustness runs of
the report (PPO training seeds, network seeds, P1 v2). The report's runs used a UCloud job with one simulator per CPU core.

## 6. Models, results and design files

This is a simulation study, so there are no hardware or CAD design files. What defines the system:

| File | What it is |
|---|---|
| `weights/full_run1/*.pt`, `*.zip` | trained models: P2 TCN, P3 control-aware TCN (one per controller), C3 PPO policies |
| `data/p2_tcn.pt`, `data/rollouts/` | P2 weights and the rollout data the networks are trained on |
| `data/ankle_template_*.npy` | ankle gait templates used by the controllers |
| MyoAssist MuJoCo model | the musculoskeletal human and the ankle exoskeleton: external, comes with MyoAssist |
| `results_summary/` | per-episode results and statistics of the three main matrices (M1 to M3) and of all extra experiments (P1 v2, PPO seeds, network seeds, tuned EKF, peak sweep), see its README |
| `src/common/contract.py` | the interface between estimation and control (`PerceptionState`) |

## 7. Build the submission ZIP

```bash
REPORT=path/to/report.pdf VIDEOS=path/to/mp4_folder bash scripts/make_submission_zip.sh
```

Creates `submission.zip` with report, code, models, result tables and videos, plus a short `README_SUBMISSION.txt`.
