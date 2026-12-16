## 4. SimPy implementation

This section contains the complete source of the simulation, one code cell per module. In the repository the same files live in `src/ridesim/` and are tested there; `tools/build_notebook.py` copies them into the cells below, so what you read here is exactly what runs. Each cell ends with one line that registers the cell as an importable module (`ridesim.config`, `ridesim.model`, ...), so that the later sections can write ordinary imports such as `from ridesim.model import run_replication`.

Mapping from the event graph (section 2) to the code, in short:

* the arrival stream is one generator process, `arrival_process()`; every request becomes its own process, `request_process(i)` (event **Arrival**);
* a rider who finds no free driver waits with `yield got | env.timeout(patience)`, the "or" of two events (event **Abandon**, as in the SimPy Bank Renege example);
* `assign()`, the two timeouts in `driver_service()` and `release()` are the events **Assign**, **Pickup** and **Dropoff**;
* the cancelling edge Dropoff ⇢ Abandon is the line in `release()` that pops the rider from the waiting list and triggers `got.succeed()` in the same step; the patience timeout that fires later finds `got.triggered` and does nothing;
* time-average quantities are computed from the step traces `q_trace`, `b_trace`, `trip_trace`, `l_trace`.

### 4.1 Helper that registers the cells as modules

<!-- cells: 04_register -->

### 4.2 `config.py`: all inputs in one place

* `SimConfig` is a frozen dataclass: one object holds every input of a replication (fleet size, demand scale, trip and patience distributions, pickup mode, policy, horizon, seed).
* Frozen means it cannot change during a run, so a configuration is also a safe record of what was simulated.
* `dataclasses.replace(cfg, n_drivers=20)` makes a changed copy; every experiment is a list of such copies.

<!-- module: config -->

### 4.3 `distributions.py`: the six random streams

* `lognormal_params(mean, sd)` converts the mean and standard deviation of the trip time into the μ and σ of the underlying normal that NumPy expects (section 3.2).
* `InputStreams(seed, replication)` builds the six independent generators (D-12) from `SeedSequence([seed, replication])`.
* Its methods draw one random input each: `interarrival`, `trip_time`, `pickup_uniform`, `patience`, `location` and `choice` (random policy). `initial_position(k)` uses a separate small generator per driver, so driver k starts at the same place whatever the fleet size.
* Because the streams are separate, changing the policy or the fleet size never shifts the numbers another input receives (common random numbers).

<!-- module: distributions -->

### 4.4 `geometry.py`: distances, pickup time and the two dispatch policies

* `distance(a, b)` is the Euclidean distance between two points of the unit square.
* `pickup_time(d)` maps a distance onto the course range: 2 + 6 · d / √2 minutes (D-3).
* `select_driver(free, rider, policy, streams)` picks one of the free drivers: the nearest one (ties go to the lowest id) or a uniformly random one.

<!-- module: geometry -->

### 4.5 `model.py`: the discrete-event model

* `RequestRecord` stores everything about one rider (request, assignment, pickup, drop-off or abandonment times, positions, driver); `ReplicationResult` bundles the records and the step traces `q_trace`, `b_trace`, `trip_trace`, `l_trace`.
* `_Sim.new_record` is the event **Arrival**: it draws every attribute of the rider at once (D-12) and counts the rider in the system.
* `_Sim.request_process` is one rider's process: assigned at once if a driver is free, otherwise it joins the waiting list and waits with `yield got | env.timeout(patience)` (**Abandon** if the timeout wins).
* `_Sim.assign`, `_Sim.driver_service` and `_Sim.release` are the events **Assign**, **Pickup** and **Dropoff**; `release` hands the freed driver to the head of the waiting list (the cancelling edge).
* `_Sim.arrival_process` generates the exponential request stream until the horizon; `run_replication(cfg, r)` builds the environment, runs 480 min and returns the result.

<!-- module: model -->

### 4.6 `stats.py`: output measures

* `time_average(trace, t_end)` is the area under a step function divided by the run length (never a plain mean of the trace values).
* `summarize(result)` collects the performance measures of one replication; the definition of every key is in its docstring and in the glossary of section 7.2.
* Per-request averages use finished requests only; time averages use the whole run (D-11).

<!-- module: stats -->

### 4.7 `analysis.py`: confidence intervals, number of replications, factorial design

* `confidence_interval(x)` gives the Student-t interval of a sample (mean, sd, half-width, low, high).
* `required_replications(x, beta)` is Law's n*(β) from a sample; `sequential_replications(...)` repeats it with all replications so far until every configuration meets β.
* `run_replications(cfg, n, start)` runs replications `start .. start + n − 1` and returns one row per replication.
* `factorial_points`, `stack_factorial`, `factorial_design` build the 2³ design with the same replication ids at every point; `factorial_effects` computes main effects and interactions (Yates convention) with ordinary and Bonferroni intervals.
* `binned_averages` and `welch_moving_average` support the steady-state check of section 10.2.

<!-- module: analysis -->

### 4.8 `plots.py`, `animation.py` and `replay.py`: figures and the animation

* `plots.py`: `plot_queue`, `plot_busy`, `plot_in_system` and `plot_histograms` draw one replication; `add_mean_line` adds the time average.
* `plot_ci`, `plot_ci_compare`, `plot_factorial` / `plot_effects`, `plot_interactions`, `plot_policy_comparison` and `plot_fleet_sweep` draw the results of sections 7 and 8.
* `animation.py`: `build_timeline` turns the event log into driver and rider positions over time, `frame_times` chooses the frames, `animate` draws them (optionally saving a GIF) and `animate_compare` draws two runs side by side (section 9).
* `replay.py`: `replay_html` turns the event logs of one replication under both policies into a self-contained interactive page (JavaScript and the data inline, no internet needed), `iframe` embeds that page in the notebook (section 9), and `dashboard_html` builds the results-at-a-glance panel of section 8.7 from `results/exp_sweep_summary.csv`.
* `replay3d.py` (not reprinted here: it inlines the minified three.js library, about 0.6 MB): `replay3d_html` writes the same `replay_data` into a three.js page, the 3D replay of section 9 (`figures/replay3d.html`).

<!-- module: plots -->

<!-- module: animation -->

<!-- module: replay -->

### 4.9 Experiment driver

The last code cell is the program that produced the saved numbers of sections 3 and 5 to 8 (`tools/run_experiments.py` in the repository). It runs the pilot, the sequential procedure for the base case, the factorial design, the fleet sweep, the patience and literal-model runs and the verification numbers, and writes CSV files and `results/summary.json`. It only runs when `RUN_EXPERIMENTS` is `True` or when `results/` is missing; otherwise the notebook uses the saved files.

<!-- driver -->
