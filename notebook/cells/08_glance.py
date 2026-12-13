# %%
from ridesim.replay import dashboard_html

# Results at a glance: the 30-driver base-demand points of the fleet sweep (section 8.4), both policies.
# Every number is read from results/exp_sweep_summary.csv; "Change" is nearest relative to random.
display(HTML(dashboard_html(pd.read_csv(RESULTS_DIR / "exp_sweep_summary.csv"), n_drivers=30)))
