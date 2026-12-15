# Results: full_run1_c3per2

Created 2026-11-16 15:30:44, last updated 2026-11-16 16:31:53 | project commit 90ddd2b0d196a3a7d1bbf5774b94569bd7569c8f (+uncommitted changes)

## Settings

- **env**: sim
- **conditions**: ['nominal', 'noisy', 'dropout', 'delay', 'harsh']
- **seeds**: 10
- **steps**: 600
- **peak**: 0.3
- **perceptions**: ['oracle', 'p1_ekf', 'p2_tcn', 'p3_aware']
- **controllers**: ['c0_zero', 'c1_gait', 'c2_impedance', 'c3_ppo']
- **condition_definitions**: {'nominal': {'encoder_std': 0.03}, 'noisy': {'encoder_std': 0.08, 'force_noise_std': 30.0}, 'dropout': {'encoder_std': 0.03, 'dropout_probability': 0.03, 'dropout_burst_steps': 5}, 'delay': {'encoder_std': 0.03, 'delay_steps': 3}, 'harsh': {'encoder_std': 0.06, 'force_noise_std': 20.0, 'dropout_probability': 0.03, 'dropout_burst_steps': 5, 'delay_steps': 2}}

## Where is what

- `report.md` - written results: tables (mean ± sd), ANOVA (RQ1), rankings
- `mapping.csv` - for every (condition, perception, controller, seed): metrics, per-step log, video, weights used
- `manifest.json` - exact settings, code versions, weight hashes, learned P3 gates
- `summary.csv` - raw per-episode metrics

## Tables (CSV)

- `tables/anova_perception_x_controller.csv` (28 KB)
- `tables/cell_statistics.csv` (206 KB)
- `tables/gait_cycle_profiles.csv` (114 KB)
- `tables/matrix_angle_rmse_delay.csv` (0 KB)
- `tables/matrix_angle_rmse_dropout.csv` (0 KB)
- `tables/matrix_angle_rmse_harsh.csv` (0 KB)
- `tables/matrix_angle_rmse_noisy.csv` (0 KB)
- `tables/matrix_angle_rmse_nominal.csv` (0 KB)
- `tables/matrix_ankle_rom_asym_pct_delay.csv` (0 KB)
- `tables/matrix_ankle_rom_asym_pct_dropout.csv` (0 KB)
- `tables/matrix_ankle_rom_asym_pct_harsh.csv` (0 KB)
- `tables/matrix_ankle_rom_asym_pct_noisy.csv` (0 KB)
- `tables/matrix_ankle_rom_asym_pct_nominal.csv` (0 KB)
- `tables/matrix_ctrl_dev_rmse_delay.csv` (0 KB)
- `tables/matrix_ctrl_dev_rmse_dropout.csv` (0 KB)
- `tables/matrix_ctrl_dev_rmse_harsh.csv` (0 KB)
- `tables/matrix_ctrl_dev_rmse_noisy.csv` (0 KB)
- `tables/matrix_ctrl_dev_rmse_nominal.csv` (0 KB)
- `tables/matrix_effort_gastroc_rel_pct_delay.csv` (0 KB)
- `tables/matrix_effort_gastroc_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_effort_gastroc_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_effort_gastroc_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_effort_gastroc_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_effort_other_rel_pct_delay.csv` (0 KB)
- `tables/matrix_effort_other_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_effort_other_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_effort_other_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_effort_other_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_effort_soleus_rel_pct_delay.csv` (0 KB)
- `tables/matrix_effort_soleus_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_effort_soleus_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_effort_soleus_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_effort_soleus_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_effort_tibant_rel_pct_delay.csv` (0 KB)
- `tables/matrix_effort_tibant_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_effort_tibant_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_effort_tibant_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_effort_tibant_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_exo_torque_mean_nm_delay.csv` (0 KB)
- `tables/matrix_exo_torque_mean_nm_dropout.csv` (0 KB)
- `tables/matrix_exo_torque_mean_nm_harsh.csv` (0 KB)
- `tables/matrix_exo_torque_mean_nm_noisy.csv` (0 KB)
- `tables/matrix_exo_torque_mean_nm_nominal.csv` (0 KB)
- `tables/matrix_fell_rate_delay.csv` (0 KB)
- `tables/matrix_fell_rate_dropout.csv` (0 KB)
- `tables/matrix_fell_rate_harsh.csv` (0 KB)
- `tables/matrix_fell_rate_noisy.csv` (0 KB)
- `tables/matrix_fell_rate_nominal.csv` (0 KB)
- `tables/matrix_human_effort_rel_pct_delay.csv` (0 KB)
- `tables/matrix_human_effort_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_human_effort_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_human_effort_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_human_effort_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_mean_speed_delay.csv` (0 KB)
- `tables/matrix_mean_speed_dropout.csv` (0 KB)
- `tables/matrix_mean_speed_harsh.csv` (0 KB)
- `tables/matrix_mean_speed_noisy.csv` (0 KB)
- `tables/matrix_mean_speed_nominal.csv` (0 KB)
- `tables/matrix_perception_ms_delay.csv` (0 KB)
- `tables/matrix_perception_ms_dropout.csv` (0 KB)
- `tables/matrix_perception_ms_harsh.csv` (0 KB)
- `tables/matrix_perception_ms_noisy.csv` (0 KB)
- `tables/matrix_perception_ms_nominal.csv` (0 KB)
- `tables/matrix_pf_muscle_torque_rel_pct_delay.csv` (0 KB)
- `tables/matrix_pf_muscle_torque_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_pf_muscle_torque_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_pf_muscle_torque_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_pf_muscle_torque_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_pf_torque_exo_share_pct_delay.csv` (0 KB)
- `tables/matrix_pf_torque_exo_share_pct_dropout.csv` (0 KB)
- `tables/matrix_pf_torque_exo_share_pct_harsh.csv` (0 KB)
- `tables/matrix_pf_torque_exo_share_pct_noisy.csv` (0 KB)
- `tables/matrix_pf_torque_exo_share_pct_nominal.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_l_rel_pct_delay.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_l_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_l_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_l_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_l_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_r_rel_pct_delay.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_r_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_r_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_r_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_r_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_rel_pct_delay.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_rel_pct_dropout.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_rel_pct_harsh.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_rel_pct_noisy.csv` (0 KB)
- `tables/matrix_plantarflexor_effort_rel_pct_nominal.csv` (0 KB)
- `tables/matrix_stance_acc_delay.csv` (0 KB)
- `tables/matrix_stance_acc_dropout.csv` (0 KB)
- `tables/matrix_stance_acc_harsh.csv` (0 KB)
- `tables/matrix_stance_acc_noisy.csv` (0 KB)
- `tables/matrix_stance_acc_nominal.csv` (0 KB)
- `tables/matrix_velocity_rmse_delay.csv` (0 KB)
- `tables/matrix_velocity_rmse_dropout.csv` (0 KB)
- `tables/matrix_velocity_rmse_harsh.csv` (0 KB)
- `tables/matrix_velocity_rmse_noisy.csv` (0 KB)
- `tables/matrix_velocity_rmse_nominal.csv` (0 KB)
- `tables/pairwise_perception_tests.csv` (156 KB)
- `tables/rq2_p3_vs_baselines.csv` (104 KB)

## Figures

- `figures/bars_angle_rmse.png` (50 KB)
- `figures/bars_ctrl_dev_rmse.png` (60 KB)
- `figures/bars_human_effort_rel_pct.png` (49 KB)
- `figures/bars_pf_muscle_torque_rel_pct.png` (59 KB)
- `figures/bars_pf_torque_exo_share_pct.png` (60 KB)
- `figures/bars_plantarflexor_effort_rel_pct.png` (53 KB)
- `figures/gait_cycle_profiles.png` (294 KB)
- `figures/heatmap_angle_rmse.png` (117 KB)
- `figures/heatmap_ctrl_dev_rmse.png` (123 KB)
- `figures/heatmap_human_effort_rel_pct.png` (121 KB)
- `figures/heatmap_pf_muscle_torque_rel_pct.png` (111 KB)
- `figures/heatmap_pf_torque_exo_share_pct.png` (115 KB)
- `figures/heatmap_plantarflexor_effort_rel_pct.png` (113 KB)
- `figures/interaction_angle_rmse.png` (89 KB)
- `figures/interaction_ctrl_dev_rmse.png` (117 KB)
- `figures/interaction_human_effort_rel_pct.png` (113 KB)
- `figures/interaction_pf_muscle_torque_rel_pct.png` (133 KB)
- `figures/interaction_pf_torque_exo_share_pct.png` (130 KB)
- `figures/interaction_plantarflexor_effort_rel_pct.png` (124 KB)
- `figures/p3_gates.png` (38 KB)

## Videos

- (none)

## Weights

- (none)

## Per-step logs

- `runs/` holds 750 episode logs (one `.npz` per mapping.csv row)

## Learned P3 gates (1 = sensor group fully used, 0 = switched off)

| trained against | ankle_encoder | foot_force_own | foot_force_contra | exo_command |
|---|---|---|---|---|
| c3_ppo | 0.33 | 0.19 | 0.16 | 0.13 |
| c1_gait | 0.36 | 0.24 | 0.15 | 0.12 |
| c2_impedance | 0.34 | 0.22 | 0.14 | 0.11 |
