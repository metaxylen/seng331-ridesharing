## 10. Conclusions, limitations and extensions

### 10.1 Conclusions in plain words

* **The model works and is checked.** It conserves every request, is reproducible, agrees with Little's law and is consistent with the exact Erlang-C result for an M/M/5 queue (section 5).
* **The base case is busy but stable.** With 30 drivers and a request every 30 seconds the drivers are busy about {{S.pilot.adjusted_ci.utilization_busy.mean:.0%}} of the time, a rider waits on average {{S.pilot.adjusted_ci.avg_rider_wait.mean:.1f}} minutes from request to pickup or abandonment (almost all of it the drive to the rider), the average delay in the queue is {{S.pilot.adjusted_ci.avg_time_in_queue_all.mean:.2f}} minutes and {{S.pilot.adjusted_ci.abandonment_rate.mean:.1%}} of the riders give up. These estimates are precise: the half-width of the delay interval is {{S.pilot.adjusted_half_width:.3f}} minutes, below the margin β = {{S.pilot.beta_min}} minutes we set, after {{S.pilot.n_final}} replications chosen by the sequential procedure (the pilot alone suggested only {{S.pilot.n_star_pilot}}). Every design point of the factorial experiment, every point of the fleet sweep and every patience and pickup-model run meets the same β.
* **Fleet size and demand matter most.** Twenty drivers cannot serve the base demand: {{sw.nearest.20.abandonment_rate.mean:.0%}} of the riders abandon even with the nearest policy, and about {{dp.3.abandonment_rate.mean:.0%}} with 20% more demand. Thirty drivers with the nearest policy are enough for the base demand and not enough for a 20% higher demand ({{dp.7.abandonment_rate.mean:.1%}} abandonment).
* **What demand does.** Going from demand × 0.8 to × 1.2 raises the delay d(n) by {{eff.avg_time_in_queue_all.demand_scale.mean:+.2f}} min and the abandonment rate by {{D.pp.abandonment_rate.demand_scale:+.1f}} percentage points on average over the design points, and the effect is much larger with 20 drivers than with 30 (drivers × demand interaction, section 8.2).
* **Send the nearest free driver.** It is never worse than a random free driver. Its main benefit is a shorter wait for the rider ({{eff.avg_rider_wait.policy.mean:+.2f}} min on average over the design points), and the benefit is largest when the fleet is big enough to have several free drivers to choose from.
* **How many drivers?** For the base demand: 30 drivers with the nearest policy (our target: at most 5% abandonment and a delay d(n) of at most 0.25 min), 35 with a random dispatcher. More than 35 mainly adds idle time. The answer holds for a mean patience of {{S.patience_sweep.meets.nearest}} min; with very impatient riders (3 min) the abandonment rate, {{S.patience_sweep.by_point.nearest.3.abandonment_rate:.1%}} ± {{S.patience_sweep.hw_by_point.nearest.3.abandonment_rate:.1%}}, is {{D.patience3_abandon_vs_limit}} the 5% limit, and with more patient riders the delay limit becomes the problem: at 7 min d(n) is {{S.patience_sweep.by_point.nearest.7.avg_time_in_queue_all:.3f}} ± {{S.patience_sweep.hw_by_point.nearest.7.avg_time_in_queue_all:.3f}} min, {{D.patience7_vs_limit}} the 0.25 min limit, and at 8 min it is {{S.patience_sweep.by_point.nearest.8.avg_time_in_queue_all:.3f}} ± {{S.patience_sweep.hw_by_point.nearest.8.avg_time_in_queue_all:.3f}} min, {{D.patience8_vs_limit}} it (section 8.5).
* **Read delay and abandonment together.** The average delay of served riders hides the riders who leave; more patience raises the delay but lowers the abandonment (section 8.5).
* **The pickup assumption changes the absolute numbers.** With the literal "uniform(2, 8)" pickup the system is clearly more congested (section 8.6).

### 10.2 Limitations

* **Terminating run from an empty system.** Each replication simulates one shift starting with all drivers free; B(t) reaches the fleet size N in about 15 min, and L(t) is within 5% of its long-run level after about {{S.startup.l_within_min:.0f}} min (Figure 22). We kept the empty start (D-11) because a shift has a real start, so the start-up phase is part of the measure; the time averages would be biased low only if they were read as long-run steady-state values: the average Q over 480 min is {{D.startup_bias_pct.avg_Q:.0f}}% below its long-run value ({{S.pilot.adjusted_ci.avg_Q.mean:.2f}} against {{S.startup.long_run.avg_Q.mean:.2f}}), the average L {{D.startup_bias_pct.avg_L:.0f}}% and the busy utilization {{D.startup_bias_pct.utilization_busy:.0f}}% below. Figure 22 below is a Welch-style check: {{S.startup.replications}} long replications ({{S.startup.horizon_min:,.0f}} min) of the base case, Q(t) and L(t) averaged in 10-minute bins and smoothed with a moving average; the long-run values are the averages over minutes {{S.startup.skip_min:.0f}} to {{S.startup.horizon_min:,.0f}}. L(t) rises at the start and then stays on a plateau, so the start-up phase is short compared with the 480-minute shift but not negligible. (For comparison, the steady-state check V8 of section 5, an M/M/5 model run for {{V.V8.horizon_min:,.0f}} min, deletes its first {{V.V8.warmup_min:,.0f}} min.) A steady-state study would delete this start-up phase.

<!-- cells: 10_welch -->

* **Simple geometry.** The city is a unit square, pickup time is linear in the straight-line distance, drivers stay where they drop a rider (D-5), and they do not reposition while idle. Real cities have roads, traffic and hot spots.
* **Constant demand.** Arrivals are a stationary Poisson process; there is no rush hour. Riders do not cancel after a driver has been assigned (D-7) and do not retry after abandoning.
* **Distributions are assumed, not fitted.** Trip time (lognormal, sd 4 min) and patience (exponential) come from the course description and our choices, not from data.
* **The 5% / 0.25 min target** (abandonment and d(n)) used for "how many drivers" is our own assumption.
* **We did not run** 35 drivers at demand × 1.2, other fleet sizes at a mean patience of 7 and 8 min, nor the policy comparison under the literal pickup model (the two policies coincide there). The fleet sweep moves in steps of 5 drivers, so the exact smallest fleet that meets the target is not known (between 26 and 30 with the nearest policy, between 31 and 35 with the random one).

### 10.3 Possible extensions

Time-varying demand (rush hours); idle drivers repositioning toward demand; a road network instead of straight lines; shared rides; a steady-state analysis with a warm-up period (Welch's method); fitting the inputs to real trip data; 35 drivers at demand × 1.2 and a finer fleet sweep for each demand level.

### 10.4 Requirement checklist

Every requirement of the course description (pages 1 to 2 and Project 9; numbered R1 to R18 as in our project plan) and where this notebook answers it:

| # | Requirement | Where |
|---|---|---|
| R1 | Event graph of the problem | Section 2 (figure, event table, cancelling edge) |
| R2 | Discrete-event program in Python and SimPy | Section 4 (complete source), verified in section 5 |
| R3 | Jupyter notebook with explanations, containing the event graph and the SimPy code | This notebook: sections 2 and 4 plus text in every section |
| R4 | Presentation of design and implementation in class | Outside the notebook (slides, same content as sections 2 and 4) |
| R5 | Average delay in each queue | Section 6 (one run), section 7 (confidence interval, headline d(n)); one queue: the waiting list |
| R6 | Average time in system | Section 6 (`avg_time_in_system`), section 7 (confidence interval) |
| R7 | Time-average number in each queue | Section 6 (`avg_Q`), section 7 (confidence interval) |
| R8 | Time-average number in system | Section 6 (`avg_L`), section 7 (confidence interval) |
| R9 | Server utilization for each service point | Sections 6 and 7 (`utilization_busy`, `utilization_trip`); one service point: the fleet |
| R10 | B(t) plot for each service point | Section 6 (Figure 5, B(t)) |
| R11 | Q(t) plot for each queue | Section 6 (Figure 4, Q(t)); L(t) as well (Figure 6) |
| R12 | Replications with initial estimate and confidence intervals for the delay in every queue | Section 7.3 (pilot with {{S.n0}} replications), section 7.5 (final intervals) |
| R13 | Number of replications for an error margin β, adjusted intervals | Sections 7.4 and 7.5 (sequential procedure, final intervals) |
| R14 | Impact of selected factors on key outcomes | Sections 8.1 to 8.3 (2³ factorial, effects, interactions), 8.4 to 8.6 (sweep, patience, pickup model) |
| R15 | Project outputs: rider waiting time, abandonment rate, driver utilization with trips, time-average waiting requests | Sections 6, 7 and 8 (`avg_rider_wait`, `abandonment_rate`, `utilization_trip`, `avg_Q`) |
| R16 | Project factors: drivers (20, 30), dispatch policy (nearest, random), demand (× 0.8, × 1.2) | Section 8.1 |
| R17 | Bonus: 2D/3D animation | Section 9 (Figures 18 and 19, the interactive replay, Figure 20, and the 3D replay, Figure 21) |
| R18 | Group and project title sent to the RAs | Outside the notebook (e-mail) |
