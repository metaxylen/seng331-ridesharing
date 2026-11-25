"""Tests for ridesim.analysis (T3.1, T3.2, T3.3)."""

import numpy as np
import pandas as pd
import pytest

from ridesim import analysis


def test_confidence_interval_matches_hand_computed_case():
    ci = analysis.confidence_interval([1, 2, 3, 4, 5], level=0.95)
    assert ci["mean"] == pytest.approx(3.0)
    assert ci["sd"] == pytest.approx(1.5811, abs=1e-4)
    assert ci["n"] == 5
    # t_{4, 0.975} = 2.7764; half-width = 2.7764 * 1.5811 / sqrt(5) = 1.9632
    assert ci["half_width"] == pytest.approx(1.9632, abs=1e-4)
    assert ci["low"] == pytest.approx(3.0 - 1.9632, abs=1e-4)
    assert ci["high"] == pytest.approx(3.0 + 1.9632, abs=1e-4)


def test_confidence_interval_accepts_numpy_and_series():
    a = analysis.confidence_interval(np.array([1.0, 2.0, 3.0, 4.0, 5.0]))
    b = analysis.confidence_interval(pd.Series([1.0, 2.0, 3.0, 4.0, 5.0]))
    assert a["half_width"] == pytest.approx(b["half_width"])


def test_confidence_interval_needs_two_observations():
    with pytest.raises(ValueError):
        analysis.confidence_interval([1.0])


def test_required_replications_hand_computed():
    # S^2 = 2.5, beta = 1.0. i = 12: t_{11} * sqrt(2.5/12) = 2.201 * 0.4564 = 1.0046 > 1
    # i = 13: t_{12} * sqrt(2.5/13) = 2.179 * 0.4385 = 0.9556 <= 1  -> n* = 13
    assert analysis.required_replications([1, 2, 3, 4, 5], beta=1.0) == 13


def test_required_replications_never_below_pilot_size():
    # Huge beta is satisfied immediately, but the answer is at least n0.
    assert analysis.required_replications([1, 2, 3, 4, 5], beta=100.0) == 5


def test_required_replications_respects_n_max():
    assert analysis.required_replications([1, 2, 3, 4, 5], beta=1e-6, n_max=50) == 50
