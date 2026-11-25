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


def factorial_design(base, factors: dict[str, tuple], n: int) -> pd.DataFrame:
    """Run every 2^k combination of ``factors`` with the same replication ids (CRN).

    ``factors`` maps a ``SimConfig`` field to ``(low, high)``. The result stacks
    ``run_replications`` output for each design point and adds one column per factor
    (holding the raw level) and a ``design_point`` index (0 .. 2^k - 1; the first
    factor varies slowest, low level first). The (low, high) pairs are stored in
    ``df.attrs["factor_levels"]`` so ``factorial_effects`` knows which level is "+".
    """
    names = list(factors)
    frames = []
    for dp, combo in enumerate(itertools.product(*(factors[f] for f in names))):
        levels = dict(zip(names, combo))
        cfg = dataclasses.replace(base, **levels)
        df = run_replications(cfg, n, start=0)  # same ids for every point: CRN
        for name, value in levels.items():
            df[name] = value
        df["design_point"] = dp
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out.attrs["factor_levels"] = {f: tuple(factors[f]) for f in names}
    return out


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

    For each replication r (column ``replication``) the effect of a term is
    ``mean(response where sign = +1) - mean(response where sign = -1)``, where the
    sign is the +/-1 coding of the factor (or the product of two codings for an
    interaction). A t interval over the replications is built for each term.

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
