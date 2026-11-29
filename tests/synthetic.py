"""Synthetic sensor streams for unit tests (no MuJoCo, no MyoAssist)."""
import numpy as np

from src.common.sensors import SensorObservation

DT = 1.0 / 30.0


def walker(steps=300, period=1.1, seed=0, dropout=0.0, noise=0.03, delay=0):
    """Yield SensorObservation of a fake two-legged walker (legs half a cycle apart)."""
    rng = np.random.default_rng(seed)
    history = []
    for k in range(steps):
        t = k * DT
        phase = np.array([(t / period) % 1.0, (t / period + 0.5) % 1.0])
        angle = 0.15 * np.sin(2 * np.pi * phase) - 0.1 * np.sin(4 * np.pi * phase)
        stance = phase < 0.6
        force = np.where(stance, 700.0 * np.sin(np.pi * np.clip(phase / 0.6, 0, 1)) ** 0.5 + 20.0, 0.0)
        measured = angle + rng.normal(0, noise, 2)
        if dropout > 0:
            measured[rng.random(2) < dropout] = np.nan
        history.append((t, measured, force))
        sample_t, m, f = history[max(0, len(history) - 1 - delay)]
        yield SensorObservation(time=t, ankle_angle=m, foot_force=f,
                                previous_exo_command=[0.0, 0.0], sample_time=sample_t)
