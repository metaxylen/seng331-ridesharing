"""Smoke and behaviour tests for ridesim.plots (T2.6), using synthetic data only."""

import matplotlib

matplotlib.use("Agg")

from types import SimpleNamespace as NS

import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.figure import Figure

from ridesim import plots


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


@pytest.fixture
def result():
    reqs = [
        NS(id=0, t_request=1.0, t_assign=1.0, t_pickup=4.0, t_dropoff=14.0, t_abandon=None),
        NS(id=1, t_request=2.0, t_assign=6.0, t_pickup=9.0, t_dropoff=21.0, t_abandon=None),
        NS(id=2, t_request=3.0, t_assign=None, t_pickup=None, t_dropoff=None, t_abandon=8.0),
        NS(id=3, t_request=5.0, t_assign=5.0, t_pickup=8.0, t_dropoff=30.0, t_abandon=None),
        NS(id=4, t_request=50.0, t_assign=None, t_pickup=None, t_dropoff=None, t_abandon=None),
    ]
    return NS(
        cfg=NS(n_drivers=3, horizon_min=60.0),
        replication=0,
        requests=reqs,
        q_trace=[(0.0, 0), (3.0, 1), (6.0, 0), (50.0, 1)],
        b_trace=[(0.0, 0), (1.0, 1), (5.0, 2), (14.0, 1), (21.0, 0)],
        trip_trace=[(0.0, 0), (4.0, 1), (8.0, 2), (14.0, 1), (21.0, 0)],
        l_trace=[(0.0, 0), (1.0, 1), (2.0, 2), (3.0, 3), (8.0, 2), (14.0, 1), (21.0, 0)],
        events=[],
    )


def _save(fig, tmp_path, name="x.png"):
    assert isinstance(fig, Figure)
    out = tmp_path / name
    fig.savefig(out, dpi=150)
    assert out.stat().st_size > 1000


# ---------------------------------------------------------------- step plots


def test_plot_step_uses_steps_post_and_extends_to_t_end(tmp_path):
    fig = plots.plot_step([(0.0, 0), (2.0, 3), (5.0, 1)], "Test", "Count", t_end=10.0)
    ax = fig.axes[0]
    line = ax.lines[0]
    assert line.get_drawstyle() == "steps-post"
    assert line.get_xdata()[-1] == 10.0
    assert line.get_ydata()[-1] == 1  # last value held until t_end
    assert ax.get_title() == "Test"
    assert ax.get_ylabel() == "Count"
    assert "min" in ax.get_xlabel()
    _save(fig, tmp_path)


def test_plot_queue_and_in_system(result, tmp_path):
    fq = plots.plot_queue(result)
    assert "min" in fq.axes[0].get_xlabel()
    assert "queue" in fq.axes[0].get_title().lower()
    fl = plots.plot_in_system(result)
    assert "system" in fl.axes[0].get_title().lower()
    _save(fq, tmp_path, "q.png")
    _save(fl, tmp_path, "l.png")


def test_plot_busy_has_fleet_line_and_trip_curve(result, tmp_path):
    fig = plots.plot_busy(result)
    ax = fig.axes[0]
    step_lines = [ln for ln in ax.lines if ln.get_drawstyle() == "steps-post"]
    assert len(step_lines) == 2  # B(t) and trip-only curve
    flat = [ln for ln in ax.lines if len(set(ln.get_ydata())) == 1 and ln.get_ydata()[0] == 3]
    assert flat, "expected a horizontal line at N = 3"
    assert ax.get_legend() is not None
    _save(fig, tmp_path)


# ---------------------------------------------------------------- histograms


def test_plot_histograms_three_panels_with_minute_labels(result, tmp_path):
    fig = plots.plot_histograms(result)
    assert len(fig.axes) == 3
    for ax in fig.axes:
        assert "min" in ax.get_xlabel()
        assert ax.get_ylabel()
        assert ax.get_title()
    titles = " ".join(ax.get_title().lower() for ax in fig.axes)
    assert "delay" in titles and "wait" in titles and "system" in titles
    _save(fig, tmp_path)


def test_plot_histograms_uses_the_right_values(result):
    # Queue delay D (served): 0, 4, 0  -> 3 served riders; wait W: 3, 7, 3 (served) + 5 (abandoned)
    fig = plots.plot_histograms(result)
    d_ax, w_ax, s_ax = fig.axes
    assert sum(p.get_height() for p in d_ax.patches) == 3
    assert sum(p.get_height() for p in w_ax.patches) == 4
    # time in system: 13, 19, 25 (served), 5 (abandoned); request 4 is unfinished -> excluded
    assert sum(p.get_height() for p in s_ax.patches) == 4


def test_plot_histograms_handles_empty_result(tmp_path):
    empty = NS(cfg=NS(n_drivers=3, horizon_min=60.0), requests=[], q_trace=[], b_trace=[],
               trip_trace=[], l_trace=[], events=[])
    _save(plots.plot_histograms(empty), tmp_path)


# ---------------------------------------------------------------- CI, factorial, sweep


def test_plot_ci_draws_error_bars_for_every_row(tmp_path):
    table = pd.DataFrame(
        {
            "label": ["avg_queue_delay", "avg_rider_wait", "abandonment_rate"],
            "mean": [0.17, 2.1, 0.04],
            "low": [0.12, 1.8, 0.03],
            "high": [0.22, 2.4, 0.05],
        }
    )
    fig = plots.plot_ci(table)
    ax = fig.axes[0]
    assert len(ax.containers) >= 1  # errorbar container
    tick_labels = [t.get_text() for t in ax.get_yticklabels()]
    assert tick_labels == list(table["label"])
    _save(fig, tmp_path)


def test_plot_ci_rejects_missing_columns():
    with pytest.raises(ValueError):
        plots.plot_ci(pd.DataFrame({"label": ["a"], "mean": [1.0]}))


def _effects():
    return pd.DataFrame(
        {
            "effect": ["n_drivers", "policy", "n_drivers:policy"],
            "response": ["avg_queue_delay"] * 3,
            "mean": [-1.2, -0.3, 0.05],
            "low": [-1.5, -0.5, -0.1],
            "high": [-0.9, -0.1, 0.2],
            "significant": [True, True, False],
            "bonf_low": [-1.7, -0.7, -0.2],
            "bonf_high": [-0.7, 0.1, 0.3],
            "bonf_significant": [True, False, False],
        }
    )


def test_plot_factorial_has_zero_line_and_error_bars(tmp_path):
    fig = plots.plot_factorial(_effects())
    ax = fig.axes[0]
    zero = [ln for ln in ax.lines if list(ln.get_xdata()) == [0, 0]]
    assert zero, "expected a vertical zero line"
    assert len(ax.containers) >= 1
    assert [t.get_text() for t in ax.get_yticklabels()] == [
        "Drivers (30 vs 20)", "Policy (nearest vs random)", "Drivers × Policy"]
    assert "avg_queue_delay" in ax.get_title()
    _save(fig, tmp_path)


def test_plot_factorial_error_bars_are_thick_with_caps_and_a_definition_note():
    fig = plots.plot_factorial(_effects())
    ax = fig.axes[0]
    main = ax.containers[-1]
    assert main.lines[1], "expected caps"
    assert all(float(c.get_markeredgewidth()) >= 2 for c in main.lines[1])
    assert all(float(b.get_linewidth()[0]) >= 2.5 for b in main.lines[2])
    text = " ".join(t.get_text() for t in fig.texts)
    assert "Yates" in text and "practical" in text


def test_plot_factorial_works_without_optional_columns(tmp_path):
    slim = _effects()[["effect", "mean", "low", "high"]]
    _save(plots.plot_factorial(slim), tmp_path)


def test_plot_sweep_from_summary_columns(tmp_path):
    df = pd.DataFrame(
        {
            "n_drivers": [15, 20, 25, 30],
            "abandonment_rate_mean": [0.5, 0.29, 0.1, 0.04],
            "abandonment_rate_low": [0.45, 0.25, 0.08, 0.03],
            "abandonment_rate_high": [0.55, 0.33, 0.12, 0.05],
        }
    )
    fig = plots.plot_sweep(df, "n_drivers", "abandonment_rate")
    ax = fig.axes[0]
    assert len(ax.collections) >= 1  # CI band
    assert list(ax.lines[0].get_xdata()) == [15, 20, 25, 30]
    assert ax.get_xlabel() and ax.get_ylabel()
    _save(fig, tmp_path)


def test_plot_sweep_from_replication_rows_with_hue(tmp_path):
    rows = []
    for policy, shift in [("nearest", 0.0), ("random", 0.1)]:
        for n in [20, 30, 40]:
            for rep in range(5):
                rows.append({"n_drivers": n, "policy": policy, "replication": rep,
                             "abandonment_rate": 0.5 / (n / 10) + shift + 0.01 * rep})
    df = pd.DataFrame(rows)
    fig = plots.plot_sweep(df, "n_drivers", "abandonment_rate", hue="policy")
    ax = fig.axes[0]
    assert len(ax.lines) == 2
    assert ax.get_legend() is not None
    # mean over replications for nearest at n=20: 0.25 + 0.01 * mean(0..4) = 0.27
    nearest = next(ln for ln in ax.lines if "nearest" in ln.get_label())
    assert nearest.get_ydata()[0] == pytest.approx(0.27)
    _save(fig, tmp_path)
