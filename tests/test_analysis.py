"""Tests for ridesim.analysis (T3.1, T3.2, T3.3)."""

import numpy as np
import pandas as pd
import pytest

from ridesim import analysis
from ridesim.config import SimConfig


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


# ---------------------------------------------------------------- factorial_effects


def _fabricated(k_factors=("x1", "x2", "x3"), n_rep=6, response=lambda r, c: 5 * c["x1"]):
    """Full 2^k design with +/-1 levels, n_rep replications, response from `response`."""
    import itertools

    rows = []
    for r in range(n_rep):
        for dp, combo in enumerate(itertools.product([-1, 1], repeat=len(k_factors))):
            coded = dict(zip(k_factors, combo))
            row = {"replication": r, "design_point": dp, **coded}
            row["y"] = response(r, coded)
            rows.append(row)
    return pd.DataFrame(rows)


def test_factorial_effects_pure_main_effect():
    df = _fabricated()  # y = 5 * x1  ->  effect of x1 = 10, everything else 0
    eff = analysis.factorial_effects(df, ["x1", "x2", "x3"], "y").set_index("effect")
    # 3 main effects + 3 two-factor interactions
    assert list(eff.index) == ["x1", "x2", "x3", "x1:x2", "x1:x3", "x2:x3"]
    assert eff.loc["x1", "mean"] == pytest.approx(10.0)
    for other in ["x2", "x3", "x1:x2", "x1:x3", "x2:x3"]:
        assert eff.loc[other, "mean"] == pytest.approx(0.0, abs=1e-12)
    assert bool(eff.loc["x1", "significant"])
    assert not eff.drop("x1")["significant"].any()


def test_factorial_effects_output_columns():
    df = _fabricated()
    eff = analysis.factorial_effects(df, ["x1", "x2", "x3"], "y")
    for col in [
        "effect", "mean", "half_width", "low", "high", "significant",
        "bonf_low", "bonf_high", "bonf_significant",
    ]:
        assert col in eff.columns


def test_factorial_effects_with_noise_and_bonferroni():
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 1.0, size=(8, 8))  # [replication, design point]

    def resp(r, c):
        dp = (c["x1"] > 0) * 4 + (c["x2"] > 0) * 2 + (c["x3"] > 0)
        return 5 * c["x1"] + noise[r, dp]

    df = _fabricated(n_rep=8, response=resp)
    eff = analysis.factorial_effects(df, ["x1", "x2", "x3"], "y").set_index("effect")
    # Bonferroni intervals (level 1 - 0.05/6) are strictly wider than the plain ones.
    assert (eff["bonf_high"] - eff["bonf_low"] > eff["high"] - eff["low"]).all()
    # The big effect survives the correction; the pure-noise ones do not.
    assert bool(eff.loc["x1", "bonf_significant"])
    assert not bool(eff.loc["x2:x3", "bonf_significant"])


def test_factorial_effects_two_factors_has_three_effects():
    df = _fabricated(k_factors=("a", "b"), response=lambda r, c: 2 * c["a"] * c["b"] + r)
    eff = analysis.factorial_effects(df, ["a", "b"], "y").set_index("effect")
    assert list(eff.index) == ["a", "b", "a:b"]
    assert eff.loc["a:b", "mean"] == pytest.approx(4.0)
    assert eff.loc["a", "mean"] == pytest.approx(0.0, abs=1e-12)


def test_factorial_effects_maps_raw_levels_to_signs():
    # raw levels: drivers 20/30 (numeric), policy "random"/"nearest" (strings)
    import itertools

    rows = []
    for r in range(4):
        for dp, (d, p) in enumerate(itertools.product([20, 30], ["random", "nearest"])):
            rows.append({"replication": r, "n_drivers": d, "policy": p,
                         "y": 1.0 * (d == 30) + 3.0 * (p == "nearest") + 0.1 * r})
    df = pd.DataFrame(rows)
    df.attrs["factor_levels"] = {"n_drivers": (20, 30), "policy": ("random", "nearest")}
    eff = analysis.factorial_effects(df, ["n_drivers", "policy"], "y").set_index("effect")
    assert eff.loc["n_drivers", "mean"] == pytest.approx(1.0)
    assert eff.loc["policy", "mean"] == pytest.approx(3.0)


# ------------------------------------------- run_replications / factorial_design (plumbing)


@pytest.fixture
def fake_core(monkeypatch):
    """Inject a tiny fake model/stats so the plumbing is tested without the real core."""
    import dataclasses
    import sys
    import types

    @dataclasses.dataclass(frozen=True)
    class FakeCfg:
        n_drivers: int = 30
        policy: str = "nearest"
        demand_scale: float = 1.0
        mean_interarrival_min: float = 0.5
        patience_mean_min: float = 5.0
        pickup_mode: str = "geometry"

    def run_replication(cfg, replication):
        return types.SimpleNamespace(cfg=cfg, replication=replication)

    def summarize(result):
        # deterministic function of (config, replication id): lets us check CRN ids
        r = result.replication
        return {"n_requests": 100 + r, "avg_queue_delay": result.cfg.n_drivers * 0.01 + r}

    model = types.ModuleType("ridesim.model")
    model.run_replication = run_replication
    stats = types.ModuleType("ridesim.stats")
    stats.summarize = summarize
    monkeypatch.setitem(sys.modules, "ridesim.model", model)
    monkeypatch.setitem(sys.modules, "ridesim.stats", stats)
    return FakeCfg


def test_run_replications_one_row_per_replication(fake_core):
    df = analysis.run_replications(fake_core(), n=4, start=10)
    assert list(df["replication"]) == [10, 11, 12, 13]
    assert list(df["n_requests"]) == [110, 111, 112, 113]
    for col in ["n_drivers", "policy", "demand_scale", "mean_interarrival_min",
                "patience_mean_min", "pickup_mode"]:
        assert col in df.columns
    assert (df["policy"] == "nearest").all()


def test_factorial_design_all_combinations_with_same_replication_ids(fake_core):
    factors = {"n_drivers": (20, 30), "policy": ("random", "nearest"), "demand_scale": (0.8, 1.2)}
    df = analysis.factorial_design(fake_core(), factors, n=3)
    assert len(df) == 8 * 3
    assert sorted(df["design_point"].unique()) == list(range(8))
    combos = df.drop_duplicates("design_point")[list(factors)].apply(tuple, axis=1)
    assert len(set(combos)) == 8
    # CRN: every design point uses replication ids 0, 1, 2
    for _, g in df.groupby("design_point"):
        assert list(g["replication"]) == [0, 1, 2]
    # the config actually changed with the factor
    d20 = df[df["n_drivers"] == 20]["avg_queue_delay"].iloc[0]
    d30 = df[df["n_drivers"] == 30]["avg_queue_delay"].iloc[0]
    assert d20 == pytest.approx(0.2) and d30 == pytest.approx(0.3)
    # the (low, high) pairs travel with the frame for factorial_effects
    assert df.attrs["factor_levels"]["policy"] == ("random", "nearest")


def test_factorial_design_feeds_factorial_effects(fake_core):
    factors = {"n_drivers": (20, 30), "demand_scale": (0.8, 1.2)}
    df = analysis.factorial_design(fake_core(), factors, n=4)
    eff = analysis.factorial_effects(df, list(factors), "avg_queue_delay").set_index("effect")
    # fake response = 0.01 * n_drivers + replication  ->  effect of n_drivers = +0.10
    assert eff.loc["n_drivers", "mean"] == pytest.approx(0.10)
    assert eff.loc["demand_scale", "mean"] == pytest.approx(0.0, abs=1e-12)


# ------------------------------------------- the same against the real core


def test_run_replications_real_core_columns():
    cfg = SimConfig(horizon_min=60.0)
    df = analysis.run_replications(cfg, n=3)
    assert len(df) == 3
    for col in ["replication", "n_requests", "avg_queue_delay", "abandonment_rate",
                "utilization_busy", "n_drivers", "policy", "demand_scale",
                "mean_interarrival_min", "patience_mean_min", "pickup_mode"]:
        assert col in df.columns


def test_factorial_design_real_core_is_crn():
    base = SimConfig(horizon_min=60.0)
    df = analysis.factorial_design(base, {"n_drivers": (20, 30), "policy": ("random", "nearest")}, n=2)
    assert len(df) == 8
    # CRN: arrivals do not depend on the design point, so n_requests is identical across them
    assert df.groupby("replication")["n_requests"].nunique().max() == 1


# ------------------------------------------------------------ sequential_replications
# Seam: the stopping procedure only. A fake runner (known noise per replication id) stands in for the
# model, so the tests pin down WHEN the procedure stops and WHICH replications it uses.


def _fake_runner(sd_by_point):
    calls = []

    def runner(cfg, n, start=0):
        calls.append((cfg, n, start))
        rows = []
        for rep in range(start, start + n):
            noise = np.random.default_rng(rep).normal()
            rows.append({"replication": rep, "y": 1.0 + sd_by_point[cfg] * noise})
        return pd.DataFrame(rows)

    runner.calls = calls
    return runner


def test_sequential_stops_when_every_point_meets_beta():
    runner = _fake_runner({"quiet": 0.1, "noisy": 1.0})
    out = analysis.sequential_replications({"quiet": "quiet", "noisy": "noisy"}, "y", beta=0.25,
                                           n0=10, runner=runner)
    for name, frame in out["frames"].items():
        assert analysis.confidence_interval(frame["y"])["half_width"] <= 0.25, name
    assert out["met"] == {"quiet": True, "noisy": True}
    # common n: both points hold the same replication ids 0..n-1
    assert len(out["frames"]["quiet"]) == len(out["frames"]["noisy"]) == out["n"]
    assert list(out["frames"]["noisy"]["replication"]) == list(range(out["n"]))
    # the noisy point needs more than the pilot, otherwise the test says nothing
    assert out["n"] > 10


def test_sequential_n_is_not_larger_than_needed_by_the_pilot_estimate_plus_reestimation():
    runner = _fake_runner({"p": 1.0})
    out = analysis.sequential_replications({"p": "p"}, "y", beta=0.5, n0=10, runner=runner)
    hist = out["history"]
    first = hist.iloc[0]
    assert first["n"] == 10
    # the second iteration uses exactly the pilot's n* (or one more if that already failed)
    assert hist.iloc[1]["n"] >= first["n_star"]
    # the last iteration is the only one that meets beta
    assert hist.iloc[-1]["half_width"] <= 0.5
    assert (hist.iloc[:-1]["half_width"] > 0.5).all()


def test_sequential_never_runs_a_replication_twice():
    runner = _fake_runner({"p": 1.0})
    analysis.sequential_replications({"p": "p"}, "y", beta=0.3, n0=10, runner=runner)
    covered = []
    for _, n, start in runner.calls:
        covered += list(range(start, start + n))
    assert covered == list(range(len(covered)))


def test_sequential_respects_the_cap_and_reports_unmet_points():
    runner = _fake_runner({"p": 5.0})
    out = analysis.sequential_replications({"p": "p"}, "y", beta=1e-4, n0=10, n_cap=40, runner=runner)
    assert out["n"] == 40
    assert out["met"] == {"p": False}


def test_sequential_pilot_already_good_enough_runs_no_more():
    runner = _fake_runner({"p": 0.01})
    out = analysis.sequential_replications({"p": "p"}, "y", beta=1.0, n0=10, runner=runner)
    assert out["n"] == 10 and len(out["history"]) == 1


def test_effects_follow_the_yates_convention():
    # 2^2 design, one replication repeated with tiny jitter. Worked example (not recomputed by the code):
    # y(A+,B+)=10, y(A+,B-)=4, y(A-,B+)=6, y(A-,B-)=1.
    # main effect of A  = mean at A+ - mean at A- = (10+4)/2 - (6+1)/2 = 3.5
    # conditional effects of A: at B+ -> 10-6 = 4, at B- -> 4-1 = 3; interaction = (4-3)/2 = 0.5
    table = {(1, 1): 10.0, (1, -1): 4.0, (-1, 1): 6.0, (-1, -1): 1.0}
    rows = []
    for r in range(4):
        for (a, b), y in table.items():
            rows.append({"replication": r, "A": a, "B": b, "y": y + 0.01 * r})
    out = analysis.factorial_effects(pd.DataFrame(rows), ["A", "B"], "y").set_index("effect")
    assert out.loc["A", "mean"] == pytest.approx(3.5 + 0.0, abs=1e-6)
    assert out.loc["A:B", "mean"] == pytest.approx(0.5, abs=1e-6)


# ------------------------------------------------------------------ Welch steady-state check
def test_binned_averages_are_time_weighted_per_bin():
    # step function: 0 on [0,2), 3 on [2,5), 1 on [5,10); bins of width 5 -> (0*2+3*3)/5 and 1
    out = analysis.binned_averages([(0, 0), (2, 3), (5, 1)], t_end=10.0, width=5.0)
    assert list(out) == pytest.approx([1.8, 1.0])


def test_welch_moving_average_shrinks_the_window_at_the_start():
    curves = np.array([[1.0, 2.0, 3.0, 4.0, 5.0], [3.0, 2.0, 3.0, 4.0, 5.0]])   # mean: 2,2,3,4,5
    out = analysis.welch_moving_average(curves, w=1)
    # 5 bins, w = 1 -> 4 outputs: i=0 uses [2]; i=1 uses [2,2,3]; i=2 uses [2,3,4]; i=3 uses [3,4,5]
    assert out[0] == pytest.approx(2.0)
    assert out[1] == pytest.approx(7 / 3)
    assert out[2] == pytest.approx(3.0)
    assert out[3] == pytest.approx(4.0)


def test_startup_check_finds_when_l_reaches_its_plateau():
    from types import SimpleNamespace

    # L(t) climbs 0, 2, 4, 6, 8 in 10-minute steps and then stays at 10; Q(t) is 1 throughout; B(t) is 5.
    steps = [(10.0 * k, min(2 * k, 10)) for k in range(8)]
    run = SimpleNamespace(cfg=SimpleNamespace(n_drivers=10), q_trace=[(0.0, 1)], l_trace=steps, b_trace=[(0.0, 5)])
    out = analysis.startup_check([run, run], t_end=80.0, bin_min=10.0, window=1, frac=0.95, skip_min=50.0)
    assert out["long_run"]["avg_L"]["mean"] == pytest.approx(10.0)
    assert out["long_run"]["avg_Q"]["mean"] == pytest.approx(1.0)
    assert out["long_run"]["utilization_busy"]["mean"] == pytest.approx(0.5)
    # smoothed L(t) with window 1: 0, 2, 4, 6, 8, 9.33, 10; it first stays at or above 9.5 in the bin of minutes 60-70
    assert out["l_within_min"] == pytest.approx(65.0)
