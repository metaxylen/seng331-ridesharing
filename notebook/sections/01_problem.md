## 1. Problem and assumptions

### 1.1 The problem in our own words

We simulate one central district of a city during a working shift. Ride requests arrive at random, like in a ride-hailing app. A fleet of drivers serves them. When a request arrives and at least one driver is free, the request is matched to a driver at once. The driver drives to the rider (pickup) and then drives the rider to the destination (trip). When no driver is free, the request joins a single waiting list. A request leaves the list in one of two ways: a driver becomes free and takes it, or the rider runs out of patience and abandons it.

The questions we answer with the simulation are: how long do riders wait, how many give up, how busy are the drivers, how many requests are waiting on average, and how do the fleet size, the dispatch policy and the demand level change these numbers.

### 1.2 Input parameters (from the course description, Project 9)

| Input | Course description | Our base case |
|---|---|---|
| Request arrivals | Poisson process, exponential interarrival with mean 30-60 s | exponential, mean 0.5 min (30 s) |
| Trip duration | lognormal, mean about 10 min | lognormal, mean 10 min, standard deviation 4 min |
| Pickup travel time | e.g. uniform(2, 8) min (approximate distance) | 2 to 8 min, derived from driver-rider distance (D-3) |
| Customer patience | exponential, mean 3-8 min | exponential, mean 5 min |
| Fleet size | 20-40 drivers (control parameter) | 30 drivers |

All times in the model are in **minutes**.

### 1.3 Outputs and factors

Outputs (required for every project):
- average delay in the queue (Law's d(n)), average time in system;
- time-average number in the queue, time-average number in system;
- server utilization and the B(t) plot, the Q(t) plot;
- confidence intervals over replications and the number of replications needed for an error margin β.

Outputs specific to this project: average rider waiting time (request to pickup, or request to abandonment), abandonment rate, driver utilization (busy with trips), time-average number of waiting requests.

Factors we vary: number of drivers (20 and 30), dispatch policy (nearest free driver or random free driver), demand level (arrival rate × 0.8 and × 1.2). As extensions we also vary the fleet size from 15 to 40 drivers, the mean patience from 3 to 8 min and the pickup model (section 8).

### 1.4 Modeling assumptions

The decision labels (D-1 to D-15) are used in the rest of the notebook and in the slides.

- **D-1, base case.** 30 drivers, mean interarrival 0.5 min (30 s), demand scale 1.0, mean patience 5 min, nearest-driver policy. All values lie inside the ranges of the course description. We did not use 45 s: a prototype run showed that with 30 drivers the system is then almost always idle (delay in the queue about 0.002 min, no abandonment), which would make the confidence-interval and number-of-replications analysis meaningless. With 30 s the system is busy but stable.
- **D-2, trip time.** Lognormal with mean 10 min and standard deviation 4 min. The course fixes only the mean; a standard deviation of 4 min gives a realistic long right tail. The parameters of the underlying normal are σ = sqrt(ln(1 + (4/10)²)) = 0.3853 and μ = ln(10) − σ²/2 = 2.2284. NumPy's `lognormal(mean, sigma)` expects μ and σ of the underlying normal, not the mean of the trip, so we convert first.
- **D-3, geometry and pickup time.** The city zone is the unit square. Rider origin, rider destination and the initial driver positions are uniform in the square. Pickup time = 2 + 6 · d / √2 minutes, where d is the Euclidean distance between driver and rider, so it always lies in [2, 8]. The course gives only "uniform(2, 8), approximate distance"; without positions, "nearest driver" and "random driver" would be the same policy, so we need a geometry. Mapping distance linearly onto [2, 8] keeps the course range.
- **D-4, literal model.** A switch `pickup_mode="uniform"` runs the model exactly as written in the course (pickup ~ U(2, 8), positions ignored). We use it for verification and for one comparison run.
- **D-5, driver position.** After a drop-off the driver stays at the rider's destination. This is simple, realistic, and makes the nearest policy matter over time.
- **D-6, waiting list.** The list is first-in first-out. When a driver becomes free and requests are waiting, the driver takes the head of the list. The policy therefore only matters when two or more drivers are free at the moment a request arrives. This matches "the request waits until a driver becomes free".
- **D-7, patience.** Patience only runs while the rider waits for an assignment. Once a driver is assigned, the rider no longer cancels. The course says a rider abandons when the waiting time in the waiting list exceeds the patience.
- **D-8, delays.** Delay in the queue d = assignment time − request time (0 if a driver was free) for served riders and abandonment time − request time for riders who left; its average over all finished riders is the headline "delay in queue" (Law's d(n), `avg_time_in_queue_all`, D-15, the quantity Little's law links to the average queue length). The average over served riders only (`avg_queue_delay`) is reported as a secondary measure. Rider waiting time W = pickup time − request time for served riders, and abandonment time − request time for abandoned riders; this is the course's "rider waiting time".
- **D-9, time in system.** Drop-off − request for served riders, abandonment − request for abandoned riders. We report it for all requests and for served requests only, because abandoned riders also spent time in the system.
- **D-10, queue and servers.** There is one queue (the waiting list) and one service point (the driver fleet, N parallel servers). B(t) is the number of busy drivers (on pickup or on a trip). Utilization = time-average of B(t) divided by N. We also report a "trip-only" utilization (rider on board), because the course says "busy with trips". Pickup and trip are two phases of the same server, not two service points. Idle drivers are not a second queue: they are the unused capacity of the same service point, and in the recorded base replication (section 6) {{Q.idle:.1f}} of the {{Q.n_drivers}} drivers are idle on average (N − avg B = {{Q.n_drivers}} − {{Q.avg_B:.1f}}, {{Q.idle_share:.0%}} of the fleet), while the only waiting line is the request list. Pickup is not a second service point: it is the first part of one ride of one driver, {{Q.pickup_mean:.1f}} min of the {{Q.busy_per_ride:.1f}} min a driver is busy per ride on average ({{Q.pickup_share:.0%}}; the trip is the other {{Q.trip_mean:.1f}} min), and the driver is not free in between.
- **D-11, run length.** A terminating simulation of one 8-hour shift (480 min), starting empty with all drivers free. Requests still in the system at 480 min are left out of the per-request averages but are counted in the time averages and in a "still in system" column. This gives a clear start and end without a warm-up discussion.
- **D-12, random streams.** Six independent random streams per replication (interarrival, trip, pickup-uniform, patience, locations, random-policy choice). Every per-request attribute (interarrival, origin, destination, trip time, patience, uniform pickup time) is drawn at the request's arrival and stored with it, even if never used. Only the random-policy driver choice is drawn at assignment. The initial driver positions come from a separate small generator per driver, so driver k starts at the same place whatever the fleet size. This gives common random numbers: two policies or two fleet sizes see exactly the same riders, so differences come from the system and not from luck.
- **D-13, confidence intervals.** 95% Student-t intervals. The error margin β is an absolute half-width in minutes for the headline delay d(n), chosen after the pilot runs (about 10% of the pilot mean, rounded: β = {{S.pilot.beta_min}} min) and recorded in `results/summary.json`. The number of replications comes from a sequential procedure (section 7).
- **D-14, experimental design.** A 2³ full factorial design: drivers {20, 30} × policy {random, nearest} × demand {0.8, 1.2}, the same number of replications at every design point (the largest number the sequential procedure needs), with common random numbers. These are exactly the course factors, and the factorial design gives main effects and interactions.
- **D-15, headline delay.** The headline "delay in queue" (R5, R12) is `avg_time_in_queue_all`, Law's d(n): the average over all riders who finished before the horizon of the time spent in the waiting list, zero delays included and abandoners counted with their time until abandonment. Reason: the average of served riders only ignores the riders who gave up, so it can look better when the system is worse. Confidence intervals are also reported for the delay of served riders (`avg_queue_delay`), the rider waiting time and the other measures.
