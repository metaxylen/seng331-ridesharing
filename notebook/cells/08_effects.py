# %%
# Recompute the headline effects with ridesim.analysis.factorial_effects from the raw replications.
raw = pd.read_csv(RESULTS_DIR / "exp_factorial.csv")
raw.attrs["factor_levels"] = {"n_drivers": (20, 30), "policy": ("random", "nearest"), "demand_scale": (0.8, 1.2)}
again = factorial_effects(raw, ["n_drivers", "policy", "demand_scale"], "avg_time_in_queue_all")
saved = effects[effects.response == "avg_time_in_queue_all"].reset_index(drop=True)
print("recomputed effects equal the saved ones:", np.allclose(again["mean"], saved["mean"]))

# %%
for response, unit in (("avg_time_in_queue_all", "minutes"), ("avg_rider_wait", "minutes"),
                       ("abandonment_rate", "fraction of riders")):
    fig = plots.plot_effects(effects, response, unit)
    display(fig)
    plt.close(fig)
