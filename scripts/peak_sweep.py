"""How strong must the exo be to change the human at all? (run this BEFORE the full experiment)

Runs the best case only: perfect perception (oracle) with C1 and C2 against exo off, for several peaks,
and prints the change in human muscle effort / plantarflexor effort / falls / speed.
If no peak changes the effort, the matrix cannot show a system-level effect of any perception method.

  cd myoassist
  PYTHONPATH=".:<project>" <project>/.venv/bin/python <project>/scripts/peak_sweep.py \
      --session <project>/assets/walking_policy --out <project>/results/peak_sweep
"""
import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from src.evaluation.analysis import load_summary  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--session", required=True)
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--peaks", default="0.05,0.1,0.2,0.3")
    p.add_argument("--controllers", default="c1_gait,c2_impedance")
    p.add_argument("--condition", default="nominal")
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--steps", type=int, default=300)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    if not Path("rl_train").exists():
        p.error("run this from the MyoAssist clone (the folder that contains rl_train/)")

    out = Path(a.out)
    frames = []
    for peak in a.peaks.split(","):
        run_dir = out / f"peak_{peak}"
        cmd = [sys.executable, str(PROJECT / "scripts" / "run_matrix.py"), "--env", "sim", "--session", a.session,
               "--perceptions", "", "--controllers", a.controllers, "--conditions", a.condition,
               "--seeds", str(a.seeds), "--steps", str(a.steps), "--peak", peak, "--out", str(run_dir), "--no-logs"]
        if a.checkpoint:
            cmd += ["--checkpoint", a.checkpoint]
        print(f"\n=== peak {peak} ===", flush=True)
        code = subprocess.run(cmd).returncode
        if code != 0:
            raise SystemExit(f"run_matrix failed for peak {peak}")
        df = load_summary(run_dir / "summary.csv")
        df = df[df.perception == "oracle"].assign(peak=float(peak))
        frames.append(df)

    df = pd.concat(frames)
    exo = df[df.controller != "c0_zero"]
    table = exo.groupby(["controller", "peak"]).agg(
        effort_change_pct=("human_effort_rel_pct", "mean"), effort_sd=("human_effort_rel_pct", "std"),
        plantarflexor_change_pct=("plantarflexor_effort_rel_pct", "mean"),
        fell_rate=("fell_rate", "mean"), speed_mps=("mean_speed", "mean")).reset_index()
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "peak_sweep.csv", index=False)
    print("\nChange vs exo off, perfect perception (negative effort = the exo helps):\n")
    print(table.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"\nsaved {out / 'peak_sweep.csv'}")


if __name__ == "__main__":
    main()
