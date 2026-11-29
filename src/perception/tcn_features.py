"""Sensor -> feature mapping of the P2 (TCN) perception. Pure numpy, no torch.

The SAME code turns a SensorObservation stream into network inputs during
training-data preparation and during live inference, so there is no train/test
skew in the preprocessing. Only sensor-side quantities are used:
simulated ankle encoders (may be NaN = dropout), foot/toe force sensors and the
known previous exo command. Never ground truth.

Per leg and time step the feature vector has N_FEATURES = 8 entries:
    0 last valid ankle angle / ANGLE_SCALE   (hold-last through dropouts)
    1 1.0 if the encoder sample is valid, else 0.0
    2 steps since the last valid sample / AGE_CAP
    3 own foot force, log-compressed
    4 contralateral foot force, log-compressed
    5 previous exo command / CMD_SCALE
    6 side indicator (0 = right, 1 = left)
    7 sensor latency = time - sample_time (time-stamped samples) / LATENCY_SCALE
"""
import numpy as np

N_FEATURES = 8
ANGLE_SCALE = 0.3      # rad   (ankle range is about +-0.3 rad in walking)
VELOCITY_SCALE = 4.0   # rad/s (network output scale for the velocity)
FORCE_LOG_SCALE = 7.0  # log1p(1100 N) ~ 7
CMD_SCALE = 0.5        # exo ctrl range of the PPO adapter is [-0.5, 0]
AGE_CAP = 30
LATENCY_SCALE = 0.2    # s (4 control steps at 30 Hz is 0.133 s)


# Groups of input channels that P3 can switch on/off with a learnable gate. The side indicator and
# the latency feature are never gated (they are not "sensor information", just context).
FEATURE_GROUPS = {
    "ankle_encoder": (0, 1, 2),
    "foot_force_own": (3,),
    "foot_force_contra": (4,),
    "exo_command": (5,),
}


def _force_feature(force):
    f = np.nan_to_num(np.asarray(force, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    return np.log1p(np.clip(f, 0.0, None)) / FORCE_LOG_SCALE


class FeatureStream:
    """Causal, stateful feature extractor for the two legs [right, left]."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.last = np.zeros(2)
        self.age = np.full(2, float(AGE_CAP))

    def step(self, angle, force, command, latency=0.0) -> np.ndarray:
        angle = np.asarray(angle, dtype=float)
        valid = np.isfinite(angle)
        self.last = np.where(valid, angle, self.last)
        self.age = np.where(valid, 0.0, np.minimum(self.age + 1.0, AGE_CAP))
        f = _force_feature(force)
        cmd = np.nan_to_num(np.asarray(command, dtype=float))
        lat = float(np.clip(latency, 0.0, 1.0)) / LATENCY_SCALE
        out = np.zeros((2, N_FEATURES))
        for i in range(2):
            out[i] = (
                self.last[i] / ANGLE_SCALE, float(valid[i]), self.age[i] / AGE_CAP,
                f[i], f[1 - i], cmd[i] / CMD_SCALE, float(i), lat,
            )
        return out


def featurize_sequence(angle, force, command, latency=None) -> np.ndarray:
    """(T, 2) raw sensor sequences (+ optional (T,) latency [s]) -> (T, 2, N_FEATURES),
    identical to streaming."""
    angle, force, command = (np.asarray(a, dtype=float) for a in (angle, force, command))
    latency = np.zeros(len(angle)) if latency is None else np.asarray(latency, dtype=float)
    stream = FeatureStream()
    return np.stack([stream.step(angle[t], force[t], command[t], latency[t]) for t in range(len(angle))])
