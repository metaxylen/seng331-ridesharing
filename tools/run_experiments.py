"""Run every experiment of the project and write results/*.csv and results/summary.json.

    python tools/run_experiments.py            # full run (about a minute on a laptop)
    python tools/run_experiments.py --quick    # tiny run for smoke testing

Steps (PLAN.md section 7, Phase 3):
  a. pilot: base case, n0 = 10 replications, 95% CIs for nine measures
  b. beta (absolute, minutes) for avg_queue_delay, n*(beta) for the base case and for the
     worst design point (20 drivers, demand 1.2, random policy), adjusted CI
  c. 2^3 full factorial with common random numbers
  d. fleet-size sweep 15..40 for both policies at demand 1.0
  e. patience sensitivity (3, 5, 8 min)
  f. literal-PDF run (pickup ~ U(2, 8)) next to the geometry model
  g. one recorded base-case replication (event log) saved with pickle
  h. verification numbers V1-V8 (results/verification.json) and long-run Little's law
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()  # notebook: cwd
sys.path.insert(0, str(ROOT / "src"))

from ridesim.analysis import (
    confidence_interval,
    factorial_design,
    factorial_effects,
    required_replications,
    run_replications,
)
from ridesim.config import SimConfig
from ridesim.model import run_replication
from ridesim.stats import summarize

RESULTS = ROOT / "results"

N0 = 10                      # pilot replications (course: "initial estimate")
N_CAP = 200                  # cap on the number of replications per design point
HEADLINE = "avg_queue_delay"  # D-15
PILOT_MEASURES = [
    "avg_queue_delay", "avg_time_in_queue_all", "avg_rider_wait", "abandonment_rate",
    "utilization_busy", "utilization_trip", "avg_Q", "avg_L", "avg_time_in_system",
]
FACTORS = {"n_drivers": (20, 30), "policy": ("random", "nearest"), "demand_scale": (0.8, 1.2)}
RESPONSES = ["avg_queue_delay", "avg_rider_wait", "abandonment_rate", "utilization_trip",
             "avg_Q", "utilization_busy"]
BASE = SimConfig()
WORST = dataclasses.replace(BASE, n_drivers=20, demand_scale=1.2, policy="random")


# ----------------------------------------------------------------------------------------
# small helpers (unit-tested in tests/test_run_experiments.py)
# ----------------------------------------------------------------------------------------


def clean_beta(raw: float) -> float:
    """Round ``raw`` to the nearest 'clean' value m * 10^k with m in {1, 2, 5} (log scale)."""
    if raw <= 0:
        raise ValueError("beta must be positive")
    exp = math.floor(math.log10(raw))
    candidates = [m * 10.0 ** e for e in (exp - 1, exp, exp + 1) for m in (1, 2, 5)]
    best = min(candidates, key=lambda c: abs(math.log(c / raw)))
    return round(best, 10)


def ci_table(df: pd.DataFrame, measures: list[str], level: float = 0.95) -> pd.DataFrame:
    """One row per measure: label, mean, sd, n, half_width, low, high (Student t)."""
    rows = []
    for m in measures:
        ci = confidence_interval(df[m].to_numpy(), level)
        rows.append({"label": m, **ci})
    return pd.DataFrame(rows)


def summary_by(df: pd.DataFrame, keys: list[str], measures: list[str]) -> pd.DataFrame:
    """Group per-replication rows by ``keys`` and give mean / half-width / low / high per measure."""
    rows = []
    for key, g in df.groupby(keys):
        key = key if isinstance(key, tuple) else (key,)
        row = dict(zip(keys, key))
        row["n"] = len(g)
        for m in measures:
            ci = confidence_interval(g[m].to_numpy())
            row[f"{m}_mean"], row[f"{m}_hw"] = ci["mean"], ci["half_width"]
            row[f"{m}_low"], row[f"{m}_high"] = ci["low"], ci["high"]
        rows.append(row)
    return pd.DataFrame(rows)


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ----------------------------------------------------------------------------------------
# verification numbers (V1-V8) for notebook section 05
# ----------------------------------------------------------------------------------------


def erlang_c_wait(c: int, lam: float, mu: float) -> float:
    """Mean queue delay of M/M/c: Wq = C(c, a) / (c mu - lam), a = lam / mu."""
    a = lam / mu
    top = (a**c / math.factorial(c)) * (c / (c - a))
    bottom = sum(a**k / math.factorial(k) for k in range(c)) + top
    return (top / bottom) / (c * mu - lam)


def _mmc_replication(args) -> float:
    cfg, rep = args
    return summarize(run_replication(cfg, rep))["avg_queue_delay"]


def verification(quick: bool) -> dict:
    out: dict = {}
    # V1 conservation
    rows = [summarize(run_replication(BASE, r)) for r in range(5)]
    out["V1"] = [{"replication": r, "n_requests": s["n_requests"], "n_served": s["n_served"],
                  "n_abandoned": s["n_abandoned"], "n_in_system_end": s["n_in_system_end"],
                  "balanced": s["n_requests"] == s["n_served"] + s["n_abandoned"] + s["n_in_system_end"]}
                 for r, s in enumerate(rows)]
    # V2 reproducibility
    a, b, c = (summarize(run_replication(BASE, r)) for r in (3, 3, 4))
    out["V2"] = {"same_replication_identical": a == b, "other_replication_differs": a != c,
                 "avg_queue_delay_rep3": a["avg_queue_delay"], "avg_queue_delay_rep4": c["avg_queue_delay"]}
    # V3 no driver free while a request waits
    cfg3 = dataclasses.replace(BASE, n_drivers=5, demand_scale=1.6, horizon_min=240.0, seed=7)
    res = run_replication(cfg3, 0)
    q, bb = {}, {}
    for t, v in res.q_trace:
        q[t] = v
    for t, v in res.b_trace:
        bb[t] = v
    q_now = b_now = checked = violations = 0
    for t in sorted(set(q) | set(bb)):
        q_now, b_now = q.get(t, q_now), bb.get(t, b_now)
        if q_now > 0:
            checked += 1
            violations += b_now != cfg3.n_drivers
    out["V3"] = {"time_points_with_waiting_request": checked, "violations": violations}
    # V4 extreme patience
    inf_cfg = dataclasses.replace(BASE, n_drivers=2, demand_scale=2.0, patience_mean_min=math.inf,
                                  horizon_min=240.0, seed=7)
    s_inf = summarize(run_replication(inf_cfg, 0))
    tiny = dataclasses.replace(BASE, n_drivers=5, demand_scale=2.0, patience_mean_min=0.01)
    s_tiny = summarize(run_replication(tiny, 0))
    out["V4"] = {"inf_patience_abandoned": s_inf["n_abandoned"],
                 "inf_patience_avg_queue_delay": s_inf["avg_queue_delay"],
                 "tiny_patience_abandonment_rate": s_tiny["abandonment_rate"]}
    # V5 huge fleet
    s5 = summarize(run_replication(dataclasses.replace(BASE, n_drivers=500), 0))
    out["V5"] = {"avg_queue_delay": s5["avg_queue_delay"], "n_abandoned": s5["n_abandoned"],
                 "max_Q": s5["max_Q"], "utilization_busy": s5["utilization_busy"]}
    # V6 CRN
    base_run = run_replication(BASE, 2)
    v6 = {}
    for name, changes in {"policy=random": {"policy": "random"}, "n_drivers=20": {"n_drivers": 20},
                          "n_drivers=45,policy=random": {"n_drivers": 45, "policy": "random"}}.items():
        other = run_replication(dataclasses.replace(BASE, **changes), 2)
        same = len(base_run.requests) == len(other.requests) and all(
            (x.id, x.t_request, x.origin, x.destination, x.trip_min, x.patience_min, x.pickup_uniform_min)
            == (y.id, y.t_request, y.origin, y.destination, y.trip_min, y.patience_min, y.pickup_uniform_min)
            for x, y in zip(base_run.requests, other.requests, strict=False))
        v6[name] = {"requests_compared": len(base_run.requests), "all_identical": bool(same)}
    out["V6"] = v6
    # V7 Little's law in a long run (also used by section 8.3 of the plan)
    horizon7 = 600.0 if quick else 5000.0
    cfg7 = dataclasses.replace(BASE, horizon_min=horizon7)
    s7 = summarize(run_replication(cfg7, 0))
    lam = s7["n_requests"] / horizon7
    out["V7"] = {"horizon_min": horizon7, "lambda_per_min": lam, "avg_L": s7["avg_L"],
                 "lambda_x_time_in_system": lam * s7["avg_time_in_system"],
                 "rel_error_L": abs(s7["avg_L"] - lam * s7["avg_time_in_system"]) / s7["avg_L"],
                 "avg_Q": s7["avg_Q"], "lambda_x_time_in_queue_all": lam * s7["avg_time_in_queue_all"],
                 "rel_error_Q": abs(s7["avg_Q"] - lam * s7["avg_time_in_queue_all"]) / s7["avg_Q"]}
    # V8 M/M/c against Erlang C
    c, lam8, mean_service = 5, 0.8, 5.0
    expected = erlang_c_wait(c, lam8, 1.0 / mean_service)
    horizon8 = 2000.0 if quick else 20000.0
    cfg8 = SimConfig(n_drivers=c, mean_interarrival_min=1.0 / lam8, trip_dist="exponential",
                     trip_mean_min=mean_service, pickup_mode="zero",
                     patience_mean_min=math.inf, horizon_min=horizon8)
    delays = [_mmc_replication((cfg8, r)) for r in range(5)]
    observed = float(np.mean(delays))
    out["V8"] = {"servers": c, "lambda_per_min": lam8, "mean_service_min": mean_service,
                 "rho": lam8 * mean_service / c, "horizon_min": horizon8,
                 "erlang_c_wq_min": expected, "simulated_wq_min": observed,
                 "rel_error": abs(observed - expected) / expected, "per_replication": delays}
    return out


def input_check(n_trips: int = 100_000, n_pickups: int = 10_000) -> dict:
    """Check the input models of notebook section 03 (lognormal trips, geometric pickup times)."""
    from ridesim.distributions import InputStreams, lognormal_params
    from ridesim.geometry import distance, pickup_time

    mu, sigma = lognormal_params(BASE.trip_mean_min, BASE.trip_sd_min)
    streams = InputStreams(BASE.seed, 0)
    trips = np.array([streams.trip_time(BASE) for _ in range(n_trips)])
    pickups = np.array([pickup_time(distance(streams.location(), streams.location())) for _ in range(n_pickups)])
    mean_distance = (2 + math.sqrt(2) + 5 * math.log(1 + math.sqrt(2))) / 15   # two uniform points, unit square
    return {"mu": mu, "sigma": sigma, "n_trips": n_trips, "trip_mean_sample": float(trips.mean()),
            "trip_sd_sample": float(trips.std(ddof=1)), "n_pickups": n_pickups,
            "pickup_mean_sample": float(pickups.mean()), "pickup_min_sample": float(pickups.min()),
            "pickup_max_sample": float(pickups.max()),
            "pickup_mean_analytic": 2.0 + 6.0 * mean_distance / math.sqrt(2.0),
            "pickup_mean_literal": (BASE.pickup_min + BASE.pickup_max) / 2.0}


# ----------------------------------------------------------------------------------------
# main pipeline
# ----------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="tiny run (smoke test, not for results)")
    parser.add_argument("--out", default=str(RESULTS), help="output directory (default: results/)")
    args = parser.parse_args(argv)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    cap = 20 if args.quick else N_CAP
    t0 = time.perf_counter()
    summary: dict = {"n0": N0, "n_cap": cap, "seed": BASE.seed, "quick": args.quick}

    # a. pilot ---------------------------------------------------------------------------
    log("a. pilot (base case, n0 = 10)")
    pilot = run_replications(BASE, N0, start=0)
    pilot.to_csv(out_dir / "pilot_base.csv", index=False)
    pilot_ci = ci_table(pilot, PILOT_MEASURES)
    pilot_ci.to_csv(out_dir / "pilot_ci.csv", index=False)
    pilot_mean = float(pilot[HEADLINE].mean())

    # b. beta, n*, adjusted CI -----------------------------------------------------------
    beta = clean_beta(0.10 * pilot_mean)
    n_star_base = required_replications(pilot[HEADLINE], beta, n_max=cap)
    worst_pilot = run_replications(WORST, N0, start=0)
    worst_pilot.to_csv(out_dir / "pilot_worst.csv", index=False)
    n_star_worst = required_replications(worst_pilot[HEADLINE], beta, n_max=cap)
    n_star_worst_uncapped = required_replications(worst_pilot[HEADLINE], beta, n_max=1000)
    n_final = min(max(n_star_base, n_star_worst), cap)
    log(f"   beta = {beta} min, n*(base) = {n_star_base}, n*(worst) = {n_star_worst}, n = {n_final}")
    extra = run_replications(BASE, n_final - N0, start=N0) if n_final > N0 else pilot.iloc[0:0]
    adjusted = pd.concat([pilot, extra], ignore_index=True)
    adjusted.to_csv(out_dir / "pilot_adjusted.csv", index=False)
    adjusted_ci = ci_table(adjusted, PILOT_MEASURES)
    adjusted_ci.to_csv(out_dir / "pilot_adjusted_ci.csv", index=False)
    hw_adj = float(adjusted_ci.loc[adjusted_ci["label"] == HEADLINE, "half_width"].iloc[0])
    summary["pilot"] = {
        "headline": HEADLINE, "pilot_mean": pilot_mean,
        "pilot_ci": pilot_ci.set_index("label").to_dict("index"),
        "beta_rule": "about 10% of the pilot mean of avg_queue_delay, rounded to 1/2/5 x 10^k",
        "beta_min": beta, "n_star_base": n_star_base, "n_star_worst": n_star_worst,
        "n_star_worst_uncapped": n_star_worst_uncapped, "n_final": n_final,
        "pilot_half_width": float(pilot_ci.loc[pilot_ci["label"] == HEADLINE, "half_width"].iloc[0]),
        "adjusted_ci": adjusted_ci.set_index("label").to_dict("index"),
        "adjusted_half_width": hw_adj, "adjusted_half_width_le_beta": hw_adj <= beta,
        "worst_pilot_mean": float(worst_pilot[HEADLINE].mean()),
        "worst_pilot_sd": float(worst_pilot[HEADLINE].std(ddof=1)),
        "base_pilot_sd": float(pilot[HEADLINE].std(ddof=1)),
    }

    # c. factorial -----------------------------------------------------------------------
    log(f"c. 2^3 factorial, n = {n_final} per design point")
    fact = factorial_design(BASE, FACTORS, n_final)
    fact.to_csv(out_dir / "exp_factorial.csv", index=False)
    points = summary_by(fact, ["design_point", "n_drivers", "policy", "demand_scale"], RESPONSES)
    points.to_csv(out_dir / "exp_factorial_points.csv", index=False)
    effects = pd.concat([factorial_effects(fact, list(FACTORS), r) for r in RESPONSES], ignore_index=True)
    effects.to_csv(out_dir / "exp_factorial_effects.csv", index=False)
    worst_row = points[(points.n_drivers == 20) & (points.policy == "random") & (points.demand_scale == 1.2)]
    hw_worst = float(worst_row[f"{HEADLINE}_hw"].iloc[0])
    summary["factorial"] = {"n_per_point": n_final, "factors": {k: list(v) for k, v in FACTORS.items()},
                            "worst_point_headline_half_width": hw_worst,
                            "worst_point_half_width_le_beta": hw_worst <= beta}

    # d. fleet sweep ---------------------------------------------------------------------
    log("d. fleet sweep 15..40, both policies, demand 1.0")
    frames = []
    for n_drv in (15, 20, 25, 30, 35, 40):
        for policy in ("random", "nearest"):
            frames.append(run_replications(dataclasses.replace(BASE, n_drivers=n_drv, policy=policy),
                                           n_final, start=0))
    sweep = pd.concat(frames, ignore_index=True)
    sweep.to_csv(out_dir / "exp_sweep.csv", index=False)
    sweep_measures = ["avg_queue_delay", "avg_rider_wait", "abandonment_rate", "utilization_busy",
                      "utilization_trip", "avg_Q"]
    summary_by(sweep, ["n_drivers", "policy"], sweep_measures).to_csv(out_dir / "exp_sweep_summary.csv", index=False)
    summary["sweep"] = {"n_per_point": n_final, "drivers": [15, 20, 25, 30, 35, 40]}

    # e. patience ------------------------------------------------------------------------
    log("e. patience sensitivity (3, 5, 8 min)")
    frames = [run_replications(dataclasses.replace(BASE, patience_mean_min=p), n_final, start=0)
              for p in (3.0, 5.0, 8.0)]
    patience = pd.concat(frames, ignore_index=True)
    patience.to_csv(out_dir / "exp_patience.csv", index=False)
    summary_by(patience, ["patience_mean_min"], sweep_measures).to_csv(
        out_dir / "exp_patience_summary.csv", index=False)

    # f. literal PDF model ---------------------------------------------------------------
    log("f. literal-PDF run (pickup ~ U(2, 8))")
    literal = run_replications(dataclasses.replace(BASE, pickup_mode="uniform"), n_final, start=0)
    geom = adjusted.iloc[:n_final].copy()
    literal.to_csv(out_dir / "exp_literal.csv", index=False)
    both = pd.concat([geom.assign(pickup_mode="geometry"), literal.assign(pickup_mode="uniform")],
                     ignore_index=True)
    summary_by(both, ["pickup_mode"], sweep_measures).to_csv(out_dir / "exp_literal_summary.csv", index=False)
    # mean pickup time actually used (geometry vs U(2,8)) from one replication each
    mean_pickup = {}
    for mode in ("geometry", "uniform"):
        r = run_replication(dataclasses.replace(BASE, pickup_mode=mode), 0)
        mean_pickup[mode] = float(np.mean([x.pickup_min for x in r.requests if x.pickup_min is not None]))
    summary["literal"] = {"mean_pickup_min_replication0": mean_pickup}
    summary["input_model"] = input_check()

    # g. recorded replication ------------------------------------------------------------
    log("g. recorded base replication (event log)")
    rec = run_replication(dataclasses.replace(BASE, record_events=True), 0)
    with open(out_dir / "base_replication.pkl", "wb") as fh:
        pickle.dump(rec, fh)
    summary["recorded_replication"] = {"replication": 0, "n_events": len(rec.events),
                                       "summary": summarize(rec)}

    # h. verification --------------------------------------------------------------------
    log("h. verification numbers V1-V8")
    ver = verification(args.quick)
    (out_dir / "verification.json").write_text(json.dumps(ver, indent=2))
    summary["verification_file"] = "verification.json"

    summary["runtime_seconds"] = time.perf_counter() - t0
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=float))
    log(f"done in {summary['runtime_seconds']:.1f} s")


if __name__ == "__main__":
    main()
