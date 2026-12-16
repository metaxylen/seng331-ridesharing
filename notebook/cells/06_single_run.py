# %%
from ridesim import plots
from ridesim.config import SimConfig
from ridesim.model import run_replication
from ridesim.stats import summarize

cfg = SimConfig()                 # base case, decision D-1
result = run_replication(cfg, 0)  # replication 0 of seed 20261125
summary = summarize(result)

saved = json.loads((RESULTS_DIR / "summary.json").read_text())["recorded_replication"]["summary"]
# Counts must match exactly. Averages can differ in the last digits between operating systems (on
# Windows avg_L differs from the macOS value by 7e-15), so they are compared to 9 significant digits;
# a real change in the model moves them far more than that.
same = summary.keys() == saved.keys() and all(
    summary[k] == saved[k] if isinstance(summary[k], int) else math.isclose(summary[k], saved[k], rel_tol=1e-9)
    for k in summary
)
print("same numbers as the replication saved by tools/run_experiments.py:", same)

meaning = {
    "n_requests": ("requests", "requests that arrived in 480 min"),
    "n_served": ("requests", "rides completed (drop-off)"),
    "n_abandoned": ("requests", "riders who left the waiting list"),
    "n_in_system_end": ("requests", "still in the system at 480 min (left out of per-request averages, D-11)"),
    "abandonment_rate": ("fraction", "abandoned / finished requests"),
    "avg_time_in_queue_all": ("min", "delay in the queue d(n), all finished riders, zero delays and abandoners included (headline, R5)"),
    "avg_queue_delay": ("min", "delay in the queue, served riders only (secondary)"),
    "avg_rider_wait": ("min", "request to pickup (served) or to abandonment"),
    "avg_time_in_system": ("min", "time in system, all finished requests (R6)"),
    "avg_time_in_system_served": ("min", "time in system, served riders only"),
    "avg_Q": ("requests", "time-average number in the queue (R7)"),
    "avg_L": ("requests", "time-average number in the system (R8)"),
    "utilization_busy": ("fraction", "time-average B(t) / N, pickup plus trip (R9)"),
    "utilization_trip": ("fraction", "time-average drivers with a rider on board / N"),
    "max_Q": ("requests", "largest queue length"),
    "pct_wait_over_5min": ("percent", "finished riders with rider wait above 5 min"),
}
# Counts print as whole numbers, everything else with 3 decimals.
pd.DataFrame([(k, f"{summary[k]:,}" if isinstance(summary[k], int) else f"{summary[k]:.3f}", *meaning[k])
              for k in meaning], columns=["Identifier", "Value", "Unit", "Meaning"]).set_index("Identifier")

# %%
# The first requests of the replication, as the model stored them (all times in minutes).
cols = ["id", "t_request", "t_assign", "t_pickup", "t_dropoff", "t_abandon", "driver_id", "pickup_min", "trip_min", "patience_min"]
first = pd.DataFrame([{c: getattr(r, c) for c in cols} for r in result.requests[:8]])
first = first.rename(columns={
    "id": "Request", "t_request": "Requested at", "t_assign": "Assigned at", "t_pickup": "Picked up at",
    "t_dropoff": "Dropped off at", "t_abandon": "Abandoned at", "driver_id": "Driver", "pickup_min": "Pickup time",
    "trip_min": "Trip time", "patience_min": "Patience"})
first.columns = [c if c in ("Request", "Driver") else f"{c} (min)" for c in first.columns]   # every time column is in minutes
display(tidy(first).fillna("-").set_index("Request"))   # "-" = the event did not happen for this rider

# %%
# Figure 4: queue length Q(t) of the recorded replication, with its time average.
fig = plots.add_mean_line(plots.plot_queue(result), result.q_trace, cfg.horizon_min, "time-average Q")
display(fig)
display(Markdown("*Figure 4. Queue length Q(t), the number of requests in the waiting list, over the 480-min shift; base case, replication 0. The dotted line is the time-average Q.*"))
plt.close(fig)

# %%
# Figure 5: busy drivers B(t) of the same replication.
fig = plots.plot_busy(result)
display(fig)
display(Markdown(f"*Figure 5. Busy drivers B(t) (pickup + trip, blue) and drivers with a rider on board (green) over the 480-min shift; base case, replication 0. The dashed line is the fleet size N = {cfg.n_drivers}.*"))
plt.close(fig)

# %%
# Figure 6: requests in the system L(t), with its time average.
fig = plots.add_mean_line(plots.plot_in_system(result), result.l_trace, cfg.horizon_min, "time-average L")
display(fig)
display(Markdown("*Figure 6. Requests in the system L(t) (waiting or being served) over the 480-min shift; base case, replication 0. The dotted line is the time-average L.*"))
plt.close(fig)

# %%
# Figure 7: histograms of queue delay, rider wait and time in the system.
fig = plots.plot_histograms(result)
display(fig)
display(Markdown("*Figure 7. Histograms of the queue delay D (served riders, left), the rider wait W (served and abandoned, middle) and the time in system (finished requests, right), in minutes; base case, replication 0. Dashed lines are the means.*"))
plt.close(fig)
