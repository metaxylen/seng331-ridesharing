# Demo script: Ride-Sharing Dispatch in a City Zone

12 minutes, 15 slides, three speakers. The full text for each slide is in the speaker notes of the deck `slides/SENG331_RideSharing.html` (press P for the presenter window). This script adds the timing, the handovers, the live-demo steps and short answers to the questions we expect (the Q&A list in `PLAN.md` section 11).

Every number below comes from the committed results (`results/summary.json`, `results/*_summary.csv`) and matches the slides.

## Before we start (5 minutes before our slot)

- Laptop on power, notifications off, screen mirrored to the projector, font size readable from the back.
- Open `slides/SENG331_RideSharing.html` in Chrome, press F for full screen on the projector and P for the presenter window on the laptop (notes, speaker, timer; T restarts the timer). Start on slide 1. The city behind the slides is replication 0 replayed from its event log; M switches all motion off (camera moves, count-ups) if the projector stutters, and the deck also stays still when the laptop asks for reduced motion.
- Open `figures/replay.html` in a browser tab (Chrome, Edge or Firefox; it needs no internet and no Python). Leave it at minute 0, paused.
- Open the **executed** notebook `SENG331_RideSharing.ipynb` (Jupyter or VS Code) and scroll to section 9. Do not re-run it: the outputs, both GIFs and the replay are already embedded, and a rerun takes minutes.
- Keep `figures/replay_demo.mp4` (a 63-second recording of the replay) ready in a video player, as a backup for the live demo.
- One person keeps the time with the checkpoints in the table below.
- The backup kit (T6.4) is on a USB stick: the executed notebook, `figures/replay.html`, `figures/replay_demo.mp4`, both GIFs and the slides as PDF.

## Timeline

"Ends at" is the checkpoint for the timekeeper. If we are more than 30 s late at a checkpoint, the next speaker uses the short version of their slide (the first sentence of each bullet group below).

| Slide | Title | Speaker | Time | Ends at |
|---|---|---|---|---|
| 1 | Title | Alparslan | 0:30 | 0:30 |
| 2 | The problem | Yiğit Burak | 0:45 | 1:15 |
| 3 | Key modeling assumptions | Yiğit Burak | 0:40 | 1:55 |
| 4 | Event graph | Yiğit Burak | 0:40 | 2:35 |
| 5 | SimPy design | Alparslan | 0:45 | 3:20 |
| 6 | Input modeling | Doruk | 0:40 | 4:00 |
| 7 | Verification and validation | Alparslan | 0:50 | 4:50 |
| 8 | One replication: Q(t) and B(t) | Alparslan | 0:50 | 5:40 |
| 9 | Output analysis: how many replications? | Doruk | 1:20 | 7:00 |
| 10 | Factorial experiment | Doruk | 0:50 | 7:50 |
| 11 | How many drivers do we need? | Doruk | 0:45 | 8:35 |
| 12 | Dispatch policy: nearest vs. random | Doruk | 0:40 | 9:15 |
| 13 | Live replay (bonus) + live demo | Yiğit Burak | 1:45 | 11:00 |
| 14 | Conclusions | Alparslan | 0:45 | 11:45 |
| 15 | Thank you / questions | all | 0:15 | 12:00 |

At a normal pace (about 140 words a minute), the speaker notes take about 9.5 minutes. The rest is for the live demo on slide 13 and the handovers.

## Who says what

Each speaker says the speaker notes of their own slides. The points below are the ones that must not be dropped, even in the short version.

**Slide 1: Alparslan.** Introduces all three names (Alparslan Kılınç 220205001, Doruk Bayram Kılıç 230205038, Yiğit Burak Çetin 230204005; they are on slides 1 and 15), the course and the project: a SimPy discrete-event simulation of ride dispatch in one city zone. Says what the 12 minutes cover. *Handover:* "Yiğit Burak starts with the problem."

**Slides 2-4: Yiğit Burak.**
- **Slide 2:** one zone, one 8-hour shift. A free driver is matched at once; otherwise the request waits in one FIFO list, and the rider may lose patience and leave. Base case: 30 drivers, a request every 30 s, trips 10 min on average, patience 5 min. The questions are wait, abandonment, utilization, and the effect of fleet size, policy and demand.
- **Slide 3:** every decision is written down in notebook section 1 (D-1 ... D-15). The key one is D-3, shown as "the key decision": the city is a unit square and the pickup time grows with distance (2 to 8 min). Without positions, "nearest" and "random" would be the same policy.
- **Slide 4:** events are nodes, and an edge means "schedules". Arrival schedules the next arrival. A pickup leads to a drop-off, and the drop-off frees the driver for the head of the list. The cancelling edge: when a driver is assigned, the rider's abandon event is cancelled. *Handover:* "Alparslan shows how this graph became SimPy code."

**Slide 5: Alparslan.** One process per rider and one per driver trip. The race `got | timeout(patience)` is the cancelling edge. A release pops the list and triggers the rider in the same step, so a timeout at the same instant does not count as an abandonment. *Handover:* "Doruk explains the random inputs."

**Slide 6: Doruk.**
- Arrivals are exponential with a mean of 0.5 min. Trips are lognormal (mean 10, sd 4), converted to the normal's μ and σ first; 100,000 draws give 10.01 / 4.00.
- The pickup time comes from the distance.
- There are six random streams per replication, so every configuration sees the same riders (CRN).

*Handover:* "Alparslan shows how we checked the model."

**Slides 7-8: Alparslan.**
- **Slide 7:** V1 to V6 are verification and all pass. Little's law holds within 0.14 %. Erlang-C: an M/M/5 special case gives Wq 2.81 against 2.77 min (1.4 %).
- **Slide 8:** replication 0. Q(t) is zero most of the time with short bursts. B(t) climbs to about 30 in the first 15 minutes and then stays between about 12 and 30. One run is one random draw, which is why we need replications. *Handover:* "Doruk: how many replications?"

**Slides 9-12: Doruk.**
- **Slide 9:** the headline measure is Law's d(n).
  - The pilot with n = 10 gives 0.180 ± 0.037 min. We chose β = 0.02 min, about 10 % of the pilot mean.
  - The formula's n* = 28 is not enough, because the pilot underestimated the variance.
  - The sequential procedure stops at n = 60 with 0.209 ± 0.019. The same procedure gives 175 replications for the factorial and 193 for the sweep.
- **Slide 10:** a 2³ design with 175 replications per point. Fleet size and demand are the big levers and pull in opposite directions. The policy barely moves d(n) (-0.04 min), but it cuts the rider wait by 0.45 min.
- **Slide 11:** with the nearest policy, 30 drivers just meet our target (at most 5 % abandonment and d(n) < 0.25 min). With random dispatch, 35 drivers are needed.
- **Slide 12:** nearest is never worse. At 30 drivers the rider wait goes from 4.24 to 3.51 min and abandonment from 6.1 % to 4.4 %. *Handover:* "Yiğit Burak makes this visible."

**Slide 13: Yiğit Burak (live demo, below).** The replay shows the event log of replication 0; it does not run its own simulation. Colours: grey is a free driver, amber drives to a pickup (the line joins it to its rider), white carries a rider, and a red ring is a waiting rider whose ring shrinks with their patience. Same riders on both maps; only the dispatch rule differs. *Handover:* "Alparslan sums up."

**Slides 14-15: Alparslan.**
- **Slide 14:** the model is checked. The base case is busy but stable: utilization 84 %, rider wait 3.5 min, d(n) 0.21 min, 4.4 % abandonment. The answers: 30 drivers with nearest dispatch, 35 with random; always send the nearest free driver. Limits: a unit-square city, constant demand, and assumed distributions.
- **Slide 15:** "Thank you, we are happy to take questions." All three stand at the front.

## Live demo (slide 13, about 50 s of the 1:45)

Slide 13 fills the screen with the live replay (`figures/replay3d.html` when it was in the repository at build time, else `figures/replay.html`), so no tab switch is needed. The slide title fades out after 4 s. The separate replay tab opened before the start is the fallback.

1. Say the slide text first (about 55 s), then: "Let me show it running."
2. Click once inside the replay on the slide (the keys then go to the replay, not to the deck).
3. Press **3** (16x), then **space** to play. "Random dispatch on the left, nearest on the right. Same riders, same times, same places."
4. While it runs (about 30 s for the 8-hour shift): point at the long amber lines on the left and the short ones on the right. "With random dispatch a free driver may be across town, so the drive to the rider is long."
5. When the clock reaches minute 480, read the nearest panel: **19 fewer abandonments** (28 against 47) and a mean rider wait **0.70 min shorter** (3.60 against 4.30 min). "This is one shift, replication 0."
6. Scroll down inside the replay to **Results at a glance**: "Over 193 replications the rider wait drops from 4.24 to 3.51 min and abandonment from 6.1 % to 4.4 %. Random dispatch needs 35 drivers to meet our target; nearest needs 30."
7. Click the thin dark margin left or right of the replay to give the keys back to the deck, then press the right arrow for slide 14 (about 10 s).

Keys in the replay: space plays and pauses, 1 / 2 / 3 set 1x / 4x / 16x, the arrow keys jump 5 minutes, and the strip under the controls is the number of waiting riders over the shift (grey random, amber nearest).

**If something fails:**
- The replay on the slide does not react: Alt+Tab to the replay tab opened before the start, or play `figures/replay_demo.mp4`.
- The notebook is needed for a question: section 9 has both GIFs and the same replay embedded.
- The laptop fails: use the PDF slides (slide 13 is a still there) and `figures/replay_demo.mp4` from the USB stick.
- Do not re-execute any cell on stage.

## Q&A: short answers

Each answer is given by the person who presented that part; the others may add one sentence.

**1. Why a geometry model if the PDF says uniform pickup? (Yiğit Burak)**
The PDF gives pickup ~ U(2, 8) and calls it an "approximate distance". Without positions the policy cannot matter: "nearest" and "random" would give the same model. So we put riders and drivers in a unit square and map the distance linearly into the same 2 to 8 minutes (D-3).

We also ran the literal PDF model (D-4, 84 replications each). It is more congested: d(n) is 0.412 min instead of 0.210, abandonment 8.5 % instead of 4.4 %, and busy utilization 90.0 % instead of 84.4 %. Its mean pickup is 5 min, while our geometry gives shorter pickups.

**2. What does the cancelling edge mean? (Yiğit Burak)**
When a request joins the waiting list, an abandon event is scheduled after the rider's patience time. If a driver is assigned first, that abandon event must not happen, so the assignment cancels it. That is the dashed edge in the event graph.

In SimPy it is the race `got | timeout(patience)`: after it, we check whether `got` was triggered. A release pops the list and triggers the rider in the same step, so a tie at the same instant counts as served (pitfall 4).

**3. Why CRN? (Doruk)**
We compare configurations: two policies, two fleet sizes, two demand levels. With common random numbers, every configuration sees exactly the same riders. Each replication has six random streams, and every rider attribute is drawn when the request arrives (D-12). The difference we measure therefore comes from the configuration, not from different random riders, and its variance is smaller.

V6 checks this on 890 requests in 3 changed configurations. The animation cell checks it on 120 requests.

**4. How did you pick β and n? (Doruk)**
- **β:** We ran a pilot with n = 10, which gave d(n) = 0.180 ± 0.037 min. We chose an absolute β = 0.02 min, about 10 % of the pilot mean (D-13).
- **Why not n* = 28:** Law's formula gives n* = 28, but at 28 replications the half-width is still 0.028. The pilot's standard deviation (0.051) underestimated the true one (0.073 at n = 60).
- **Sequential procedure:** We add replications, re-estimate the variance each time, and stop when the half-width is at most β. The base case stops at n = 60 (0.209 ± 0.019). The factorial needs 175 replications per point and the sweep 193.

**5. Why is "nearest" better, and when does it stop mattering? (Doruk)**
- **Why it is better:** The nearest driver means a shorter pickup drive, so riders are picked up sooner and drivers are free again sooner. At 30 drivers the rider wait drops from 4.24 to 3.51 min and abandonment from 6.1 % to 4.4 %.
- **When it stops mattering:** A choice only exists when at least two drivers are free (D-6). When all drivers are busy, the freed driver takes the head of the FIFO list whatever the policy. That is why the policy barely changes d(n) (-0.04 min in the factorial).
- **Fleet size:** The effect also fades with a very large fleet, where nobody waits under either policy. At 40 drivers abandonment is 0.1 % with nearest and 0.2 % with random.

**6. What is the difference between busy and trip-only utilization? (Alparslan)**
- A driver is **busy** from assignment to drop-off: the pickup drive plus the trip. The base case gives 84.4 % (± 0.7, n = 60).
- **Trip-only** counts only the time with a rider on board: 62.4 % (± 0.4).
- The gap is the time spent driving to pickups. We report both, because the PDF says "busy with trips" (D-10). Both are divided by the number of drivers N, not by the number of trips (pitfall 5).

**7. Why terminating and not steady state? (Alparslan)**
A shift has a real start and end, so each replication is one 480-minute shift that starts empty with all drivers free (D-11). This avoids a warm-up debate and matches how the service runs.

The price is a start-up bias that differs by measure. B(t) reaches the fleet size in about 15 minutes, and the number in the system is within 5 % of its long-run level after about 75 minutes (Figure 21). Over 480 minutes the average queue length is about 14 % below its long-run value (0.42 against 0.49), while the average number in the system and the utilization are only about 2 % below; sections 6 and 10.2 say this. For the Erlang-C check, where theory is steady state, we used long replications after a warm-up.

**8. How did you validate the model (Erlang-C)? (Alparslan)**
- **Erlang-C:** With exponential trips and zero pickup time, our model becomes an M/M/5 queue, which has an exact formula. Over 20 long replications after a warm-up, the simulated queue delay is 2.81 min against the exact 2.77 min, a 1.4 % error.
- **Little's law:** It also holds in the base case: L = 26.76 against λW = 26.80, a 0.14 % error.
- **Verification:** Together with the verification checks V1 to V6, all eight pass.

## Open points

- The timing is an estimate from the speaker notes. The real check is the timed run-through at the T6.3 rehearsals; adjust the "Ends at" column after the first one.
