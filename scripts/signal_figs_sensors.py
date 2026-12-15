"""Sensor, estimate and command signals of ONE evaluation episode of ONE estimator, over time.

Everything is taken from that episode's own log (no separate reference rollout is used):
  1 ankle-encoder measurement (what the estimator receives) and the true ankle angle
  2 foot-force measurement with the 10 N stance threshold
  3 estimated ankle angle and the true angle
  4 estimated stance and the true stance (touch-sensor contact)
  5 exoskeleton command and the command the same controller gives for the true state along the same trajectory
Columns: controllers C1, C2, C3 (C3 trained on this estimator's own estimates).
Made from the per-episode logs of scripts/run_matrix.py (<run-dir>/runs/<condition>_<perception>_<controller>_<seed>.npz).

  python scripts/signal_figs_sensors.py --run-dir results/full_run1_c3per2 --condition nominal --seed 3 \
      --perception p3_aware --out fig.png
"""
import argparse
from pathlib import Path

import numpy as np

CONTACT_N = 10.0
CTRL = {"c1_gait": "C1 gait-based", "c2_impedance": "C2 impedance", "c3_ppo": "C3 PPO"}
PERC = {"p1_ekf": "P1 EKF", "p1_ekf_v2": "P1 v2 EKF", "p2_tcn": "P2 TCN", "p3_aware": "P3 control-aware"}
EST = "#e07b39"


def load(run_dir, cond, pn, cn, seed):
    f = Path(run_dir) / "runs" / f"{cond}_{pn}_{cn}_{seed}.npz"
    if not f.exists():
        raise SystemExit(f"missing {f}")
    z = np.load(f, allow_pickle=False)
    return {k: z[k] for k in z.files}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--condition", default="nominal")
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--perception", default="p3_aware", choices=sorted(PERC))
    ap.add_argument("--controller", default=None, choices=sorted(CTRL),
                    help="if given: columns are the estimators P1, P2, P3 with this controller (compare estimators); "
                         "otherwise columns are the controllers with --perception")
    ap.add_argument("--window", type=float, default=7.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dpi", type=int, default=200)
    a = ap.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(5, 3, figsize=(10.0, 7.6), sharex=True, squeeze=False)
    labels = ["encoder [rad]", "foot force [N]", "ankle angle [rad]", "stance", "command (right exo)"]
    info = []
    cols = [(pn, a.controller) for pn in ("p1_ekf", "p2_tcn", "p3_aware")] if a.controller else [(a.perception, cn) for cn in CTRL]
    for j, (pn, cn) in enumerate(cols):
        c = load(a.run_dir, a.condition, pn, cn, a.seed)
        t = c["time"] - c["time"][0]
        ax = axs[:, j]
        ax[0].set_title(PERC[pn] if a.controller else CTRL[cn], fontsize=10)
        ax[0].plot(t, c["measured_angle"][:, 0], ".", color="#b0b0b0", ms=2.2, label="measured (encoder)")
        ax[0].plot(t, c["true_angle"][:, 0], color="k", lw=1.0, label="true")
        ax[1].plot(t, c["measured_force"][:, 0], color="#808080", lw=0.8, label="measured (foot force)")
        ax[1].axhline(CONTACT_N, color="k", ls=":", lw=0.8, label="10 N stance threshold")
        ax[2].plot(t, c["true_angle"][:, 0], color="k", lw=1.0)
        ax[2].plot(t, c["est_angle"][:, 0], color=EST, lw=1.0, label="estimated")
        true_st = (c["true_foot_force"][:, 0] >= CONTACT_N).astype(float)
        ax[3].step(t, true_st * 0.8, where="post", color="k", lw=0.9, label="true stance")
        ax[3].step(t, c["est_stance"][:, 0].astype(float) * 0.8 + 1.2, where="post", color=EST, lw=0.9)
        ax[3].set_yticks([0.4, 1.6])
        ax[3].set_yticklabels(["true", "est."], fontsize=7)
        ax[3].set_ylim(-0.1, 2.3)
        ax[4].plot(t, c["shadow_ctrl"][:, 0], color="k", ls="--", lw=1.0, label="command for the true state")
        ax[4].plot(t, c["desired_ctrl"][:, 0], color=EST, lw=1.0, label="command")
        ax[4].set_xlabel("time [s]")
        ax[4].set_xlim(0, a.window)
        info.append(f"{pn}/{cn}: {len(t)} steps, fell={bool(c['fell'])}")
    axs[1][0].set_ylim(-5, 130)
    for r in range(5):
        axs[r][0].set_ylabel(labels[r], fontsize=8)
        for cc in range(3):
            axs[r][cc].tick_params(labelsize=7)
            axs[r][cc].grid(alpha=0.25, lw=0.4)
            if r == 1:
                axs[r][cc].set_ylim(-5, 130)
    seen, H, L = set(), [], []
    for r in (0, 1, 2, 3, 4):
        h, l = axs[r][0].get_legend_handles_labels()
        for hh, ll in zip(h, l):
            if ll not in seen:
                seen.add(ll); H.append(hh); L.append(ll)
    fig.legend(H, L, loc="upper center", ncol=4, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(a.out, dpi=a.dpi)
    print("saved", a.out)
    print("\n".join(info))


if __name__ == "__main__":
    main()
