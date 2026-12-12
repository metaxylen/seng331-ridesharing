"""Seams of tools/run_experiments.py that hold logic worth testing: beta rounding and the CI table.

Seam 1 (clean_beta): catches wrong rounding of the error margin; misses nothing else.
Seam 2 (ci_table): catches wrong column layout / wrong CI source; does not run the model.
Seam 3 (patience_sweep, T7.2D): catches wrong grid, files or report numbers; a fake runner replaces the model.
Seam 4 (main, T7.2D): catches a quick rerun overwriting the full saved sweep; it stops before any run.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from run_experiments import SWEEP_MEASURES, ci_table, clean_beta, main, patience_sweep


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


def _fake_sweep_runner(cfg, n, start=0):
    """Known means per point: random is worse; more patience lowers abandonment and raises delay."""
    rng = np.random.default_rng(start)
    worse = 1.5 if cfg.policy == "random" else 1.0
    rows = []
    for i in range(start, start + n):
        row = {m: 0.5 for m in SWEEP_MEASURES}
        row["abandonment_rate"] = worse * (0.055 - 0.003 * cfg.patience_mean_min) + rng.normal(0, 1e-4)
        row["avg_time_in_queue_all"] = worse * 0.04 * cfg.patience_mean_min + rng.normal(0, 1e-3)
        rows.append({**row, "replication": i, "patience_mean_min": cfg.patience_mean_min, "policy": cfg.policy,
                     "n_drivers": cfg.n_drivers})
    return pd.DataFrame(rows)


def test_patience_sweep_runs_every_point_and_writes_what_the_report_quotes(tmp_path):
    entry, history, reps = patience_sweep(0.02, 50, tmp_path, runner=_fake_sweep_runner)
    table = pd.read_csv(tmp_path / "exp_patience_sweep_summary.csv")
    assert sorted(table["patience_mean_min"].unique()) == [3, 4, 5, 6, 7, 8]
    assert set(table["policy"]) == {"random", "nearest"}
    assert entry["points"] == 12 and entry["all_met"] and reps == 12 * entry["n"]
    assert set(history["group"]) == {"patience_sweep"}
    assert (tmp_path / "sweep_patience.png").stat().st_size > 0
    # nearest: delay 0.04 * p <= 0.25 up to p = 6, abandonment below 5% everywhere
    assert entry["meets"] == {"nearest": "3, 4, 5, 6", "random": "none"}
    assert entry["by_point"]["nearest"]["3"]["abandonment_rate"] == pytest.approx(0.046, abs=1e-3)
    assert entry["abandonment_drop_pp"]["nearest"] == pytest.approx(1.5, abs=0.05)
    assert entry["delay_gap"]["8"] == pytest.approx(0.16, abs=0.01)
    assert entry["delay_gap"]["8"] > entry["delay_gap"]["3"]

def test_only_patience_sweep_refuses_quick(tmp_path, capsys):
    # a quick sweep would replace the saved full-size results while summary.json keeps quick: false
    with pytest.raises(SystemExit) as stop:
        main(["--only", "patience_sweep", "--quick", "--out", str(tmp_path)])
    assert stop.value.code == 2
    assert "--quick" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []  # nothing was run or written
