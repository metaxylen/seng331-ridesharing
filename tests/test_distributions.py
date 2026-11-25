"""Tests for ridesim.distributions (seam: the public InputStreams interface)."""

import math

import numpy as np
import pytest

from ridesim.config import SimConfig
from ridesim.distributions import InputStreams, lognormal_params


def test_lognormal_params_match_hand_calculation():
    # PLAN.md D-2: mean 10, sd 4 -> sigma = 0.3853, mu = 2.2284 (worked example from the plan)
    mu, sigma = lognormal_params(10.0, 4.0)
    assert sigma == pytest.approx(0.3853, abs=1e-4)
    assert mu == pytest.approx(2.2284, abs=1e-4)


def test_lognormal_params_zero_sd_is_degenerate():
    mu, sigma = lognormal_params(7.0, 0.0)
    assert sigma == 0.0
    assert math.exp(mu) == pytest.approx(7.0)


def test_same_seed_and_replication_give_identical_sequences():
    a, b = InputStreams(123, 4), InputStreams(123, 4)
    cfg = SimConfig()
    for _ in range(50):
        assert a.interarrival(0.5) == b.interarrival(0.5)
        assert a.trip_time(cfg) == b.trip_time(cfg)
        assert a.pickup_uniform(2, 8) == b.pickup_uniform(2, 8)
        assert a.patience(5.0) == b.patience(5.0)
        assert a.location() == b.location()
        assert a.choice(7) == b.choice(7)


def test_different_replication_gives_different_sequence():
    a, b = InputStreams(123, 0), InputStreams(123, 1)
    assert [a.interarrival(1.0) for _ in range(5)] != [b.interarrival(1.0) for _ in range(5)]


def test_different_seed_gives_different_sequence():
    a, b = InputStreams(1, 0), InputStreams(2, 0)
    assert [a.location() for _ in range(5)] != [b.location() for _ in range(5)]


def test_streams_are_independent_of_each_other():
    """Drawing from one stream must not shift another (needed for CRN, D-12)."""
    cfg = SimConfig()
    a, b = InputStreams(9, 3), InputStreams(9, 3)
    for _ in range(100):
        a.interarrival(0.5)          # burn the interarrival stream of `a` only
    assert [a.trip_time(cfg) for _ in range(10)] == [b.trip_time(cfg) for _ in range(10)]
    assert [a.location() for _ in range(10)] == [b.location() for _ in range(10)]


def test_lognormal_trip_moments_within_tolerance():
    s = InputStreams(1, 0)
    cfg = SimConfig()
    x = np.array([s.trip_time(cfg) for _ in range(100_000)])
    assert x.mean() == pytest.approx(10.0, rel=0.01)
    assert x.std(ddof=1) == pytest.approx(4.0, rel=0.02)


def test_exponential_trip_mean_within_tolerance():
    s = InputStreams(2, 0)
    cfg = SimConfig(trip_dist="exponential", trip_mean_min=5.0)
    x = np.array([s.trip_time(cfg) for _ in range(100_000)])
    assert x.mean() == pytest.approx(5.0, rel=0.01)


def test_unknown_trip_distribution_is_rejected():
    with pytest.raises(ValueError):
        InputStreams(1, 0).trip_time(SimConfig(trip_dist="weibull"))


def test_interarrival_exponential_mean_is_scale_not_rate():
    s = InputStreams(3, 0)
    x = np.array([s.interarrival(0.5) for _ in range(100_000)])
    assert x.mean() == pytest.approx(0.5, rel=0.01)


def test_patience_exponential_mean_and_infinite_case():
    s = InputStreams(4, 0)
    x = np.array([s.patience(5.0) for _ in range(100_000)])
    assert x.mean() == pytest.approx(5.0, rel=0.01)
    assert s.patience(float("inf")) == float("inf")


def test_pickup_uniform_stays_in_range_with_mean_in_middle():
    s = InputStreams(5, 0)
    x = np.array([s.pickup_uniform(2.0, 8.0) for _ in range(50_000)])
    assert x.min() >= 2.0 and x.max() <= 8.0
    assert x.mean() == pytest.approx(5.0, rel=0.01)


def test_location_is_in_unit_square_and_uniform():
    s = InputStreams(6, 0)
    pts = np.array([s.location() for _ in range(50_000)])
    assert pts.min() >= 0.0 and pts.max() < 1.0
    assert pts.mean(axis=0) == pytest.approx([0.5, 0.5], abs=0.01)


def test_choice_covers_all_indices():
    s = InputStreams(7, 0)
    seen = {s.choice(4) for _ in range(500)}
    assert seen == {0, 1, 2, 3}
    assert all(isinstance(s.choice(4), int) for _ in range(10))


def test_initial_position_is_per_driver_reproducible_and_in_unit_square():
    a, b = InputStreams(8, 2), InputStreams(8, 2)
    assert [a.initial_position(k) for k in range(30)] == [b.initial_position(k) for k in range(30)]
    pts = [a.initial_position(k) for k in range(30)]
    assert len(set(pts)) == 30
    assert all(0.0 <= x < 1.0 and 0.0 <= y < 1.0 for x, y in pts)
    assert InputStreams(8, 3).initial_position(0) != a.initial_position(0)


def test_initial_position_does_not_touch_the_six_streams():
    """Fleet size must not shift rider locations (CRN across fleet sizes, V6)."""
    a, b = InputStreams(8, 2), InputStreams(8, 2)
    for k in range(500):
        a.initial_position(k)
    assert [a.location() for _ in range(10)] == [b.location() for _ in range(10)]
