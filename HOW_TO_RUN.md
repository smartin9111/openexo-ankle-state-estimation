# How to run

Three levels of use; start with A. The full guide (every step, results folder, table "report item -> script") is `docs/USAGE.md`.

### A. Re-compute the report's statistics and figure (no simulator, about 2 minutes)

The per-episode results of the report are in `results_summary/` (index: `results_summary/README.md`). This needs only `numpy`, `pandas`,
`scipy` and `matplotlib`; no MuJoCo, MyoAssist, GPU or walking policy. Run from the repository root:

```bash
pip install numpy pandas scipy matplotlib
R=results_summary; E=$R/extra_experiments

# the report's Fig. 2 (fall-rate heat map), Fig. 3 (accuracy vs fall rate) and Fig. 4 (variation between training seeds)
python scripts/report_figs.py $E /tmp/report_figures

# the same fall rates as a grouped bar chart (older figure style)
PYTHONPATH=. python scripts/make_report_figs.py --main $R/M3_full_run1_c3per2 --v2 $E/full_run1_v2s0 --out /tmp/report_figs

# exact McNemar tests (P3 vs P1 / P1 v2 / P2, Holm), oracle and exo-off rows, accuracy tables (--no-f1 skips stance F1, which needs per-step logs)
PYTHONPATH=. python scripts/report_extras.py --main $R/M3_full_run1_c3per2 --v2 $E/full_run1_v2s0 --out /tmp/report_extras --no-f1

# six PPO training seeds: per-seed fall rates and exact sign-flip tests (P3 vs P1 and P2)
PYTHONPATH=. python scripts/analyze_c3_seeds.py --out /tmp/c3_seeds --runs s0=$R/M3_full_run1_c3per2 \
    s1=$E/full_run1_c3seed1 s2=$E/full_run1_c3seed2 s3=$E/full_run1_c3seed3 s4=$E/full_run1_c3seed4 s5=$E/full_run1_c3seed5
```

The results of the same analyses, as used in the report, are already stored in `results_summary/extra_experiments/` (`report_extras/`, `c3_seeds5/`, `net_seeds_c*/`).
The network-seed and P1 v2 variants of the seed analysis are listed in `scripts/run_extra2.sh` and `scripts/run_extra3.sh`.

### B. Install and run the unit tests (no walking policy needed)

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -e .          # installs MyoAssist (pinned commit b1baf69) and MuJoCo 3.4
python -m unittest discover -s tests -p "*_unit.py" -t .      # unit tests, no simulator needed
```

### C. Run the simulation (needs the frozen human walking policy)

The walking policy is **not our work and is not included**. It was trained by A. Lind-Thomsen and A. M. Ellegaard
([Prostetichs RL training](https://github.com/anders-lind/Prostetichs_RL_training)) and provided by the course supervisor. Put it in
`assets/walking_policy` (it must contain `session_config.json` and the model checkpoint). Clone MyoAssist at commit `b1baf69` next to this repository
and run from the MyoAssist clone:

```bash
cd ~/myoassist
export PYTHONPATH=.:/path/to/this/repo ; P=/path/to/this/repo ; PY=$P/.venv/bin/python
# quick check of the whole chain (a few minutes; the numbers are NOT results)
$PY $P/scripts/run_pipeline.py --preset quick --session $P/assets/walking_policy --out $P/results/quick
# evaluate the trained models of the report (weights/full_run1/) in the real simulation: see docs/USAGE.md, "Running the steps by hand" (scripts/run_matrix.py)
# retrain everything (hours; set --n-envs to the number of cores)
$PY $P/scripts/run_pipeline.py --preset full --session $P/assets/walking_policy --out $P/results/full --peak 0.3 --n-envs 8
```

Each run writes `results/<run>/index.md` (start here), `report.md` (tables), `summary.csv` (one row per episode) and `figures/`.
Retraining gives different numbers than the report, because the PPO result varies by up to 80 percentage points between training seeds.
The extra experiments (PPO seeds, network seeds, improved EKF) are `scripts/run_extra.sh`, `run_extra2.sh`, `run_extra3.sh`; all reported runs were done on UCloud.

### Submission ZIP

```bash
REPORT=/path/to/report.pdf bash scripts/make_submission_zip.sh     # run from the repository root after committing; uses tracked files only
unzip -l submission.zip                                            # check: no walking policy, no assets/, no .git
```
