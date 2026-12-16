"""Numbers for the notebook text and the sanity review, read from results/.

``load_context(results_dir)`` returns a nested dict; ``render(text, ctx)`` fills
``{{path.to.value:format}}`` placeholders. A missing key raises ``KeyError`` so a typo can never
become an invented number. Used by tools/build_notebook.py and tools/write_sanity_review.py.
"""

from __future__ import annotations

import json
import math
import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

PLACEHOLDER = re.compile(r"\{\{\s*([\w.]+)\s*(?::([^}]*))?\}\}")
MEASURES = ["avg_time_in_queue_all", "avg_queue_delay", "avg_rider_wait", "abandonment_rate",
            "utilization_busy", "utilization_trip", "avg_Q"]
DELAY_LIMIT_MIN = 0.25   # our target for d(n) (section 8.4); same value as SERVICE_TARGET in run_experiments.py
ABANDON_LIMIT = 0.05     # our target for the abandonment rate (section 8.4); same as SERVICE_TARGET
FRACTION_RESPONSES = ("abandonment_rate", "utilization_busy", "utilization_trip")


def _lookup(ctx, path: str):
    value = ctx
    for token in path.split("."):
        if isinstance(value, list):
            value = value[int(token)]
        else:
            value = value[token]
    return value


def render(text: str, ctx: dict) -> str:
    """Replace every ``{{a.b.c}}`` or ``{{a.b.c:.3f}}`` with the formatted value from ``ctx``."""

    def sub(match: re.Match) -> str:
        value = _lookup(ctx, match.group(1))
        spec = match.group(2)
        return format(value, spec) if spec else str(value)

    return PLACEHOLDER.sub(sub, text)


def input_cell_numbers() -> dict:
    """The numbers printed by the cells of notebook/cells/03_input.py (same seeds, same code).

    The prose of section 3 quotes these, so the text always equals what the cells print.
    """
    mean_trip, sd_trip = 10.0, 4.0
    sigma = math.sqrt(math.log(1 + (sd_trip / mean_trip) ** 2))
    mu = math.log(mean_trip) - sigma**2 / 2
    trips = np.random.default_rng(1).lognormal(mean=mu, sigma=sigma, size=100_000)
    rng = np.random.default_rng(2)
    a, b = rng.random((10_000, 2)), rng.random((10_000, 2))
    d = np.hypot(*(a - b).T)
    pickup = 2 + 6 * d / math.sqrt(2)
    mean_distance = (2 + math.sqrt(2) + 5 * math.log(1 + math.sqrt(2))) / 15
    return {"sigma": sigma, "mu": mu, "n_trips": 100_000, "trip_mean": float(trips.mean()),
            "trip_sd": float(trips.std(ddof=1)), "n_pickups": 10_000, "pickup_mean": float(pickup.mean()),
            "pickup_min": float(pickup.min()), "pickup_max": float(pickup.max()),
            "pickup_analytic": 2 + 6 * mean_distance / math.sqrt(2)}


def _key(value) -> str:
    """Stable dict key for a factor level: 3.0 -> '3', 30 -> '30', 1.2 -> '1.2'."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _row_to_stats(row: pd.Series, measures: list[str]) -> dict:
    return {m: {"mean": float(row[f"{m}_mean"]), "hw": float(row[f"{m}_hw"]),
                "low": float(row[f"{m}_low"]), "high": float(row[f"{m}_high"])} for m in measures}


def load_context(results_dir: Path | str) -> dict:
    d = Path(results_dir)
    ctx: dict = {"S": json.loads((d / "summary.json").read_text(encoding="utf-8")),
                 "V": json.loads((d / "verification.json").read_text(encoding="utf-8"))}

    pts = pd.read_csv(d / "exp_factorial_points.csv")
    measures = [m for m in MEASURES if f"{m}_mean" in pts.columns]
    ctx["dp"] = {str(int(r.design_point)): {**_row_to_stats(r, measures), "n_drivers": int(r.n_drivers),
                                            "policy": r.policy, "demand_scale": float(r.demand_scale)}
                 for _, r in pts.iterrows()}

    eff = pd.read_csv(d / "exp_factorial_effects.csv")
    ctx["eff"] = {}
    for _, r in eff.iterrows():
        ctx["eff"].setdefault(r.response, {})[r.effect.replace(":", "__")] = {
            "mean": float(r["mean"]), "hw": float(r.half_width), "low": float(r.low),
            "high": float(r.high), "significant": bool(r.significant),
            "bonf_significant": bool(r.bonf_significant)}

    sw = pd.read_csv(d / "exp_sweep_summary.csv")
    ctx["sw"] = {}
    for _, r in sw.iterrows():
        ctx["sw"].setdefault(r.policy, {})[_key(r.n_drivers)] = _row_to_stats(r, [m for m in MEASURES if f"{m}_mean" in sw.columns])

    pat = pd.read_csv(d / "exp_patience_summary.csv")
    ctx["pat"] = {_key(r.patience_mean_min): _row_to_stats(r, [m for m in MEASURES if f"{m}_mean" in pat.columns])
                  for _, r in pat.iterrows()}

    lit = pd.read_csv(d / "exp_literal_summary.csv")
    ctx["lit"] = {r.pickup_mode: _row_to_stats(r, [m for m in MEASURES if f"{m}_mean" in lit.columns])
                  for _, r in lit.iterrows()}

    pytest_file = d / "pytest_output.txt"
    lines = pytest_file.read_text(encoding="utf-8").strip().splitlines() if pytest_file.exists() else []
    # the count only: the run time changes on every rerun and would make the text look inconsistent
    ctx["pytest"] = {"summary": re.sub(r"\s+in\s+[\d.]+s.*$", "", lines[-1]) if lines else "pytest output not recorded"}
    ctx["cell"] = input_cell_numbers()
    ctx["Q"] = queue_server_numbers(d, ctx["S"])
    ctx["D"] = derived(ctx)
    return ctx


def queue_server_numbers(results_dir: Path, summary: dict) -> dict:
    """Idle drivers and the pickup share of a ride in the recorded base replication (decision D-10, section 6).

    Time-average B(t) = N * utilization_busy, so the time-average number of idle drivers is N - avg B. The ride
    means come from the recorded replication's finished rides (results/base_replication.pkl).
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    with open(Path(results_dir) / "base_replication.pkl", "rb") as fh:
        run = pickle.load(fh)
    n = run.cfg.n_drivers
    util = summary["recorded_replication"]["summary"]["utilization_busy"]
    rides = [r for r in run.requests if r.t_dropoff is not None]
    pickup = sum(r.pickup_min for r in rides) / len(rides)
    trip = sum(r.trip_min for r in rides) / len(rides)
    return {"n_drivers": n, "avg_B": n * util, "idle": n - n * util, "idle_share": 1.0 - util,
            "n_rides": len(rides), "pickup_mean": pickup, "trip_mean": trip, "busy_per_ride": pickup + trip,
            "pickup_share": pickup / (pickup + trip)}


def derived(ctx: dict) -> dict:
    """Relative differences and other numbers that the prose quotes (all computed, none typed)."""
    dp, sw = ctx["dp"], ctx["sw"]
    out: dict = {}

    def rel(a: float, b: float) -> float:
        """Relative reduction (a - b) / a in percent."""
        return 100.0 * (a - b) / a

    # nearest (dp3, dp7 are nearest at demand 1.2; dp2, dp6 at 0.8) versus random (dp1, dp5 / dp0, dp4)
    for name, rnd, near in (("20_1_2", "1", "3"), ("20_0_8", "0", "2"), ("30_1_2", "5", "7"), ("30_0_8", "4", "6")):
        for m in ("avg_time_in_queue_all", "avg_rider_wait", "abandonment_rate"):
            out[f"{m}_policy_gain_{name}"] = rel(dp[rnd][m]["mean"], dp[near][m]["mean"])
    for n in ("30", "35"):
        for m in ("avg_time_in_queue_all", "abandonment_rate", "utilization_busy"):
            out[f"{m}_policy_gain_sweep_{n}"] = rel(sw["random"][n][m]["mean"], sw["nearest"][n][m]["mean"])
    pilot = ctx["S"]["pilot"]
    head = pilot["adjusted_ci"]["avg_time_in_queue_all"]
    out["beta_raw"] = 0.10 * pilot["pilot_mean"]
    out["beta_pct_of_final_mean"] = 100.0 * pilot["beta_min"] / head["mean"]
    out["pilot_hw_over_beta"] = pilot["pilot_half_width"] / pilot["beta_min"]
    out["hw_at_n_star_over_beta"] = pilot["ci_at_pilot_n_star"]["half_width"] / pilot["beta_min"]
    out["pilot_sd"] = pilot["pilot_ci"]["avg_time_in_queue_all"]["sd"]
    out["final_sd"] = head["sd"]
    out["sd_ratio_final_to_pilot"] = head["sd"] / pilot["pilot_ci"]["avg_time_in_queue_all"]["sd"]
    out["n_ratio_final_to_pilot_n_star"] = pilot["n_final"] / pilot["n_star_pilot"]
    out["ms_per_replication"] = ctx["S"]["ms_per_replication"]
    out["runtime_total_s"] = ctx["S"]["runtime_seconds"]

    # differences of rates are quoted in percentage points (a fraction times 100)
    out["pp"] = {}
    for response, terms in ctx["eff"].items():
        if response in FRACTION_RESPONSES:
            out["pp"][response] = {t: 100.0 * v["mean"] for t, v in terms.items()}
            out["pp"][response + "_hw"] = {t: 100.0 * v["hw"] for t, v in terms.items()}

    # start-up bias: the 480-min time averages against the long-run level of the long replications (section 10.2)
    startup = ctx["S"]["startup"]
    adjusted = pilot["adjusted_ci"]
    out["startup_bias_pct"] = {}
    for measure in ("avg_Q", "avg_L"):
        short, long_run = adjusted[measure]["mean"], startup["long_run"][measure]["mean"]
        out["startup_bias_pct"][measure] = 100.0 * (long_run - short) / long_run
    out["startup_bias_pct"]["utilization_busy"] = 100.0 * (
        startup["long_run"]["utilization_busy"]["mean"] - adjusted["utilization_busy"]["mean"]
    ) / startup["long_run"]["utilization_busy"]["mean"]

    # patience sweep, nearest policy: is each part of the section 8.4 target distinguishable from its
    # limit? d(n) is at risk at the patient end (7, 8 min), abandonment at the impatient end (3 min).
    def vs_limit(level: str, measure: str, limit: float) -> str:
        mean = ctx["S"]["patience_sweep"]["by_point"]["nearest"][level][measure]
        half = ctx["S"]["patience_sweep"]["hw_by_point"]["nearest"][level][measure]
        return ("clearly above" if mean - half > limit
                else "clearly below" if mean + half < limit
                else "not distinguishable from")

    for level in ("7", "8"):
        out[f"patience{level}_vs_limit"] = vs_limit(level, "avg_time_in_queue_all", DELAY_LIMIT_MIN)
    out["patience3_abandon_vs_limit"] = vs_limit("3", "abandonment_rate", ABANDON_LIMIT)

    v8 = ctx["V"]["V8"]
    vals = pd.Series(v8["per_replication"])
    half = float(sps.t.ppf(0.975, len(vals) - 1) * vals.std(ddof=1) / len(vals) ** 0.5)
    out["v8_low"], out["v8_high"] = float(vals.mean()) - half, float(vals.mean()) + half
    out["v8_inside"] = "contains" if out["v8_low"] <= v8["erlang_c_wq_min"] <= out["v8_high"] else "does NOT contain"

    # sequential procedure: how far the pilot n* was from the final n at every group
    for group in ("factorial", "sweep", "patience", "literal"):
        g = ctx["S"][group]
        out[f"{group}_n_over_pilot_max"] = g["n"] / g["pilot_n_star_max"]

    def pretty(term: str) -> str:
        return term.replace("__", " × ").replace("n_drivers", "drivers").replace("demand_scale", "demand")

    out["sig"], out["nonsig"] = {}, {}
    for response, terms in ctx["eff"].items():
        out["sig"][response] = ", ".join(pretty(t) for t, v in terms.items() if v["bonf_significant"]) or "none"
        out["nonsig"][response] = ", ".join(pretty(t) for t, v in terms.items() if not v["bonf_significant"]) or "none"
    return out
