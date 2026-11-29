import unittest

import numpy as np

from src.common.contract import labels_from_contacts
from src.common.types import PerceptionState
from src.controllers.impedance import AdaptiveImpedanceController

DT = 1.0 / 30.0


def state(angle, velocity, stance):
    contacts = np.asarray(stance, dtype=bool)
    return PerceptionState(joint_positions=np.asarray(angle, float), joint_velocities=np.asarray(velocity, float),
                           foot_contacts=contacts, gait_phase=labels_from_contacts(contacts))


def stance_cycle(controller, excursion, steps=18, velocity=1.0):
    """One stance phase: ankle dorsiflexes from 0 to `excursion` on the right leg; left in swing."""
    out = []
    for k in range(steps):
        angle = excursion * k / (steps - 1)
        out.append(controller.compute_action(state([angle, 0.0], [velocity, 0.0], [True, False])))
    return np.array(out)


class TestAdaptiveImpedance(unittest.TestCase):
    def test_zero_in_swing_and_within_range(self):
        c = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT)
        for _ in range(20):
            cmd = c.compute_action(state([0.3, 0.3], [2.0, 2.0], [False, False]))
            np.testing.assert_allclose(cmd, [0.0, 0.0], atol=1e-12)
        cmd = stance_cycle(c, 0.3)
        self.assertLessEqual(cmd.max(), 1e-12)
        self.assertGreaterEqual(cmd.min(), -0.1 - 1e-9)
        np.testing.assert_allclose(cmd[:, 1], 0.0, atol=1e-12)  # the swing leg is never driven

    def test_assistance_grows_with_dorsiflexion(self):
        c = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT, smoothing=0.0)
        cmd = stance_cycle(c, 0.25, velocity=0.0)[:, 0]  # pure spring term
        self.assertLess(cmd[-1], cmd[len(cmd) // 3])  # more negative = more plantarflexion assist
        self.assertAlmostEqual(cmd[0], 0.0, places=6)  # nothing at stance onset

    def test_depends_on_the_estimate(self):
        a = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT, smoothing=0.0)
        b = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT, smoothing=0.0)
        base = state([0.0, 0.0], [0.0, 0.0], [True, False])
        a.compute_action(base), b.compute_action(base)
        low = a.compute_action(state([0.05, 0.0], [0.5, 0.0], [True, False]))
        high = b.compute_action(state([0.20, 0.0], [0.5, 0.0], [True, False]))
        self.assertLess(high[0], low[0])
        fast = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT, smoothing=0.0)
        slow = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT, smoothing=0.0)
        fast.compute_action(base), slow.compute_action(base)
        self.assertLess(fast.compute_action(state([0.1, 0], [3.0, 0], [True, False]))[0],
                        slow.compute_action(state([0.1, 0], [0.0, 0], [True, False]))[0])

    def test_adapts_to_wearer_excursion(self):
        c = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT)
        k0 = c.stiffness()[0]
        for _ in range(8):  # small-excursion wearer: stiffness must rise so peak stays reachable
            stance_cycle(c, 0.08)
            c.compute_action(state([0.0, 0.0], [0.0, 0.0], [False, False]))  # stance offset adapts
        self.assertGreater(c.stiffness()[0], k0)
        c2 = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT)
        for _ in range(8):  # large-excursion wearer: stiffness must fall
            stance_cycle(c2, 0.40)
            c2.compute_action(state([0.0, 0.0], [0.0, 0.0], [False, False]))
        self.assertLess(c2.stiffness()[0], k0)

    def test_reset_clears_adaptation(self):
        c = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT)
        fresh = c.stiffness().copy()
        for _ in range(5):
            stance_cycle(c, 0.4)
            c.compute_action(state([0.0, 0.0], [0.0, 0.0], [False, False]))
        self.assertFalse(np.allclose(c.stiffness(), fresh))
        c.reset()
        np.testing.assert_allclose(c.stiffness(), fresh)

    def test_rejects_bad_input(self):
        c = AdaptiveImpedanceController(peak_exo_ctrl=0.1, dt=DT)
        with self.assertRaises(ValueError):
            c.compute_action(state([np.nan, 0.0], [0.0, 0.0], [True, True]))
        with self.assertRaises(ValueError):
            AdaptiveImpedanceController(peak_exo_ctrl=0.9)


if __name__ == "__main__":
    unittest.main()
