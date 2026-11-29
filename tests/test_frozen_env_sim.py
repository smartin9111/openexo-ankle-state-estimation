"""Integration test of the real environment (needs MyoAssist + a walking-policy session).

  OPENEXO_SESSION=/path/to/assets/walking_policy \
  MUJOCO_GL=egl PYTHONPATH=.:/path/to/this/project python -m unittest tests.test_frozen_env_sim

Run it from the MyoAssist clone (the saved config uses paths relative to it). Skipped when
OPENEXO_SESSION is not set.
"""
import os
import unittest

import numpy as np

SESSION = os.environ.get("OPENEXO_SESSION")


@unittest.skipUnless(SESSION, "set OPENEXO_SESSION to the walking-policy session folder")
class TestFrozenHumanEnv(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.environment.frozen_human import FrozenHumanWalkingEnv
        cls.env = FrozenHumanWalkingEnv(session_dir=SESSION, seed=0, delay_steps=2)

    @classmethod
    def tearDownClass(cls):
        cls.env.close()

    def rollout(self, seed, steps=15, cmd=(0.0, 0.0)):
        self.env.reset(seed=seed)
        out = []
        for _ in range(steps):
            _, done = self.env.step(np.array(cmd))
            out.append(self.env.ground_truth_for_logging_only()["true_angle"].copy())
            if done:
                break
        return np.array(out)

    def test_same_seed_is_bit_identical_even_after_other_episodes(self):
        a = self.rollout(3)
        self.rollout(9, cmd=(-0.05, -0.05))  # an episode in between must not leak state
        b = self.rollout(3)
        self.assertEqual(a.shape, b.shape)
        np.testing.assert_array_equal(a, b)

    def test_different_seeds_differ(self):
        a, b = self.rollout(1), self.rollout(2)
        n = min(len(a), len(b))
        self.assertFalse(np.allclose(a[:n], b[:n]))

    def test_exo_command_is_applied(self):
        self.env.reset(seed=1)
        self.env.step(np.array([-0.05, 0.0]))
        np.testing.assert_allclose(self.env._last_ctrl, [-0.05, 0.0], atol=0.005)

    def test_sensor_latency_is_visible_to_perception(self):
        self.env.configure_sensors(delay_steps=2)
        obs = self.env.reset(seed=1)
        for _ in range(4):
            obs, _ = self.env.step(np.zeros(2))
        self.assertAlmostEqual(obs.time - obs.sample_time, 2 * self.env.control_dt, places=6)
        self.env.configure_sensors(delay_steps=0)

    def test_ground_truth_and_render(self):
        self.env.reset(seed=1)
        truth = self.env.ground_truth_for_logging_only()
        for key in ("true_angle", "true_velocity", "true_foot_force", "human_effort", "plantarflexor_effort"):
            self.assertIn(key, truth)
        self.assertTrue(np.isfinite(truth["human_effort"]))
        frame = self.env.render_frame(160, 120)
        self.assertEqual(frame.shape, (120, 160, 3))


if __name__ == "__main__":
    unittest.main()
