"""Observation of the C3 (PPO) controller, built ONLY from a PerceptionState.

12 numbers per step (layout shared with the differentiable copy used to train P3 against C3,
src/training/surrogates.py; a unit test keeps the two identical):

    [0:2]   estimated ankle angle [R, L] / ANGLE_SCALE
    [2:4]   estimated ankle velocity [R, L] / VELOCITY_SCALE
    [4:6]   stance flags [R, L]  (1 = stance)
    [6:8]   seconds since stance onset / AGE_CAP_S (0 while in swing)
    [8:10]  seconds since swing onset  / AGE_CAP_S (0 while in stance)
    [10:12] the controller's own previous command / peak  in [-1, 0]

The two timers are the controller's own memory (derived from the stance labels it received),
so the PPO policy itself can stay a small feed-forward network.
"""
import numpy as np

from src.common.contract import STANCE
from src.common.types import PerceptionState

OBS_DIM = 12
ANGLE_SCALE = 0.3      # rad
VELOCITY_SCALE = 4.0   # rad/s
AGE_CAP_S = 1.5        # s
CLIP = 3.0


class PPOObservationBuilder:
    def __init__(self, dt: float, peak: float):
        if dt <= 0 or peak <= 0:
            raise ValueError("dt and peak must be positive")
        self.dt = float(dt)
        self.peak = float(peak)
        self.reset()

    def reset(self):
        self.stance_age = np.zeros(2)
        self.swing_age = np.zeros(2)
        self.prev_cmd = np.zeros(2)

    def build(self, state: PerceptionState) -> np.ndarray:
        theta = np.asarray(state.joint_positions, dtype=float)
        omega = np.asarray(state.joint_velocities, dtype=float)
        if theta.shape != (2,) or omega.shape != (2,) or not (np.all(np.isfinite(theta)) and np.all(np.isfinite(omega))):
            raise ValueError("PPO controller requires finite bilateral (2,) angle and velocity estimates")
        stance = np.asarray([p == STANCE for p in state.gait_phase], dtype=float)
        if stance.shape != (2,):
            raise ValueError("PPO controller requires two gait-phase labels")
        self.stance_age = np.where(stance > 0, np.minimum(self.stance_age + self.dt, AGE_CAP_S), 0.0)
        self.swing_age = np.where(stance > 0, 0.0, np.minimum(self.swing_age + self.dt, AGE_CAP_S))
        obs = np.concatenate([
            np.clip(theta / ANGLE_SCALE, -CLIP, CLIP),
            np.clip(omega / VELOCITY_SCALE, -CLIP, CLIP),
            stance,
            self.stance_age / AGE_CAP_S,
            self.swing_age / AGE_CAP_S,
            np.clip(self.prev_cmd / self.peak, -1.0, 0.0),
        ])
        return obs.astype(np.float32)

    def remember(self, command):
        self.prev_cmd = np.asarray(command, dtype=float).copy()


def action_to_command(action, peak: float) -> np.ndarray:
    """Policy action in [-1, 1]^2 -> exo ctrl in [-peak, 0]."""
    a = np.clip(np.asarray(action, dtype=float), -1.0, 1.0)
    return -peak * (a + 1.0) / 2.0
