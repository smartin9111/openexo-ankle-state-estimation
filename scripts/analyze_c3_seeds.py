"""C3 trained with several training seeds per perception: how stable are the conclusions?

  python scripts/analyze_c3_seeds.py --runs s0=results/full_run1_c3per2 s1=results/full_run1_c3seed1 \\
         s2=results/full_run1_c3seed2 --out results/c3_seeds

Each --runs entry is  <training seed label>=<results folder with summary.csv>. Only the rows of one controller are used
(--controller, default C3). `label=folder@p1_ekf` keeps only the named perceptions of that folder, so that one training
seed can combine P1 from one folder with P2 and P3 from another. For C1/C2 (no training) P1 is the same in every seed.
The same label may appear several times (for example the folder of P1/P2/P3 and the folder of P1 v2 of one training seed);
their rows are pooled.
The unit of analysis is the TRAINING seed: for every training seed and condition the fall rate of each perception is
computed over the evaluation seeds, then P3 is compared with P2 and P1 on these per-training-seed values. With few
training seeds the exact sign-flip test cannot reach small p-values (3 seeds: smallest p = 0.25, 5 seeds: 0.0625), so the
count "P3 better in k of n training seeds" is reported next to it.
"""
import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

PERCEPTIONS = ("p1_ekf", "p1_ekf_v2", "p2_tcn", "p3_aware")
CONDITION_ORDER = ["nominal", "noisy", "dropout", "delay", "harsh"]


def sign_flip_p(diffs):
    """Exact two-sided sign-flip (paired permutation) p-value of the mean of `diffs`."""
    d = np.asarray(diffs, float)
    d = d[np.isfinite(d)]
    n = len(d)
    if n == 0:
        return float("nan")
    observed = abs(d.sum())
    count = sum(abs(np.dot(signs, d)) >= observed - 1e-12 for signs in itertools.product((-1.0, 1.0), repeat=n))
    return count / 2 ** n


def load_seed(label, folder, controller="c3_ppo", keep=None):
    """Rows of one controller from one results folder; `keep` restricts the perceptions (default: all known)."""
    df = pd.read_csv(Path(folder) / "summary.csv")
    base = (df[(df.controller == "c0_zero") & (df.perception == "oracle")]
            .groupby(["condition", "seed"])["plantarflexor_effort"].mean())
    c3 = df[df.controller == controller].copy()
    c3 = c3[c3.perception.isin(PERCEPTIONS if keep is None else keep)]
    key = list(zip(c3.condition, c3.seed))
    c3["pf_rel_pct"] = 100.0 * (c3.plantarflexor_effort.to_numpy() / base.reindex(key).to_numpy() - 1.0)
    c3["fell"] = c3["fell"].astype(float)
    c3["train_seed"] = label
    return c3


def per_seed_table(frames):
    allr = pd.concat(frames, ignore_index=True)
    rows = []
    for (ts, cond, perc), g in allr.groupby(["train_seed", "condition", "perception"]):
        survivors = g[g.fell == 0]
        rows.append(dict(train_seed=ts, condition=cond, perception=perc, n=len(g), fall_rate=100 * g.fell.mean(),
                         pf_rel_pct_nofall=survivors.pf_rel_pct.mean() if len(survivors) else np.nan,
                         n_nofall=len(survivors), ctrl_dev_rmse=g.ctrl_dev_rmse.mean()))
    return pd.DataFrame(rows)


def compare(table, metric, lower_is_better=True):
    """P3 against P1 and P2 per condition (and averaged over conditions), over training seeds."""
    out = []
    wide = table.pivot_table(index=["train_seed", "condition"], columns="perception", values=metric)
    conds = [c for c in CONDITION_ORDER if c in wide.index.get_level_values("condition")] + ["all conditions"]
    for cond in conds:
        if cond == "all conditions":
            sub = wide.groupby(level="train_seed").mean()
        else:
            sub = wide.xs(cond, level="condition")
        for other in ("p2_tcn", "p1_ekf", "p1_ekf_v2"):
            if other not in sub or "p3_aware" not in sub:
                continue
            d = (sub["p3_aware"] - sub[other]).dropna()
            better = (d < 0) if lower_is_better else (d > 0)
            out.append(dict(metric=metric, condition=cond, vs=other, n_train_seeds=len(d),
                            mean_p3=sub["p3_aware"].mean(), mean_other=sub[other].mean(),
                            mean_diff=d.mean(), min_diff=d.min(), max_diff=d.max(),
                            p3_better_in=int(better.sum()), p_signflip=sign_flip_p(d)))
    return pd.DataFrame(out)


def make_figure(table, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"p1_ekf": "#8a8a8a", "p1_ekf_v2": "#59a14f", "p2_tcn": "#4c78a8", "p3_aware": "#e07b39"}
    conds = [c for c in CONDITION_ORDER if c in set(table.condition)]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    present = [p for p in PERCEPTIONS if p in set(table.perception)]
    for j, p in enumerate(present):
        for i, c in enumerate(conds):
            v = table[(table.condition == c) & (table.perception == p)].fall_rate.to_numpy()
            x = i + (j - (len(present) - 1) / 2) * 0.22
            ax.scatter(np.full(len(v), x) + np.linspace(-.04, .04, len(v)), v, s=12, color=colors[p], zorder=3)
            if len(v):
                ax.plot([x - .1, x + .1], [v.mean()] * 2, color=colors[p], lw=1.5)
    ax.set_xticks(range(len(conds)))
    ax.set_xticklabels(conds)
    ax.set_ylabel("episodes with a fall [%]")
    ax.set_ylim(-3, 103)
    for p in present:
        ax.scatter([], [], color=colors[p], label=p)
    ax.legend(frameon=False, ncol=len(present), fontsize=7, loc="upper center")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", nargs="+", required=True,
                   help="label=folder entries; label=folder@p1_ekf,p1_ekf_v2 keeps only the named perceptions")
    p.add_argument("--controller", default="c3_ppo", choices=("c1_gait", "c2_impedance", "c3_ppo"),
                   help="which controller's rows to analyse (default: C3)")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    frames = []
    for entry in a.runs:
        label, folder = entry.split("=", 1)
        keep = None
        if "@" in folder:
            folder, names = folder.split("@", 1)
            keep = [n for n in names.split(",") if n]
        frames.append(load_seed(label, folder, controller=a.controller, keep=keep))
    out = Path(a.out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    table = per_seed_table(frames)
    table.to_csv(out / "tables" / "c3_per_training_seed.csv", index=False)
    cmp_ = pd.concat([compare(table, "fall_rate"), compare(table, "pf_rel_pct_nofall"),
                      compare(table, "ctrl_dev_rmse")], ignore_index=True)
    cmp_.to_csv(out / "tables" / "c3_seed_comparison.csv", index=False)
    make_figure(table, out / "figures" / "c3_fall_rate_by_training_seed.png")
    pd.set_option("display.width", 200)
    print("FALL RATE [%] per training seed")
    print(table.pivot_table(index=["condition", "perception"], columns="train_seed", values="fall_rate").round(0).to_string())
    print("\nP3 against P2 / P1 over training seeds (fall rate, lower is better)")
    show = cmp_[cmp_.metric == "fall_rate"][["condition", "vs", "n_train_seeds", "mean_p3", "mean_other", "mean_diff",
                                              "p3_better_in", "p_signflip"]]
    print(show.round(3).to_string(index=False))
    print(f"\nwrote {out}/tables/c3_per_training_seed.csv, c3_seed_comparison.csv and figures/c3_fall_rate_by_training_seed.png")


if __name__ == "__main__":
    main()
