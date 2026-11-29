"""C3: PPO reinforcement-learning controller (inference side).

Input : ONLY a PerceptionState. Output: exo ctrl [right, left] in [-peak, 0].
The policy is trained by scripts/train_c3.py (src/training/exo_control_env.py defines the reward);
this module only loads it. A sidecar `<model>.json` stores the peak used in training: running with a
different peak would silently change the meaning of the policy's actions, so it is refused.
"""
import json
from pathlib import Path

import numpy as np

from src.common.types import PerceptionState
from src.controllers.base import BaseController
from src.controllers.ppo_features import PPOObservationBuilder, action_to_command


def sidecar_path(model_path) -> Path:
    p = Path(model_path)
    return p.with_suffix("") .with_suffix(".json") if p.suffix == ".zip" else Path(str(p) + ".json")


class PPOController(BaseController):
    def __init__(self, model_path, peak_exo_ctrl: float = None, dt: float = 1.0 / 30.0):
        from stable_baselines3 import PPO  # deferred: the numpy-only parts need no sb3

        path = Path(model_path)
        if not (path.exists() or Path(str(path) + ".zip").exists()):
            raise FileNotFoundError(
                f"C3 weights not found: {path}. Train them with scripts/train_c3.py (see README).")
        side = sidecar_path(path)
        meta = json.loads(side.read_text()) if side.exists() else {}
        trained_peak = meta.get("peak")
        if trained_peak is not None and peak_exo_ctrl is not None and abs(trained_peak - peak_exo_ctrl) > 1e-9:
            raise ValueError(
                f"C3 was trained with peak_exo_ctrl={trained_peak} but is used with {peak_exo_ctrl}; "
                "retrain it or run the experiment with the same --peak.")
        self.peak = float(trained_peak if trained_peak is not None else (peak_exo_ctrl or 0.05))
        self.meta = meta
        self.model = PPO.load(str(path), device="cpu")
        self.builder = PPOObservationBuilder(dt=dt, peak=self.peak)

    def reset(self):
        self.builder.reset()

    def compute_action(self, state: PerceptionState) -> np.ndarray:
        obs = self.builder.build(state)
        action, _ = self.model.predict(obs, deterministic=True)
        command = action_to_command(action, self.peak)
        self.builder.remember(command)
        return command
