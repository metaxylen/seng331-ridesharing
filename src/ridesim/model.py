"""SimPy model of ride-sharing dispatch in a city zone.

How the event graph (PLAN.md section 5) maps onto SimPy
-------------------------------------------------------
* Arrival stream      -> ``_Sim.arrival_process`` (one generator, creates one process per request)
* Arrival(i)          -> start of ``_Sim.request_process(i)``
* waiting + Abandon   -> ``yield got | env.timeout(patience)`` (the "or" of two events,
                         as in SimPy's Bank Renege example)
* Assign / Pickup / Dropoff -> ``_Sim.assign`` and the timeouts in ``_Sim.driver_service``
* cancelling edge     -> if a driver was given to the rider (``got.triggered``) the patience
                         timeout is simply ignored when it fires later

State variables: Q = riders in the waiting list, free = drivers not busy, B = N - len(free).
Time unit is minutes. All randomness comes from ``InputStreams`` (six streams, D-12).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import simpy

from ridesim.config import SimConfig
from ridesim.distributions import InputStreams
from ridesim.geometry import distance, pickup_time, select_driver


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


class _Sim:
    """Mutable simulation state for one replication (private to this module)."""

    def __init__(self, env: simpy.Environment, cfg: SimConfig, replication: int):
        self.env = env
        self.cfg = cfg
        self.streams = InputStreams(cfg.seed, replication)
        self.replication = replication

        # Drivers: free list holds (driver_id, position). Positions come from per-driver
        # generators so fleet size does not shift any other random stream (CRN).
        self.position = {k: self.streams.initial_position(k) for k in range(cfg.n_drivers)}
        self.free: list[tuple[int, tuple[float, float]]] = [
            (k, self.position[k]) for k in range(cfg.n_drivers)
        ]
        self.waiting: list[tuple[RequestRecord, simpy.Event]] = []   # FIFO (D-6)
        self.records: list[RequestRecord] = []

        # Current values of the four counted quantities, and their traces.
        self.n_busy = 0     # B(t): drivers in pickup or trip phase
        self.n_trip = 0     # drivers with a rider on board
        self.n_system = 0   # L(t): riders in the system (waiting, picked up, riding)
        self.q_trace = [(0.0, 0)]
        self.b_trace = [(0.0, 0)]
        self.trip_trace = [(0.0, 0)]
        self.l_trace = [(0.0, 0)]
        self.events: list[dict] = []
        if cfg.record_events:
            self.events.append({"t": 0.0, "kind": "init",
                                "drivers": [(k, *self.position[k]) for k in range(cfg.n_drivers)]})

    # ---- traces: called after every change of the counted quantity --------------------------
    def trace_q(self):
        self.q_trace.append((self.env.now, len(self.waiting)))

    def trace_b(self):
        self.b_trace.append((self.env.now, self.n_busy))

    def trace_trip(self):
        self.trip_trace.append((self.env.now, self.n_trip))

    def trace_l(self):
        self.l_trace.append((self.env.now, self.n_system))

    def log(self, kind: str, rec: RequestRecord, driver_id: int | None, xy: tuple[float, float]):
        """Append one animation event (only when ``record_events`` is on)."""
        if self.cfg.record_events:
            self.events.append({"t": self.env.now, "kind": kind, "request_id": rec.id,
                                "driver_id": driver_id, "x": xy[0], "y": xy[1]})

    # ---- events -----------------------------------------------------------------------------
    def new_record(self, i: int) -> RequestRecord:
        """Arrival(i): create the record and draw EVERY per-request attribute now (D-12).

        Drawing at arrival, even for values that may never be used, keeps rider i identical
        across configurations (policy, fleet size): the CRN requirement.
        """
        cfg, s = self.cfg, self.streams
        rec = RequestRecord(i, self.env.now)
        rec.origin = s.location()
        rec.destination = s.location()
        rec.trip_min = s.trip_time(cfg)
        rec.patience_min = s.patience(cfg.patience_mean_min)
        rec.pickup_uniform_min = s.pickup_uniform(cfg.pickup_min, cfg.pickup_max)
        if cfg.pickup_mode == "uniform":
            rec.pickup_min = rec.pickup_uniform_min
        elif cfg.pickup_mode == "zero":
            rec.pickup_min = 0.0
        elif cfg.pickup_mode != "geometry":
            raise ValueError(f"unknown pickup_mode: {cfg.pickup_mode!r}")
        self.records.append(rec)
        self.n_system += 1
        self.trace_l()
        self.log("request", rec, None, rec.origin)
        return rec

    def assign(self, rec: RequestRecord, driver_id: int, from_queue: bool):
        """Assign(i, k): driver k starts driving to the rider; schedules Pickup after the pickup time."""
        rec.t_assign = self.env.now
        rec.driver_id = driver_id
        if self.cfg.pickup_mode == "geometry":
            d = distance(self.position[driver_id], rec.origin)
            rec.pickup_min = pickup_time(d, self.cfg.pickup_min, self.cfg.pickup_max)
        if not from_queue:          # a driver coming back from a trip was busy already
            self.n_busy += 1
            self.trace_b()
        self.log("assign", rec, driver_id, rec.origin)
        self.env.process(self.driver_service(rec, driver_id))

    def request_process(self, i: int):
        """One rider: arrives, is assigned at once or waits with a patience limit."""
        rec = self.new_record(i)
        if self.free:                                        # Arrival -> Assign
            idx = select_driver(self.free, rec.origin, self.cfg.policy, self.streams)
            driver_id, _ = self.free.pop(idx)
            self.assign(rec, driver_id, from_queue=False)
            return
        got = self.env.event()                               # Arrival -> join the waiting list
        self.waiting.append((rec, got))
        self.trace_q()
        if math.isinf(rec.patience_min):
            yield got                                        # nobody abandons: no infinite timeout
        else:
            yield got | self.env.timeout(rec.patience_min)   # race: driver vs. patience
        if not got.triggered:                                # Abandon(i)
            self.waiting.remove((rec, got))
            rec.t_abandon = self.env.now
            self.n_system -= 1
            self.trace_q()
            self.trace_l()
            self.log("abandon", rec, None, rec.origin)
        # else: ``release`` already assigned a driver in the same step (cancelling edge)

    def driver_service(self, rec: RequestRecord, k: int):
        """Assign -> Pickup -> Dropoff for one ride."""
        yield self.env.timeout(rec.pickup_min)
        rec.t_pickup = self.env.now
        self.n_trip += 1
        self.trace_trip()
        self.log("pickup", rec, k, rec.origin)
        yield self.env.timeout(rec.trip_min)
        rec.t_dropoff = self.env.now
        self.n_trip -= 1
        self.n_system -= 1
        self.trace_trip()
        self.trace_l()
        self.log("dropoff", rec, k, rec.destination)
        self.release(k, rec)

    def release(self, k: int, rec: RequestRecord):
        """Dropoff(i, k): driver k is now at the rider's destination (D-5).

        If someone waits, the head of the list takes the driver. We pop the rider AND call
        ``got.succeed()`` in the same step, so a patience timeout firing at the same instant
        sees ``got.triggered`` and does not abandon (PLAN.md pitfall 4).
        """
        self.position[k] = rec.destination
        if self.waiting:
            nxt, got = self.waiting.pop(0)
            got.succeed()
            self.trace_q()
            self.assign(nxt, k, from_queue=True)
        else:
            self.free.append((k, self.position[k]))
            self.n_busy -= 1
            self.trace_b()

    def arrival_process(self):
        """Request stream: first rider at t = 0, then exponential gaps; stops at the horizon."""
        mean_gap = self.cfg.mean_interarrival_min / self.cfg.demand_scale
        i = 0
        while True:
            self.env.process(self.request_process(i))
            i += 1
            yield self.env.timeout(self.streams.interarrival(mean_gap))
            if self.env.now >= self.cfg.horizon_min:
                return


def run_replication(cfg: SimConfig, replication: int) -> ReplicationResult:
    """Run one terminating replication of ``cfg.horizon_min`` minutes (D-11) and return all records."""
    env = simpy.Environment()
    sim = _Sim(env, cfg, replication)
    env.process(sim.arrival_process())
    env.run(until=cfg.horizon_min)
    return ReplicationResult(cfg=cfg, replication=replication, requests=sim.records,
                             q_trace=sim.q_trace, b_trace=sim.b_trace,
                             trip_trace=sim.trip_trace, l_trace=sim.l_trace, events=sim.events)
