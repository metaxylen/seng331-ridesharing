# %%
# Factorial design: mean ± half-width of every response at the eight design points (table).
from ridesim.analysis import factorial_effects

RESPONSES = ["avg_time_in_queue_all", "avg_queue_delay", "avg_rider_wait", "abandonment_rate",
             "utilization_trip", "avg_Q", "utilization_busy"]


def pm(mean, hw, digits=3):
    """'mean ± half-width'; a half-width that would round to zero gets one more digit (never '± 0.000')."""
    hw_digits = digits + 1 if 0 < hw < 0.5 * 10**-digits else digits
    return f"{mean:.{digits}f} ± {hw:.{hw_digits}f}"


points = pd.read_csv(RESULTS_DIR / "exp_factorial_points.csv")
table = points[["design_point", "n_drivers", "policy", "demand_scale", "n"]].copy()
for r in RESPONSES:
    table[r] = [pm(m, h) for m, h in zip(points[f"{r}_mean"], points[f"{r}_hw"], strict=True)]
print("Mean ± half-width of the 95% interval over the replications (same replication numbers at every point: CRN)")
readable(table).rename(columns=LABELS).set_index("Design point")

# %%
# How many replications each design point needed (sequential procedure, one common n for all points).
names = {str(int(r.design_point)): f"{r.n_drivers} drivers, {r.policy}, demand x{r.demand_scale}" for r in points.itertuples()}
point_table("factorial").rename(index=names)

# %%
# Effects: main effect = (mean at the high level) - (mean at the low level); interaction (Yates) = half the
# difference of the conditional effects. Computed per replication, then a t interval over the replications.
# High levels: 30 drivers, nearest policy, demand x1.2. A star marks effects that stay significant after the
# Bonferroni correction (6 terms per response).
effects = pd.read_csv(RESULTS_DIR / "exp_factorial_effects.csv")
TERM_NAMES = {"n_drivers": "Drivers (30 vs 20)", "policy": "Policy (nearest vs random)",
              "demand_scale": "Demand (x1.2 vs x0.8)", "n_drivers:policy": "Drivers x Policy",
              "n_drivers:demand_scale": "Drivers x Demand", "policy:demand_scale": "Policy x Demand"}
wide = {}
for r in RESPONSES:
    e = effects[effects.response == r].set_index("effect")
    digits = 4 if r in ("abandonment_rate", "utilization_trip", "utilization_busy") else 3   # fractions: small effects
    wide[LABELS[r]] = [pm(e.loc[t, "mean"], e.loc[t, "half_width"], digits) + (" *" if e.loc[t, "bonf_significant"] else "")
                       for t in e.index]
pd.DataFrame(wide, index=[TERM_NAMES[t] for t in e.index])
