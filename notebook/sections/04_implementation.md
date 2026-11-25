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

`SimConfig` is a frozen dataclass: one object holds every input of a replication (fleet size, demand scale, distributions, patience, policy, horizon, seed). Frozen means it cannot change during a run, so a configuration is also a safe record of what was simulated.

<!-- module: config -->

### 4.3 `distributions.py`: the six random streams

`InputStreams` builds the six independent generators (D-12) and offers one method per random input. `lognormal_params` converts mean and standard deviation to the parameters NumPy expects (section 3).

<!-- module: distributions -->

### 4.4 `geometry.py`: distances, pickup time and the two dispatch policies

<!-- module: geometry -->

### 4.5 `model.py`: the discrete-event model

`_Sim` holds the state (waiting list, free drivers, counters, traces); `run_replication` runs one 480-minute replication and returns the request records and the traces. Read `request_process`, `driver_service` and `release` next to the event graph.

<!-- module: model -->

### 4.6 `stats.py`: output measures

`time_average` is the area under a step function divided by the run length (never a plain mean of the trace values). `summarize` collects the performance measures of one replication; the definitions of every key are in its docstring.

<!-- module: stats -->

### 4.7 `analysis.py`: confidence intervals, number of replications, factorial design

<!-- module: analysis -->

### 4.8 `plots.py` and `animation.py`: figures and the animation

<!-- module: plots -->

<!-- module: animation -->

### 4.9 Experiment driver

The last code cell is the program that produced all numbers of sections 5 to 8 (`tools/run_experiments.py` in the repository). It runs the pilot, the factorial design, the fleet sweep, the patience and literal-model runs and the verification numbers, and writes CSV files and `results/summary.json`. It only runs when `RUN_EXPERIMENTS` is `True` or when `results/` is missing; otherwise the notebook uses the saved files.

<!-- driver -->
