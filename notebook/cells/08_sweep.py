# %%
# Fleet-size sweep at demand 1.0, both policies.
sweep_summary = pd.read_csv(RESULTS_DIR / "exp_sweep_summary.csv")
view = sweep_summary[["n_drivers", "policy", "n"]].copy()
for r in ("avg_time_in_queue_all", "avg_queue_delay", "abandonment_rate", "utilization_busy", "utilization_trip"):
    view[r] = [pm(m, h) for m, h in zip(sweep_summary[f"{r}_mean"], sweep_summary[f"{r}_hw"], strict=True)]
readable(view).set_index(["Drivers", "Policy"])

# %%
# Replications needed at each sweep point (sequential procedure, one common n).
point_table("sweep").rename(index=lambda p: "{} drivers, {}".format(*p.split("|")))

# %%
# Figures 14 to 16: abandonment, delay and utilization against fleet size, both policies.
sweep = pd.read_csv(RESULTS_DIR / "exp_sweep.csv")
for number, (y, title, label, what) in enumerate((
    ("abandonment_rate", "Abandonment rate versus fleet size", "Abandonment rate (mean, 95% CI)",
     "Abandonment rate (fraction of riders)"),
    ("avg_time_in_queue_all", "Average delay in queue d(n) versus fleet size", "Delay in queue (min, mean, 95% CI)",
     "Average delay in the queue d(n) (min)"),
    ("utilization_busy", "Driver utilization versus fleet size", "Utilization B(t)/N (mean, 95% CI)",
     "Driver utilization B(t)/N (pickup + trip)"),
), start=14):
    fig = plots.plot_fleet_sweep(sweep, y, title, label)
    display(fig)
    display(Markdown(f"*Figure {number}. {what} versus fleet size, 15 to 40 drivers, base demand, "
                     "one line per dispatch policy, mean with 95% CI.*"))
    plt.close(fig)
