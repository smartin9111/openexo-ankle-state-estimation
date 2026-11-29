"""First C1 controller: conservative, stance-gated ankle assistance.

Input: only PerceptionState. Output: applied MuJoCo actuator ctrl [right, left].
No references to raw sensors, EKF internals, policy or simulation objects.
This is a baseline for integration, NOT an optimized biomechanical controller.
"""
import numpy as np

from src.common.types import PerceptionState
from src.controllers.base import BaseController


class GaitBasedController(BaseController):
    def __init__(self, peak_exo_ctrl: float = 0.05,
                 velocity_reference: float = 4.0):
        if not (0.0 <= peak_exo_ctrl <= 0.5):
            raise ValueError("peak_exo_ctrl must be in [0, 0.5] for this PPO adapter")
        if velocity_reference <= 0:
            raise ValueError("velocity_reference must be positive")
        self.peak = float(peak_exo_ctrl)
        self.velocity_reference = float(velocity_reference)

    def compute_action(self, state: PerceptionState) -> np.ndarray:
        velocity = np.asarray(state.joint_velocities, dtype=float)
        if velocity.shape != (2,) or not np.all(np.isfinite(velocity)):
            raise ValueError("controller requires finite bilateral estimated velocities")
        if len(state.gait_phase) != 2:
            raise ValueError("controller requires two gait-phase labels")
        stance = np.asarray([phase == "stance" for phase in state.gait_phase])
        # Modulate assistance using *estimated* velocity: EKF must actually
        # influence controller output, rather than simply passing through contact.
        gain = 0.4 + 0.6 * np.clip(np.abs(velocity) / self.velocity_reference, 0, 1)
        return -self.peak * stance.astype(float) * gain
