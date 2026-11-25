"""Output statistics of one replication.

Two kinds of averages appear in a simulation report:
* per-request averages (delay, waiting time, time in system): plain means over requests;
* time-average counts (number in queue, number busy): the area under the step
  function Q(t) divided by the run length. These MUST be time-weighted (PLAN.md pitfall 3).
"""

from __future__ import annotations

from ridesim.model import ReplicationResult

NAN = float("nan")


def time_average(trace: list[tuple[float, int]], t_end: float) -> float:
    """Time-weighted average of a step function given as (time, value) change points.

    value_k holds from t_k until t_{k+1}; the last value holds until ``t_end``.
    Entries at the same time give a zero-width segment; entries after ``t_end`` are ignored.
    Example: [(0, 0), (2, 3), (5, 1)] with t_end = 10 -> (0*2 + 3*3 + 1*5) / 10 = 1.4.
    """
    if not trace:
        return 0.0
    area = 0.0
    for k, (t, value) in enumerate(trace):
        start = min(t, t_end)
        stop = min(trace[k + 1][0], t_end) if k + 1 < len(trace) else t_end
        if stop > start:
            area += value * (stop - start)
    return area / t_end


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else NAN


def summarize(result: ReplicationResult) -> dict[str, float]:
    """Collect the performance measures of one replication (keys fixed by PLAN.md section 6).

    Per-request averages use only requests that *finished* (dropped off or abandoned)
    before the horizon (D-11). Requests still in the system at the end are counted in
    ``n_in_system_end`` and in the time averages, but not in per-request means.

    Definitions (D-8, D-9, D-10):
    * avg_queue_delay: assignment - request, served riders only (zero delays included).
    * avg_time_in_queue_all: time spent in the waiting list, served riders (assign - request)
      and abandoned riders (abandon - request); the quantity Little's law links to avg_Q.
    * avg_rider_wait: pickup - request (served) or abandon - request (abandoned).
    * avg_time_in_system: dropoff - request (served) or abandon - request (abandoned).
    * abandonment_rate: abandoned / finished requests (a fraction between 0 and 1).
    * pct_wait_over_5min: percentage (0-100) of finished riders whose rider wait exceeds 5 min.
    * utilization_busy: time-average of B(t) / N (pickup + trip); utilization_trip counts
      only drivers with a rider on board.
    """
    cfg = result.cfg
    served = [r for r in result.requests if r.t_dropoff is not None]
    abandoned = [r for r in result.requests if r.t_abandon is not None]
    n_finished = len(served) + len(abandoned)

    queue_delay_served = [r.t_assign - r.t_request for r in served]
    queue_time_all = queue_delay_served + [r.t_abandon - r.t_request for r in abandoned]
    rider_wait = ([r.t_pickup - r.t_request for r in served]
                  + [r.t_abandon - r.t_request for r in abandoned])
    system_served = [r.t_dropoff - r.t_request for r in served]
    system_all = system_served + [r.t_abandon - r.t_request for r in abandoned]

    t_end = cfg.horizon_min
    return {
        "n_requests": len(result.requests),
        "n_served": len(served),
        "n_abandoned": len(abandoned),
        "n_in_system_end": len(result.requests) - n_finished,
        "abandonment_rate": len(abandoned) / n_finished if n_finished else 0.0,
        "avg_queue_delay": _mean(queue_delay_served),
        "avg_time_in_queue_all": _mean(queue_time_all),
        "avg_rider_wait": _mean(rider_wait),
        "avg_time_in_system": _mean(system_all),
        "avg_time_in_system_served": _mean(system_served),
        "avg_Q": time_average(result.q_trace, t_end),
        "avg_L": time_average(result.l_trace, t_end),
        "utilization_busy": time_average(result.b_trace, t_end) / cfg.n_drivers,
        "utilization_trip": time_average(result.trip_trace, t_end) / cfg.n_drivers,
        "max_Q": max((q for _, q in result.q_trace), default=0),
        "pct_wait_over_5min": (100.0 * sum(w > 5.0 for w in rider_wait) / len(rider_wait)
                               if rider_wait else NAN),
    }


