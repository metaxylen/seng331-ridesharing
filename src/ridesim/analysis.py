"""Output analysis: confidence intervals, number of replications, factorial design.

All times are in minutes. ``ridesim.config``, ``ridesim.model`` and ``ridesim.stats``
are imported lazily inside the functions that need them, so this module can be
imported on its own.
"""

from __future__ import annotations

import numpy as np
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
