# %%
# Numbers of the checks V1-V8, recorded by tools/run_experiments.py (results/verification.json).
ver = json.loads((RESULTS_DIR / "verification.json").read_text())
v1, v2, v3, v4, v5, v6, v7, v8 = (ver[k] for k in ("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8"))
rep0 = v1[0]
table = pd.DataFrame([
    ("V1", "Conservation: requests = served + abandoned + still in system",
     f"replication 0: {rep0['n_requests']} = {rep0['n_served']} + {rep0['n_abandoned']} + {rep0['n_in_system_end']}; "
     f"{sum(r['balanced'] for r in v1)} of {len(v1)} replications balance",
     all(r["balanced"] for r in v1)),
    ("V2", "Reproducibility: same seed and replication give identical results",
     f"identical: {v2['same_replication_identical']}; other replication differs: {v2['other_replication_differs']}",
     v2["same_replication_identical"] and v2["other_replication_differs"]),
    ("V3", "No driver is free while a request waits",
     f"{v3['time_points_with_waiting_request']} time points with a waiting request, {v3['violations']} violations",
     v3["violations"] == 0),
    ("V4", "Extreme patience: infinite patience means no abandonment; tiny patience means mass abandonment",
     f"infinite patience: {v4['inf_patience_abandoned']} abandoned; patience mean 0.01 min: "
     f"abandonment rate {v4['tiny_patience_abandonment_rate']:.3f}",
     v4["inf_patience_abandoned"] == 0 and v4["tiny_patience_abandonment_rate"] > 0.5),
    ("V5", "Huge fleet (500 drivers): nobody waits",
     f"queue delay {v5['avg_queue_delay']:.3f} min, {v5['n_abandoned']} abandoned, max Q = {v5['max_Q']}, "
     f"utilization {v5['utilization_busy']:.3f}",
     v5["avg_queue_delay"] == 0 and v5["n_abandoned"] == 0 and v5["utilization_busy"] < 0.1),
    ("V6", "Common random numbers: policy and fleet size do not change any rider",
     "; ".join(f"{k}: {v['requests_compared']} riders identical = {v['all_identical']}" for k, v in v6.items()),
     all(v["all_identical"] for v in v6.values())),
    ("V7", f"Little's law in a {v7['horizon_min']:.0f}-minute run (within 5%)",
     f"L = {v7['avg_L']:.3f} vs lambda x W = {v7['lambda_x_time_in_system']:.3f} (error {100 * v7['rel_error_L']:.2f}%); "
     f"Q = {v7['avg_Q']:.3f} vs lambda x Wq = {v7['lambda_x_time_in_queue_all']:.3f} (error {100 * v7['rel_error_Q']:.2f}%)",
     v7["rel_error_L"] < 0.05 and v7["rel_error_Q"] < 0.05),
    ("V8", f"M/M/{v8['servers']} against the Erlang-C formula (within 10%)",
     f"rho = {v8['rho']:.1f}; Erlang C: Wq = {v8['erlang_c_wq_min']:.3f} min; simulation "
     f"({v8['n_replications']} replications of {v8['horizon_min']:.0f} min, first {v8['warmup_min']:.0f} min deleted "
     f"as warm-up): {v8['simulated_wq_min']:.3f} min (error {100 * v8['rel_error']:.1f}%)",
     v8["rel_error"] < 0.10),
], columns=["ID", "Check", "Observed", "Passed"])
table["Passed"] = table["Passed"].map({True: "yes", False: "NO"})
pd.set_option("display.max_colwidth", 400)
table.set_index("ID")

# %%
# The same ideas, run live with the model defined in section 4.
from ridesim.config import SimConfig
from ridesim.model import run_replication
from ridesim.stats import summarize

base = SimConfig()
first = summarize(run_replication(base, 0))
again = summarize(run_replication(base, 0))
other = summarize(run_replication(base, 1))
print("V1 balance      :", first["n_requests"], "=", first["n_served"], "+", first["n_abandoned"], "+", first["n_in_system_end"])
print("V2 same replic. :", first == again, "  different replication differs:", first != other)
huge = summarize(run_replication(SimConfig(n_drivers=500), 0))
print("V5 500 drivers  : queue delay", huge["avg_queue_delay"], " abandoned", huge["n_abandoned"])

# %%
# The unit tests live in the repository (tests/) and are not part of this notebook. This cell does NOT run
# them: it prints the SAVED output of the last `pytest` run, which tools/build_notebook.py refreshes every
# time the notebook is built.
test_log = RESULTS_DIR / "pytest_output.txt"
print("Saved output of the last pytest run (results/pytest_output.txt):")
print(test_log.read_text() if test_log.exists() else "pytest output not available in this copy")
