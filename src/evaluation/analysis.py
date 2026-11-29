"""Tables, interaction statistics and figures for a run_matrix.py summary.csv."""
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

REFERENCE_PERCEPTION = "oracle"
REFERENCE_CONTROLLER = "c0_zero"

# metrics that are also reported relative to the same condition+seed with the exo off (controller c0_zero)
REL_BASE_METRICS = ("human_effort", "plantarflexor_effort", "plantarflexor_effort_r", "plantarflexor_effort_l",
                    "effort_soleus", "effort_gastroc", "effort_tibant", "effort_other", "pf_muscle_torque_mean_nm")
# effort-type metrics that are additionally reported on episodes WITHOUT a fall (a fall shortens the episode)
NOFALL_METRICS = ("human_effort_rel_pct", "plantarflexor_effort_rel_pct", "pf_muscle_torque_rel_pct")
# only simulated with the real muscle model (NaN in the kinematic proxy)
SYSTEM_METRICS = ("human_effort_rel_pct", "plantarflexor_effort_rel_pct", "plantarflexor_effort_r_rel_pct",
                  "plantarflexor_effort_l_rel_pct", "effort_soleus_rel_pct", "effort_gastroc_rel_pct",
                  "effort_tibant_rel_pct", "effort_other_rel_pct", "pf_muscle_torque_rel_pct",
                  "exo_torque_mean_nm", "pf_torque_exo_share_pct", "ankle_rom_asym_pct")

# metric -> (label, lower_is_better)
METRICS = {
    "ctrl_dev_rmse": ("command deviation from oracle-state command (ctrl units)", True),
    "angle_rmse": ("ankle angle RMSE (rad)", True),
    "velocity_rmse": ("ankle velocity RMSE (rad/s)", True),
    "stance_acc": ("stance detection accuracy", False),
    "human_effort_rel_pct": ("human muscle effort vs exo off (%)", True),
    "plantarflexor_effort_rel_pct": ("plantarflexor effort vs exo off (%)", True),
    "plantarflexor_effort_r_rel_pct": ("right-leg plantarflexor effort vs exo off (%)", True),
    "plantarflexor_effort_l_rel_pct": ("left-leg plantarflexor effort vs exo off (%)", True),
    "effort_soleus_rel_pct": ("soleus effort vs exo off (%)", True),
    "effort_gastroc_rel_pct": ("gastrocnemius effort vs exo off (%)", True),
    "effort_tibant_rel_pct": ("tibialis anterior effort vs exo off (%)", True),
    "effort_other_rel_pct": ("all other muscles' effort vs exo off (%)", True),
    "pf_muscle_torque_rel_pct": ("plantarflexion torque delivered by muscles vs exo off (%)", True),
    "exo_torque_mean_nm": ("mean exo torque (Nm)", False),
    "pf_torque_exo_share_pct": ("share of plantarflexion torque delivered by the exo (%)", False),
    "ankle_rom_asym_pct": ("ankle range-of-motion asymmetry right-left (%)", True),
    "fell_rate": ("fall rate", True),
    "mean_speed": ("mean walking speed (m/s)", False),
    "perception_ms": ("perception compute time (ms / step)", True),
}


def load_summary(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    for col in ("ended_early", "fell"):
        df[col] = df[col].astype(str).str.lower().isin(("true", "1"))
    df["fell_rate"] = df["fell"].astype(float)
    for metric in REL_BASE_METRICS + ("exo_torque_mean_nm", "pf_torque_exo_share_pct", "ankle_rom_asym_pct"):
        if metric not in df:  # summaries written before the mechanism metrics existed
            df[metric] = np.nan
    base = df[df.controller == REFERENCE_CONTROLLER].groupby(["condition", "seed"])
    for metric in REL_BASE_METRICS:
        ref = base[metric].mean().rename("ref")
        merged = df.join(ref, on=["condition", "seed"])
        df[f"{metric}_rel_pct"] = 100.0 * (merged[metric] - merged["ref"]) / merged["ref"]
    df["pf_muscle_torque_rel_pct"] = df.pop("pf_muscle_torque_mean_nm_rel_pct") if "pf_muscle_torque_mean_nm_rel_pct" in df else np.nan
    for metric in NOFALL_METRICS:  # effort of an episode that ended in a fall is averaged over a shortened walk
        df[f"{metric}_nofall"] = df[metric].where(~df["fell"])
    return df


def main_axes(df):
    perceptions = [p for p in df.perception.unique() if p != REFERENCE_PERCEPTION]
    controllers = [c for c in df.controller.unique() if c != REFERENCE_CONTROLLER]
    return perceptions, controllers


def has_values(df, metric) -> bool:
    return metric in df and bool(np.isfinite(df[metric]).any())


def cell_matrix(df, metric, condition, agg="mean") -> pd.DataFrame:
    perceptions, controllers = main_axes(df)
    sub = df[(df.condition == condition) & df.perception.isin(perceptions) & df.controller.isin(controllers)]
    return sub.pivot_table(index="perception", columns="controller", values=metric, aggfunc=agg) \
              .reindex(index=perceptions, columns=controllers)


def two_way_anova(df, metric, condition) -> dict:
    """Balanced two-way ANOVA (perception x controller, seeds = replicates).

    The INTERACTION term is the statistical form of research question 1: does the
    effect of the perception method depend on the controller it is paired with?
    """
    from scipy.stats import f as f_dist

    perceptions, controllers = main_axes(df)
    sub = df[(df.condition == condition) & df.perception.isin(perceptions) & df.controller.isin(controllers)]
    seeds = sorted(sub.seed.unique())
    a, b, r = len(perceptions), len(controllers), len(seeds)
    if a < 2 or b < 2 or r < 2:
        return {"valid": False, "reason": "need >= 2 perceptions, >= 2 controllers and >= 2 seeds"}
    y = np.full((a, b, r), np.nan)
    for i, p in enumerate(perceptions):
        for j, c in enumerate(controllers):
            for k, s in enumerate(seeds):
                v = sub[(sub.perception == p) & (sub.controller == c) & (sub.seed == s)][metric]
                if len(v):
                    y[i, j, k] = float(v.iloc[0])
    if not np.all(np.isfinite(y)):
        return {"valid": False, "reason": "metric missing/non-finite for some cells"}
    grand = y.mean()
    mi, mj, mij = y.mean(axis=(1, 2)), y.mean(axis=(0, 2)), y.mean(axis=2)
    ss_p = b * r * np.sum((mi - grand) ** 2)
    ss_c = a * r * np.sum((mj - grand) ** 2)
    ss_int = r * np.sum((mij - mi[:, None] - mj[None, :] + grand) ** 2)
    ss_e = np.sum((y - mij[:, :, None]) ** 2)
    df_p, df_c, df_int, df_e = a - 1, b - 1, (a - 1) * (b - 1), a * b * (r - 1)
    ms_e = ss_e / df_e
    out = {"valid": True, "n_seeds": r, "df_error": df_e}
    for name, ss, d in (("perception", ss_p, df_p), ("controller", ss_c, df_c), ("interaction", ss_int, df_int)):
        if ms_e > 1e-18:
            F = (ss / d) / ms_e
            out[f"F_{name}"], out[f"p_{name}"] = float(F), float(f_dist.sf(F, d, df_e))
        else:
            out[f"F_{name}"], out[f"p_{name}"] = float("inf") if ss > 0 else 0.0, 0.0 if ss > 0 else 1.0
        out[f"eta2_{name}"] = float(ss / (ss_p + ss_c + ss_int + ss_e)) if (ss_p + ss_c + ss_int + ss_e) > 0 else 0.0
    return out


def ranking_by_controller(df, metric, condition, lower_is_better=True) -> dict:
    m = cell_matrix(df, metric, condition)
    order = {}
    for c in m.columns:
        col = m[c].dropna().sort_values(ascending=lower_is_better)
        order[c] = list(col.index)
    orders = list(order.values())
    return {"best_per_controller": {c: (o[0] if o else None) for c, o in order.items()},
            "order_per_controller": order,
            "same_order_for_all_controllers": all(o == orders[0] for o in orders) if orders else None}


# ----------------------------------------------------------------- rendering
def _md_table(frame: pd.DataFrame, digits=4, index_name="") -> str:
    cols = [index_name] + [str(c) for c in frame.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for idx, row in frame.iterrows():
        cells = [f"{v:.{digits}g}" if isinstance(v, (float, np.floating)) and np.isfinite(v) else
                 ("n/a" if isinstance(v, (float, np.floating)) else str(v)) for v in row.values]
        lines.append("| " + " | ".join([str(idx)] + cells) + " |")
    return "\n".join(lines)


def _mean_sd_table(df, metric, condition):
    mean = cell_matrix(df, metric, condition, "mean")
    sd = cell_matrix(df, metric, condition, "std")
    out = mean.copy().astype(object)
    for i in mean.index:
        for j in mean.columns:
            m_, s_ = mean.loc[i, j], sd.loc[i, j]
            out.loc[i, j] = "n/a" if not np.isfinite(m_) else f"{m_:.4g} ± {0 if not np.isfinite(s_) else s_:.2g}"
    return out


def nofall_table(df, metric, condition) -> pd.DataFrame:
    """perception x controller cells of `metric` over the seeds that did not fall: 'mean ± sd (n=k of N)'."""
    perceptions, controllers = main_axes(df)
    sub = df[(df.condition == condition) & df.perception.isin(perceptions) & df.controller.isin(controllers)]
    table = pd.DataFrame(index=perceptions, columns=controllers, dtype=object)
    for p in perceptions:
        for c in controllers:
            cell = sub[(sub.perception == p) & (sub.controller == c)]
            values = cell[f"{metric}_nofall"].dropna()
            if len(cell) == 0:
                continue
            table.loc[p, c] = (f"{values.mean():.3g} ± {values.std(ddof=1):.2g} (n={len(values)} of {len(cell)})"
                               if len(values) > 1 else f"{values.mean():.3g} (n={len(values)} of {len(cell)})"
                               if len(values) == 1 else f"no fall-free seed (0 of {len(cell)})")
    return table


def make_figures(df, out_dir: Path, metrics):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    conditions = list(df.condition.unique())
    perceptions, controllers = main_axes(df)
    files = []
    for metric in metrics:
        label, lower = METRICS[metric]
        fig, axes = plt.subplots(1, len(conditions), figsize=(3.6 * len(conditions) + 1, 3.2), squeeze=False)
        vals = np.concatenate([cell_matrix(df, metric, c).values.ravel() for c in conditions])
        vmin, vmax = np.nanmin(vals), np.nanmax(vals)
        for ax, cond in zip(axes[0], conditions):
            m = cell_matrix(df, metric, cond)
            im = ax.imshow(m.values.astype(float), cmap="viridis_r" if lower else "viridis", vmin=vmin, vmax=vmax)
            ax.set_xticks(range(len(controllers)), controllers, rotation=30, ha="right")
            ax.set_yticks(range(len(perceptions)), perceptions)
            ax.set_title(cond)
            for i in range(len(perceptions)):
                for j in range(len(controllers)):
                    v = m.values[i, j]
                    ax.text(j, i, "n/a" if not np.isfinite(v) else f"{v:.3g}", ha="center", va="center",
                            color="white", fontsize=9)
        fig.suptitle(label, fontsize=10)
        fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.8)
        path = out_dir / "figures" / f"heatmap_{metric}.png"
        fig.savefig(path, dpi=130, bbox_inches="tight")
        plt.close(fig)
        files.append(f"figures/{path.name}")

        fig, axes = plt.subplots(1, len(conditions), figsize=(3.4 * len(conditions) + 1, 3.0), squeeze=False, sharey=True)
        for ax, cond in zip(axes[0], conditions):
            mean = cell_matrix(df, metric, cond, "mean")
            sem = cell_matrix(df, metric, cond, "sem")
            for p in perceptions:
                ax.errorbar(range(len(controllers)), mean.loc[p].values, yerr=sem.loc[p].values,
                            marker="o", capsize=3, label=p)
            ax.set_xticks(range(len(controllers)), controllers, rotation=30, ha="right")
            ax.set_title(cond)
            ax.grid(alpha=0.3)
        axes[0][0].set_ylabel(label, fontsize=8)
        axes[0][-1].legend(fontsize=8)
        fig.suptitle("Interaction plot: parallel lines = no perception x controller interaction", fontsize=9, y=1.06)
        path = out_dir / "figures" / f"interaction_{metric}.png"
        fig.savefig(path, dpi=130, bbox_inches="tight")
        plt.close(fig)
        files.append(f"figures/{path.name}")
    return files


# ----------------------------------------------------------------- statistics tables
def _holm(pvals):
    """Holm-Bonferroni adjusted p-values (same order as the input)."""
    order = np.argsort(pvals)
    m = len(pvals)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * pvals[idx])
        adj[idx] = min(1.0, running)
    return adj


def cell_statistics(df, metrics) -> pd.DataFrame:
    """Long table: condition, perception, controller (incl. the references), metric, n, mean, sd, sem, 95% CI, median."""
    from scipy.stats import t as t_dist

    rows = []
    for (cond, pn, cn), g in df.groupby(["condition", "perception", "controller"]):
        for metric in metrics:
            v = g[metric].to_numpy(dtype=float)
            v = v[np.isfinite(v)]
            n = len(v)
            if n == 0:
                continue
            sd = float(np.std(v, ddof=1)) if n > 1 else float("nan")
            sem = sd / np.sqrt(n) if n > 1 else float("nan")
            half = float(t_dist.ppf(0.975, n - 1) * sem) if n > 1 else float("nan")
            rows.append({"condition": cond, "perception": pn, "controller": cn, "metric": metric, "n": n,
                         "mean": float(v.mean()), "sd": sd, "sem": sem, "ci95_low": float(v.mean()) - half,
                         "ci95_high": float(v.mean()) + half, "median": float(np.median(v))})
    return pd.DataFrame(rows)


def pairwise_perception_tests(df, metrics) -> pd.DataFrame:
    """Paired (by seed) comparison of every two perceptions under each controller.

    Columns: mean_diff = mean(a) - mean(b), paired t-test, Wilcoxon signed-rank, Cohen's dz, Holm-adjusted
    p over all pairs of one (condition, controller, metric), and which of the two is better."""
    from scipy.stats import ttest_rel, wilcoxon

    perceptions, controllers = main_axes(df)
    rows = []
    for cond in df.condition.unique():
        for cn in controllers:
            for metric in metrics:
                lower = METRICS[metric][1]
                sub = df[(df.condition == cond) & (df.controller == cn) & df.perception.isin(perceptions)]
                piv = sub.pivot_table(index="seed", columns="perception", values=metric, aggfunc="mean")
                group = []
                for a, b in combinations([p for p in perceptions if p in piv.columns], 2):
                    both = piv[[a, b]].dropna()
                    d = (both[a] - both[b]).to_numpy(dtype=float)
                    n = len(d)
                    if n < 2:
                        continue
                    sd = float(np.std(d, ddof=1))
                    mean_d = float(d.mean())
                    if sd > 1e-12:
                        t_p = float(ttest_rel(both[a], both[b]).pvalue)
                        dz = mean_d / sd
                    else:
                        t_p, dz = (1.0 if abs(mean_d) < 1e-12 else 0.0), (0.0 if abs(mean_d) < 1e-12 else float("inf"))
                    try:
                        w_p = float(wilcoxon(d).pvalue) if np.any(np.abs(d) > 1e-12) else 1.0
                    except ValueError:
                        w_p = float("nan")
                    better = a if ((mean_d < 0) == lower) else b
                    group.append({"condition": cond, "controller": cn, "metric": metric, "a": a, "b": b, "n": n,
                                  "mean_a": float(piv[a].mean()), "mean_b": float(piv[b].mean()),
                                  "mean_diff": mean_d, "cohens_dz": dz, "p_ttest": t_p, "p_wilcoxon": w_p,
                                  "better": "tie" if abs(mean_d) < 1e-12 else better})
                if group:
                    adj = _holm(np.array([g["p_ttest"] for g in group]))
                    for g, pa in zip(group, adj):
                        g["p_ttest_holm"] = float(pa)
                    rows += group
    return pd.DataFrame(rows)


def anova_table(df, metrics) -> pd.DataFrame:
    rows = []
    for cond in df.condition.unique():
        for metric in metrics:
            a = two_way_anova(df, metric, cond)
            if a.get("valid"):
                for term in ("perception", "controller", "interaction"):
                    rows.append({"condition": cond, "metric": metric, "term": term, "F": a[f"F_{term}"],
                                 "p": a[f"p_{term}"], "eta2": a[f"eta2_{term}"], "n_seeds": a["n_seeds"],
                                 "df_error": a["df_error"]})
    return pd.DataFrame(rows)


def write_tables(df, out_dir: Path, metrics):
    """CSV tables into out_dir/tables. Returns the list of written file names."""
    tdir = out_dir / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    written = []

    def save(frame, name):
        if frame is not None and len(frame):
            frame.to_csv(tdir / name, index=False)
            written.append(f"tables/{name}")

    save(cell_statistics(df, [m for m in metrics if m in df]), "cell_statistics.csv")
    pairs = pairwise_perception_tests(df, [m for m in metrics if m in METRICS])
    save(pairs, "pairwise_perception_tests.csv")
    if len(pairs):  # RQ2: control-aware P3 against the two baselines
        save(pairs[(pairs.a == "p3_aware") | (pairs.b == "p3_aware")], "rq2_p3_vs_baselines.csv")
    save(anova_table(df, [m for m in metrics if m in METRICS]), "anova_perception_x_controller.csv")
    for cond in df.condition.unique():  # paper-style matrices "mean ± sd" per metric
        for metric in metrics:
            if metric in METRICS and has_values(df, metric):
                m = _mean_sd_table(df, metric, cond)
                m.index.name = "perception \\ controller"
                m.to_csv(tdir / f"matrix_{metric}_{cond}.csv")
                written.append(f"tables/matrix_{metric}_{cond}.csv")
    return written


def make_bar_figures(df, out_dir: Path, metrics):
    """Grouped bars (mean ± sd over seeds): groups = condition, bars = perception, one panel per controller."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    perceptions, controllers = main_axes(df)
    conditions = list(df.condition.unique())
    files = []
    for metric in metrics:
        label, _ = METRICS[metric]
        fig, axes = plt.subplots(1, len(controllers), figsize=(3.8 * len(controllers) + 0.5, 3.4), squeeze=False, sharey=True)
        width = 0.8 / max(len(perceptions), 1)
        for ax, cn in zip(axes[0], controllers):
            for k, pn in enumerate(perceptions):
                means, sds = [], []
                for cond in conditions:
                    v = df[(df.condition == cond) & (df.perception == pn) & (df.controller == cn)][metric].to_numpy(float)
                    v = v[np.isfinite(v)]
                    means.append(v.mean() if len(v) else np.nan)
                    sds.append(v.std(ddof=1) if len(v) > 1 else 0.0)
                ax.bar(np.arange(len(conditions)) + k * width, means, width, yerr=sds, capsize=2, label=pn)
            ax.set_xticks(np.arange(len(conditions)) + width * (len(perceptions) - 1) / 2, conditions, rotation=25)
            ax.set_title(cn)
            ax.grid(axis="y", alpha=0.3)
        axes[0][0].set_ylabel(label, fontsize=8)
        axes[0][-1].legend(fontsize=7)
        fig.suptitle(f"{label} - mean ± sd over seeds", fontsize=9)
        path = out_dir / "figures" / f"bars_{metric}.png"
        fig.savefig(path, dpi=130, bbox_inches="tight")
        plt.close(fig)
        files.append(f"figures/{path.name}")
    return files


def make_gate_figure(gates: dict, out_dir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    groups = list(next(iter(gates.values())))
    fig, ax = plt.subplots(figsize=(1.6 * len(groups) + 1.5, 3.2))
    width = 0.8 / len(gates)
    for k, (ctrl, g) in enumerate(gates.items()):
        ax.bar(np.arange(len(groups)) + k * width, [g[x] for x in groups], width, label=f"trained for {ctrl}")
    ax.set_xticks(np.arange(len(groups)) + width * (len(gates) - 1) / 2, groups, rotation=20)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("learned gate (1 = used)")
    ax.set_title("P3: which simulated sensor information each controller needs", fontsize=9)
    ax.legend(fontsize=7)
    path = out_dir / "figures" / "p3_gates.png"
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return f"figures/{path.name}"


PROFILE_SIGNALS = (  # key in the per-step log, panel title, scale
    ("true_angle", "ankle angle (deg)", 180.0 / np.pi),
    ("exo_torque", "exo torque (Nm, negative = plantarflexion)", 1.0),
    ("ankle_muscle_torque", "muscle torque at the ankle (Nm)", 1.0),
    ("soleus", "soleus activation", 1.0),
)
PROFILE_COLORS = {"c0_zero": "#7a7a7a", "c1_gait": "#1b9e77", "c2_impedance": "#d95f02", "c3_ppo": "#7570b3"}
CONTACT_N = 10.0
CYCLE_POINTS = 101


def gait_cycle_profiles(runs_dir, condition, perception="oracle", warmup=30, min_len=20, max_len=60):
    """Mean +- sd over gait cycles (heel strike to heel strike, both legs pooled) of ankle angle, exo torque,
    muscle torque at the ankle and soleus activation, per controller. Cycles come from the per-step logs.

    Returns {controller: {signal: (mean[101], sd[101], n_cycles)}}."""
    from src.common.muscles import MUSCLE_NAMES

    runs_dir = Path(runs_dir)
    soleus = [MUSCLE_NAMES.index("soleus_r"), MUSCLE_NAMES.index("soleus_l")]
    grid = np.linspace(0.0, 1.0, CYCLE_POINTS)
    out = {}
    for controller in PROFILE_COLORS:
        cycles = {k: [] for k, _, _ in PROFILE_SIGNALS}
        for path in sorted(runs_dir.glob(f"{condition}_{perception}_{controller}_*.npz")):
            with np.load(path) as z:
                if "exo_torque" not in z or "muscle_activation" not in z:
                    continue
                log = {k: z[k] for k in ("true_foot_force", "true_angle", "exo_torque", "ankle_muscle_torque",
                                         "muscle_activation")}
            if not np.any(np.isfinite(log["exo_torque"])):
                continue
            for leg in (0, 1):
                stance = log["true_foot_force"][:, leg] >= CONTACT_N
                onsets = [i for i in range(max(warmup, 1), len(stance)) if stance[i] and not stance[i - 1]]
                for a, b in zip(onsets[:-1], onsets[1:]):
                    if not (min_len <= b - a <= max_len):
                        continue
                    t = np.linspace(a, b, CYCLE_POINTS)
                    x = np.arange(a, b + 1)
                    sig = {"true_angle": log["true_angle"][:, leg], "exo_torque": log["exo_torque"][:, leg],
                           "ankle_muscle_torque": log["ankle_muscle_torque"][:, leg],
                           "soleus": log["muscle_activation"][:, soleus[leg]]}
                    for k, v in sig.items():
                        cycles[k].append(np.interp(t, x, v[a:b + 1]))
        if cycles["exo_torque"]:
            out[controller] = {k: (np.mean(v, axis=0), np.std(v, axis=0), len(v)) for k, v in cycles.items()}
    return out


def make_gait_profile_figure(out_dir: Path):
    """Figure + CSV: how each controller's torque is timed in the gait cycle (oracle perception, first condition)."""
    runs_dir = Path(out_dir) / "runs"
    if not runs_dir.exists():
        return None, None
    summary = pd.read_csv(Path(out_dir) / "summary.csv", usecols=["condition"]) if (Path(out_dir) / "summary.csv").exists() else None
    if summary is None or summary.empty:
        return None, None
    conditions = list(summary.condition.unique())
    condition = "nominal" if "nominal" in conditions else conditions[0]
    profiles = gait_cycle_profiles(runs_dir, condition)
    if not profiles or "c0_zero" not in profiles or len(profiles) < 2:
        return None, None
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(10, 6.5), sharex=True)
    rows = []
    for ax, (key, title, scale) in zip(axes.ravel(), PROFILE_SIGNALS):
        for controller, sigs in profiles.items():
            mean, sd, n = sigs[key]
            x = np.linspace(0, 100, CYCLE_POINTS)
            ax.plot(x, mean * scale, color=PROFILE_COLORS[controller], lw=1.8, label=f"{controller} (n={n})")
            ax.fill_between(x, (mean - sd) * scale, (mean + sd) * scale, color=PROFILE_COLORS[controller], alpha=0.12, lw=0)
            rows += [{"condition": condition, "controller": controller, "signal": key, "cycle_pct": float(p),
                      "mean": float(m * scale), "sd": float(d * scale), "n_cycles": n}
                     for p, m, d in zip(x, mean, sd)]
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.25)
    for ax in axes[1]:
        ax.set_xlabel("gait cycle (% from heel strike)")
    axes[0, 0].legend(fontsize=8, frameon=False)
    fig.suptitle(f"Torque timing and muscle response over the gait cycle (oracle perception, {condition}, mean ± sd over cycles)",
                 fontsize=10)
    fig.tight_layout()
    path = Path(out_dir) / "figures" / "gait_cycle_profiles.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    table = Path(out_dir) / "tables" / "gait_cycle_profiles.csv"
    table.parent.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(table, index=False)
    return f"figures/{path.name}", f"tables/{table.name}"


def build_report(summary_csv, out_dir=None) -> Path:
    summary_csv = Path(summary_csv)
    out_dir = Path(out_dir) if out_dir else summary_csv.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "figures").mkdir(exist_ok=True)
    df = load_summary(summary_csv)
    perceptions, controllers = main_axes(df)
    conditions = list(df.condition.unique())
    envs = sorted(df.env.unique())
    seeds = df.seed.nunique()
    system_ok = has_values(df, "human_effort_rel_pct")
    primary = "human_effort_rel_pct" if system_ok else "ctrl_dev_rmse"
    shown = [m for m in METRICS if has_values(df, m)]
    if not system_ok:
        shown = [m for m in shown if m not in SYSTEM_METRICS]
    if "reference" in envs:  # not simulated in the open-loop proxy
        shown = [m for m in shown if m not in ("fell_rate", "mean_speed")]
    fig_metrics = (["ctrl_dev_rmse", "angle_rmse"] if primary == "ctrl_dev_rmse" else
                   [m for m in ("ctrl_dev_rmse", "angle_rmse", primary, "plantarflexor_effort_rel_pct",
                                "pf_muscle_torque_rel_pct", "pf_torque_exo_share_pct") if m in shown])
    figs = make_figures(df, out_dir, fig_metrics) + make_bar_figures(df, out_dir, fig_metrics)
    manifest_path = out_dir / "manifest.json"
    gates = json.loads(manifest_path.read_text()).get("p3_gates") if manifest_path.exists() else None
    if gates:
        figs.append(make_gate_figure(gates, out_dir))
    profile_fig, profile_table = (make_gait_profile_figure(out_dir) if system_ok else (None, None))
    if profile_fig:
        figs.append(profile_fig)
    tables = write_tables(df, out_dir, shown) + ([profile_table] if profile_table else [])

    L = ["# Perception x controller matrix: results", ""]
    L.append(f"- environment: {', '.join(envs)} | seeds per cell: {seeds} | conditions: {', '.join(conditions)}")
    L.append(f"- perceptions: {', '.join(perceptions)} (+ `oracle` reference) | controllers: {', '.join(controllers)} (+ `c0_zero` reference)")
    L.append(f"- primary metric for RQ1: `{primary}`")
    if "reference" in envs:
        L += ["", "> **PROXY ENVIRONMENT.** The human is an open-loop replay of reference kinematics and ignores the exo.",
              "> Perception and command-deviation metrics are meaningful; human-effort / fall / speed metrics are not",
              "> simulated and must NOT be reported. Re-run with `--env sim` and the walking policy for system-level results."]
    L += ["", "Cells show mean ± sd over seeds. `ctrl_dev_rmse` = RMSE between the command the controller issued from the",
          "estimated state and the command the same controller (shadow copy) issues from perfect state, i.e. how much",
          "perception error reaches the actuator.", ""]
    for cond in conditions:
        L += [f"## Condition: {cond}", ""]
        for metric in shown:
            label, lower = METRICS[metric]
            L += [f"**{label}** ({'lower' if lower else 'higher'} is better)", "", _md_table(_mean_sd_table(df, metric, cond), index_name="perception \\ controller"), ""]
        if system_ok and bool(df[df.condition == cond].fell.any()):
            L += ["**Effort over the episodes WITHOUT a fall only** (a fall ends the walk early, so effort of fallen episodes "
                  "is not comparable; read these cells together with the fall rate above)", ""]
            for metric in ("plantarflexor_effort_rel_pct", "human_effort_rel_pct"):
                L += [f"`{metric}`", "", _md_table(nofall_table(df, metric, cond), index_name="perception \\ controller"), ""]
        a = two_way_anova(df, primary, cond)
        r = ranking_by_controller(df, primary, cond, METRICS[primary][1])
        L += [f"**Does the perception ranking depend on the controller?** (`{primary}`)", ""]
        if a.get("valid"):
            L += ["| term | F | p | eta² |", "|---|---|---|---|"]
            for term in ("perception", "controller", "interaction"):
                L.append(f"| {term} | {a[f'F_{term}']:.3g} | {a[f'p_{term}']:.3g} | {a[f'eta2_{term}']:.2f} |")
            L.append("")
        else:
            L += [f"ANOVA not available: {a.get('reason')}", ""]
        L += [f"- best perception per controller: {r['best_per_controller']}",
              f"- identical perception ordering under every controller: **{r['same_order_for_all_controllers']}**", ""]
    if system_ok:
        L += ["## How to read the mechanism metrics", "",
              "- *effort* = mean over steps of the summed squared muscle activations (a proxy, not a metabolic model); `plantarflexor` = gastrocnemius + soleus, both legs; `_r` / `_l` = one leg.",
              "- `_rel_pct` = change versus the same condition and seed with the exo off (`c0_zero`); negative = less muscle work.",
              "- `pf_muscle_torque_rel_pct`: plantarflexion torque the muscles deliver at the ankle (total actuator torque at the joint minus the exo), versus exo off.",
              "- `exo_torque_mean_nm`: mean absolute exo torque. `pf_torque_exo_share_pct`: exo / (exo + muscles) plantarflexion torque.",
              "- `ankle_rom_asym_pct`: right-left difference of the ankle range of motion in percent of its mean.",
              ] + (["- `figures/gait_cycle_profiles.png`: ankle angle, exo torque, muscle torque at the ankle and soleus activation over the gait cycle (oracle perception).", ""] if profile_fig else [""])
    L += ["## Figures", ""] + [f"- `{f}`" for f in figs] + ["", "## Tables (CSV)", ""] + [f"- `{t}`" for t in tables] + [""]
    L += ["## Notes", "",
          "- ANOVA treats seeds as replicates of a balanced two-way design; with few seeds read p-values as indicative.",
          "- A significant *interaction* term (and different best perception per controller) is evidence for research question 1.",
          "- Judge the interaction by its effect size (eta²) and by the rank agreement, not by p alone: when the error variance is",
          "  tiny (deterministic replay, many seeds) even a negligible interaction gets p << 0.05.",
          "- `oracle` and `c0_zero` are references and are excluded from the tests."]
    report = out_dir / "report.md"
    report.write_text("\n".join(L))
    return report
