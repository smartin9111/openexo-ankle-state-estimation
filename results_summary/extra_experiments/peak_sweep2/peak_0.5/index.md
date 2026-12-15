# Results: peak_0.5

Created 2026-11-04 17:29:25, last updated 2026-11-04 17:29:25 | project commit 90ddd2b0d196a3a7d1bbf5774b94569bd7569c8f (+uncommitted changes)

## Settings

- **env**: sim
- **conditions**: ['nominal']
- **seeds**: 5
- **steps**: 300
- **peak**: 0.5
- **perceptions**: ['oracle']
- **controllers**: ['c0_zero', 'c1_gait', 'c2_impedance']
- **condition_definitions**: {'nominal': {'encoder_std': 0.03}}

## Where is what

- `report.md` - written results: tables (mean ± sd), ANOVA (RQ1), rankings
- `mapping.csv` - for every (condition, perception, controller, seed): metrics, per-step log, video, weights used
- `manifest.json` - exact settings, code versions, weight hashes, learned P3 gates
- `summary.csv` - raw per-episode metrics

## Tables (CSV)

- (none)

## Figures

- (none)

## Videos

- (none)

## Weights

- (none)

## Per-step logs

- `runs/` holds 0 episode logs (one `.npz` per mapping.csv row)
