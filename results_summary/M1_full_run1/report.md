# Perception x controller matrix: results

- environment: sim | seeds per cell: 10 | conditions: nominal, noisy, dropout, delay, harsh
- perceptions: p1_ekf, p2_tcn, p3_aware (+ `oracle` reference) | controllers: c1_gait, c2_impedance, c3_ppo (+ `c0_zero` reference)
- primary metric for RQ1: `human_effort_rel_pct`

Cells show mean ± sd over seeds. `ctrl_dev_rmse` = RMSE between the command the controller issued from the
estimated state and the command the same controller (shadow copy) issues from perfect state, i.e. how much
perception error reaches the actuator.

## Condition: nominal

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.02768 ± 0.0012 | 0.02957 ± 0.0012 | 0.05227 ± 0.0073 |
| p2_tcn | 0.02965 ± 0.0017 | 0.02687 ± 0.0024 | 0.06102 ± 0.01 |
| p3_aware | 0.0281 ± 0.0028 | 0.02998 ± 0.0018 | 0.07257 ± 0.015 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.02926 ± 0.00045 | 0.02871 ± 0.00062 | 0.02834 ± 0.0015 |
| p2_tcn | 0.0289 ± 0.0006 | 0.03035 ± 0.0011 | 0.06113 ± 0.021 |
| p3_aware | 0.02877 ± 0.00061 | 0.03152 ± 0.0012 | 0.07894 ± 0.038 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.716 ± 0.042 | 1.724 ± 0.045 | 1.758 ± 0.11 |
| p2_tcn | 0.973 ± 0.037 | 1.023 ± 0.052 | 1.719 ± 0.4 |
| p3_aware | 0.9863 ± 0.033 | 1.008 ± 0.04 | 1.922 ± 0.65 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 1 ± 0 |
| p2_tcn | 0.9844 ± 0.0031 | 0.9822 ± 0.0037 | 0.9452 ± 0.042 |
| p3_aware | 0.9876 ± 0.0034 | 0.9746 ± 0.0042 | 0.9378 ± 0.038 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5632 ± 0.15 | 0.4136 ± 0.23 | -0.2005 ± 0.97 |
| p2_tcn | 0.5667 ± 0.15 | 0.4508 ± 0.36 | -0.7711 ± 1.4 |
| p3_aware | 0.5625 ± 0.2 | 0.4956 ± 0.15 | -0.7986 ± 0.89 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.113 ± 0.75 | -5.281 ± 0.64 | -7.941 ± 5.1 |
| p2_tcn | -2.821 ± 0.89 | -6.381 ± 0.81 | -8.494 ± 6.6 |
| p3_aware | -3.485 ± 1 | -6.155 ± 0.91 | -5.933 ± 5.3 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -3.56 ± 1.4 | -7.327 ± 1.2 | -12.38 ± 3 |
| p2_tcn | -4.906 ± 1.4 | -9.036 ± 1.5 | -10.81 ± 6.4 |
| p3_aware | -5.388 ± 1.6 | -9.013 ± 1.5 | -8.118 ± 8.3 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.6966 ± 0.65 | -3.276 ± 1.2 | -3.609 ± 7.9 |
| p2_tcn | -0.7823 ± 1.1 | -3.775 ± 1.5 | -6.219 ± 7.3 |
| p3_aware | -1.621 ± 1.2 | -3.358 ± 1.2 | -3.813 ± 3.5 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.561 ± 1.2 | -5.299 ± 1.2 | -0.6587 ± 8.5 |
| p2_tcn | -3.442 ± 0.69 | -6.113 ± 1.8 | -1.24 ± 14 |
| p3_aware | -4.163 ± 1.1 | -5.826 ± 1.4 | 4.569 ± 14 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.849 ± 1 | -5.264 ± 1.3 | -12.14 ± 3.8 |
| p2_tcn | -2.456 ± 1.5 | -6.528 ± 1.7 | -12.67 ± 5.3 |
| p3_aware | -3.089 ± 1.4 | -6.338 ± 1.3 | -11.95 ± 1.7 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.959 ± 0.31 | 1.354 ± 0.32 | 1.536 ± 0.61 |
| p2_tcn | 1.21 ± 0.31 | 1.455 ± 0.32 | 1.364 ± 1.1 |
| p3_aware | 1.237 ± 0.4 | 1.404 ± 0.3 | 1.005 ± 0.63 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.7501 ± 0.25 | 0.7842 ± 0.34 | 0.183 ± 1.8 |
| p2_tcn | 0.7654 ± 0.2 | 0.9282 ± 0.52 | -0.4937 ± 2.4 |
| p3_aware | 0.825 ± 0.31 | 0.9787 ± 0.26 | -0.7164 ± 1.7 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -6.784 ± 1.5 | -10.78 ± 1.6 | -15.8 ± 2.5 |
| p2_tcn | -8.118 ± 0.96 | -13.08 ± 1.7 | -16.06 ± 3.8 |
| p3_aware | -8.752 ± 1.9 | -12.68 ± 1.5 | -15.78 ± 3.2 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 6.548 ± 0.1 | 6.638 ± 0.2 | 13.8 ± 0.32 |
| p2_tcn | 6.691 ± 0.1 | 7.195 ± 0.14 | 14.18 ± 0.64 |
| p3_aware | 6.794 ± 0.1 | 6.961 ± 0.13 | 14.24 ± 0.38 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 19.37 ± 0.31 | 20.28 ± 0.53 | 35.92 ± 0.44 |
| p2_tcn | 19.94 ± 0.27 | 22.07 ± 0.44 | 36.62 ± 1.3 |
| p3_aware | 20.3 ± 0.43 | 21.43 ± 0.38 | 36.65 ± 1.2 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.498 ± 2 | 2.411 ± 3.7 | -12.03 ± 20 |
| p2_tcn | 2.083 ± 2 | 0.216 ± 2.6 | -5.028 ± 21 |
| p3_aware | 2.006 ± 2.6 | -0.3353 ± 2.9 | -25.25 ± 6.1 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0 ± 0 | 0 ± 0 | 0.7 ± 0.48 |
| p2_tcn | 0 ± 0 | 0 ± 0 | 0.5 ± 0.53 |
| p3_aware | 0 ± 0 | 0 ± 0 | 1 ± 0 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.109 ± 0.0087 | 1.13 ± 0.019 | 1.178 ± 0.047 |
| p2_tcn | 1.113 ± 0.0055 | 1.156 ± 0.025 | 1.196 ± 0.071 |
| p3_aware | 1.118 ± 0.01 | 1.155 ± 0.012 | 1.221 ± 0.082 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08559 ± 0.00058 | 0.08578 ± 0.0006 | 0.08688 ± 0.00084 |
| p2_tcn | 0.4198 ± 0.0024 | 0.4209 ± 0.005 | 0.426 ± 0.0053 |
| p3_aware | 0.4507 ± 0.0034 | 0.4512 ± 0.0026 | 0.459 ± 0.0053 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.11 ± 0.75 (n=10 of 10) | -5.28 ± 0.64 (n=10 of 10) | -13.6 ± 0.33 (n=3 of 10) |
| p2_tcn | -2.82 ± 0.89 (n=10 of 10) | -6.38 ± 0.81 (n=10 of 10) | -13.5 ± 0.56 (n=5 of 10) |
| p3_aware | -3.48 ± 1 (n=10 of 10) | -6.15 ± 0.91 (n=10 of 10) | no fall-free seed (0 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.563 ± 0.15 (n=10 of 10) | 0.414 ± 0.23 (n=10 of 10) | 0.293 ± 0.17 (n=3 of 10) |
| p2_tcn | 0.567 ± 0.15 (n=10 of 10) | 0.451 ± 0.36 (n=10 of 10) | -0.153 ± 0.25 (n=5 of 10) |
| p3_aware | 0.563 ± 0.2 (n=10 of 10) | 0.496 ± 0.15 (n=10 of 10) | no fall-free seed (0 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 0.668 | 0.516 | 0.01 |
| controller | 26.7 | 1.26e-09 | 0.38 |
| interaction | 0.935 | 0.448 | 0.03 |

- best perception per controller: {'c1_gait': 'p3_aware', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p3_aware'}
- identical perception ordering under every controller: **False**

## Condition: noisy

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1266 ± 0.025 | 0.08265 ± 0.0065 | 0.09995 ± 0.012 |
| p2_tcn | 0.05083 ± 0.018 | 0.04625 ± 0.0032 | 0.08083 ± 0.016 |
| p3_aware | 0.06728 ± 0.022 | 0.04334 ± 0.002 | 0.07961 ± 0.02 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.07244 ± 0.0062 | 0.07188 ± 0.0037 | 0.07067 ± 0.0047 |
| p2_tcn | 0.0408 ± 0.0039 | 0.04207 ± 0.0018 | 0.07062 ± 0.022 |
| p3_aware | 0.05283 ± 0.025 | 0.03969 ± 0.0014 | 0.07752 ± 0.037 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 2.718 ± 0.24 | 2.663 ± 0.14 | 2.588 ± 0.3 |
| p2_tcn | 1.113 ± 0.11 | 1.172 ± 0.057 | 1.716 ± 0.092 |
| p3_aware | 1.697 ± 1.1 | 1.171 ± 0.067 | 1.763 ± 0.18 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.7246 ± 0.1 | 0.6922 ± 0.034 | 0.7212 ± 0.071 |
| p2_tcn | 0.9329 ± 0.024 | 0.9184 ± 0.0089 | 0.8672 ± 0.045 |
| p3_aware | 0.8659 ± 0.13 | 0.9243 ± 0.0082 | 0.8711 ± 0.047 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.7889 ± 1.5 | -0.2486 ± 0.84 | -0.6943 ± 1.6 |
| p2_tcn | -0.024 ± 1.6 | 0.2592 ± 0.19 | -0.4681 ± 0.8 |
| p3_aware | -0.09386 ± 1.4 | 0.3726 ± 0.21 | -0.7041 ± 0.94 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 4.971 ± 6.2 | -2.098 ± 3.3 | -2.075 ± 6.2 |
| p2_tcn | -1.637 ± 5.7 | -5.826 ± 0.86 | -6.53 ± 6.3 |
| p3_aware | -0.4606 ± 7.5 | -5.756 ± 0.77 | -5.764 ± 6.8 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.618 ± 7.9 | -3.91 ± 5.9 | -4.504 ± 9.2 |
| p2_tcn | -1.897 ± 10 | -7.527 ± 1.6 | -10.67 ± 4.7 |
| p3_aware | -2.18 ± 11 | -8.062 ± 1.7 | -10.1 ± 7.6 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 8.224 ± 7.9 | -0.3136 ± 4.1 | 0.2933 ± 7.2 |
| p2_tcn | -1.368 ± 1.6 | -4.159 ± 1 | -2.449 ± 8.5 |
| p3_aware | 1.235 ± 6.1 | -3.502 ± 1.4 | -1.574 ± 9.4 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 15.27 ± 9.7 | 7.393 ± 9 | 13.33 ± 18 |
| p2_tcn | -0.4227 ± 9.2 | -6.749 ± 1 | 1.463 ± 13 |
| p3_aware | 1.547 ± 12 | -5.902 ± 1.2 | 5.271 ± 17 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.9607 ± 6.5 | -7.58 ± 3 | -10.95 ± 4.9 |
| p2_tcn | -2.346 ± 3.8 | -5.289 ± 1.3 | -11.12 ± 2.7 |
| p3_aware | -1.628 ± 5.2 | -5.668 ± 1.1 | -12.13 ± 2.8 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.322 ± 1 | 1.407 ± 0.54 | 1.188 ± 1 |
| p2_tcn | 0.9436 ± 0.42 | 1.383 ± 0.4 | 1.096 ± 0.6 |
| p3_aware | 1.188 ± 0.48 | 1.361 ± 0.31 | 0.8581 ± 0.72 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.973 ± 1.7 | -0.4844 ± 1.3 | -1.038 ± 2.6 |
| p2_tcn | -0.09907 ± 2.9 | 0.6242 ± 0.34 | -0.22 ± 1.6 |
| p3_aware | -0.388 ± 2.7 | 0.7778 ± 0.32 | -0.5673 ± 1.9 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -7.441 ± 6.5 | -8.14 ± 2.7 | -11.59 ± 2.5 |
| p2_tcn | -6.814 ± 3.4 | -11.45 ± 1.6 | -14.13 ± 2.9 |
| p3_aware | -5.95 ± 4.2 | -11.49 ± 1.4 | -12.96 ± 4.4 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 12.12 ± 2 | 9.06 ± 0.53 | 14.28 ± 0.65 |
| p2_tcn | 6.516 ± 0.53 | 6.861 ± 0.21 | 14.17 ± 0.43 |
| p3_aware | 6.58 ± 0.28 | 6.667 ± 0.21 | 14.21 ± 0.63 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 30.9 ± 4.5 | 25.22 ± 1.3 | 35.57 ± 1.4 |
| p2_tcn | 19.27 ± 0.66 | 20.95 ± 0.59 | 36.09 ± 1.1 |
| p3_aware | 19.34 ± 1.3 | 20.49 ± 0.67 | 35.84 ± 1.1 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 13.18 ± 61 | -2.747 ± 14 | 0.9075 ± 21 |
| p2_tcn | -1.19 ± 3.3 | 3.833 ± 1.7 | -17.13 ± 14 |
| p3_aware | -1.561 ± 16 | 2.511 ± 2.9 | -22.82 ± 14 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 1 ± 0 |
| p2_tcn | 0.1 ± 0.32 | 0 ± 0 | 0.8 ± 0.42 |
| p3_aware | 0.4 ± 0.52 | 0 ± 0 | 0.9 ± 0.32 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.191 ± 0.069 | 1.183 ± 0.026 | 1.221 ± 0.065 |
| p2_tcn | 1.154 ± 0.096 | 1.132 ± 0.013 | 1.176 ± 0.051 |
| p3_aware | 1.163 ± 0.091 | 1.145 ± 0.011 | 1.194 ± 0.06 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08651 ± 0.0036 | 0.08691 ± 0.0033 | 0.08762 ± 0.0018 |
| p2_tcn | 0.4277 ± 0.012 | 0.4293 ± 0.012 | 0.4341 ± 0.014 |
| p3_aware | 0.4666 ± 0.023 | 0.4627 ± 0.014 | 0.4668 ± 0.011 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) |
| p2_tcn | -3.42 ± 0.91 (n=9 of 10) | -5.83 ± 0.86 (n=10 of 10) | -11.7 ± 0.63 (n=2 of 10) |
| p3_aware | -3.29 ± 0.68 (n=6 of 10) | -5.76 ± 0.77 (n=10 of 10) | -12.2 (n=1 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) |
| p2_tcn | 0.478 ± 0.22 (n=9 of 10) | 0.259 ± 0.19 (n=10 of 10) | -0.0748 ± 0.4 (n=2 of 10) |
| p3_aware | 0.463 ± 0.14 (n=6 of 10) | 0.373 ± 0.21 (n=10 of 10) | 0.202 (n=1 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 1.72 | 0.185 | 0.04 |
| controller | 3.3 | 0.0418 | 0.07 |
| interaction | 0.328 | 0.858 | 0.01 |

- best perception per controller: {'c1_gait': 'p1_ekf', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p3_aware'}
- identical perception ordering under every controller: **False**

## Condition: dropout

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.03071 ± 0.0015 | 0.04108 ± 0.0064 | 0.06754 ± 0.006 |
| p2_tcn | 0.03153 ± 0.0021 | 0.02956 ± 0.0017 | 0.07153 ± 0.014 |
| p3_aware | 0.02989 ± 0.0018 | 0.03218 ± 0.0028 | 0.07349 ± 0.011 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1215 ± 0.024 | 0.1135 ± 0.024 | 0.1176 ± 0.039 |
| p2_tcn | 0.03666 ± 0.003 | 0.03751 ± 0.0029 | 0.07383 ± 0.018 |
| p3_aware | 0.04009 ± 0.0032 | 0.03757 ± 0.0024 | 0.08666 ± 0.035 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 2.115 ± 0.12 | 2.062 ± 0.11 | 2.164 ± 0.2 |
| p2_tcn | 1.058 ± 0.052 | 1.084 ± 0.052 | 1.788 ± 0.3 |
| p3_aware | 1.1 ± 0.047 | 1.098 ± 0.052 | 1.905 ± 0.57 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 1 ± 0 |
| p2_tcn | 0.9828 ± 0.0023 | 0.9775 ± 0.0032 | 0.956 ± 0.022 |
| p3_aware | 0.9859 ± 0.0019 | 0.9741 ± 0.0052 | 0.9135 ± 0.07 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5915 ± 0.24 | 0.3658 ± 0.3 | -0.3689 ± 1.2 |
| p2_tcn | 0.5362 ± 0.2 | 0.4336 ± 0.28 | -0.9951 ± 1.3 |
| p3_aware | 0.5744 ± 0.19 | 0.4142 ± 0.18 | -1.019 ± 1.1 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.189 ± 1.1 | -4.912 ± 0.84 | -7.033 ± 6 |
| p2_tcn | -2.94 ± 0.98 | -6.354 ± 0.66 | -4.378 ± 7.4 |
| p3_aware | -3.341 ± 0.87 | -6.185 ± 0.6 | -5.482 ± 6.3 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -3.875 ± 1.8 | -6.832 ± 1.3 | -11.33 ± 5.7 |
| p2_tcn | -5.195 ± 1.6 | -8.808 ± 1.2 | -9.16 ± 6.9 |
| p3_aware | -5.192 ± 1.8 | -8.916 ± 1.3 | -8.26 ± 9.6 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.5403 ± 1.2 | -3.039 ± 1.4 | -2.838 ± 7.6 |
| p2_tcn | -0.7347 ± 1.2 | -3.956 ± 1.2 | 0.2956 ± 9.2 |
| p3_aware | -1.532 ± 1 | -3.517 ± 1.1 | -2.817 ± 6.9 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.475 ± 1.3 | -5.097 ± 1.7 | 2.269 ± 9.7 |
| p2_tcn | -3.106 ± 0.79 | -6.292 ± 1.3 | 7.027 ± 16 |
| p3_aware | -3.987 ± 1 | -6.106 ± 0.9 | 7.361 ± 14 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.021 ± 1.2 | -4.805 ± 0.85 | -12.39 ± 5.1 |
| p2_tcn | -2.838 ± 1.6 | -6.388 ± 0.75 | -10.96 ± 5 |
| p3_aware | -2.964 ± 1.3 | -6.226 ± 1 | -12.85 ± 3.3 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.9879 ± 0.28 | 1.454 ± 0.38 | 1.553 ± 1.1 |
| p2_tcn | 1.045 ± 0.3 | 1.432 ± 0.28 | 1.275 ± 0.59 |
| p3_aware | 1.221 ± 0.36 | 1.369 ± 0.3 | 0.9267 ± 0.74 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.7898 ± 0.34 | 0.6525 ± 0.42 | -0.1537 ± 1.8 |
| p2_tcn | 0.78 ± 0.3 | 0.9078 ± 0.37 | -1.223 ± 2.5 |
| p3_aware | 0.8297 ± 0.32 | 0.8792 ± 0.26 | -1.047 ± 1.9 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -7.039 ± 1.7 | -10.22 ± 1.6 | -15.83 ± 2.9 |
| p2_tcn | -7.885 ± 1.8 | -12.32 ± 1.4 | -13.85 ± 4.2 |
| p3_aware | -8.91 ± 1.6 | -12.54 ± 1.2 | -15.13 ± 2.8 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 6.498 ± 0.1 | 6.289 ± 0.34 | 13.74 ± 0.28 |
| p2_tcn | 6.596 ± 0.082 | 6.989 ± 0.13 | 14.51 ± 0.58 |
| p3_aware | 6.777 ± 0.087 | 6.887 ± 0.2 | 14.18 ± 0.36 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 19.3 ± 0.33 | 19.33 ± 1 | 35.84 ± 0.91 |
| p2_tcn | 19.67 ± 0.28 | 21.42 ± 0.43 | 36.56 ± 0.38 |
| p3_aware | 20.28 ± 0.24 | 21.22 ± 0.56 | 36.37 ± 0.99 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.276 ± 2.5 | -0.386 ± 5.8 | -2.188 ± 18 |
| p2_tcn | 1.219 ± 2.5 | 0.6119 ± 2.8 | -22.22 ± 18 |
| p3_aware | 0.1357 ± 2.4 | 0.3443 ± 4.2 | -21.7 ± 11 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0 ± 0 | 0 ± 0 | 0.8 ± 0.42 |
| p2_tcn | 0 ± 0 | 0 ± 0 | 0.9 ± 0.32 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0.9 ± 0.32 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.111 ± 0.0086 | 1.122 ± 0.022 | 1.175 ± 0.029 |
| p2_tcn | 1.12 ± 0.014 | 1.153 ± 0.015 | 1.22 ± 0.086 |
| p3_aware | 1.117 ± 0.011 | 1.155 ± 0.013 | 1.225 ± 0.082 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08286 ± 0.00077 | 0.0833 ± 0.00092 | 0.08457 ± 0.0011 |
| p2_tcn | 0.4323 ± 0.0048 | 0.4303 ± 0.0051 | 0.4377 ± 0.0063 |
| p3_aware | 0.462 ± 0.0063 | 0.4649 ± 0.0053 | 0.469 ± 0.0086 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.19 ± 1.1 (n=10 of 10) | -4.91 ± 0.84 (n=10 of 10) | -11.8 ± 0.074 (n=2 of 10) |
| p2_tcn | -2.94 ± 0.98 (n=10 of 10) | -6.35 ± 0.66 (n=10 of 10) | -15.2 (n=1 of 10) |
| p3_aware | -3.34 ± 0.87 (n=10 of 10) | -6.19 ± 0.6 (n=10 of 10) | -13.1 (n=1 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.591 ± 0.24 (n=10 of 10) | 0.366 ± 0.3 (n=10 of 10) | 0.278 ± 0.17 (n=2 of 10) |
| p2_tcn | 0.536 ± 0.2 (n=10 of 10) | 0.434 ± 0.28 (n=10 of 10) | -0.216 (n=1 of 10) |
| p3_aware | 0.574 ± 0.19 (n=10 of 10) | 0.414 ± 0.18 (n=10 of 10) | 0.069 (n=1 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 0.801 | 0.452 | 0.01 |
| controller | 31.5 | 7.48e-11 | 0.42 |
| interaction | 0.909 | 0.463 | 0.02 |

- best perception per controller: {'c1_gait': 'p2_tcn', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p3_aware'}
- identical perception ordering under every controller: **False**

## Condition: delay

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1334 ± 0.0023 | 0.09636 ± 0.0024 | 0.1382 ± 0.018 |
| p2_tcn | 0.06089 ± 0.002 | 0.04997 ± 0.0034 | 0.08085 ± 0.023 |
| p3_aware | 0.0584 ± 0.0027 | 0.0443 ± 0.0019 | 0.08754 ± 0.018 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.2118 ± 0.0012 | 0.2148 ± 0.0024 | 0.2005 ± 0.0081 |
| p2_tcn | 0.03439 ± 0.0016 | 0.04272 ± 0.0053 | 0.09044 ± 0.041 |
| p3_aware | 0.03662 ± 0.002 | 0.03726 ± 0.0014 | 0.1019 ± 0.048 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 3.875 ± 0.028 | 4.029 ± 0.041 | 3.539 ± 0.29 |
| p2_tcn | 1.008 ± 0.041 | 1.176 ± 0.064 | 1.724 ± 0.29 |
| p3_aware | 1.04 ± 0.041 | 1.106 ± 0.047 | 1.889 ± 0.38 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.6332 ± 0.0089 | 0.6163 ± 0.018 | 0.6698 ± 0.049 |
| p2_tcn | 0.9185 ± 0.0061 | 0.9016 ± 0.019 | 0.7942 ± 0.12 |
| p3_aware | 0.9253 ± 0.0068 | 0.9053 ± 0.0033 | 0.7882 ± 0.11 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.04047 ± 0.14 | 0.3338 ± 0.51 | -1.406 ± 1.1 |
| p2_tcn | 0.6672 ± 0.27 | 0.6782 ± 0.31 | -0.6548 ± 1.1 |
| p3_aware | 0.6706 ± 0.29 | 0.691 ± 0.3 | -1.315 ± 1.5 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.935 ± 0.75 | -5.641 ± 2.4 | 0.9249 ± 3 |
| p2_tcn | -2.454 ± 0.66 | -5.874 ± 1.7 | -4.363 ± 9.5 |
| p3_aware | -2.213 ± 0.64 | -6.268 ± 0.8 | -4.438 ± 6.3 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -5.706 ± 1.5 | -7.622 ± 2.7 | -10.27 ± 3.3 |
| p2_tcn | -5.297 ± 1.3 | -9.488 ± 2.2 | -9.617 ± 7.4 |
| p3_aware | -5.229 ± 0.97 | -9.619 ± 1.2 | -8.241 ± 7.5 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.177 ± 0.66 | -3.704 ± 2.6 | 11.88 ± 6.8 |
| p2_tcn | 0.3286 ± 1.1 | -2.345 ± 2.2 | 0.7477 ± 13 |
| p3_aware | 0.731 ± 1.4 | -2.997 ± 1.2 | -0.7313 ± 9.9 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -5.339 ± 1.3 | -2.505 ± 4.6 | 12.89 ± 11 |
| p2_tcn | -2.706 ± 1.1 | -4.635 ± 1.8 | 4.415 ± 14 |
| p3_aware | -1.99 ± 1 | -5.32 ± 1.8 | 7.878 ± 16 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.7 ± 1.6 | -7.451 ± 2.1 | -5.951 ± 5.9 |
| p2_tcn | -2.303 ± 0.97 | -6.575 ± 3 | -9.416 ± 7.9 |
| p3_aware | -2.338 ± 0.97 | -6.813 ± 0.97 | -11.56 ± 3.3 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5855 ± 0.33 | 0.9648 ± 0.45 | 1.149 ± 1 |
| p2_tcn | 1.014 ± 0.25 | 1.503 ± 0.31 | 0.7184 ± 0.56 |
| p3_aware | 0.9119 ± 0.33 | 1.497 ± 0.35 | 0.7316 ± 0.54 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.3264 ± 0.26 | 0.8176 ± 0.69 | -2.334 ± 1.5 |
| p2_tcn | 0.9153 ± 0.4 | 1.173 ± 0.57 | -0.6129 ± 2.2 |
| p3_aware | 0.9206 ± 0.4 | 1.234 ± 0.39 | -1.512 ± 2.7 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -7.267 ± 1.3 | -9.021 ± 2.3 | -6.521 ± 6.3 |
| p2_tcn | -7.195 ± 1.2 | -13.8 ± 1.8 | -14.06 ± 3.3 |
| p3_aware | -7.544 ± 1.4 | -13.39 ± 1.8 | -11.43 ± 5.8 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 6.4 ± 0.11 | 6.365 ± 0.24 | 14.35 ± 0.75 |
| p2_tcn | 6.866 ± 0.092 | 7.438 ± 0.26 | 14.34 ± 0.62 |
| p3_aware | 6.67 ± 0.12 | 7.173 ± 0.13 | 13.61 ± 0.67 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 19.1 ± 0.32 | 19.31 ± 0.77 | 34.47 ± 2.3 |
| p2_tcn | 20.19 ± 0.33 | 22.79 ± 0.84 | 36.34 ± 1.8 |
| p3_aware | 19.79 ± 0.35 | 22.08 ± 0.44 | 34.49 ± 2.2 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 8.308 ± 3.1 | 6.104 ± 15 | -18.8 ± 12 |
| p2_tcn | 4.365 ± 2.2 | -0.4201 ± 9.8 | -12.99 ± 28 |
| p3_aware | -0.9244 ± 3.5 | -1.931 ± 2.8 | -19.55 ± 14 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0 ± 0 | 0.6 ± 0.52 | 0.7 ± 0.48 |
| p2_tcn | 0 ± 0 | 0.1 ± 0.32 | 0.9 ± 0.32 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0.7 ± 0.48 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.127 ± 0.019 | 1.204 ± 0.027 | 1.067 ± 0.19 |
| p2_tcn | 1.122 ± 0.0092 | 1.17 ± 0.021 | 1.198 ± 0.05 |
| p3_aware | 1.124 ± 0.01 | 1.165 ± 0.017 | 1.192 ± 0.078 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08842 ± 0.0011 | 0.08859 ± 0.0016 | 0.08981 ± 0.0012 |
| p2_tcn | 0.4324 ± 0.0053 | 0.434 ± 0.006 | 0.4369 ± 0.0066 |
| p3_aware | 0.4625 ± 0.0068 | 0.4655 ± 0.0067 | 0.4766 ± 0.018 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.94 ± 0.75 (n=10 of 10) | -7.57 ± 1.1 (n=4 of 10) | -0.354 ± 0.86 (n=3 of 10) |
| p2_tcn | -2.45 ± 0.66 (n=10 of 10) | -6.34 ± 0.87 (n=9 of 10) | -12.6 (n=1 of 10) |
| p3_aware | -2.21 ± 0.64 (n=10 of 10) | -6.27 ± 0.8 (n=10 of 10) | -11.5 ± 1 (n=3 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.0405 ± 0.14 (n=10 of 10) | 0.403 ± 0.42 (n=4 of 10) | -0.841 ± 0.19 (n=3 of 10) |
| p2_tcn | 0.667 ± 0.27 (n=10 of 10) | 0.716 ± 0.3 (n=9 of 10) | 0.0511 (n=1 of 10) |
| p3_aware | 0.671 ± 0.29 (n=10 of 10) | 0.691 ± 0.3 (n=10 of 10) | -0.0722 ± 0.26 (n=3 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 4.69 | 0.0118 | 0.05 |
| controller | 44.7 | 8.24e-14 | 0.49 |
| interaction | 0.829 | 0.511 | 0.02 |

- best perception per controller: {'c1_gait': 'p1_ekf', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p1_ekf'}
- identical perception ordering under every controller: **False**

## Condition: harsh

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1592 ± 0.016 | 0.09794 ± 0.0056 | 0.1335 ± 0.013 |
| p2_tcn | 0.0732 ± 0.032 | 0.04882 ± 0.0058 | 0.0864 ± 0.013 |
| p3_aware | 0.06649 ± 0.0022 | 0.04498 ± 0.0028 | 0.08989 ± 0.021 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.2115 ± 0.036 | 0.2274 ± 0.02 | 0.2255 ± 0.039 |
| p2_tcn | 0.05786 ± 0.033 | 0.05169 ± 0.015 | 0.09915 ± 0.036 |
| p3_aware | 0.04859 ± 0.0022 | 0.04377 ± 0.0014 | 0.1143 ± 0.051 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 3.759 ± 0.42 | 3.965 ± 0.16 | 3.86 ± 0.2 |
| p2_tcn | 1.447 ± 0.9 | 1.273 ± 0.14 | 1.778 ± 0.24 |
| p3_aware | 1.188 ± 0.069 | 1.153 ± 0.048 | 2.18 ± 0.55 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5396 ± 0.062 | 0.567 ± 0.027 | 0.5371 ± 0.038 |
| p2_tcn | 0.8741 ± 0.13 | 0.8947 ± 0.021 | 0.7868 ± 0.11 |
| p3_aware | 0.9063 ± 0.0063 | 0.9042 ± 0.0065 | 0.7573 ± 0.13 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.3173 ± 1.6 | -0.02198 ± 1 | -0.6979 ± 1.4 |
| p2_tcn | 0.2201 ± 1.2 | 0.4325 ± 0.26 | -1.29 ± 1.7 |
| p3_aware | 0.576 ± 0.16 | 0.4965 ± 0.2 | -1.032 ± 2.1 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 4.992 ± 7.1 | -0.4296 ± 5 | 0.1302 ± 6.8 |
| p2_tcn | -1.258 ± 3.6 | -5.83 ± 1.5 | -3.905 ± 8.3 |
| p3_aware | -2.115 ± 0.68 | -6.014 ± 0.75 | -1.448 ± 9.4 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.02419 ± 6.6 | -2.589 ± 7 | -5.45 ± 8.8 |
| p2_tcn | -2.667 ± 6.7 | -8.299 ± 2.6 | -10.25 ± 6.1 |
| p3_aware | -4.485 ± 0.91 | -8.777 ± 1.2 | -4.391 ± 9.6 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 9.801 ± 9.8 | 1.676 ± 5 | 5.575 ± 6.1 |
| p2_tcn | 0.1303 ± 1.1 | -3.414 ± 0.87 | 2.243 ± 12 |
| p3_aware | 0.2003 ± 0.97 | -3.315 ± 1.2 | 1.433 ± 12 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 16.47 ± 14 | 9.315 ± 12 | 13.78 ± 12 |
| p2_tcn | -1.686 ± 3 | -5.32 ± 2.6 | 9.424 ± 17 |
| p3_aware | -2.597 ± 1.2 | -5.672 ± 1.6 | 10.9 ± 20 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.589 ± 5.8 | -6.024 ± 2 | -7.73 ± 5.9 |
| p2_tcn | -1.005 ± 4.1 | -6.123 ± 1.5 | -11.59 ± 4.7 |
| p3_aware | -1.831 ± 1.2 | -6.206 ± 1 | -8.597 ± 4.3 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.097 ± 0.78 | 0.7266 ± 0.89 | 1.266 ± 1.5 |
| p2_tcn | 1.195 ± 0.71 | 1.343 ± 0.27 | 1.199 ± 0.57 |
| p3_aware | 0.9767 ± 0.24 | 1.408 ± 0.34 | 0.1955 ± 1.3 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.269 ± 2.3 | -0.1736 ± 1.7 | -1.301 ± 2.2 |
| p2_tcn | 0.1269 ± 2.2 | 0.8735 ± 0.47 | -1.659 ± 3.2 |
| p3_aware | 0.7629 ± 0.24 | 0.9636 ± 0.29 | -1.303 ± 3.4 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -5.293 ± 2.4 | -5.784 ± 5.2 | -7.698 ± 7.4 |
| p2_tcn | -6.536 ± 1.5 | -11.53 ± 2.2 | -12.62 ± 3.3 |
| p3_aware | -7.214 ± 1.1 | -11.81 ± 1.4 | -11.48 ± 6.8 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 10.82 ± 0.94 | 8.532 ± 0.8 | 14.7 ± 0.62 |
| p2_tcn | 6.84 ± 0.43 | 6.801 ± 0.22 | 14.48 ± 0.65 |
| p3_aware | 6.485 ± 0.094 | 6.68 ± 0.12 | 14.15 ± 0.88 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 28.07 ± 1.7 | 23.68 ± 2.5 | 35.35 ± 2.4 |
| p2_tcn | 20 ± 0.77 | 20.83 ± 0.86 | 36.17 ± 1.5 |
| p3_aware | 19.29 ± 0.25 | 20.57 ± 0.32 | 35.39 ± 2.3 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 5.479 ± 19 | -7.111 ± 13 | -0.561 ± 23 |
| p2_tcn | 5.137 ± 2.7 | 1.971 ± 4 | -20.94 ± 18 |
| p3_aware | 1.891 ± 2.2 | -0.4355 ± 4.8 | 4.255 ± 21 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 1 ± 0 |
| p2_tcn | 0.1 ± 0.32 | 0.1 ± 0.32 | 0.8 ± 0.42 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0.8 ± 0.42 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.2 ± 0.05 | 1.203 ± 0.025 | 1.185 ± 0.08 |
| p2_tcn | 1.143 ± 0.091 | 1.165 ± 0.026 | 1.187 ± 0.055 |
| p3_aware | 1.112 ± 0.014 | 1.156 ± 0.013 | 1.205 ± 0.065 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08338 ± 0.0026 | 0.08336 ± 0.0024 | 0.08513 ± 0.0035 |
| p2_tcn | 0.4325 ± 0.0063 | 0.432 ± 0.0054 | 0.439 ± 0.0073 |
| p3_aware | 0.465 ± 0.0084 | 0.4647 ± 0.0067 | 0.4747 ± 0.01 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) |
| p2_tcn | -2.38 ± 0.68 (n=9 of 10) | -6.28 ± 0.58 (n=9 of 10) | -11.9 ± 0.44 (n=2 of 10) |
| p3_aware | -2.11 ± 0.68 (n=10 of 10) | -6.01 ± 0.75 (n=10 of 10) | -11.7 ± 0.81 (n=2 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) |
| p2_tcn | 0.591 ± 0.17 (n=9 of 10) | 0.486 ± 0.2 (n=9 of 10) | 0.253 ± 0.16 (n=2 of 10) |
| p3_aware | 0.576 ± 0.16 (n=10 of 10) | 0.497 ± 0.2 (n=10 of 10) | 0.358 ± 0.11 (n=2 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 0.627 | 0.537 | 0.01 |
| controller | 9.81 | 0.000154 | 0.19 |
| interaction | 0.86 | 0.492 | 0.03 |

- best perception per controller: {'c1_gait': 'p1_ekf', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p2_tcn'}
- identical perception ordering under every controller: **False**

## How to read the mechanism metrics

- *effort* = mean over steps of the summed squared muscle activations (a proxy, not a metabolic model); `plantarflexor` = gastrocnemius + soleus, both legs; `_r` / `_l` = one leg.
- `_rel_pct` = change versus the same condition and seed with the exo off (`c0_zero`); negative = less muscle work.
- `pf_muscle_torque_rel_pct`: plantarflexion torque the muscles deliver at the ankle (total actuator torque at the joint minus the exo), versus exo off.
- `exo_torque_mean_nm`: mean absolute exo torque. `pf_torque_exo_share_pct`: exo / (exo + muscles) plantarflexion torque.
- `ankle_rom_asym_pct`: right-left difference of the ankle range of motion in percent of its mean.
- `figures/gait_cycle_profiles.png`: ankle angle, exo torque, muscle torque at the ankle and soleus activation over the gait cycle (oracle perception).

## Figures

- `figures/heatmap_ctrl_dev_rmse.png`
- `figures/interaction_ctrl_dev_rmse.png`
- `figures/heatmap_angle_rmse.png`
- `figures/interaction_angle_rmse.png`
- `figures/heatmap_human_effort_rel_pct.png`
- `figures/interaction_human_effort_rel_pct.png`
- `figures/heatmap_plantarflexor_effort_rel_pct.png`
- `figures/interaction_plantarflexor_effort_rel_pct.png`
- `figures/heatmap_pf_muscle_torque_rel_pct.png`
- `figures/interaction_pf_muscle_torque_rel_pct.png`
- `figures/heatmap_pf_torque_exo_share_pct.png`
- `figures/interaction_pf_torque_exo_share_pct.png`
- `figures/bars_ctrl_dev_rmse.png`
- `figures/bars_angle_rmse.png`
- `figures/bars_human_effort_rel_pct.png`
- `figures/bars_plantarflexor_effort_rel_pct.png`
- `figures/bars_pf_muscle_torque_rel_pct.png`
- `figures/bars_pf_torque_exo_share_pct.png`
- `figures/p3_gates.png`
- `figures/gait_cycle_profiles.png`

## Tables (CSV)

- `tables/cell_statistics.csv`
- `tables/pairwise_perception_tests.csv`
- `tables/rq2_p3_vs_baselines.csv`
- `tables/anova_perception_x_controller.csv`
- `tables/matrix_ctrl_dev_rmse_nominal.csv`
- `tables/matrix_angle_rmse_nominal.csv`
- `tables/matrix_velocity_rmse_nominal.csv`
- `tables/matrix_stance_acc_nominal.csv`
- `tables/matrix_human_effort_rel_pct_nominal.csv`
- `tables/matrix_plantarflexor_effort_rel_pct_nominal.csv`
- `tables/matrix_plantarflexor_effort_r_rel_pct_nominal.csv`
- `tables/matrix_plantarflexor_effort_l_rel_pct_nominal.csv`
- `tables/matrix_effort_soleus_rel_pct_nominal.csv`
- `tables/matrix_effort_gastroc_rel_pct_nominal.csv`
- `tables/matrix_effort_tibant_rel_pct_nominal.csv`
- `tables/matrix_effort_other_rel_pct_nominal.csv`
- `tables/matrix_pf_muscle_torque_rel_pct_nominal.csv`
- `tables/matrix_exo_torque_mean_nm_nominal.csv`
- `tables/matrix_pf_torque_exo_share_pct_nominal.csv`
- `tables/matrix_ankle_rom_asym_pct_nominal.csv`
- `tables/matrix_fell_rate_nominal.csv`
- `tables/matrix_mean_speed_nominal.csv`
- `tables/matrix_perception_ms_nominal.csv`
- `tables/matrix_ctrl_dev_rmse_noisy.csv`
- `tables/matrix_angle_rmse_noisy.csv`
- `tables/matrix_velocity_rmse_noisy.csv`
- `tables/matrix_stance_acc_noisy.csv`
- `tables/matrix_human_effort_rel_pct_noisy.csv`
- `tables/matrix_plantarflexor_effort_rel_pct_noisy.csv`
- `tables/matrix_plantarflexor_effort_r_rel_pct_noisy.csv`
- `tables/matrix_plantarflexor_effort_l_rel_pct_noisy.csv`
- `tables/matrix_effort_soleus_rel_pct_noisy.csv`
- `tables/matrix_effort_gastroc_rel_pct_noisy.csv`
- `tables/matrix_effort_tibant_rel_pct_noisy.csv`
- `tables/matrix_effort_other_rel_pct_noisy.csv`
- `tables/matrix_pf_muscle_torque_rel_pct_noisy.csv`
- `tables/matrix_exo_torque_mean_nm_noisy.csv`
- `tables/matrix_pf_torque_exo_share_pct_noisy.csv`
- `tables/matrix_ankle_rom_asym_pct_noisy.csv`
- `tables/matrix_fell_rate_noisy.csv`
- `tables/matrix_mean_speed_noisy.csv`
- `tables/matrix_perception_ms_noisy.csv`
- `tables/matrix_ctrl_dev_rmse_dropout.csv`
- `tables/matrix_angle_rmse_dropout.csv`
- `tables/matrix_velocity_rmse_dropout.csv`
- `tables/matrix_stance_acc_dropout.csv`
- `tables/matrix_human_effort_rel_pct_dropout.csv`
- `tables/matrix_plantarflexor_effort_rel_pct_dropout.csv`
- `tables/matrix_plantarflexor_effort_r_rel_pct_dropout.csv`
- `tables/matrix_plantarflexor_effort_l_rel_pct_dropout.csv`
- `tables/matrix_effort_soleus_rel_pct_dropout.csv`
- `tables/matrix_effort_gastroc_rel_pct_dropout.csv`
- `tables/matrix_effort_tibant_rel_pct_dropout.csv`
- `tables/matrix_effort_other_rel_pct_dropout.csv`
- `tables/matrix_pf_muscle_torque_rel_pct_dropout.csv`
- `tables/matrix_exo_torque_mean_nm_dropout.csv`
- `tables/matrix_pf_torque_exo_share_pct_dropout.csv`
- `tables/matrix_ankle_rom_asym_pct_dropout.csv`
- `tables/matrix_fell_rate_dropout.csv`
- `tables/matrix_mean_speed_dropout.csv`
- `tables/matrix_perception_ms_dropout.csv`
- `tables/matrix_ctrl_dev_rmse_delay.csv`
- `tables/matrix_angle_rmse_delay.csv`
- `tables/matrix_velocity_rmse_delay.csv`
- `tables/matrix_stance_acc_delay.csv`
- `tables/matrix_human_effort_rel_pct_delay.csv`
- `tables/matrix_plantarflexor_effort_rel_pct_delay.csv`
- `tables/matrix_plantarflexor_effort_r_rel_pct_delay.csv`
- `tables/matrix_plantarflexor_effort_l_rel_pct_delay.csv`
- `tables/matrix_effort_soleus_rel_pct_delay.csv`
- `tables/matrix_effort_gastroc_rel_pct_delay.csv`
- `tables/matrix_effort_tibant_rel_pct_delay.csv`
- `tables/matrix_effort_other_rel_pct_delay.csv`
- `tables/matrix_pf_muscle_torque_rel_pct_delay.csv`
- `tables/matrix_exo_torque_mean_nm_delay.csv`
- `tables/matrix_pf_torque_exo_share_pct_delay.csv`
- `tables/matrix_ankle_rom_asym_pct_delay.csv`
- `tables/matrix_fell_rate_delay.csv`
- `tables/matrix_mean_speed_delay.csv`
- `tables/matrix_perception_ms_delay.csv`
- `tables/matrix_ctrl_dev_rmse_harsh.csv`
- `tables/matrix_angle_rmse_harsh.csv`
- `tables/matrix_velocity_rmse_harsh.csv`
- `tables/matrix_stance_acc_harsh.csv`
- `tables/matrix_human_effort_rel_pct_harsh.csv`
- `tables/matrix_plantarflexor_effort_rel_pct_harsh.csv`
- `tables/matrix_plantarflexor_effort_r_rel_pct_harsh.csv`
- `tables/matrix_plantarflexor_effort_l_rel_pct_harsh.csv`
- `tables/matrix_effort_soleus_rel_pct_harsh.csv`
- `tables/matrix_effort_gastroc_rel_pct_harsh.csv`
- `tables/matrix_effort_tibant_rel_pct_harsh.csv`
- `tables/matrix_effort_other_rel_pct_harsh.csv`
- `tables/matrix_pf_muscle_torque_rel_pct_harsh.csv`
- `tables/matrix_exo_torque_mean_nm_harsh.csv`
- `tables/matrix_pf_torque_exo_share_pct_harsh.csv`
- `tables/matrix_ankle_rom_asym_pct_harsh.csv`
- `tables/matrix_fell_rate_harsh.csv`
- `tables/matrix_mean_speed_harsh.csv`
- `tables/matrix_perception_ms_harsh.csv`
- `tables/gait_cycle_profiles.csv`

## Notes

- ANOVA treats seeds as replicates of a balanced two-way design; with few seeds read p-values as indicative.
- A significant *interaction* term (and different best perception per controller) is evidence for research question 1.
- Judge the interaction by its effect size (eta²) and by the rank agreement, not by p alone: when the error variance is
  tiny (deterministic replay, many seeds) even a negligible interaction gets p << 0.05.
- `oracle` and `c0_zero` are references and are excluded from the tests.