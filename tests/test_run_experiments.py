"""Seams of tools/run_experiments.py that hold logic worth testing: beta rounding and the CI table.

Seam 1 (clean_beta): catches wrong rounding of the error margin; misses nothing else.
Seam 2 (ci_table): catches wrong column layout / wrong CI source; does not run the model.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from run_experiments import ci_table, clean_beta


@pytest.mark.parametrize(
    "raw, expected",
    [(0.0185, 0.02), (0.0231, 0.02), (0.04, 0.05), (0.07, 0.05), (0.31, 0.2), (1.4, 1.0), (0.012, 0.01)],
)
def test_clean_beta_rounds_to_1_2_5_times_a_power_of_ten(raw, expected):
    assert clean_beta(raw) == pytest.approx(expected)


def test_clean_beta_rejects_non_positive_values():
    with pytest.raises(ValueError):
        clean_beta(0.0)


def test_ci_table_has_one_row_per_measure_with_t_interval():
    df = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0, 5.0], "b": [2.0] * 4 + [4.0]})
    table = ci_table(df, ["a", "b"])
    assert list(table["label"]) == ["a", "b"]
    row = table.iloc[0]
    assert row["mean"] == pytest.approx(3.0)
    assert row["half_width"] == pytest.approx(1.9632, abs=1e-3)   # hand value from PLAN T3.1
    assert row["low"] == pytest.approx(3.0 - row["half_width"])


# ---- helpers added for the review fixes ---------------------------------------------------------
# Seam: pure functions over request records (hand-built records, no simulation needed).
from types import SimpleNamespace

from run_experiments import delay_after_warmup, mean_pickup_time, pickup_time_means


def _req(t_request, t_assign=None, pickup=None):
    return SimpleNamespace(t_request=t_request, t_assign=t_assign, pickup_min=pickup)


def test_delay_after_warmup_drops_early_requests_and_unassigned_ones():
    result = SimpleNamespace(requests=[
        _req(10.0, 50.0),     # requested during warm-up (before 100): deleted
        _req(100.0, 101.0),   # delay 1 (first kept request)
        _req(150.0, 153.0),   # delay 3
        _req(200.0, None),    # never assigned before the end: left out
    ])
    assert delay_after_warmup(result, 100.0) == pytest.approx(2.0)


def test_mean_pickup_time_ignores_requests_without_pickup():
    result = SimpleNamespace(requests=[_req(0, 0, 3.0), _req(1, 1, 5.0), _req(2, None, None)])
    assert mean_pickup_time(result) == pytest.approx(4.0)


def test_pickup_time_means_gives_one_mean_per_replication_in_range():
    from ridesim.config import SimConfig

    cfg = SimConfig(pickup_mode="uniform", horizon_min=120.0)
    means = pickup_time_means(cfg, 3)
    assert len(means) == 3 and all(2.0 <= m <= 8.0 for m in means)
