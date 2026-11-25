"""Tests for ridesim.geometry (seam: distance, pickup_time, select_driver)."""

import math

import pytest

from ridesim.distributions import InputStreams
from ridesim.geometry import distance, pickup_time, select_driver


def test_distance_is_euclidean():
    assert distance((0, 0), (3, 4)) == pytest.approx(5.0)
    assert distance((0.2, 0.2), (0.2, 0.2)) == 0.0


def test_pickup_time_endpoints_and_midpoint():
    assert pickup_time(0.0) == pytest.approx(2.0)
    assert pickup_time(math.sqrt(2)) == pytest.approx(8.0)
    assert pickup_time(math.sqrt(2) / 2) == pytest.approx(5.0)


def test_pickup_time_custom_range():
    assert pickup_time(math.sqrt(2), lo=1.0, hi=3.0) == pytest.approx(3.0)


def test_nearest_picks_closest_driver():
    free = [(0, (0.9, 0.9)), (1, (0.4, 0.5)), (2, (0.0, 0.0))]
    rider = (0.5, 0.5)
    assert select_driver(free, rider, "nearest", InputStreams(1, 0)) == 1


def test_nearest_returns_index_into_list_not_driver_id():
    free = [(7, (0.9, 0.9)), (3, (0.5, 0.5))]
    assert select_driver(free, (0.5, 0.5), "nearest", InputStreams(1, 0)) == 1


def test_nearest_tie_goes_to_lowest_driver_id():
    # drivers 5 and 2 are both exactly 0.1 away; list order puts 5 first
    free = [(5, (0.4, 0.5)), (9, (0.9, 0.9)), (2, (0.6, 0.5))]
    idx = select_driver(free, (0.5, 0.5), "nearest", InputStreams(1, 0))
    assert free[idx][0] == 2


def test_random_policy_reaches_every_index_and_is_reproducible():
    free = [(i, (0.1 * i, 0.0)) for i in range(4)]
    s = InputStreams(11, 0)
    picks = [select_driver(free, (0.5, 0.5), "random", s) for _ in range(400)]
    assert set(picks) == {0, 1, 2, 3}
    s2 = InputStreams(11, 0)
    assert picks == [select_driver(free, (0.5, 0.5), "random", s2) for _ in range(400)]


def test_nearest_policy_does_not_consume_random_stream():
    """CRN: the choice stream must only move under the random policy."""
    free = [(0, (0.1, 0.1)), (1, (0.8, 0.8))]
    a, b = InputStreams(5, 0), InputStreams(5, 0)
    select_driver(free, (0.2, 0.2), "nearest", a)
    assert a.choice(1000) == b.choice(1000)


def test_unknown_policy_and_empty_list_are_rejected():
    s = InputStreams(1, 0)
    with pytest.raises(ValueError):
        select_driver([(0, (0, 0))], (0, 0), "closest", s)
    with pytest.raises(ValueError):
        select_driver([], (0, 0), "nearest", s)
