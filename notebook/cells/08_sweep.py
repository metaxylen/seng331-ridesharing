# %%
# Fleet-size sweep at demand 1.0, both policies.
sweep_summary = pd.read_csv(RESULTS_DIR / "exp_sweep_summary.csv")
view = sweep_summary[["n_drivers", "policy", "n"]].copy()
for r in ("avg_queue_delay", "abandonment_rate", "utilization_busy", "utilization_trip"):
    view[r] = [pm(m, h) for m, h in zip(sweep_summary[f"{r}_mean"], sweep_summary[f"{r}_hw"], strict=True)]
view.set_index(["n_drivers", "policy"])

# %%
sweep = pd.read_csv(RESULTS_DIR / "exp_sweep.csv")
for y, title, label in (
    ("abandonment_rate", "Abandonment rate versus fleet size", "Abandonment rate (mean, 95% CI)"),
    ("avg_queue_delay", "Average queue delay versus fleet size", "Queue delay (min, mean, 95% CI)"),
    ("utilization_busy", "Driver utilization versus fleet size", "Utilization B(t)/N (mean, 95% CI)"),
):
    fig = plots.plot_fleet_sweep(sweep, y, title, label)
    display(fig)
    plt.close(fig)
