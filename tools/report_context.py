"""Numbers for the notebook text and the sanity review, read from results/.

``load_context(results_dir)`` returns a nested dict; ``render(text, ctx)`` fills
``{{path.to.value:format}}`` placeholders. A missing key raises ``KeyError`` so a typo can never
become an invented number. Used by tools/build_notebook.py and tools/write_sanity_review.py.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
from scipy import stats as sps

PLACEHOLDER = re.compile(r"\{\{\s*([\w.]+)\s*(?::([^}]*))?\}\}")
MEASURES = ["avg_queue_delay", "avg_time_in_queue_all", "avg_rider_wait", "abandonment_rate",
            "utilization_busy", "utilization_trip", "avg_Q"]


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
    ctx: dict = {"S": json.loads((d / "summary.json").read_text()),
                 "V": json.loads((d / "verification.json").read_text())}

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
    lines = pytest_file.read_text().strip().splitlines() if pytest_file.exists() else []
    ctx["pytest"] = {"summary": lines[-1] if lines else "pytest output not recorded"}
    ctx["D"] = derived(ctx)
    return ctx


def derived(ctx: dict) -> dict:
    """Relative differences and other numbers that the prose quotes (all computed, none typed)."""
    dp, sw = ctx["dp"], ctx["sw"]
    out: dict = {}

    def rel(a: float, b: float) -> float:
        """Relative reduction (a - b) / a in percent."""
        return 100.0 * (a - b) / a

    # nearest (dp3, dp7 are nearest at demand 1.2; dp2, dp6 at 0.8) versus random (dp1, dp5 / dp0, dp4)
    for name, rnd, near in (("20_1_2", "1", "3"), ("20_0_8", "0", "2"), ("30_1_2", "5", "7"), ("30_0_8", "4", "6")):
        for m in ("avg_queue_delay", "avg_rider_wait", "abandonment_rate"):
            out[f"{m}_policy_gain_{name}"] = rel(dp[rnd][m]["mean"], dp[near][m]["mean"])
    for n in ("30", "35"):
        for m in ("avg_queue_delay", "abandonment_rate", "utilization_busy"):
            out[f"{m}_policy_gain_sweep_{n}"] = rel(sw["random"][n][m]["mean"], sw["nearest"][n][m]["mean"])
    pilot = ctx["S"]["pilot"]
    out["beta_raw"] = 0.10 * pilot["pilot_mean"]
    out["beta_pct_of_final_mean"] = 100.0 * pilot["beta_min"] / pilot["adjusted_ci"]["avg_queue_delay"]["mean"]
    out["sd_ratio_worst_to_base"] = pilot["worst_pilot_sd"] / pilot["base_pilot_sd"]
    out["pilot_hw_over_beta"] = pilot["pilot_half_width"] / pilot["beta_min"]

    v8 = ctx["V"]["V8"]
    vals = pd.Series(v8["per_replication"])
    half = float(sps.t.ppf(0.975, len(vals) - 1) * vals.std(ddof=1) / len(vals) ** 0.5)
    out["v8_low"], out["v8_high"] = float(vals.mean()) - half, float(vals.mean()) + half
    out["v8_inside"] = "contains" if out["v8_low"] <= v8["erlang_c_wq_min"] <= out["v8_high"] else "does NOT contain"

    def pretty(term: str) -> str:
        return term.replace("__", " × ").replace("n_drivers", "drivers").replace("demand_scale", "demand")

    out["sig"], out["nonsig"] = {}, {}
    for response, terms in ctx["eff"].items():
        out["sig"][response] = ", ".join(pretty(t) for t, v in terms.items() if v["bonf_significant"]) or "none"
        out["nonsig"][response] = ", ".join(pretty(t) for t, v in terms.items() if not v["bonf_significant"]) or "none"
    return out
