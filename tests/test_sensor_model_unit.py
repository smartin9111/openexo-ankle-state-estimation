import unittest

import numpy as np

from src.environment.sensor_model import SensorCorruptor, SensorNoiseConfig


def run(config, seed=0, steps=40):
    c = SensorCorruptor(config, seed=seed)
    out = []
    for k in range(steps):
        out.append(c.corrupt(k * 0.1, [float(k), float(-k)], [100.0 + k, 200.0 + k], [0.0, 0.0]))
    return out


class TestSensorModel(unittest.TestCase):
    def test_default_stream_matches_the_original_implementation(self):
        """Pre-refactor FrozenHumanWalkingEnv: normal(0,std,2) then random(2) < p -> NaN."""
        cfg = SensorNoiseConfig(encoder_std=0.03, dropout_probability=0.2)
        got = run(cfg, seed=7)
        rng = np.random.default_rng(7)
        for k, obs in enumerate(got):
            angle = np.array([float(k), float(-k)]) + rng.normal(0.0, 0.03, size=2)
            angle[rng.random(2) < 0.2] = np.nan
            np.testing.assert_allclose(obs.ankle_angle, angle, equal_nan=True)

    def test_delay_returns_old_samples_with_timestamps(self):
        obs = run(SensorNoiseConfig(encoder_std=0.0, delay_steps=3))
        for k, o in enumerate(obs):
            src = max(0, k - 3)
            self.assertAlmostEqual(o.ankle_angle[0], float(src), places=9)
            self.assertAlmostEqual(o.foot_force[0], 100.0 + src, places=9)
            self.assertAlmostEqual(o.time - o.sample_time, 0.1 * (k - src), places=9)

    def test_dropout_bursts_have_the_configured_length(self):
        obs = run(SensorNoiseConfig(encoder_std=0.0, dropout_probability=0.1, dropout_burst_steps=4), seed=1, steps=600)
        gone = np.array([np.isnan(o.ankle_angle[0]) for o in obs])
        self.assertTrue(gone.any())
        edges = np.flatnonzero(np.diff(np.r_[0, gone.astype(int), 0]))
        lengths = edges[1::2] - edges[0::2]
        if gone[-1]:  # the last burst may be cut off by the end of the recording
            lengths = lengths[:-1]
        self.assertGreater(len(lengths), 0)
        self.assertTrue(np.all(lengths % 4 == 0))  # bursts of 4 (back-to-back bursts merge in multiples)

    def test_same_seed_same_stream_and_force_noise_is_clipped(self):
        cfg = SensorNoiseConfig(encoder_std=0.05, force_noise_std=500.0, dropout_probability=0.1)
        a, b = run(cfg, seed=3), run(cfg, seed=3)
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x.ankle_angle, y.ankle_angle)
            np.testing.assert_array_equal(x.foot_force, y.foot_force)
            self.assertTrue(np.all(x.foot_force >= 0))

    def test_validation(self):
        with self.assertRaises(ValueError):
            SensorNoiseConfig(dropout_probability=1.5)
        with self.assertRaises(ValueError):
            SensorNoiseConfig(delay_steps=-1)


if __name__ == "__main__":
    unittest.main()
