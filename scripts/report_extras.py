"""Extra numbers for the report, computed from existing results (no new simulation).

  python scripts/report_extras.py --main results/full_run1_c3per2 --v2 results/full_run1_v2s0 \
         --out results/report_extras

Writes into --out:
  cells.csv       per (condition, perception, controller): n, fall %, angle RMSE, velocity RMSE, stance accuracy,
                  stance F1 (against the touch-sensor stance, same 10 N rule as the metrics), command deviation.
                  Includes the oracle perception and the exo-off controller (c0_zero).
  mcnemar.csv     exact McNemar test (two-sided binomial test of the discordant pairs, paired by evaluation seed) of the
                  fall outcome, P3 against P1 / P1 v2 / P2, per condition and controller, plus all conditions pooled;
                  Holm over the comparators of one (condition, controller).
and prints the main tables. Stance F1 needs the per-step logs (runs/*.npz) and takes a few minutes; --no-f1 skips it.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from src.evaluation.metrics import CONTACT_THRESHOLD_N, WARMUP_STEPS

KEY = ["condition", "perception", "controller"]


def load(path, label):
    df = pd.read_csv(Path(path) / "summary.csv")
    df["fell"] = df["fell"].astype(str).str.lower().isin(("true", "1"))
    df["matrix"] = label
    df["dir"] = str(path)
    return df


def stance_f1(row):
    p = Path(row["dir"]) / "runs" / f"{row['condition']}_{row['perception']}_{row['controller']}_{row['seed']}.npz"
    if not p.exists():
        return np.nan
    with np.load(p) as z:
        n = len(z["time"])
        w = min(WARMUP_STEPS, max(n - 1, 0))
        t = np.asarray(z["true_foot_force"])[w:] >= CONTACT_THRESHOLD_N
        e = np.asarray(z["est_stance"])[w:].astype(bool)
    tp = np.sum(t & e)
    denom = 2 * tp + np.sum(~t & e) + np.sum(t & ~e)
    return float(2 * tp / denom) if denom > 0 else np.nan


def holm(ps):
    order = np.argsort(ps)
    out = np.empty(len(ps))
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(ps) - rank) * ps[i])
        out[i] = min(1.0, running)
    return out


def cells_table(df, with_f1):
    if with_f1:
        print("computing stance F1 from the per-step logs ...", flush=True)
        df = df.copy()
        df["stance_f1"] = [stance_f1(r) for _, r in df.iterrows()]
    cols = ["fell", "angle_rmse", "velocity_rmse", "stance_acc", "ctrl_dev_rmse"] + (["stance_f1"] if with_f1 else [])
    g = df.groupby(["matrix"] + KEY)
    t = g[cols].mean(numeric_only=True)
    t["fell"] *= 100
    t.insert(0, "n", g.size())
    return t.rename(columns={"fell": "fall_pct"}).reset_index()


def mcnemar(df):
    rows = []
    for ctrl in sorted(df.controller.unique()):
        for cond in list(sorted(df.condition.unique())) + ["ALL"]:
            res = []
            for other in ("p1_ekf", "p1_ekf_v2", "p2_tcn"):
                a = df[(df.controller == ctrl) & (df.perception == "p3_aware")]
                b = df[(df.controller == ctrl) & (df.perception == other)]
                if cond != "ALL":
                    a, b = a[a.condition == cond], b[b.condition == cond]
                m = a.merge(b, on=["condition", "seed"], suffixes=("_p3", "_o"))
                if m.empty:
                    continue
                only_o = int((m.fell_o & ~m.fell_p3).sum())   # other falls, P3 does not
                only_p3 = int((~m.fell_o & m.fell_p3).sum())  # P3 falls, other does not
                d = only_o + only_p3
                p = binomtest(only_o, d, 0.5).pvalue if d else 1.0
                res.append(dict(controller=ctrl, condition=cond, comparator=other, pairs=len(m),
                                p3_falls=int(m.fell_p3.sum()), other_falls=int(m.fell_o.sum()),
                                only_other_falls=only_o, only_p3_falls=only_p3, p_exact=p))
            if res:
                adj = holm(np.array([r["p_exact"] for r in res]))
                for r, q in zip(res, adj):
                    r["p_holm"] = q
                rows += res
    return pd.DataFrame(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--main", required=True, help="main matrix folder (full_run1_c3per2)")
    a.add_argument("--v2", default=None, help="folder with p1_ekf_v2 (full_run1_v2s0)")
    a.add_argument("--out", required=True)
    a.add_argument("--no-f1", action="store_true")
    a = a.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    parts = [load(a.main, "main")]
    if a.v2:
        parts.append(load(a.v2, "v2"))
    df = pd.concat(parts, ignore_index=True)

    cells = cells_table(df, not a.no_f1)
    cells.to_csv(out / "cells.csv", index=False)
    pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 500)
    fmt = cells.round(3)

    print("\n=== 1) exo off (c0_zero) and oracle perception (fall %, per condition) ===")
    ref = fmt[(fmt.controller == "c0_zero") | (fmt.perception == "oracle")]
    print(ref[["matrix", "condition", "perception", "controller", "n", "fall_pct", "ctrl_dev_rmse"]].to_string(index=False))

    print("\n=== 2) estimation accuracy and control, C3 / C1 / C2 (mean over evaluation seeds) ===")
    sel = fmt[fmt.controller.isin(["c1_gait", "c2_impedance", "c3_ppo"]) & (fmt.perception != "oracle")]
    print(sel.drop(columns=["n"]).to_string(index=False))

    print("\n=== 3) P1 v2 against the others: command deviation (matrix, condition, controller, perception) ===")
    cd = fmt[fmt.perception.isin(["p1_ekf", "p1_ekf_v2", "p2_tcn", "p3_aware"]) & fmt.controller.isin(["c1_gait", "c2_impedance", "c3_ppo"])]
    print(cd.pivot_table(index=["condition", "controller"], columns="perception", values="ctrl_dev_rmse").to_string())

    mc = mcnemar(df[df.controller.isin(["c1_gait", "c2_impedance", "c3_ppo"])])
    mc.to_csv(out / "mcnemar.csv", index=False)
    print("\n=== 4) exact McNemar, P3 against comparators (paired by seed; Holm over comparators) ===")
    print(mc.round(4).to_string(index=False))
    print(f"\nsaved {out}/cells.csv and {out}/mcnemar.csv")


if __name__ == "__main__":
    main()
