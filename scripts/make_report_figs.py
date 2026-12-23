"""Redraw the fall rates as a grouped bar chart (the report's Fig. 2 shows the same data as a heat map: scripts/report_figs.py).

  python scripts/make_report_figs.py --main results/full_run1_c3per2 --v2 results/full_run1_v2s0 --out results/report_figs

Writes <out>/fig_fall_rates.png and <out>/fig_fall_rates.csv (the plotted values, per condition, controller, perception).
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CON = ["nominal", "noisy", "dropout", "delay", "harsh"]
CTRL = [("c1_gait", "C1 gait-based"), ("c2_impedance", "C2 impedance"), ("c3_ppo", "C3 PPO")]
PERC = [("p1_ekf", "P1 EKF", "#8a8a8a"), ("p1_ekf_v2", "P1 v2 EKF", "#59a14f"),
        ("p2_tcn", "P2 TCN", "#4c78a8"), ("p3_aware", "P3 control-aware", "#e07b39")]


def load(path):
    df = pd.read_csv(Path(path) / "summary.csv")
    df["fell"] = df["fell"].astype(str).str.lower().isin(("true", "1"))
    return df


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--main", required=True)
    a.add_argument("--v2", required=True)
    a.add_argument("--out", required=True)
    a = a.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.concat([load(a.main), load(a.v2)], ignore_index=True)
    rate = (df.groupby(["controller", "perception", "condition"]).fell.mean() * 100).rename("fall_pct")
    n = df.groupby(["controller", "perception", "condition"]).size().rename("n")
    pd.concat([rate, n], axis=1).reset_index().to_csv(out / "fig_fall_rates.csv", index=False)

    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "font.family": "serif", "axes.linewidth": .6})
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.4), sharey=True)
    x = np.arange(len(CON))
    w = .2
    for ax, (cid, cname) in zip(axs, CTRL):
        for i, (pid, plab, col) in enumerate(PERC):
            vals = [rate.get((cid, pid, c), np.nan) for c in CON]
            ax.bar(x + (i - 1.5) * w, vals, w, color=col, label=plab)
        ax.set_xticks(x)
        ax.set_xticklabels(CON, rotation=35, ha="right")
        ax.set_title(cname, fontsize=8)
        ax.set_ylim(0, 105)
    axs[0].set_ylabel("episodes with a fall [%]")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, frameon=False, fontsize=7)
    fig.tight_layout(rect=(0, 0, 1, .92))
    fig.savefig(out / "fig_fall_rates.png", dpi=300)
    plt.close(fig)
    print(f"saved {out}/fig_fall_rates.png and fig_fall_rates.csv")


if __name__ == "__main__":
    main()
