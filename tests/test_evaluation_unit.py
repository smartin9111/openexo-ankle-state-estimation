"""Evaluation chain on a tiny fake environment (numpy only; no MuJoCo/MyoAssist)."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from src.common.sensors import SensorObservation
from src.common.types import PerceptionState
from src.controllers.base import BaseController
from src.controllers.registry import make_controller
from src.evaluation.metrics import summarize
from src.evaluation.references import OraclePerception
from src.evaluation.runner import run_episode
from src.perception.base import BasePerception
from src.perception.registry import make_perception

DT = 1.0 / 30.0


class FakeEnv:
    """Open-loop walker with the same interface as the real environments."""
    control_dt = DT
    is_physical = False

    def __init__(self, length=200):
        self.length = length
        self.k = 0
        self._last_ctrl = np.zeros(2)

    def configure_sensors(self, **kw):
        pass

    def _truth(self):
        t = self.k * DT
        phase = np.array([(t / 1.1) % 1.0, (t / 1.1 + 0.5) % 1.0])
        angle = 0.15 * np.sin(2 * np.pi * phase)
        vel = 0.15 * 2 * np.pi / 1.1 * np.cos(2 * np.pi * phase)
        force = np.where(phase < 0.6, 600.0, 0.0)
        return angle, vel, force

    def reset(self, seed=None):
        self.k = 0
        self._last_ctrl = np.zeros(2)
        return self._obs()

    def _obs(self):
        a, _, f = self._truth()
        return SensorObservation(time=self.k * DT, ankle_angle=a + 0.01, foot_force=f,
                                 previous_exo_command=self._last_ctrl.copy())

    def step(self, ctrl):
        self._last_ctrl = np.clip(np.asarray(ctrl, float), -0.5, 0.0)
        self.k += 1
        return self._obs(), self.k >= self.length

    def ground_truth_for_logging_only(self):
        a, v, f = self._truth()
        return {"true_angle": a, "true_velocity": v, "true_foot_force": f, "pelvis_height": 0.9,
                "pelvis_x": self.k * DT * 1.2, "human_effort": float("nan"), "plantarflexor_effort": float("nan")}


class TestRunner(unittest.TestCase):
    def run_cell(self, perception_name, controller_name, steps=120):
        env = FakeEnv()
        perception = OraclePerception(env) if perception_name == "oracle" else make_perception(perception_name, dt=DT)
        controller = make_controller(controller_name, peak_exo_ctrl=0.1, dt=DT)
        shadow = (OraclePerception(env), make_controller(controller_name, peak_exo_ctrl=0.1, dt=DT))
        return run_episode(env, perception, controller, steps, seed=0, shadow=shadow)

    def test_oracle_has_zero_error_and_zero_command_deviation(self):
        _, summary = self.run_cell("oracle", "c1_gait")
        self.assertEqual(summary["angle_rmse"], 0.0)
        self.assertEqual(summary["stance_acc"], 1.0)
        self.assertAlmostEqual(summary["ctrl_dev_rmse"], 0.0, places=12)

    def test_ekf_has_small_error_and_nonzero_command_deviation(self):
        log, summary = self.run_cell("p1_ekf", "c2_impedance")
        self.assertEqual(log["est_angle"].shape, (120, 2))
        self.assertGreater(summary["angle_rmse"], 0.0)
        self.assertLess(summary["angle_rmse"], 0.1)
        self.assertGreater(summary["ctrl_dev_rmse"], 0.0)
        self.assertTrue(np.isnan(summary["human_effort"]))  # not simulated by the fake env
        self.assertFalse(summary["fell"])

    def test_zero_controller_never_commands(self):
        _, summary = self.run_cell("p1_ekf", "c0_zero")
        self.assertEqual(summary["exo_peak_ctrl"], 0.0)
        self.assertEqual(summary["ctrl_dev_rmse"], 0.0)

    def test_contract_violations_are_caught(self):
        class BadPerception(BasePerception):
            def process(self, observation):
                return PerceptionState(joint_positions=np.zeros(3), joint_velocities=np.zeros(2),
                                       foot_contacts=np.zeros(2, bool), gait_phase=("stance", "swing"))

        class BadController(BaseController):
            def compute_action(self, state):
                return np.array([0.3, 0.0])  # positive: outside the [-0.5, 0] actuator range

        with self.assertRaises(ValueError):
            run_episode(FakeEnv(), BadPerception(), make_controller("c1_gait"), 5, 0)
        with self.assertRaises(ValueError):
            run_episode(FakeEnv(), OraclePerception(FakeEnv()), BadController(), 5, 0)

    def test_early_end_of_a_physical_env_is_a_fall(self):
        env = FakeEnv(length=50)
        env.is_physical = True
        log, summary = run_episode(env, OraclePerception(env), make_controller("c1_gait"), 120, 0)
        self.assertTrue(summary["fell"] and summary["ended_early"])
        self.assertEqual(summary["steps"], 50)

    def test_summarize_checks_arrays(self):
        log, _ = self.run_cell("oracle", "c1_gait", steps=60)
        self.assertTrue(set(summarize(log, DT)) >= {"angle_rmse", "ctrl_dev_rmse", "stance_acc", "human_effort"})


class TestAnalysis(unittest.TestCase):
    def synthetic_summary(self, interaction: bool, noise=0.01, seeds=6):
        import pandas as pd
        rng = np.random.default_rng(0)
        rows = []
        for seed in range(seeds):
            for p in ("p1", "p2"):
                for c in ("c1", "c2"):
                    base = {"p1": 1.0, "p2": 0.8}[p] + {"c1": 0.0, "c2": 0.2}[c]
                    if interaction and (p, c) == ("p2", "c2"):
                        base += 0.6  # p2 is best with c1 but worst with c2
                    rows.append(dict(env="sim", condition="nominal", perception=p, controller=c, seed=seed,
                                     ctrl_dev_rmse=base + rng.normal(0, noise), angle_rmse=0.03,
                                     velocity_rmse=0.5, stance_acc=1.0, human_effort=10 + rng.normal(0, 0.1),
                                     plantarflexor_effort=3.0, fell=False, ended_early=False,
                                     mean_speed=1.2, perception_ms=0.1))
                rows.append(dict(rows[-1], perception="p1", controller="c0_zero", human_effort=12.0, plantarflexor_effort=4.0))
        return pd.DataFrame(rows)

    def test_anova_detects_interaction_only_when_present(self):
        from src.evaluation.analysis import ranking_by_controller, two_way_anova
        import src.evaluation.analysis as an
        for has, expect_sig in ((True, True), (False, False)):
            df = self.synthetic_summary(has)
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "s.csv"
                df.to_csv(path, index=False)
                loaded = an.load_summary(path)
            res = two_way_anova(loaded, "ctrl_dev_rmse", "nominal")
            self.assertTrue(res["valid"])
            self.assertEqual(res["p_interaction"] < 0.01, expect_sig, res)
            r = ranking_by_controller(loaded, "ctrl_dev_rmse", "nominal")
            self.assertEqual(r["same_order_for_all_controllers"], not has)

    def test_relative_effort_uses_exo_off_runs(self):
        import src.evaluation.analysis as an
        df = self.synthetic_summary(False)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.csv"
            df.to_csv(path, index=False)
            loaded = an.load_summary(path)
        sub = loaded[loaded.controller == "c1"]
        self.assertAlmostEqual(float(sub.human_effort_rel_pct.mean()), 100 * (10 - 12) / 12, delta=1.0)

    def test_report_is_written(self):
        import src.evaluation.analysis as an
        df = self.synthetic_summary(True)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.csv"
            df.to_csv(path, index=False)
            report = an.build_report(path)
            text = report.read_text()
            self.assertIn("Condition: nominal", text)
            self.assertIn("interaction", text)
            self.assertTrue((Path(d) / "figures" / "heatmap_ctrl_dev_rmse.png").exists())
            self.assertTrue((Path(d) / "figures" / "bars_ctrl_dev_rmse.png").exists())
            for name in ("cell_statistics", "pairwise_perception_tests", "anova_perception_x_controller"):
                self.assertTrue((Path(d) / "tables" / f"{name}.csv").exists(), name)
            stats = __import__("pandas").read_csv(Path(d) / "tables" / "cell_statistics.csv")
            self.assertTrue({"mean", "sd", "sem", "ci95_low", "ci95_high", "n"} <= set(stats.columns))
            pairs = __import__("pandas").read_csv(Path(d) / "tables" / "pairwise_perception_tests.csv")
            self.assertTrue({"cohens_dz", "p_ttest_holm", "better"} <= set(pairs.columns))


if __name__ == "__main__":
    unittest.main()
