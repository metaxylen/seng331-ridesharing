"""Regenerate every figure into figures/ from results/ (PLAN.md T4.2).

    python tools/make_figures.py [--no-gif]

Fixed file names: q_t_base.png, b_t_base.png, l_t_base.png, hist_base.png, ci_pilot.png,
factorial_effects.png, sweep_drivers.png, animation_base.gif, animation_policy_compare.gif, plus extras
(factorial_interactions.png, policy_comparison.png, sweep_delay.png, sweep_utilization.png,
factorial_effects_*.png) and the interactive replays replay.html (2D) and replay3d.html (3D, three.js); each is one
self-contained page that opens offline in a browser. Needs results/ from ``tools/run_experiments.py``.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ridesim import plots
from ridesim.animation import animate, animate_compare
from ridesim.config import SimConfig
from ridesim.model import run_replication
from ridesim.replay import dashboard_html, replay_html
from ridesim.replay3d import replay3d_html

RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
ANIMATION_MINUTES = 60.0       # PLAN T4.1: first hour of the shift


def save(fig, name: str, **kwargs) -> None:
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / name, dpi=250, **kwargs)
    plt.close(fig)
    print("wrote", FIGURES / name)


def policy_compare_gif() -> None:
    """figures/animation_policy_compare.gif: replication 0 of the base case under random (left) and
    nearest (right) dispatch, first hour. Same seed and replication, so the riders are identical (CRN)."""
    cfg = dataclasses.replace(SimConfig(), record_events=True, horizon_min=ANIMATION_MINUTES)
    left, right = (run_replication(dataclasses.replace(cfg, policy=p), 0) for p in ("random", "nearest"))
    FIGURES.mkdir(exist_ok=True)
    out = FIGURES / "animation_policy_compare.gif"
    animate_compare(left, right, fps=10, minutes_per_frame=1.5, out_gif=str(out))
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")


def replay_page() -> None:
    """figures/replay.html: the whole shift of replication 0 under random (left) and nearest (right) dispatch
    as an interactive page, with the results-at-a-glance panel of section 8.7 underneath (live demo), and
    figures/replay3d.html: the same two event logs in a three.js city (3D replay, same data)."""
    cfg = dataclasses.replace(SimConfig(), record_events=True)
    runs = {p: run_replication(dataclasses.replace(cfg, policy=p), 0) for p in ("random", "nearest")}
    page = replay_html(runs, dashboard=dashboard_html(pd.read_csv(RESULTS / "exp_sweep_summary.csv")))
    FIGURES.mkdir(exist_ok=True)
    out = FIGURES / "replay.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1e3:.0f} kB)")
    out3d = FIGURES / "replay3d.html"
    out3d.write_text(replay3d_html(runs), encoding="utf-8")
    print(f"wrote {out3d} ({out3d.stat().st_size / 1e3:.0f} kB)")


def base_result():
    with open(RESULTS / "base_replication.pkl", "rb") as fh:
        return pickle.load(fh)


UNITS = {"avg_time_in_queue_all": "minutes", "avg_queue_delay": "minutes", "avg_rider_wait": "minutes", "abandonment_rate": "fraction",
         "utilization_trip": "fraction", "utilization_busy": "fraction", "avg_Q": "requests"}
NAMES = {"avg_time_in_queue_all": "delay in queue d(n)", "avg_queue_delay": "delay in queue, served riders",
         "avg_rider_wait": "rider waiting time", "abandonment_rate": "abandonment rate",
         "avg_Q": "time-average number waiting", "utilization_trip": "utilization with a rider on board"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-gif", action="store_true", help="skip the animation (slow)")
    args = ap.parse_args()
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))

    res = base_result()
    t_end = res.cfg.horizon_min
    save(plots.add_mean_line(plots.plot_queue(res), res.q_trace, t_end, "time-average Q"), "q_t_base.png")
    save(plots.add_mean_line(plots.plot_busy(res), res.b_trace, t_end, "time-average B", loc="lower right"), "b_t_base.png")
    save(plots.add_mean_line(plots.plot_in_system(res), res.l_trace, t_end, "time-average L"), "l_t_base.png")
    save(plots.plot_histograms(res), "hist_base.png")
    save(plots.plot_ci_compare(pd.read_csv(RESULTS / "pilot_ci.csv"), pd.read_csv(RESULTS / "pilot_adjusted_ci.csv"),
                               summary["pilot"]["beta_min"]), "ci_pilot.png", bbox_inches="tight")  # legend sits below the axes

    effects = pd.read_csv(RESULTS / "exp_factorial_effects.csv")
    save(plots.plot_effects(effects, "avg_time_in_queue_all", UNITS["avg_time_in_queue_all"],
                            NAMES["avg_time_in_queue_all"]), "factorial_effects.png")
    for resp in ("avg_queue_delay", "abandonment_rate", "avg_rider_wait", "avg_Q", "utilization_trip"):
        save(plots.plot_effects(effects, resp, UNITS[resp], NAMES[resp]), f"factorial_effects_{resp}.png")
    save(plots.plot_interactions(pd.read_csv(RESULTS / "exp_factorial.csv")), "factorial_interactions.png")
    save(plots.plot_policy_comparison(pd.read_csv(RESULTS / "exp_factorial_points.csv")), "policy_comparison.png")

    sweep = pd.read_csv(RESULTS / "exp_sweep.csv")
    save(plots.plot_fleet_sweep(sweep, "abandonment_rate", "Abandonment rate versus fleet size",
                                "Abandonment rate (mean, 95% CI)"), "sweep_drivers.png")
    save(plots.plot_fleet_sweep(sweep, "avg_time_in_queue_all", "Average delay in queue d(n) versus fleet size",
                                "Delay in queue (min, mean, 95% CI)"), "sweep_delay.png")
    save(plots.plot_fleet_sweep(sweep, "utilization_busy", "Driver utilization versus fleet size",
                                "Utilization B(t)/N (mean, 95% CI)"), "sweep_utilization.png")

    replay_page()

    if not args.no_gif:
        first_hour = SimpleNamespace(events=[e for e in res.events if e["t"] <= ANIMATION_MINUTES])
        FIGURES.mkdir(exist_ok=True)
        animate(first_hour, fps=12, minutes_per_frame=1.25, out_gif=str(FIGURES / "animation_base.gif"))  # 48 frames: notebook < 3 MB
        size = (FIGURES / "animation_base.gif").stat().st_size / 1e6
        print(f"wrote {FIGURES / 'animation_base.gif'} ({size:.1f} MB)")
        policy_compare_gif()


if __name__ == "__main__":
    main()
