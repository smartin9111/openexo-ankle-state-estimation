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
| p1_ekf | 0.02768 ± 0.0012 | 0.02957 ± 0.0012 | 0.02803 ± 0.0099 |
| p2_tcn | 0.02965 ± 0.0017 | 0.02687 ± 0.0024 | 0.05679 ± 0.014 |
| p3_aware | 0.0281 ± 0.0028 | 0.02998 ± 0.0018 | 0.05174 ± 0.012 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.02926 ± 0.00045 | 0.02871 ± 0.00062 | 0.02927 ± 0.0021 |
| p2_tcn | 0.0289 ± 0.0006 | 0.03035 ± 0.0011 | 0.0412 ± 0.017 |
| p3_aware | 0.02877 ± 0.00061 | 0.03152 ± 0.0012 | 0.04654 ± 0.0096 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.716 ± 0.042 | 1.724 ± 0.045 | 1.768 ± 0.29 |
| p2_tcn | 0.973 ± 0.037 | 1.023 ± 0.052 | 1.356 ± 0.25 |
| p3_aware | 0.9863 ± 0.033 | 1.008 ± 0.04 | 1.434 ± 0.19 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 1 ± 0 |
| p2_tcn | 0.9844 ± 0.0031 | 0.9822 ± 0.0037 | 0.9672 ± 0.027 |
| p3_aware | 0.9876 ± 0.0034 | 0.9746 ± 0.0042 | 0.951 ± 0.038 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5632 ± 0.15 | 0.4136 ± 0.23 | -0.2282 ± 1.4 |
| p2_tcn | 0.5667 ± 0.15 | 0.4508 ± 0.36 | 0.07309 ± 0.44 |
| p3_aware | 0.5625 ± 0.2 | 0.4956 ± 0.15 | -0.6967 ± 1.3 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.113 ± 0.75 | -5.281 ± 0.64 | -7.367 ± 7 |
| p2_tcn | -2.821 ± 0.89 | -6.381 ± 0.81 | -9.986 ± 6.7 |
| p3_aware | -3.485 ± 1 | -6.155 ± 0.91 | -11.95 ± 3.9 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -3.56 ± 1.4 | -7.327 ± 1.2 | -7.611 ± 9.8 |
| p2_tcn | -4.906 ± 1.4 | -9.036 ± 1.5 | -11.93 ± 7 |
| p3_aware | -5.388 ± 1.6 | -9.013 ± 1.5 | -13.87 ± 5.2 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.6966 ± 0.65 | -3.276 ± 1.2 | -7.116 ± 4.9 |
| p2_tcn | -0.7823 ± 1.1 | -3.775 ± 1.5 | -8.086 ± 6.6 |
| p3_aware | -1.621 ± 1.2 | -3.358 ± 1.2 | -10.06 ± 3.1 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.561 ± 1.2 | -5.299 ± 1.2 | -2.634 ± 6.7 |
| p2_tcn | -3.442 ± 0.69 | -6.113 ± 1.8 | -5.781 ± 9.1 |
| p3_aware | -4.163 ± 1.1 | -5.826 ± 1.4 | -3.315 ± 7 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.849 ± 1 | -5.264 ± 1.3 | -10.08 ± 7.7 |
| p2_tcn | -2.456 ± 1.5 | -6.528 ± 1.7 | -12.41 ± 5.5 |
| p3_aware | -3.089 ± 1.4 | -6.338 ± 1.3 | -16.93 ± 2.4 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.959 ± 0.31 | 1.354 ± 0.32 | 0.8646 ± 0.38 |
| p2_tcn | 1.21 ± 0.31 | 1.455 ± 0.32 | 1.37 ± 0.89 |
| p3_aware | 1.237 ± 0.4 | 1.404 ± 0.3 | 0.8857 ± 0.48 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.7501 ± 0.25 | 0.7842 ± 0.34 | 0.2639 ± 2.6 |
| p2_tcn | 0.7654 ± 0.2 | 0.9282 ± 0.52 | 0.8277 ± 1.5 |
| p3_aware | 0.825 ± 0.31 | 0.9787 ± 0.26 | 0.1105 ± 2.3 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -6.784 ± 1.5 | -10.78 ± 1.6 | -11.45 ± 1.6 |
| p2_tcn | -8.118 ± 0.96 | -13.08 ± 1.7 | -17.52 ± 3.7 |
| p3_aware | -8.752 ± 1.9 | -12.68 ± 1.5 | -12.85 ± 6.3 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 6.548 ± 0.1 | 6.638 ± 0.2 | 13.26 ± 0.4 |
| p2_tcn | 6.691 ± 0.1 | 7.195 ± 0.14 | 9.1 ± 0.16 |
| p3_aware | 6.794 ± 0.1 | 6.961 ± 0.13 | 8.995 ± 0.48 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 19.37 ± 0.31 | 20.28 ± 0.53 | 33.87 ± 0.33 |
| p2_tcn | 19.94 ± 0.27 | 22.07 ± 0.44 | 27.41 ± 0.7 |
| p3_aware | 20.3 ± 0.43 | 21.43 ± 0.38 | 26.17 ± 2.3 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.498 ± 2 | 2.411 ± 3.7 | -18.36 ± 7 |
| p2_tcn | 2.083 ± 2 | 0.216 ± 2.6 | -10.16 ± 5.2 |
| p3_aware | 2.006 ± 2.6 | -0.3353 ± 2.9 | -15.52 ± 7.4 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0 ± 0 | 0 ± 0 | 0.3 ± 0.48 |
| p2_tcn | 0 ± 0 | 0 ± 0 | 0.1 ± 0.32 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0.3 ± 0.48 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.109 ± 0.0087 | 1.13 ± 0.019 | 1.149 ± 0.072 |
| p2_tcn | 1.113 ± 0.0055 | 1.156 ± 0.025 | 1.209 ± 0.045 |
| p3_aware | 1.118 ± 0.01 | 1.155 ± 0.012 | 1.218 ± 0.043 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08423 ± 0.00053 | 0.08443 ± 0.00058 | 0.08582 ± 0.00078 |
| p2_tcn | 0.4168 ± 0.0037 | 0.4169 ± 0.0033 | 0.4211 ± 0.0034 |
| p3_aware | 0.4469 ± 0.0027 | 0.4477 ± 0.0031 | 0.4532 ± 0.0035 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.11 ± 0.75 (n=10 of 10) | -5.28 ± 0.64 (n=10 of 10) | -10.4 ± 0.74 (n=7 of 10) |
| p2_tcn | -2.82 ± 0.89 (n=10 of 10) | -6.38 ± 0.81 (n=10 of 10) | -12.1 ± 0.68 (n=9 of 10) |
| p3_aware | -3.48 ± 1 (n=10 of 10) | -6.15 ± 0.91 (n=10 of 10) | -13.7 ± 0.75 (n=7 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.563 ± 0.15 (n=10 of 10) | 0.414 ± 0.23 (n=10 of 10) | 0.171 ± 0.21 (n=7 of 10) |
| p2_tcn | 0.567 ± 0.15 (n=10 of 10) | 0.451 ± 0.36 (n=10 of 10) | 0.204 ± 0.17 (n=9 of 10) |
| p3_aware | 0.563 ± 0.2 (n=10 of 10) | 0.496 ± 0.15 (n=10 of 10) | -0.208 ± 0.21 (n=7 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 0.987 | 0.377 | 0.02 |
| controller | 14.2 | 5.24e-06 | 0.24 |
| interaction | 1.2 | 0.318 | 0.04 |

- best perception per controller: {'c1_gait': 'p3_aware', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p3_aware'}
- identical perception ordering under every controller: **False**

## Condition: noisy

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1266 ± 0.025 | 0.08265 ± 0.0065 | 0.07389 ± 0.026 |
| p2_tcn | 0.05083 ± 0.018 | 0.04625 ± 0.0032 | 0.06863 ± 0.0046 |
| p3_aware | 0.06728 ± 0.022 | 0.04334 ± 0.002 | 0.06096 ± 0.019 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.07244 ± 0.0062 | 0.07188 ± 0.0037 | 0.07042 ± 0.0074 |
| p2_tcn | 0.0408 ± 0.0039 | 0.04207 ± 0.0018 | 0.05187 ± 0.011 |
| p3_aware | 0.05283 ± 0.025 | 0.03969 ± 0.0014 | 0.05515 ± 0.017 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 2.718 ± 0.24 | 2.663 ± 0.14 | 2.755 ± 0.21 |
| p2_tcn | 1.113 ± 0.11 | 1.172 ± 0.057 | 1.508 ± 0.095 |
| p3_aware | 1.697 ± 1.1 | 1.171 ± 0.067 | 1.551 ± 0.34 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.7246 ± 0.1 | 0.6922 ± 0.034 | 0.7412 ± 0.092 |
| p2_tcn | 0.9329 ± 0.024 | 0.9184 ± 0.0089 | 0.8963 ± 0.031 |
| p3_aware | 0.8659 ± 0.13 | 0.9243 ± 0.0082 | 0.8909 ± 0.091 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.7889 ± 1.5 | -0.2486 ± 0.84 | -1.138 ± 2.5 |
| p2_tcn | -0.024 ± 1.6 | 0.2592 ± 0.19 | 0.1782 ± 0.16 |
| p3_aware | -0.09386 ± 1.4 | 0.3726 ± 0.21 | -0.097 ± 0.36 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 4.971 ± 6.2 | -2.098 ± 3.3 | -3.874 ± 4.2 |
| p2_tcn | -1.637 ± 5.7 | -5.826 ± 0.86 | -9.997 ± 3.1 |
| p3_aware | -0.4606 ± 7.5 | -5.756 ± 0.77 | -9.876 ± 6.9 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.618 ± 7.9 | -3.91 ± 5.9 | -4.357 ± 3.9 |
| p2_tcn | -1.897 ± 10 | -7.527 ± 1.6 | -13.46 ± 1.5 |
| p3_aware | -2.18 ± 11 | -8.062 ± 1.7 | -11.93 ± 9.2 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 8.224 ± 7.9 | -0.3136 ± 4.1 | -3.399 ± 4.9 |
| p2_tcn | -1.368 ± 1.6 | -4.159 ± 1 | -6.635 ± 6.1 |
| p3_aware | 1.235 ± 6.1 | -3.502 ± 1.4 | -7.858 ± 4.9 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 15.27 ± 9.7 | 7.393 ± 9 | 3.094 ± 13 |
| p2_tcn | -0.4227 ± 9.2 | -6.749 ± 1 | -3.758 ± 7 |
| p3_aware | 1.547 ± 12 | -5.902 ± 1.2 | -2.373 ± 9.7 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.9607 ± 6.5 | -7.58 ± 3 | -7.922 ± 3.4 |
| p2_tcn | -2.346 ± 3.8 | -5.289 ± 1.3 | -13.59 ± 2 |
| p3_aware | -1.628 ± 5.2 | -5.668 ± 1.1 | -14.2 ± 5.3 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.322 ± 1 | 1.407 ± 0.54 | 0.742 ± 0.39 |
| p2_tcn | 0.9436 ± 0.42 | 1.383 ± 0.4 | 1.133 ± 0.49 |
| p3_aware | 1.188 ± 0.48 | 1.361 ± 0.31 | 0.9035 ± 0.4 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.973 ± 1.7 | -0.4844 ± 1.3 | -1.333 ± 3.9 |
| p2_tcn | -0.09907 ± 2.9 | 0.6242 ± 0.34 | 1.033 ± 0.56 |
| p3_aware | -0.388 ± 2.7 | 0.7778 ± 0.32 | 0.7053 ± 1.3 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -7.441 ± 6.5 | -8.14 ± 2.7 | -7.595 ± 1.7 |
| p2_tcn | -6.814 ± 3.4 | -11.45 ± 1.6 | -15.37 ± 2.6 |
| p3_aware | -5.95 ± 4.2 | -11.49 ± 1.4 | -12.56 ± 4.2 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 12.12 ± 2 | 9.06 ± 0.53 | 11.82 ± 0.59 |
| p2_tcn | 6.516 ± 0.53 | 6.861 ± 0.21 | 8.742 ± 0.11 |
| p3_aware | 6.58 ± 0.28 | 6.667 ± 0.21 | 8.894 ± 0.64 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 30.9 ± 4.5 | 25.22 ± 1.3 | 30.42 ± 1.3 |
| p2_tcn | 19.27 ± 0.66 | 20.95 ± 0.59 | 26.11 ± 0.56 |
| p3_aware | 19.34 ± 1.3 | 20.49 ± 0.67 | 25.84 ± 2.3 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 13.18 ± 61 | -2.747 ± 14 | -7.734 ± 8.2 |
| p2_tcn | -1.19 ± 3.3 | 3.833 ± 1.7 | -8.831 ± 9.7 |
| p3_aware | -1.561 ± 16 | 2.511 ± 2.9 | -6.541 ± 18 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 0.9 ± 0.32 |
| p2_tcn | 0.1 ± 0.32 | 0 ± 0 | 0.3 ± 0.48 |
| p3_aware | 0.4 ± 0.52 | 0 ± 0 | 0.3 ± 0.48 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.191 ± 0.069 | 1.183 ± 0.026 | 1.141 ± 0.098 |
| p2_tcn | 1.154 ± 0.096 | 1.132 ± 0.013 | 1.197 ± 0.019 |
| p3_aware | 1.163 ± 0.091 | 1.145 ± 0.011 | 1.219 ± 0.055 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.0829 ± 0.00041 | 0.08372 ± 0.00035 | 0.08529 ± 0.00021 |
| p2_tcn | 0.4127 ± 0.0025 | 0.4119 ± 0.0015 | 0.4153 ± 0.001 |
| p3_aware | 0.4439 ± 0.0042 | 0.443 ± 0.0017 | 0.4473 ± 0.0016 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | -8.92 (n=1 of 10) |
| p2_tcn | -3.42 ± 0.91 (n=9 of 10) | -5.83 ± 0.86 (n=10 of 10) | -11.1 ± 1.1 (n=7 of 10) |
| p3_aware | -3.29 ± 0.68 (n=6 of 10) | -5.76 ± 0.77 (n=10 of 10) | -12.7 ± 0.82 (n=7 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | -0.162 (n=1 of 10) |
| p2_tcn | 0.478 ± 0.22 (n=9 of 10) | 0.259 ± 0.19 (n=10 of 10) | 0.242 ± 0.15 (n=7 of 10) |
| p3_aware | 0.463 ± 0.14 (n=6 of 10) | 0.373 ± 0.21 (n=10 of 10) | -0.00488 ± 0.21 (n=7 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 4.39 | 0.0155 | 0.09 |
| controller | 1.34 | 0.267 | 0.03 |
| interaction | 0.277 | 0.892 | 0.01 |

- best perception per controller: {'c1_gait': 'p1_ekf', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p1_ekf'}
- identical perception ordering under every controller: **False**

## Condition: dropout

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.03071 ± 0.0015 | 0.04108 ± 0.0064 | 0.04535 ± 0.016 |
| p2_tcn | 0.03153 ± 0.0021 | 0.02956 ± 0.0017 | 0.05314 ± 0.005 |
| p3_aware | 0.02989 ± 0.0018 | 0.03218 ± 0.0028 | 0.05628 ± 0.0082 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1215 ± 0.024 | 0.1135 ± 0.024 | 0.1026 ± 0.027 |
| p2_tcn | 0.03666 ± 0.003 | 0.03751 ± 0.0029 | 0.04627 ± 0.013 |
| p3_aware | 0.04009 ± 0.0032 | 0.03757 ± 0.0024 | 0.05887 ± 0.01 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 2.115 ± 0.12 | 2.062 ± 0.11 | 2.045 ± 0.082 |
| p2_tcn | 1.058 ± 0.052 | 1.084 ± 0.052 | 1.338 ± 0.086 |
| p3_aware | 1.1 ± 0.047 | 1.098 ± 0.052 | 1.557 ± 0.18 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 1 ± 0 |
| p2_tcn | 0.9828 ± 0.0023 | 0.9775 ± 0.0032 | 0.9752 ± 0.0093 |
| p3_aware | 0.9859 ± 0.0019 | 0.9741 ± 0.0052 | 0.9392 ± 0.046 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5915 ± 0.24 | 0.3658 ± 0.3 | -0.1806 ± 1.3 |
| p2_tcn | 0.5362 ± 0.2 | 0.4336 ± 0.28 | -0.3174 ± 1.6 |
| p3_aware | 0.5744 ± 0.19 | 0.4142 ± 0.18 | -0.4766 ± 1.3 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.189 ± 1.1 | -4.912 ± 0.84 | -7.515 ± 6.9 |
| p2_tcn | -2.94 ± 0.98 | -6.354 ± 0.66 | -10.32 ± 3.9 |
| p3_aware | -3.341 ± 0.87 | -6.185 ± 0.6 | -10.06 ± 4 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -3.875 ± 1.8 | -6.832 ± 1.3 | -7.422 ± 9.9 |
| p2_tcn | -5.195 ± 1.6 | -8.808 ± 1.2 | -12.61 ± 4 |
| p3_aware | -5.192 ± 1.8 | -8.916 ± 1.3 | -13.58 ± 2.8 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.5403 ± 1.2 | -3.039 ± 1.4 | -7.584 ± 4.2 |
| p2_tcn | -0.7347 ± 1.2 | -3.956 ± 1.2 | -8.074 ± 3.8 |
| p3_aware | -1.532 ± 1 | -3.517 ± 1.1 | -6.649 ± 5.8 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.475 ± 1.3 | -5.097 ± 1.7 | -3.175 ± 4.8 |
| p2_tcn | -3.106 ± 0.79 | -6.292 ± 1.3 | -5.552 ± 9.1 |
| p3_aware | -3.987 ± 1 | -6.106 ± 0.9 | -2.243 ± 5.4 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.021 ± 1.2 | -4.805 ± 0.85 | -10 ± 8.1 |
| p2_tcn | -2.838 ± 1.6 | -6.388 ± 0.75 | -13.08 ± 1.3 |
| p3_aware | -2.964 ± 1.3 | -6.226 ± 1 | -14.56 ± 3.4 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.9879 ± 0.28 | 1.454 ± 0.38 | 0.8131 ± 0.35 |
| p2_tcn | 1.045 ± 0.3 | 1.432 ± 0.28 | 1.332 ± 0.64 |
| p3_aware | 1.221 ± 0.36 | 1.369 ± 0.3 | 1.013 ± 0.32 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.7898 ± 0.34 | 0.6525 ± 0.42 | 0.3591 ± 2.6 |
| p2_tcn | 0.78 ± 0.3 | 0.9078 ± 0.37 | 0.3368 ± 2.8 |
| p3_aware | 0.8297 ± 0.32 | 0.8792 ± 0.26 | 0.1725 ± 2.1 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -7.039 ± 1.7 | -10.22 ± 1.6 | -11.61 ± 1.5 |
| p2_tcn | -7.885 ± 1.8 | -12.32 ± 1.4 | -17.16 ± 3 |
| p3_aware | -8.91 ± 1.6 | -12.54 ± 1.2 | -13.1 ± 3.1 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 6.498 ± 0.1 | 6.289 ± 0.34 | 13.38 ± 0.55 |
| p2_tcn | 6.596 ± 0.082 | 6.989 ± 0.13 | 8.874 ± 0.3 |
| p3_aware | 6.777 ± 0.087 | 6.887 ± 0.2 | 8.801 ± 0.67 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 19.3 ± 0.33 | 19.33 ± 1 | 34.1 ± 0.7 |
| p2_tcn | 19.67 ± 0.28 | 21.42 ± 0.43 | 26.83 ± 1.3 |
| p3_aware | 20.28 ± 0.24 | 21.22 ± 0.56 | 25.74 ± 2.1 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.276 ± 2.5 | -0.386 ± 5.8 | -11 ± 13 |
| p2_tcn | 1.219 ± 2.5 | 0.6119 ± 2.8 | -5.945 ± 4.4 |
| p3_aware | 0.1357 ± 2.4 | 0.3443 ± 4.2 | -13.54 ± 11 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0 ± 0 | 0 ± 0 | 0.2 ± 0.42 |
| p2_tcn | 0 ± 0 | 0 ± 0 | 0.2 ± 0.42 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0.5 ± 0.53 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.111 ± 0.0086 | 1.122 ± 0.022 | 1.144 ± 0.065 |
| p2_tcn | 1.12 ± 0.014 | 1.153 ± 0.015 | 1.207 ± 0.046 |
| p3_aware | 1.117 ± 0.011 | 1.155 ± 0.013 | 1.214 ± 0.036 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.07895 ± 0.00057 | 0.07912 ± 0.00067 | 0.08041 ± 0.00073 |
| p2_tcn | 0.4115 ± 0.0013 | 0.4119 ± 0.001 | 0.4159 ± 0.0018 |
| p3_aware | 0.4418 ± 0.0017 | 0.4432 ± 0.0015 | 0.4473 ± 0.0025 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -2.19 ± 1.1 (n=10 of 10) | -4.91 ± 0.84 (n=10 of 10) | -10.1 ± 1.1 (n=8 of 10) |
| p2_tcn | -2.94 ± 0.98 (n=10 of 10) | -6.35 ± 0.66 (n=10 of 10) | -11.7 ± 0.66 (n=8 of 10) |
| p3_aware | -3.34 ± 0.87 (n=10 of 10) | -6.19 ± 0.6 (n=10 of 10) | -13 ± 1.2 (n=5 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.591 ± 0.24 (n=10 of 10) | 0.366 ± 0.3 (n=10 of 10) | 0.237 ± 0.27 (n=8 of 10) |
| p2_tcn | 0.536 ± 0.2 (n=10 of 10) | 0.434 ± 0.28 (n=10 of 10) | 0.147 ± 0.26 (n=8 of 10) |
| p3_aware | 0.574 ± 0.19 (n=10 of 10) | 0.414 ± 0.18 (n=10 of 10) | 0.0985 ± 0.3 (n=5 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 0.0818 | 0.922 | 0.00 |
| controller | 9.48 | 0.0002 | 0.19 |
| interaction | 0.127 | 0.972 | 0.01 |

- best perception per controller: {'c1_gait': 'p2_tcn', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p3_aware'}
- identical perception ordering under every controller: **False**

## Condition: delay

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1334 ± 0.0023 | 0.09636 ± 0.0024 | 0.1193 ± 0.04 |
| p2_tcn | 0.06089 ± 0.002 | 0.04997 ± 0.0034 | 0.07531 ± 0.03 |
| p3_aware | 0.0584 ± 0.0027 | 0.0443 ± 0.0019 | 0.05313 ± 0.0043 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.2118 ± 0.0012 | 0.2148 ± 0.0024 | 0.182 ± 0.033 |
| p2_tcn | 0.03439 ± 0.0016 | 0.04272 ± 0.0053 | 0.05329 ± 0.032 |
| p3_aware | 0.03662 ± 0.002 | 0.03726 ± 0.0014 | 0.04904 ± 0.0089 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 3.875 ± 0.028 | 4.029 ± 0.041 | 3.173 ± 0.92 |
| p2_tcn | 1.008 ± 0.041 | 1.176 ± 0.064 | 1.436 ± 0.32 |
| p3_aware | 1.04 ± 0.041 | 1.106 ± 0.047 | 1.349 ± 0.081 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.6332 ± 0.0089 | 0.6163 ± 0.018 | 0.6239 ± 0.052 |
| p2_tcn | 0.9185 ± 0.0061 | 0.9016 ± 0.019 | 0.8445 ± 0.12 |
| p3_aware | 0.9253 ± 0.0068 | 0.9053 ± 0.0033 | 0.9107 ± 0.014 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.04047 ± 0.14 | 0.3338 ± 0.51 | -1.753 ± 3.7 |
| p2_tcn | 0.6672 ± 0.27 | 0.6782 ± 0.31 | -0.4071 ± 1.4 |
| p3_aware | 0.6706 ± 0.29 | 0.691 ± 0.3 | -0.3233 ± 0.24 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.935 ± 0.75 | -5.641 ± 2.4 | -2.811 ± 5.4 |
| p2_tcn | -2.454 ± 0.66 | -5.874 ± 1.7 | -7.756 ± 8.7 |
| p3_aware | -2.213 ± 0.64 | -6.268 ± 0.8 | -12.5 ± 1.5 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -5.706 ± 1.5 | -7.622 ± 2.7 | -11.61 ± 9.3 |
| p2_tcn | -5.297 ± 1.3 | -9.488 ± 2.2 | -11.07 ± 5.2 |
| p3_aware | -5.229 ± 0.97 | -9.619 ± 1.2 | -15.39 ± 1.7 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.177 ± 0.66 | -3.704 ± 2.6 | 5.773 ± 9.3 |
| p2_tcn | 0.3286 ± 1.1 | -2.345 ± 2.2 | -4.542 ± 13 |
| p3_aware | 0.731 ± 1.4 | -2.997 ± 1.2 | -9.671 ± 1.4 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -5.339 ± 1.3 | -2.505 ± 4.6 | 9.31 ± 9.7 |
| p2_tcn | -2.706 ± 1.1 | -4.635 ± 1.8 | -4.778 ± 10 |
| p3_aware | -1.99 ± 1 | -5.32 ± 1.8 | -4.784 ± 2.7 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.7 ± 1.6 | -7.451 ± 2.1 | -9.813 ± 9.1 |
| p2_tcn | -2.303 ± 0.97 | -6.575 ± 3 | -9.487 ± 8.7 |
| p3_aware | -2.338 ± 0.97 | -6.813 ± 0.97 | -16.94 ± 1.4 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5855 ± 0.33 | 0.9648 ± 0.45 | 1.215 ± 0.98 |
| p2_tcn | 1.014 ± 0.25 | 1.503 ± 0.31 | 1.256 ± 0.5 |
| p3_aware | 0.9119 ± 0.33 | 1.497 ± 0.35 | 0.7004 ± 0.32 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.3264 ± 0.26 | 0.8176 ± 0.69 | -2.42 ± 4.7 |
| p2_tcn | 0.9153 ± 0.4 | 1.173 ± 0.57 | -0.048 ± 2.5 |
| p3_aware | 0.9206 ± 0.4 | 1.234 ± 0.39 | 0.7295 ± 0.43 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -7.267 ± 1.3 | -9.021 ± 2.3 | -4.9 ± 6.3 |
| p2_tcn | -7.195 ± 1.2 | -13.8 ± 1.8 | -14.92 ± 7.8 |
| p3_aware | -7.544 ± 1.4 | -13.39 ± 1.8 | -15.05 ± 1.9 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 6.4 ± 0.11 | 6.365 ± 0.24 | 13.02 ± 0.76 |
| p2_tcn | 6.866 ± 0.092 | 7.438 ± 0.26 | 8.836 ± 0.31 |
| p3_aware | 6.67 ± 0.12 | 7.173 ± 0.13 | 9.015 ± 0.13 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 19.1 ± 0.32 | 19.31 ± 0.77 | 31.94 ± 2.4 |
| p2_tcn | 20.19 ± 0.33 | 22.79 ± 0.84 | 26.32 ± 2.2 |
| p3_aware | 19.79 ± 0.35 | 22.08 ± 0.44 | 26.63 ± 0.38 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 8.308 ± 3.1 | 6.104 ± 15 | 13.64 ± 27 |
| p2_tcn | 4.365 ± 2.2 | -0.4201 ± 9.8 | -4.738 ± 13 |
| p3_aware | -0.9244 ± 3.5 | -1.931 ± 2.8 | -15.63 ± 7.2 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0 ± 0 | 0.6 ± 0.52 | 0.9 ± 0.32 |
| p2_tcn | 0 ± 0 | 0.1 ± 0.32 | 0.3 ± 0.48 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0.2 ± 0.42 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.127 ± 0.019 | 1.204 ± 0.027 | 1.178 ± 0.1 |
| p2_tcn | 1.122 ± 0.0092 | 1.17 ± 0.021 | 1.198 ± 0.053 |
| p3_aware | 1.124 ± 0.01 | 1.165 ± 0.017 | 1.198 ± 0.0076 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.08413 ± 0.00058 | 0.08424 ± 0.00069 | 0.08503 ± 0.0015 |
| p2_tcn | 0.4159 ± 0.0039 | 0.4164 ± 0.0041 | 0.4196 ± 0.0029 |
| p3_aware | 0.4471 ± 0.004 | 0.4478 ± 0.0045 | 0.4518 ± 0.0036 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -4.94 ± 0.75 (n=10 of 10) | -7.57 ± 1.1 (n=4 of 10) | -3.79 (n=1 of 10) |
| p2_tcn | -2.45 ± 0.66 (n=10 of 10) | -6.34 ± 0.87 (n=9 of 10) | -11.8 ± 0.66 (n=7 of 10) |
| p3_aware | -2.21 ± 0.64 (n=10 of 10) | -6.27 ± 0.8 (n=10 of 10) | -13.1 ± 0.58 (n=8 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.0405 ± 0.14 (n=10 of 10) | 0.403 ± 0.42 (n=4 of 10) | -0.0742 (n=1 of 10) |
| p2_tcn | 0.667 ± 0.27 (n=10 of 10) | 0.716 ± 0.3 (n=9 of 10) | 0.134 ± 0.24 (n=7 of 10) |
| p3_aware | 0.671 ± 0.29 (n=10 of 10) | 0.691 ± 0.3 (n=10 of 10) | -0.267 ± 0.21 (n=8 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 3.74 | 0.0279 | 0.07 |
| controller | 9.97 | 0.000134 | 0.18 |
| interaction | 0.522 | 0.72 | 0.02 |

- best perception per controller: {'c1_gait': 'p1_ekf', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p1_ekf'}
- identical perception ordering under every controller: **True**

## Condition: harsh

**command deviation from oracle-state command (ctrl units)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.1592 ± 0.016 | 0.09794 ± 0.0056 | 0.1077 ± 0.046 |
| p2_tcn | 0.0732 ± 0.032 | 0.04882 ± 0.0058 | 0.07221 ± 0.0097 |
| p3_aware | 0.06649 ± 0.0022 | 0.04498 ± 0.0028 | 0.05549 ± 0.0023 |

**ankle angle RMSE (rad)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.2115 ± 0.036 | 0.2274 ± 0.02 | 0.2024 ± 0.033 |
| p2_tcn | 0.05786 ± 0.033 | 0.05169 ± 0.015 | 0.05897 ± 0.02 |
| p3_aware | 0.04859 ± 0.0022 | 0.04377 ± 0.0014 | 0.05342 ± 0.0026 |

**ankle velocity RMSE (rad/s)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 3.759 ± 0.42 | 3.965 ± 0.16 | 3.886 ± 0.26 |
| p2_tcn | 1.447 ± 0.9 | 1.273 ± 0.14 | 1.464 ± 0.18 |
| p3_aware | 1.188 ± 0.069 | 1.153 ± 0.048 | 1.418 ± 0.083 |

**stance detection accuracy** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.5396 ± 0.062 | 0.567 ± 0.027 | 0.5639 ± 0.07 |
| p2_tcn | 0.8741 ± 0.13 | 0.8947 ± 0.021 | 0.8686 ± 0.057 |
| p3_aware | 0.9063 ± 0.0063 | 0.9042 ± 0.0065 | 0.9038 ± 0.009 |

**human muscle effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -0.3173 ± 1.6 | -0.02198 ± 1 | -1.317 ± 4.3 |
| p2_tcn | 0.2201 ± 1.2 | 0.4325 ± 0.26 | -0.2009 ± 1.1 |
| p3_aware | 0.576 ± 0.16 | 0.4965 ± 0.2 | -0.0694 ± 0.16 |

**plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 4.992 ± 7.1 | -0.4296 ± 5 | -0.2363 ± 8.3 |
| p2_tcn | -1.258 ± 3.6 | -5.83 ± 1.5 | -7.447 ± 6.7 |
| p3_aware | -2.115 ± 0.68 | -6.014 ± 0.75 | -12.5 ± 1 |

**right-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.02419 ± 6.6 | -2.589 ± 7 | -3.219 ± 9.4 |
| p2_tcn | -2.667 ± 6.7 | -8.299 ± 2.6 | -10.45 ± 5.3 |
| p3_aware | -4.485 ± 0.91 | -8.777 ± 1.2 | -15.39 ± 1.4 |

**left-leg plantarflexor effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 9.801 ± 9.8 | 1.676 ± 5 | 2.659 ± 12 |
| p2_tcn | 0.1303 ± 1.1 | -3.414 ± 0.87 | -4.525 ± 8.2 |
| p3_aware | 0.2003 ± 0.97 | -3.315 ± 1.2 | -9.669 ± 1 |

**soleus effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 16.47 ± 14 | 9.315 ± 12 | 14.18 ± 31 |
| p2_tcn | -1.686 ± 3 | -5.32 ± 2.6 | -2.419 ± 12 |
| p3_aware | -2.597 ± 1.2 | -5.672 ± 1.6 | -5.427 ± 1.1 |

**gastrocnemius effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.589 ± 5.8 | -6.024 ± 2 | -8.63 ± 8.4 |
| p2_tcn | -1.005 ± 4.1 | -6.123 ± 1.5 | -10.36 ± 4 |
| p3_aware | -1.831 ± 1.2 | -6.206 ± 1 | -16.56 ± 1.9 |

**tibialis anterior effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.097 ± 0.78 | 0.7266 ± 0.89 | 1.127 ± 1.1 |
| p2_tcn | 1.195 ± 0.71 | 1.343 ± 0.27 | 1.123 ± 0.5 |
| p3_aware | 0.9767 ± 0.24 | 1.408 ± 0.34 | 0.7426 ± 0.38 |

**all other muscles' effort vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -1.269 ± 2.3 | -0.1736 ± 1.7 | -2.074 ± 6.3 |
| p2_tcn | 0.1269 ± 2.2 | 0.8735 ± 0.47 | 0.2391 ± 2.3 |
| p3_aware | 0.7629 ± 0.24 | 0.9636 ± 0.29 | 1.067 ± 0.3 |

**plantarflexion torque delivered by muscles vs exo off (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | -5.293 ± 2.4 | -5.784 ± 5.2 | -4.901 ± 3.2 |
| p2_tcn | -6.536 ± 1.5 | -11.53 ± 2.2 | -15.24 ± 3.8 |
| p3_aware | -7.214 ± 1.1 | -11.81 ± 1.4 | -14.41 ± 1.9 |

**mean exo torque (Nm)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 10.82 ± 0.94 | 8.532 ± 0.8 | 12 ± 0.93 |
| p2_tcn | 6.84 ± 0.43 | 6.801 ± 0.22 | 8.843 ± 0.37 |
| p3_aware | 6.485 ± 0.094 | 6.68 ± 0.12 | 9.069 ± 0.11 |

**share of plantarflexion torque delivered by the exo (%)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 28.07 ± 1.7 | 23.68 ± 2.5 | 30.14 ± 2 |
| p2_tcn | 20 ± 0.77 | 20.83 ± 0.86 | 26.32 ± 1.3 |
| p3_aware | 19.29 ± 0.25 | 20.57 ± 0.32 | 26.6 ± 0.42 |

**ankle range-of-motion asymmetry right-left (%)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 5.479 ± 19 | -7.111 ± 13 | 1.834 ± 16 |
| p2_tcn | 5.137 ± 2.7 | 1.971 ± 4 | -7.128 ± 9.6 |
| p3_aware | 1.891 ± 2.2 | -0.4355 ± 4.8 | -19.07 ± 2.4 |

**fall rate** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1 ± 0 | 1 ± 0 | 0.9 ± 0.32 |
| p2_tcn | 0.1 ± 0.32 | 0.1 ± 0.32 | 0.3 ± 0.48 |
| p3_aware | 0 ± 0 | 0 ± 0 | 0 ± 0 |

**mean walking speed (m/s)** (higher is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 1.2 ± 0.05 | 1.203 ± 0.025 | 1.139 ± 0.083 |
| p2_tcn | 1.143 ± 0.091 | 1.165 ± 0.026 | 1.194 ± 0.048 |
| p3_aware | 1.112 ± 0.014 | 1.156 ± 0.013 | 1.197 ± 0.0069 |

**perception compute time (ms / step)** (lower is better)

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | 0.07927 ± 0.002 | 0.07916 ± 0.0021 | 0.08033 ± 0.0016 |
| p2_tcn | 0.4127 ± 0.0015 | 0.413 ± 0.00081 | 0.4152 ± 0.0015 |
| p3_aware | 0.4422 ± 0.0012 | 0.4428 ± 0.0016 | 0.4462 ± 0.00057 |

**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes is not comparable; read these cells together with the fall rate above)

`plantarflexor_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | -5.3 (n=1 of 10) |
| p2_tcn | -2.38 ± 0.68 (n=9 of 10) | -6.28 ± 0.58 (n=9 of 10) | -10.9 ± 0.7 (n=7 of 10) |
| p3_aware | -2.11 ± 0.68 (n=10 of 10) | -6.01 ± 0.75 (n=10 of 10) | -12.5 ± 1 (n=10 of 10) |

`human_effort_rel_pct`

| perception \ controller | c1_gait | c2_impedance | c3_ppo |
|---|---|---|---|
| p1_ekf | no fall-free seed (0 of 10) | no fall-free seed (0 of 10) | 0.161 (n=1 of 10) |
| p2_tcn | 0.591 ± 0.17 (n=9 of 10) | 0.486 ± 0.2 (n=9 of 10) | 0.233 ± 0.11 (n=7 of 10) |
| p3_aware | 0.576 ± 0.16 (n=10 of 10) | 0.497 ± 0.2 (n=10 of 10) | -0.0694 ± 0.16 (n=10 of 10) |

**Does the perception ranking depend on the controller?** (`human_effort_rel_pct`)

| term | F | p | eta² |
|---|---|---|---|
| perception | 2.4 | 0.0973 | 0.05 |
| controller | 2.17 | 0.121 | 0.05 |
| interaction | 0.174 | 0.951 | 0.01 |

- best perception per controller: {'c1_gait': 'p1_ekf', 'c2_impedance': 'p1_ekf', 'c3_ppo': 'p1_ekf'}
- identical perception ordering under every controller: **True**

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