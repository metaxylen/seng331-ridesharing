"""SimPy model (placeholder while stats is developed test-first)."""

from __future__ import annotations

from dataclasses import dataclass, field

from ridesim.config import SimConfig


@dataclass
class RequestRecord:
    """Everything we know about one ride request (filled in as the request moves through the system)."""

    id: int
    t_request: float
    t_assign: float | None = None
    t_pickup: float | None = None
    t_dropoff: float | None = None
    t_abandon: float | None = None
    driver_id: int | None = None
    pickup_min: float | None = None       # set at assignment (geometry) or arrival (uniform / zero mode)
    trip_min: float | None = None         # drawn at arrival (D-12)
    patience_min: float | None = None     # drawn at arrival (D-12)
    pickup_uniform_min: float | None = None  # drawn at arrival, used only in uniform mode
    origin: tuple[float, float] | None = None       # drawn at arrival
    destination: tuple[float, float] | None = None  # drawn at arrival


@dataclass
class ReplicationResult:
    """Output of one replication: request records plus the step-function traces."""

    cfg: SimConfig
    replication: int
    requests: list[RequestRecord]
    q_trace: list[tuple[float, int]]   # (time, Q) at every change, starts with (0, 0)
    b_trace: list[tuple[float, int]]   # (time, busy drivers)
    trip_trace: list[tuple[float, int]]  # (time, drivers with a rider on board)
    l_trace: list[tuple[float, int]]   # (time, number in system)
    events: list[dict] = field(default_factory=list)  # empty unless cfg.record_events


def run_replication(cfg: SimConfig, replication: int) -> ReplicationResult:
    raise NotImplementedError
