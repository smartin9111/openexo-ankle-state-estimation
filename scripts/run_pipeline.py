"""Whole experiment in one command: data -> P2 -> C3 -> P3 (x3) -> 3x3 matrix -> statistics -> videos.

Run it FROM THE MYOASSIST CLONE (the folder that contains rl_train/), like every simulation script:

  cd myoassist
  PYTHONPATH=".:<project>" <project>/.venv/bin/python <project>/scripts/run_pipeline.py \
      --preset quick --session <project>/assets/walking_policy --out <project>/results/quick

  --preset quick   a few minutes: tiny dataset / training budgets, 2 conditions x 2 seeds x 100 steps.
                   Only checks that every part works (numbers are NOT results).
  --preset full    the real experiment (hours; use UCloud with --n-envs = number of cores).

Everything is written into --out (see src/evaluation/results.py for the layout; open index.md first).
The pipeline is resumable: finished steps leave logs/<step>.done and are skipped on re-run
(--force STEP[,STEP] repeats steps, --only STEP[,STEP] runs just those, --skip STEP[,STEP] omits some).
Steps: dataset, p2, c3, p3_c1_gait, p3_c2_impedance, p3_c3_ppo, matrix, video, analyze
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from src.evaluation.results import RunDir  # noqa: E402

STEPS = ("dataset", "p2", "c3", "p3_c1_gait", "p3_c2_impedance", "p3_c3_ppo", "matrix", "video", "analyze")

PRESETS = {
    "quick": dict(
        dataset_episodes=8, dataset_steps=120, min_length=40, p2_steps=200, p3_steps=200,
        c3_timesteps=1500, c3_n_steps=256, c3_episode_steps=100, c3_reward="mix", c3_smooth_penalty=0.0,
        conditions="nominal,delay", seeds=2, steps=100,
        video_conditions="nominal", video_steps=60),
    "full": dict(
        dataset_episodes=150, dataset_steps=600, min_length=40, p2_steps=4000, p3_steps=4000,
        c3_timesteps=2_000_000, c3_n_steps=512, c3_episode_steps=300, c3_reward="mix", c3_smooth_penalty=0.0,
        conditions="nominal,noisy,dropout,delay,harsh", seeds=5, steps=600,
        video_conditions="nominal,harsh", video_steps=300),
}


def run_step(name, cmd, run: RunDir, env):
    log = run.logs / f"{name}.log"
    print(f"\n=== {name} ===\n$ {' '.join(str(c) for c in cmd)}", flush=True)
    t0 = time.time()
    with log.open("w") as f:
        proc = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, env=env, bufsize=1)
        for line in proc.stdout:
            f.write(line)
            if line.strip():
                print("   " + line.rstrip(), flush=True)
        code = proc.wait()
    if code != 0:
        raise SystemExit(f"step '{name}' failed (exit code {code}); full log: {log}")
    (run.logs / f"{name}.done").write_text(f"{time.time() - t0:.1f} s\n")
    print(f"=== {name} done in {time.time() - t0:.0f} s ===", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--preset", choices=sorted(PRESETS), required=True)
    p.add_argument("--session", required=True, help="walking policy folder (e.g. assets/walking_policy)")
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--out", required=True, help="results folder of this run")
    p.add_argument("--peak", type=float, default=0.1, help="peak exo ctrl (0..0.5), same for every method")
    p.add_argument("--n-envs", type=int, default=1, help="parallel simulators for C3 training (UCloud: cores)")
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--skip", default="")
    p.add_argument("--only", default="")
    p.add_argument("--force", default="")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                   help="override a preset value, e.g. --set seeds=10 --set c3_timesteps=500000")
    a = p.parse_args()

    if not Path("rl_train").exists():
        p.error("run this from the MyoAssist clone (the folder that contains rl_train/); see the docstring")
    cfg = dict(PRESETS[a.preset])
    for item in a.set:
        key, _, value = item.partition("=")
        if key not in cfg:
            p.error(f"unknown --set key {key!r}; keys: {sorted(cfg)}")
        cfg[key] = type(cfg[key])(value)
    for opt in ("skip", "only", "force"):
        for s in filter(None, getattr(a, opt).split(",")):
            if s not in STEPS:
                p.error(f"unknown step {s!r} in --{opt}; steps: {', '.join(STEPS)}")
    skip, only, force = (set(filter(None, getattr(a, o).split(","))) for o in ("skip", "only", "force"))

    run = RunDir(a.out)
    data_dir = run.path / "data"
    data_dir.mkdir(exist_ok=True)
    dataset = data_dir / "p2_dataset_sim.npz"
    w = run.weights
    p2, c3 = w / "p2_tcn.pt", w / "c3_ppo.zip"
    p3 = {c: w / f"p3_{c}.pt" for c in ("c1_gait", "c2_impedance", "c3_ppo")}
    vec = "subproc" if a.n_envs > 1 else "dummy"
    sc = PROJECT / "scripts"
    py, S = a.python, a.session
    ck = ["--checkpoint", a.checkpoint] if a.checkpoint else []
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [".", str(PROJECT), env.get("PYTHONPATH", "")]))

    cmds = {
        "dataset": [py, sc / "generate_p2_dataset.py", "--source", "sim", "--session", S, *ck,
                    "--episodes", cfg["dataset_episodes"], "--steps", cfg["dataset_steps"], "--out", dataset],
        "p2": [py, sc / "train_p2.py", "--data", dataset, "--steps", cfg["p2_steps"], "--min-length", cfg["min_length"], "--out", p2],
        "c3": [py, sc / "train_c3.py", "--session", S, *ck, "--perception", "oracle", "--peak", a.peak,
               "--timesteps", cfg["c3_timesteps"], "--n-envs", a.n_envs, "--vec", vec,
               "--n-steps", cfg["c3_n_steps"], "--episode-steps", cfg["c3_episode_steps"],
               "--reward", cfg["c3_reward"], "--smooth-penalty", cfg["c3_smooth_penalty"], "--out", c3],
        "matrix": [py, sc / "run_matrix.py", "--env", "sim", "--session", S, *ck, "--out", run.path,
                   "--conditions", cfg["conditions"], "--seeds", cfg["seeds"], "--steps", cfg["steps"],
                   "--peak", a.peak, "--p2-weights", p2, "--p3-dir", w, "--c3-weights", c3],
        "analyze": [py, sc / "analyze_matrix.py", run.path],
    }
    for ctrl, path in p3.items():
        cmd = [py, sc / "train_p3.py", "--controller", ctrl, "--data", dataset, "--steps", cfg["p3_steps"],
               "--min-length", cfg["min_length"], "--peak", a.peak, "--out", path]
        if ctrl == "c3_ppo":
            cmd += ["--c3-weights", c3]
        cmds[f"p3_{ctrl}"] = cmd

    run.write_manifest(config={"preset": a.preset, "peak": a.peak, "n_envs": a.n_envs, **cfg,
                               "session": str(S)}, cwd=Path.cwd())
    for step in STEPS:
        if (only and step not in only) or step in skip:
            continue
        if step == "video":
            for cond in cfg["video_conditions"].split(","):
                name = f"video_{cond}"
                if (run.logs / f"{name}.done").exists() and step not in force:
                    print(f"=== {name}: already done (skip) ===")
                    continue
                run_step(name, [py, sc / "render_video.py", "--env", "sim", "--session", S, *ck, "--run-dir", run.path,
                                "--grid", "--condition", cond, "--steps", cfg["video_steps"], "--peak", a.peak,
                                "--p2-weights", p2, "--p3-dir", w, "--c3-weights", c3], run, env)
            continue
        if (run.logs / f"{step}.done").exists() and step not in force and step != "analyze":
            print(f"\n=== {step}: already done (skip; --force {step} to repeat) ===")
            continue
        run_step(step, cmds[step], run, env)
        if step in ("p2", "c3") or step.startswith("p3_"):
            run.write_manifest(weight_files=[p2, c3, *p3.values()])
    run.write_manifest(weight_files=[p2, c3, *p3.values()])
    print(f"\nFinished. Open {run.path / 'index.md'} first (report.md, mapping.csv, tables/, figures/, videos/).")


if __name__ == "__main__":
    main()
