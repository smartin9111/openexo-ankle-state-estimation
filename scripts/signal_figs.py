"""Signal figures: what each controller RECEIVES (estimated angle, velocity, stance) and what it SENDS (exo command),
for every perception x controller, over a chosen time window (default 0-5 s and 0-7 s).

No simulation is run: the figures are made from the per-run logs that scripts/run_matrix.py already saved
(<run-dir>/runs/<condition>_<perception>_<controller>_<seed>.npz). Needs only numpy and matplotlib.

  python scripts/signal_figs.py --run-dir results/full_run1 --out results/signal_figs --conditions nominal,delay,harsh
  # add the improved EKF (P1 v2) from its own matrix folder:
  python scripts/signal_figs.py --run-dir results/full_run1 --extra-dir results/full_run1_v2s0 --perceptions p1_ekf,p1_ekf_v2,p2_tcn,p3_aware ...

One figure per condition and window, columns = controllers (C1 gait, C2 impedance, C3 PPO), rows:
  1 right-ankle angle: true vs estimated        2 right-ankle velocity: true vs estimated
  3 stance (true shaded, estimates as lines)    4 exo command (right): oracle perception dashed
  5 command error caused by the perception (command minus the command the same controller gives on the true state)
Light vertical lines mark the gait cycle (maxima of the true right-ankle angle in the oracle run) and the cycle period is printed.
The stance row shows the touch-sensor contact (foot + toes, >= 10 N), which is bursty in this model.
Also writes tables/signal_summary.csv (errors inside the window) and tables/cycle_period.csv.
"""
import argparse
import csv
import os
from pathlib import Path

import numpy as np

CONTACT_N = 10.0
CTRL_LABEL = {"c1_gait": "C1 gait-based", "c2_impedance": "C2 impedance", "c3_ppo": "C3 PPO"}
PERC_LABEL = {"oracle": "oracle (true state)", "p1_ekf": "P1 EKF", "p1_ekf_v2": "P1 v2 EKF", "p2_tcn": "P2 TCN",
              "p3_aware": "P3 control-aware"}
PERC_COLOR = {"p1_ekf": "#8a8a8a", "p1_ekf_v2": "#59a14f", "p2_tcn": "#4c78a8", "p3_aware": "#e07b39"}


def load_cell(dirs, cond, pn, cn, seed):
    for d in dirs:
        f = Path(d) / "runs" / f"{cond}_{pn}_{cn}_{seed}.npz"
        if not f.exists():
            f = Path(d) / f"{cond}_{pn}_{cn}_{seed}.npz"
        if f.exists():
            z = np.load(f, allow_pickle=False)
            return {k: z[k] for k in z.files}
    return None


def cycle_markers(t, angle, lo=0.6, hi=2.0):
    """Gait cycle from the true ankle angle (smooth and periodic), not from the foot force: the touch sensors
    (foot + toes) report contact in short bursts, so they do not give a clean touchdown time.
    Returns (times of angle maxima, cycle period [s], sd of the intervals [s])."""
    t = np.asarray(t, float)
    x = np.asarray(angle, float)
    ok = np.isfinite(x)
    if ok.sum() < 40:
        return np.array([]), float("nan"), float("nan")
    dt = float(np.median(np.diff(t)))
    x = x - np.nanmean(x)
    x = np.where(ok, x, 0.0)
    ac = np.correlate(x, x, mode="full")[len(x) - 1:]
    l0, l1 = int(lo / dt), min(int(hi / dt), len(ac) - 1)
    if l1 <= l0 + 2:
        return np.array([]), float("nan"), float("nan")
    period = (l0 + int(np.argmax(ac[l0:l1 + 1]))) * dt
    peaks, last = [], -1e9
    for i in range(1, len(x) - 1):
        if x[i] >= x[i - 1] and x[i] > x[i + 1] and t[i] - last >= 0.7 * period:
            peaks.append(t[i])
            last = t[i]
    peaks = np.asarray(peaks)
    sd = float(np.std(np.diff(peaks))) if len(peaks) > 2 else float("nan")
    return peaks, float(period), sd


def _rmse(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = np.isfinite(a) & np.isfinite(b)
    return float(np.sqrt(np.mean((a[m] - b[m]) ** 2))) if m.any() else float("nan")


def window_metrics(log, t_max):
    t = log["time"] - log["time"][0]
    s = t <= t_max
    true_st = log["true_foot_force"][s, 0] >= CONTACT_N
    est_st = log["est_stance"][s, 0].astype(bool)
    shadow = log["shadow_ctrl"][s, 0]
    return {
        "angle_rmse": _rmse(log["est_angle"][s, 0], log["true_angle"][s, 0]),
        "velocity_rmse": _rmse(log["est_velocity"][s, 0], log["true_velocity"][s, 0]),
        "stance_acc": float(np.mean(true_st == est_st)) if s.any() else float("nan"),
        "cmd_dev_rmse": _rmse(log["desired_ctrl"][s, 0], shadow) if np.all(np.isfinite(shadow)) else float("nan"),
        "fell_in_episode": bool(log.get("fell", False)),
    }


def make_figure(cells, cond, window, perceptions, controllers, out_png, peak=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    nrow, ncol = 5, len(controllers)
    fig, axs = plt.subplots(nrow, ncol, figsize=(3.6 * ncol, 8.6), sharex=True, squeeze=False)
    rows_lab = ["angle [rad]", "velocity [rad/s]", "stance", "command (right exo)", "command error"]
    for j, cn in enumerate(controllers):
        orc = cells.get(("oracle", cn))
        ax = axs[:, j]
        ax[0].set_title(CTRL_LABEL.get(cn, cn), fontsize=10)
        if orc is not None:
            t0 = orc["time"][0]
            to = orc["time"] - t0
            hs, mean_p, _ = cycle_markers(to, orc["true_angle"][:, 0])
            for a in ax:
                for h in hs:
                    if h <= window:
                        a.axvline(h, color="#dddddd", lw=0.8, zorder=0)
            ax[0].plot(to, orc["true_angle"][:, 0], color="k", lw=1.2, label="true")
            ax[1].plot(to, orc["true_velocity"][:, 0], color="k", lw=1.2, label="true")
            ax[2].fill_between(to, 0, 1, where=orc["true_foot_force"][:, 0] >= CONTACT_N, step="post",
                               color="#e8e8e8", label="true stance")
            ax[3].plot(to, orc["desired_ctrl"][:, 0], color="k", ls="--", lw=1.2, label="oracle perception")
            if np.isfinite(mean_p):
                ax[0].text(0.99, 0.02, f"gait cycle ≈ {mean_p:.2f} s", transform=ax[0].transAxes,
                           ha="right", va="bottom", fontsize=7, color="#555555")
        for k, pn in enumerate(perceptions):
            c = cells.get((pn, cn))
            if c is None:
                continue
            t = c["time"] - c["time"][0]
            col = PERC_COLOR.get(pn, "C%d" % k)
            ax[0].plot(t, c["est_angle"][:, 0], color=col, lw=1.0, label=PERC_LABEL.get(pn, pn))
            ax[1].plot(t, c["est_velocity"][:, 0], color=col, lw=1.0)
            off = 1.2 + 1.1 * (len(perceptions) - 1 - k)
            ax[2].step(t, c["est_stance"][:, 0].astype(float) * 0.8 + off, where="post", color=col, lw=1.0)
            ax[3].plot(t, c["desired_ctrl"][:, 0], color=col, lw=1.0)
            sh = c["shadow_ctrl"][:, 0]
            if np.all(np.isfinite(sh)):
                ax[4].plot(t, c["desired_ctrl"][:, 0] - sh, color=col, lw=1.0)
            if bool(c.get("fell", False)):
                for a in (ax[0], ax[3]):
                    a.plot(t[-1], a.lines[-1].get_ydata()[-1], marker="X", color=col, ms=6, zorder=5)
        ax[2].set_yticks([0.4] + [1.6 + 1.1 * (len(perceptions) - 1 - k) for k in range(len(perceptions))])
        ax[2].set_yticklabels(["true"] + [PERC_LABEL.get(p, p).split(" ")[0] + (" v2" if p == "p1_ekf_v2" else "")
                                            for p in perceptions], fontsize=7)
        ax[2].set_ylim(-0.1, 1.5 + 1.1 * len(perceptions))
        if peak:
            ax[3].set_ylim(-peak * 1.1, peak * 0.1)
        ax[4].axhline(0, color="#999999", lw=0.6)
        ax[-1].set_xlabel("time [s]")
        ax[-1].set_xlim(0, window)
    for i, lab in enumerate(rows_lab):
        axs[i, 0].set_ylabel(lab, fontsize=9)
    h, l = [], []
    for a_ in axs[0]:
        h, l = a_.get_legend_handles_labels()
        if l:
            break
    if l:
      fig.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, 0.965), ncol=len(l), frameon=False, fontsize=8)
    fig.suptitle(f"{cond}: input and output of the controllers, 0-{window:g} s", y=0.995, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-dir", required=True, help="matrix folder with runs/*.npz (e.g. results/full_run1)")
    p.add_argument("--extra-dir", action="append", default=[], help="more folders searched for missing cells (e.g. the P1 v2 matrix)")
    p.add_argument("--out", required=True)
    p.add_argument("--conditions", default="nominal,delay,harsh")
    p.add_argument("--perceptions", default="p1_ekf,p2_tcn,p3_aware")
    p.add_argument("--controllers", default="c1_gait,c2_impedance,c3_ppo")
    p.add_argument("--windows", default="5,7", help="seconds, comma list")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--peak", type=float, default=0.3)
    a = p.parse_args()
    dirs = [a.run_dir, *a.extra_dir]
    out = Path(a.out)
    conds = [c for c in a.conditions.split(",") if c]
    percs = [x for x in a.perceptions.split(",") if x]
    ctrls = [x for x in a.controllers.split(",") if x]
    wins = [float(x) for x in a.windows.split(",") if x]
    summ, stride = [], []
    for cond in conds:
        cells = {}
        n_missing = 0
        for cn in ctrls:
            for pn in ["oracle", *percs]:
                c = load_cell(dirs, cond, pn, cn, a.seed)
                if c is None:
                    n_missing += 1
                    continue
                cells[(pn, cn)] = c
                if pn != "oracle":
                    for w in wins:
                        m = window_metrics(c, w)
                        summ.append({"condition": cond, "perception": pn, "controller": cn, "window_s": w, **m})
            o = cells.get(("oracle", cn))
            if o is not None:
                to = o["time"] - o["time"][0]
                hs, mp, sd = cycle_markers(to, o["true_angle"][:, 0])
                stride.append({"condition": cond, "controller": cn, "cycles": len(hs),
                               "cycle_period_s": mp, "cycle_interval_sd_s": sd})
        have = sorted({f"{pn}/{cn}" for pn, cn in cells})
        print(f"{cond}: {len(cells)} cells found, {n_missing} missing" + (f" (found: {', '.join(have)})" if have else ""))
        if not any(pn != "oracle" for pn, _ in cells):
            print(f"{cond}: no perception run found for seed {a.seed}; no figure (check --run-dir / --seed)")
            continue
        for w in wins:
            png = out / "figures" / f"signals_{cond}_{int(w) if w == int(w) else w}s.png"
            make_figure(cells, cond, w, percs, ctrls, png, peak=a.peak)
            print("wrote", png)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    for name, rows in (("signal_summary.csv", summ), ("cycle_period.csv", stride)):
        if rows:
            with open(out / "tables" / name, "w", newline="") as f:
                wr = csv.DictWriter(f, fieldnames=list(rows[0]))
                wr.writeheader()
                wr.writerows(rows)
            print("wrote", out / "tables" / name)


if __name__ == "__main__":
    main()
