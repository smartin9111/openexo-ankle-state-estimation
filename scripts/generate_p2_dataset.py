"""Generate the training set of the P2 (TCN) perception from simulation rollouts.

Controller-independent by design: the exo is driven by random excitation
profiles (off / constant / smooth random / gait-like pulses that are NOT derived
from privileged information), and the sensor corruption (noise, dropout bursts,
delay) is randomised per episode. Targets are the clean TRUE ankle angle,
velocity and stance at the current time step, so the network learns to
compensate delay and bridge dropouts.

  --source sim        rollouts of the frozen human walking policy   (use for results)
  --source reference  open-loop replay of the MyoAssist reference gait (bootstrap/proxy)

  python scripts/generate_p2_dataset.py --source sim --session assets/walking_policy \
         --episodes 150 --out data/p2_dataset_sim.npz
"""
import argparse
import os
import sys
import time

if sys.platform.startswith("linux"):  # headless GL on Linux; macOS/Windows use the default (glfw)
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

import numpy as np


def sample_noise(rng):
    return dict(
        encoder_std=float(rng.uniform(0.0, 0.10)),
        force_noise_std=float(0.0 if rng.random() < 0.5 else rng.uniform(0.0, 40.0)),
        dropout_probability=float(0.0 if rng.random() < 0.4 else rng.uniform(0.0, 0.05)),
        dropout_burst_steps=int(rng.integers(1, 9)),
        delay_steps=int(rng.integers(0, 5)),
    )


def command_profile(rng, steps, dt):
    """(steps, 2) exo ctrl excitation in [-peak, 0]; no privileged information."""
    peak = float(rng.choice([0.05, 0.1, 0.2]))
    kind = rng.choice(["zero", "const", "smooth", "pulses"], p=[0.2, 0.2, 0.3, 0.3])
    t = np.arange(steps) * dt
    if kind == "zero":
        cmd = np.zeros((steps, 2))
    elif kind == "const":
        cmd = -rng.uniform(0, peak, size=(1, 2)) * np.ones((steps, 1))
    elif kind == "smooth":
        noise = rng.normal(size=(steps, 2))
        k = int(1.0 / dt)
        kernel = np.hanning(k)
        kernel /= kernel.sum()
        smooth = np.stack([np.convolve(noise[:, i], kernel, mode="same") for i in range(2)], axis=1)
        smooth = smooth / (np.std(smooth) + 1e-9)
        cmd = -np.clip(0.5 * smooth + 0.5, 0, 1) * peak
    else:  # gait-like pulses with random period and phase
        period = rng.uniform(0.9, 1.3)
        phase = rng.uniform(0, 2 * np.pi, size=2)
        duty = rng.uniform(0.3, 0.6)
        u = ((t[:, None] / period + phase[None, :] / (2 * np.pi)) % 1.0)
        cmd = -peak * (u < duty).astype(float) * np.sin(np.pi * u / duty).clip(0, 1)
    return np.clip(cmd, -peak, 0.0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", choices=("sim", "reference"), required=True)
    p.add_argument("--session")
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--reference", default="rl_train/reference_data/short_reference_gait.npz")
    p.add_argument("--segment", type=float, nargs=2, default=(0.0, 0.65),
                   help="reference source only: fraction of the trial to draw episodes from "
                        "(evaluation uses 0.7-1.0 so train and test never overlap)")
    p.add_argument("--episodes", type=int, default=120)
    p.add_argument("--steps", type=int, default=600)
    p.add_argument("--seed", type=int, default=1000, help="base seed (keep disjoint from evaluation seeds 0..N)")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    if args.source == "sim" and not args.session:
        p.error("--session is required for --source sim")

    if args.source == "sim":
        from src.environment.frozen_human import FrozenHumanWalkingEnv
        env = FrozenHumanWalkingEnv(session_dir=args.session, checkpoint=args.checkpoint, seed=args.seed)
    else:
        from src.environment.reference_gait_env import ReferenceGaitEnv
        env = ReferenceGaitEnv(args.reference, seed=args.seed, episode_steps=args.steps + 2,
                               segment=args.segment)

    E, T = args.episodes, args.steps
    angle = np.full((E, T, 2), np.nan)
    force = np.zeros((E, T, 2))
    cmd_in = np.zeros((E, T, 2))
    latency = np.zeros((E, T))
    true_angle = np.zeros((E, T, 2))
    true_vel = np.zeros((E, T, 2))
    true_force = np.zeros((E, T, 2))
    length = np.zeros(E, dtype=int)
    noise_log = []
    t0 = time.time()
    try:
        for e in range(E):
            rng = np.random.default_rng(args.seed + e)
            noise = sample_noise(rng)
            noise_log.append(noise)
            env.configure_sensors(**noise)
            profile = command_profile(rng, T, env.control_dt)
            obs = env.reset(seed=args.seed + e)
            for k in range(T):
                truth = env.ground_truth_for_logging_only()
                angle[e, k], force[e, k] = obs.ankle_angle, obs.foot_force
                cmd_in[e, k] = obs.previous_exo_command
                latency[e, k] = obs.time - obs.sample_time
                true_angle[e, k], true_vel[e, k] = truth["true_angle"], truth["true_velocity"]
                true_force[e, k] = truth["true_foot_force"]
                length[e] = k + 1
                obs, done = env.step(profile[k])
                if done:
                    break
            if (e + 1) % 10 == 0:
                print(f"episode {e + 1}/{E} ({time.time() - t0:.0f}s) mean length {length[:e + 1].mean():.0f}", flush=True)
    finally:
        env.close()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    np.savez_compressed(
        args.out, angle=angle, force=force, command=cmd_in, latency=latency, true_angle=true_angle,
        true_velocity=true_vel, true_force=true_force, length=length,
        dt=env.control_dt, source=args.source, noise=np.array([str(n) for n in noise_log]))
    print(f"saved {args.out}: {E} episodes, {int(length.sum())} steps, source={args.source}")


if __name__ == "__main__":
    main()
