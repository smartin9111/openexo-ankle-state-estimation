"""C3 (PPO controller) and P3 (control-aware TCN) plumbing: no simulator needed."""
import importlib.util
import tempfile
import unittest
import warnings
from pathlib import Path

import numpy as np

from src.common.types import PerceptionState
from src.controllers.ppo_features import OBS_DIM, PPOObservationBuilder, action_to_command
from tests.synthetic import DT, walker

HAS_TORCH = importlib.util.find_spec("torch") is not None
HAS_SB3 = importlib.util.find_spec("stable_baselines3") is not None
PEAK = 0.1


def state(theta, omega, stance):
    return PerceptionState(joint_positions=np.array(theta, float), joint_velocities=np.array(omega, float),
                           muscle_activations=None, foot_contacts=np.array(stance, bool),
                           gait_phase=tuple("stance" if s else "swing" for s in stance))


class TestObservationBuilder(unittest.TestCase):
    def test_layout_and_timers(self):
        b = PPOObservationBuilder(dt=DT, peak=PEAK)
        o1 = b.build(state([0.15, -0.3], [2.0, 0.0], [True, False]))
        self.assertEqual(o1.shape, (OBS_DIM,))
        np.testing.assert_allclose(o1[0:2], [0.5, -1.0], atol=1e-6)
        np.testing.assert_allclose(o1[4:6], [1.0, 0.0])
        o2 = b.build(state([0.15, -0.3], [2.0, 0.0], [True, False]))
        self.assertGreater(o2[6], o1[6])            # stance timer of the right leg grows
        self.assertEqual(o2[7], 0.0)                # left leg is in swing
        self.assertGreater(o2[9], o1[9])            # swing timer of the left leg grows
        b.remember(np.array([-PEAK, -PEAK / 2]))
        np.testing.assert_allclose(b.build(state([0, 0], [0, 0], [True, True]))[10:12], [-1.0, -0.5])

    def test_rejects_bad_state(self):
        b = PPOObservationBuilder(dt=DT, peak=PEAK)
        with self.assertRaises(ValueError):
            b.build(state([np.nan, 0], [0, 0], [True, True]))

    def test_action_mapping(self):
        np.testing.assert_allclose(action_to_command([-1, 1], PEAK), [0.0, -PEAK])
        np.testing.assert_allclose(action_to_command([5, -5], PEAK), [-PEAK, 0.0])


@unittest.skipUnless(HAS_SB3, "stable_baselines3 missing")
class TestPPOController(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        from tests.ppo_helpers import save_random_ppo
        self.path = save_random_ppo(Path(self.tmp.name) / "c3.zip", PEAK)

    def tearDown(self):
        self.tmp.cleanup()

    def test_range_repeatability_and_reset(self):
        from src.controllers.registry import make_controller
        c = make_controller("c3_ppo", peak_exo_ctrl=PEAK, dt=DT, c3_weights=self.path)
        runs = []
        for _ in range(2):
            c.reset()
            cmds = []
            for o in walker(steps=90):
                est = state([0.1 * np.sin(o.time * 6)] * 2, [0.5, 0.5], [o.foot_force[0] > 10, o.foot_force[1] > 10])
                cmds.append(c.compute_action(est))
            runs.append(np.array(cmds))
        np.testing.assert_allclose(runs[0], runs[1], atol=1e-7)
        self.assertGreaterEqual(runs[0].min(), -PEAK - 1e-9)
        self.assertLessEqual(runs[0].max(), 1e-12)

    def test_errors(self):
        from src.controllers.ppo import PPOController
        from src.controllers.registry import make_controller
        with self.assertRaises(ValueError):
            make_controller("c3_ppo", peak_exo_ctrl=PEAK)            # no weights given
        with self.assertRaises(ValueError):
            PPOController(self.path, peak_exo_ctrl=0.2)               # trained for another peak
        with self.assertRaises(FileNotFoundError):
            PPOController(Path(self.tmp.name) / "missing.zip", peak_exo_ctrl=PEAK)


@unittest.skipUnless(HAS_TORCH, "torch missing")
class TestSurrogates(unittest.TestCase):
    def _data(self, steps=200):
        import torch

        from src.training.tcn_data import _timers
        theta, omega, stance = [], [], []
        for o in walker(steps=steps):
            t = o.time
            theta.append([0.12 * np.sin(5 * t), 0.12 * np.sin(5 * t + 3)])
            omega.append([0.6 * np.cos(5 * t), 0.6 * np.cos(5 * t + 3)])
            stance.append(o.foot_force > 10)
        theta, omega, stance = np.array(theta), np.array(omega), np.array(stance)
        sa, wa = _timers(stance, DT)
        return theta, omega, stance, sa, wa, torch

    def _aux(self, torch, sa, wa, prev, theta0=None):
        n = len(sa)
        aux = np.concatenate([sa, wa, prev, np.zeros((n, 2)) if theta0 is None else theta0], axis=1)
        return torch.from_numpy(aux[None].astype(np.float32))

    def test_c1_surrogate_equals_controller(self):
        from src.controllers.gait_based import GaitBasedController
        from src.training.surrogates import C1Surrogate
        theta, omega, stance, sa, wa, torch = self._data()
        c = GaitBasedController(peak_exo_ctrl=PEAK)
        ref = np.array([c.compute_action(state(t, w, s)) for t, w, s in zip(theta, omega, stance)])
        out = C1Surrogate(PEAK)(torch.from_numpy(theta.T[None]), torch.from_numpy(omega.T[None]),
                                torch.from_numpy(stance.T[None].astype(float)), self._aux(torch, sa, wa, ref * 0))
        np.testing.assert_allclose(out[0].numpy().T, ref, atol=1e-6)

    def test_c2_surrogate_properties_and_gradient(self):
        from src.training.surrogates import C2Surrogate
        theta, omega, stance, sa, wa, torch = self._data()
        th = torch.from_numpy(theta.T[None]).requires_grad_(True)
        out = C2Surrogate(PEAK)(th, torch.from_numpy(omega.T[None]),
                                torch.from_numpy(stance.T[None].astype(float)), self._aux(torch, sa, wa, theta * 0))
        o = out[0].detach().numpy().T
        self.assertTrue(np.all(o[~stance] == 0.0))
        self.assertGreaterEqual(o.min(), -PEAK - 1e-9)
        self.assertLessEqual(o.max(), 1e-12)
        self.assertLess(o.min(), -1e-4)
        out.sum().backward()
        self.assertGreater(float(th.grad.abs().sum()), 0.0)

    @unittest.skipUnless(HAS_SB3, "stable_baselines3 missing")
    def test_c3_surrogate_equals_ppo_controller(self):
        from src.controllers.ppo import PPOController
        from src.training.surrogates import C3Surrogate
        from tests.ppo_helpers import save_random_ppo
        theta, omega, stance, sa, wa, torch = self._data()
        with tempfile.TemporaryDirectory() as tmp:
            path = save_random_ppo(Path(tmp) / "c3.zip", PEAK)
            ctrl = PPOController(path, peak_exo_ctrl=PEAK, dt=DT)
            cmds = np.array([ctrl.compute_action(state(t, w, s)) for t, w, s in zip(theta, omega, stance)])
            prev = np.vstack([np.zeros((1, 2)), cmds[:-1]])   # the controller's own previous command
            sur = C3Surrogate(path, PEAK)
            th = torch.from_numpy(theta.T[None].astype(np.float32))
            out = sur(th, torch.from_numpy(omega.T[None].astype(np.float32)),
                      torch.from_numpy(stance.T[None].astype(np.float32)), self._aux(torch, sa, wa, prev))
        np.testing.assert_allclose(out[0].numpy().T, cmds, atol=1e-5)


@unittest.skipUnless(HAS_TORCH, "torch missing")
class TestGatedTCN(unittest.TestCase):
    def test_gates_and_checkpoint_roundtrip(self):
        import torch

        from src.perception.tcn_model import GatedTCN, load_checkpoint, save_checkpoint
        torch.manual_seed(0)
        m = GatedTCN(hidden=8)
        self.assertTrue(torch.all((m.gates() > 0) & (m.gates() < 1)))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "g.pt"
            save_checkpoint(m, path, {"kind": "control_aware"})
            m2, meta = load_checkpoint(path)
        self.assertEqual(type(m2).__name__, "GatedTCN")
        x = torch.randn(2, 8, 80)
        np.testing.assert_allclose(m(x).detach().numpy(), m2(x).detach().numpy(), atol=1e-6)

    def test_closed_gate_removes_group_influence(self):
        import torch

        from src.perception.tcn_features import FEATURE_GROUPS
        from src.perception.tcn_model import GatedTCN
        m = GatedTCN(hidden=8)
        names = list(FEATURE_GROUPS)
        with torch.no_grad():
            m.gate_logits[names.index("exo_command")] = -50.0
        x = torch.randn(1, 8, 80)
        y = x.clone()
        y[:, 5] += 3.0                                # change the exo-command channel only
        np.testing.assert_allclose(m(x).detach().numpy(), m(y).detach().numpy(), atol=1e-6)
        z = x.clone()
        z[:, 0] += 3.0                                # an open group still matters
        self.assertGreater(float((m(x) - m(z)).abs().max().detach()), 1e-4)

    def test_kind_mismatch_is_rejected(self):
        import torch

        from src.perception.tcn import TCNPerception
        from src.perception.tcn_model import GatedTCN, save_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "g.pt"
            save_checkpoint(GatedTCN(hidden=8), path, {"kind": "control_aware", "trained_on": "sim", "dt": DT})
            with self.assertRaises(ValueError):
                TCNPerception(dt=DT, model_path=path)                     # P2 must not load P3 weights
            from src.perception.registry import make_perception
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p3 = make_perception("p3_aware", dt=DT, p3_weights=path)
            self.assertEqual(type(p3).__module__, "src.perception.p3_aware")
            self.assertEqual(p3.trained_for, None)       # checkpoint saved without controller metadata
            self.assertEqual(p3.gates(), {})
            st = None
            for o in walker(steps=70):
                st = p3.process(o)
            self.assertEqual(np.asarray(st.joint_positions).shape, (2,))
            with self.assertRaises(ValueError):
                make_perception("p3_aware", dt=DT)
            from src.perception.p3_aware import ControlAwarePerception
            from src.perception.tcn_model import TCN
            plain = Path(tmp) / "plain.pt"
            save_checkpoint(TCN(hidden=8), plain, {"kind": "plain", "trained_on": "sim", "dt": DT})
            with self.assertRaises(ValueError):
                ControlAwarePerception(dt=DT, model_path=plain)         # P3 must not load P2 weights
        del torch


@unittest.skipUnless(HAS_TORCH, "torch missing")
class TestTrainP3Script(unittest.TestCase):
    def test_runs_end_to_end_on_tiny_dataset(self):
        import subprocess
        import sys

        root = Path(__file__).resolve().parents[1]
        data = root / "data" / "p2_dataset_reference.npz"
        if not data.exists():
            self.skipTest("data/p2_dataset_reference.npz missing")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "p3.pt"
            r = subprocess.run([sys.executable, str(root / "scripts" / "train_p3.py"), "--controller", "c1_gait",
                                "--data", str(data), "--out", str(out), "--steps", "6", "--batch", "4"],
                               cwd=root, env={"PYTHONPATH": str(root), "PATH": "/usr/bin:/bin"},
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            import torch
            blob = torch.load(str(out), weights_only=False)
            self.assertEqual(blob["meta"]["kind"], "control_aware")
            self.assertEqual(blob["meta"]["controller"], "c1_gait")
            self.assertEqual(set(blob["meta"]["gates"]), {"ankle_encoder", "foot_force_own",
                                                          "foot_force_contra", "exo_command"})


class StubEnv:
    """Tiny stand-in with the env interface, for ExoControlEnv."""
    control_dt = DT

    def __init__(self):
        self.cfg = None
        self.k = 0

    def configure_sensors(self, **kw):
        self.cfg = kw

    def reset(self, seed=None):
        self.k = 0
        self.gen = walker(steps=400, seed=seed or 0)
        return next(self.gen)

    def step(self, cmd):
        self.k += 1
        return next(self.gen), False

    def ground_truth_for_logging_only(self):
        return {"human_effort": 1.0, "plantarflexor_effort": getattr(self, "pf", float("nan"))}

    def close(self):
        pass


class TestExoControlEnv(unittest.TestCase):
    def test_gym_contract_and_reward(self):
        from src.perception.base import BasePerception
        from src.training.exo_control_env import ExoControlEnv

        class Fixed(BasePerception):
            def process(self, o):
                return state([0.1, 0.1], [0.5, 0.5], [True, False])

        env = ExoControlEnv(StubEnv, lambda e: Fixed(), peak=PEAK, conditions={"a": {}, "b": {"delay_steps": 2}},
                            episode_steps=5, effort_scale=2.0, exo_penalty=0.1, fall_penalty=3.0)
        obs, info = env.reset(seed=1)
        self.assertEqual(obs.shape, (OBS_DIM,))
        self.assertIn(info["condition"], ("a", "b"))
        obs, r, term, trunc, _ = env.step(np.array([-1.0, -1.0]))     # zero command
        self.assertAlmostEqual(r, -0.5)
        _, r2, *_ = env.step(np.array([1.0, 1.0]))                     # full command
        self.assertAlmostEqual(r2, -0.5 - 0.1)
        for _ in range(3):
            _, _, term, trunc, _ = env.step(np.zeros(2))
        self.assertTrue(trunc and not term)
        _, info = env.reset(options={"condition": "b"})
        self.assertEqual(info["condition"], "b")

    def _reward(self, **kw):
        from src.perception.base import BasePerception
        from src.training.exo_control_env import ExoControlEnv

        class Fixed(BasePerception):
            def process(self, o):
                return state([0.1, 0.1], [0.5, 0.5], [True, False])

        class PFStub(StubEnv):
            pf = 0.5

        env = ExoControlEnv(PFStub, lambda e: Fixed(), peak=PEAK, conditions={"a": {}}, episode_steps=5,
                            effort_scale=2.0, plantarflexor_scale=1.0, exo_penalty=0.0, fall_penalty=3.0, **kw)
        env.reset(seed=1)
        return env.step(np.array([-1.0, -1.0]))[1], env

    def test_reward_modes(self):
        r_total, _ = self._reward(reward="total")                       # 1.0 / 2.0
        r_pf, _ = self._reward(reward="plantarflexor")                  # 0.5 / 1.0
        r_mix, _ = self._reward(reward="mix", pf_weight=0.25)           # 0.25*0.5 + 0.75*0.5
        self.assertAlmostEqual(r_total, -0.5)
        self.assertAlmostEqual(r_pf, -0.5)
        self.assertAlmostEqual(r_mix, -0.5)
        r_pf2, _ = self._reward(reward="plantarflexor", pf_weight=0.0)
        self.assertAlmostEqual(r_pf2, -0.5)
        with self.assertRaises(ValueError):
            self._reward(reward="bogus")

    def test_plantarflexor_reward_differs_when_scales_differ(self):
        from src.perception.base import BasePerception
        from src.training.exo_control_env import ExoControlEnv

        class Fixed(BasePerception):
            def process(self, o):
                return state([0.1, 0.1], [0.5, 0.5], [True, False])

        class PFStub(StubEnv):
            pf = 0.8

        def reward(mode):
            env = ExoControlEnv(PFStub, lambda e: Fixed(), peak=PEAK, conditions={"a": {}}, episode_steps=5,
                                effort_scale=2.0, plantarflexor_scale=1.0, exo_penalty=0.0, reward=mode)
            env.reset(seed=1)
            return env.step(np.array([-1.0, -1.0]))[1]
        self.assertAlmostEqual(reward("total"), -0.5)
        self.assertAlmostEqual(reward("plantarflexor"), -0.8)
        self.assertAlmostEqual(reward("mix"), -0.65)

    def test_alive_bonus_makes_falling_unattractive(self):
        r0, _ = self._reward(reward="total")
        r1, _ = self._reward(reward="total", alive_bonus=1.0)
        self.assertAlmostEqual(r1 - r0, 1.0)
        # with an all-negative reward ending the episode early is cheaper than walking on; with the bonus
        # a normal step is no longer negative, so the fall penalty is a real cost
        self.assertLess(r0, 0.0)
        self.assertGreaterEqual(r1, 0.0)

    def test_smoothness_penalty(self):
        _, env = self._reward(reward="total", smooth_penalty=0.5)
        env.step(np.array([1.0, 1.0]))                                   # jump from 0 to peak
        r, *_ = (lambda o: (o[1],))(env.step(np.array([1.0, 1.0])))      # no change -> no penalty
        self.assertAlmostEqual(r, -0.5)


if __name__ == "__main__":
    unittest.main()
