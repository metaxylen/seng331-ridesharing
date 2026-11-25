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
    ax.set_title(title)
    ax.set_xlabel(TIME_LABEL)
    ax.set_ylabel(ylabel)
    ax.set_xlim(0, t_end)
    ax.set_ylim(bottom=0)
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
    ax.set_title("Busy drivers B(t)")
    ax.set_xlabel(TIME_LABEL)
    ax.set_ylabel("Drivers (count)")
    ax.set_xlim(0, t_end)
    ax.set_ylim(0, n * 1.08)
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
        (wait, "Rider wait W (request to pickup or abandonment)", "Rider wait (minutes)", ORANGE),
        (in_system, "Time in system (finished requests)", "Time in system (minutes)", GREEN),
    ]
    with plt.rc_context(_RC):
        fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.0))
    for ax, (values, title, xlabel, color) in zip(axes, panels):
        ax.set_axisbelow(True)
        ax.hist(values, bins=20, color=color, edgecolor="white")
        ax.set_title(title, fontsize=11)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Requests (count)")
        if values:
            mean = float(np.mean(values))
            ax.axvline(mean, color=RED, linestyle="--", linewidth=1.4,
                       label=f"mean = {mean:.2f} min")
            ax.legend(frameon=False)
        else:
            ax.text(0.5, 0.5, "no data", transform=ax.transAxes, ha="center", color=GREY)
    fig.tight_layout()
    return fig
