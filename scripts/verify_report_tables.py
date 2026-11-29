"""Check the numbers typed into the report against the result files (prints OK / DIFF per number).

  python scripts/verify_report_tables.py --seeds results/c3_seeds5 --net results/net_seeds_c3 \
      --net-c1 results/net_seeds_c1 --net-c2 results/net_seeds_c2 --m1 results/full_run1

--seeds : output folder of analyze_c3_seeds.py over the six PPO training seeds (has tables/c3_per_training_seed.csv
          and tables/c3_seed_comparison.csv)      -> Table "P3 against P2, P1 and P1 v2 over six PPO training seeds"
--net   : same for the six network seeds, C3      -> Table "six network seeds"
--net-c1/--net-c2 : same for C1 / C2 (optional)
--m1    : results folder of the first matrix (C3 trained on the true state)  (optional)
Nothing is recomputed from the episodes; it reads the existing analysis tables. Missing folders are skipped.
"""
import argparse
from pathlib import Path

import pandas as pd

CONDS = ["nominal", "noisy", "dropout", "delay", "harsh", "all conditions"]

# values as typed in the report: condition -> (P3 mean, {comparator: (mean, better, p)})
SEEDS = {
    "nominal": (41.7, {"p2_tcn": (45.0, 3, 1.00), "p1_ekf": (38.3, 2, 1.00), "p1_ekf_v2": (48.3, 3, 0.50)}),
    "noisy": (51.7, {"p2_tcn": (38.3, 1, 0.19), "p1_ekf": (61.7, 2, 0.62), "p1_ekf_v2": (76.7, 4, 0.125)}),
    "dropout": (50.0, {"p2_tcn": (56.7, 3, 0.84), "p1_ekf": (48.3, 3, 1.00), "p1_ekf_v2": (58.3, 3, 0.69)}),
    "delay": (50.0, {"p2_tcn": (55.0, 3, 0.75), "p1_ekf": (90.0, 6, 0.031), "p1_ekf_v2": (71.7, 4, 0.25)}),
    "harsh": (43.3, {"p2_tcn": (40.0, 3, 0.91), "p1_ekf": (95.0, 6, 0.031), "p1_ekf_v2": (90.0, 6, 0.031)}),
    "all conditions": (47.3, {"p2_tcn": (47.0, 2, 1.00), "p1_ekf": (66.7, 5, 0.062), "p1_ekf_v2": (69.0, 6, 0.031)}),
}
NET = {
    "nominal": (50.0, {"p2_tcn": (46.7, 2, 1.00), "p1_ekf": (None, 0, 0.12)}),
    "noisy": (50.0, {"p2_tcn": (53.3, 3, 0.94), "p1_ekf": (None, 4, 0.56)}),
    "dropout": (55.0, {"p2_tcn": (50.0, 4, 0.88), "p1_ekf": (None, 2, 0.56)}),
    "delay": (41.7, {"p2_tcn": (60.0, 5, 0.25), "p1_ekf": (None, 6, 0.031)}),
    "harsh": (31.7, {"p2_tcn": (63.3, 5, 0.125), "p1_ekf": (None, 6, 0.031)}),
    "all conditions": (45.7, {"p2_tcn": (54.7, 4, 0.53), "p1_ekf": (None, 5, 0.062)}),
}
NET_C1C2 = {"c1": (4.0, 2.0, 0.16), "c2": (5.0, 5.7, 0.81)}  # all conditions, P3 mean, P2 mean, p (P3 vs P2)
M1_P3 = [100, 90, 90, 70, 80]  # nominal, noisy, dropout, delay, harsh


def flag(ok):
    return "OK  " if ok else "DIFF"


def check_table(folder, expected, title):
    f = Path(folder) / "tables" / "c3_seed_comparison.csv"
    if not f.exists():
        print(f"\n[{title}] {f} not found, skipped")
        return
    d = pd.read_csv(f)
    d = d[d.metric == "fall_rate"]
    print(f"\n=== {title}  ({folder}) ===")
    print(f"{'condition':15s} {'vs':10s} {'what':8s} {'report':>8s} {'data':>8s}")
    bad = 0
    for cond, (p3, comps) in expected.items():
        for other, (m, better, p) in comps.items():
            r = d[(d.condition == cond) & (d.vs == other)]
            if r.empty:
                print(f"{cond:15s} {other:10s} (no row in the data)")
                continue
            r = r.iloc[0]
            checks = [("P3 mean", p3, r.mean_p3, 0.06)]
            if m is not None:
                checks.append(("mean", m, r.mean_other, 0.06))
            checks += [("better", better, r.p3_better_in, 0.0), ("p", p, r.p_signflip, 0.006)]
            for what, rep, dat, tol in checks:
                ok = abs(rep - dat) <= tol
                bad += (not ok)
                print(f"{cond:15s} {other:10s} {what:8s} {rep:8.3f} {dat:8.3f}  {flag(ok)}")
    print(f"-> {bad} number(s) differ" if bad else "-> all numbers agree")


def ranges(folder, title, claims):
    f = Path(folder) / "tables" / "c3_per_training_seed.csv"
    if not f.exists():
        return
    t = pd.read_csv(f)
    print(f"\n=== {title}: range of the fall rate over the seeds ({folder}) ===")
    for cond, perc, text in claims:
        v = t[(t.condition == cond) & (t.perception == perc)].fall_rate
        if len(v):
            print(f"{cond:8s} {perc:10s} min {v.min():5.0f}  max {v.max():5.0f}   report: {text}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seeds")
    a.add_argument("--net")
    a.add_argument("--net-c1")
    a.add_argument("--net-c2")
    a.add_argument("--m1")
    a = a.parse_args()
    if a.seeds:
        check_table(a.seeds, SEEDS, "PPO training seeds (Table VI)")
        ranges(a.seeds, "PPO seeds", [("dropout", "p2_tcn", "TCN dropout 20 to 100"), ("harsh", "p3_aware", "P3 harsh 0 to 70"),
                                      ("nominal", "p1_ekf", "nominal 10 to 80 (any estimator)"), ("nominal", "p2_tcn", ""),
                                      ("nominal", "p3_aware", ""), ("noisy", "p3_aware", "")])
    if a.net:
        check_table(a.net, NET, "network seeds (Table VII)")
        ranges(a.net, "network seeds", [("harsh", "p2_tcn", "P2 combined 10 to 100"), ("noisy", "p3_aware", "P3 noisy 10 to 100")])
    for key, folder in (("c1", a.net_c1), ("c2", a.net_c2)):
        if folder:
            f = Path(folder) / "tables" / "c3_seed_comparison.csv"
            if f.exists():
                d = pd.read_csv(f)
                r = d[(d.metric == "fall_rate") & (d.condition == "all conditions") & (d.vs == "p2_tcn")]
                if len(r):
                    r = r.iloc[0]
                    p3, p2, p = NET_C1C2[key]
                    print(f"\n=== {key.upper()} network seeds, all conditions: P3 / P2 mean, p ===")
                    for what, rep, dat, tol in (("P3 mean", p3, r.mean_p3, 0.06), ("P2 mean", p2, r.mean_other, 0.06), ("p", p, r.p_signflip, 0.006)):
                        print(f"{what:8s} {rep:8.3f} {dat:8.3f}  {flag(abs(rep - dat) <= tol)}")
    if a.m1:
        f = Path(a.m1) / "summary.csv"
        if f.exists():
            df = pd.read_csv(f)
            df["fell"] = df["fell"].astype(str).str.lower().isin(("true", "1"))
            r = df[(df.controller == "c3_ppo") & (df.perception == "p3_aware")].groupby("condition").fell.mean() * 100
            print(f"\n=== M1: P3 with the oracle-trained C3 ({a.m1}), fall % ===")
            for c, rep in zip(["nominal", "noisy", "dropout", "delay", "harsh"], M1_P3):
                dat = r.get(c, float("nan"))
                print(f"{c:8s} {rep:6.0f} {dat:6.0f}  {flag(abs(rep - dat) < 0.5)}")


if __name__ == "__main__":
    main()
