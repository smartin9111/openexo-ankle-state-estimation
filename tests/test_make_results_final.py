import subprocess
import sys

import numpy as np


def _mk(d, fall):
    (d / "runs").mkdir(parents=True)
    (d / "tables").mkdir()
    (d / "tables" / "t.csv").write_text("a\n")
    for (cond, pn), pct in fall.items():
        for s in range(10):
            np.savez(d / "runs" / f"{cond}_{pn}_c3_ppo_{s}.npz", fell=np.array(s < pct / 10))


def test_detect_and_copy(tmp_path):
    exp = {("delay", "p1_ekf"): 90, ("delay", "p2_tcn"): 30, ("delay", "p3_aware"): 20,
           ("harsh", "p1_ekf"): 90, ("harsh", "p2_tcn"): 30, ("harsh", "p3_aware"): 0}
    _mk(tmp_path / "full_run1_c3per", {k: 50 for k in exp})
    _mk(tmp_path / "full_run1_c3per2", exp)
    _mk(tmp_path / "full_run1", {})
    r = subprocess.run([sys.executable, "scripts/make_results_final.py", "--results", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    assert "main matrix (PPO seed 0): full_run1_c3per2" in r.stdout
    assert (tmp_path / "results_final" / "matrices" / "full_run1_c3per2" / "tables" / "t.csv").exists()
    assert not (tmp_path / "results_final" / "matrices" / "full_run1_c3per2" / "runs").exists()
    assert (tmp_path / "results_final" / "README.md").exists()
