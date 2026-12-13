# %%
# The sequential procedure on the base case, step by step (results/sequential_history.csv).
beta = summary_file["pilot"]["beta_min"]
history = pd.read_csv(RESULTS_DIR / "sequential_history.csv")


def point_table(group):
    """One row per design point of a group: the pilot's n*, the common final n and the final half-width."""
    h = history[history["group"] == group]
    first, last = h[h["iteration"] == 0], h[h["iteration"] == h["iteration"].max()]
    out = pd.DataFrame({"Point": first["point"].to_numpy(),
                        "Pilot n* (n0 = 10)": first["n_star"].to_numpy(),
                        "Final n (common)": last["n"].to_numpy(),
                        "Final half-width (min)": last["half_width"].to_numpy()})
    out["Meets beta"] = np.where(last["half_width"].to_numpy() <= beta, "yes", "NO")
    return out.set_index("Point")


steps = history[history["group"] == "base"].rename(
    columns={"n": "Replications n", "mean": "Mean d(n) (min)", "half_width": "95% half-width (min)",
             "n_star": "Estimate n* from these n", "met": "Half-width <= beta"})
print(f"Chosen beta = {beta} min. Sequential procedure, base case:")
steps["Half-width <= beta"] = steps["Half-width <= beta"].map({True: "yes", False: "no"})
tidy(steps[["Replications n", "Mean d(n) (min)", "95% half-width (min)", "Estimate n* from these n",
            "Half-width <= beta"]]).set_index("Replications n")

# %%
# Law's formula applied to the pilot sample alone, for several error margins (what the pilot predicts).
rows = [{"beta (min)": b, "n* from the pilot": required_replications(pilot["avg_time_in_queue_all"], b, n_max=100_000)}
        for b in (0.1, 0.05, 0.02, 0.01)]
tidy(pd.DataFrame(rows)).set_index("beta (min)")
