# %%
# Figure 12: interaction plots of the factorial design.
fig = plots.plot_interactions(raw)
display(fig)
display(Markdown("*Figure 12. Interaction plots of the 2³ factorial design: mean delay in the queue (top row, min), rider wait (middle row, min) and abandonment rate (bottom row, fraction) for each pair of factors, the third factor averaged. Non-parallel lines mean an interaction.*"))
plt.close(fig)
