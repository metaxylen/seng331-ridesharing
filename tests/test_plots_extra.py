"""Seam: the report-level figure functions added to ridesim.plots (all return a Figure, never show).

Catches: wrong column handling, figures that cannot be saved, missing labels/legends.
Misses: visual quality (checked by eye in tools/make_figures.py output).
"""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.figure import Figure

from ridesim import plots


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


def _ci_rows(n):
    return pd.DataFrame({
        "label": ["avg_time_in_queue_all", "avg_queue_delay"],
        "mean": [0.18, 0.21], "low": [0.17, 0.20], "high": [0.19, 0.22], "n": [n, n],
    })


def test_add_mean_line_draws_the_time_weighted_average_and_a_legend():
    fig = plots.plot_step([(0, 0), (2, 3), (5, 1)], "t", "y", 10.0)
    out = plots.add_mean_line(fig, [(0, 0), (2, 3), (5, 1)], 10.0, "time-average Q")
    ax = out.axes[0]
    assert any(abs(line.get_ydata()[0] - 1.4) < 1e-9 for line in ax.lines if len(set(line.get_ydata())) == 1)
    assert "1.40" in ax.get_legend().get_texts()[-1].get_text()


def test_plot_ci_compare_returns_savable_figure(tmp_path):
    fig = plots.plot_ci_compare(_ci_rows(10), _ci_rows(200), beta=0.02)
    assert isinstance(fig, Figure)
    fig.savefig(tmp_path / "x.png")


def test_plot_ci_compare_needs_the_headline_row():
    with pytest.raises(ValueError):
        plots.plot_ci_compare(_ci_rows(10).iloc[1:], _ci_rows(200), beta=0.02)


def _effects():
    return pd.DataFrame({
        "effect": ["a", "b", "a:b"], "response": ["r"] * 3, "mean": [1.0, -2.0, 0.0],
        "low": [0.9, -2.1, -0.1], "high": [1.1, -1.9, 0.1],
    })


def test_plot_effects_states_the_unit_on_the_axis():
    fig = plots.plot_effects(_effects(), "r", "minutes")
    assert fig.axes[0].get_xlabel().startswith("Effect (minutes)")
    # unknown factor names pass through (interactions are joined with ×)
    assert [t.get_text() for t in fig.axes[0].get_yticklabels()] == ["a", "b", "a × b"]


def _factorial_raw():
    rows = []
    for d in (20, 30):
        for p in ("random", "nearest"):
            for s in (0.8, 1.2):
                rows.append({"n_drivers": d, "policy": p, "demand_scale": s,
                             "avg_queue_delay": d / 10 + s, "abandonment_rate": s / d})
    return pd.DataFrame(rows)


def test_plot_interactions_has_a_row_per_response_including_rider_wait(tmp_path):
    raw = _factorial_raw()
    raw["avg_rider_wait"] = raw["avg_queue_delay"] + 3
    raw["avg_time_in_queue_all"] = raw["avg_queue_delay"]
    fig = plots.plot_interactions(raw)
    assert len(fig.axes) == 9
    assert any("rider wait" in ax.get_ylabel().lower() for ax in fig.axes)
    fig.savefig(tmp_path / "x.png")


def _points():
    rows = []
    for d in (20, 30):
        for s in (0.8, 1.2):
            for p in ("random", "nearest"):
                rows.append({"n_drivers": d, "demand_scale": s, "policy": p,
                             "avg_time_in_queue_all_mean": 1.0, "avg_time_in_queue_all_hw": 0.1,
                             "avg_rider_wait_mean": 4.0, "avg_rider_wait_hw": 0.1})
    return pd.DataFrame(rows)


def test_plot_policy_comparison_has_one_panel_per_measure(tmp_path):
    fig = plots.plot_policy_comparison(_points())
    assert len(fig.axes) == 2
    fig.savefig(tmp_path / "x.png")


def test_plot_fleet_sweep_uses_given_labels(tmp_path):
    df = pd.DataFrame({"n_drivers": [15, 15, 20, 20] * 2, "policy": ["random", "nearest"] * 4,
                       "abandonment_rate": [0.4, 0.41, 0.3, 0.29, 0.39, 0.4, 0.31, 0.3]})
    fig = plots.plot_fleet_sweep(df, "abandonment_rate", "My title", "My label")
    ax = fig.axes[0]
    assert ax.get_title() == "My title" and ax.get_ylabel() == "My label"
    fig.savefig(tmp_path / "x.png")
