# %%
# Literal course model (pickup ~ U(2, 8), positions ignored) next to our geometry model, base case.
literal = pd.read_csv(RESULTS_DIR / "exp_literal_summary.csv")
view = literal[["pickup_mode", "n"]].copy()
for r in ("avg_time_in_queue_all", "avg_rider_wait", "abandonment_rate", "utilization_busy", "avg_Q"):
    view[r] = [pm(m, h) for m, h in zip(literal[f"{r}_mean"], literal[f"{r}_hw"], strict=True)]
mean_pickup = summary_file["literal"]["mean_pickup_min"]
view["Mean pickup time (min)"] = [pm(mean_pickup[m]["mean"], mean_pickup[m]["half_width"]) for m in literal["pickup_mode"]]
readable(view).set_index("Pickup model")
