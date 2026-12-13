# %%
# Welch-style steady-state check: 20 long replications (2,000 min) of the base case, Q(t) and L(t) averaged
# in 10-minute bins over the replications, then smoothed with a moving average of half-width 10 bins.
import dataclasses

from ridesim.analysis import binned_averages, welch_moving_average
from ridesim.config import SimConfig
from ridesim.model import run_replication

long_cfg = dataclasses.replace(SimConfig(), horizon_min=2000.0)
long_runs = [run_replication(long_cfg, r) for r in range(20)]
bin_min, window = 10.0, 10
fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
for ax, trace_name, title, color in ((axes[0], "q_trace", "Queue length Q(t)", "#E69F00"),
                                     (axes[1], "l_trace", "Requests in system L(t)", "#009E73")):
    curves = np.array([binned_averages(getattr(run, trace_name), 2000.0, bin_min) for run in long_runs])
    smooth = welch_moving_average(curves, window)
    t = (np.arange(len(curves[0])) + 0.5) * bin_min
    ax.plot(t, curves.mean(axis=0), color=color, alpha=0.35, label="mean of 20 replications, 10-min bins")
    ax.plot(t[: len(smooth)], smooth, color="#0072B2", linewidth=2, label=f"Welch moving average (w = {window})")
    ax.axvline(60, color="#D55E00", linestyle="--", label="60 min")
    ax.set_title(title, fontweight="bold")
    ax.set_xlabel("Simulation time (minutes)")
    ax.set_ylabel("Average count")
    ax.legend(frameon=False, fontsize=8)
fig.tight_layout()
display(fig)
display(Markdown("*Figure 20. Welch-style start-up check: Q(t) (left) and L(t) (right) averaged over 20 replications of 2,000 min in 10-min bins (light line) and smoothed with a moving average of w = 10 bins (blue); the dashed line marks 60 min.*"))
plt.close(fig)
