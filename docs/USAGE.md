# Usage guide: running the pipeline, experiments and reproducing the report

(Back to the [project overview](../README.md).)

# OpenExo Project AI4 (technical details)

Research project for modular perception and controller experiments using MyoAssist and MuJoCo.

The project separates perception from control so that different perception methods and controllers can later be combined and evaluated using the same interface.

## Project structure

The simulator and the walking model (MyoAssist, the frozen human policy) are external and not shown here.
Everything below is ours. Perception and control are two independent parts that only meet in `src/common/`.

```
openexo-project-ai4
│
├── PERCEPTION ─────────────  "what is the ankle doing?"   sensors in, PerceptionState out
│   └── src/perception/
│       ├── bilateral_ekf.py      P1  two extended Kalman filters (classical baseline)
│       ├── tcn.py                P2  causal temporal conv. network, sliding window of sensor features
│       ├── tcn_model.py          P2/P3  network + gated variant (learnable sensor-group gates)
│       ├── p3_aware.py           P3  control-aware: same network as P2, trained against one controller
│       ├── tcn_features.py       sensor -> feature mapping, identical in training and live use
│       └── registry.py           perception factory: p1_ekf | p2_tcn | p3_aware
│
├── SHARED CONTRACT ────────  the only thing both sides know
│   └── src/common/
│       ├── contract.py           PerceptionState: validation and stance labels
│       ├── sensors.py            SensorObservation: encoder, foot force, last command, timestamp
│       └── types.py
│
├── CONTROL ────────────────  "what should the exo do?"   PerceptionState in, two exo commands out
│   └── src/controllers/
│       ├── gait_based.py         C1  stance-gated, velocity-scaled assistance
│       ├── impedance.py          C2  adaptive one-sided ankle impedance
│       ├── ppo.py                C3  PPO policy (observation in ppo_features.py)
│       ├── zero.py               c0  exo off (reference)
│       └── registry.py           controller factory: c1_gait | c2_impedance | c3_ppo
│
├── TRAINING ───────────────  the only code that may see both sides
│   └── src/training/
│       ├── surrogates.py         differentiable copies of the controllers (for P3)
│       ├── tcn_data.py           datasets and batches for P2 / P3
│       └── exo_control_env.py    gym environment for C3 (reward = total / plantarflexor / mixed effort)
│
├── ENVIRONMENT ────────────  the only code that touches the simulator
│   └── src/environment/
│       ├── frozen_human.py       MyoAssist + frozen walking policy + exo, reproducible resets
│       ├── sensor_model.py       noise, dropout bursts, delay
│       └── reference_gait_env.py policy-free proxy for testing the code
│
├── EVALUATION ─────────────  runs every perception with every controller
│   └── src/evaluation/
│       ├── runner.py  metrics.py       one episode, scalar metrics
│       ├── analysis.py                 tables, ANOVA, pairwise tests, figures
│       ├── results.py                  results folder, manifest, mapping
│       └── video.py  references.py     3x3 videos, oracle reference
│
├── scripts/                    entry points
│   ├── run_pipeline.py               everything in one command (quick | full)
│   ├── generate_p2_dataset.py  train_p2.py  train_p3.py  train_c3.py
│   ├── peak_sweep.py  run_matrix.py  analyze_matrix.py  render_video.py
│
├── tests/                      unit tests (no simulator) + simulator tests
├── tools/                      manual helper scripts (model inspection, plots); not tests
├── data/                       P2 weights, generated datasets
│
└── RESULTS ────────────────  one folder per experiment run (not in git)
    └── results/<run>/
        ├── index.md                  start here
        ├── report.md                 tables (mean ± sd), ANOVA, rankings
        ├── mapping.csv               condition x perception x controller x seed -> metrics, log, video, weights
        ├── manifest.json             settings, git commit, versions, weight hashes
        ├── summary.csv
        ├── tables/                   cell statistics, pairwise tests, ANOVA, mean ± sd matrices
        ├── figures/                  heat maps, interaction plots, bars, P3 gates
        ├── videos/                   3x3 grids: rows = perception, columns = controller
        ├── runs/                     per-step logs of every episode
        ├── weights/                  P2, P3 (one per controller), C3
        └── logs/                     console output of each pipeline step
```

## Architecture

The intended pipeline is:

    MyoAssist environment
            |
            v
      Raw observation
            |
            v
    Perception module
            |
            v
     PerceptionState
            |
            v
     Controller module
            |
            v
      Exoskeleton action

The shared interface between perception and control is `PerceptionState` in `src/common/types.py`.

## Environment setup

Requirements:

- Python 3.12
- Git
- uv

Create a virtual environment:

    uv venv --python 3.12 .venv

Activate it on macOS / Linux:

    source .venv/bin/activate

Activate it on Windows PowerShell:

    .venv\Scripts\Activate.ps1

Install the project:

    uv pip install -e .

MyoAssist is installed directly from the pinned Git commit defined in `pyproject.toml`.

Current MyoAssist commit:

    b1baf69da59dc6728515d0977cbc8fbf00b9225a

The project applies the dependency overrides required by the current MyoAssist setup:

- MuJoCo 3.4.x
- dm-control 1.0.36

## The experiment matrix

Perception and control are two separate packages that share **only** `PerceptionState` (`src/common/`).
`src/common/contract.py` defines and validates that contract; `tests/test_separation_unit.py` statically
checks that `src/perception` and `src/controllers` never import each other, the environment, the evaluation
code, or the simulator, and that neither can see ground truth.

| | module | status |
|---|---|---|
| **P1** | `perception/bilateral_ekf.py`: two ankle EKFs | done |
| **P2** | `perception/tcn.py`: causal TCN on a sliding window of sensor features | done (weights currently trained on a proxy, see below) |
| **P3** | `perception/p3_aware.py` (+ gated `tcn_model.GatedTCN`), trained by `scripts/train_p3.py` | done: same TCN as P2 + learnable gates on the sensor groups, trained through a differentiable copy of the downstream controller (one weight file per controller) |
| **C1** | `controllers/gait_based.py`: stance-gated, velocity-modulated assistance | done |
| **C2** | `controllers/impedance.py`: adaptive one-sided ankle impedance | done |
| **C3** | `controllers/ppo.py`: PPO policy on a 12-number observation built from `PerceptionState` | done: trained with the frozen human in the loop (`scripts/train_c3.py`) |

References (not candidates): perception `oracle` (ground truth, `evaluation/references.py`) and controller
`c0_zero` (exo off). New modules only have to be added to `perception/registry.py` / `controllers/registry.py`;
the matrix, the cross-matrix unit test and the video pick them up.

Sensors seen by perception (`SensorObservation`): ankle encoders (may be NaN), foot/toe force, the known previous
exo command and a **sample timestamp** (`time - sample_time` is the observable sensor latency). Noise, dropout
bursts and delay are injected by the environment (`environment/sensor_model.py`), never by a perception.

### P3 and C3 in short

**C3 (PPO).** Observation (12 numbers, `controllers/ppo_features.py`): estimated angle and velocity, stance flags,
time since stance/swing onset (from the labels it received) and its own previous command. Action: two numbers in
[-1, 1] mapped to the command range [-peak, 0]. Reward (`training/exo_control_env.py`, `train_c3.py --reward total|plantarflexor|mix`): minus the human's muscle
effort per step, a small penalty for exo use, optionally a command-smoothness penalty (`--smooth-penalty`), and a large
penalty for a fall. The effort term is the total effort, the plantarflexor effort, or (default, `mix`) their weighted
sum (`--pf-weight`, 0.5); each part is divided by its own exo-off mean, and a constant `--alive-bonus 1.0` is added, so walking without help is worth about 0 per step (without the bonus every step is negative and the agent learns that falling early is cheaper than walking on).
Sensor noise / dropout / delay are re-drawn each episode (domain randomisation). Default is **one PPO trained on the
oracle state** and then fed every perception's estimates ("train clean, test on estimates"); `train_c3.py --perception
p1_ekf|p2_tcn` + `run_matrix.py --c3-weights-pattern 'weights/c3_{perception}.zip'` trains one PPO per perception instead.

**P3 (control-aware).** Identical network, data and training budget as P2 (so the comparison is fair), with two changes:
(1) the loss also contains the command error the controller would make with the estimate instead of the truth,
`mean((f(estimate) - f(truth))^2) / peak^2`, where `f` is a differentiable copy of the controller
(`training/surrogates.py`: C1 exact, C2 with its online adaptation frozen, C3 the PPO actor network); (2) learnable
gates on the sensor groups (ankle encoder, own foot force, contralateral foot force, exo command) with an L1 penalty.
The gates show which simulated sensor information each controller needs (figure `p3_gates.png`, manifest, index.md).
P3 is trained **per controller** (`weights/p3_c1_gait.pt`, ...); the runner picks the file that matches the controller
of each cell. Approximations to keep in mind: C2's adaptation is not differentiated, and for C3 the stance/swing timers
and the previous command come from the logged data, not from the estimate.

### Run everything: `scripts/run_pipeline.py`

    dataset -> P2 -> C3 -> P3 (x3) -> matrix -> video -> statistics/report/index

All commands run from the MyoAssist clone (the saved session config has paths relative to it), with this project on
`PYTHONPATH`. On Linux the offscreen GL backend is set automatically (`egl`); on a Mac the default `glfw` is used.

    cd ~/myoassist
    export PYTHONPATH=.:/path/to/openexo-project
    P=/path/to/openexo-project
    PY=$P/.venv/bin/python

    # 1. quick check that everything works (a few minutes; numbers are NOT results)
    $PY $P/scripts/run_pipeline.py --preset quick --session $P/assets/walking_policy --out $P/results/quick

    # 2. the real experiment (hours; on UCloud set --n-envs to the number of cores)
    $PY $P/scripts/run_pipeline.py --preset full --session $P/assets/walking_policy --out $P/results/full_peak0.3 \
        --peak 0.3 --n-envs 8

Use a **new `--out` folder for every experiment**: finished steps leave `logs/<step>.done` and are skipped when the
command is repeated (resumes after an interruption; `--force c3` repeats a step, `--only` / `--skip` select steps,
`--set seeds=10` overrides a preset value).

### Choosing `--peak`: `scripts/peak_sweep.py`

Run this before the full experiment. It uses perfect perception with C1 and C2 against exo off for several peaks
(default 0.05, 0.1, 0.2, 0.3) and prints the change in human effort, plantarflexor effort, falls and speed. If no peak
changes the effort, the matrix cannot show a system-level effect of any perception method.

    $PY $P/scripts/peak_sweep.py --session $P/assets/walking_policy --out $P/results/peak_sweep

### Results folder

    results/<run>/
      index.md         start here: what is where, settings, learned P3 gates
      report.md        tables (mean ± sd) per condition, ANOVA (RQ1), rankings
      mapping.csv      one row per (condition, perception, controller, seed): metrics, per-step log, video + tile, weights used
      manifest.json    command lines, settings, git commits, library versions, sha256 + metadata of every weight file
      summary.csv      raw per-episode metrics
      tables/          cell_statistics.csv (n, mean, sd, sem, 95% CI, median), pairwise_perception_tests.csv (paired t,
                       Wilcoxon, Cohen's dz, Holm-adjusted p), rq2_p3_vs_baselines.csv, anova_perception_x_controller.csv,
                       matrix_<metric>_<condition>.csv ("mean ± sd" matrices for the paper)
      figures/         heat maps, interaction plots, bars with sd, p3_gates.png
      videos/          3x3 grid videos (rows = perception, columns = controller) + index.json
      runs/            per-step logs (.npz) of every episode
      weights/         every weight file used (P2, P3 per controller, C3 + sidecar json)
      logs/            console output of each pipeline step

### Running the steps by hand

    # P2 data from the REAL simulation, then P2 (CPU is enough)
    $PY $P/scripts/generate_p2_dataset.py --source sim --session $P/assets/walking_policy --episodes 150 --out $P/data/p2_dataset_sim.npz
    $PY $P/scripts/train_p2.py --data $P/data/p2_dataset_sim.npz --out $P/data/p2_tcn.pt
    # C3 (needs the real simulation; --vec subproc runs one simulator per core)
    $PY $P/scripts/train_c3.py --session $P/assets/walking_policy --peak 0.3 --timesteps 2000000 --n-envs 8 --vec subproc --out $P/results/x/weights/c3_ppo.zip
    # P3, once per controller
    $PY $P/scripts/train_p3.py --controller c1_gait --data $P/data/p2_dataset_sim.npz --peak 0.3 --out $P/results/x/weights/p3_c1_gait.pt
    # matrix, report, video
    $PY $P/scripts/run_matrix.py --env sim --session $P/assets/walking_policy --out $P/results/x --peak 0.3 \
        --p2-weights $P/data/p2_tcn.pt --p3-dir $P/results/x/weights --c3-weights $P/results/x/weights/c3_ppo.zip
    $PY $P/scripts/analyze_matrix.py $P/results/x
    $PY $P/scripts/render_video.py --env sim --session $P/assets/walking_policy --run-dir $P/results/x --grid --condition harsh \
        --p2-weights $P/data/p2_tcn.pt --p3-dir $P/results/x/weights --c3-weights $P/results/x/weights/c3_ppo.zip

`--peak` must be the same in C3 training, P3 training and the matrix (C3 refuses to load for another peak, `run_matrix.py` refuses P3 weights trained for another peak).

### UCloud

All reported results were produced on a UCloud CPU/GPU job: clone this repository and MyoAssist, create the environment like on
the Mac (`uv venv`, `uv pip install -e .`), copy the walking policy, run the quick preset, then the full one with `--n-envs` =
number of cores. `/work` persists between job restarts, `/tmp` does not. Everything ends up in the run folder; download the
folder (or just `index.md`, `report.md`, `tables/`, `figures/`, `videos/`). The `scripts/run_extra*.sh` default `P` to the
UCloud project path and can be overridden with `P=...`.

Conditions (`scripts/run_matrix.py`): `nominal` (encoder noise 0.03 rad), `noisy`, `dropout` (3 % burst starts,
5-step bursts), `delay` (3 steps = 100 ms), `harsh` (all combined). Seeds give identical initial gait and
sensor noise for every cell of a (condition, seed) pair, so cells are compared paired.

### What is measured

- perception: ankle angle/velocity RMSE, stance accuracy, compute time
- **`ctrl_dev_rmse`**: how far the exo command is from what the *same controller* would command from perfect state
  (a shadow controller runs on the oracle state in lock-step). Isolates how much perception error reaches the actuator.
- system (real simulation only): human muscle effort and plantarflexor effort relative to exo off, falls, speed
- mechanism (real simulation only): effort per muscle group (soleus, gastrocnemius, tibialis anterior, all others) and
  per leg, exo torque in Nm, plantarflexion torque delivered by the muscles at the ankle versus by the exo (the share
  the exo takes over), ankle range of motion and its right-left asymmetry, and a gait-cycle figure
  (`figures/gait_cycle_profiles.png`) showing when in the cycle each controller applies torque and how the soleus and
  the ankle muscle torque respond. Effort is the summed squared activation, a proxy and not a metabolic model.
- **research question 1** (does the perception ranking depend on the controller?): two-way ANOVA with the
  perception x controller interaction term, the best perception per controller, interaction plots.

### Important caveats

- **P2 weights shipped in `data/p2_tcn.pt` were trained on a proxy** (open-loop replay of the MyoAssist reference
  gait with synthetic foot force), because no walking policy was available when it was built. Loading them prints
  a warning. Retrain with `--source sim` (step 1) before reporting results. Training and evaluation episodes use
  disjoint parts of the trial (proxy) / disjoint seeds (sim: dataset seeds start at 1000, evaluation uses 0..N).
- `--env reference` is a policy-free proxy for testing the whole chain: the human ignores the exo, so human-effort,
  fall and speed metrics are meaningless there and the report says so. Only `--env sim` gives system-level results.
- The quick preset only checks the plumbing. With an untrained / random walking policy the human falls after ~25 steps and
  every number is meaningless.
- P1 ignores `sample_time`, so under delay it lags while P2 can compensate. That is a property of the current
  P1, not of EKFs; a latency-compensating EKF would be a fair extra row.
- `--peak 0.05` (about 5 Nm) may be too small to change the human at all: sweep `--peak` (0.05 ... 0.3) first.
- MyoAssist's `reset()` uses an unseeded RNG and leaks state between episodes; `FrozenHumanWalkingEnv` works
  around both (`seeded_unseeded_rng`, restoring the pristine state), verified by `tests/test_frozen_env_sim.py`.

## Tests

Fast unit tests (numpy/torch only, no MuJoCo): separation, the P x C contract matrix, C2, P2, sensor model,
evaluation chain:

    python -m unittest discover -s tests -p "*_unit.py" -t .

Integration test of the real environment (needs MyoAssist and the walking policy; run from the MyoAssist clone):

    OPENEXO_SESSION=/path/to/assets/walking_policy python -m unittest tests.test_frozen_env_sim

Original smoke tests:

Test the perception-controller pipeline:

    python -m tests.test_pipeline

Test that the MyoAssist model loads:

    python -m tests.test_openexo

Run the MuJoCo simulation smoke test:

    python -m tests.test_simulation

The simulation test performs multiple MuJoCo steps and checks that the model state remains finite.

## Development

Perception implementations belong in:

    src/perception/

Controller implementations belong in:

    src/controllers/

Shared interfaces belong in:

    src/common/

Environment-specific code belongs in:

    src/environment/

Local virtual environments, generated results, checkpoints, IDE files, packaging metadata, and Python cache files should not be committed.

## Current status

The study is finished and reported. The main matrix (3 perceptions x 3 controllers + oracle and exo-off references, 5 sensor
conditions, 10 evaluation seeds, `--peak 0.3`), six PPO training seeds, six network seeds and the improved EKF (P1 v2) have been
run on UCloud with the real walking policy. Numbers in the report come from `results/full_run1*` (not in git, see
"Reproducing the report" below).

Known limitations (also stated in the report): one frozen walking policy, 10 evaluation seeds per cell, the stance label is the
touch-sensor contact (not checked against physical foot-ground contact), a fall is `pelvis height < 0.7 m`.

## Walking policy and MyoAssist

- MyoAssist is a separate clone (`myoassist/`, git-ignored), pinned to commit `b1baf69da59dc6728515d0977cbc8fbf00b9225a`.
- The frozen walking policy (`assets/walking_policy`, git-ignored) is **not our work and is not redistributed here**. It was
  trained by another student project (A. Lind-Thomsen and A. M. Ellegaard, "Prostetichs RL training",
  https://github.com/anders-lind/Prostetichs_RL_training; PPO, 30 M steps, 128 environments, checkpoint 29.9 M steps) and was
  provided by the course supervisor. Put it in `assets/walking_policy` (it must contain `session_config.json` and the model
  checkpoint) before running anything that needs the simulator.
- Our episodes end only when the pelvis falls below `safe_height` (0.7 m, from the policy's session config); the
  out-of-trajectory termination and the step limit of the imitation environment are switched off in `src/environment/frozen_human.py`.

## Extra experiments: tuned EKF and more C3 training seeds

`scripts/run_extra.sh` (set `S` to the walking policy session) trains a C3 on a P1 whose EKF measurement std follows the
condition's encoder noise (`--ekf-tuned`), trains C3 with additional training seeds for P1, P2 and P3, runs the matching
matrices, and calls `scripts/analyze_c3_seeds.py` (per-training-seed fall rates, P3 against P1/P2 with the exact sign-flip
test and the number of seeds in which P3 is better) and `scripts/compare_ekf_tuned.py` (fixed against tuned EKF).
With few training seeds the smallest possible sign-flip p-value is 0.25 (3 seeds) or 0.0625 (5 seeds).

### Second batch: a stronger EKF baseline (P1 v2) and training seeds 3 and 4

`p1_ekf_v2` (`ImprovedBilateralEKFPerception`, not part of the default 3x3 matrix; name it with `--perceptions p1_ekf_v2`)
is the same pair of ankle EKFs as P1 with three changes: the output angle is extrapolated over the sensor latency
(`time - sample_time`, the same time stamp that the TCN reads as a feature), the measurement noise is matched to the
condition, and the stance label uses a noise-aware threshold with hysteresis instead of a fixed 10 N threshold.
`scripts/run_extra2.sh` (set `S` as above) trains a C3 on its estimates for training seeds 0-4, evaluates C1/C2/C3 in all five
conditions, trains C3 training seeds 3 and 4 for P1/P2/P3, and runs `scripts/analyze_c3_seeds.py` over five training seeds
(`results/c3_seeds5`) and `scripts/compare_ekf_v2.py` (P1 fixed, tuned, v2 with P2/P3 as reference). It writes only new files;
existing result folders and videos are not touched.

### Third batch: training seeds of the perception networks (P2 and P3)

`scripts/run_extra3.sh` trains P2 and P3 (for C1, C2 and C3) with network seeds 1-4 on the same dataset and with the same settings
as the main run (seed 0), trains a C3 on the estimates of each network, evaluates P2/P3 x C1/C2/C3 in all five conditions, and
analyses the fall rate, the plantarflexor change and the command deviation over the five network seeds
(`results/net_seeds_c1|c2|c3`, with `scripts/analyze_c3_seeds.py --controller ...`). This shows whether the effect of the
control-aware loss is repeatable or the result of one network training run. P1 is taken from the PPO seed with the same number.


## Signal figures (controller input and output over time)

`scripts/signal_figs.py` draws, from the logs a matrix run already saved (`<run-dir>/runs/*.npz`; no simulation, no MuJoCo needed),
what each controller receives (estimated right-ankle angle and velocity, stance) and what it sends (right exo command), for
every perception x controller, in the windows 0-5 s and 0-7 s, with the true heel strikes (step period) marked and the command error
caused by the perception (command minus the command the same controller gives on the true state).

    python scripts/signal_figs.py --run-dir results/full_run1 --out results/signal_figs --conditions nominal,delay,harsh
    # with the improved EKF from its own matrix folder:
    python scripts/signal_figs.py --run-dir results/full_run1 --extra-dir results/full_run1_v2s0 \
        --perceptions p1_ekf,p1_ekf_v2,p2_tcn,p3_aware --out results/signal_figs_v2 --conditions nominal,delay,harsh

Output: `figures/signals_<condition>_<window>s.png`, `tables/signal_summary.csv` (errors inside the window), `tables/cycle_period.csv`.
The run folder must be one that stored logs (no `--no-logs`).

`scripts/signal_figs_sensors.py` plots, for one condition and evaluation seed, the signals of the episodes themselves (encoder and force measurements, estimated and true angle and stance, command and the command of the same controller for the true state; no separate oracle rollout): either P1, P2 and P3 with one controller (`--controller c1_gait`, the report's Fig. 5) or one estimator with C1, C2 and C3 (`--perception p3_aware`).

## Reproducing the report

Re-evaluating the saved weights reproduces the evaluation numbers; **retraining** (P2, P3, C3) gives different numbers because
the PPO result varies by up to 80 points between training seeds (see the report).

| Report item | Script | Input |
| --- | --- | --- |
| Main matrix, Fig. fall rates, tables | `scripts/run_pipeline.py --preset full --peak 0.3` | walking policy |
| Extra EKF, PPO seeds, network seeds | `scripts/run_extra.sh`, `run_extra2.sh`, `run_extra3.sh` | main run weights |
| Seed tables (PPO seeds, network seeds) | `scripts/analyze_c3_seeds.py` | `results/full_run1_*` |
| Check of the typed seed-table numbers | `scripts/verify_report_tables.py` | outputs of the line above |
| Oracle / exo-off rows, angle/velocity RMSE, stance F1, exact McNemar | `scripts/report_extras.py` | `results/full_run1_c3per2`, `full_run1_v2s0` |
| Report Fig. 2-4 (heat map, accuracy vs fall rate, seed variation); stored in `docs/report_figures/` | `scripts/report_figs.py results_summary/extra_experiments docs/report_figures` | `results_summary/extra_experiments` |
| Fall rates as bar chart (older figure) | `scripts/make_report_figs.py` | the two matrix folders |
| Input/output signal figure | `scripts/signal_figs.py` | per-step logs (`runs/*.npz`) |
| Videos | `scripts/render_final_videos.sh` | main run weights |

The 3x3 videos of the report are linked there (YouTube).
