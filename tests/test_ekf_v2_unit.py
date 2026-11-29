"""P1 v2 (latency-compensated, noise-matched EKF): behaviour on synthetic streams, plumbing, driver script syntax."""
import subprocess
import unittest
from pathlib import Path

import numpy as np

from src.common.sensors import SensorObservation
from src.perception.bilateral_ekf import BilateralEKFPerception, ImprovedBilateralEKFPerception
from tests.synthetic import DT, walker
from tests.test_p3_c3_unit import PEAK, StubEnv

ROOT = Path(__file__).resolve().parents[1]


def sine_stream(delay, steps=240, amp=0.3, freq=1.0):
    """Noise-free angle sine seen through a sensor delay of `delay` steps. Yields (observation, true angle now)."""
    angle = lambda t: amp * np.sin(2 * np.pi * freq * t) * np.ones(2)
    for k in range(steps):
        t, ts = k * DT, max(0, k - delay) * DT
        obs = SensorObservation(time=t, ankle_angle=angle(ts), foot_force=np.array([400.0, 0.0]),
                                previous_exo_command=[0.0, 0.0], sample_time=ts)
        yield obs, angle(t)


def rmse(perception, stream, skip=60):
    errs = []
    for k, (obs, truth) in enumerate(stream):
        s = perception.process(obs)
        if k >= skip:
            errs.append(s.joint_positions - truth)
    return float(np.sqrt(np.mean(np.square(errs))))


class TestLatencyCompensation(unittest.TestCase):
    def test_v2_is_closer_to_the_current_angle_with_delay(self):
        v1 = rmse(BilateralEKFPerception(dt=DT, measurement_std=0.03), sine_stream(delay=3))
        v2 = rmse(ImprovedBilateralEKFPerception(dt=DT, measurement_std=0.03), sine_stream(delay=3))
        self.assertLess(v2, 0.6 * v1)

    def test_same_as_v1_without_delay(self):
        v1 = rmse(BilateralEKFPerception(dt=DT, measurement_std=0.03), sine_stream(delay=0))
        v2 = rmse(ImprovedBilateralEKFPerception(dt=DT, measurement_std=0.03), sine_stream(delay=0))
        self.assertAlmostEqual(v1, v2, places=6)

    def test_uses_no_ground_truth_only_the_timestamp(self):
        # same samples, but time-stamped as if they were fresh: no compensation is applied
        p = ImprovedBilateralEKFPerception(dt=DT)
        fresh = [SensorObservation(time=o.time, ankle_angle=o.ankle_angle, foot_force=o.foot_force,
                                   previous_exo_command=o.previous_exo_command, sample_time=o.time)
                 for o, _ in sine_stream(delay=3)]
        q = BilateralEKFPerception(dt=DT)
        for o in fresh:
            a, b = p.process(o), q.process(o)
        np.testing.assert_allclose(a.joint_positions, b.joint_positions)


class TestStanceLabel(unittest.TestCase):
    def _accuracy(self, perception, noise, seed=0):
        rng = np.random.default_rng(seed)
        right = 0
        total = 0
        for cycle in range(40):
            for stance in (True, False):
                for _ in range(15):
                    force = (450.0 if stance else 0.0)
                    force = max(0.0, force + rng.normal(0, noise))
                    obs = SensorObservation(time=0.0, ankle_angle=[0.0, 0.0], foot_force=[force, force],
                                            previous_exo_command=[0.0, 0.0])
                    label = perception.process(obs).gait_phase[0] == "stance"
                    right += label == stance
                    total += 1
        return right / total

    def test_noise_aware_threshold_beats_fixed_10n_under_force_noise(self):
        v1 = self._accuracy(BilateralEKFPerception(dt=DT), noise=30.0)
        v2 = self._accuracy(ImprovedBilateralEKFPerception(dt=DT, force_noise_std=30.0), noise=30.0)
        self.assertGreater(v2, v1 + 0.1)
        self.assertGreater(v2, 0.97)

    def test_hysteresis_and_missing_force_hold_the_label(self):
        p = ImprovedBilateralEKFPerception(dt=DT, force_noise_std=20.0)       # on at 60 N, off at 30 N

        def label(force):
            obs = SensorObservation(time=0.0, ankle_angle=[0.0, 0.0], foot_force=[force, 0.0],
                                    previous_exo_command=[0.0, 0.0])
            return p.process(obs).gait_phase[0]
        self.assertEqual(label(50.0), "swing")        # below on-threshold
        self.assertEqual(label(80.0), "stance")
        self.assertEqual(label(40.0), "stance")       # between off and on: stays
        self.assertEqual(label(float("nan")), "stance")
        self.assertEqual(label(10.0), "swing")


class TestPooledSeedAnalysis(unittest.TestCase):
    def test_same_training_seed_label_pools_two_folders(self):
        import tempfile

        import pandas as pd

        from scripts.analyze_c3_seeds import compare, load_seed, per_seed_table
        from tests.test_extra_unit import fake_summary
        with tempfile.TemporaryDirectory() as tmp:
            frames = []
            for i in range(3):
                a, b = Path(tmp) / f"a{i}", Path(tmp) / f"b{i}"
                a.mkdir(), b.mkdir()
                full = fake_summary(0.2, 0.3, seed=i)
                full.to_csv(a / "summary.csv", index=False)
                v2 = full[full.perception.isin(["oracle", "p1_ekf"])].copy()
                v2.loc[v2.perception == "p1_ekf", "perception"] = "p1_ekf_v2"
                v2.to_csv(b / "summary.csv", index=False)
                frames += [load_seed(f"s{i}", a), load_seed(f"s{i}", b)]
            table = per_seed_table(frames)
            self.assertEqual(set(table.perception), {"p1_ekf", "p1_ekf_v2", "p2_tcn", "p3_aware"})
            self.assertEqual(len(table[table.perception == "p1_ekf_v2"]), 6)       # 3 seeds x 2 conditions
            cmp_ = compare(table, "fall_rate")
            self.assertIn("p1_ekf_v2", set(cmp_.vs))


class TestControllerAndKeepOptions(unittest.TestCase):
    def test_other_controller_and_perception_filter(self):
        import tempfile

        from scripts.analyze_c3_seeds import load_seed
        from tests.test_extra_unit import fake_summary
        with tempfile.TemporaryDirectory() as tmp:
            df = fake_summary(0.2, 0.3)
            c1 = df[df.perception != "oracle"].copy()
            c1["controller"] = "c1_gait"
            pd_concat = __import__("pandas").concat
            (Path(tmp) / "summary.csv").write_text(pd_concat([df, c1]).to_csv(index=False))
            both = load_seed("n0", tmp, controller="c1_gait")
            self.assertEqual(set(both.controller), {"c1_gait"})
            only_p1 = load_seed("n0", tmp, controller="c3_ppo", keep=["p1_ekf"])
            self.assertEqual(set(only_p1.perception), {"p1_ekf"})


class TestPlumbing(unittest.TestCase):
    def test_registry_and_env_set_the_condition_values(self):
        from src.perception.registry import PERCEPTION_NAMES, make_perception
        from src.training.exo_control_env import ExoControlEnv
        self.assertNotIn("p1_ekf_v2", PERCEPTION_NAMES)            # the default 3x3 matrix is unchanged
        p = make_perception("p1_ekf_v2", dt=DT)
        self.assertIsInstance(p, ImprovedBilateralEKFPerception)
        env = ExoControlEnv(StubEnv, lambda e: ImprovedBilateralEKFPerception(dt=DT), peak=PEAK,
                            conditions={"quiet": {}, "loud": {"encoder_std": 0.08, "force_noise_std": 30.0}},
                            episode_steps=5)
        env.reset(options={"condition": "loud"})
        self.assertAlmostEqual(env.perception.measurement_std, 0.08)
        self.assertAlmostEqual(env.perception.force_noise_std, 30.0)
        env.reset(options={"condition": "quiet"})
        self.assertAlmostEqual(env.perception.measurement_std, 0.03)
        self.assertAlmostEqual(env.perception.force_noise_std, 0.0)

    def test_plain_p1_is_not_changed_by_the_env(self):
        from src.training.exo_control_env import ExoControlEnv
        env = ExoControlEnv(StubEnv, lambda e: BilateralEKFPerception(dt=DT), peak=PEAK,
                            conditions={"loud": {"encoder_std": 0.08, "force_noise_std": 30.0}}, episode_steps=5)
        env.reset(options={"condition": "loud"})
        self.assertAlmostEqual(env.perception.measurement_std, 0.03)
        self.assertFalse(hasattr(env.perception, "force_noise_std"))

    def test_driver_script_syntax(self):
        for name in ("run_extra2.sh", "run_extra3.sh"):
            r = subprocess.run(["bash", "-n", str(ROOT / "scripts" / name)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{name}: {r.stderr}")


if __name__ == "__main__":
    unittest.main()
