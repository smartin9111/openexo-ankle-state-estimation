"""Results folder layout, weight resolution and the manifest / mapping / index files.

    results/<run>/
      index.md          human-readable overview of the folder (start here)
      manifest.json     how the run was made: command line, settings, git commit, library versions,
                        sha256 + metadata of every weight file, learned P3 gates
      mapping.csv       one row per (condition, perception, controller, seed): its metrics, the
                        per-step log, the video that shows it, and the exact weight files used
      summary.csv       raw per-episode metrics (input of the analysis)
      report.md         written results (tables, ANOVA, ranking)
      tables/           CSVs: cell statistics (mean, sd, sem, 95% CI), pairwise tests, ANOVA, ...
      figures/          PNGs: heat maps, interaction plots, bars with sd, P3 gates
      videos/           MP4s + videos/index.json (which cells each video contains)
      runs/             per-step logs (.npz) of every episode
      weights/          the weight files used (P2, P3 per controller, C3)
      logs/             console logs of the pipeline steps
Evaluation-side module: never imported by perception or controller code.
"""
import csv
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SUBDIRS = ("tables", "figures", "videos", "runs", "weights", "logs")


# ----------------------------------------------------------------------------- weights
class WeightResolver:
    """Decides which weight file each (perception, controller) cell uses.

    P2: one file for every controller.
    P3: trained against one controller, so `<p3_dir>/p3_<controller>.pt` per controller.
    C3: `c3_weights` (a single PPO trained on oracle state, "option B") or, if `c3_pattern`
        (e.g. weights/c3_{perception}.zip) names an existing file for that perception, that one.
    """

    def __init__(self, p2=None, p3_dir=None, c3=None, c3_pattern=None):
        self.p2 = Path(p2) if p2 else None
        self.p3_dir = Path(p3_dir) if p3_dir else None
        self.c3 = Path(c3) if c3 else None
        self.c3_pattern = c3_pattern

    def p2_path(self):
        if self.p2:
            return self.p2
        from src.perception.tcn import DEFAULT_MODEL_PATH
        return Path(DEFAULT_MODEL_PATH)

    def p3_path(self, controller):
        return self.p3_dir / f"p3_{controller}.pt" if self.p3_dir else None

    def c3_path(self, perception):
        if self.c3_pattern:
            cand = Path(self.c3_pattern.format(perception=perception))
            if cand.exists():
                return cand
        return self.c3

    def perception_weights(self, perception, controller):
        if perception == "p2_tcn":
            return self.p2_path()
        if perception == "p3_aware":
            return self.p3_path(controller)
        return None

    def controller_weights(self, perception, controller):
        return self.c3_path(perception) if controller == "c3_ppo" else None

    def missing(self, perception, controller):
        """None if the cell can run, else a short reason."""
        pw = self.perception_weights(perception, controller)
        if perception in ("p2_tcn", "p3_aware") and (pw is None or not Path(pw).exists()):
            return f"{perception} weights missing ({pw})"
        cw = self.controller_weights(perception, controller)
        if controller == "c3_ppo" and (cw is None or not Path(cw).exists()):
            return f"c3_ppo weights missing ({cw})"
        return None

    def perception_kwargs(self, perception, controller):
        pw = self.perception_weights(perception, controller)
        return {"model_path": pw, "p3_weights": pw}

    def controller_kwargs(self, perception, controller):
        return {"c3_weights": self.controller_weights(perception, controller)}


def check_p3_peaks(resolver, cells, peak, tol=1e-9):
    """P3 weights are trained for one exo peak; return a message per file trained for another one."""
    problems = []
    for pn, cn in cells:
        path = resolver.perception_weights(pn, cn) if pn == "p3_aware" else None
        if path is None or not Path(path).exists():
            continue
        import torch
        trained = torch.load(str(path), map_location="cpu", weights_only=False).get("meta", {}).get("peak")
        if trained is not None and abs(float(trained) - float(peak)) > tol:
            problems.append(f"{path} was trained for --peak {trained}, but the run uses --peak {peak}")
    return problems


def sha256(path, n=12):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def _git(cwd):
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True, timeout=10)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True, timeout=10)
        commit = out.stdout.strip()
        if not commit:
            return "not a git repository"
        return commit + (" (+uncommitted changes)" if dirty.stdout.strip() else "")
    except Exception:  # noqa: BLE001
        return "unknown"


def _versions():
    out = {"python": platform.python_version(), "platform": platform.platform()}
    for name in ("numpy", "scipy", "pandas", "torch", "stable_baselines3", "mujoco", "gymnasium"):
        try:
            out[name] = __import__(name).__version__
        except Exception:  # noqa: BLE001
            out[name] = None
    return out


def _weight_info(path):
    path = Path(path)
    info = {"sha256": sha256(path), "bytes": path.stat().st_size}
    try:
        if path.suffix == ".pt":
            import torch
            meta = torch.load(str(path), map_location="cpu", weights_only=False).get("meta", {})
            info["meta"] = {k: v for k, v in meta.items() if k in (
                "kind", "controller", "trained_on", "steps", "episodes", "val", "gates", "peak", "seed")}
        elif path.suffix == ".zip" and path.with_suffix(".json").exists():
            info["meta"] = json.loads(path.with_suffix(".json").read_text())
    except Exception as exc:  # noqa: BLE001
        info["meta_error"] = str(exc)
    return info


# ----------------------------------------------------------------------------- run dir
class RunDir:
    def __init__(self, path):
        self.path = Path(path)
        for sub in SUBDIRS:
            (self.path / sub).mkdir(parents=True, exist_ok=True)

    def __getattr__(self, name):  # run.tables, run.figures, ...
        if name in SUBDIRS:
            return self.path / name
        raise AttributeError(name)

    @property
    def summary_csv(self):
        return self.path / "summary.csv"

    def rel(self, p):
        try:
            return str(Path(p).resolve().relative_to(self.path.resolve()))
        except ValueError:
            return str(p)

    def adopt_weight(self, src, name=None):
        """Copy a weight file (and its .json sidecar) into weights/ unless it is already there."""
        src = Path(src)
        dst = self.weights / (name or src.name)
        if dst.resolve() != src.resolve():
            dst.write_bytes(src.read_bytes())
            if src.suffix == ".zip" and src.with_suffix(".json").exists():
                dst.with_suffix(".json").write_bytes(src.with_suffix(".json").read_bytes())
        return dst

    # ------------------------------------------------------------- manifest
    def write_manifest(self, config=None, weight_files=(), cwd=None):
        """Merge new information into manifest.json (keeps what earlier steps wrote)."""
        path = self.path / "manifest.json"
        manifest = json.loads(path.read_text()) if path.exists() else {}
        manifest.setdefault("created", time.strftime("%Y-%m-%d %H:%M:%S"))
        manifest["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        manifest.setdefault("steps", []).append({"argv": sys.argv, "time": manifest["updated"]})
        manifest["project_git"] = _git(PROJECT_ROOT)
        manifest["simulator_git"] = _git(cwd or Path.cwd())
        manifest["versions"] = _versions()
        if config:
            manifest.setdefault("config", {}).update(config)
        weights = manifest.setdefault("weights", {})
        for w in weight_files:
            if w and Path(w).exists():
                weights[self.rel(w)] = _weight_info(w)
        gates = {}
        for name, info in weights.items():
            meta = info.get("meta", {})
            if meta.get("kind") == "control_aware" and "gates" in meta:
                gates[meta.get("controller", name)] = meta["gates"]
        if gates:
            manifest["p3_gates"] = gates
        path.write_text(json.dumps(manifest, indent=2, default=str))
        return manifest

    # ------------------------------------------------------------- mapping
    def video_index(self):
        path = self.videos / "index.json"
        return json.loads(path.read_text()) if path.exists() else []

    def add_video(self, file, condition, seed, cells, steps=None):
        entries = [e for e in self.video_index() if e["file"] != self.rel(file)]
        entries.append({"file": self.rel(file), "condition": condition, "seed": seed, "steps": steps,
                        "cells": [{"perception": p, "controller": c, "row": r, "col": k}
                                  for (p, c, r, k) in cells]})
        (self.videos / "index.json").write_text(json.dumps(entries, indent=2))

    def write_mapping(self):
        """mapping.csv: (condition, perception, controller, seed) -> metrics, log, video, weights."""
        import pandas as pd

        if not self.summary_csv.exists():
            return None
        df = pd.read_csv(self.summary_csv)
        for col in ("perception_weights", "controller_weights"):
            df[col] = df[col].fillna("") if col in df else ""
        videos = {}
        for e in self.video_index():
            for c in e["cells"]:
                videos[(e["condition"], c["perception"], c["controller"], int(e["seed"]))] = \
                    (e["file"], f"row {c['row'] + 1}, column {c['col'] + 1}")
        rows = []
        for _, r in df.iterrows():
            key = (r["condition"], r["perception"], r["controller"], int(r["seed"]))
            log = Path("runs") / f"{key[0]}_{key[1]}_{key[2]}_{key[3]}.npz"
            video, tile = videos.get(key, ("", ""))
            rows.append({
                "condition": key[0], "perception": key[1], "controller": key[2], "seed": key[3],
                "env": r.get("env", ""),
                "log_file": str(log) if (self.path / log).exists() else "",
                "video_file": video, "video_tile": tile,
                "perception_weights": r.get("perception_weights", ""),
                "controller_weights": r.get("controller_weights", ""),
                "angle_rmse": r.get("angle_rmse"), "ctrl_dev_rmse": r.get("ctrl_dev_rmse"),
                "human_effort": r.get("human_effort"), "fell": r.get("fell"),
            })
        out = self.path / "mapping.csv"
        with out.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        return out

    # ------------------------------------------------------------- index
    def write_index(self):
        def listing(sub, pattern="*"):
            d = self.path / sub
            files = sorted(p for p in d.glob(pattern) if p.is_file())
            return [f"- `{sub}/{p.name}` ({p.stat().st_size / 1024:.0f} KB)" for p in files] or ["- (none)"]

        manifest = json.loads((self.path / "manifest.json").read_text()) if (self.path / "manifest.json").exists() else {}
        cfg = manifest.get("config", {})
        L = [f"# Results: {self.path.name}", "",
             f"Created {manifest.get('created', '?')}, last updated {manifest.get('updated', '?')} | "
             f"project commit {manifest.get('project_git', '?')}", ""]
        if cfg:
            L += ["## Settings", ""] + [f"- **{k}**: {v}" for k, v in cfg.items()] + [""]
        L += ["## Where is what", "",
              "- `report.md` - written results: tables (mean ± sd), ANOVA (RQ1), rankings",
              "- `mapping.csv` - for every (condition, perception, controller, seed): metrics, per-step log, video, weights used",
              "- `manifest.json` - exact settings, code versions, weight hashes, learned P3 gates",
              "- `summary.csv` - raw per-episode metrics", ""]
        for title, sub, pat in (("Tables (CSV)", "tables", "*.csv"), ("Figures", "figures", "*.png"),
                                ("Videos", "videos", "*.mp4"), ("Weights", "weights", "*")):
            L += [f"## {title}", ""] + listing(sub, pat) + [""]
        runs = len(list((self.path / "runs").glob("*.npz")))
        L += ["## Per-step logs", "", f"- `runs/` holds {runs} episode logs (one `.npz` per mapping.csv row)", ""]
        videos = self.video_index()
        if videos:
            L += ["## Video contents", ""]
            for e in videos:
                cells = ", ".join(f"{c['perception']}×{c['controller']}" for c in e["cells"])
                L.append(f"- `{e['file']}`: condition **{e['condition']}**, seed {e['seed']}; tiles: {cells}")
            L.append("")
        if manifest.get("p3_gates"):
            L += ["## Learned P3 gates (1 = sensor group fully used, 0 = switched off)", ""]
            groups = list(next(iter(manifest["p3_gates"].values())))
            L += ["| trained against | " + " | ".join(groups) + " |", "|---|" + "---|" * len(groups)]
            for ctrl, g in manifest["p3_gates"].items():
                L.append(f"| {ctrl} | " + " | ".join(f"{g[k]:.2f}" for k in groups) + " |")
            L.append("")
        (self.path / "index.md").write_text("\n".join(L))
        return self.path / "index.md"
