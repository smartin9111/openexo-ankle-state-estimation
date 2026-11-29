"""C2: adaptive ankle impedance controller (plantarflexion assistance).

Input : ONLY a PerceptionState (estimated ankle angle/velocity + stance labels).
Output: applied MuJoCo actuator ctrl [right, left], each in [-peak, 0].
It knows nothing about sensors, EKFs, networks or the simulator.

Idea (after online adaptive impedance control, e.g. Janna et al. 2024): during
stance the exo behaves like a one-sided spring-damper around an equilibrium
angle theta0,

    tau = K * max(theta - theta0, 0) + B * max(omega, 0)         (resists dorsiflexion)

so assistance grows while the shank rolls over the foot and vanishes as soon as
the ankle plantarflexes (push-off), without any gait-phase template. The exo can
only push in one direction (ctrl in [-1, 0]); the output is therefore rectified.

The parameters adapt online to the wearer, from the estimated joint state only:
  * theta0 tracks the ankle angle at stance onset (slow EMA)
  * K is scaled every stride so the commanded peak matches the target peak
    for the wearer's *observed* dorsiflexion excursion (EMA of per-stride peak).
Estimation errors therefore directly change the stiffness and the command, which
is exactly the coupling the perception/controller comparison needs.

This is a research baseline, not an optimized biomechanical controller.
"""
import numpy as np

from src.common.contract import STANCE
from src.common.types import PerceptionState
from src.controllers.base import BaseController


class AdaptiveImpedanceController(BaseController):
    def __init__(
        self,
        peak_exo_ctrl: float = 0.05,
        dt: float = 1.0 / 30.0,
        damping_time: float = 0.03,
        excursion_init: float = 0.20,
        adapt_rate: float = 0.3,
        theta0_rate: float = 0.3,
        smoothing: float = 0.5,
        min_excursion: float = 0.05,
    ):
        if not (0.0 <= peak_exo_ctrl <= 0.5):
            raise ValueError("peak_exo_ctrl must be in [0, 0.5] for this PPO adapter")
        if dt <= 0:
            raise ValueError("dt must be positive")
        self.peak = float(peak_exo_ctrl)
        self.dt = float(dt)
        self.damping_time = float(damping_time)
        self.excursion_init = float(excursion_init)
        self.adapt_rate = float(adapt_rate)
        self.theta0_rate = float(theta0_rate)
        self.smoothing = float(smoothing)
        self.min_excursion = float(min_excursion)
        self.reset()

    def reset(self):
        self.theta0 = np.zeros(2)
        self.excursion = np.full(2, self.excursion_init)
        self._prev_stance = np.zeros(2, dtype=bool)
        self._stride_peak = np.zeros(2)
        self._output = np.zeros(2)
        self._initialised = False

    # impedance parameters implied by the current adaptation state
    def stiffness(self):
        """K so that K * excursion = peak  [ctrl units / rad]."""
        return self.peak / np.maximum(self.excursion, self.min_excursion)

    def damping(self):
        """B [ctrl units / (rad/s)] = K * damping_time (a velocity-proportional term)."""
        return self.stiffness() * self.damping_time

    def compute_action(self, state: PerceptionState) -> np.ndarray:
        theta = np.asarray(state.joint_positions, dtype=float)
        omega = np.asarray(state.joint_velocities, dtype=float)
        if theta.shape != (2,) or omega.shape != (2,):
            raise ValueError("controller requires bilateral (2,) angle and velocity estimates")
        if not (np.all(np.isfinite(theta)) and np.all(np.isfinite(omega))):
            raise ValueError("controller requires finite estimates")
        if len(state.gait_phase) != 2:
            raise ValueError("controller requires two gait-phase labels")
        stance = np.asarray([p == STANCE for p in state.gait_phase])

        if not self._initialised:
            self.theta0 = theta.copy()
            self._initialised = True

        onset = stance & ~self._prev_stance
        offset = ~stance & self._prev_stance
        # Stance onset: re-anchor the equilibrium angle (slow EMA) and start a stride.
        self.theta0 = np.where(
            onset, (1 - self.theta0_rate) * self.theta0 + self.theta0_rate * theta, self.theta0)
        self._stride_peak = np.where(onset, 0.0, self._stride_peak)
        # Stance offset: adapt the wearer's excursion from the stride that just ended.
        observed = np.maximum(self._stride_peak, self.min_excursion)
        self.excursion = np.where(
            offset, (1 - self.adapt_rate) * self.excursion + self.adapt_rate * observed,
            self.excursion)
        self._prev_stance = stance

        deflection = np.maximum(theta - self.theta0, 0.0)
        self._stride_peak = np.where(
            stance, np.maximum(self._stride_peak, deflection), self._stride_peak)
        tau = self.stiffness() * deflection + self.damping() * np.maximum(omega, 0.0)
        target = -np.clip(tau, 0.0, self.peak) * stance.astype(float)
        self._output = (self.smoothing * self._output + (1 - self.smoothing) * target)
        return np.clip(self._output, -self.peak, 0.0)
