"""Metrics of one rollout. Pure numpy."""
import numpy as np

from src.common.muscles import MUSCLE_NAMES

CONTACT_THRESHOLD_N = 10.0
WARMUP_STEPS = 30  # skip estimator start-up (1 s at 30 Hz)


MUSCLE_GROUPS = {  # indices into MUSCLE_NAMES; "other" is everything else
    "soleus": [i for i, n in enumerate(MUSCLE_NAMES) if n.startswith("soleus")],
    "gastroc": [i for i, n in enumerate(MUSCLE_NAMES) if n.startswith("gastroc")],
    "tibant": [i for i, n in enumerate(MUSCLE_NAMES) if n.startswith("tibant")],
}
MUSCLE_GROUPS["other"] = [i for i in range(len(MUSCLE_NAMES)) if i not in sum(MUSCLE_GROUPS.values(), [])]
LEG_PLANTARFLEXORS = {  # per leg: gastrocnemius + soleus
    "r": [MUSCLE_NAMES.index("gastroc_r"), MUSCLE_NAMES.index("soleus_r")],
    "l": [MUSCLE_NAMES.index("gastroc_l"), MUSCLE_NAMES.index("soleus_l")],
}


def _nanmean(x) -> float:
    x = np.asarray(x, dtype=float)
    return float(np.nanmean(x)) if x.size and np.any(np.isfinite(x)) else float("nan")


def _rom(angle) -> float:
    angle = np.asarray(angle, dtype=float)
    angle = angle[np.isfinite(angle)]
    return float(angle.max() - angle.min()) if angle.size else float("nan")


def _rmse(a, b):
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    d = d[np.isfinite(d)]
    return float(np.sqrt(np.mean(d ** 2))) if d.size else float("nan")


def summarize(log: dict, dt: float, warmup: int = WARMUP_STEPS) -> dict:
    """Scalar metrics from the arrays logged by evaluation.runner.run_episode."""
    n = len(log["time"])
    w = min(warmup, max(n - 1, 0))
    sl = slice(w, None)
    true_stance = np.asarray(log["true_foot_force"])[sl] >= CONTACT_THRESHOLD_N
    est_stance = np.asarray(log["est_stance"])[sl].astype(bool)
    applied = np.asarray(log["applied_ctrl"])
    shadow = np.asarray(log["shadow_ctrl"])
    pelvis_x = np.asarray(log["pelvis_x"])
    elapsed = max(n * dt, 1e-9)
    out = {
        "steps": n,
        "ended_early": bool(log["ended_early"]),
        "fell": bool(log["fell"]),
        # --- perception quality
        "angle_rmse": _rmse(np.asarray(log["est_angle"])[sl], np.asarray(log["true_angle"])[sl]),
        "velocity_rmse": _rmse(np.asarray(log["est_velocity"])[sl], np.asarray(log["true_velocity"])[sl]),
        "stance_acc": float(np.mean(est_stance == true_stance)) if true_stance.size else float("nan"),
        "dropout_fraction": float(np.mean(~np.isfinite(np.asarray(log["measured_angle"])))),
        "perception_ms": float(np.mean(log["perception_seconds"]) * 1e3),
        # --- perception -> command: deviation from what the SAME controller would
        # have commanded with perfect state estimates (shadow controller on the oracle)
        "ctrl_dev_rmse": _rmse(np.asarray(log["desired_ctrl"])[sl], shadow[sl])
        if np.all(np.isfinite(shadow)) else float("nan"),
        # --- exoskeleton
        "exo_mean_abs_ctrl": float(np.mean(np.abs(applied))),
        "exo_peak_ctrl": float(np.max(np.abs(applied))) if applied.size else float("nan"),
        # --- human / whole system (NaN in the kinematic proxy environment)
        "mean_speed": float((pelvis_x[-1] - pelvis_x[0]) / elapsed) if n > 1 else float("nan"),
        "min_pelvis_height": float(np.min(log["pelvis_height"])) if n else float("nan"),
        "human_effort": float(np.nanmean(log["human_effort"])) if n and np.any(np.isfinite(log["human_effort"])) else float("nan"),
        "plantarflexor_effort": float(np.nanmean(log["plantarflexor_effort"])) if n and np.any(np.isfinite(log["plantarflexor_effort"])) else float("nan"),
    }
    out.update(_mechanism_metrics(log, sl))
    return out


def _mechanism_metrics(log: dict, sl: slice) -> dict:
    """How the system works: per-muscle-group effort, exo torque in Nm, how much plantarflexion torque the
    exo delivers vs the muscles, and ankle kinematics. NaN when the environment does not simulate muscles.

    Sign convention: ankle plantarflexion torque is negative (the exo command is in [-peak, 0])."""
    n = len(log["time"])
    nan = float("nan")
    out = {}
    act = np.asarray(log["muscle_activation"], dtype=float) if "muscle_activation" in log else np.full((n, 22), nan)
    act = act.reshape(n, -1) if act.size else np.full((n, 22), nan)
    for name, idx in MUSCLE_GROUPS.items():
        out[f"effort_{name}"] = _nanmean(np.sum(act[:, idx] ** 2, axis=1)) if act.shape[1] == len(MUSCLE_NAMES) else nan
    for leg, idx in LEG_PLANTARFLEXORS.items():
        out[f"plantarflexor_effort_{leg}"] = (
            _nanmean(np.sum(act[:, idx] ** 2, axis=1)) if act.shape[1] == len(MUSCLE_NAMES) else nan)
    exo = np.abs(np.asarray(log["exo_torque"], dtype=float)) if "exo_torque" in log else np.full((n, 2), nan)
    muscle_tau = np.asarray(log["ankle_muscle_torque"], dtype=float) if "ankle_muscle_torque" in log else np.full((n, 2), nan)
    pf_muscle = np.clip(-muscle_tau, 0.0, None)
    out["exo_torque_mean_nm"] = _nanmean(exo)
    out["exo_torque_peak_nm"] = float(np.nanmax(exo)) if exo.size and np.any(np.isfinite(exo)) else nan
    out["pf_muscle_torque_mean_nm"] = _nanmean(pf_muscle)
    denom = out["exo_torque_mean_nm"] + out["pf_muscle_torque_mean_nm"]
    out["pf_torque_exo_share_pct"] = (100.0 * out["exo_torque_mean_nm"] / denom
                                      if np.isfinite(denom) and denom > 0 else nan)
    angle = np.asarray(log["true_angle"], dtype=float)[sl]
    rom_r, rom_l = (_rom(angle[:, 0]), _rom(angle[:, 1])) if angle.ndim == 2 and angle.shape[1] == 2 else (nan, nan)
    out["ankle_rom_mean_rad"] = _nanmean([rom_r, rom_l])
    mean_rom = out["ankle_rom_mean_rad"]
    out["ankle_rom_asym_pct"] = 100.0 * (rom_r - rom_l) / mean_rom if np.isfinite(mean_rom) and mean_rom > 0 else nan
    return out
