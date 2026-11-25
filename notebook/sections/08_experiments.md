## 8. Experiments

All experiments use **n = {{S.pilot.n_final}} replications per design point** (section 7) and common random numbers: replication r of every configuration uses the same random streams, so two configurations see the same riders. Every number below is a mean over replications with a 95% Student-t half-width.

### 8.1 Factorial design (R14, R16)

The course factors are the number of drivers (20 and 30), the dispatch policy (random free driver and nearest free driver) and the demand level (arrival rate × 0.8 and × 1.2). A 2³ full factorial design runs all eight combinations, so we can estimate the three **main effects** (what a factor does on average) and the three **two-factor interactions** (whether the effect of one factor depends on the level of another). The *effect* of a factor is the average response at its high level minus the average at its low level; high levels are 30 drivers, the nearest policy and demand × 1.2. For each replication we compute the effect, and the confidence interval is built over the replications. With six terms per response we also apply a Bonferroni correction (confidence level 1 − 0.05/6 for each term); a star marks effects that stay significant after it.

Responses: average queue delay (min), average rider wait (min), abandonment rate (fraction), driver utilization with a rider on board (fraction), time-average number of waiting requests, and busy utilization (fraction).

<!-- cells: 08_factorial -->

**What the design points show.** The two 20-driver points at demand × 1.2 are overloaded: {{dp.1.abandonment_rate.mean:.1%}} (random) and {{dp.3.abandonment_rate.mean:.1%}} (nearest) of the riders abandon, the drivers are busy {{dp.3.utilization_busy.mean:.1%}} of the time and {{dp.3.avg_Q.mean:.2f}} requests are waiting on average. The best point is 30 drivers, demand × 0.8, nearest policy: queue delay {{dp.6.avg_queue_delay.mean:.3f}} min, abandonment {{dp.6.abandonment_rate.mean:.1%}}. Abandonment is highest at the 20-driver, demand × 1.2 points, as expected.

### 8.2 Which effects are significant

Terms that are significant for the headline queue delay after the Bonferroni correction: **{{D.sig.avg_queue_delay}}**; not significant: {{D.nonsig.avg_queue_delay}}. For the rider wait the significant terms are {{D.sig.avg_rider_wait}} (not significant: {{D.nonsig.avg_rider_wait}}); for the abandonment rate {{D.sig.abandonment_rate}} (not significant: {{D.nonsig.abandonment_rate}}).

<!-- cells: 08_effects -->

**Interpretation.**

* **Number of drivers is the strongest lever.** Going from 20 to 30 drivers changes the average queue delay by {{eff.avg_queue_delay.n_drivers.mean:+.3f}} ± {{eff.avg_queue_delay.n_drivers.hw:.3f}} min, the abandonment rate by {{eff.abandonment_rate.n_drivers.mean:+.3f}} ({{eff.abandonment_rate.n_drivers.mean:+.1%}} in absolute terms), the time-average queue by {{eff.avg_Q.n_drivers.mean:+.2f}} requests and the busy utilization by {{eff.utilization_busy.n_drivers.mean:+.3f}}.
* **Demand is the second.** Going from demand × 0.8 to × 1.2 changes the queue delay by {{eff.avg_queue_delay.demand_scale.mean:+.3f}} ± {{eff.avg_queue_delay.demand_scale.hw:.3f}} min and the abandonment rate by {{eff.abandonment_rate.demand_scale.mean:+.3f}}. Drivers and demand act in opposite directions, as they should, and the sizes are similar.
* **Drivers × demand interaction.** It is {{eff.avg_queue_delay.n_drivers__demand_scale.mean:+.3f}} ± {{eff.avg_queue_delay.n_drivers__demand_scale.hw:.3f}} min for the queue delay: negative, so the benefit of more drivers is larger when demand is high. The lines in the interaction plot are not parallel in the left panels. (The effect of a factor is not the same everywhere: 10 extra drivers matter little when the system is nearly empty and a lot when it is saturated.)
* **Policy has a small effect on the queue delay** ({{eff.avg_queue_delay.policy.mean:+.3f}} ± {{eff.avg_queue_delay.policy.hw:.3f}} min, significant but small) **and a large effect on the rider wait** ({{eff.avg_rider_wait.policy.mean:+.3f}} ± {{eff.avg_rider_wait.policy.hw:.3f}} min). Why: a queue delay only exists when all drivers are busy; then the freed driver takes the head of the waiting list whatever the policy (decision D-6), so the policy cannot matter much. It does matter for the drive to the rider: the nearest policy gives shorter pickups, and the rider wait includes the pickup.
* **Policy interacts with the other factors for the rider wait.** Drivers × policy is {{eff.avg_rider_wait.n_drivers__policy.mean:+.3f}} min: the nearest policy gains more when there are more drivers, because a choice between several free drivers exists only when several are free. Policy × demand is {{eff.avg_rider_wait.policy__demand_scale.mean:+.3f}} min: the gain shrinks when demand is high and few drivers are free. This matches the expectation we wrote in the plan.

<!-- cells: 08_interactions -->

### 8.3 Random versus nearest dispatch

The bar chart compares the two policies at the four (drivers, demand) combinations. The nearest policy is never worse. For the rider wait it saves {{D.avg_rider_wait_policy_gain_30_0_8:.0f}}% at 30 drivers and demand × 0.8, {{D.avg_rider_wait_policy_gain_30_1_2:.0f}}% at 30 drivers and demand × 1.2, {{D.avg_rider_wait_policy_gain_20_0_8:.0f}}% at 20 drivers and demand × 0.8, and only {{D.avg_rider_wait_policy_gain_20_1_2:.1f}}% at 20 drivers and demand × 1.2 (overloaded: almost no free driver to choose from). For the queue delay and the abandonment rate the relative gains are modest where the system is busy (30 drivers, demand × 1.2: {{D.avg_queue_delay_policy_gain_30_1_2:.0f}}% less queue delay and {{D.abandonment_rate_policy_gain_30_1_2:.0f}}% fewer abandonments), because a shorter pickup frees a driver a little earlier.

<!-- cells: 08_policy -->

### 8.4 How many drivers? Fleet-size sweep

To answer "how many drivers are enough" we vary the fleet from 15 to 40 drivers at the base demand (× 1.0) for both policies. We need a target; we take (our own assumption, not given by the course) *at most 5% of the riders abandon and the average queue delay stays below 0.25 min*.

<!-- cells: 08_sweep -->

With the nearest policy, 30 drivers give {{sw.nearest.30.abandonment_rate.mean:.1%}} abandonment and {{sw.nearest.30.avg_queue_delay.mean:.3f}} min queue delay: the target is met, just. With 25 drivers it is clearly missed ({{sw.nearest.25.abandonment_rate.mean:.1%}} and {{sw.nearest.25.avg_queue_delay.mean:.2f}} min). With the random policy 30 drivers are not enough ({{sw.random.30.abandonment_rate.mean:.1%}} abandonment, {{sw.random.30.avg_queue_delay.mean:.3f}} min); 35 drivers are needed. Thirty-five drivers with the nearest policy leave {{sw.nearest.35.abandonment_rate.mean:.1%}} abandonment and the drivers busy {{sw.nearest.35.utilization_busy.mean:.1%}} of the time; 40 drivers add almost nothing for riders ({{sw.nearest.40.abandonment_rate.mean:.1%}} abandonment) but lower the utilization to {{sw.nearest.40.utilization_busy.mean:.1%}}. The curves show diminishing returns: the first extra drivers help a lot (from 15 to 20 drivers abandonment falls from {{sw.nearest.15.abandonment_rate.mean:.1%}} to {{sw.nearest.20.abandonment_rate.mean:.1%}}), the last ones almost nothing. The utilization shows the trade-off: the more drivers, the more of their time is idle.

For the demand levels of the factorial, 30 drivers are **not** enough at demand × 1.2 ({{dp.7.abandonment_rate.mean:.1%}} abandonment with the nearest policy). We did not simulate 35 drivers at demand × 1.2, so we cannot say from our data whether 35 is enough there; it is the natural next experiment.

### 8.5 Sensitivity to rider patience

The base case with mean patience 3, 5 and 8 min:

<!-- cells: 08_patience -->

More patient riders abandon less (abandonment {{pat.3.abandonment_rate.mean:.1%}} at 3 min, {{pat.5.abandonment_rate.mean:.1%}} at 5 min, {{pat.8.abandonment_rate.mean:.1%}} at 8 min) but the queue delay of the served riders grows ({{pat.3.avg_queue_delay.mean:.3f}}, {{pat.5.avg_queue_delay.mean:.3f}}, {{pat.8.avg_queue_delay.mean:.3f}} min). This is a selection effect: impatient riders who would have waited long leave the queue and are not counted among the served riders, so the average delay of the served ones looks better. The headline delay must therefore always be read together with the abandonment rate (this is why we report both). The utilization and the rider wait change little.

### 8.6 The literal course model: pickup ~ uniform(2, 8)

If the pickup time is a plain uniform(2, 8) number and positions are ignored (decision D-4), the base case gives:

<!-- cells: 08_literal -->

The literal model is clearly more congested: queue delay {{lit.uniform.avg_queue_delay.mean:.3f}} min instead of {{lit.geometry.avg_queue_delay.mean:.3f}} min, abandonment {{lit.uniform.abandonment_rate.mean:.1%}} instead of {{lit.geometry.abandonment_rate.mean:.1%}}, busy utilization {{lit.uniform.utilization_busy.mean:.1%}} instead of {{lit.geometry.utilization_busy.mean:.1%}}. The reason is the pickup time: it averages {{S.literal.mean_pickup_min_replication0.uniform:.2f}} min in the literal model, against {{S.literal.mean_pickup_min_replication0.geometry:.2f}} min in the geometry model with the nearest policy (replication 0; random pairs of points alone would give {{S.input_model.pickup_mean_analytic:.2f}} min, section 3.3). Every driver is busy longer per ride, so the same fleet saturates earlier. The absolute numbers therefore depend on the pickup assumption; the qualitative conclusions (more drivers and less demand are better, abandonment rises quickly once the fleet is short) do not. The policy comparison cannot be repeated in the literal model: without positions "nearest" and "random" are the same policy.

### 8.7 Summary of the answers

* **How many drivers?** At the base demand, 30 drivers with the nearest policy just meet our target (at most 5% abandonment, queue delay below 0.25 min), 25 do not, and more than 35 add little. At demand × 1.2, 30 drivers are not enough.
* **Which dispatch policy?** The nearest policy is better or equal everywhere; its effect is large on the rider wait ({{eff.avg_rider_wait.policy.mean:+.2f}} min), small on the queue delay and the abandonment rate, and largest when the fleet is large enough to have a choice.
* **What does demand do?** A 20% higher demand (× 1.2 against × 0.8) raises the queue delay by {{eff.avg_queue_delay.demand_scale.mean:+.2f}} min on average and the abandonment rate by {{eff.abandonment_rate.demand_scale.mean:+.1%}}; the effect is much stronger when the fleet is small.
