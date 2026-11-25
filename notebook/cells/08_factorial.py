# %%
from ridesim.analysis import factorial_effects

RESPONSES = ["avg_queue_delay", "avg_rider_wait", "abandonment_rate", "utilization_trip", "avg_Q", "utilization_busy"]


def pm(mean, hw, digits=3):
    return f"{mean:.{digits}f} ± {hw:.{digits}f}"


points = pd.read_csv(RESULTS_DIR / "exp_factorial_points.csv")
table = points[["design_point", "n_drivers", "policy", "demand_scale", "n"]].copy()
for r in RESPONSES:
    table[r] = [pm(m, h) for m, h in zip(points[f"{r}_mean"], points[f"{r}_hw"], strict=True)]
print("Mean ± half-width of the 95% interval over the replications (same replication numbers at every point: CRN)")
table.set_index("design_point")

# %%
# Effects: (average at the high level) - (average at the low level), per replication, then a t interval.
# High levels: 30 drivers, nearest policy, demand x1.2. A star marks effects that stay significant after
# the Bonferroni correction (six terms per response).
effects = pd.read_csv(RESULTS_DIR / "exp_factorial_effects.csv")
wide = {}
for r in RESPONSES:
    e = effects[effects.response == r].set_index("effect")
    wide[r] = [pm(e.loc[t, "mean"], e.loc[t, "half_width"]) + (" *" if e.loc[t, "bonf_significant"] else "")
               for t in e.index]
pd.DataFrame(wide, index=e.index)
