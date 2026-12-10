## 8. Experiments

Every experiment group uses the sequential procedure of section 7 with β = {{S.pilot.beta_min}} min for the headline delay d(n): the factorial design uses **n = {{S.factorial.n}} replications at every design point**, the fleet sweep **n = {{S.sweep.n}}**, the patience runs **n = {{S.patience.n}}** and the two pickup models **n = {{S.literal.n}}**. Within a group all points share the same replication numbers (common random numbers), so two configurations see the same riders. Every number below is a mean over replications with a 95% Student-t half-width.

### 8.1 Factorial design (R14, R16)

The course factors are the number of drivers (20 and 30), the dispatch policy (random free driver and nearest free driver) and the demand level (arrival rate × 0.8 and × 1.2). A 2³ full factorial design runs all eight combinations, so we can estimate the three **main effects** (what a factor does on average) and the three **two-factor interactions** (whether the effect of one factor depends on the level of another).

* **Main effect** of a factor = (mean response at its high level) − (mean response at its low level), averaged over the levels of the other factors. High levels are 30 drivers, the nearest policy and demand × 1.2; low levels are 20 drivers, the random policy and demand × 0.8.
* **Interaction** of two factors A and B (Yates convention) = half the difference of the conditional effects of A: ½ · [(effect of A at the high level of B) − (effect of A at the low level of B)]. A value of zero means the lines of the interaction plot are parallel.
* The effect is computed for each replication, and the confidence interval is built over the replications. With six terms per response we also apply a **Bonferroni correction per response**: each term gets confidence level 1 − 0.05/6, so the six terms of one response are significant together at about the 5% level. A star in the table marks effects that stay significant after it.
* A significant effect is not automatically an important one. With {{S.factorial.n}} replications the intervals are very narrow, so tiny effects (hundredths of a minute) are "significant"; we judge the *size* of an effect against what a rider would notice, not only its colour in the figure.

Responses: delay in the queue d(n) (min, headline), queue delay of served riders (min), average rider wait (min), abandonment rate (fraction), driver utilization with a rider on board (fraction), time-average number of waiting requests, and busy utilization (fraction).

The three cells below show (1) the mean ± half-width at every design point, (2) how many replications the sequential procedure needed (pilot estimate and final common n; the point that drives n is the one with the largest pilot n*), and (3) the effects with their intervals.

<!-- cells: 08_factorial -->

**What the design points show.** The two 20-driver points at demand × 1.2 are overloaded: {{dp.1.abandonment_rate.mean:.1%}} (random) and {{dp.3.abandonment_rate.mean:.1%}} (nearest) of the riders abandon, the drivers are busy {{dp.3.utilization_busy.mean:.1%}} of the time and {{dp.3.avg_Q.mean:.2f}} requests are waiting on average. The best point is 30 drivers, demand × 0.8, nearest policy: delay in the queue {{dp.6.avg_time_in_queue_all.mean:.3f}} min, abandonment {{dp.6.abandonment_rate.mean:.1%}}. Abandonment is highest at the 20-driver, demand × 1.2 points, as expected.

### 8.2 Which effects are significant

Terms that are significant for the headline delay d(n) after the Bonferroni correction: **{{D.sig.avg_time_in_queue_all}}**; not significant: {{D.nonsig.avg_time_in_queue_all}}. For the rider wait the significant terms are {{D.sig.avg_rider_wait}} (not significant: {{D.nonsig.avg_rider_wait}}); for the abandonment rate {{D.sig.abandonment_rate}} (not significant: {{D.nonsig.abandonment_rate}}).

<!-- cells: 08_effects -->

**Interpretation.** (Effects are in minutes for the delays and rider wait, and in percentage points for rates.)

* **Number of drivers is the strongest lever.** Going from 20 to 30 drivers changes the delay in the queue by {{eff.avg_time_in_queue_all.n_drivers.mean:+.3f}} ± {{eff.avg_time_in_queue_all.n_drivers.hw:.3f}} min, the abandonment rate by {{D.pp.abandonment_rate.n_drivers:+.1f}} percentage points, the time-average queue by {{eff.avg_Q.n_drivers.mean:+.2f}} requests and the busy utilization by {{D.pp.utilization_busy.n_drivers:+.1f}} percentage points.
* **Demand is the second.** Going from demand × 0.8 to × 1.2 changes the delay by {{eff.avg_time_in_queue_all.demand_scale.mean:+.3f}} ± {{eff.avg_time_in_queue_all.demand_scale.hw:.3f}} min and the abandonment rate by {{D.pp.abandonment_rate.demand_scale:+.1f}} percentage points. Drivers and demand act in opposite directions, as they should, and the sizes are similar.
* **Drivers × demand interaction.** It is {{eff.avg_time_in_queue_all.n_drivers__demand_scale.mean:+.3f}} ± {{eff.avg_time_in_queue_all.n_drivers__demand_scale.hw:.3f}} min for the delay: negative, so the benefit of more drivers is larger when demand is high. The lines in the interaction plot are not parallel in the left panels. (10 extra drivers matter little when the system is nearly empty and a lot when it is saturated.)
* **Policy has a very small effect on the delay** ({{eff.avg_time_in_queue_all.policy.mean:+.3f}} ± {{eff.avg_time_in_queue_all.policy.hw:.3f}} min). It is statistically significant but practically negligible, a few seconds. **It has a large effect on the rider wait** ({{eff.avg_rider_wait.policy.mean:+.3f}} ± {{eff.avg_rider_wait.policy.hw:.3f}} min). Why: a delay in the queue only exists when all drivers are busy; then the freed driver takes the head of the waiting list whatever the policy (decision D-6), so the policy cannot matter much. It does matter for the drive to the rider: the nearest policy gives shorter pickups, and the rider wait includes the pickup.
* **Policy interacts with the other factors for the rider wait.** Drivers × policy is {{eff.avg_rider_wait.n_drivers__policy.mean:+.3f}} min: the nearest policy gains more when there are more drivers, because a choice between several free drivers exists only when several are free. Policy × demand is {{eff.avg_rider_wait.policy__demand_scale.mean:+.3f}} min: the gain shrinks when demand is high and few drivers are free. This matches the expectation we wrote in the plan.

The second row of the interaction plot below shows the rider wait; its lines are clearly not parallel for the policy.

<!-- cells: 08_interactions -->

### 8.3 Random versus nearest dispatch

The bar chart compares the two policies at the four (drivers, demand) combinations. The nearest policy is never worse. The numbers below are *relative* reductions (nearest compared with random, in percent of the random value). For the rider wait it saves {{D.avg_rider_wait_policy_gain_30_0_8:.0f}}% at 30 drivers and demand × 0.8, {{D.avg_rider_wait_policy_gain_30_1_2:.0f}}% at 30 drivers and demand × 1.2, {{D.avg_rider_wait_policy_gain_20_0_8:.0f}}% at 20 drivers and demand × 0.8, and only {{D.avg_rider_wait_policy_gain_20_1_2:.1f}}% at 20 drivers and demand × 1.2 (overloaded: almost no free driver to choose from). For the delay d(n) and the abandonment rate the relative gains are modest where the system is busy (30 drivers, demand × 1.2: {{D.avg_time_in_queue_all_policy_gain_30_1_2:.0f}}% less delay and {{D.abandonment_rate_policy_gain_30_1_2:.0f}}% fewer abandonments, relative), because a shorter pickup frees a driver a little earlier; at 30 drivers and demand × 0.8 the relative gains are large ({{D.avg_time_in_queue_all_policy_gain_30_0_8:.0f}}% and {{D.abandonment_rate_policy_gain_30_0_8:.0f}}%) but start from very small values.

<!-- cells: 08_policy -->

### 8.4 How many drivers? Fleet-size sweep

To answer "how many drivers are enough" we vary the fleet from 15 to 40 drivers at the base demand (× 1.0) for both policies. We need a target; we take (our own assumption, not given by the course) *at most 5% of the riders abandon and the average delay in the queue d(n) stays below 0.25 min*. Every point of the sweep (all {{S.sweep.points}} combinations of fleet size and policy) was run until its half-width met β = {{S.pilot.beta_min}} min, with n = {{S.sweep.n}} replications; the worst half-width is {{S.sweep.worst_half_width:.4f}} min.

<!-- cells: 08_sweep -->

With the nearest policy, 30 drivers give {{sw.nearest.30.abandonment_rate.mean:.1%}} abandonment and {{sw.nearest.30.avg_time_in_queue_all.mean:.3f}} min delay: the target is met, just. With 25 drivers it is clearly missed ({{sw.nearest.25.abandonment_rate.mean:.1%}} and {{sw.nearest.25.avg_time_in_queue_all.mean:.2f}} min). With the random policy 30 drivers are not enough ({{sw.random.30.abandonment_rate.mean:.1%}} abandonment, {{sw.random.30.avg_time_in_queue_all.mean:.3f}} min); 35 drivers are needed. Thirty-five drivers with the nearest policy leave {{sw.nearest.35.abandonment_rate.mean:.1%}} abandonment and the drivers busy {{sw.nearest.35.utilization_busy.mean:.1%}} of the time; 40 drivers add almost nothing for riders ({{sw.nearest.40.abandonment_rate.mean:.1%}} abandonment) but lower the utilization to {{sw.nearest.40.utilization_busy.mean:.1%}}. The curves show diminishing returns: the first extra drivers help a lot (from 15 to 20 drivers abandonment falls from {{sw.nearest.15.abandonment_rate.mean:.1%}} to {{sw.nearest.20.abandonment_rate.mean:.1%}}), the last ones almost nothing. The utilization shows the trade-off: the more drivers, the more of their time is idle. (The error bars in the figures are the 95% intervals; for most points they are narrower than the markers, because n is large.)

For the demand levels of the factorial, 30 drivers are **not** enough at demand × 1.2 ({{dp.7.abandonment_rate.mean:.1%}} abandonment with the nearest policy). We did not simulate 35 drivers at demand × 1.2, so we cannot say from our data whether 35 is enough there; it is the natural next experiment.

### 8.5 Sensitivity to rider patience

The base case with mean patience 3, 5 and 8 min:

<!-- cells: 08_patience -->

More patient riders abandon less (abandonment {{pat.3.abandonment_rate.mean:.1%}} at 3 min, {{pat.5.abandonment_rate.mean:.1%}} at 5 min, {{pat.8.abandonment_rate.mean:.1%}} at 8 min) but the delays grow: d(n) is {{pat.3.avg_time_in_queue_all.mean:.3f}}, {{pat.5.avg_time_in_queue_all.mean:.3f}} and {{pat.8.avg_time_in_queue_all.mean:.3f}} min, and the delay of the served riders alone {{pat.3.avg_queue_delay.mean:.3f}}, {{pat.5.avg_queue_delay.mean:.3f}} and {{pat.8.avg_queue_delay.mean:.3f}} min. This is a selection effect: impatient riders who would have waited long leave the queue early, so their time in the queue is cut short (in d(n)) or they are not counted at all (among the served riders), and the averages look better. The delay must therefore always be read together with the abandonment rate (this is why we report both). The utilization and the rider wait change little.

#### Patience sweep: 3 to 8 minutes, both policies (extension)

The course description allows a mean patience anywhere from 3 to 8 min, and the runs above use the nearest policy only. To cover the whole range, and to see whether the dispatch policy matters more or less when riders are patient, we ran the six levels 3, 4, 5, 6, 7 and 8 min for **both policies at 30 drivers** and the base demand: {{S.patience_sweep.points}} points in one sequential procedure with a common **n = {{S.patience_sweep.n}}** replications (the pilot's largest n* was {{S.patience_sweep.pilot_n_star_max}}, at point {{S.patience_sweep.n_driver_point}}). Every point meets β = {{S.pilot.beta_min}} min; the worst half-width is {{S.patience_sweep.worst_half_width:.4f}} min. All points use the same replication numbers (common random numbers), so they see the same arrivals and trips.

<!-- cells: 08_patience_sweep -->

![Abandonment rate and delay in queue versus mean patience, both policies, 30 drivers](figures/sweep_patience.png)

* **The trade-off of section 8.5 holds over the whole range and for both policies.** From {{S.patience_sweep.low}} to {{S.patience_sweep.high}} min of mean patience the abandonment rate falls from {{S.patience_sweep.by_point.nearest.3.abandonment_rate:.1%}} to {{S.patience_sweep.by_point.nearest.8.abandonment_rate:.1%}} with the nearest policy ({{S.patience_sweep.abandonment_drop_pp.nearest:.1f}} percentage points) and from {{S.patience_sweep.by_point.random.3.abandonment_rate:.1%}} to {{S.patience_sweep.by_point.random.8.abandonment_rate:.1%}} with the random policy ({{S.patience_sweep.abandonment_drop_pp.random:.1f}} points). At the same time d(n) grows from {{S.patience_sweep.by_point.nearest.3.avg_time_in_queue_all:.3f}} to {{S.patience_sweep.by_point.nearest.8.avg_time_in_queue_all:.3f}} min (nearest, {{S.patience_sweep.delay_rise_pct.nearest:+.0f}}%) and from {{S.patience_sweep.by_point.random.3.avg_time_in_queue_all:.3f}} to {{S.patience_sweep.by_point.random.8.avg_time_in_queue_all:.3f}} min (random, {{S.patience_sweep.delay_rise_pct.random:+.0f}}%). The delay roughly doubles over the range for both policies.
* **The cost of random dispatch moves from abandonment to delay.** Random dispatch sends drivers on longer pickups, so the same 30 drivers have less time for rides. With impatient riders this lost capacity shows up mostly as abandonment: the random policy loses {{S.patience_sweep.abandonment_gap_pp.3:.1f}} percentage points more riders at 3 min, but only {{S.patience_sweep.abandonment_gap_pp.8:.1f}} points more at 8 min. With patient riders it shows up as delay: the gap in d(n) between the policies grows from {{S.patience_sweep.delay_gap.3:.3f}} min at 3 min to {{S.patience_sweep.delay_gap.8:.3f}} min at 8 min. Riders who stay in the queue instead of leaving are the ones who feel the slower policy.
* **The fleet answer of section 8.4 depends on the patience assumption.** Against our target (at most 5% abandonment and d(n) at most 0.25 min, the dashed lines), 30 drivers with the nearest policy meet it for a mean patience of {{S.patience_sweep.meets.nearest}} min. For more patient riders fewer of them leave, but d(n) goes over 0.25 min, so the delay part of the target fails. Patience levels where 30 drivers with the random policy meet the target: {{S.patience_sweep.meets.random}}. If the real riders turn out to be more patient than the 5 min we assumed, the operator should plan for more than 30 drivers even though the abandonment rate looks better.

### 8.6 The literal course model: pickup ~ uniform(2, 8)

If the pickup time is a plain uniform(2, 8) number and positions are ignored (decision D-4), the base case gives:

<!-- cells: 08_literal -->

The literal model is clearly more congested: delay in the queue d(n) {{lit.uniform.avg_time_in_queue_all.mean:.3f}} min instead of {{lit.geometry.avg_time_in_queue_all.mean:.3f}} min, abandonment {{lit.uniform.abandonment_rate.mean:.1%}} instead of {{lit.geometry.abandonment_rate.mean:.1%}}, busy utilization {{lit.uniform.utilization_busy.mean:.1%}} instead of {{lit.geometry.utilization_busy.mean:.1%}}. The reason is the pickup time. Averaged over all {{S.literal.n}} replications of each model, the mean pickup time is {{S.literal.mean_pickup_min.uniform.mean:.2f}} ± {{S.literal.mean_pickup_min.uniform.half_width:.2f}} min in the literal model and {{S.literal.mean_pickup_min.geometry.mean:.2f}} ± {{S.literal.mean_pickup_min.geometry.half_width:.2f}} min in the geometry model with the nearest policy (random pairs of points alone would give {{S.input_model.pickup_mean_analytic:.2f}} min, section 3.3: the nearest policy picks a short distance among the free drivers). Every driver is busy longer per ride, so the same fleet saturates earlier. The absolute numbers therefore depend on the pickup assumption; the qualitative conclusions (more drivers and less demand are better, abandonment rises quickly once the fleet is short) do not. The policy comparison cannot be repeated in the literal model: without positions "nearest" and "random" are the same policy.

### 8.7 Summary of the answers

* **How many drivers?** At the base demand, 30 drivers with the nearest policy just meet our target (at most 5% abandonment, delay d(n) below 0.25 min), 25 do not, and more than 35 add little. At demand × 1.2, 30 drivers are not enough.
* **Which dispatch policy?** The nearest policy is better or equal everywhere; its effect is large on the rider wait ({{eff.avg_rider_wait.policy.mean:+.2f}} min), small on the delay and the abandonment rate, and largest when the fleet is large enough to have a choice.
* **How much does rider patience matter?** Over the course range of 3 to 8 min, more patience trades abandonment for delay. With the nearest policy, 30 drivers meet our target for a mean patience of {{S.patience_sweep.meets.nearest}} min; for more patient riders the delay part of the target fails (section 8.5).
* **What does demand do?** A 20% higher demand (× 1.2 against × 0.8) raises the delay d(n) by {{eff.avg_time_in_queue_all.demand_scale.mean:+.2f}} min on average and the abandonment rate by {{D.pp.abandonment_rate.demand_scale:+.1f}} percentage points; the effect is much stronger when the fleet is small.
