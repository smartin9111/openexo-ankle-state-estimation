"""Run the perception x controller experiment matrix into a results folder (see src/evaluation/results.py).

Examples (from the MyoAssist clone, with this project on PYTHONPATH; see README):

  # real simulation with the frozen human policy
  python scripts/run_matrix.py --env sim --session /path/to/assets/walking_policy \
      --out results/matrix_sim --seeds 5

  # policy-free proxy (open-loop replay of the MyoAssist reference gait):
  # valid for perception/command metrics only, never for human-effort claims
  python scripts/run_matrix.py --env reference --out results/matrix_proxy --seeds 3

Reference rows/columns are added automatically: perception `oracle` (ground truth)
and controller `c0_zero` (exo off).

--perceptions / --controllers default to `auto`: every registered method whose weights exist
(P2: --p2-weights or data/p2_tcn.pt; P3: <--p3-dir>/p3_<controller>.pt; C3: --c3-weights).
Naming a method explicitly makes missing weights an error instead of a skip.
"""
import argparse
import csv
import os
import sys
import time

if sys.platform.startswith("linux"):  # headless GL on Linux; macOS/Windows use the default (glfw)
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

import numpy as np

from src.controllers.registry import CONTROLLER_NAMES, make_controller
from src.evaluation.references import OraclePerception
from src.evaluation.results import RunDir, WeightResolver, check_p3_peaks
from src.evaluation.runner import run_episode
from src.perception.registry import PERCEPTION_NAMES, make_perception

CONDITIONS = {
    "nominal": dict(encoder_std=0.03),
    "noisy": dict(encoder_std=0.08, force_noise_std=30.0),
    "dropout": dict(encoder_std=0.03, dropout_probability=0.03, dropout_burst_steps=5),
    "delay": dict(encoder_std=0.03, delay_steps=3),
    "harsh": dict(encoder_std=0.06, force_noise_std=20.0, dropout_probability=0.03,
                  dropout_burst_steps=5, delay_steps=2),
}
FIELDS = ["env", "condition", "perception", "controller", "seed"]


def build_env(args):
    if args.env == "sim":
        from src.environment.frozen_human import FrozenHumanWalkingEnv
        return FrozenHumanWalkingEnv(session_dir=args.session, checkpoint=args.checkpoint, seed=0)
    from src.environment.reference_gait_env import ReferenceGaitEnv
    return ReferenceGaitEnv(args.reference, seed=0, episode_steps=args.steps + 2,
                            segment=args.segment)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env", choices=("sim", "reference"), required=True)
    p.add_argument("--session", help="walking policy session folder (--env sim)")
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--reference", default="rl_train/reference_data/short_reference_gait.npz")
    p.add_argument("--segment", type=float, nargs=2, default=(0.7, 1.0),
                   help="--env reference only: part of the reference trial used for evaluation")
    p.add_argument("--perceptions", default="auto")
    p.add_argument("--controllers", default="auto")
    p.add_argument("--conditions", default="nominal,noisy,dropout,delay")
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--steps", type=int, default=600)
    p.add_argument("--peak", type=float, default=0.05, help="peak exo ctrl (0..0.5)")
    p.add_argument("--p2-weights", default=None)
    p.add_argument("--p3-dir", default=None, help="folder with p3_<controller>.pt (scripts/train_p3.py)")
    p.add_argument("--c3-weights", default=None, help="PPO policy .zip of C3 (scripts/train_c3.py)")
    p.add_argument("--c3-weights-pattern", default=None,
                   help="per-perception C3 files, e.g. 'weights/c3_{perception}.zip' (falls back to --c3-weights)")
    p.add_argument("--out", required=True, help="results folder of this run")
    p.add_argument("--ekf-tuned", action="store_true",
                   help="P1: EKF measurement std = encoder noise of the condition (default: fixed 0.03 rad)")
    p.add_argument("--no-logs", action="store_true", help="do not store per-step logs (runs/*.npz)")
    args = p.parse_args()
    if args.env == "sim" and not args.session:
        p.error("--session is required for --env sim")

    run = RunDir(args.out)
    csv_path = run.summary_csv
    resolver = WeightResolver(args.p2_weights, args.p3_dir, args.c3_weights, args.c3_weights_pattern)
    done_keys = set()
    rows_existing = []
    existing_columns = None
    if csv_path.exists():
        with csv_path.open() as f:
            reader = csv.DictReader(f)
            existing_columns = list(reader.fieldnames or [])
            for r in reader:
                done_keys.add((r["condition"], r["perception"], r["controller"], r["seed"]))
                rows_existing.append(r)

    perceptions = ["oracle"] + (list(PERCEPTION_NAMES) if args.perceptions == "auto" else
                                [x for x in args.perceptions.split(",") if x])
    controllers = (list(CONTROLLER_NAMES) if args.controllers == "auto" else
                   [x for x in args.controllers.split(",") if x])
    if "c0_zero" not in controllers:
        controllers.insert(0, "c0_zero")
    # a method (not a cell) is dropped in `auto` mode when none of its cells can run
    explicit = (args.perceptions != "auto", args.controllers != "auto")
    skipped = []
    if not explicit[0]:
        keep = [pn for pn in perceptions if pn == "oracle" or any(
            resolver.missing(pn, cn) is None for cn in controllers)]
        skipped += [pn for pn in perceptions if pn not in keep]
        perceptions = keep
    if not explicit[1]:
        keep = [cn for cn in controllers if any(resolver.missing(pn, cn) is None for pn in perceptions)]
        skipped += [cn for cn in controllers if cn not in keep]
        controllers = keep
    if skipped:
        print(f"skipping (weights not found): {', '.join(skipped)}", flush=True)
    conditions = [c for c in args.conditions.split(",") if c]
    for c in conditions:
        if c not in CONDITIONS:
            p.error(f"unknown condition {c!r}; choose from {sorted(CONDITIONS)}")

    env = build_env(args)
    dt = env.control_dt
    rows = list(rows_existing)
    # exo off does not depend on the perception, so the (P3 x exo off) cell is never needed
    cells = [(pn, cn) for pn in perceptions for cn in controllers if not (pn == "p3_aware" and cn == "c0_zero")]
    if explicit[0] or explicit[1]:
        for pn, cn in cells:
            reason = resolver.missing(pn, cn)
            if reason:
                p.error(reason)
    dropped = [(pn, cn, resolver.missing(pn, cn)) for pn, cn in cells if resolver.missing(pn, cn)]
    for pn, cn, why in dropped:
        print(f"  cell {pn} x {cn} not run: {why}")
    cells = [(pn, cn) for pn, cn in cells if resolver.missing(pn, cn) is None]
    for problem in check_p3_peaks(resolver, cells, args.peak):
        p.error(problem)
    used_weights = {w for pn, cn in cells for w in (resolver.perception_weights(pn, cn),
                                                      resolver.controller_weights(pn, cn)) if w}
    run.write_manifest(config={
        "env": args.env, "conditions": conditions, "seeds": args.seeds, "steps": args.steps, "peak": args.peak,
        "perceptions": perceptions, "controllers": controllers, "ekf_tuned": args.ekf_tuned, "condition_definitions": {c: CONDITIONS[c] for c in conditions}},
        weight_files=used_weights)
    total = len(conditions) * len(cells) * args.seeds
    count = 0
    t_start = time.time()
    try:
        for cond in conditions:
            base = dict(encoder_std=0.03, force_noise_std=0.0, dropout_probability=0.0,
                        dropout_burst_steps=1, delay_steps=0)
            env.configure_sensors(**{**base, **CONDITIONS[cond]})
            for seed in range(args.seeds):
                for pn, cn in cells:
                    count += 1
                    if (cond, pn, cn, str(seed)) in done_keys:
                        continue
                    pkw = resolver.perception_kwargs(pn, cn)
                    if pn == "p1_ekf" and args.ekf_tuned:
                        pkw["measurement_std"] = {**base, **CONDITIONS[cond]}["encoder_std"]
                    if pn == "p1_ekf_v2":  # matched to the condition's known sensor specification
                        cfg = {**base, **CONDITIONS[cond]}
                        pkw["measurement_std"], pkw["force_noise_std"] = cfg["encoder_std"], cfg["force_noise_std"]
                    perception = (OraclePerception(env) if pn == "oracle" else make_perception(pn, dt=dt, **pkw))
                    ckw = resolver.controller_kwargs(pn, cn)
                    controller = make_controller(cn, peak_exo_ctrl=args.peak, dt=dt, **ckw)
                    shadow = (OraclePerception(env),
                              make_controller(cn, peak_exo_ctrl=args.peak, dt=dt, **ckw))
                    log, summary = run_episode(env, perception, controller, args.steps,
                                               seed, shadow=shadow)
                    pw, cw = resolver.perception_weights(pn, cn), resolver.controller_weights(pn, cn)
                    row = {"env": args.env, "condition": cond, "perception": pn,
                           "controller": cn, "seed": seed, **summary,
                           "perception_weights": run.rel(pw) if pw else "",
                           "controller_weights": run.rel(cw) if cw else ""}
                    rows.append(row)
                    if not args.no_logs:
                        np.savez_compressed(run.runs / f"{cond}_{pn}_{cn}_{seed}.npz", **log)
                    elapsed = time.time() - t_start
                    print(f"[{count}/{total}] {cond:8s} {pn:8s} {cn:13s} seed={seed} "
                          f"steps={summary['steps']} angle_rmse={summary['angle_rmse']:.3f} "
                          f"ctrl_dev={summary['ctrl_dev_rmse']:.4f} ({elapsed:.0f}s)", flush=True)
                    keys = list(rows[0].keys())
                    if existing_columns is not None and set(row) != set(existing_columns):
                        raise SystemExit(
                            f"{csv_path} was written by an older version (different columns: "
                            f"{sorted(set(row) ^ set(existing_columns))}). Rows computed before and after would not be "
                            f"comparable. Delete {csv_path} and {run.runs}/*.npz and run again, or use a new --out folder.")
                    with csv_path.open("w", newline="") as f:
                        w = csv.DictWriter(f, fieldnames=keys)
                        w.writeheader()
                        w.writerows(rows)
    finally:
        env.close()
    run.write_mapping()
    run.write_index()
    print(f"saved {csv_path} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
