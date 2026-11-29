"""Extra experiments: tuned EKF plumbing, training-seed analysis, driver script syntax."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from tests.synthetic import DT, walker
from tests.test_p3_c3_unit import PEAK, StubEnv, state

ROOT = Path(__file__).resolve().parents[1]


def fake_summary(fall_p3, fall_p2, fall_p1=0.9, n=10, seed=0):
    """summary.csv rows for the cells analyze_c3_seeds reads (C3 + exo-off baseline)."""
    rng = np.random.default_rng(seed)
    rows = []
    for cond in ("nominal", "harsh"):
        for sd in range(n):
            rows.append(dict(condition=cond, perception="oracle", controller="c0_zero", seed=sd, fell=0.0,
                             plantarflexor_effort=1.0, ctrl_dev_rmse=0.0))
            for perc, rate in (("p1_ekf", fall_p1), ("p2_tcn", fall_p2), ("p3_aware", fall_p3)):
                fell = float(sd < round(rate * n))
                rows.append(dict(condition=cond, perception=perc, controller="c3_ppo", seed=sd, fell=fell,
                                 plantarflexor_effort=0.9 + 0.01 * rng.random(), ctrl_dev_rmse=0.05))
    return pd.DataFrame(rows)


class TestSignFlip(unittest.TestCase):
    def test_smallest_p_depends_on_n(self):
        from scripts.analyze_c3_seeds import sign_flip_p
        self.assertAlmostEqual(sign_flip_p([1, 1, 1]), 0.25)           # 2 of 8 sign patterns are as extreme
        self.assertAlmostEqual(sign_flip_p([1, 1, 1, 1, 1]), 2 / 32)
        self.assertAlmostEqual(sign_flip_p([1, -1]), 1.0)
        self.assertTrue(np.isnan(sign_flip_p([])))


class TestSeedAnalysis(unittest.TestCase):
    def _folders(self, tmp, specs):
        paths = []
        for i, (p3, p2) in enumerate(specs):
            f = Path(tmp) / f"s{i}"
            f.mkdir()
            fake_summary(p3, p2, seed=i).to_csv(f / "summary.csv", index=False)
            paths.append(f)
        return paths

    def test_comparison_counts_seeds_where_p3_is_better(self):
        from scripts.analyze_c3_seeds import compare, load_seed, per_seed_table
        with tempfile.TemporaryDirectory() as tmp:
            folders = self._folders(tmp, [(0.1, 0.3), (0.2, 0.3), (0.4, 0.3)])
            table = per_seed_table([load_seed(f"s{i}", f) for i, f in enumerate(folders)])
            self.assertEqual(set(table.train_seed), {"s0", "s1", "s2"})
            self.assertAlmostEqual(table[(table.train_seed == "s0") & (table.condition == "harsh") &
                                         (table.perception == "p3_aware")].fall_rate.iloc[0], 10.0)
            cmp_ = compare(table, "fall_rate")
            row = cmp_[(cmp_.condition == "harsh") & (cmp_.vs == "p2_tcn")].iloc[0]
            self.assertEqual(row.p3_better_in, 2)
            self.assertAlmostEqual(row.mean_diff, (-20 - 10 + 10) / 3, places=6)   # P3 minus P2 per seed: -20, -10, +10 points

    def test_pf_change_is_relative_to_exo_off(self):
        from scripts.analyze_c3_seeds import load_seed
        with tempfile.TemporaryDirectory() as tmp:
            f = self._folders(tmp, [(0.0, 0.0)])[0]
            d = load_seed("s0", f)
            self.assertTrue(((d.pf_rel_pct > -11) & (d.pf_rel_pct < -9)).all())     # 0.9..0.91 against 1.0


class TestTunedEkf(unittest.TestCase):
    def _env(self, tuned):
        from src.perception.bilateral_ekf import BilateralEKFPerception
        from src.training.exo_control_env import ExoControlEnv
        return ExoControlEnv(StubEnv, lambda e: BilateralEKFPerception(dt=DT), peak=PEAK,
                             conditions={"quiet": {}, "loud": {"encoder_std": 0.08}}, episode_steps=5, ekf_tuned=tuned)

    def test_measurement_std_follows_the_condition(self):
        env = self._env(True)
        env.reset(options={"condition": "loud"})
        self.assertAlmostEqual(env.perception.measurement_std, 0.08)
        env.reset(options={"condition": "quiet"})
        self.assertAlmostEqual(env.perception.measurement_std, 0.03)

    def test_default_keeps_the_fixed_value(self):
        env = self._env(False)
        env.reset(options={"condition": "loud"})
        self.assertAlmostEqual(env.perception.measurement_std, 0.03)


class TestDriverScript(unittest.TestCase):
    def test_bash_syntax(self):
        r = subprocess.run(["bash", "-n", str(ROOT / "scripts" / "run_extra.sh")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
