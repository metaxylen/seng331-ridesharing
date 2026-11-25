"""City geometry: distances, pickup times and dispatch policies.

The city zone is the unit square (D-3). A driver needs 2 to 8 minutes to reach a
rider, growing linearly with the straight-line distance d (0 to sqrt(2)).
"""

from __future__ import annotations

import math

from ridesim.distributions import InputStreams

Point = tuple[float, float]


def distance(a: Point, b: Point) -> float:
    """Euclidean distance between two points of the unit square."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pickup_time(d: float, lo: float = 2.0, hi: float = 8.0) -> float:
    """Minutes to reach a rider at distance d: lo + (hi - lo) * d / sqrt(2) (D-3)."""
    return lo + (hi - lo) * d / math.sqrt(2.0)


def select_driver(free: list[tuple[int, Point]], rider: Point, policy: str,
                  streams: InputStreams) -> int:
    """Choose a driver among the free ones; return the index into ``free``.

    ``free`` holds (driver_id, position) pairs.
    - "nearest": smallest distance to the rider; ties go to the lowest driver id.
    - "random": uniform choice using the dedicated random-policy stream. The stream
      is only touched under this policy, so the nearest policy never shifts it (CRN).
    """
    if not free:
        raise ValueError("select_driver needs at least one free driver")
    if policy == "nearest":
        return min(range(len(free)), key=lambda i: (distance(free[i][1], rider), free[i][0]))
    if policy == "random":
        return streams.choice(len(free))
    raise ValueError(f"unknown policy: {policy!r}")
