"""Helpers for tests that need a PPO policy file without training one."""
import gymnasium as gym
import numpy as np
from gymnasium import spaces

from src.controllers.ppo_features import OBS_DIM


class _Spaces(gym.Env):
    observation_space = spaces.Box(-3.0, 3.0, shape=(OBS_DIM,), dtype=np.float32)
    action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        return np.zeros(OBS_DIM, dtype=np.float32), {}

    def step(self, action):
        return np.zeros(OBS_DIM, dtype=np.float32), 0.0, False, False, {}


def save_random_ppo(path, peak, seed=0):
    """Random-initialised SB3 PPO with the C3 spaces + sidecar JSON (plumbing tests only)."""
    import json
    from pathlib import Path

    from stable_baselines3 import PPO

    model = PPO("MlpPolicy", _Spaces(), seed=seed, device="cpu", n_steps=16, batch_size=16,
                policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64])))
    path = Path(path)
    model.save(str(path.with_suffix("")))
    path.with_suffix(".json").write_text(json.dumps({"peak": peak, "train_perception": "oracle"}))
    return path.with_suffix(".zip")
