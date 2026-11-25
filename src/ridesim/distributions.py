"""Random input generation.

Every replication owns six independent random streams (D-12). Keeping the
streams separate gives *common random numbers* (CRN): when two configurations
are compared (e.g. nearest vs random policy), the same stream positions feed the
same riders, so differences come from the system and not from luck.

All times are minutes. No global ``random`` or ``np.random.seed`` is used.
"""

from __future__ import annotations

import math

import numpy as np

from ridesim.config import SimConfig


def lognormal_params(mean: float, sd: float) -> tuple[float, float]:
    """Return (mu, sigma) of the *underlying normal* for a lognormal with the given mean and sd.

    NumPy's ``lognormal(mean, sigma)`` expects the parameters of the underlying normal,
    not the mean of the lognormal itself (PLAN.md pitfall 1):
        sigma^2 = ln(1 + (sd / mean)^2),   mu = ln(mean) - sigma^2 / 2
    """
    sigma = math.sqrt(math.log(1.0 + (sd / mean) ** 2))
    mu = math.log(mean) - sigma**2 / 2.0
    return mu, sigma


class InputStreams:
    """Six independent random streams for one (seed, replication) pair."""

    def __init__(self, seed: int, replication: int):
        self._seed, self._replication = seed, replication
        children = np.random.SeedSequence([seed, replication]).spawn(6)
        gens = [np.random.default_rng(c) for c in children]
        self._interarrival, self._trip, self._pickup, self._patience, self._location, self._choice = gens

    def interarrival(self, mean: float) -> float:
        """Exponential time to the next request. ``scale`` is the mean, not the rate."""
        return float(self._interarrival.exponential(scale=mean))

    def trip_time(self, cfg: SimConfig) -> float:
        """Trip duration (minutes): lognormal (D-2) or exponential (V&V only)."""
        if cfg.trip_dist == "lognormal":
            mu, sigma = lognormal_params(cfg.trip_mean_min, cfg.trip_sd_min)
            return float(self._trip.lognormal(mean=mu, sigma=sigma))
        if cfg.trip_dist == "exponential":
            return float(self._trip.exponential(scale=cfg.trip_mean_min))
        raise ValueError(f"unknown trip_dist: {cfg.trip_dist!r}")

    def pickup_uniform(self, lo: float, hi: float) -> float:
        """Literal-PDF pickup time, U(lo, hi). Drawn for every request (D-12), used only in uniform mode."""
        return float(self._pickup.uniform(lo, hi))

    def patience(self, mean: float) -> float:
        """Exponential patience; infinity if the mean is infinite (nobody abandons)."""
        if math.isinf(mean):
            return math.inf
        return float(self._patience.exponential(scale=mean))

    def location(self) -> tuple[float, float]:
        """Uniform point in the unit square (the city zone, D-3)."""
        x, y = self._location.random(2)
        return float(x), float(y)

    def choice(self, n: int) -> int:
        """Uniform index 0..n-1, used by the random dispatch policy."""
        return int(self._choice.integers(0, n))

    def initial_position(self, driver_id: int) -> tuple[float, float]:
        """Starting position of one driver, uniform in the unit square.

        Each driver gets its own tiny generator (seed path [seed, replication, driver_id]),
        separate from the six streams. Why: if starting positions came from the shared
        ``location`` stream, a fleet of 20 would use fewer draws than a fleet of 30 and every
        rider location after that would shift, breaking CRN across fleet sizes (V6).
        Here driver k starts at the same place whatever the fleet size is.
        """
        rng = np.random.default_rng(np.random.SeedSequence([self._seed, self._replication, driver_id]))
        x, y = rng.random(2)
        return float(x), float(y)
