# %%
# Pilot study: confidence intervals of every measure from the first n0 replications, and the n* from the pilot.
from ridesim.analysis import confidence_interval, required_replications

summary_file = json.loads((RESULTS_DIR / "summary.json").read_text())
pilot = pd.read_csv(RESULTS_DIR / "pilot_base.csv")            # replications 0-9 of the base case
MEASURES = {
    "avg_time_in_queue_all": "min", "avg_queue_delay": "min", "avg_rider_wait": "min",
    "abandonment_rate": "fraction", "utilization_busy": "fraction", "utilization_trip": "fraction",
    "avg_Q": "requests", "avg_L": "requests", "avg_time_in_system": "min",
}


def ci_frame(df):
    rows = []
    for m, unit in MEASURES.items():
        ci = confidence_interval(df[m])
        rows.append({"label": m, "unit": unit, **ci})
    return pd.DataFrame(rows)


def show_ci(frame):
    """Confidence-interval table with readable names."""
    out = frame.copy()
    out["label"] = out["label"].map(LABELS)
    return readable(out).set_index("Measure")


pilot_ci = ci_frame(pilot)
print(f"Pilot: {len(pilot)} replications of the base case, 95% Student-t intervals")
show_ci(pilot_ci)
