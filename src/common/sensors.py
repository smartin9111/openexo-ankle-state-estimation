"""Sensor-facing contract for all perception algorithms (right leg, left leg).

All arrays have shape (2,) and order [right, left]. Values come ONLY from
simulated sensors or known previous actuator commands, never privileged joint
velocities or other MuJoCo ground truth.
"""
from dataclasses import dataclass

import numpy as np

SIDES = ("r", "l")


@dataclass(frozen=True)
class SensorObservation:
    time: float
    ankle_angle: np.ndarray  # simulated ankle encoders [rad], may contain NaN
    foot_force: np.ndarray  # foot + toe touch sensors [N]
    previous_exo_command: np.ndarray  # already applied MuJoCo ctrl [-1, 0]
    # Timestamp of the sensor sample (real sensor streams are time-stamped). Equal to
    # `time` when there is no latency; time - sample_time is the observable latency [s].
    sample_time: float = None

    def __post_init__(self):
        if self.sample_time is None:
            object.__setattr__(self, "sample_time", float(self.time))
        for name in ("ankle_angle", "foot_force", "previous_exo_command"):
            value = np.asarray(getattr(self, name), dtype=float).copy()
            if value.shape != (2,):
                raise ValueError(f"{name} must be [right, left], shape (2,); got {value.shape}")
            object.__setattr__(self, name, value)
