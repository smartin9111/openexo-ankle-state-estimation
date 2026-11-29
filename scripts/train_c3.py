"""Train the C3 PPO exoskeleton controller with the frozen human in the loop.

  python scripts/train_c3.py --session assets/walking_policy --perception oracle \
      --timesteps 2000000 --n-envs 8 --vec subproc --peak 0.1 --out results/<run>/weights/c3_ppo.zip

--perception selects what produces the PerceptionState during training:
  oracle     ground-truth state (one PPO for every perception in the matrix, "train clean, test on estimates")
  p1_ekf / p2_tcn / p3_aware   the policy is trained on that perception's estimates ("one PPO per perception");
             p3_aware needs --p2-weights <weights/p3_c3_ppo.pt>;
             run once per perception and pass --c3-weights-pattern to run_matrix.py
Sensor noise, dropout and delay are randomised per episode over --conditions.
Needs the real simulator, so run it from the MyoAssist clone (like every sim script).
"""
import argparse
import json
import os
import sys
import time
from functools import partial
from pathlib import Path

if sys.platform.startswith("linux"):
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

import numpy as np

CONDITIONS_DEFAULT = "nominal,noisy,dropout,delay"


def build_env(rank, args):
    """Top-level (picklable) factory so SubprocVecEnv works with spawn (macOS) and fork (Linux)."""
    from stable_baselines3.common.monitor import Monitor

    from scripts.run_matrix import CONDITIONS
    from src.environment.frozen_human import FrozenHumanWalkingEnv
    from src.evaluation.references import OraclePerception
    from src.perception.registry import make_perception
    from src.training.exo_control_env import ExoControlEnv

    def env_factory():
        return FrozenHumanWalkingEnv(session_dir=args["session"], checkpoint=args["checkpoint"], seed=rank)

    def perception_factory(env):
        if args["perception"] == "oracle":
            return OraclePerception(env)
        # P2 reads model_path, P3 reads p3_weights; both come from --p2-weights (the perception's checkpoint)
        return make_perception(args["perception"], dt=env.control_dt, model_path=args["p2_weights"],
                               p3_weights=args["p2_weights"])

    conditions = {c: CONDITIONS[c] for c in args["conditions"].split(",")}
    env = ExoControlEnv(env_factory, perception_factory, peak=args["peak"], conditions=conditions,
                        episode_steps=args["episode_steps"], effort_scale=args["effort_scale"],
                        exo_penalty=args["exo_penalty"], fall_penalty=args["fall_penalty"],
                        reward=args["reward"], plantarflexor_scale=args["plantarflexor_scale"],
                        pf_weight=args["pf_weight"], smooth_penalty=args["smooth_penalty"],
                        alive_bonus=args["alive_bonus"], ekf_tuned=args["ekf_tuned"],
                        seed_base=10_000 + 1_000 * rank + args["seed"] * 100_000)
    return Monitor(env)


def calibrate_effort_scale(args):
    """Mean (total, plantarflexor) human effort per step with the exo OFF, so each reward term is about
    -1 per step without help."""
    from src.environment.frozen_human import FrozenHumanWalkingEnv

    env = FrozenHumanWalkingEnv(session_dir=args["session"], checkpoint=args["checkpoint"], seed=0)
    values, pf_values = [], []
    try:
        for seed in range(3):
            env.reset(seed=seed)
            for _ in range(120):
                _, done = env.step(np.zeros(2))
                truth = env.ground_truth_for_logging_only()
                values.append(truth["human_effort"])
                pf_values.append(truth["plantarflexor_effort"])
                if done:
                    break
    finally:
        env.close()
    return float(np.mean(values)), float(np.mean(pf_values))


def evaluate(model, args, episodes=3, steps=150):
    """Exo off vs the trained policy on the SAME seeds; prints the effort change."""
    out = {}
    for label, use_policy in (("exo_off", False), ("policy", True)):
        env = build_env(0, {**args, "episode_steps": steps}).unwrapped
        efforts, pf_efforts = [], []
        try:
            for seed in range(episodes):
                obs, _ = env.reset(seed=500 + seed, options={"condition": "nominal"})
                for _ in range(steps):
                    action = model.predict(obs, deterministic=True)[0] if use_policy else np.full(2, -1.0)
                    obs, _, terminated, truncated, info = env.step(action)
                    efforts.append(info["effort"])
                    pf_efforts.append(info["plantarflexor_effort"])
                    if terminated or truncated:
                        break
        finally:
            env.close()
        out[label] = float(np.mean(efforts))
        out[label + "_plantarflexor"] = float(np.nanmean(pf_efforts))
    out["change_pct"] = 100.0 * (out["policy"] - out["exo_off"]) / out["exo_off"]
    out["plantarflexor_change_pct"] = (100.0 * (out["policy_plantarflexor"] - out["exo_off_plantarflexor"])
                                       / out["exo_off_plantarflexor"])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--session", required=True)
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--perception", default="oracle", choices=("oracle", "p1_ekf", "p1_ekf_v2", "p2_tcn", "p3_aware"))
    p.add_argument("--p2-weights", default=None,
                   help="checkpoint of the perception to train on (P2 weights, or a P3 file for --perception p3_aware)")
    p.add_argument("--peak", type=float, default=0.05)
    p.add_argument("--timesteps", type=int, default=1_000_000)
    p.add_argument("--n-envs", type=int, default=1)
    p.add_argument("--vec", choices=("dummy", "subproc"), default="dummy",
                   help="subproc runs one simulator per CPU core (use on UCloud)")
    p.add_argument("--n-steps", type=int, default=512, help="rollout length per env between updates")
    p.add_argument("--batch-size", type=int, default=256)
    p.add_argument("--lr", type=float, default=3e-4)
    p.add_argument("--episode-steps", type=int, default=300)
    p.add_argument("--conditions", default=CONDITIONS_DEFAULT)
    p.add_argument("--effort-scale", default="auto")
    p.add_argument("--reward", choices=("total", "plantarflexor", "mix"), default="mix",
                   help="effort term: all muscles, plantarflexors only, or a weighted mix (default)")
    p.add_argument("--pf-weight", type=float, default=0.5, help="weight of the plantarflexor term in --reward mix")
    p.add_argument("--alive-bonus", type=float, default=1.0,
                   help="constant added every step (1.0 = walking without help is worth ~0). Needed: with "
                        "an all-negative reward the agent learns to fall early")
    p.add_argument("--smooth-penalty", type=float, default=0.0,
                   help="penalty on |cmd - previous cmd| / peak (0 = off)")
    p.add_argument("--exo-penalty", type=float, default=0.05)
    p.add_argument("--fall-penalty", type=float, default=5.0)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--ekf-tuned", action="store_true",
                   help="--perception p1_ekf: EKF measurement std = true encoder noise of each episode's condition")
    p.add_argument("--no-eval", action="store_true")
    p.add_argument("--out", required=True, help="where to write the policy (.zip) + sidecar .json")
    a = p.parse_args()

    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv, VecNormalize

    args = vars(a).copy()
    t0 = time.time()
    if a.effort_scale == "auto":
        args["effort_scale"], args["plantarflexor_scale"] = calibrate_effort_scale(args)
    else:
        args["effort_scale"] = args["plantarflexor_scale"] = float(a.effort_scale)
    print(f"reward={a.reward}; scales (mean effort per step, exo off): total {args['effort_scale']:.3f}, "
          f"plantarflexor {args['plantarflexor_scale']:.3f}", flush=True)

    fns = [partial(build_env, rank, args) for rank in range(a.n_envs)]
    venv = SubprocVecEnv(fns) if a.vec == "subproc" and a.n_envs > 1 else DummyVecEnv(fns)
    venv = VecNormalize(venv, norm_obs=False, norm_reward=True)
    model = PPO("MlpPolicy", venv, n_steps=a.n_steps, batch_size=a.batch_size, learning_rate=a.lr,
                gamma=0.99, gae_lambda=0.95, ent_coef=0.0, seed=a.seed, device="cpu", verbose=1,
                policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64])))
    model.learn(total_timesteps=a.timesteps)
    venv.close()

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(out.with_suffix("")))
    meta = {"peak": a.peak, "train_perception": a.perception, "timesteps": a.timesteps, "n_envs": a.n_envs,
            "effort_scale": args["effort_scale"], "plantarflexor_scale": args["plantarflexor_scale"],
            "reward": a.reward, "pf_weight": a.pf_weight, "smooth_penalty": a.smooth_penalty, "alive_bonus": a.alive_bonus, "exo_penalty": a.exo_penalty, "fall_penalty": a.fall_penalty,
            "conditions": a.conditions, "episode_steps": a.episode_steps, "seed": a.seed, "ekf_tuned": a.ekf_tuned,
            "session": str(a.session), "train_seconds": round(time.time() - t0, 1)}
    if not a.no_eval:
        meta["check"] = evaluate(model, args)
        print("sanity check (same seeds):", meta["check"])
    out.with_suffix(".json").write_text(json.dumps(meta, indent=2))
    print(f"saved {out.with_suffix('.zip')} ({meta['train_seconds']} s)")


if __name__ == "__main__":
    main()
