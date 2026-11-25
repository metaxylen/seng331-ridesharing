"""Verification and validation of the SimPy model (PLAN.md section 8.1, V1-V8).

Seam: ``run_replication`` returning a ``ReplicationResult`` (plus ``summarize`` for the
aggregate checks). The tests never look inside the model's private objects.
"""

import dataclasses
import itertools
import math

import pytest
import simpy

from ridesim.config import SimConfig
from ridesim.geometry import distance, pickup_time
from ridesim.model import run_replication
from ridesim.stats import summarize

# ----------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------


def erlang_c(c: int, a: float) -> float:
    """Erlang-C: probability that an arriving customer must wait in an M/M/c queue.

    c = number of servers, a = offered load = lambda / mu (must satisfy a < c).
        C(c, a) = (a^c / c!) * (c / (c - a)) / (sum_{k<c} a^k / k!  +  (a^c / c!) * (c / (c - a)))
    """
    top = (a**c / math.factorial(c)) * (c / (c - a))
    bottom = sum(a**k / math.factorial(k) for k in range(c)) + top
    return top / bottom


def erlang_c_mean_wait(c: int, lam: float, mu: float) -> float:
    """Mean wait in queue Wq = C(c, a) / (c*mu - lam)."""
    return erlang_c(c, lam / mu) / (c * mu - lam)


def final_state_by_time(trace):
    """Collapse a trace to one value per distinct time (the last entry at that time)."""
    out = {}
    for t, v in trace:
        out[t] = v
    return out


def small_cfg(**kw) -> SimConfig:
    """A short, busy configuration used by quick tests."""
    base = {"n_drivers": 5, "horizon_min": 240.0, "seed": 7}
    base.update(kw)
    return SimConfig(**base)


# ----------------------------------------------------------------------------------------
# structure of the result
# ----------------------------------------------------------------------------------------


def test_traces_start_at_zero_and_time_never_goes_backwards():
    res = run_replication(SimConfig(), 0)
    for trace in (res.q_trace, res.b_trace, res.trip_trace, res.l_trace):
        assert trace[0] == (0, 0)
        times = [t for t, _ in trace]
        assert times == sorted(times)
        assert times[-1] <= res.cfg.horizon_min


def test_arrivals_stop_at_horizon_and_ids_are_sequential():
    res = run_replication(SimConfig(), 0)
    assert [r.id for r in res.requests] == list(range(len(res.requests)))
    assert all(r.t_request < res.cfg.horizon_min for r in res.requests)
    assert len(res.requests) > 800     # about 480 / 0.5 = 960 expected


def test_every_request_attribute_is_drawn_at_arrival():
    res = run_replication(SimConfig(), 1)
    for r in res.requests:
        assert r.origin is not None and r.destination is not None
        assert r.trip_min > 0 and r.patience_min > 0 and 2.0 <= r.pickup_uniform_min <= 8.0


def test_request_lifecycles_are_consistent():
    res = run_replication(small_cfg(n_drivers=3, demand_scale=1.5), 0)
    served = abandoned = 0
    for r in res.requests:
        assert not (r.t_dropoff is not None and r.t_abandon is not None)
        if r.t_abandon is not None:
            abandoned += 1
            assert r.t_assign is None and r.t_pickup is None
            assert r.t_abandon - r.t_request == pytest.approx(r.patience_min)
        if r.t_dropoff is not None:
            served += 1
            assert r.t_request <= r.t_assign <= r.t_pickup <= r.t_dropoff
            assert r.t_pickup - r.t_assign == pytest.approx(r.pickup_min)
            assert r.t_dropoff - r.t_pickup == pytest.approx(r.trip_min)
            # a rider who was served from the queue was assigned before patience ran out
            assert r.t_assign - r.t_request <= r.patience_min + 1e-9
    assert served > 0 and abandoned > 0


# ----------------------------------------------------------------------------------------
# V1-V6 (fast)
# ----------------------------------------------------------------------------------------


def test_v1_conservation():
    for rep in range(3):
        s = summarize(run_replication(SimConfig(), rep))
        assert s["n_requests"] == s["n_served"] + s["n_abandoned"] + s["n_in_system_end"]


def test_v2_reproducibility():
    cfg = SimConfig()
    a, b = summarize(run_replication(cfg, 3)), summarize(run_replication(cfg, 3))
    assert a == b
    assert summarize(run_replication(cfg, 4)) != a


def test_v3_no_driver_is_free_while_a_request_waits():
    cfg = small_cfg(n_drivers=5, demand_scale=1.6)
    res = run_replication(cfg, 0)
    q, b = final_state_by_time(res.q_trace), final_state_by_time(res.b_trace)
    times = sorted(set(q) | set(b))
    q_now = b_now = 0
    checked_waiting = 0
    for t in times:
        q_now = q.get(t, q_now)
        b_now = b.get(t, b_now)
        if q_now > 0:
            checked_waiting += 1
            assert b_now == cfg.n_drivers, f"driver free while Q={q_now} at t={t}"
        assert 0 <= b_now <= cfg.n_drivers
    assert checked_waiting > 10     # the run really had a queue, so the check means something


def test_v4_infinite_patience_never_abandons_and_never_creates_infinite_timeout(monkeypatch):
    delays = []
    original = simpy.Environment.timeout

    def spy(self, delay, value=None):
        delays.append(delay)
        return original(self, delay, value)

    monkeypatch.setattr(simpy.Environment, "timeout", spy)
    cfg = small_cfg(n_drivers=2, demand_scale=2.0, patience_mean_min=float("inf"))
    res = run_replication(cfg, 0)
    s = summarize(res)
    assert s["n_abandoned"] == 0
    assert s["avg_queue_delay"] > 1.0           # there was real waiting
    assert delays and not any(math.isinf(d) for d in delays)


def test_v4_tiny_patience_makes_most_riders_abandon():
    cfg = SimConfig(n_drivers=5, demand_scale=2.0, patience_mean_min=0.01, horizon_min=480.0)
    assert summarize(run_replication(cfg, 0))["abandonment_rate"] > 0.5


def test_v5_huge_fleet_has_no_queueing():
    cfg = SimConfig(n_drivers=500)
    res = run_replication(cfg, 0)
    s = summarize(res)
    assert all(r.t_assign == r.t_request for r in res.requests if r.t_assign is not None)
    assert s["avg_queue_delay"] == 0.0
    assert s["n_abandoned"] == 0 and s["max_Q"] == 0
    assert s["utilization_busy"] < 0.1


@pytest.mark.parametrize("changed", [
    {"policy": "random"},
    {"n_drivers": 20},
    {"n_drivers": 45, "policy": "random"},
])
def test_v6_common_random_numbers_across_policy_and_fleet_size(changed):
    base = run_replication(SimConfig(), 2)
    other = run_replication(dataclasses.replace(SimConfig(), **changed), 2)
    assert len(base.requests) == len(other.requests)
    for a, b in zip(base.requests, other.requests, strict=True):
        assert (a.id, a.t_request, a.origin, a.destination) == (b.id, b.t_request, b.origin, b.destination)
        assert (a.trip_min, a.patience_min, a.pickup_uniform_min) == (b.trip_min, b.patience_min, b.pickup_uniform_min)


# ----------------------------------------------------------------------------------------
# decisions D-5, D-6, pickup modes, event log
# ----------------------------------------------------------------------------------------


def test_d6_waiting_list_is_fifo():
    cfg = small_cfg(n_drivers=1, demand_scale=2.0, patience_mean_min=float("inf"))
    res = run_replication(cfg, 0)
    assigned = sorted((r for r in res.requests if r.t_assign is not None), key=lambda r: r.t_assign)
    assert [r.id for r in assigned] == list(range(len(assigned)))


def test_d5_driver_stays_at_the_last_destination():
    """With a single driver, pickup time of each ride is set by the previous drop-off point."""
    cfg = small_cfg(n_drivers=1, patience_mean_min=float("inf"))
    res = run_replication(cfg, 0)
    rides = sorted((r for r in res.requests if r.t_assign is not None), key=lambda r: r.t_assign)
    assert len(rides) > 5
    for prev, cur in itertools.pairwise(rides):
        expected = pickup_time(distance(prev.destination, cur.origin), cfg.pickup_min, cfg.pickup_max)
        assert cur.pickup_min == pytest.approx(expected)


def test_pickup_modes():
    geo = run_replication(small_cfg(pickup_mode="geometry"), 0)
    assert all(2.0 <= r.pickup_min <= 8.0 for r in geo.requests if r.pickup_min is not None)
    uni = run_replication(small_cfg(pickup_mode="uniform"), 0)
    assert all(r.pickup_min == r.pickup_uniform_min for r in uni.requests if r.t_assign is not None)
    zero = run_replication(small_cfg(pickup_mode="zero"), 0)
    assert all(r.t_pickup == r.t_assign for r in zero.requests if r.t_pickup is not None)


def test_nearest_policy_gives_shorter_pickups_than_random():
    cfg = SimConfig(n_drivers=30, horizon_min=960.0)

    def mean_pickup(policy):
        res = run_replication(dataclasses.replace(cfg, policy=policy), 0)
        xs = [r.pickup_min for r in res.requests if r.pickup_min is not None]
        return sum(xs) / len(xs)

    assert mean_pickup("nearest") < mean_pickup("random")


def test_event_log_format_matches_the_animation_contract():
    cfg = small_cfg(record_events=True)
    res = run_replication(cfg, 0)
    first = res.events[0]
    assert first["t"] == 0.0 and first["kind"] == "init"
    assert [d[0] for d in first["drivers"]] == list(range(cfg.n_drivers))
    assert all(0 <= x < 1 and 0 <= y < 1 for _, x, y in first["drivers"])
    by_id = {r.id: r for r in res.requests}
    kinds = {"request", "assign", "pickup", "dropoff", "abandon"}
    times = [e["t"] for e in res.events]
    assert times == sorted(times)
    for e in res.events[1:]:
        assert e["kind"] in kinds
        assert set(e) == {"t", "kind", "request_id", "driver_id", "x", "y"}
        r = by_id[e["request_id"]]
        expected_xy = r.destination if e["kind"] == "dropoff" else r.origin
        assert (e["x"], e["y"]) == expected_xy
        if e["kind"] == "request":
            assert e["driver_id"] is None
        if e["kind"] in ("assign", "pickup", "dropoff"):
            assert e["driver_id"] == r.driver_id
    count = lambda k: sum(e["kind"] == k for e in res.events)
    assert count("request") == len(res.requests)
    assert count("dropoff") == sum(r.t_dropoff is not None for r in res.requests)
    assert count("abandon") == sum(r.t_abandon is not None for r in res.requests)


def test_event_log_is_empty_unless_requested():
    assert run_replication(small_cfg(), 0).events == []


# ----------------------------------------------------------------------------------------
# V7, V8 (slow)
# ----------------------------------------------------------------------------------------


@pytest.mark.slow
def test_v7_littles_law_holds_in_a_long_run():
    cfg = SimConfig(horizon_min=5000.0)
    res = run_replication(cfg, 0)
    s = summarize(res)
    lam = s["n_requests"] / cfg.horizon_min
    assert s["avg_L"] == pytest.approx(lam * s["avg_time_in_system"], rel=0.05)
    # same law for the queue alone: avg_Q = lambda * (mean time in the waiting list)
    assert s["avg_Q"] == pytest.approx(lam * s["avg_time_in_queue_all"], rel=0.05)


@pytest.mark.slow
def test_v8_matches_erlang_c_for_an_mmc_configuration():
    c, lam, mean_service = 5, 0.8, 5.0
    mu = 1.0 / mean_service                                   # a = lam / mu = 4, rho = 0.8
    expected = erlang_c_mean_wait(c, lam, mu)
    cfg = SimConfig(n_drivers=c, mean_interarrival_min=1.0 / lam, trip_dist="exponential",
                    trip_mean_min=mean_service, pickup_mode="zero",
                    patience_mean_min=float("inf"), horizon_min=20_000.0)
    delays = [summarize(run_replication(cfg, rep))["avg_queue_delay"] for rep in range(5)]
    observed = sum(delays) / len(delays)
    assert observed == pytest.approx(expected, rel=0.10)


def test_erlang_c_helper_against_known_values():
    # Textbook value: c = 1 reduces to rho; c = 2, a = 1 gives C = 1/3.
    assert erlang_c(1, 0.5) == pytest.approx(0.5)
    assert erlang_c(2, 1.0) == pytest.approx(1 / 3)
    assert erlang_c_mean_wait(1, 0.5, 1.0) == pytest.approx(1.0)   # M/M/1: rho / (mu - lam)
