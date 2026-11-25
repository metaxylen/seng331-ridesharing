"""Simulation configuration.

One frozen dataclass holds every input of a replication. Time unit is minutes
everywhere (an input of 45 s is written as 0.75 min).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SimConfig:
    """All parameters of one simulation run (decisions D-1 .. D-14 in PLAN.md)."""

    n_drivers: int = 30
    mean_interarrival_min: float = 0.5    # 30 s (D-1)
    demand_scale: float = 1.0             # 0.8 / 1.2 factor
    trip_mean_min: float = 10.0
    trip_sd_min: float = 4.0
    trip_dist: str = "lognormal"          # "lognormal" | "exponential" (V&V only)
    pickup_mode: str = "geometry"         # "geometry" | "uniform" | "zero" (V&V only)
    pickup_min: float = 2.0
    pickup_max: float = 8.0
    patience_mean_min: float = 5.0        # float("inf") = nobody abandons (V&V)
    policy: str = "nearest"               # "nearest" | "random"
    horizon_min: float = 480.0
    seed: int = 20261125
    record_events: bool = False           # True only for the animation run
