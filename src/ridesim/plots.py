"""Figures for the ride-sharing simulation.

Every public function returns a ``matplotlib.figure.Figure`` and never calls
``plt.show()``. Save with ``fig.savefig(path, dpi=250)``. Functions use duck typing:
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
    "font.family": "DejaVu Sans",   # ships with matplotlib, so figures look the same on every machine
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
    "savefig.dpi": 250,
}

# Text added after the axes exist (labels, legends, annotations) reads the global setting, so set it too;
# importing this module (also done by ridesim.animation) is enough to fix the font for every figure.
plt.rcParams["font.family"] = _RC["font.family"]

TIME_LABEL = "Simulation time (minutes)"

# Human-readable names of the factors (main effects carry the high-vs-low levels of the design).
FACTOR_NAMES = {"n_drivers": "Drivers", "policy": "Policy", "demand_scale": "Demand"}
FACTOR_CONTRASTS = {"n_drivers": "Drivers (30 vs 20)", "policy": "Policy (nearest vs random)",
                    "demand_scale": "Demand (×1.2 vs ×0.8)"}


def effect_label(term: str) -> str:
    """Readable label of a factorial term: ``n_drivers`` -> ``Drivers (30 vs 20)``,
    ``n_drivers:policy`` -> ``Drivers × Policy``; unknown names are returned unchanged."""
    parts = term.split(":")
    if len(parts) == 1:
        return FACTOR_CONTRASTS.get(term, term)
    return " × ".join(FACTOR_NAMES.get(p, p) for p in parts)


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
    fig, ax = _subplots(figsize=(8.0, max(3.0, 0.6 * n + 2.4)))
    has_bonf = {"bonf_low", "bonf_high"} <= set(effects.columns)
    for i, row in enumerate(effects.itertuples(index=False)):
        sig = bool(row.low > 0 or row.high < 0)
        color = BLUE if sig else GREY
        if has_bonf:
            ax.errorbar(row.mean, i, xerr=[[row.mean - row.bonf_low], [row.bonf_high - row.mean]],
                        fmt="none", ecolor=LIGHT_GREY, elinewidth=2.0, capsize=7, capthick=2.0,
                        zorder=1)
        ax.errorbar(row.mean, i, xerr=[[row.mean - row.low], [row.high - row.mean]],
                    fmt="o", color=color, ecolor=color, elinewidth=3.2, capsize=7, capthick=2.4,
                    markersize=8, zorder=2)
    ax.axvline(0, color=RED, linestyle="--", linewidth=1.2)
    ax.margins(x=0.12)   # room for the numbers written next to the outer markers
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels([effect_label(t) for t in effects["effect"]])
    ax.set_ylim(n - 0.4, -0.95)   # inverted axis, with room for the numbers above the first marker
    response = ""
    if "response" in effects.columns and effects["response"].nunique() == 1:
        response = f": {effects['response'].iloc[0]}"
    _title(ax, f"Factorial effects{response}")
    ax.set_xlabel("Effect (high minus low level, same unit as the response)")
    ax.grid(axis="y", visible=False)
    # Numbers next to the markers: the intervals are often narrower than the marker itself.
    for i, row in enumerate(effects.itertuples(index=False)):
        hw = (row.high - row.low) / 2
        digits = 3 if hw >= 0.0005 else 4   # a half-width never prints as 0.000
        ax.annotate(f"{row.mean:+.{digits}f} ± {hw:.{digits}f}", (row.mean, i), xytext=(0, 11),
                    textcoords="offset points", ha="center", fontsize=9.5, color=GREY,
                    bbox={"boxstyle": "square,pad=0.1", "facecolor": "white", "edgecolor": "none"})  # over the zero line
    fig.tight_layout()
    fig.text(0.01, 0.01,
             "Main effect = mean at high level minus mean at low level; interaction = half the difference of\n"
             "the conditional effects (Yates). Thick bar: 95% CI; grey bar: Bonferroni CI over the 6 terms.\n"
             "Blue = plain 95% CI excludes 0 (stricter: grey bar clear of 0). A tiny effect can be 'significant' yet of no practical importance.",
             fontsize=9, color=GREY, va="bottom", ha="left")
    fig.subplots_adjust(bottom=max(fig.subplotpars.bottom, 0.24))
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
        # Error bars with caps, drawn as collections: a narrow band stays visible behind the markers.
        xs = s[x].to_numpy(dtype=float)
        cap = 0.012 * (xs.max() - xs.min() if len(xs) > 1 else 1.0)
        ax.vlines(xs, s["low"].to_numpy(), s["high"].to_numpy(), color=color, linewidth=1.6, zorder=3)
        for edge in ("low", "high"):
            ax.hlines(s[edge].to_numpy(), xs - cap, xs + cap, color=color, linewidth=1.6, zorder=3)
    ax.set_xlabel(x)
    ax.set_ylabel(f"{y} (mean with 95% CI)")
    _title(ax, f"{y} versus {x}")
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------------------
# Report-level figures (added for the results notebook; the frozen functions above are unchanged)
# ---------------------------------------------------------------------------------------


def add_mean_line(fig, trace, t_end: float, label: str, color: str = RED, loc: str = "upper center"):
    """Draw the time-weighted average of ``trace`` as a dotted horizontal line and add a legend."""
    from ridesim.stats import time_average

    ax = fig.axes[0]
    m = time_average(trace, t_end)
    ax.axhline(m, color=color, linestyle=":", linewidth=1.8, label=f"{label} = {m:.2f}")
    ax.legend(frameon=False, loc=loc, fontsize=9)
    fig.tight_layout()
    return fig


def plot_ci_compare(pilot: pd.DataFrame, adjusted: pd.DataFrame, beta: float,
                    headline: str = "avg_time_in_queue_all",
                    measures=(("avg_time_in_queue_all", "delay in queue d(n), all riders"),
                              ("avg_queue_delay", "queue delay, served riders"))):
    """Pilot versus adjusted 95% intervals for delay measures, with the headline mean +/- beta band.

    ``pilot`` and ``adjusted`` have the columns ``label, mean, low, high, n`` (one row per measure,
    as written by ``tools/run_experiments.py``); ``beta`` is the absolute error margin in minutes.
    """
    for frame, what in ((pilot, "pilot"), (adjusted, "adjusted")):
        _require_columns(frame, ["label", "mean", "low", "high", "n"], what)
        if headline not in set(frame["label"]):
            raise ValueError(f"{what} has no row for the headline measure {headline!r}")
    rows = []
    for measure, nice in measures:
        for frame in (pilot, adjusted):
            r = frame.set_index("label").loc[measure]
            rows.append({"label": f"{nice}, n = {int(r['n'])}", "mean": r["mean"],
                         "low": r["low"], "high": r["high"]})
    fig = plot_ci(pd.DataFrame(rows))
    ax = fig.axes[0]
    centre = float(adjusted.set_index("label").loc[headline, "mean"])
    ax.axvspan(centre - beta, centre + beta, color=GREEN, alpha=0.15,
               label=f"headline mean ± β (β = {beta} min)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=9)
    ax.set_xlabel("Average delay (min), estimate with 95% CI")
    n_pilot = int(pilot["n"].iloc[0])
    n_adj = int(adjusted["n"].iloc[0])
    _title(ax, f"Pilot (n = {n_pilot}) versus adjusted (n = {n_adj}) 95% CI", size=12)
    fig.tight_layout()
    return fig


def plot_effects(effects: pd.DataFrame, response: str, unit: str, name: str | None = None):
    """Factorial effects of one response (rows of ``effects`` with that response), unit on the axis.

    ``name`` is the readable response name for the title (default: the identifier).
    """
    if "response" in effects.columns:
        effects = effects[effects["response"] == response]
    fig = plot_factorial(effects)
    _title(fig.axes[0], f"Factorial effects: {name or response}")
    fig.axes[0].set_xlabel(f"Effect ({unit}): mean at high level minus mean at low level")
    fig.subplots_adjust(bottom=0.24)
    return fig


def _level_order(values):
    """Low level first, as in the design: random before nearest, numbers ascending."""
    if set(values) == {"random", "nearest"}:
        return ["random", "nearest"]
    return sorted(values, key=lambda v: (isinstance(v, str), v))


def plot_interactions(fact: pd.DataFrame,
                      responses=(("avg_time_in_queue_all", "Delay in queue d(n) (min)"),
                                 ("avg_rider_wait", "Rider waiting time (min)"),
                                 ("abandonment_rate", "Abandonment rate (fraction)")),
                      pairs=(("n_drivers", "demand_scale"), ("policy", "demand_scale"),
                             ("n_drivers", "policy"))):
    """Interaction plots of a 2^3 factorial: mean response per pair of factors (third one averaged)."""
    _require_columns(fact, [c for r, _ in responses for c in (r,)] + sorted({f for p in pairs for f in p}),
                     "fact")
    with plt.rc_context(_RC):
        fig, axes = plt.subplots(len(responses), len(pairs), figsize=(11, 3.0 * len(responses) + 0.6),
                                 sharey="row", squeeze=False)
    colors = [BLUE, ORANGE]
    for row, (resp, label) in enumerate(responses):
        for col, (x, line) in enumerate(pairs):
            ax = axes[row, col]
            xs = _level_order(fact[x].unique())
            for j, lv in enumerate(_level_order(fact[line].unique())):
                ys = [fact[(fact[x] == xv) & (fact[line] == lv)][resp].mean() for xv in xs]
                ax.plot(range(len(xs)), ys, marker="o", linewidth=2, color=colors[j % 2],
                        label=f"{FACTOR_NAMES.get(line, line)} = {lv}")
            ax.set_xticks(range(len(xs)))
            ax.set_xticklabels([str(v) for v in xs])
            ax.set_xlabel(FACTOR_NAMES.get(x, x))
            if col == 0:
                ax.set_ylabel(label)
            ax.legend(frameon=False, fontsize=9)
    fig.suptitle("Factorial interaction plots (non-parallel lines mean an interaction)",
                 fontweight="bold")
    fig.tight_layout()
    return fig


def plot_policy_comparison(points: pd.DataFrame,
                           measures=(("avg_time_in_queue_all", "Delay in queue d(n) (min)"),
                                     ("avg_rider_wait", "Average rider wait (min)"))):
    """Random versus nearest at every (drivers, demand) pair of the factorial, mean with CI bars.

    ``points`` is the design-point table written by ``tools/run_experiments.py``: columns
    ``n_drivers, demand_scale, policy`` and ``<measure>_mean`` / ``<measure>_hw`` per measure.
    """
    _require_columns(points, ["n_drivers", "demand_scale", "policy"]
                     + [f"{m}_{s}" for m, _ in measures for s in ("mean", "hw")], "points")
    with plt.rc_context(_RC):
        fig, axes = plt.subplots(1, len(measures), figsize=(5.5 * len(measures), 4.4))
    groups = points[["n_drivers", "demand_scale"]].drop_duplicates().sort_values(["n_drivers", "demand_scale"])
    labels = [f"{int(d)} drivers\ndemand ×{s}" for d, s in groups.itertuples(index=False)]
    x = np.arange(len(groups))
    for ax, (resp, ylabel) in zip(axes, measures, strict=True):
        for k, (policy, color) in enumerate((("random", ORANGE), ("nearest", BLUE))):
            vals, errs = [], []
            for d, s in groups.itertuples(index=False):
                r = points[(points.n_drivers == d) & (points.demand_scale == s)
                           & (points.policy == policy)].iloc[0]
                vals.append(r[f"{resp}_mean"])
                errs.append(r[f"{resp}_hw"])
            ax.bar(x + (k - 0.5) * 0.38, vals, 0.38, yerr=errs, capsize=3, color=color, label=policy)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_ylim(top=ax.get_ylim()[1] * 1.18)
        ax.legend(title="policy", frameon=False, loc="upper center", ncol=2)
        ax.set_axisbelow(True)
    fig.suptitle("Dispatch policy comparison at the design points (95% CI)", fontweight="bold")
    fig.tight_layout()
    return fig


def plot_fleet_sweep(sweep: pd.DataFrame, y: str, title: str, ylabel: str, hue: str = "policy"):
    """``plot_sweep`` over the fleet size with one line per policy, custom title and y label."""
    fig = plot_sweep(sweep, "n_drivers", y, hue=hue)
    ax = fig.axes[0]
    ax.set_xlabel("Number of drivers")
    ax.set_ylabel(ylabel)
    _title(ax, title)
    ax.set_xticks(sorted(sweep["n_drivers"].unique()))
    ax.set_ylim(bottom=0)
    fig.tight_layout()
    return fig
