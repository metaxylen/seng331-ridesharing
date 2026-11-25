"""Tests for ridesim.stats (seam: time_average and summarize on hand-built results)."""

import math

import pytest

from ridesim.config import SimConfig
from ridesim.model import ReplicationResult, RequestRecord
from ridesim.stats import summarize, time_average


def test_time_average_matches_plan_example():
    # PLAN.md T2.4: (0*2 + 3*3 + 1*5) / 10 = 1.4
    assert time_average([(0, 0), (2, 3), (5, 1)], 10) == pytest.approx(1.4)


def test_time_average_is_time_weighted_not_a_plain_mean():
    # plain mean of values would be 0.5; time-weighted is 0.9
    assert time_average([(0, 0), (9, 1)], 10) == pytest.approx(0.1)
    assert time_average([(0, 1), (9, 0)], 10) == pytest.approx(0.9)


def test_time_average_handles_simultaneous_changes_and_late_entries():
    # two entries at t=2 (zero-width segment) and an entry after t_end that must be ignored
    assert time_average([(0, 0), (2, 5), (2, 1), (12, 9)], 10) == pytest.approx(0.8)


def test_time_average_empty_trace_is_zero():
    assert time_average([], 10) == 0.0


def _hand_built_result() -> ReplicationResult:
    cfg = SimConfig(n_drivers=2, horizon_min=30.0)
    reqs = [
        # served, no delay: delay 0, wait 2, in system 12
        RequestRecord(0, 0.0, t_assign=0.0, t_pickup=2.0, t_dropoff=12.0),
        # served after waiting: delay 4, wait 6, in system 19
        RequestRecord(1, 1.0, t_assign=5.0, t_pickup=7.0, t_dropoff=20.0),
        # abandoned: queue time 4, wait 4, in system 4
        RequestRecord(2, 2.0, t_abandon=6.0),
        # still on the way to pickup at the horizon: excluded from per-request averages (D-11)
        RequestRecord(3, 9.0, t_assign=10.0, t_pickup=12.0),
    ]
    return ReplicationResult(
        cfg=cfg, replication=0, requests=reqs,
        q_trace=[(0, 0), (2, 1), (6, 0)],
        b_trace=[(0, 0), (1, 2), (10, 1)],
        trip_trace=[(0, 0), (2, 1), (12, 0)],
        l_trace=[(0, 0), (3, 3)],
        events=[],
    )


def test_summarize_counts():
    s = summarize(_hand_built_result())
    assert s["n_requests"] == 4
    assert s["n_served"] == 2
    assert s["n_abandoned"] == 1
    assert s["n_in_system_end"] == 1
    assert s["abandonment_rate"] == pytest.approx(1 / 3)   # abandoned / finished


def test_summarize_per_request_averages():
    s = summarize(_hand_built_result())
    assert s["avg_queue_delay"] == pytest.approx(2.0)                 # served only: (0 + 4) / 2
    assert s["avg_time_in_queue_all"] == pytest.approx(8 / 3)         # (0 + 4 + 4) / 3
    assert s["avg_rider_wait"] == pytest.approx(4.0)                  # (2 + 6 + 4) / 3
    assert s["avg_time_in_system"] == pytest.approx(35 / 3)           # (12 + 19 + 4) / 3
    assert s["avg_time_in_system_served"] == pytest.approx(15.5)      # (12 + 19) / 2
    assert s["pct_wait_over_5min"] == pytest.approx(100 / 3)          # waits 2, 6, 4 -> one above 5


def test_summarize_time_averages_and_utilization():
    s = summarize(_hand_built_result())
    assert s["avg_Q"] == pytest.approx(4 / 30)
    assert s["max_Q"] == 1
    assert s["avg_L"] == pytest.approx(2.7)
    assert s["utilization_busy"] == pytest.approx(38 / 30 / 2)    # divided by N, not by trips
    assert s["utilization_trip"] == pytest.approx(10 / 30 / 2)


def test_summarize_has_every_contract_key():
    keys = {
        "n_requests", "n_served", "n_abandoned", "n_in_system_end", "abandonment_rate",
        "avg_queue_delay", "avg_time_in_queue_all", "avg_rider_wait", "avg_time_in_system",
        "avg_time_in_system_served", "avg_Q", "avg_L", "utilization_busy", "utilization_trip",
        "max_Q", "pct_wait_over_5min",
    }
    assert set(summarize(_hand_built_result())) == keys


def test_summarize_with_no_finished_requests_gives_nan_not_crash():
    cfg = SimConfig(n_drivers=1, horizon_min=10.0)
    res = ReplicationResult(cfg, 0, [], [(0, 0)], [(0, 0)], [(0, 0)], [(0, 0)], [])
    s = summarize(res)
    assert s["n_requests"] == 0
    assert math.isnan(s["avg_queue_delay"])
    assert s["abandonment_rate"] == 0.0
    assert s["avg_Q"] == 0.0
