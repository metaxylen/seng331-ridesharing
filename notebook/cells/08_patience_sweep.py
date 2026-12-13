# %%
# Patience sweep (extension): mean patience 3 to 8 min x both policies, 30 drivers, base demand.
patience_sweep = pd.read_csv(RESULTS_DIR / "exp_patience_sweep_summary.csv")
view = patience_sweep[["patience_mean_min", "policy", "n"]].copy()
for r in ("avg_time_in_queue_all", "avg_queue_delay", "avg_rider_wait", "abandonment_rate", "utilization_busy"):
    view[r] = [pm(m, h) for m, h in zip(patience_sweep[f"{r}_mean"], patience_sweep[f"{r}_hw"], strict=True)]
readable(view).set_index(["Mean patience (min)", "Policy"])

# %%
# Replications needed at each point (sequential procedure, one common n for all twelve points).
point_table("patience_sweep").rename(index=lambda p: "patience {} min, {}".format(*p.split("|")))

