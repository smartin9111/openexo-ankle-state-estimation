# Results summary

Per-episode results and statistics of the three main evaluation matrices of the report (5 sensor conditions x 10 evaluation
seeds x 15 cells = 750 episodes each). Per-step logs (`runs/`), videos and weight files are not included here
(videos: links in the report; weights: `weights/full_run1/` in this repository).

| Folder | Matrix in the report | PPO controller (C3) |
|---|---|---|
| `M1_full_run1` | M1 | one PPO policy trained on the true state, used with every estimator |
| `M2_full_run1_c3per` | M2 | PPO trained on its own estimator's output for P1 and P2, oracle-trained for P3 |
| `M3_full_run1_c3per2` | **M3, the main comparison** (Tables IV and V, Fig. 2) | PPO trained on its own estimator's output for P1, P2 and P3 (training seed 0) |

Each folder:

- `summary.csv` - raw per-episode metrics (one row per condition, estimator, controller, evaluation seed); `fell` = pelvis height < 0.7 m
- `mapping.csv` - the same episodes with the weight files used (paths relative to this repository, e.g. `weights/full_run1/c3_ppo.zip`; the weights of the retrained PPO runs are in `weights/full_run1/`)
- `manifest.json` - the run record written by `scripts/run_matrix.py`: command line, settings, commit hashes, library versions (paths relative to the project root)
- `tables/` - cell statistics, pairwise tests (paired t, Wilcoxon, Cohen's dz, Holm), RQ2 comparisons, ANOVA, "mean +- sd" matrices
- `figures/` - heat maps, interaction plots, bars, learned P3 gates, gait-cycle profiles
- `index.md`, `report.md` - the automatically generated overview of the run

`extra_experiments/` holds the same `summary.csv` (one row per episode) for the extra runs of the report and the tables derived from them:

| Folder | Content |
|---|---|
| `full_run1_c3seed1` ... `5` | PPO training seeds 1 to 5 (seed 0 is M3) for P1, P2, P3 with fixed estimator networks |
| `full_run1_net1` ... `5` | estimator-network seeds 1 to 5 for P2 and P3, each with a newly trained PPO policy |
| `full_run1_v2s0` ... `5` | improved EKF (P1 v2) with its PPO policy per training seed |
| `full_run1_ekftuned` | EKF with only the encoder noise changed ("tuned EKF") |
| `c3_seeds`, `c3_seeds5` | per-training-seed fall rates and P3-vs-P1/P2/P1 v2 sign-flip tests over the PPO seeds (Table VI, left half; intervals in Table VII) |
| `net_seeds_c1`, `_c2`, `_c3` | the same over the estimator-network seeds (Table VI, right half; intervals in Table VII) |
| `report_extras` | exact McNemar tests, oracle and exo-off rows, accuracy tables, check of the typed numbers (`verify.txt`) |
| `peak_sweep2` | preliminary sweep of the peak command (0.3, 0.4, 0.5) with oracle perception |

Per-step logs and weights are not included. The scripts that produce the tables are listed in `docs/USAGE.md` (section "Reproducing the report").
