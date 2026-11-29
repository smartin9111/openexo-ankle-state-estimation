"""P1 (fixed EKF) against P1 v2 (latency-compensated, noise-matched EKF), with P2 and P3 as reference.

  python scripts/compare_ekf_v2.py --fixed results/full_run1_c3per2 --v2 results/full_run1_v2s0 \\
         [--tuned results/full_run1_ekftuned]

All conditions present in --v2 are compared, for the controllers present there. The rows of P1, P2 and P3 come from the
main matrix (--fixed, training seed 0). P1 v2 uses the C3 trained on its own estimates (matched training), like the others.
"""
import argparse
from pathlib import Path

import pandas as pd

from scripts.compare_ekf_tuned import summarize


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--fixed", required=True, help="results folder with P1, P2, P3 (main matrix with matched C3)")
    p.add_argument("--v2", required=True, help="results folder with p1_ekf_v2")
    p.add_argument("--tuned", default=None, help="optional folder with the tuned P1 (full_run1_ekftuned)")
    p.add_argument("--out", default=None, help="csv path (default: <v2>/tables/ekf_fixed_vs_v2.csv)")
    a = p.parse_args()
    fixed = pd.read_csv(Path(a.fixed) / "summary.csv")
    v2 = pd.read_csv(Path(a.v2) / "summary.csv")
    conds = sorted(set(v2.condition))
    parts = [summarize(fixed[fixed.condition.isin(conds)], "P1 fixed 0.03", ["p1_ekf"]),
             summarize(v2, "P1 v2", ["p1_ekf_v2"]),
             summarize(fixed[fixed.condition.isin(conds)], "reference", ["p2_tcn", "p3_aware"])]
    if a.tuned:
        tuned = pd.read_csv(Path(a.tuned) / "summary.csv")
        parts.insert(1, summarize(tuned, "P1 tuned", ["p1_ekf"]))
    table = pd.concat(parts, ignore_index=True)
    out = Path(a.out) if a.out else Path(a.v2) / "tables" / "ekf_fixed_vs_v2.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    pd.set_option("display.width", 220)
    order = ["P1 fixed 0.03", "P1 tuned", "P1 v2", "p2_tcn", "p3_aware"]
    for metric in ("fall_rate", "pf_rel_pct_nofall", "ctrl_dev_rmse"):
        wide = table.assign(col=table.setting.where(table.setting != "reference", table.perception)).pivot_table(
            index=["condition", "controller"], columns="col", values=metric)
        wide = wide[[c for c in order if c in wide.columns]]
        print(f"\n{metric}")
        print(wide.round(2).to_string())
    print("\nwrote", out)


if __name__ == "__main__":
    main()
