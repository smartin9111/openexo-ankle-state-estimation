"""Pure numpy tests: no MyoAssist, MuJoCo or pretrained-policy needed."""
import unittest

import numpy as np

from src.common.sensors import SensorObservation
from src.controllers.gait_based import GaitBasedController
from src.environment.action_adapter import ExoActionAdapter
from src.perception.bilateral_ekf import BilateralEKFPerception


class TestMilestone1(unittest.TestCase):
    def test_shape_and_separation(self):
        observation = SensorObservation(
            time=0.0, ankle_angle=[0.2, -0.1],
            foot_force=[100.0, 0.0], previous_exo_command=[0.0, 0.0],
        )
        perception = BilateralEKFPerception(dt=1/30)
        controller = GaitBasedController(peak_exo_ctrl=0.05)
        state = perception.process(observation)
        self.assertEqual(state.joint_positions.shape, (2,))
        self.assertEqual(state.joint_velocities.shape, (2,))
        self.assertEqual(state.gait_phase, ("stance", "swing"))
        ctrl = controller.compute_action(state)
        self.assertLess(ctrl[0], 0)
        self.assertEqual(ctrl[1], 0.0)
        self.assertTrue(np.all(ctrl >= -0.05))

    def test_ekf_handles_encoder_dropout(self):
        perception = BilateralEKFPerception(dt=1/30)
        for angles in ([0.2, -0.1], [np.nan, 0.0], [0.3, np.nan]):
            state = perception.process(SensorObservation(
                time=0.0, ankle_angle=angles, foot_force=[200, 300],
                previous_exo_command=[0, 0],
            ))
            self.assertTrue(np.all(np.isfinite(state.joint_positions)))
            self.assertTrue(np.all(np.isfinite(state.joint_velocities)))

    def test_controller_depends_on_estimate(self):
        perception = BilateralEKFPerception(dt=1/30)
        state = perception.process(SensorObservation(
            time=0.0, ankle_angle=[0, 0], foot_force=[50, 50],
            previous_exo_command=[0, 0],
        ))
        controller = GaitBasedController()
        original = controller.compute_action(state)
        state.joint_velocities[:] = [4, 0]
        altered = controller.compute_action(state)
        self.assertLess(altered[0], original[0])
        self.assertEqual(altered[1], original[1])

    def test_saved_policy_action_conversion(self):
        np.testing.assert_allclose(
            ExoActionAdapter.to_policy_action([-0.05, 0.0]), [0.9, 1.0]
        )
        action = ExoActionAdapter.replace_exo_actions(np.ones(24), [-0.05, 0])
        np.testing.assert_allclose(action[:22], np.ones(22))
        np.testing.assert_allclose(action[22:], [0.9, 1.0], atol=1e-6)
        ExoActionAdapter.assert_applied([-0.05, 0], [-0.05001, 0])
        with self.assertRaises(RuntimeError):
            ExoActionAdapter.assert_applied([-0.05, 0], [0.0, 0])


if __name__ == "__main__":
    unittest.main()
