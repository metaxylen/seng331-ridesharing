# %%
adjusted = pd.read_csv(RESULTS_DIR / "pilot_adjusted.csv")
adjusted_ci = ci_frame(adjusted)
hw = float(adjusted_ci.set_index("label").loc["avg_time_in_queue_all", "half_width"])
print(f"Final: {len(adjusted)} replications; half-width of d(n) = {hw:.4f} min "
      f"(beta = {beta} min, requirement met: {hw <= beta})")
show_ci(adjusted_ci)

# %%
fig = plots.plot_ci_compare(pilot_ci, adjusted_ci, beta)
display(fig)
display(Markdown(f"*Figure 8. Pilot (n = {len(pilot)}) versus final (n = {len(adjusted)}) 95% confidence intervals of the delay in the queue, all riders and served riders only (min), base case. The green band is the final headline mean ± β; the final interval lies inside it.*"))
plt.close(fig)
