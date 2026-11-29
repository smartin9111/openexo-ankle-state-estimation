"""P1 with a fixed EKF noise setting against P1 with the EKF tuned to each condition's encoder noise.

  python scripts/compare_ekf_tuned.py --fixed results/full_run1_c3per2 --tuned results/full_run1_ekftuned

Only the conditions present in --tuned are compared (nominal, dropout and delay have encoder noise 0.03, which equals the
fixed setting, so they do not change). P2 and P3 from the fixed run are printed as reference.
"""
import argparse
from pathlib import Path

import pandas as pd


def summarize(df, label, perceptions):
    base = (df[(df.controller == "c0_zero") & (df.perception == "oracle")]
            .groupby(["condition", "seed"])["plantarflexor_effort"].mean())
    d = df[df.perception.isin(perceptions) & df.controller.isin(["c1_gait", "c2_impedance", "c3_ppo"])].copy()
    d["fell"] = d["fell"].astype(float)
    d["pf_rel_pct"] = 100.0 * (d.plantarflexor_effort.to_numpy() / base.reindex(list(zip(d.condition, d.seed))).to_numpy() - 1.0)
    rows = []
    for (cond, perc, ctrl), g in d.groupby(["condition", "perception", "controller"]):
        s = g[g.fell == 0]
        rows.append(dict(setting=label, condition=cond, perception=perc, controller=ctrl, n=len(g),
                         fall_rate=100 * g.fell.mean(), pf_rel_pct_nofall=s.pf_rel_pct.mean() if len(s) else float("nan"),
                         n_nofall=len(s), ctrl_dev_rmse=g.ctrl_dev_rmse.mean()))
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixed", required=True)
    p.add_argument("--tuned", required=True)
    p.add_argument("--out", default=None, help="csv path (default: <tuned>/tables/ekf_fixed_vs_tuned.csv)")
    a = p.parse_args()
    fixed = pd.read_csv(Path(a.fixed) / "summary.csv")
    tuned = pd.read_csv(Path(a.tuned) / "summary.csv")
    conds = sorted(set(tuned.condition))
    fixed = fixed[fixed.condition.isin(conds)]
    table = pd.concat([summarize(fixed, "P1 fixed 0.03", ["p1_ekf"]), summarize(tuned, "P1 tuned", ["p1_ekf"]),
                       summarize(fixed, "reference", ["p2_tcn", "p3_aware"])], ignore_index=True)
    out = Path(a.out) if a.out else Path(a.tuned) / "tables" / "ekf_fixed_vs_tuned.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    pd.set_option("display.width", 200)
    for metric in ("fall_rate", "pf_rel_pct_nofall", "ctrl_dev_rmse"):
        wide = table.assign(col=table.setting.where(table.setting != "reference", table.perception)).pivot_table(
            index=["condition", "controller"], columns="col", values=metric)
        print(f"\n{metric}")
        print(wide.round(2).to_string())
    print("\nwrote", out)


if __name__ == "__main__":
    main()
