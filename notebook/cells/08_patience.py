# %%
# Patience sensitivity (base case, patience mean 3, 5 and 8 minutes).
patience = pd.read_csv(RESULTS_DIR / "exp_patience_summary.csv")
view = patience[["patience_mean_min", "n"]].copy()
for r in ("avg_time_in_queue_all", "avg_queue_delay", "avg_rider_wait", "abandonment_rate", "utilization_busy", "avg_Q"):
    view[r] = [pm(m, h) for m, h in zip(patience[f"{r}_mean"], patience[f"{r}_hw"], strict=True)]
readable(view).set_index("Mean patience (min)")
