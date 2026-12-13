## 5. Verification and validation

*Verification* asks: is the program built the way we meant (no coding errors)? *Validation* asks: does it behave like the real system, or like a theory we trust? We cannot validate against real ride-hailing data, so validation here means agreement with queueing theory in a case where the exact answer is known (V8) and with Little's law (V7).

The checks are automated tests (`tests/test_model.py` in the repository); `tools/run_experiments.py` also records the numbers they look at, which the table below shows. The full unit-test suite ({{pytest.summary}}) covers every module, including the checks below.

| ID | Idea |
|---|---|
| V1 | Every request is counted exactly once: served, abandoned or still in the system at the end. |
| V2 | Same seed and replication number: identical results. A different replication number: different results. |
| V3 | A driver is never free while a request waits (the dispatcher does not leave a request waiting when a driver is idle). |
| V4 | With infinite patience nobody abandons and no infinite timeout is created; with a mean patience of 0.01 min (5 drivers, double demand) most riders abandon ({{V.V4.tiny_patience_abandonment_rate:.1%}} in the recorded run). |
| V5 | With 500 drivers nobody ever waits and utilization is small (below 0.1). |
| V6 | Common random numbers: changing the policy or the fleet size does not change any rider (arrival time, positions, trip time, patience). |
| V7 | Little's law, L = λ · W, holds in a long run (the 480-minute runs start empty and drop unfinished requests, so Little's law does not hold exactly for them; the check uses one {{V.V7.horizon_min:.0f}}-minute run and a 5% tolerance). |
| V8 | With exponential trips, zero pickup time, infinite patience, 5 drivers, arrival rate 0.8 per minute and mean trip 5 min (utilization 0.8) the model is an M/M/5 queue. The long-run average queue delay must be consistent with the Erlang-C formula Wq = C(c, a) / (cμ − λ). Because Erlang C describes the steady state, the recorded check uses {{V.V8.n_replications}} replications of {{V.V8.horizon_min:.0f}} minutes and deletes the first {{V.V8.warmup_min:.0f}} minutes of each as warm-up (requests that arrive before that time are not counted). |

<!-- cells: 05_verification -->

All eight checks pass. V8 is the strongest: it compares the whole machinery (arrivals, queue, parallel servers, statistics) with an exact formula. The result is **consistent with** Erlang C, which is weaker than a proof: the error ({{V.V8.rel_error:.1%}}) is within the {{V.V8.tolerance:.0%}} tolerance we fixed in advance, and the 95% interval over the {{V.V8.n_replications}} replications ({{D.v8_low:.2f}} to {{D.v8_high:.2f}} min) {{D.v8_inside}} the Erlang-C value ({{V.V8.erlang_c_wq_min:.2f}} min). A passing check cannot prove the model right; it only fails to find an error in this one case. Two things these checks cannot show: that the geometry and the patience model are realistic (they are modeling choices, see sections 1 and 3), and that the model is right in situations that none of the checks reach. We therefore also compared the base case with an independent prototype (see `results/sanity_review.md`), and the numbers agree.
