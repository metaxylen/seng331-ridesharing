# %%
# Recompute the headline effects with ridesim.analysis.factorial_effects from the raw replications.
raw = pd.read_csv(RESULTS_DIR / "exp_factorial.csv")
raw.attrs["factor_levels"] = {"n_drivers": (20, 30), "policy": ("random", "nearest"), "demand_scale": (0.8, 1.2)}
again = factorial_effects(raw, ["n_drivers", "policy", "demand_scale"], "avg_time_in_queue_all")
saved = effects[effects.response == "avg_time_in_queue_all"].reset_index(drop=True)
print("recomputed effects equal the saved ones:", np.allclose(again["mean"], saved["mean"]))

# %%
for number, (response, unit, name) in enumerate((
        ("avg_time_in_queue_all", "minutes", "delay in the queue d(n)"),
        ("avg_rider_wait", "minutes", "average rider wait"),
        ("abandonment_rate", "fraction of riders", "abandonment rate")), start=9):
    fig = plots.plot_effects(effects, response, unit, name)
    display(fig)
    display(Markdown(f"*Figure {number}. Main effects and two-factor interactions of the 2³ factorial design "
                     f"on the {name} ({unit}): thick bar 95% CI, grey bar Bonferroni CI, red line zero effect.*"))
    plt.close(fig)
