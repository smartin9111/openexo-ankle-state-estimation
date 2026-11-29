"""Milestone 1: frozen human gait + bilateral EKF + gait-based exo control.

From the MyoAssist repo, with the research project directory on PYTHONPATH:
  PYTHONPATH=.:/path/to/openexo-project \
    /path/to/openexo-project/.venv/bin/python \
    /path/to/openexo-project/scripts/run_milestone1.py \
    --session /path/to/openexo-project/assets/walking_policy --steps 600
"""
import argparse
from pathlib import Path

import numpy as np

from src.controllers.gait_based import GaitBasedController
from src.environment.frozen_human import FrozenHumanWalkingEnv
from src.perception.bilateral_ekf import BilateralEKFPerception


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--session", required=True)
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--steps", type=int, default=600)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--encoder-std", type=float, default=0.03)
    p.add_argument("--dropout", type=float, default=0.0)
    p.add_argument("--peak-exo-ctrl", type=float, default=0.05)
    p.add_argument("--out", default="results/milestone1_run.npz")
    args = p.parse_args()
    if args.steps <= 0:
        p.error("--steps must be positive")

    env = FrozenHumanWalkingEnv(
        session_dir=args.session, checkpoint=args.checkpoint,
        seed=args.seed, encoder_std=args.encoder_std,
        dropout_probability=args.dropout,
    )
    perception = BilateralEKFPerception(
        dt=env.control_dt, measurement_std=args.encoder_std,
    )
    controller = GaitBasedController(peak_exo_ctrl=args.peak_exo_ctrl)

    records = {k: [] for k in (
        "time", "measured_angle", "estimated_angle", "estimated_velocity",
        "true_angle", "true_velocity", "foot_force", "stance",
        "desired_exo_ctrl", "applied_exo_ctrl", "pelvis_height", "pelvis_x",
    )}
    ended_early = False
    try:
        observation = env.reset()
        perception.reset()
        for k in range(args.steps):
            # CRITICAL: the controller receives ONLY PerceptionState.
            estimated_state = perception.process(observation)
            desired_ctrl = controller.compute_action(estimated_state)
            truth_before = env.ground_truth_for_logging_only()
            records["time"].append(observation.time)
            records["measured_angle"].append(observation.ankle_angle.copy())
            records["estimated_angle"].append(estimated_state.joint_positions.copy())
            records["estimated_velocity"].append(estimated_state.joint_velocities.copy())
            records["true_angle"].append(truth_before["true_angle"])
            records["true_velocity"].append(truth_before["true_velocity"])
            records["foot_force"].append(observation.foot_force.copy())
            records["stance"].append(estimated_state.foot_contacts.copy())
            records["desired_exo_ctrl"].append(desired_ctrl.copy())

            observation, ended_early = env.step(desired_ctrl)
            records["applied_exo_ctrl"].append(env._last_ctrl.copy())
            truth_after = env.ground_truth_for_logging_only()
            records["pelvis_height"].append(truth_after["pelvis_height"])
            records["pelvis_x"].append(truth_after["pelvis_x"])
            if ended_early:
                break
    finally:
        env.close()

    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    arrays = {key: np.asarray(value) for key, value in records.items()}
    np.savez(out, dt=env.control_dt, seed=args.seed, ended_early=ended_early, **arrays)
    n = len(arrays["time"])
    speed = ((arrays["pelvis_x"][-1] - arrays["pelvis_x"][0]) /
             (n * env.control_dt)) if n else float("nan")
    print(f"steps: {n}/{args.steps} | dt: {env.control_dt:.4f} s")
    print(f"ended early: {ended_early} | mean speed: {speed:.3f} m/s")
    if n:
        print(f"min pelvis height: {arrays['pelvis_height'].min():.3f} m")
        print(f"exo ctrl range: [{arrays['applied_exo_ctrl'].min():.3f}, "
              f"{arrays['applied_exo_ctrl'].max():.3f}]")
    print(f"saved: {out.resolve()}")


if __name__ == "__main__":
    main()
