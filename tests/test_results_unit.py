"""Results folder: weight resolution, manifest, mapping.csv and index.md."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation.results import SUBDIRS, RunDir, WeightResolver, sha256


class TestWeightResolver(unittest.TestCase):
    def test_missing_and_paths(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "p2.pt").write_bytes(b"x")
            (d / "p3_c1_gait.pt").write_bytes(b"y")
            (d / "c3_oracle.zip").write_bytes(b"z")
            r = WeightResolver(p2=d / "p2.pt", p3_dir=d, c3=d / "c3_default.zip", c3_pattern=str(d / "c3_{perception}.zip"))
            self.assertIsNone(r.missing("p1_ekf", "c1_gait"))
            self.assertIsNone(r.missing("p2_tcn", "c2_impedance"))
            self.assertIsNone(r.missing("p3_aware", "c1_gait"))
            self.assertIn("weights missing", r.missing("p3_aware", "c2_impedance"))  # P3 is per controller
            self.assertEqual(r.perception_weights("p3_aware", "c1_gait"), d / "p3_c1_gait.pt")
            self.assertIsNone(r.perception_weights("p1_ekf", "c1_gait"))
            self.assertEqual(r.controller_weights("oracle", "c3_ppo"), d / "c3_oracle.zip")      # per-perception file
            self.assertIn("c3_ppo weights missing", r.missing("p1_ekf", "c3_ppo"))                # no p1 file, no default
            self.assertIsNone(r.controller_weights("p1_ekf", "c1_gait"))

    def test_no_weights_configured(self):
        r = WeightResolver()
        self.assertIsNotNone(r.missing("p3_aware", "c1_gait"))
        self.assertIsNotNone(r.missing("p1_ekf", "c3_ppo"))
        self.assertIsNone(r.missing("p1_ekf", "c1_gait"))


class TestRunDir(unittest.TestCase):
    def make_run(self, d):
        run = RunDir(Path(d) / "run")
        rows = [dict(env="sim", condition="nominal", perception=p, controller=c, seed=s, angle_rmse=0.1,
                     ctrl_dev_rmse=0.01, human_effort=5.0, fell=False,
                     perception_weights="weights/p2_tcn.pt" if p == "p2_tcn" else "", controller_weights="")
                for p in ("p1_ekf", "p2_tcn") for c in ("c1_gait",) for s in (0, 1)]
        pd.DataFrame(rows).to_csv(run.summary_csv, index=False)
        (run.runs / "nominal_p1_ekf_c1_gait_0.npz").write_bytes(b"")
        return run

    def test_layout_manifest_mapping_index(self):
        with tempfile.TemporaryDirectory() as d:
            run = self.make_run(d)
            for sub in SUBDIRS:
                self.assertTrue((run.path / sub).is_dir())
            w = run.weights / "p2_tcn.pt"
            w.write_bytes(b"weights")
            run.write_manifest(config={"preset": "unit"}, weight_files=[w])
            run.write_manifest(config={"seeds": 2})  # merges, does not overwrite
            m = json.loads((run.path / "manifest.json").read_text())
            self.assertEqual(m["config"], {"preset": "unit", "seeds": 2})
            self.assertEqual(m["weights"]["weights/p2_tcn.pt"]["sha256"], sha256(w))
            self.assertEqual(len(m["steps"]), 2)

            vid = run.videos / "grid.mp4"
            vid.write_bytes(b"")
            run.add_video(vid, "nominal", 0, [("p1_ekf", "c1_gait", 0, 0), ("p2_tcn", "c1_gait", 1, 0)])
            mapping = pd.read_csv(run.write_mapping()).fillna("")
            self.assertEqual(len(mapping), 4)
            row = mapping[(mapping.perception == "p1_ekf") & (mapping.seed == 0)].iloc[0]
            self.assertEqual(row.video_file, "videos/grid.mp4")
            self.assertEqual(row.video_tile, "row 1, column 1")
            self.assertEqual(row.log_file, "runs/nominal_p1_ekf_c1_gait_0.npz")
            other = mapping[(mapping.perception == "p1_ekf") & (mapping.seed == 1)].iloc[0]
            self.assertEqual((other.video_file, other.log_file), ("", ""))
            p2 = mapping[mapping.perception == "p2_tcn"].iloc[0]
            self.assertEqual(p2.perception_weights, "weights/p2_tcn.pt")
            index = run.write_index().read_text()
            for needle in ("mapping.csv", "videos/grid.mp4", "weights/p2_tcn.pt", "preset"):
                self.assertIn(needle, index)

    def test_gates_reach_the_manifest(self):
        import torch

        from src.perception.tcn_model import GatedTCN, save_checkpoint
        with tempfile.TemporaryDirectory() as d:
            run = RunDir(Path(d) / "run")
            w = run.weights / "p3_c1_gait.pt"
            save_checkpoint(GatedTCN(hidden=8), w, {"kind": "control_aware", "controller": "c1_gait",
                                                    "gates": GatedTCN(hidden=8).gate_values()})
            run.write_manifest(weight_files=[w])
            m = json.loads((run.path / "manifest.json").read_text())
            self.assertIn("c1_gait", m["p3_gates"])
            self.assertIn("exo_command", m["p3_gates"]["c1_gait"])
            self.assertIn("Learned P3 gates", run.write_index().read_text())
            del torch


class TestMechanismMetrics(unittest.TestCase):
    def _log(self, n=100, exo=None, tau=None, act=None):
        z = np.zeros
        return {
            "time": np.arange(n) / 30.0, "true_angle": np.stack([np.sin(np.arange(n) / 5.0) * 0.2,
                                                                  np.sin(np.arange(n) / 5.0) * 0.1], axis=1),
            "true_foot_force": np.full((n, 2), 50.0), "est_stance": np.ones((n, 2), bool),
            "est_angle": z((n, 2)), "est_velocity": z((n, 2)), "true_velocity": z((n, 2)),
            "measured_angle": z((n, 2)), "applied_ctrl": z((n, 2)), "desired_ctrl": z((n, 2)), "shadow_ctrl": z((n, 2)),
            "perception_seconds": z(n), "pelvis_x": np.arange(n) * 0.03, "pelvis_height": np.full(n, 0.9),
            "human_effort": np.ones(n), "plantarflexor_effort": np.ones(n),
            "muscle_activation": act if act is not None else np.full((n, 22), 0.5),
            "exo_torque": exo if exo is not None else np.full((n, 2), -20.0),
            "ankle_muscle_torque": tau if tau is not None else np.full((n, 2), -40.0),
            "ended_early": False, "fell": False,
        }

    def test_values(self):
        from src.common.muscles import MUSCLE_NAMES
        from src.evaluation.metrics import summarize
        self.assertEqual(len(MUSCLE_NAMES), 22)
        out = summarize(self._log(), 1 / 30.0)
        self.assertAlmostEqual(out["exo_torque_mean_nm"], 20.0)
        self.assertAlmostEqual(out["exo_torque_peak_nm"], 20.0)
        self.assertAlmostEqual(out["pf_muscle_torque_mean_nm"], 40.0)
        self.assertAlmostEqual(out["pf_torque_exo_share_pct"], 100 * 20 / 60)
        self.assertAlmostEqual(out["effort_soleus"], 2 * 0.25)         # two soleus muscles at 0.5^2
        self.assertAlmostEqual(out["effort_other"], 16 * 0.25)         # 22 - 2 - 2 - 2 muscles
        self.assertAlmostEqual(out["plantarflexor_effort_r"], 2 * 0.25)
        self.assertGreater(out["ankle_rom_asym_pct"], 0)                # right range of motion larger

    def test_dorsiflexion_torque_is_not_counted_as_plantarflexion(self):
        from src.evaluation.metrics import summarize
        out = summarize(self._log(tau=np.full((100, 2), 15.0)), 1 / 30.0)
        self.assertAlmostEqual(out["pf_muscle_torque_mean_nm"], 0.0)

    def test_nan_without_muscle_model(self):
        from src.evaluation.metrics import summarize
        log = self._log(exo=np.full((100, 2), np.nan), tau=np.full((100, 2), np.nan),
                        act=np.full((100, 22), np.nan))
        out = summarize(log, 1 / 30.0)
        for key in ("effort_soleus", "exo_torque_mean_nm", "pf_muscle_torque_mean_nm", "pf_torque_exo_share_pct"):
            self.assertTrue(np.isnan(out[key]), key)

    def test_missing_keys_are_tolerated(self):
        from src.evaluation.metrics import summarize
        log = self._log()
        for k in ("muscle_activation", "exo_torque", "ankle_muscle_torque"):
            del log[k]
        out = summarize(log, 1 / 30.0)
        self.assertTrue(np.isnan(out["effort_soleus"]))


class TestGaitProfile(unittest.TestCase):
    def test_cycles_and_figure(self):
        import tempfile
        from pathlib import Path

        from src.evaluation.analysis import gait_cycle_profiles, make_gait_profile_figure
        n = 400
        period = 30
        phase = np.arange(n) % period
        force = np.where(phase < 18, 100.0, 0.0)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "runs").mkdir()
            for ctrl, level in (("c0_zero", 0.0), ("c1_gait", -20.0)):
                np.savez(out / "runs" / f"nominal_oracle_{ctrl}_0.npz",
                         true_foot_force=np.stack([force, force], axis=1),
                         true_angle=np.stack([np.sin(2 * np.pi * phase / period)] * 2, axis=1),
                         exo_torque=np.stack([np.where(phase < 18, level, 0.0)] * 2, axis=1),
                         ankle_muscle_torque=np.full((n, 2), -30.0),
                         muscle_activation=np.full((n, 22), 0.4))
            profiles = gait_cycle_profiles(out / "runs", "nominal")
            self.assertEqual(set(profiles), {"c0_zero", "c1_gait"})
            mean, sd, cycles = profiles["c1_gait"]["exo_torque"]
            self.assertGreater(cycles, 10)
            self.assertAlmostEqual(float(mean[10]), -20.0, places=3)     # inside stance
            self.assertAlmostEqual(float(mean[90]), 0.0, places=3)        # swing
            (out / "summary.csv").write_text("condition\nnominal\n")
            (out / "figures").mkdir()
            fig, table = make_gait_profile_figure(out)
            self.assertTrue((out / fig).exists() and (out / table).exists())


class TestTileGrid(unittest.TestCase):
    def test_video_is_as_long_as_the_longest_episode(self):
        from src.evaluation.video import tile_grid
        h, w = 120, 160
        long_tile = [np.full((h, w, 3), 200, np.uint8) for _ in range(10)]
        short_tile = [np.full((h, w, 3), 100, np.uint8) for _ in range(3)]
        video = tile_grid({"a": long_tile, "b": short_tile}, [["a", "b"], ["a", None]])
        self.assertEqual(len(video), 10)
        self.assertEqual(video[0].shape, (2 * h, 2 * w, 3))
        self.assertTrue(np.array_equal(video[0][:h, w:], short_tile[0]))       # still playing
        fell = video[9][:h, w:]
        self.assertFalse(np.array_equal(fell, short_tile[-1]))                 # frozen + FELL marker
        self.assertLess(fell[-20:].mean(), 100)                                # dimmed below the banner
        self.assertTrue(np.array_equal(video[9][:h, :w], long_tile[9]))
        self.assertTrue(np.array_equal(video[9][h:, w:], np.zeros((h, w, 3), np.uint8)))   # empty tile


class TestNoFallTable(unittest.TestCase):
    def test_effort_of_fallen_episodes_is_excluded(self):
        from src.evaluation import analysis as an
        rows = []
        for seed in range(4):
            for perc, ctrl, fell, eff in (("oracle", "c0_zero", False, 1.0), ("p1_ekf", "c1_gait", seed == 0, 1.1),
                                          ("p1_ekf", "c0_zero", False, 1.0)):
                rows.append(dict(env="sim", condition="nominal", perception=perc, controller=ctrl, seed=seed,
                                 ended_early=fell, fell=fell, human_effort=eff, plantarflexor_effort=eff,
                                 ctrl_dev_rmse=0.0, angle_rmse=0.0, velocity_rmse=0.0, stance_acc=1.0,
                                 mean_speed=1.0, perception_ms=0.1))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.csv"
            pd.DataFrame(rows).to_csv(path, index=False)
            df = an.load_summary(path)
        fell_row = df[(df.controller == "c1_gait") & (df.seed == 0)].iloc[0]
        self.assertTrue(np.isnan(fell_row["human_effort_rel_pct_nofall"]))
        self.assertFalse(np.isnan(fell_row["human_effort_rel_pct"]))
        table = an.nofall_table(df, "human_effort_rel_pct", "nominal")
        self.assertIn("n=3 of 4", table.loc["p1_ekf", "c1_gait"])


if __name__ == "__main__":
    unittest.main()
