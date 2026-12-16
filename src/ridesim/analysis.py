"""Output analysis: confidence intervals, number of replications, factorial design.

All times are in minutes. ``ridesim.config``, ``ridesim.model`` and ``ridesim.stats``
are imported lazily inside the functions that need them, so this module can be
imported on its own.
"""

from __future__ import annotations

import dataclasses
import itertools

import numpy as np
import pandas as pd
from scipy import stats as sps


def confidence_interval(x, level: float = 0.95) -> dict:
    """Student-t confidence interval for the mean of ``x`` (n - 1 degrees of freedom).

    Returns a dict with keys ``mean, sd, n, half_width, low, high``.
    """
    arr = np.asarray(x, dtype=float)
    n = int(arr.size)
    if n < 2:
        raise ValueError("a confidence interval needs at least 2 observations")
    mean = float(arr.mean())
    sd = float(arr.std(ddof=1))
    t_crit = float(sps.t.ppf(1.0 - (1.0 - level) / 2.0, n - 1))
    half = t_crit * sd / np.sqrt(n)
    return {
        "mean": mean,
        "sd": sd,
        "n": n,
        "half_width": float(half),
        "low": mean - float(half),
        "high": mean + float(half),
    }


def required_replications(x, beta: float, level: float = 0.95, n_max: int = 1000) -> int:
    """Law's approximate number of replications for an absolute error ``beta``.

    Starting from the pilot sample ``x`` (n0 values, sample variance S^2(n0)):
    n*(beta) = min { i >= n0 : t_{i-1, 1-alpha/2} * sqrt(S^2(n0) / i) <= beta }.
    The search is capped at ``n_max`` (which is returned if beta is never reached).
    """
    arr = np.asarray(x, dtype=float)
    n0 = int(arr.size)
    if n0 < 2:
        raise ValueError("the pilot sample needs at least 2 observations")
    if beta <= 0:
        raise ValueError("beta must be positive")
    var = float(arr.var(ddof=1))
    p = 1.0 - (1.0 - level) / 2.0
    for i in range(n0, n_max + 1):
        if sps.t.ppf(p, i - 1) * np.sqrt(var / i) <= beta:
            return i
    return n_max


# Config fields copied next to every replication row.
CONFIG_COLUMNS = (
    "n_drivers",
    "policy",
    "demand_scale",
    "mean_interarrival_min",
    "patience_mean_min",
    "pickup_mode",
)


def run_replications(cfg, n: int, start: int = 0) -> pd.DataFrame:
    """Run replications ``start .. start + n - 1`` and return one row per replication.

    Columns: ``replication``, every key of ``stats.summarize()``, then the config
    columns in ``CONFIG_COLUMNS``.
    """
    from ridesim.model import run_replication
    from ridesim.stats import summarize

    rows = []
    for rep in range(start, start + n):
        summary = summarize(run_replication(cfg, rep))
        row = {"replication": rep, **summary}
        for col in CONFIG_COLUMNS:
            row[col] = getattr(cfg, col)
        rows.append(row)
    return pd.DataFrame(rows)


def factorial_points(base, factors: dict[str, tuple]) -> list[tuple[int, dict, object]]:
    """The 2^k design points as ``(design_point, levels, config)``.

    ``design_point`` runs 0 .. 2^k - 1; the first factor varies slowest, low level first.
    """
    names = list(factors)
    points = []
    for dp, combo in enumerate(itertools.product(*(factors[f] for f in names))):
        levels = dict(zip(names, combo))
        points.append((dp, levels, dataclasses.replace(base, **levels)))
    return points


def stack_factorial(frames: dict, factors: dict[str, tuple], base) -> pd.DataFrame:
    """Stack per-design-point replication frames (keys = design point) into one design table.

    Adds one column per factor (raw level) and ``design_point``; stores the (low, high) pairs in
    ``df.attrs["factor_levels"]`` so ``factorial_effects`` knows which level is "+".
    """
    out = []
    for dp, levels, _ in factorial_points(base, factors):
        df = frames[dp].copy()
        for name, value in levels.items():
            df[name] = value
        df["design_point"] = dp
        out.append(df)
    result = pd.concat(out, ignore_index=True)
    result.attrs["factor_levels"] = {f: tuple(v) for f, v in factors.items()}
    return result


def factorial_design(base, factors: dict[str, tuple], n: int) -> pd.DataFrame:
    """Run every 2^k combination of ``factors`` with the same replication ids (CRN).

    ``factors`` maps a ``SimConfig`` field to ``(low, high)``. The result stacks
    ``run_replications`` output for each design point and adds one column per factor
    (holding the raw level) and a ``design_point`` index (0 .. 2^k - 1; the first
    factor varies slowest, low level first). The (low, high) pairs are stored in
    ``df.attrs["factor_levels"]`` so ``factorial_effects`` knows which level is "+".
    """
    frames = {dp: run_replications(cfg, n, start=0)  # same ids for every point: CRN
              for dp, _, cfg in factorial_points(base, factors)}
    return stack_factorial(frames, factors, base)


def _signs(df: pd.DataFrame, factor: str) -> np.ndarray:
    """+1 / -1 coding of a two-level factor column."""
    levels = df.attrs.get("factor_levels", {}).get(factor)
    if levels is None:
        levels = sorted(df[factor].unique())
    if len(levels) != 2:
        raise ValueError(f"factor {factor!r} must have exactly 2 levels, got {list(levels)}")
    low, high = levels
    col = df[factor]
    sign = np.where(col == high, 1.0, np.where(col == low, -1.0, np.nan))
    if np.isnan(sign).any():
        raise ValueError(f"factor {factor!r} has values outside {list(levels)}")
    return sign


def factorial_effects(
    df: pd.DataFrame, factors: list[str], response: str, level: float = 0.95
) -> pd.DataFrame:
    """Main effects and all two-factor interactions of a 2^k design, with t intervals.

    Definitions (Yates convention). For each replication r (column ``replication``):

    * main effect of A = mean(response at A high) - mean(response at A low);
    * two-factor interaction A:B = half the difference of the conditional effects of A,
      ``((y++ - y-+) - (y+- - y--)) / 2``. This equals
      ``mean(response where sign_A * sign_B = +1) - mean(response where sign_A * sign_B = -1)``,
      which is how it is computed (the sign is the +/-1 coding of the factor, or the product of
      two codings for an interaction).

    A t interval over the replications is built for each term. The Bonferroni intervals are
    per response: with k factors there are m = k + k(k-1)/2 terms (6 for k = 3) and each term
    uses level ``1 - (1 - level) / m``.

    Returns one row per term: ``effect`` (term name, e.g. ``"n_drivers"`` or
    ``"n_drivers:policy"``), ``response``, ``mean`` (average effect over
    replications), ``half_width``, ``low``, ``high``, ``significant`` (interval
    excludes 0), and the Bonferroni versions ``bonf_half_width``, ``bonf_low``,
    ``bonf_high``, ``bonf_significant`` at level ``1 - (1 - level) / m`` with
    ``m`` = number of terms.
    """
    work = df.copy()
    work.attrs = df.attrs
    signs = {f: _signs(work, f) for f in factors}
    terms = [(f,) for f in factors] + list(itertools.combinations(factors, 2))
    m = len(terms)
    bonf_level = 1.0 - (1.0 - level) / m

    rows = []
    for term in terms:
        sign = np.ones(len(work))
        for f in term:
            sign = sign * signs[f]
        work["_sign"] = sign
        per_rep = []
        for _, g in work.groupby("replication"):
            plus = g.loc[g["_sign"] > 0, response].mean()
            minus = g.loc[g["_sign"] < 0, response].mean()
            per_rep.append(plus - minus)
        ci = confidence_interval(per_rep, level)
        cb = confidence_interval(per_rep, bonf_level)
        rows.append(
            {
                "effect": ":".join(term),
                "response": response,
                "mean": ci["mean"],
                "half_width": ci["half_width"],
                "low": ci["low"],
                "high": ci["high"],
                "significant": bool(ci["low"] > 0 or ci["high"] < 0),
                "bonf_half_width": cb["half_width"],
                "bonf_low": cb["low"],
                "bonf_high": cb["high"],
                "bonf_significant": bool(cb["low"] > 0 or cb["high"] < 0),
            }
        )
    return pd.DataFrame(rows)


def sequential_replications(
    cfgs: dict,
    measure: str,
    beta: float,
    n0: int = 10,
    level: float = 0.95,
    n_cap: int = 2000,
    runner=None,
) -> dict:
    """Sequential procedure for the number of replications (Law, 5th ed., section 9.4.1).

    Every configuration in ``cfgs`` (name -> config) starts with ``n0`` replications (ids 0..n0-1).
    Then, repeatedly:

    1. compute the 95% half-width of ``measure`` and Law's estimate
       n*(beta) = min { i >= n : t_{i-1} * sqrt(S^2(n) / i) <= beta } from *all* replications so far
       (so S^2 is re-estimated at every step; a pilot of 10 usually underestimates it);
    2. stop if every configuration has half-width <= ``beta`` (or ``n_cap`` is reached);
    3. otherwise run replications up to the largest n* of the unmet configurations.

    All configurations always hold the same replication ids 0..n-1 (a common n; with common random
    numbers this keeps paired comparisons valid). ``runner(cfg, n, start)`` returns a DataFrame with
    one row per replication (default: ``run_replications``).

    Returns ``{"frames": {name: DataFrame}, "n": common n, "met": {name: bool},
    "history": DataFrame}``. The history has one row per iteration and configuration
    (``iteration, point, n, mean, half_width, n_star, met``).
    """
    runner = runner or run_replications
    frames = {name: runner(cfg, n0, 0) for name, cfg in cfgs.items()}
    n = n0
    rows: list[dict] = []
    iteration = 0
    while True:
        unmet_stars = []
        met = {}
        for name, frame in frames.items():
            ci = confidence_interval(frame[measure], level)
            n_star = required_replications(frame[measure], beta, level, n_max=n_cap)
            met[name] = bool(ci["half_width"] <= beta)
            rows.append({"iteration": iteration, "point": name, "n": n, "mean": ci["mean"],
                         "half_width": ci["half_width"], "n_star": n_star, "met": met[name]})
            if not met[name]:
                unmet_stars.append(n_star)
        if not unmet_stars or n >= n_cap:
            break
        target = min(max(n + 1, max(unmet_stars)), n_cap)
        for name, cfg in cfgs.items():
            extra = runner(cfg, target - n, n)
            frames[name] = pd.concat([frames[name], extra], ignore_index=True)
        n = target
        iteration += 1
    return {"frames": frames, "n": n, "met": met, "history": pd.DataFrame(rows)}


def binned_averages(trace, t_end: float, width: float) -> np.ndarray:
    """Time-weighted average of a step trace ``[(time, value), ...]`` in consecutive bins of ``width``."""
    edges = np.arange(0.0, t_end + 1e-9, width)
    times = [float(t) for t, _ in trace] + [float(t_end)]
    values = [float(v) for _, v in trace]
    out = np.zeros(len(edges) - 1)
    for k, value in enumerate(values):
        lo, hi = times[k], min(times[k + 1], t_end)
        if hi <= lo:
            continue
        first, last = int(lo // width), min(int(np.ceil(hi / width)) - 1, len(out) - 1)
        for b in range(first, last + 1):
            out[b] += value * (min(hi, edges[b + 1]) - max(lo, edges[b]))
    return out / width


def welch_moving_average(curves: np.ndarray, w: int) -> np.ndarray:
    """Welch's moving average of the across-replication mean of ``curves`` (replications x bins).

    For bin i < w the window is the symmetric one of half-width i (it shrinks at the start); otherwise
    bins i - w .. i + w are averaged. Bins that would need data beyond the end are not returned.
    """
    mean = np.asarray(curves, dtype=float).mean(axis=0)
    out = []
    for i in range(len(mean) - w):
        half = min(i, w)
        out.append(mean[i - half: i + half + 1].mean())
    return np.array(out)


def startup_check(runs, t_end: float, bin_min: float = 10.0, window: int = 10, frac: float = 0.95,
                  skip_min: float = 500.0) -> dict:
    """Numbers of the Welch-style start-up check of notebook section 10.2 (one definition for text and figure).

    ``runs`` are long replications of the base case (traces ``q_trace``, ``l_trace``, ``b_trace``). The
    long-run level of each measure is its time average over ``[skip_min, t_end]`` (mean and 95% half-width over
    the replications). ``l_within_min`` is the centre of the first ``bin_min`` bin from which the smoothed L(t)
    (Welch moving average of half-width ``window`` bins) stays at or above ``frac`` of the long-run L.
    """
    first = int(skip_min // bin_min)
    levels: dict = {}
    smooth_l = None
    for key, trace in (("avg_Q", "q_trace"), ("avg_L", "l_trace"), ("avg_B", "b_trace")):
        curves = np.array([binned_averages(getattr(r, trace), t_end, bin_min) for r in runs])
        per_rep = curves[:, first:].mean(axis=1)
        ci = confidence_interval(per_rep)
        levels[key] = {"mean": ci["mean"], "half_width": ci["half_width"], "n": ci["n"]}
        if key == "avg_B":
            n_drivers = runs[0].cfg.n_drivers
            levels["utilization_busy"] = {"mean": ci["mean"] / n_drivers, "half_width": ci["half_width"] / n_drivers,
                                          "n": ci["n"]}
        if key == "avg_L":
            smooth_l = welch_moving_average(curves, window)
    target = frac * levels["avg_L"]["mean"]
    below = np.nonzero(smooth_l < target)[0]
    start = 0 if len(below) == 0 else int(below[-1]) + 1
    return {"replications": len(runs), "horizon_min": t_end, "skip_min": skip_min, "bin_min": bin_min,
            "window_bins": window, "frac": frac, "long_run": levels,
            "l_within_min": (start + 0.5) * bin_min}
