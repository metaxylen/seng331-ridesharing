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


# ------------------------------------------- the same against the real core (skipped until merged)


def test_run_replications_real_core_columns():
    pytest.importorskip("ridesim.model")
    pytest.importorskip("ridesim.stats")
    config = pytest.importorskip("ridesim.config")
    cfg = config.SimConfig(horizon_min=60.0)
    df = analysis.run_replications(cfg, n=3)
    assert len(df) == 3
    for col in ["replication", "n_requests", "avg_queue_delay", "abandonment_rate",
                "utilization_busy", "n_drivers", "policy", "demand_scale",
                "mean_interarrival_min", "patience_mean_min", "pickup_mode"]:
        assert col in df.columns


def test_factorial_design_real_core_is_crn():
    pytest.importorskip("ridesim.model")
    pytest.importorskip("ridesim.stats")
    config = pytest.importorskip("ridesim.config")
    base = config.SimConfig(horizon_min=60.0)
    df = analysis.factorial_design(base, {"n_drivers": (20, 30), "policy": ("random", "nearest")}, n=2)
    assert len(df) == 8
    # CRN: arrivals do not depend on the design point, so n_requests is identical across them
    assert df.groupby("replication")["n_requests"].nunique().max() == 1
