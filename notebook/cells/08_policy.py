# %%
# Figure 13: random against nearest dispatch at the four (drivers, demand) design points.
fig = plots.plot_policy_comparison(points)
display(fig)
display(Markdown("*Figure 13. Random (orange) versus nearest (blue) dispatch at the four (drivers, demand) points of the factorial design: delay in the queue d(n) (left) and average rider wait (right), in minutes, mean with 95% CI.*"))
plt.close(fig)
