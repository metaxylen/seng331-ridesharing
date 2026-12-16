# %%
# Welch-style steady-state check: 20 long replications (2,000 min) of the base case, Q(t) and L(t) averaged
# in 10-minute bins over the replications, then smoothed with a moving average of half-width 10 bins.
import dataclasses

from ridesim import plots
from ridesim.analysis import binned_averages, startup_check, welch_moving_average
from ridesim.config import SimConfig
from ridesim.model import run_replication

long_cfg = dataclasses.replace(SimConfig(), horizon_min=2000.0)
long_runs = [run_replication(long_cfg, r) for r in range(20)]
startup = startup_check(long_runs, 2000.0)   # long-run levels and the time at which L(t) is within 5% of its plateau
bin_min, window = 10.0, 10
with plt.rc_context(STYLE):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, trace_name, title in ((axes[0], "q_trace", "Queue length Q(t)"), (axes[1], "l_trace", "Requests in system L(t)")):
        curves = np.array([binned_averages(getattr(run, trace_name), 2000.0, bin_min) for run in long_runs])
        smooth = welch_moving_average(curves, window)
        t = (np.arange(len(curves[0])) + 0.5) * bin_min
        ax.plot(t, curves.mean(axis=0), color=plots.GREY, alpha=0.45, linewidth=1.2,
                label="Mean of 20 replications (10-min bins)")
        ax.plot(t[: len(smooth)], smooth, color=plots.BLUE, linewidth=2.0, label=f"Welch moving average (w = {window})")
        ax.axvline(startup["l_within_min"], color=plots.RED, linestyle="--", linewidth=1.4,
                   label=f"L(t) within 5% of its long-run level ({startup['l_within_min']:.0f} min)")
        ax.set_title(title)
        ax.set_xlabel(plots.TIME_LABEL)
        ax.set_ylabel("Requests (count, average)")
        ax.set_xlim(0, 2000)
        ax.set_ylim(bottom=0)
    # One legend for both panels, below the axes, so it covers no data.
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
display(fig)
display(Markdown("*Figure 22. Welch-style start-up check: Q(t) (left) and L(t) (right) averaged over 20 replications of 2,000 min in 10-min bins (light grey line) and smoothed with a moving average of w = 10 bins (blue); the dashed line marks the first time from which the smoothed L(t) stays within 5% of its long-run level, the mean over minutes 500 to 2,000.*"))
plt.close(fig)
