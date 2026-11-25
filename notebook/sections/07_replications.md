## 7. Replications, confidence intervals and the number of replications

### 7.1 Why many replications

A single replication is one random draw (section 6). To say how good an estimate is, we run independent replications (different random numbers, same model) and build a **confidence interval**. For one measure with replication values x₁, ..., xₙ, the 95% interval for the mean is

x̄ ± t(n−1, 0.975) · S / √n,

where S is the sample standard deviation and t is the Student-t quantile with n − 1 degrees of freedom (we use t and not the normal value because n is small). The half-width h = t · S / √n is the error margin. Replications are independent because every replication number has its own random streams (section 3.4).

### 7.2 Pilot study (initial estimate)

We start with **n₀ = {{S.n0}} replications** of the base case. The only queue of the model is the waiting list, so the headline "delay in the queue" (R5, R12) is the average queue delay of served riders, `avg_queue_delay` (decision D-15). We also give intervals for the time in the waiting list of all riders (abandoned included), for the rider waiting time, for the abandonment rate, for both utilizations and for the time-average numbers in the queue and in the system. Units: minutes, fractions or numbers of requests as listed.

<!-- cells: 07_pilot -->

In the pilot the headline estimate is {{S.pilot.pilot_ci.avg_queue_delay.mean:.3f}} min with a 95% half-width of {{S.pilot.pilot_half_width:.3f}} min, so the true value could be anywhere between {{S.pilot.pilot_ci.avg_queue_delay.low:.3f}} and {{S.pilot.pilot_ci.avg_queue_delay.high:.3f}} min: the relative error is large because the queue delay is small and noisy.

### 7.3 Error margin β and the number of replications n*

We want the half-width of the headline interval to be at most **β**, an absolute error in minutes. We chose β to be about 10% of the pilot mean: 0.10 × {{S.pilot.pilot_mean:.3f}} = {{D.beta_raw:.4f}} min, rounded to a clean value, **β = {{S.pilot.beta_min}} min** ({{D.beta_pct_of_final_mean:.0f}}% of the final mean estimate). Reason: a precision of a few hundredths of a minute (a second or two) is far below anything a rider notices, and it is tight enough to tell apart the design points of section 8. The pilot half-width is {{D.pilot_hw_over_beta:.1f}} times larger than β, so more replications are needed.

The number of replications comes from Law's approximate formula, n*(β) = the smallest n ≥ n₀ with t(n−1, 0.975) · √(S²(n₀) / n) ≤ β, where S²(n₀) is the variance of the pilot sample. The table shows n* for several β, for the base case and for the **worst design point** (20 drivers, demand × 1.2, random policy), whose queue delay is much larger and much more variable (pilot sd {{S.pilot.worst_pilot_sd:.3f}} min against {{S.pilot.base_pilot_sd:.3f}} min in the base case, a factor {{D.sd_ratio_worst_to_base:.1f}}).

For β = {{S.pilot.beta_min}} min the base case needs n* = {{S.pilot.n_star_base}} and the worst point needs n* = {{S.pilot.n_star_worst_uncapped}}. The factorial experiment and the sweeps use the same number of replications at every point (common random numbers need the same replication ids), so we take the larger value, but we cap the number at {{S.n_cap}} replications for run time: **n = {{S.pilot.n_final}}**. The cap means the worst design point does not quite reach β: its measured half-width is {{S.factorial.worst_point_headline_half_width:.3f}} min (section 8). All other design points have smaller variance and are comfortably within β.

<!-- cells: 07_nstar -->

### 7.4 Adjusted confidence intervals

We ran the missing replications of the base case (the replication numbers continue after the pilot's {{S.n0}}, up to a total of {{S.pilot.n_final}}) and rebuilt the intervals from all {{S.pilot.n_final}} replications. The headline interval is now {{S.pilot.adjusted_ci.avg_queue_delay.mean:.3f}} ± {{S.pilot.adjusted_half_width:.4f}} min, that is from {{S.pilot.adjusted_ci.avg_queue_delay.low:.3f}} to {{S.pilot.adjusted_ci.avg_queue_delay.high:.3f}} min, and its half-width {{S.pilot.adjusted_half_width:.4f}} min is below β = {{S.pilot.beta_min}} min: the requirement is met. The new mean is not exactly the pilot mean, but it lies inside the pilot interval, as it should.

<!-- cells: 07_adjusted -->
