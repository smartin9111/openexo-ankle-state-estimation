# Ankle exoskeleton state estimation: does the estimator have to know the controller?

**Simulation study of how sensor-based state estimation (Kalman filter vs. learned networks) affects a powered ankle exoskeleton, with a frozen human walking policy in MuJoCo / MyoAssist.**

University of Southern Denmark (SDU), *Projekt i KI* (10 ECTS), autumn 2026.
Built on the [MyoAssist](https://github.com/neumovelab/myoassist) musculoskeletal simulator (MuJoCo).

| | |
|---|---|
| **Martin Sinka** | perception (P1, P1 v2, P2, P3), simulation environment, sensor model, evaluation and statistics, experiment pipeline |
| **Georgios Iliopoulos** | controllers (C1 gait rule, C2 impedance, C3 PPO) and the C3 training environment |

---

## The question

A powered ankle exoskeleton only helps if it knows *what the ankle is doing right now*: angle, velocity, stance or swing.
The sensors that tell it are noisy, drop out and arrive late. Two things are usually built separately: an **estimator**
(perception) and a **controller**. We asked what happens if they are not independent.

* **RQ1.** Does the ranking of the estimators depend on which controller sits behind them?
* **RQ2.** Does an estimator that is trained *through* the controller (control-aware, **P3**) beat a Kalman filter (**P1**) and a normal temporal convolutional network (**P2**)?

## What is in it

```
 sensors (encoder, foot force, last command, timestamp; noise, dropout, delay)
        │
        ▼
  PERCEPTION ─ P1 EKF │ P1 v2 latency-aware EKF │ P2 causal TCN │ P3 control-aware TCN
        │   PerceptionState (angle, velocity, stance)   ← the only thing both sides share
        ▼
  CONTROLLER ─ C1 stance-gated gait rule │ C2 adaptive impedance │ C3 PPO policy
        │   two exo commands (peak 30 Nm)
        ▼
  MyoAssist human (frozen walking policy) + ankle exo, MuJoCo
```

* **3 estimators × 3 controllers × 5 sensor conditions × 10 evaluation seeds**, plus oracle (perfect state) and exo-off references.
* **P3** has the same network and training budget as P2, but its loss also contains the *command error the controller would make* with the estimate instead of the truth (a differentiable copy of the controller), and learnable gates on the sensor groups.
* Perception and control share only `PerceptionState`; a unit test statically checks that neither imports the other, the environment or ground truth.
* The exact statistics are paired by evaluation seed: exact McNemar for fall rates, paired t / Wilcoxon / Cohen's dz for continuous metrics, Holm correction.
* Extra robustness checks: 6 PPO training seeds, 6 network training seeds, a stronger latency-compensating EKF baseline (P1 v2).

## Results in short

<p align="center"><img src="docs/images/fig_fall_rates.png" width="780" alt="Fall rate per condition, estimator and controller"></p>

* The reference rows work: with perfect state or with the exo off the human **never falls** (0 % in every condition).
* The **plain EKF is fragile under sensor delay**: with the fixed EKF the human falls in 0 % / 60 % / 90 % of the episodes with C1 / C2 / C3.
* With the **PPO controller (C3)**, the control-aware **P3 falls less than the EKF** (McNemar, discordant episodes 7:0 under delay and 9:0 under the harsh condition; both significant after Holm correction over the two comparators P1 and P2; not significant with noise only).
* **P3 does not beat the ordinary TCN (P2).** Pooled over C3 the discordant episodes are 9:10 (p = 1.0). The gain over the EKF comes mostly from a *learned, latency-aware estimator*, not clearly from the control-aware loss.
* Against a stronger, latency-compensating EKF (P1 v2), P3 does not win with C1 or C2; with the PPO controller it still falls less (noisy and harsh 7:0; exploratory, because P1 v2 was developed on the same evaluation seeds: unadjusted p = 0.016, Holm over the three comparators 0.047 and 0.031).
* Estimation accuracy under delay (C3): ankle-angle RMSE 0.18 rad (P1), 0.053 (P2), 0.049 (P3); stance F1 0.46 / 0.76 / 0.87.
* **The PPO result is unstable across training seeds** (fall rates of one cell vary by up to 80 percentage points), so single-seed conclusions are unsafe. This is reported openly.

<p align="center"><img src="docs/images/signals_c1_delay_est.png" width="780" alt="Sensor, estimate and command signals of P1, P2 and P3 with C1 under sensor delay"></p>
<p align="center"><em>Sensor, estimate and command signals of three successful episodes (evaluation seed 3, 0 to 7 s) with the gait-based controller C1 under 100 ms sensor delay: the fixed EKF (P1) lags the true ankle angle, P2 and P3 follow it. All signals come from the plotted episode itself (<code>scripts/signal_figs_sensors.py</code>). Older figures that compare against a separate oracle rollout are in <code>docs/images/signals_*_7s.png</code> (<code>scripts/signal_figs.py</code>).</em></p>

<p align="center"><img src="docs/images/p3_gates.png" width="420" alt="Learned sensor gates of P3 per controller"> <img src="docs/images/gait_cycle_profiles.png" width="420" alt="Exo torque over the gait cycle"></p>
<p align="center"><em>Left: which sensor groups P3 keeps for each controller (learned gates). Right: when in the gait cycle each controller applies torque.</em></p>

Videos (3 × 3 grids, rows P1/P2/P3, columns C1/C2/C3; one illustrative episode, not a result):
[nominal](https://youtu.be/8sLHIkKjKJY) · [delay](https://youtu.be/RAhxq9Ly0r4) · [harsh](https://youtu.be/jRsV9pvUHo0)

## Limitations (stated honestly)

One frozen walking policy; 10 evaluation seeds per cell; simulated sensors only; the stance label is the touch-sensor contact, not checked against physical ground contact; a fall is *pelvis height < 0.7 m*; PPO results vary strongly with the training seed; the P3 surrogate approximates C2's online adaptation and, for C3, uses logged timers.

## Repository layout

```
src/common/        the shared PerceptionState contract and sensor types
src/perception/    P1 / P1 v2 EKF, P2 TCN, P3 control-aware TCN, feature mapping
src/controllers/   C1 gait rule, C2 impedance, C3 PPO            (Georgios Iliopoulos)
src/training/      differentiable controller copies (P3), datasets, C3 training environment
src/environment/   MyoAssist + frozen human + exo, sensor model (noise, dropout, delay)
src/evaluation/    episode runner, metrics, statistics, tables, figures, video
scripts/           pipeline entry points and analysis; tools/ small helpers; tests/ unit tests
weights/full_run1/ trained P2, P3 (one per controller) and C3 weights of the main run
results_summary/   per-episode results and statistics of the main matrices (M1 to M3) and all extra experiments
HOW_TO_RUN.md      short how-to: install, tests, evaluate the trained models, retrain, submission ZIP
docs/USAGE.md      full technical guide: running every step, results folder, reproducing the report
```

## Quick start

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -e .          # installs MyoAssist (pinned commit b1baf69) and MuJoCo 3.4
python -m unittest discover -s tests -p "*_unit.py" -t .      # 84 unit tests, no simulator needed
```

Running the simulator needs the frozen human walking policy. **It is not our work and is not included here.** It was trained
by another student project (A. Lind-Thomsen and A. M. Ellegaard, [Prostetichs RL training](https://github.com/anders-lind/Prostetichs_RL_training))
and has to be obtained from there. Put it in `assets/walking_policy`. A short how-to is in **[HOW_TO_RUN.md](HOW_TO_RUN.md)**; full instructions, every experiment command and the
table that maps each number of the report to a script are in **[docs/USAGE.md](docs/USAGE.md)**.

## Credits

* Walking policy: A. Lind-Thomsen and A. M. Ellegaard (see above).
* Simulator: [MyoAssist](https://github.com/neumovelab/myoassist) (MuJoCo musculoskeletal model).
* Course supervision: SDU, *Projekt i KI*.
