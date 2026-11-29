"""scripts/signal_figs.py on synthetic logs (no MuJoCo)."""
import csv
import subprocess
import sys

import numpy as np

CT = ("c1_gait", "c2_impedance", "c3_ppo")


def _log(rng, n=240, noise=0.0, fell=False, dev=0.0):
    t = np.arange(n) / 30.0
    ang = 0.2 * np.sin(2 * np.pi * t / 1.1)
    vel = np.gradient(ang, t)
    force = np.where(np.sin(2 * np.pi * t / 1.1) > 0, 400.0, 0.0)
    est = ang + rng.normal(0, noise, n)
    stance = (force > 10)
    cmd = -0.3 * stance
    return {
        "time": t, "measured_angle": np.c_[est, est], "est_angle": np.c_[est, est],
        "est_velocity": np.c_[vel, vel], "est_stance": np.c_[stance, stance], "true_angle": np.c_[ang, ang],
        "true_velocity": np.c_[vel, vel], "true_foot_force": np.c_[force, force], "measured_force": np.c_[force, force],
        "desired_ctrl": np.c_[cmd + dev, cmd + dev], "applied_ctrl": np.c_[cmd, cmd], "shadow_ctrl": np.c_[cmd, cmd],
        "ended_early": fell, "fell": fell,
    }


def test_signal_figs(tmp_path):
    rng = np.random.default_rng(0)
    run = tmp_path / "run" / "runs"
    run.mkdir(parents=True)
    for cond in ("nominal", "delay"):
        for cn in CT:
            np.savez(run / f"{cond}_oracle_{cn}_0.npz", **_log(rng))
            for k, pn in enumerate(("p1_ekf", "p2_tcn", "p3_aware")):
                np.savez(run / f"{cond}_{pn}_{cn}_0.npz", **_log(rng, noise=0.02 * (k + 1), fell=(pn == "p1_ekf" and cond == "delay"),
                                                                dev=0.01 * k))
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "scripts/signal_figs.py", "--run-dir", str(tmp_path / "run"), "--out", str(out),
                        "--conditions", "nominal,delay"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for cond in ("nominal", "delay"):
        for w in ("5", "7"):
            assert (out / "figures" / f"signals_{cond}_{w}s.png").stat().st_size > 5000
    rows = list(csv.DictReader(open(out / "tables" / "cycle_period.csv")))
    assert abs(float(rows[0]["cycle_period_s"]) - 1.1) < 0.1
    summ = list(csv.DictReader(open(out / "tables" / "signal_summary.csv")))
    assert len(summ) == 2 * 3 * 3 * 2


def test_cycle_markers_find_period_without_force():
    from scripts.signal_figs import cycle_markers
    t = np.arange(0, 12, 1 / 30)
    ang = 0.2 * np.sin(2 * np.pi * t / 1.1) + 0.01 * np.random.default_rng(0).normal(size=len(t))
    pk, period, sd = cycle_markers(t, ang)
    assert abs(period - 1.1) < 0.05 and len(pk) >= 9 and sd < 0.1
