"""Sensor corruption shared by every environment: noise, dropout bursts, delay.

Environment-side only (it sees ground truth to corrupt it). Perception modules
and controllers never import this; they only receive the resulting
SensorObservation.
"""
from collections import deque
from dataclasses import asdict, dataclass, replace

import numpy as np

from src.common.sensors import SensorObservation


@dataclass(frozen=True)
class SensorNoiseConfig:
    encoder_std: float = 0.03          # ankle encoder white noise [rad]
    dropout_probability: float = 0.0   # probability that a dropout burst STARTS per sample/leg
    dropout_burst_steps: int = 1       # length of each dropout burst [control steps]
    force_noise_std: float = 0.0       # additive foot-force noise [N]
    delay_steps: int = 0               # sensor latency [control steps]

    def __post_init__(self):
        if not 0.0 <= self.dropout_probability <= 1.0:
            raise ValueError("dropout_probability must be between 0 and 1")
        if self.dropout_burst_steps < 1 or self.delay_steps < 0:
            raise ValueError("dropout_burst_steps must be >= 1 and delay_steps >= 0")
        if self.encoder_std < 0 or self.force_noise_std < 0:
            raise ValueError("noise standard deviations must be non-negative")

    def updated(self, **changes) -> "SensorNoiseConfig":
        return replace(self, **changes)

    def as_dict(self):
        return asdict(self)


class SensorCorruptor:
    """Turns true (angle, force) into a SensorObservation. Deterministic per seed."""

    def __init__(self, config: SensorNoiseConfig, seed: int = 0):
        self.config = config
        self.reset(seed)

    def reset(self, seed=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self._burst_left = np.zeros(2, dtype=int)
        self._history = deque()

    def corrupt(self, time, true_angle, true_force, previous_command) -> SensorObservation:
        c = self.config
        angle = np.asarray(true_angle, dtype=float).copy()
        force = np.asarray(true_force, dtype=float).copy()
        angle += self.rng.normal(0.0, c.encoder_std, size=2)
        if c.force_noise_std > 0:
            force = np.clip(force + self.rng.normal(0.0, c.force_noise_std, size=2), 0.0, None)
        if c.dropout_probability > 0:
            starts = (self._burst_left == 0) & (self.rng.random(2) < c.dropout_probability)
            self._burst_left = np.where(starts, c.dropout_burst_steps, self._burst_left)
        else:
            self.rng.random(2)  # keep the stream identical to the pre-burst implementation
        dropped = self._burst_left > 0
        self._burst_left = np.maximum(self._burst_left - 1, 0)
        angle[dropped] = np.nan

        # Latency: both sensors report the sample taken `delay_steps` steps ago
        # (the controller's own previous command is internal and not delayed).
        self._history.append((float(time), angle, force))
        while len(self._history) > c.delay_steps + 1:
            self._history.popleft()
        sample_time, angle_out, force_out = self._history[0]
        return SensorObservation(
            time=float(time), ankle_angle=angle_out, foot_force=force_out,
            previous_exo_command=previous_command, sample_time=sample_time,
        )
