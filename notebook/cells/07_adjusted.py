# %%
adjusted = pd.read_csv(RESULTS_DIR / "pilot_adjusted.csv")
adjusted_ci = ci_frame(adjusted)
hw = float(adjusted_ci.set_index("label").loc["avg_queue_delay", "half_width"])
print(f"Adjusted: {len(adjusted)} replications; half-width of avg_queue_delay = {hw:.4f} min "
      f"(beta = {beta} min, requirement met: {hw <= beta})")
adjusted_ci.set_index("label")

# %%
fig = plots.plot_ci_compare(pilot_ci, adjusted_ci, beta)
display(fig)
plt.close(fig)
