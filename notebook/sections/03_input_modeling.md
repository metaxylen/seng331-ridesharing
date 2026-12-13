## 3. Input modeling

This section lists every random input of the simulation, the distribution we chose and where the choice comes from. All times are in **minutes**. The numbers in the course description are the starting point; two of them need a short derivation, which is shown here with a check by sampling.

### 3.1 Parameter table

| Input | Distribution | Parameters | Unit | Source |
|---|---|---|---|---|
| Time between requests | Exponential | mean 0.5 / demand_scale (0.5 min = 30 s at demand scale 1.0) | min | course description (30-60 s), D-1 |
| Demand scale | factor on the arrival rate | 0.8 and 1.2 (factor), 1.0 in the base case | - | course description, D-14 |
| Trip time | Lognormal | mean 10, standard deviation 4 | min | course description (mean), D-2 (standard deviation) |
| Pickup time | 2 + 6 · d / √2 with d the driver-to-rider distance | between 2 and 8 | min | course description (uniform(2, 8)), D-3, D-4 |
| Rider and destination positions, initial driver positions | Uniform in the unit square | - | - | D-3 |
| Rider patience | Exponential | mean 5 (3 to 8 in section 8.5) | min | course description (3-8 min), D-1 |
| Fleet size | control parameter | 20 and 30 in the factorial, 15 to 40 in steps of 5 in the sweep | drivers | course description |
| Run length | terminating run | 480 | min | D-11 |

### 3.2 Trip time: the lognormal parameters

The course gives only the mean (about 10 min). We add a standard deviation of 4 min to get a realistic right tail (a few long trips). NumPy's `lognormal(mean, sigma)` does not take the mean and standard deviation of the trip itself but the parameters μ and σ of the underlying normal distribution, so we convert first (decision D-2):

σ² = ln(1 + (sd / mean)²), μ = ln(mean) − σ² / 2.

With mean 10 and sd 4 this gives σ = {{cell.sigma:.4f}} and μ = {{cell.mu:.4f}}. The cell below samples {{cell.n_trips:,}} trip times with NumPy's `lognormal` and prints a mean of {{cell.trip_mean:.3f}} min and a standard deviation of {{cell.trip_sd:.3f}} min (targets 10 and 4), so the conversion is right; Figure 2 shows the sampled distribution. (The model's own random stream, sampled the same number of times, gives {{S.input_model.trip_mean_sample:.3f}} min and {{S.input_model.trip_sd_sample:.3f}} min, recorded by `tools/run_experiments.py`.)

<!-- cells: 03_input -->

### 3.3 Pickup time: why we use a geometry

The course says the pickup travel time is "uniform(2, 8) minutes (approximate distance)". If the pickup time were a plain random number, a driver's position would mean nothing and the two dispatch policies, "nearest free driver" and "random free driver", would be the same policy. The project asks us to compare them, so the model needs positions.

We put the city zone in the unit square and map the distance linearly onto the course range: pickup time = 2 + 6 · d / √2, where √2 is the longest possible distance in the square. The pickup time therefore always lies between 2 and 8 min, as in the course description. For a random driver the distribution is not flat: short distances are more likely than long ones (Figure 3). The second cell above samples {{cell.n_pickups:,}} pairs of random points and prints pickup times between {{cell.pickup_min:.2f}} and {{cell.pickup_max:.2f}} min with a mean of {{cell.pickup_mean:.3f}} min (analytic value {{cell.pickup_analytic:.3f}} min), lower than the {{S.input_model.pickup_mean_literal:.1f}} min mean of a literal uniform(2, 8). We state this difference openly and keep the literal model as a switch (`pickup_mode="uniform"`, D-4): section 8.6 repeats the base case with it.

### 3.4 Random streams

Each replication owns six independent NumPy generators (interarrival times, trip times, pickup-uniform numbers, patience, locations, random-policy choice), built from `SeedSequence([seed, replication])`; the initial driver positions come from a separate small generator per driver, so they do not depend on the fleet size. Every attribute of a request is drawn when the request arrives, even if it is never used (D-12). This gives **common random numbers**: when two policies or two fleet sizes are compared on the same replication number, they see exactly the same riders, so a difference in the results comes from the system and not from luck. Verification V6 in section 5 checks this.
