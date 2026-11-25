## 10. Conclusions, limitations and extensions

### 10.1 Conclusions in plain words

* **The model works and is checked.** It conserves every request, is reproducible, agrees with Little's law and is consistent with the exact Erlang-C result for an M/M/5 queue (section 5).
* **The base case is busy but stable.** With 30 drivers and a request every 30 seconds the drivers are busy about {{S.pilot.adjusted_ci.utilization_busy.mean:.0%}} of the time, a rider waits on average {{S.pilot.adjusted_ci.avg_rider_wait.mean:.1f}} minutes from request to pickup (almost all of it the drive to the rider), the average delay in the queue is {{S.pilot.adjusted_ci.avg_time_in_queue_all.mean:.2f}} minutes and {{S.pilot.adjusted_ci.abandonment_rate.mean:.1%}} of the riders give up. These estimates are precise: the half-width of the delay interval is {{S.pilot.adjusted_half_width:.3f}} minutes, below the margin β = {{S.pilot.beta_min}} minutes we set, after {{S.pilot.n_final}} replications chosen by the sequential procedure (the pilot alone suggested only {{S.pilot.n_star_pilot}}). Every design point of the factorial experiment and every point of the sweep meets the same β.
* **Fleet size and demand matter most.** Twenty drivers cannot serve this demand: with 20 drivers and 20% more demand about {{dp.3.abandonment_rate.mean:.0%}} of the riders abandon. Thirty drivers are enough for the base demand and not enough for a 20% higher demand ({{dp.7.abandonment_rate.mean:.1%}} abandonment).
* **Send the nearest free driver.** It is never worse than a random free driver. Its main benefit is a shorter wait for the rider ({{eff.avg_rider_wait.policy.mean:+.2f}} min on average over the design points), and the benefit is largest when the fleet is big enough to have several free drivers to choose from.
* **How many drivers?** For the base demand: 30 drivers with the nearest policy (our target: at most 5% abandonment and a delay d(n) under 0.25 min), 35 with a random dispatcher. More than 35 mainly adds idle time.
* **Read delay and abandonment together.** The average delay of served riders hides the riders who leave; more patience raises the delay but lowers the abandonment (section 8.5).
* **The pickup assumption changes the absolute numbers.** With the literal "uniform(2, 8)" pickup the system is clearly more congested (section 8.6).

### 10.2 Limitations

* **Terminating run from an empty system.** Each replication simulates one shift starting with all drivers free; the system needs roughly the first hour to fill up (see the plot below). We kept it (D-11) because a shift has a real start, but the time averages (utilization, average Q and L) are slightly biased low by it. The plot below is a Welch-style check: 20 long replications (2,000 min) of the base case, Q(t) and L(t) averaged in 10-minute bins and smoothed with a moving average. L(t) rises during the first 60 to 100 minutes and then stays on a plateau, so the start-up phase is short compared with the 480-minute shift but not negligible (the first {{V.V8.warmup_min:.0f}} minutes are deleted in the steady-state check V8). A steady-state study would delete this start-up phase.

<!-- cells: 10_welch -->

* **Simple geometry.** The city is a unit square, pickup time is linear in the straight-line distance, drivers stay where they drop a rider (D-5), and they do not reposition while idle. Real cities have roads, traffic and hot spots.
* **Constant demand.** Arrivals are a stationary Poisson process; there is no rush hour. Riders do not cancel after a driver has been assigned (D-7) and do not retry after abandoning.
* **Distributions are assumed, not fitted.** Trip time (lognormal, sd 4 min) and patience (exponential) come from the course description and our choices, not from data.
* **The 5% / 0.25 min target** (abandonment and d(n)) used for "how many drivers" is our own assumption.
* **We did not run** 35 drivers at demand × 1.2, nor the policy comparison under the literal pickup model (the two policies coincide there).

### 10.3 Possible extensions

Time-varying demand (rush hours); idle drivers repositioning toward demand; a road network instead of straight lines; shared rides; a steady-state analysis with a warm-up period (Welch's method); fitting the inputs to real trip data; 35 drivers at demand × 1.2 and a finer fleet sweep for each demand level.

### 10.4 Requirement checklist

Every requirement of the course description (see the project plan) and where this notebook answers it:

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
| R9 | Server utilization for each service point | Section 6 and 7 (`utilization_busy`, `utilization_trip`); one service point: the fleet |
| R10 | B(t) plot for each service point | Section 6 (figure B(t)) |
| R11 | Q(t) plot for each queue | Section 6 (figure Q(t)); L(t) as well |
| R12 | Replications with initial estimate and confidence intervals for the delay in every queue | Section 7.3 (pilot with {{S.n0}} replications) |
| R13 | Number of replications for an error margin β, adjusted intervals | Sections 7.4 and 7.5 (sequential procedure, final intervals) |
| R14 | Impact of selected factors on key outcomes | Section 8.1 to 8.3 (2³ factorial, effects, interactions), 8.4 to 8.6 (sweep, patience, pickup model) |
| R15 | Project outputs: rider waiting time, abandonment rate, driver utilization with trips, time-average waiting requests | Sections 6, 7 and 8 (`avg_rider_wait`, `abandonment_rate`, `utilization_trip`, `avg_Q`) |
| R16 | Project factors: drivers (20, 30), dispatch policy (nearest, random), demand (× 0.8, × 1.2) | Section 8.1 |
| R17 | Bonus: 2D animation | Section 9 |
| R18 | Group and project title sent to the RAs | Outside the notebook (e-mail) |
