"""Sanity run for PLAN.md section 4 (not a result, a bug catcher).

Runs 20 replications for each row of the sanity table and prints the mean of
avg_queue_delay, abandonment_rate and utilization_busy next to the plan's numbers.

    python tools/sanity_check.py > results/sanity_check.txt
"""

import dataclasses
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

N_REPLICATIONS = 20

# (label, config changes, plan's expected (delay, abandonment, utilization))
ROWS = [
    ("30 drivers, 0.5 min (base case)", {}, (0.17, 0.038, 0.84)),
    ("20 drivers, 0.5 min", {"n_drivers": 20}, (1.5, 0.29, None)),
    ("30 drivers, 0.75 min (old base)", {"mean_interarrival_min": 0.75}, (0.002, 0.0, 0.56)),
    ("20 drivers, 0.75 min, nearest", {"n_drivers": 20, "mean_interarrival_min": 0.75, "policy": "nearest"},
     (0.24, 0.06, 0.83)),
]


def fmt(value, digits):
    return "n/a" if value is None else f"{value:.{digits}f}"


def main():
    # Imported here so the sys.path line above runs first (script works from any directory).
    from ridesim.config import SimConfig
    from ridesim.model import run_replication
    from ridesim.stats import summarize

    print(f"Sanity check: {N_REPLICATIONS} replications per row, horizon 480 min, seed {SimConfig().seed}")
    print("Plan values are 'about' numbers from the reviewer's prototype (PLAN.md section 4).\n")
    header = f"{'setting':34s} | {'delay ours':>10s} {'plan':>6s} | {'aband ours':>10s} {'plan':>6s} | {'util ours':>9s} {'plan':>5s}"
    print(header)
    print("-" * len(header))
    started = time.perf_counter()
    for label, changes, (p_delay, p_aband, p_util) in ROWS:
        cfg = dataclasses.replace(SimConfig(), **changes)
        rows = [summarize(run_replication(cfg, r)) for r in range(N_REPLICATIONS)]
        mean = {k: sum(row[k] for row in rows) / len(rows)
                for k in ("avg_queue_delay", "abandonment_rate", "utilization_busy")}
        print(f"{label:34s} | {mean['avg_queue_delay']:10.4f} {fmt(p_delay, 3):>6s} | "
              f"{mean['abandonment_rate']:10.4f} {fmt(p_aband, 3):>6s} | "
              f"{mean['utilization_busy']:9.3f} {fmt(p_util, 2):>5s}")
    print(f"\nTotal time {time.perf_counter() - started:.1f} s "
          f"({4 * N_REPLICATIONS} replications)")


if __name__ == "__main__":
    main()
