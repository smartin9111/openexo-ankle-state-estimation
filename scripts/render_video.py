"""Render rollout videos: one cell, or the whole perception x controller grid side by side.

  # single cell
  python scripts/render_video.py --env sim --session assets/walking_policy --run-dir results/<run> \
      --cells p2_tcn:c2_impedance --condition harsh
  # all cells with available weights, tiled (rows = perception, columns = controller)
  python scripts/render_video.py --env sim --session assets/walking_policy --run-dir results/<run> --grid

With --run-dir the video goes to <run-dir>/videos/ and is registered in videos/index.json (-> mapping.csv);
weights are resolved like in run_matrix.py (--p2-weights, --p3-dir, --c3-weights).

Each tile shows the (simulated) human, the stance estimate vs truth (green outline = correct),
and a strip chart: true / estimated / measured right-ankle angle and both exo commands.
Needs an offscreen GL backend (MUJOCO_GL=egl is set by default; use `glfw` on a desktop, `osmesa` as a fallback).
"""
import argparse
import os
import sys
import time

if sys.platform.startswith("linux"):  # headless GL on Linux; macOS/Windows use the default (glfw)
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

import imageio

from src.controllers.registry import CONTROLLER_NAMES, make_controller
from src.evaluation.references import OraclePerception
from src.evaluation.results import RunDir, WeightResolver
from src.evaluation.runner import run_episode
from src.evaluation.video import compose_frame, tile_grid
from src.perception.registry import PERCEPTION_NAMES, make_perception


def main():
    from scripts.run_matrix import CONDITIONS, build_env  # reuse presets and env construction

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env", choices=("sim", "reference"), required=True)
    p.add_argument("--session")
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--reference", default="rl_train/reference_data/short_reference_gait.npz")
    p.add_argument("--segment", type=float, nargs=2, default=(0.7, 1.0))
    p.add_argument("--cells", default="", help="comma list of perception:controller, e.g. p1_ekf:c1_gait")
    p.add_argument("--grid", action="store_true", help="all registered perceptions x controllers (without references)")
    p.add_argument("--condition", default="nominal", choices=sorted(CONDITIONS))
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--steps", type=int, default=300)
    p.add_argument("--every", type=int, default=2, help="render every n-th control step")
    p.add_argument("--fps", type=int, default=15)
    p.add_argument("--peak", type=float, default=0.05)
    p.add_argument("--p2-weights", default=None)
    p.add_argument("--p3-dir", default=None)
    p.add_argument("--c3-weights", default=None)
    p.add_argument("--c3-weights-pattern", default=None)
    p.add_argument("--run-dir", default=None, help="results folder; the video is saved in <run-dir>/videos")
    p.add_argument("--out", default=None, help="explicit output file (default: <run-dir>/videos/<name>.mp4)")
    args = p.parse_args()
    if args.env == "sim" and not args.session:
        p.error("--session is required for --env sim")
    if not args.run_dir and not args.out:
        p.error("give --run-dir (preferred) or --out")
    resolver = WeightResolver(args.p2_weights, args.p3_dir, args.c3_weights, args.c3_weights_pattern)

    perceptions = [x for x in PERCEPTION_NAMES]
    controllers = [x for x in CONTROLLER_NAMES if x != "c0_zero"]
    if args.grid:
        ok = {(pn, cn) for pn in perceptions for cn in controllers if resolver.missing(pn, cn) is None}
        perceptions = [pn for pn in perceptions if any((pn, cn) in ok for cn in controllers)]
        controllers = [cn for cn in controllers if any((pn, cn) in ok for pn in perceptions)]
        cells = [(pn, cn) for pn in perceptions for cn in controllers if (pn, cn) in ok]
        layout = [[f"{pn}:{cn}" if (pn, cn) in ok else None for cn in controllers] for pn in perceptions]
        tile_w, tile_h, strip_h = (480, 270, 90) if len(cells) <= 4 else (320, 180, 60)
    else:
        cells = [tuple(c.split(":")) for c in args.cells.split(",") if c]
        if not cells:
            p.error("give --cells perception:controller[,..] or --grid")
        for pn, cn in cells:
            if resolver.missing(pn, cn):
                p.error(resolver.missing(pn, cn))
        layout = [[f"{pn}:{cn}" for pn, cn in cells]]
        tile_w, tile_h, strip_h = (640, 360, 120) if len(cells) == 1 else (480, 270, 90)

    env = build_env(args)
    dt = env.control_dt
    base = dict(encoder_std=0.03, force_noise_std=0.0, dropout_probability=0.0, dropout_burst_steps=1, delay_steps=0)
    env.configure_sensors(**{**base, **CONDITIONS[args.condition]})
    frames = {}
    try:
        for pn, cn in cells:
            key = f"{pn}:{cn}"
            perception = (OraclePerception(env) if pn == "oracle" else
                          make_perception(pn, dt=dt, **resolver.perception_kwargs(pn, cn)))
            controller = make_controller(cn, peak_exo_ctrl=args.peak, dt=dt, **resolver.controller_kwargs(pn, cn))
            rows, tile = [], []
            title = f"{pn.upper().replace('_', ' ')}  x  {cn.upper().replace('_', ' ')}"

            def on_step(k, env_, row, rows=rows, tile=tile, key=key, title=title):
                rows.append(row)
                if k % args.every == 0:
                    sub = f"{args.condition} | t = {row['time']:.1f} s | R-angle error {abs(row['est_angle'][0] - row['true_angle'][0]):.3f} rad"
                    tile.append(compose_frame(env_.render_frame(tile_w, tile_h), rows, title, sub,
                                              args.peak, strip_h))

            t0 = time.time()
            _, summary = run_episode(env, perception, controller, args.steps, args.seed, on_step=on_step)
            frames[key] = tile
            print(f"{key}: {len(tile)} frames in {time.time() - t0:.0f}s | angle_rmse={summary['angle_rmse']:.3f} "
                  f"| ended_early={summary['ended_early']}", flush=True)
    finally:
        env.close()

    video = tile_grid(frames, layout)
    if args.out:
        out = args.out
    else:
        name = (f"grid_{args.condition}_seed{args.seed}.mp4" if args.grid else
                "cells_" + "_".join(f"{pn}-{cn}" for pn, cn in cells) + f"_{args.condition}_seed{args.seed}.mp4")
        out = str(RunDir(args.run_dir).videos / name)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with imageio.get_writer(out, fps=args.fps, codec="libx264", quality=7, pixelformat="yuv420p",
                            macro_block_size=16) as w:
        for f in video:
            w.append_data(f)
    if args.run_dir:
        run = RunDir(args.run_dir)
        tiles = [(pn, cn, r, k) for r, row in enumerate(layout) for k, key in enumerate(row)
                 if key for pn, cn in [tuple(key.split(":"))]]
        run.add_video(out, args.condition, args.seed, tiles, steps=args.steps)
        run.write_mapping()
        run.write_index()
    print(f"saved {out}: {len(video)} frames, {video[0].shape[1]}x{video[0].shape[0]}, {len(video) / args.fps:.1f}s")


if __name__ == "__main__":
    main()
