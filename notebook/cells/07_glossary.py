# %%
# Glossary: every identifier that appears in the result tables, with its meaning, unit and definition.
glossary = pd.DataFrame([
    ("avg_time_in_queue_all", "Delay in queue d(n), headline", "min",
     "mean over all finished riders of (assignment - request) for served riders and (abandonment - request) for riders who left; zero delays included"),
    ("avg_queue_delay", "Queue delay of served riders", "min",
     "mean of (assignment - request) over served riders only; abandoners are not counted (secondary measure)"),
    ("avg_rider_wait", "Rider wait", "min",
     "mean of (pickup - request) for served riders and (abandonment - request) for abandoned riders"),
    ("avg_time_in_system", "Time in system, all finished riders", "min",
     "mean of (drop-off - request) for served riders and (abandonment - request) for abandoned riders"),
    ("avg_time_in_system_served", "Time in system, served riders", "min", "mean of (drop-off - request), served riders only"),
    ("abandonment_rate", "Abandonment rate", "fraction (0 to 1)", "abandoned riders / finished requests"),
    ("avg_Q", "Average number in queue", "requests", "time average of Q(t), the area under Q(t) divided by 480 min"),
    ("avg_L", "Average number in system", "requests", "time average of L(t) = waiting + assigned riders"),
    ("utilization_busy", "Utilization, busy", "fraction (0 to 1)", "time average of B(t) / N; B(t) counts drivers on pickup or on a trip"),
    ("utilization_trip", "Utilization, rider on board", "fraction (0 to 1)", "time average of the drivers with a rider on board / N"),
    ("n (replications)", "Number of replications", "count", "independent replications behind a mean; replication r always uses random streams r"),
    ("half-width", "95% half-width h", "same as the measure", "t(n-1, 0.975) * S / sqrt(n); the confidence interval is mean +/- h"),
    ("beta", "Error margin", "min", "largest half-width we accept for the headline delay d(n)"),
    ("n*", "Estimated number of replications", "count", "Law's formula: smallest n with t(n-1, 0.975) * sqrt(S^2 / n) <= beta"),
], columns=["Identifier", "Meaning", "Unit", "Definition"])
pd.set_option("display.max_colwidth", 400)
glossary.set_index("Identifier")
