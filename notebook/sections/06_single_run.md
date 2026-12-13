## 6. A single replication of the base case

Before the statistics over many replications, we look at one replication: the base case (30 drivers, a request every 30 s, nearest-driver dispatch, mean patience 5 min), replication 0, 480 simulated minutes. This section answers the output requirements for **one** run: average delay in the queue (R5), average time in the system (R6), time-average number in the queue (R7) and in the system (R8), server utilization (R9), the B(t) plot (R10, Figure 5), the Q(t) plot (R11, Figure 4), and the project-specific outputs (R15): average rider waiting time, abandonment rate, driver utilization (busy with trips), time-average number of waiting requests.

There is one queue (the waiting list) and one service point (the driver fleet, 30 servers in parallel). Pickup and trip are two phases of the same server, so B(t) counts a driver as busy during both (decision D-10); the second curve in Figure 5 shows the drivers that have a rider on board.

<!-- cells: 06_single_run -->

### Reading the numbers (replication 0)

* **Delay in the queue.** The headline delay in the queue d(n), over all finished riders (zero delays and abandoners included), is {{S.recorded_replication.summary.avg_time_in_queue_all:.3f}} min; for served riders only it is {{S.recorded_replication.summary.avg_queue_delay:.3f}} min. Most riders are matched at once (delay 0, the tall first bar of the left panel of Figure 7, served riders); a minority waits, up to about 3 min. The maximum queue length was {{S.recorded_replication.summary.max_Q}} requests.
* **Rider wait and time in system.** Rider waiting time (request to pickup, or to abandonment) averages {{S.recorded_replication.summary.avg_rider_wait:.2f}} min, of which most is the drive to the rider; {{S.recorded_replication.summary.pct_wait_over_5min:.1f}}% of the finished riders wait more than 5 min. The average time in the system is {{S.recorded_replication.summary.avg_time_in_system:.2f}} min ({{S.recorded_replication.summary.avg_time_in_system_served:.2f}} min for served riders only).
* **Abandonment.** Of {{S.recorded_replication.summary.n_requests}} requests, {{S.recorded_replication.summary.n_served}} were served, {{S.recorded_replication.summary.n_abandoned}} abandoned and {{S.recorded_replication.summary.n_in_system_end}} were still in the system at 480 min; the abandonment rate is {{S.recorded_replication.summary.abandonment_rate:.1%}} of the finished (served or abandoned) requests.
* **Queue and system size.** The time-average number waiting is {{S.recorded_replication.summary.avg_Q:.3f}} requests; the time-average number in the system is {{S.recorded_replication.summary.avg_L:.2f}} requests.
* **Utilization.** Drivers are busy (pickup + trip) {{S.recorded_replication.summary.utilization_busy:.1%}} of the time and carry a rider {{S.recorded_replication.summary.utilization_trip:.1%}} of the time.

Look at the figures too. Q(t) (Figure 4) is zero most of the time and has short bursts: a queue forms only when all 30 drivers happen to be busy, and it disappears quickly because trips end about as often as new requests arrive. B(t) (Figure 5) climbs from 0 to about 30 drivers in the first 15 min (the run starts empty, D-11) and then fluctuates between roughly 12 drivers and the fleet size N = 30; the queue can only form while B(t) sits at N. L(t) (Figure 6) follows B(t) closely, because most requests are in service, not waiting.

**Start-up phase.** Every 480-minute run starts empty (D-11), so the time averages reported here and in sections 7 and 8 (utilization, average Q, average L) include the first minutes in which the system is still filling up. In a terminating study this is part of what we measure, not an error: a real shift starts with no requests and all drivers free. Only as estimates of long-run steady-state values would these averages be biased low; section 10.2 checks with long runs how long the start-up phase lasts.

**One replication is one random draw.** A second replication would give different numbers. How different, and how many replications we need, is the subject of the next section.
