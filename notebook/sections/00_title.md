# SENG 331 Term Project: Ride-Sharing Dispatch in a City Zone

**Course:** SENG 331, Fall 2026 (Discrete-Event Simulation with SimPy)
**Project:** Project 9, Ride-Sharing Dispatch in a City Zone
**Team:** Alparslan, Doruk, Yiğit Burak
**Date:** December 2026

## Abstract

We simulate one 8-hour shift of a ride-hailing zone with SimPy: requests arrive at random, drivers pick riders up and drive them, and riders who wait too long give up. In the base case (30 drivers, one request every 30 s, nearest-driver dispatch) the average queue delay is {{S.pilot.adjusted_ci.avg_queue_delay.mean:.3f}} min (95% CI ± {{S.pilot.adjusted_ci.avg_queue_delay.half_width:.3f}} min over {{S.pilot.n_final}} replications), {{S.pilot.adjusted_ci.abandonment_rate.mean:.1%}} of the riders abandon and the drivers are busy {{S.pilot.adjusted_ci.utilization_busy.mean:.1%}} of the time. A pilot of {{S.n0}} replications and an error margin of β = {{S.pilot.beta_min}} min give n* = {{S.pilot.n_star_base}} replications for the base case and {{S.pilot.n_star_worst_uncapped}} for the worst design point, so we used {{S.pilot.n_final}}. A 2³ factorial experiment (drivers, dispatch policy, demand) shows that fleet size and demand dominate: going from 20 to 30 drivers changes the average queue delay by {{eff.avg_queue_delay.n_drivers.mean:+.2f}} min, while the nearest-driver policy (instead of random) mainly shortens the rider wait (change {{eff.avg_rider_wait.policy.mean:+.2f}} min). With 30 drivers and demand × 1.2, {{dp.7.abandonment_rate.mean:.1%}} of the riders still abandon, so 30 drivers are enough for the base demand but not for a 20% demand peak. The model is verified (conservation, Little's law, Erlang-C comparison) and animated (bonus).

## How to run this notebook

The notebook is generated from the files in the repository and contains the complete SimPy code (section 4). The first code cell has a switch `RUN_EXPERIMENTS`: with `False` the saved results in `results/` are read (about a minute to run everything), with `True` every experiment is recomputed in the notebook. If the `results/` folder is missing, the experiments run automatically.

<!-- cells: 00_setup -->

## Table of contents

| # | Section |
|---|---|
| 00 | Title, team, contribution table |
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
