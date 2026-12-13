# SENG 331 Term Project: Ride-Sharing Dispatch in a City Zone

**Course:** SENG 331, Fall 2026 (Discrete-Event Simulation with SimPy)
**Project:** Project 9, Ride-Sharing Dispatch in a City Zone
**Team:** Alparslan, Doruk, Yiğit Burak
**Date:** December 2026

## Abstract

We simulate one 8-hour shift of a ride-hailing zone with SimPy: requests arrive at random, drivers pick riders up and drive them, and riders who wait too long give up. In the base case (30 drivers, one request every 30 s, nearest-driver dispatch) the average delay in the queue, d(n), is {{S.pilot.adjusted_ci.avg_time_in_queue_all.mean:.3f}} min (95% CI ± {{S.pilot.adjusted_ci.avg_time_in_queue_all.half_width:.3f}} min over {{S.pilot.n_final}} replications), {{S.pilot.adjusted_ci.abandonment_rate.mean:.1%}} of the riders abandon and the drivers are busy (pickup or trip) {{S.pilot.adjusted_ci.utilization_busy.mean:.1%}} of the time. The number of replications comes from a sequential procedure: a pilot of {{S.n0}} replications and an error margin of β = {{S.pilot.beta_min}} min first suggest n* = {{S.pilot.n_star_pilot}}; re-estimating the variance from all replications showed that this was too few, and the procedure stopped at n = {{S.pilot.n_final}} (the same procedure ran for every design point of the experiments: n = {{S.factorial.n}} for the factorial design and n = {{S.sweep.n}} for the fleet sweep, and every point meets β). A 2³ factorial experiment (drivers, dispatch policy, demand) shows that fleet size and demand dominate: averaged over the other factors, going from 20 to 30 drivers changes the average delay in the queue by {{eff.avg_time_in_queue_all.n_drivers.mean:+.2f}} min, while the nearest-driver policy (instead of random) mainly shortens the rider waiting time (change {{eff.avg_rider_wait.policy.mean:+.2f}} min). With 30 drivers and demand × 1.2, {{dp.7.abandonment_rate.mean:.1%}} of the riders still abandon, so 30 drivers are enough for the base demand but not for a 20% demand peak. The model is verified (conservation, Little's law, a steady-state comparison with the Erlang-C formula) and animated (bonus).

## How to run this notebook

The notebook is generated from the files in the repository and contains the complete SimPy code (section 4). The first code cell has a switch `RUN_EXPERIMENTS`: with `False` the saved results in `results/` are read (about a minute to run everything), with `True` every experiment is recomputed in the notebook. If the `results/` folder is missing, the experiments run automatically.

<!-- cells: 00_setup -->

## Table of contents

| # | Section |
|---|---|
| 00 | Title, abstract, how to run, where each requirement is answered |
| 01 | Problem and assumptions |
| 02 | Event graph |
| 03 | Input modeling |
| 04 | SimPy implementation |
| 05 | Verification and validation |
| 06 | Single replication |
| 07 | Replications, confidence intervals, number of replications n*(β) |
| 08 | Experiments |
| 09 | Animation (bonus) |
| 10 | Conclusions and limitations |
| 11 | References |

## Where each course requirement is answered

R1-R17 are the requirements of the course description (numbered as in our project plan). Section 10.4 repeats this list at the end.

| # | Requirement (course wording, short) | Where in this notebook |
|---|---|---|
| R1 | Event graph | Section 2: Figure 1 (and 1b), event table 2.3, cancelling edge 2.4 |
| R2 | Discrete-event program in Python and SimPy | Section 4 (complete source, one cell per module), checked in section 5 |
| R3 | Jupyter notebook with explanations, containing the event graph and the SimPy code | This notebook: event graph in section 2, code in section 4, explanations in every section |
| R4 | Presentation of the design and the implementation in class | Outside the notebook: `slides/SENG331_RideSharing.pdf` (slide 4 event graph, slide 5 SimPy design) |
| R5 | Average delay in each queue (one queue: the waiting list) | Section 6 (one replication), section 7.5 (95% CI over {{S.pilot.n_final}} replications); headline d(n), `avg_time_in_queue_all` |
| R6 | Average time in system | Section 6 (`avg_time_in_system`), section 7.5 (CI) |
| R7 | Time-average number in each queue | Section 6 (`avg_Q`), section 7.5 (CI) |
| R8 | Time-average number in system | Section 6 (`avg_L`, Figure 6: L(t)), section 7.5 (CI) |
| R9 | Utilization of each service point (one service point: the fleet of N drivers) | Section 6 (`utilization_busy`, `utilization_trip`), section 7.5 (CI) |
| R10 | B(t) plot for each service point | Section 6, Figure 5 "Busy drivers B(t)" |
| R11 | Q(t) plot for each queue | Section 6, Figure 4 "Queue length Q(t)" |
| R12 | Replications with an initial estimate and confidence intervals (95%) for the delay in each queue | Section 7.3 (pilot, n₀ = {{S.n0}} replications), section 7.5 (final intervals) |
| R13 | Number of replications for an error margin β, adjusted confidence intervals | Section 7.4 (β, n*(β), sequential procedure), section 7.5 (adjusted intervals) |
| R14 | Impact of selected factors on key outcomes | Section 8.1 to 8.3 (2³ factorial, effects, interactions, policy comparison), 8.4 to 8.6 (fleet sweep, patience, pickup model) |
| R15 | Project outputs: rider waiting time, abandonment rate, driver utilization (busy with trips), time-average number of waiting requests | Section 6 (one run), section 7.5 (CI), section 8.1 (all design points and effects; also 8.4 to 8.6): `avg_rider_wait`, `abandonment_rate`, `utilization_trip`, `avg_Q` |
| R16 | Project factors: drivers (20, 30), dispatch policy (nearest, random), demand (× 0.8, × 1.2) | Section 8.1 (all eight combinations), section 8.3 (policy) |
| R17 | Bonus: 2D animation | Section 9 (two GIF animations, Figures 18 and 19) |
