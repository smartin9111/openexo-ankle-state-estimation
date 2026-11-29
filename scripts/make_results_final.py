"""Collect the light results (tables, figures, analyses, videos, logs, weights) into <results>/results_final.
Copies only; nothing is moved or deleted; the per-episode logs (runs/*.npz) stay in the original folders.

  python scripts/make_results_final.py --results results            # auto-detects the main matrix
  python scripts/make_results_final.py --results results --matched full_run1_c3per2   # or name it

The main matrix (C3 trained on each perception's own estimates, PPO seed 0) is recognised by the fall rates that the report
gives for it (C3: delay P1 90 / P2 30 / P3 20 %, harsh P1 90 / P2 30 / P3 0 %).
"""
import argparse
import shutil
import sys
from pathlib import Path

import numpy as np

CAND = ("full_run1_c3per", "full_run1_c3per2")
EXPECT = {("delay", "p1_ekf"): 90, ("delay", "p2_tcn"): 30, ("delay", "p3_aware"): 20,
          ("harsh", "p1_ekf"): 90, ("harsh", "p2_tcn"): 30, ("harsh", "p3_aware"): 0}


def c3_falls(d):
    out = {}
    for cond, pn in EXPECT:
        f = []
        for s in range(10):
            p = Path(d) / "runs" / f"{cond}_{pn}_c3_ppo_{s}.npz"
            if p.exists():
                with np.load(p) as z:
                    f.append(bool(z["fell"]))
        out[(cond, pn)] = 100 * float(np.mean(f)) if f else None
    return out


def detect(res):
    hits = []
    for name in CAND:
        d = res / name
        if not d.is_dir():
            continue
        v = c3_falls(d)
        print(name.ljust(20), "  ".join(f"{c[:3]}/{p[:2]}:{'-' if x is None else f'{x:.0f}'}" for (c, p), x in v.items()), flush=True)
        if all(v[k] is not None and abs(v[k] - EXPECT[k]) < 0.5 for k in EXPECT):
            hits.append(name)
    return hits


def copy_light(src, dst):
    if not src.is_dir():
        print("skip (missing):", src.name)
        return
    shutil.copytree(src, dst / src.name, ignore=shutil.ignore_patterns("runs", "videos"), dirs_exist_ok=True)


def copy_any(src, dst):
    if src.is_dir():
        shutil.copytree(src, dst / src.name, dirs_exist_ok=True)
    elif src.is_file():
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst / src.name)


def size_mb(p):
    return sum(f.stat().st_size for f in Path(p).rglob("*") if f.is_file()) / 1e6


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--results", required=True)
    a.add_argument("--matched", default=None, help="folder of the main matrix (default: detected)")
    a.add_argument("--out", default=None)
    a = a.parse_args()
    res = Path(a.results).resolve()
    out = Path(a.out) if a.out else res / "results_final"
    matched = a.matched
    if not matched:
        hits = detect(res)
        if len(hits) != 1:
            sys.exit(f"could not decide the main matrix (matches: {hits}); give it with --matched <folder>")
        matched = hits[0]
    print("main matrix (PPO seed 0):", matched)
    for sub in ("matrices", "seeds", "ekf", "analysis", "figures", "videos", "logs", "weights"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    for n in ("full_run1", matched):
        copy_light(res / n, out / "matrices")
    for n in [f"full_run1_c3seed{i}" for i in range(1, 6)] + [f"full_run1_net{i}" for i in range(1, 6)]:
        copy_light(res / n, out / "seeds")
    for n in [f"full_run1_v2s{i}" for i in range(6)] + ["full_run1_ekftuned"]:
        copy_light(res / n, out / "ekf")
    for n in ("c3_seeds5", "net_seeds_c1", "net_seeds_c2", "net_seeds_c3", "peak_sweep2"):
        copy_any(res / n, out / "analysis")
    for sub in ("report_figs", "signal_figs", "signal_figs_v2"):
        if (res / sub).is_dir():
            copy_any(res / sub, out / "figures")
    if (res / "full_run1" / "videos").is_dir():
        for f in (res / "full_run1" / "videos").iterdir():
            copy_any(f, out / "videos")
    copy_any(res / "videos_extra", out / "videos")
    for n in ("logs_extra", "logs_extra2", "logs_extra3"):
        copy_any(res / n, out / "logs")
    for pat in ("*.txt", "*.log", "*.out"):
        for f in res.glob(pat):
            copy_any(f, out / "logs")
    if (res / "full_run1" / "weights").is_dir():
        for f in (res / "full_run1" / "weights").iterdir():
            copy_any(f, out / "weights")
    (out / "README.md").write_text(f"""# Results overview (ankle exoskeleton, perception x control)

- matrices/full_run1: original 3x3 matrix, C3 trained on the true state. Videos: videos/grid_*.mp4 (3x3 = every perception with every controller).
- matrices/{matched}: 3x3 matrix with C3 trained on each perception's own estimates, PPO training seed 0 (main result of the report).
- seeds/full_run1_c3seed1..5: PPO training seeds 1-5 (P1, P2, P3 with C3); with seed 0 this gives six PPO seeds.
- seeds/full_run1_net1..5: network seeds 1-5 (new P2 and P3 networks, each with its own C3); with the original pair this gives six.
- ekf/full_run1_v2s0..5: improved EKF (P1 v2), six PPO seeds; ekf/full_run1_ekftuned: EKF tuned to the noise only.
- analysis/c3_seeds5: six PPO seeds (tables/c3_seed_comparison.csv); analysis/net_seeds_c1|c2|c3: six network seeds under C1, C2, C3.
- figures/: report figures (report_figs, signal_figs). videos/: rollout videos. logs/: run logs. weights/: trained weights of the main run.
- The folders in matrices/, seeds/ and ekf/ keep tables/, figures/ and report files; the per-episode logs (runs/*.npz) stay in the original folders in results/.
- Every evaluation cell uses 10 evaluation seeds. The older 3-seed analysis (c3_seeds) is not included.
""")
    print(f"done: {out} ({size_mb(out):.0f} MB)")


if __name__ == "__main__":
    main()
