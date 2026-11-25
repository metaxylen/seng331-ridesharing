# %%
# Number of replications n*(beta) (Law's formula, requirement R13): the smallest n >= n0 with
# t(n-1, 0.975) * sqrt(S^2 / n) <= beta, using the variance S^2 of the pilot sample.
beta = summary_file["pilot"]["beta_min"]
rows = []
for b in (0.1, 0.05, 0.02, 0.01):
    rows.append({"beta (min)": b,
                 "n* base case": required_replications(pilot["avg_queue_delay"], b, n_max=1000),
                 "n* worst point": required_replications(worst_pilot["avg_queue_delay"], b, n_max=1000)})
print(f"Chosen beta = {beta} min")
pd.DataFrame(rows).set_index("beta (min)")

