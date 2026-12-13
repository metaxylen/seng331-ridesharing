## 2. Event graph

### 2.1 What an event graph is

An event graph (Schruben, 1983) is a picture of a discrete-event model. Each **vertex** is an event, that is, a moment at which the state of the system changes. Each **edge** is a scheduling relationship: when the event at the tail happens, it may schedule the event at the head. An edge is labelled with the **delay** between the two events and, if it exists, a **condition** that must be true for the scheduling to happen ("delay / condition"). A **dashed** edge is a *cancelling* edge: when the tail event happens, it cancels an event of the head type that is already scheduled. Under each vertex we write the state change that the event performs.

![Event graph](docs/event_graph/event_graph.png)

*Figure 1. Event graph of the ride-sharing dispatch model (time unit: minutes). Top row: the life of a ride (Run, Arrival, Assign, Pickup). Bottom row: End, Abandon and Dropoff (below Pickup). The state variables and the legend sit under the bottom row. Solid arrows schedule events, the dashed arrow cancels one. Delays are written with the names of the model parameters and their base-case values. A rider who is not at the head of the waiting list keeps their own Abandon event: only the head of the list is taken at a Dropoff. End is `env.run(until=480)`: the run stops at 480 minutes, so no arrival is generated after that time. The same figure is stored in `docs/event_graph/` as an SVG (vector) and as an editable draw.io file (`event_graph.drawio`, exported to `event_graph_drawio.png`).*

![Event graph, vector version](docs/event_graph/event_graph.svg)

*Figure 1b. The same event graph as an SVG (vector, zoomable).*

### 2.2 State variables

| Variable | Meaning |
|---|---|
| Q | number of waiting requests (FIFO waiting list) |
| F | set of free drivers (with their positions); \|F\| is the number of free drivers |
| B = N − \|F\| | number of busy drivers (on pickup or on a trip) |
| n_trip | number of drivers with a rider on board (pickup done, trip not finished) |
| n_system = L | number of requests in the system (waiting, or assigned and not yet dropped off) |
| served | number of completed trips |
| abandoned | number of riders who left the waiting list |

N is the fleet size.

### 2.3 Events

| Event | State change | Schedules | Delay | Condition |
|---|---|---|---|---|
| Run (t = 0 min) | Q = 0, n_trip = 0, n_system = 0; all N drivers free at random positions | Arrival | 0 | always |
| | | End | 480 min | always |
| Arrival(i) | record request time; n_system += 1; if \|F\| = 0 then Q += 1 | Arrival(i+1) | t_a ~ Exp(mean_interarrival / demand_scale), base mean 0.5 min | always |
| | | Assign(i) | 0 | \|F\| > 0 |
| | | Abandon(i) | patience ~ Exp(patience_mean), base mean 5 min | \|F\| = 0 |
| Assign(i, k) | choose driver k by policy (nearest or random), remove k from F if it was free, record assignment time | Pickup(i, k) | pickup time p = 2 + 6 · d / √2 min (D-3) | always |
| Pickup(i, k) | record pickup time; n_trip += 1 | Dropoff(i, k) | trip time T ~ Lognormal(trip_mean, trip_sd), base mean 10 min and sd 4 min (D-2) | always |
| Dropoff(i, k) | served += 1; n_trip −= 1; n_system −= 1; driver k moves to the rider's destination; if Q = 0, add k to F | Assign(j, k), j = head of the waiting list | 0 | Q > 0 (then Q −= 1) |
| | | *cancels* Abandon(j) | immediate | Q > 0 |
| Abandon(i) | Q −= 1; n_system −= 1; abandoned += 1; remove i from the list | none | | |
| End (t = 480 min) | stop the run (`env.run(until=480)`; arrivals stop with it) and collect statistics | none | | |

The condition Q > 0 on the edge Dropoff → Assign means: a request is waiting, so the driver who just finished takes the head of the list at once (delay 0) and never becomes free. If Q = 0 there is no edge to follow; the driver simply joins F.

### 2.4 The cancelling edge

A rider i who finds no free driver gets an Abandon(i) event scheduled at time `now + patience`. If a driver becomes free before that time, the Dropoff event assigns that driver to the head of the list, rider j, and rider j will no longer abandon. The Abandon(j) event that is already waiting in the future event list must therefore not take effect. This is the dashed edge Dropoff → Abandon: it cancels the pending Abandon event of the head-of-queue rider. Without it, the model would count the same rider both as served and as abandoned. A rider who is not at the head of the list keeps their own Abandon event, because only the head of the list is taken at a Dropoff.

### 2.5 Mapping from the event graph to the SimPy code

SimPy is process-based: instead of one handler per event, generator functions `yield` the time they wait for. The events of the graph appear as the points between two `yield`s.

| Event graph element | SimPy construct |
|---|---|
| Run | start of `run_replication()`: create the environment, `Q = 0`, free drivers at random positions, start the arrival process, call `env.run(until=480)` |
| Arrival and the self-loop with delay t_a | `arrival_process()` generator: `yield env.timeout(t_a)` in a loop, and each loop turn starts one `request_process(i)` |
| Arrival → Assign (\|F\| > 0) | in `request_process(i)`: if a driver is free, the request is matched at once, with no waiting |
| Arrival → Abandon (\|F\| = 0) | in `request_process(i)`: the request joins the waiting list and waits with `yield got \| env.timeout(patience)` (the "or" of two events, as in the Bank Renege example); `got` is the event "a driver was handed to this rider" |
| Assign → Pickup, Pickup → Dropoff | in `driver_service(i, k)`: `yield env.timeout(pickup_time)`, then `yield env.timeout(trip_time)` |
| Dropoff → Assign (Q > 0) | at the end of `driver_service`, the driver is released: `release()` hands driver k to the head of the waiting list (it triggers that request's `got` event) |
| Dropoff, Q = 0 | `release()` puts driver k back into the set of free drivers F |
| Abandon | the branch of `request_process` where the patience timeout fired first and `got` was not triggered: remove the request from the list, `abandoned += 1` |
| Cancelling edge Dropoff ⇢ Abandon | when `got` fires first, the patience timeout is simply ignored; the branch for abandonment is never entered |
| End | `env.run(until=480)` stops the simulation; statistics are collected after it |
