"""One rollout of (perception, controller) in an environment.

Environment-agnostic: it needs only the env interface shared by
FrozenHumanWalkingEnv and ReferenceGaitEnv, and treats perception/controller
purely through BasePerception / BaseController. The controller receives ONLY the
validated PerceptionState; ground truth is read for logging only.
"""
import time

import numpy as np

from src.common.contract import validate_state
from src.evaluation.metrics import summarize

LOG_KEYS = (
    "time", "measured_angle", "est_angle", "est_velocity", "est_stance",
    "true_angle", "true_velocity", "true_foot_force", "measured_force",
    "desired_ctrl", "applied_ctrl", "shadow_ctrl", "perception_seconds",
    "pelvis_x", "pelvis_height", "human_effort", "plantarflexor_effort",
    "muscle_activation", "exo_torque", "ankle_muscle_torque",
)
_MECHANISM_SHAPES = {"muscle_activation": 22, "exo_torque": 2, "ankle_muscle_torque": 2}


def _check_command(ctrl, name):
    ctrl = np.asarray(ctrl, dtype=float)
    if ctrl.shape != (2,) or not np.all(np.isfinite(ctrl)):
        raise ValueError(f"{name} must return a finite array of shape (2,), got {ctrl!r}")
    if np.any(ctrl > 1e-12) or np.any(ctrl < -0.5 - 1e-12):
        raise ValueError(f"{name} command outside the supported range [-0.5, 0]: {ctrl}")
    return ctrl


def run_episode(env, perception, controller, steps, seed, shadow=None, on_step=None):
    """Returns (log dict of arrays, summary dict).

    shadow: optional (oracle_perception, controller_copy) pair. It is fed the SAME
    observations/time steps but perfect state estimates; its command is logged only
    (never applied) and gives the perception-induced command deviation.
    """
    obs = env.reset(seed=seed)
    perception.reset()
    controller.reset()
    if shadow is not None:
        shadow[1].reset()
    log = {k: [] for k in LOG_KEYS}
    ended_early = False
    for k in range(steps):
        truth = env.ground_truth_for_logging_only()  # logging only
        t0 = time.perf_counter()
        state = validate_state(perception.process(obs))
        perception_seconds = time.perf_counter() - t0
        desired = _check_command(controller.compute_action(state), type(controller).__name__)
        if shadow is not None:
            shadow_state = validate_state(shadow[0].process(obs))
            shadow_cmd = _check_command(shadow[1].compute_action(shadow_state), "shadow controller")
        else:
            shadow_cmd = np.full(2, np.nan)

        row = {
            "time": obs.time,
            "measured_angle": obs.ankle_angle.copy(),
            "measured_force": obs.foot_force.copy(),
            "est_angle": np.asarray(state.joint_positions, dtype=float).copy(),
            "est_velocity": np.asarray(state.joint_velocities, dtype=float).copy(),
            "est_stance": np.asarray(state.foot_contacts, dtype=bool).copy(),
            "true_angle": np.asarray(truth["true_angle"], dtype=float).copy(),
            "true_velocity": np.asarray(truth["true_velocity"], dtype=float).copy(),
            "true_foot_force": np.asarray(truth["true_foot_force"], dtype=float).copy(),
            "desired_ctrl": desired.copy(),
            "shadow_ctrl": shadow_cmd.copy(),
            "perception_seconds": perception_seconds,
        }
        obs, done = env.step(desired)
        after = env.ground_truth_for_logging_only()
        row["applied_ctrl"] = np.asarray(env._last_ctrl, dtype=float).copy()
        for key in ("pelvis_x", "pelvis_height", "human_effort", "plantarflexor_effort"):
            row[key] = after[key]
        for key, size in _MECHANISM_SHAPES.items():  # optional: NaN where the environment has no muscles
            row[key] = np.asarray(after.get(key, np.full(size, np.nan)), dtype=float).copy()
        for key in LOG_KEYS:
            log[key].append(row[key])
        if on_step is not None:
            on_step(k, env, row)
        if done:
            ended_early = k + 1 < steps
            break
    arrays = {k: np.asarray(v) for k, v in log.items()}
    arrays["ended_early"] = ended_early
    arrays["fell"] = bool(ended_early and getattr(env, "is_physical", False))
    return arrays, summarize(arrays, env.control_dt)
