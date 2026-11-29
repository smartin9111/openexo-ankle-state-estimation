import importlib.util
import unittest
import warnings
from pathlib import Path

import numpy as np

from src.perception.tcn_features import N_FEATURES, FeatureStream, featurize_sequence
from tests.synthetic import DT, walker

HAS_TORCH = importlib.util.find_spec("torch") is not None
WEIGHTS = Path(__file__).resolve().parents[1] / "data" / "p2_tcn.pt"


def observations(**kw):
    return list(walker(**kw))


class TestFeatures(unittest.TestCase):
    def test_streaming_equals_sequence(self):
        obs = observations(steps=120, dropout=0.1, delay=2)
        angle = np.array([o.ankle_angle for o in obs])
        force = np.array([o.foot_force for o in obs])
        cmd = np.array([o.previous_exo_command for o in obs])
        lat = np.array([o.time - o.sample_time for o in obs])
        seq = featurize_sequence(angle, force, cmd, lat)
        stream = FeatureStream()
        for t, o in enumerate(obs):
            np.testing.assert_allclose(
                stream.step(o.ankle_angle, o.foot_force, o.previous_exo_command, o.time - o.sample_time), seq[t])
        self.assertEqual(seq.shape, (120, 2, N_FEATURES))
        self.assertTrue(np.all(np.isfinite(seq)))

    def test_dropout_is_held_flagged_and_aged(self):
        s = FeatureStream()
        s.step([0.1, 0.1], [0, 0], [0, 0])
        f = s.step([np.nan, 0.2], [0, 0], [0, 0])
        self.assertEqual(f[0, 1], 0.0)             # invalid flag
        self.assertAlmostEqual(f[0, 0] * 0.3, 0.1)  # last valid value held
        self.assertGreater(f[0, 2], 0.0)            # age grows
        self.assertEqual(f[1, 1], 1.0)


@unittest.skipUnless(HAS_TORCH and WEIGHTS.exists(), "torch or data/p2_tcn.pt missing")
class TestTCNPerception(unittest.TestCase):
    def make(self):
        from src.perception.tcn import TCNPerception
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return TCNPerception(dt=DT)

    def test_causal(self):
        """Changing a future sample must not change any past estimate."""
        obs = observations(steps=120)
        p1, p2 = self.make(), self.make()
        a = [p1.process(o).joint_positions.copy() for o in obs]
        altered = obs[:80] + [type(o)(time=o.time, ankle_angle=o.ankle_angle + 1.0, foot_force=o.foot_force,
                                      previous_exo_command=o.previous_exo_command, sample_time=o.sample_time)
                              for o in obs[80:]]
        b = [p2.process(o).joint_positions.copy() for o in altered]
        np.testing.assert_allclose(np.array(a[:80]), np.array(b[:80]), atol=1e-6)
        self.assertFalse(np.allclose(np.array(a[80:]), np.array(b[80:])))

    def test_survives_dropout_bursts_and_start_nan(self):
        p = self.make()
        obs = observations(steps=150, dropout=0.15)
        first = obs[0]
        obs[0] = type(first)(time=first.time, ankle_angle=[np.nan, np.nan], foot_force=first.foot_force,
                             previous_exo_command=first.previous_exo_command)
        for o in obs:
            s = p.process(o)
            self.assertTrue(np.all(np.isfinite(s.joint_positions)) and np.all(np.isfinite(s.joint_velocities)))

    def test_reset_is_clean(self):
        p = self.make()
        obs = observations(steps=100, seed=5)
        first = [p.process(o).joint_positions.copy() for o in obs]
        p.reset()
        second = [p.process(o).joint_positions.copy() for o in obs]
        np.testing.assert_allclose(np.array(first), np.array(second), atol=1e-6)

    def test_tracks_a_clean_walker_roughly(self):
        p = self.make()
        errs = []
        for k, o in enumerate(observations(steps=240, noise=0.0)):
            s = p.process(o)
            t = o.time
            phase = np.array([(t / 1.1) % 1.0, (t / 1.1 + 0.5) % 1.0])
            truth = 0.15 * np.sin(2 * np.pi * phase) - 0.1 * np.sin(4 * np.pi * phase)
            if k > 90:
                errs.append(np.abs(s.joint_positions - truth))
        # a loose sanity bound only (the synthetic walker is not the training distribution)
        self.assertLess(float(np.mean(errs)), 0.25)

    def test_missing_weights_message(self):
        from src.perception.tcn import TCNPerception
        with self.assertRaises(FileNotFoundError):
            TCNPerception(dt=DT, model_path="/nonexistent/p2.pt")


if __name__ == "__main__":
    unittest.main()
