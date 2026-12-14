## 7. Replications, confidence intervals and the number of replications

### 7.1 Why many replications

A single replication is one random draw (section 6). To say how good an estimate is, we run independent replications (different random numbers, same model) and build a **confidence interval**. For one measure with replication values x₁, ..., xₙ, the 95% interval for the mean is

x̄ ± t(n−1, 0.975) · S / √n,

where S is the sample standard deviation and t is the Student-t quantile with n − 1 degrees of freedom (we use t and not the normal value because n is small). The half-width h = t · S / √n is the error margin. Replications are independent because every replication number has its own random streams (section 3.4).

Each replication is a terminating run of 480 minutes that starts empty. The time averages reported here (utilization, average Q, average L) therefore include the start-up phase and are below their long-run values: by {{D.startup_bias_pct.avg_Q:.0f}}% for the average Q and by about {{D.startup_bias_pct.avg_L:.0f}}% for the average L and the busy utilization (section 6 and section 10.2); the per-request averages are less affected.

### 7.2 Glossary of the measures

The tables below use readable names. This table gives, for each identifier of the code, the meaning, the unit and the definition.

<!-- cells: 07_glossary -->

### 7.3 Pilot study (initial estimate)

We start with **n₀ = {{S.n0}} replications** of the base case. The headline "delay in the queue" (R5, R12) is Law's d(n): the average, over every rider who finished (was dropped off or abandoned) before the end of the 480-minute run, of the time spent in the waiting list, with zero delays included and abandoners counted with their time until abandonment, `avg_time_in_queue_all` (decision D-15). It is the quantity that Little's law links to the time-average queue length Q. The delay of served riders only, `avg_queue_delay`, stays as a secondary measure because it ignores the riders who gave up. We also give intervals for the rider waiting time, the abandonment rate, both utilizations (busy and with a rider on board, D-10), the time-average numbers in the queue and in the system, and the time in the system. Units: minutes, fractions or numbers of requests as listed.

<!-- cells: 07_pilot -->

In the pilot the headline estimate is {{S.pilot.pilot_ci.avg_time_in_queue_all.mean:.3f}} min with a 95% half-width of {{S.pilot.pilot_half_width:.3f}} min, so the true value could be anywhere between {{S.pilot.pilot_ci.avg_time_in_queue_all.low:.3f}} and {{S.pilot.pilot_ci.avg_time_in_queue_all.high:.3f}} min: the relative error is large because the delay is small and noisy.

### 7.4 Error margin β and the sequential procedure

We want the half-width of the headline interval to be at most **β**, an absolute error in minutes. We chose β to be about 10% of the pilot mean: 0.10 × {{S.pilot.pilot_mean:.3f}} = {{D.beta_raw:.4f}} min, rounded to a clean value, **β = {{S.pilot.beta_min}} min** ({{D.beta_pct_of_final_mean:.0f}}% of the final mean estimate). Reason: a precision of a few hundredths of a minute (a second or two) is far below anything a rider notices, and it is tight enough to tell apart the design points of section 8. The pilot half-width is {{D.pilot_hw_over_beta:.1f}} times larger than β, so more replications are needed.

Law's approximate formula gives the number of replications from the pilot: n*(β) = the smallest n ≥ n₀ with t(n−1, 0.975) · √(S²(n₀) / n) ≤ β, where S²(n₀) is the variance of the pilot sample. For the base case the pilot gives **n* = {{S.pilot.n_star_pilot}}**. But S²(n₀) is only an estimate. We therefore do not stop at n*: we use a **sequential procedure**.

1. Run the pilot (n₀ = {{S.n0}} replications) and compute the half-width and n*.
2. If the half-width is at most β, stop.
3. Otherwise run replications up to n*, **re-estimate S² from all replications so far**, compute a new n*, and go back to step 2.

The procedure stops when the half-width is at most β (a safety cap of {{S.n_cap}} replications exists but was never reached). The same procedure was applied to the base case, to every design point of the factorial experiment, to every point of the fleet sweep and to the patience and pickup-model runs; for a group of points the common n is the one at which *all* points meet β, and every point then uses the same replication numbers 0 to n − 1 (this keeps the common random numbers and the paired comparisons of section 8). The table shows the steps for the base case, and the second table what the pilot alone would have predicted for other values of β.

<!-- cells: 07_nstar -->

**Why the pilot's n\* was too low.** In the base case the pilot gave n* = {{S.pilot.n_star_pilot}}. With n = {{S.pilot.n_at_pilot_n_star}} replications the half-width was {{S.pilot.ci_at_pilot_n_star.half_width:.4f}} min, still {{D.hw_at_n_star_over_beta:.2f}} times β. The reason is that n* is proportional to S², and the pilot's S² was an underestimate: the sample standard deviation was {{D.pilot_sd:.4f}} min with 10 replications and {{D.final_sd:.4f}} min with {{S.pilot.n_final}} replications (a factor {{D.sd_ratio_final_to_pilot:.2f}}). A variance estimated from ten values has a large sampling error, and in this pilot it came out low. Re-estimating S² at every step corrects this, and the final n = {{S.pilot.n_final}} is {{D.n_ratio_final_to_pilot_n_star:.1f}} times the pilot's n*. For the other groups the final common n was {{D.sweep_n_over_pilot_max:.1f}} times (fleet sweep), {{D.patience_n_over_pilot_max:.1f}} times (patience) and {{D.literal_n_over_pilot_max:.1f}} times (pickup models) the largest pilot n* of the group; for the factorial design the largest pilot n* ({{S.factorial.pilot_n_star_max}}, at design point {{S.factorial.n_driver_point}}) was already enough (factor {{D.factorial_n_over_pilot_max:.1f}}).

**Run time.** A replication takes about {{D.ms_per_replication:.0f}} ms, so a few hundred replications are cheap; the choice of n is driven by the precision we want, not by run time. All experiments of this notebook ({{S.replications_run}} replications in total, not counting the verification runs) ran in {{D.runtime_total_s:.0f}} s on our machine, verification runs included.

### 7.5 Final confidence intervals

For the base case the sequential procedure stopped after {{S.pilot.iterations}} steps at n = {{S.pilot.n_final}} replications. Pilot, estimate at the pilot's n* and final result for the headline delay d(n):

| Stage | Replications n | Mean (min) | 95% half-width (min) |
|---|---|---|---|
| Pilot | {{S.n0}} | {{S.pilot.pilot_ci.avg_time_in_queue_all.mean:.3f}} | {{S.pilot.pilot_ci.avg_time_in_queue_all.half_width:.4f}} |
| At the pilot's n* = {{S.pilot.n_star_pilot}} | {{S.pilot.n_at_pilot_n_star}} | {{S.pilot.ci_at_pilot_n_star.mean:.3f}} | {{S.pilot.ci_at_pilot_n_star.half_width:.4f}} |
| Final (sequential) | {{S.pilot.n_final}} | {{S.pilot.adjusted_ci.avg_time_in_queue_all.mean:.3f}} | {{S.pilot.adjusted_half_width:.4f}} |

The final interval is {{S.pilot.adjusted_ci.avg_time_in_queue_all.mean:.3f}} ± {{S.pilot.adjusted_half_width:.4f}} min, that is from {{S.pilot.adjusted_ci.avg_time_in_queue_all.low:.3f}} to {{S.pilot.adjusted_ci.avg_time_in_queue_all.high:.3f}} min, and its half-width is below β = {{S.pilot.beta_min}} min: the requirement is met. The cell below rebuilds the intervals of all measures from the {{S.pilot.n_final}} replications, and Figure 8 compares the pilot and final intervals of the delay.

<!-- cells: 07_adjusted -->
