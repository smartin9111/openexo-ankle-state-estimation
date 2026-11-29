"""Every registered perception x every registered controller, on synthetic sensor streams.

This is the contract test of the experiment matrix: whichever perception is
plugged in front of whichever controller, the pair must run, stay finite and
respect the actuator range. A new P or C only has to be added to its registry.
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

from src.common.contract import validate_state
from src.controllers.registry import CONTROLLER_NAMES, make_controller
from src.perception.registry import PERCEPTION_NAMES, make_perception
from tests.synthetic import DT, walker

HAS_TORCH = importlib.util.find_spec("torch") is not None
HAS_WEIGHTS = importlib.util.find_spec("src") is not None and (
    __import__("pathlib").Path(__file__).resolve().parents[1] / "data" / "p2_tcn.pt").exists()
PEAK = 0.1


HAS_SB3 = importlib.util.find_spec("stable_baselines3") is not None
_TMP = tempfile.TemporaryDirectory()
WEIGHTS = {}


def tearDownModule():
    _TMP.cleanup()


def _fixtures():
    """Random-initialised P3 and C3 weights: the matrix test checks plumbing, not quality."""
    if WEIGHTS or not HAS_TORCH:
        return WEIGHTS
    import torch

    from src.perception.tcn_model import GatedTCN, save_checkpoint
    torch.manual_seed(0)
    path = Path(_TMP.name) / "p3.pt"
    save_checkpoint(GatedTCN(hidden=8), path, {"kind": "control_aware", "trained_on": "sim", "dt": DT})
    WEIGHTS["p3"] = path
    if HAS_SB3:
        from tests.ppo_helpers import save_random_ppo
        WEIGHTS["c3"] = save_random_ppo(Path(_TMP.name) / "c3.zip", PEAK)
    return WEIGHTS


def perception_or_skip(name):
    if name == "p2_tcn" and not (HAS_TORCH and HAS_WEIGHTS):
        raise unittest.SkipTest("torch or data/p2_tcn.pt missing")
    if name == "p3_aware" and not HAS_TORCH:
        raise unittest.SkipTest("torch missing")
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return make_perception(name, dt=DT, p3_weights=_fixtures().get("p3"))


def controller(name):
    if name == "c3_ppo" and not (HAS_TORCH and HAS_SB3):
        raise unittest.SkipTest("stable_baselines3 missing")
    return make_controller(name, peak_exo_ctrl=PEAK, dt=DT, c3_weights=_fixtures().get("c3"))


class TestCrossMatrix(unittest.TestCase):
    def test_every_pair_runs_and_respects_the_contract(self):
        for pn in PERCEPTION_NAMES:
            for cn in CONTROLLER_NAMES:
                with self.subTest(perception=pn, controller=cn):
                    perception = perception_or_skip(pn)
                    ctrl = controller(cn)
                    perception.reset()
                    ctrl.reset()
                    commands = []
                    for obs in walker(steps=240, dropout=0.03, delay=2):
                        state = validate_state(perception.process(obs))
                        commands.append(np.asarray(ctrl.compute_action(state), dtype=float))
                    commands = np.array(commands)
                    self.assertEqual(commands.shape, (240, 2))
                    self.assertTrue(np.all(np.isfinite(commands)))
                    self.assertGreaterEqual(commands.min(), -PEAK - 1e-9)
                    self.assertLessEqual(commands.max(), 1e-12)
                    if cn == "c0_zero":
                        self.assertTrue(np.all(commands == 0.0))
                    elif pn != "p3_aware":  # (random-weight P3 may never report stance)
                        # assistance controllers must actually act on a walking signal
                        self.assertLess(commands.min(), -1e-4)

    def test_reset_makes_runs_repeatable(self):
        for pn in PERCEPTION_NAMES:
            for cn in CONTROLLER_NAMES:
                with self.subTest(perception=pn, controller=cn):
                    perception = perception_or_skip(pn)
                    ctrl = controller(cn)
                    runs = []
                    for _ in range(2):
                        perception.reset(), ctrl.reset()
                        runs.append(np.array([
                            ctrl.compute_action(perception.process(o)) for o in walker(steps=120, seed=3)]))
                    np.testing.assert_allclose(runs[0], runs[1], atol=1e-6)

    def test_unknown_names_fail_loudly(self):
        with self.assertRaises(KeyError):
            make_perception("nope", dt=DT)
        with self.assertRaises(KeyError):
            make_controller("nope")


if __name__ == "__main__":
    unittest.main()
