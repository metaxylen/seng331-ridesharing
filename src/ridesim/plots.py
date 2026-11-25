"""Figures for the ride-sharing simulation.

Every public function returns a ``matplotlib.figure.Figure`` and never calls
``plt.show()``. Save with ``fig.savefig(path, dpi=150)``. Functions use duck typing:
a "result" is any object with ``cfg.n_drivers``, ``cfg.horizon_min``, ``requests`` and
the traces ``q_trace``, ``b_trace``, ``trip_trace``, ``l_trace`` (lists of
``(time, value)`` pairs). All times are in minutes.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

# Colour-blind-safe palette (Okabe-Ito), used consistently across all figures.
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
RED = "#D55E00"
GREY = "#555555"
LIGHT_GREY = "#CCCCCC"

_RC = {
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "legend.fontsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#E3E3E3",
    "grid.linewidth": 0.8,
    "figure.dpi": 100,
    "savefig.dpi": 150,
}

TIME_LABEL = "Simulation time (minutes)"


def _subplots(figsize=(8.0, 4.2)):
    with plt.rc_context(_RC):
        fig, ax = plt.subplots(figsize=figsize)
    ax.set_axisbelow(True)
    return fig, ax


def _title(ax, text: str, size: int = 13) -> None:
    """Set the title explicitly (rc_context only applies while axes are being created)."""
    ax.set_title(text, fontsize=size, fontweight="bold")


def _step_xy(trace, t_end):
    """Split a (time, value) trace into arrays and hold the last value until t_end."""
    t = [float(p[0]) for p in trace]
    v = [float(p[1]) for p in trace]
    if not t:
        t, v = [0.0], [0.0]
    if t[-1] < t_end:
        t.append(float(t_end))
        v.append(v[-1])
    return np.array(t), np.array(v)


def plot_step(trace, title: str, ylabel: str, t_end: float, color: str = BLUE):
    """Step plot of a piecewise-constant trace ``[(time, value), ...]`` up to ``t_end``."""
    fig, ax = _subplots()
    t, v = _step_xy(trace, t_end)
    ax.plot(t, v, drawstyle="steps-post", color=color, linewidth=1.8)
    _title(ax, title)
    ax.set_xlabel(TIME_LABEL)
    ax.set_ylabel(ylabel)
    ax.set_xlim(0, t_end)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    fig.tight_layout()
    return fig


def plot_queue(result):
    """Q(t): number of requests in the waiting list."""
    return plot_step(
        result.q_trace,
        "Queue length Q(t) (waiting list)",
        "Requests waiting (count)",
        result.cfg.horizon_min,
        color=ORANGE,
    )


def plot_in_system(result):
    """L(t): number of requests in the system (waiting or being served)."""
    return plot_step(
        result.l_trace,
        "Requests in system L(t)",
        "Requests in system (count)",
        result.cfg.horizon_min,
        color=GREEN,
    )


def plot_busy(result):
    """B(t): busy drivers, with the fleet size N and the trip-only curve."""
    t_end = result.cfg.horizon_min
    n = result.cfg.n_drivers
    fig, ax = _subplots()
    tb, vb = _step_xy(result.b_trace, t_end)
    tt, vt = _step_xy(result.trip_trace, t_end)
    ax.plot(tb, vb, drawstyle="steps-post", color=BLUE, linewidth=1.8,
            label="Busy B(t) (pickup + trip)")
    ax.plot(tt, vt, drawstyle="steps-post", color=GREEN, linewidth=1.4,
            label="Trip only (rider on board)")
    ax.axhline(n, color=RED, linestyle="--", linewidth=1.4, label=f"Fleet size N = {n}")
    _title(ax, "Busy drivers B(t)")
    ax.set_xlabel(TIME_LABEL)
    ax.set_ylabel("Drivers (count)")
    ax.set_xlim(0, t_end)
    ax.set_ylim(0, n * 1.08)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout()
    return fig


def _histogram_samples(requests):
    """Queue delay D, rider wait W and time in system for requests finished by the horizon.

    D = assign - request (served only), W = pickup - request (served) or
    abandon - request (abandoned), time in system = dropoff or abandon - request.
    Requests still in the system at the horizon are excluded (decision D-11).
    """
    delay, wait, in_system = [], [], []
    for r in requests:
        if r.t_dropoff is not None:
            delay.append(r.t_assign - r.t_request)
            wait.append(r.t_pickup - r.t_request)
            in_system.append(r.t_dropoff - r.t_request)
        elif r.t_abandon is not None:
            wait.append(r.t_abandon - r.t_request)
            in_system.append(r.t_abandon - r.t_request)
    return delay, wait, in_system


def plot_histograms(result):
    """Histograms of queue delay D, rider wait W and time in system for one replication."""
    delay, wait, in_system = _histogram_samples(result.requests)
    panels = [
        (delay, "Queue delay D (served riders)", "Queue delay (minutes)", BLUE),
        (wait, "Rider wait W (served and abandoned)", "Rider wait (minutes)", ORANGE),
        (in_system, "Time in system (finished requests)", "Time in system (minutes)", GREEN),
    ]
    with plt.rc_context(_RC):
        fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.0))
    for ax, (values, title, xlabel, color) in zip(axes, panels):
        ax.set_axisbelow(True)
        ax.hist(values, bins=20, color=color, edgecolor="white")
        _title(ax, title, size=11)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Requests (count)")
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        if values:
            mean = float(np.mean(values))
            ax.axvline(mean, color=RED, linestyle="--", linewidth=1.4,
                       label=f"mean = {mean:.2f} min")
            ax.legend(loc="upper right", frameon=True, framealpha=0.95, edgecolor="none")
        else:
            ax.text(0.5, 0.5, "no data", transform=ax.transAxes, ha="center", color=GREY)
    fig.tight_layout()
    return fig


def _require_columns(df: pd.DataFrame, columns, what: str) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"{what} is missing column(s): {', '.join(missing)}")


def plot_ci(ci_table: pd.DataFrame):
    """Means with confidence-interval error bars, one row per measure.

    ``ci_table`` needs the columns ``label``, ``mean``, ``low`` and ``high``
    (same units across rows; the first row is drawn at the top).
    """
    _require_columns(ci_table, ["label", "mean", "low", "high"], "ci_table")
    n = len(ci_table)
    fig, ax = _subplots(figsize=(8.0, max(2.6, 0.9 * n + 1.4)))
    y = np.arange(n)
    mean = ci_table["mean"].to_numpy(dtype=float)
    low = ci_table["low"].to_numpy(dtype=float)
    high = ci_table["high"].to_numpy(dtype=float)
    ax.errorbar(mean, y, xerr=[mean - low, high - mean], fmt="o", color=BLUE,
                ecolor=BLUE, elinewidth=2.0, capsize=5, markersize=7)
    ax.set_yticks(y)
    ax.set_yticklabels(list(ci_table["label"]))
    ax.invert_yaxis()
    ax.set_xlabel("Estimate with 95% confidence interval (same unit as the measure, e.g. minutes)")
    _title(ax, "Confidence intervals over replications")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def plot_factorial(effects: pd.DataFrame):
    """Factorial effects with confidence-interval error bars and a zero line.

    ``effects`` is the output of ``analysis.factorial_effects`` for one response
    (columns ``effect``, ``mean``, ``low``, ``high``). If ``bonf_low`` / ``bonf_high``
    are present, the Bonferroni-adjusted interval is drawn as a thin outer bar.
    Effects whose plain interval excludes 0 are blue, the others grey.
    """
    _require_columns(effects, ["effect", "mean", "low", "high"], "effects")
    n = len(effects)
    fig, ax = _subplots(figsize=(8.0, max(3.0, 0.55 * n + 1.6)))
    has_bonf = {"bonf_low", "bonf_high"} <= set(effects.columns)
    for i, row in enumerate(effects.itertuples(index=False)):
        sig = bool(row.low > 0 or row.high < 0)
        color = BLUE if sig else GREY
        if has_bonf:
            ax.errorbar(row.mean, i, xerr=[[row.mean - row.bonf_low], [row.bonf_high - row.mean]],
                        fmt="none", ecolor=LIGHT_GREY, elinewidth=1.2, capsize=3, zorder=1)
        ax.errorbar(row.mean, i, xerr=[[row.mean - row.low], [row.high - row.mean]],
                    fmt="o", color=color, ecolor=color, elinewidth=2.4, capsize=5,
                    markersize=7, zorder=2)
    ax.axvline(0, color=RED, linestyle="--", linewidth=1.2)
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(list(effects["effect"]))
    ax.invert_yaxis()
    response = ""
    if "response" in effects.columns and effects["response"].nunique() == 1:
        response = f": {effects['response'].iloc[0]}"
    _title(ax, f"Factorial effects{response}")
    ax.set_xlabel("Effect (high minus low level, same unit as the response, e.g. minutes)")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def plot_sweep(df: pd.DataFrame, x: str, y: str, hue: str | None = None):
    """Plot ``y`` against ``x`` with a confidence band, optionally one line per ``hue`` value.

    Two input layouts are accepted:

    * a summary table with columns ``x``, ``<y>_mean``, ``<y>_low``, ``<y>_high``
      (or the literal ``y_mean``, ``y_low``, ``y_high``);
    * per-replication rows with columns ``x`` and ``y``: the rows are grouped by ``x``
      (and ``hue``) and a 95% Student-t interval is computed with
      ``analysis.confidence_interval``.
    """
    from ridesim.analysis import confidence_interval

    def summary(frame: pd.DataFrame) -> pd.DataFrame:
        for prefix in (y, "y"):
            cols = [f"{prefix}_mean", f"{prefix}_low", f"{prefix}_high"]
            if all(c in frame.columns for c in cols):
                out = frame[[x, *cols]].copy()
                out.columns = [x, "mean", "low", "high"]
                return out.sort_values(x)
        _require_columns(frame, [x, y], "df")
        rows = []
        for xv, g in frame.groupby(x):
            if len(g) >= 2:
                ci = confidence_interval(g[y])
                rows.append({x: xv, "mean": ci["mean"], "low": ci["low"], "high": ci["high"]})
            else:
                v = float(g[y].iloc[0])
                rows.append({x: xv, "mean": v, "low": v, "high": v})
        return pd.DataFrame(rows).sort_values(x)

    fig, ax = _subplots()
    palette = [BLUE, ORANGE, GREEN, RED, GREY]
    groups = [(None, df)] if hue is None else list(df.groupby(hue))
    for i, (key, frame) in enumerate(groups):
        s = summary(frame)
        color = palette[i % len(palette)]
        label = y if key is None else f"{hue} = {key}"
        ax.plot(s[x].to_numpy(), s["mean"].to_numpy(), marker="o", color=color,
                linewidth=2.0, label=label)
        ax.fill_between(s[x].to_numpy(), s["low"].to_numpy(), s["high"].to_numpy(),
                        color=color, alpha=0.2, linewidth=0)
    ax.set_xlabel(x)
    ax.set_ylabel(f"{y} (mean with 95% CI)")
    _title(ax, f"{y} versus {x}")
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig
