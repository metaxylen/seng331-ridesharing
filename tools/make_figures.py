"""Regenerate every figure into figures/ from results/ (PLAN.md T4.2).

    python tools/make_figures.py [--no-gif]

Fixed file names: q_t_base.png, b_t_base.png, l_t_base.png, hist_base.png, ci_pilot.png,
factorial_effects.png, sweep_drivers.png, animation_base.gif, plus extras
(factorial_interactions.png, policy_comparison.png, sweep_delay.png, sweep_utilization.png,
factorial_effects_*.png). Needs results/ from ``tools/run_experiments.py``.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ridesim import plots
from ridesim.analysis import confidence_interval
from ridesim.animation import animate

RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
ANIMATION_MINUTES = 60.0       # PLAN T4.1: first hour of the shift


def save(fig, name: str) -> None:
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / name, dpi=150)
    plt.close(fig)
    print("wrote", FIGURES / name)


def with_mean_line(fig, trace, t_end: float, label: str, color: str = plots.RED):
    """Draw the time-weighted average of a trace as a dashed horizontal line (adds a legend)."""
    from ridesim.stats import time_average

    ax = fig.axes[0]
    m = time_average(trace, t_end)
    ax.axhline(m, color=color, linestyle=":", linewidth=1.8, label=f"{label} = {m:.2f}")
    ax.legend(frameon=False, loc="upper center", fontsize=9)
    fig.tight_layout()
    return fig


def base_result():
    with open(RESULTS / "base_replication.pkl", "rb") as fh:
        return pickle.load(fh)


def ci_figure(summary: dict):
    """Pilot (n0 = 10) versus adjusted (n = n*) intervals for the two delay measures, with beta band."""
    pilot = pd.read_csv(RESULTS / "pilot_ci.csv").set_index("label")
    adj = pd.read_csv(RESULTS / "pilot_adjusted_ci.csv").set_index("label")
    n_adj = int(adj["n"].iloc[0])
    rows = []
    for measure, nice in (("avg_queue_delay", "queue delay D"), ("avg_time_in_queue_all", "time in queue (all riders)")):
        for src, n in ((pilot, 10), (adj, n_adj)):
            r = src.loc[measure]
            rows.append({"label": f"{nice}, n = {n}", "mean": r["mean"], "low": r["low"], "high": r["high"]})
    fig = plots.plot_ci(pd.DataFrame(rows))
    ax = fig.axes[0]
    beta = summary["pilot"]["beta_min"]
    centre = float(adj.loc["avg_queue_delay", "mean"])
    ax.axvspan(centre - beta, centre + beta, color=plots.GREEN, alpha=0.15, label=f"headline mean ± β (β = {beta} min)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=9)
    ax.set_xlabel("Average delay in minutes, estimate with 95% confidence interval")
    plots._title(ax, f"Pilot (n = 10) versus adjusted (n = {n_adj}) 95% CI", size=12)
    fig.tight_layout()
    return fig


UNITS = {"avg_queue_delay": "minutes", "avg_rider_wait": "minutes", "abandonment_rate": "fraction",
         "utilization_trip": "fraction", "utilization_busy": "fraction", "avg_Q": "requests"}


def effects_figure(effects: pd.DataFrame, resp: str):
    """Factorial effects of one response; x label states the real unit (+ level = 30 drivers, nearest, x1.2)."""
    fig = plots.plot_factorial(effects[effects.response == resp])
    fig.axes[0].set_xlabel(f"Effect on {resp} in {UNITS[resp]} (high level minus low level)")
    fig.tight_layout()
    return fig


def interaction_figure(fact: pd.DataFrame):
    """Interaction plots: mean response for each pair of factors (the third is averaged out)."""
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.2), sharey="row")
    pairs = [("n_drivers", "demand_scale"), ("policy", "demand_scale"), ("n_drivers", "policy")]
    colors = [plots.BLUE, plots.ORANGE]
    for row, (resp, label) in enumerate((("avg_queue_delay", "Average queue delay (min)"),
                                         ("abandonment_rate", "Abandonment rate (fraction)"))):
        for col, (x, line) in enumerate(pairs):
            ax = axes[row, col]
            xs = sorted(fact[x].unique(), key=lambda v: (isinstance(v, str), v))
            for j, lv in enumerate(sorted(fact[line].unique(), key=lambda v: (isinstance(v, str), v))):
                ys = [fact[(fact[x] == xv) & (fact[line] == lv)][resp].mean() for xv in xs]
                ax.plot(range(len(xs)), ys, marker="o", linewidth=2, color=colors[j], label=f"{line} = {lv}")
            ax.set_xticks(range(len(xs)))
            ax.set_xticklabels([str(v) for v in xs])
            ax.set_xlabel(x)
            if col == 0:
                ax.set_ylabel(label)
            ax.legend(frameon=False, fontsize=9)
            ax.grid(True, color="#E3E3E3")
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
    fig.suptitle("Factorial interaction plots (non-parallel lines mean an interaction)", fontweight="bold")
    fig.tight_layout()
    return fig


def policy_figure(points: pd.DataFrame):
    """Random versus nearest at the eight design points of the factorial (mean with 95% CI)."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    groups = points[["n_drivers", "demand_scale"]].drop_duplicates().sort_values(["n_drivers", "demand_scale"])
    labels = [f"{int(d)} drivers\ndemand ×{s}" for d, s in groups.itertuples(index=False)]
    x = np.arange(len(groups))
    for ax, (resp, ylabel) in zip(axes, (("avg_queue_delay", "Average queue delay (min)"),
                                         ("avg_rider_wait", "Average rider wait (min)")), strict=True):
        for k, (policy, color) in enumerate((("random", plots.ORANGE), ("nearest", plots.BLUE))):
            vals, errs = [], []
            for d, s in groups.itertuples(index=False):
                r = points[(points.n_drivers == d) & (points.demand_scale == s) & (points.policy == policy)].iloc[0]
                vals.append(r[f"{resp}_mean"])
                errs.append(r[f"{resp}_hw"])
            ax.bar(x + (k - 0.5) * 0.38, vals, 0.38, yerr=errs, capsize=3, color=color, label=policy)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_ylim(top=ax.get_ylim()[1] * 1.18)
        ax.legend(title="policy", frameon=False, loc="upper center", ncol=2)
        ax.grid(True, axis="y", color="#E3E3E3")
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.suptitle("Dispatch policy comparison at the eight design points (95% CI)", fontweight="bold")
    fig.tight_layout()
    return fig


def sweep_figure(sweep: pd.DataFrame, y: str, title: str, ylabel: str, ylim_zero: bool = True):
    fig = plots.plot_sweep(sweep, "n_drivers", y, hue="policy")
    ax = fig.axes[0]
    ax.set_xlabel("Number of drivers")
    ax.set_ylabel(ylabel)
    plots._title(ax, title)
    ax.set_xticks(sorted(sweep["n_drivers"].unique()))
    if ylim_zero:
        ax.set_ylim(bottom=0)
    fig.tight_layout()
    return fig


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-gif", action="store_true", help="skip the animation (slow)")
    args = ap.parse_args()
    summary = json.loads((RESULTS / "summary.json").read_text())

    res = base_result()
    t_end = res.cfg.horizon_min
    save(with_mean_line(plots.plot_queue(res), res.q_trace, t_end, "time-average Q"), "q_t_base.png")
    save(plots.plot_busy(res), "b_t_base.png")
    save(with_mean_line(plots.plot_in_system(res), res.l_trace, t_end, "time-average L"), "l_t_base.png")
    save(plots.plot_histograms(res), "hist_base.png")
    save(ci_figure(summary), "ci_pilot.png")

    effects = pd.read_csv(RESULTS / "exp_factorial_effects.csv")
    save(effects_figure(effects, "avg_queue_delay"), "factorial_effects.png")
    for resp in ("abandonment_rate", "avg_rider_wait", "avg_Q", "utilization_trip"):
        save(effects_figure(effects, resp), f"factorial_effects_{resp}.png")

    fact = pd.read_csv(RESULTS / "exp_factorial.csv")
    points = pd.read_csv(RESULTS / "exp_factorial_points.csv")
    save(interaction_figure(fact), "factorial_interactions.png")
    save(policy_figure(points), "policy_comparison.png")

    sweep = pd.read_csv(RESULTS / "exp_sweep.csv")
    save(sweep_figure(sweep, "abandonment_rate", "Abandonment rate versus fleet size", "Abandonment rate (mean, 95% CI)"),
         "sweep_drivers.png")
    save(sweep_figure(sweep, "avg_queue_delay", "Average queue delay versus fleet size", "Queue delay (min, mean, 95% CI)"),
         "sweep_delay.png")
    save(sweep_figure(sweep, "utilization_busy", "Driver utilization versus fleet size",
                      "Utilization B(t)/N (mean, 95% CI)"), "sweep_utilization.png")

    if not args.no_gif:
        first_hour = SimpleNamespace(events=[e for e in res.events if e["t"] <= ANIMATION_MINUTES])
        FIGURES.mkdir(exist_ok=True)
        animate(first_hour, fps=20, minutes_per_frame=0.5, out_gif=str(FIGURES / "animation_base.gif"))
        size = (FIGURES / "animation_base.gif").stat().st_size / 1e6
        print(f"wrote {FIGURES / 'animation_base.gif'} ({size:.1f} MB)")
    _ = confidence_interval  # re-exported for notebooks that import this module's helpers


if __name__ == "__main__":
    main()
