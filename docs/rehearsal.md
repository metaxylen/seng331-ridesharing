# Rehearsal pack: talking points, timing, Q&A and fallback plan

For the T6.3 rehearsals and the demo (21-22 or 28-29 Dec 2026, slot not yet known). It condenses `slides/demo_script.md` and the speaker notes of the deck `slides/SENG331_RideSharing.html` (press P in the deck for the notes). Every number comes from committed results (`results/summary.json`, `results/*_summary.csv`, `results/verification.json`) and matches the slides. If a number here and a slide ever differ, the slide and the results file win: fix this file.

Speakers: **Alparslan** (A), **Doruk** (D), **Yiğit Burak** (Y).

## 1. Timing at a glance

12 minutes, 15 slides. "Ends at" is the timekeeper's checkpoint. If we are more than 30 s late at a checkpoint, the next speaker uses the short version (first sentence of each point).

| Slide | Title | Speaker | Time | Ends at |
|---|---|---|---|---|
| 1 | Title | A | 0:30 | 0:30 |
| 2 | The problem | Y | 0:45 | 1:15 |
| 3 | Key modeling assumptions | Y | 0:40 | 1:55 |
| 4 | Event graph | Y | 0:40 | 2:35 |
| 5 | SimPy design | A | 0:45 | 3:20 |
| 6 | Input modeling | D | 0:40 | 4:00 |
| 7 | Verification and validation | A | 0:50 | 4:50 |
| 8 | One replication: Q(t) and B(t) | A | 0:50 | 5:40 |
| 9 | Output analysis: how many replications? | D | 1:20 | 7:00 |
| 10 | Factorial experiment | D | 0:50 | 7:50 |
| 11 | How many drivers do we need? | D | 0:45 | 8:35 |
| 12 | Dispatch policy: nearest vs. random | D | 0:40 | 9:15 |
| 13 | Live replay (bonus) + live demo | Y | 1:45 | 11:00 |
| 14 | Conclusions | A | 0:45 | 11:45 |
| 15 | Thank you / questions | all | 0:15 | 12:00 |

| Section | Slides | Who | Speaking time |
|---|---|---|---|
| Problem and event graph | 2-4 | Y | 2:05 |
| SimPy design, V&V, single run | 5, 7, 8 | A | 2:25 |
| Input modeling, output analysis, experiments | 6, 9-12 | D | 4:15 |
| Live replay and demo | 13 | Y | 1:45 |
| Open and close | 1, 14, 15 | A (+ all) | 1:30 |

Rehearsal rule: run 1 is timed on any machine, run 2 on the demo laptop with the real projector setup. After run 1, correct the "Ends at" column in `slides/demo_script.md` with the real times.

## 2. Slide-by-slide talking points

**Slide 1, title (A, 0:30).** Say the three names, the course and the project in one sentence: a SimPy discrete-event simulation of ride dispatch in one city zone. Say what the 12 minutes cover: model, checks, experiments, live replay. Handover: "Yiğit Burak starts with the problem."

**Slide 2, the problem (Y, 0:45).**
- One zone, one 8-hour shift. A free driver is matched at once; otherwise the request waits in one FIFO list and the rider may lose patience and leave.
- Base case: 30 drivers, a request every 30 s, trips 10 min on average, patience 5 min.
- The questions: rider wait, abandonment, utilization, and what fleet size, dispatch policy and demand change.

**Slide 3, key modeling assumptions (Y, 0:40).**
- Every decision is written down (D-1 to D-15 in `docs/decisions.md` and notebook section 1).
- The key one is D-3: the city is a unit square and the pickup time grows with distance (2 to 8 min, the PDF range). Without positions, "nearest" and "random" would be the same policy.

**Slide 4, event graph (Y, 0:40).**
- Events are nodes, an edge means "schedules". Arrival schedules the next arrival.
- A pickup leads to a drop-off, and the drop-off frees the driver for the head of the list.
- The cancelling edge: when a driver is assigned, the rider's abandon event is cancelled.
- Handover: "Alparslan shows how this graph became SimPy code."

**Slide 5, SimPy design (A, 0:45).**
- One process per rider and one per driver trip.
- The race `got | timeout(patience)` is the cancelling edge.
- A release pops the list and triggers the rider in the same step, so a timeout at the same instant does not count as an abandonment.
- Handover: "Doruk explains the random inputs."

**Slide 6, input modeling (D, 0:40).**
- Arrivals exponential with mean 0.5 min. Trips lognormal (mean 10, sd 4), converted to the underlying normal's mu and sigma first; 100,000 draws give 10.01 and 4.00.
- Pickup time from the distance (D-3).
- Six random streams per replication, so every configuration sees the same riders (CRN).
- Handover: "Alparslan shows how we checked the model."

**Slide 7, verification and validation (A, 0:50).**
- V1 to V6 are the verification checks (request balance, reproducibility, no idle driver while someone waits, extreme patience, no-load case, CRN). All pass.
- Little's law holds within 0.14 % (L = 26.76 against lambda W = 26.80).
- Erlang-C: an M/M/5 special case gives Wq 2.81 against the exact 2.77 min (1.4 %).

**Slide 8, one replication (A, 0:50).**
- Replication 0: Q(t) is zero most of the time with short bursts. B(t) climbs to about 30 in the first 15 minutes and then stays between about 12 and 30.
- One run is one random draw, which is why we need replications. Handover: "Doruk: how many replications?"

**Slide 9, output analysis (D, 1:20).**
- Headline measure: Law's d(n), the average delay over all finished riders, zeros and abandoners included.
- Pilot n = 10 gives 0.180 +/- 0.037 min. We chose beta = 0.02 min, about 10 % of the pilot mean.
- The formula's n* = 28 is not enough, because the pilot underestimated the variance. The sequential procedure stops at n = 60 with 0.209 +/- 0.019.
- The same procedure gives 175 replications for the factorial and 193 for the sweep.

**Slide 10, factorial experiment (D, 0:50).**
- 2^3 design (drivers 20/30, policy random/nearest, demand x0.8/x1.2), 175 replications per point, CRN.
- Fleet size (-1.03 min going from 20 to 30 drivers) and demand (+0.95 min going from x0.8 to x1.2) are the big levers and pull in opposite directions.
- Policy barely moves d(n) (-0.04 min) but cuts the rider wait by 0.45 min.

**Slide 11, how many drivers (D, 0:45).** With nearest dispatch, 30 drivers just meet our target (at most 5 % abandonment and d(n) below 0.25 min). With random dispatch, 35 drivers are needed.

**Slide 12, dispatch policy (D, 0:40).** Nearest is never worse. At 30 drivers rider wait goes from 4.24 to 3.51 min and abandonment from 6.1 % to 4.4 %. Handover: "Yiğit Burak makes this visible."

**Slide 13, live replay (Y, 1:45).** About 55 s of slide text, then the demo (section 5 below). The replay shows the event log of replication 0; it does not run its own simulation. Colours: grey free driver, amber driving to a pickup, white carrying a rider, red ring a waiting rider whose ring shrinks with their patience. Same riders on both maps; only the dispatch rule differs. Handover: "Alparslan sums up."

**Slide 14, conclusions (A, 0:45).**
- The model is checked. The base case is busy but stable: utilization 84 %, rider wait 3.5 min, d(n) 0.21 min, abandonment 4.4 %.
- Answers: 30 drivers with nearest dispatch, 35 with random; always send the nearest free driver.
- Limits: a unit-square city, constant demand, assumed distributions.

**Slide 15, questions (all, 0:15).** "Thank you, we are happy to take questions." All three stand at the front. Whoever presented the topic answers first.

## 3. Likely RA questions and crisp answers

Rule: the person who presented that part answers; the others add at most one sentence. Say the number first, the reason second.

**Q1. Why a geometry model if the PDF says pickup is uniform(2, 8)? (Y)**
The PDF calls it an "approximate distance". Without positions, nearest and random would be the same model, so the policy factor would be meaningless. We put riders and drivers in a unit square and map distance linearly into the same 2 to 8 minutes (D-3). We also ran the literal PDF model (D-4): it is more congested, d(n) 0.412 against 0.210 min, abandonment 8.5 % against 4.4 %.

**Q2. What is the cancelling edge in your event graph? (Y)**
When a request joins the waiting list, an Abandon event is scheduled after the rider's patience. If a driver is assigned first, that event must not happen, so the Dropoff-to-Assign step cancels it (dashed edge). In SimPy it is the race `got | timeout(patience)`; afterwards we check `got.triggered`. A tie at the same instant counts as served.

**Q3. Why common random numbers? (D)**
We compare configurations. With CRN every configuration sees the same riders, so the measured difference comes from the configuration, not from different random riders, and its variance is smaller. Each replication has six streams and every rider attribute is drawn at arrival (D-12). V6 checks it: 890 requests in 3 changed configurations were identical.

**Q4. How did you pick beta and the number of replications? (D)**
Pilot n0 = 10 gave 0.180 +/- 0.037 min, so beta = 0.02 min (about 10 % of the mean, D-13). Law's formula gives n* = 28, but at 28 the half-width is still 0.028, because the pilot sd (0.051) underestimated the true one (0.073 at n = 60). So we add replications, re-estimate the variance each time and stop when the half-width is at most beta: n = 60 for the base case (0.209 +/- 0.019), 175 per point for the factorial, 193 for the sweep. Intervals are 95 % Student t with n-1 degrees of freedom.

**Q5. Why is nearest better, and when does it stop mattering? (D)**
A shorter pickup drive means the rider is picked up sooner and the driver is free sooner: at 30 drivers rider wait 4.24 to 3.51 min, abandonment 6.1 % to 4.4 %. A choice exists only when at least two drivers are free (D-6): when all are busy, the freed driver takes the head of the FIFO list whatever the policy. So the effect on d(n) is small (-0.04 min) and it fades with a large fleet (at 40 drivers abandonment is 0.1 % against 0.2 %).

**Q6. What is the difference between busy and trip-only utilization? (A)**
Busy runs from assignment to drop-off: pickup drive plus trip, 84.4 % (+/- 0.7). Trip-only counts only time with a rider on board, 62.4 % (+/- 0.4). The gap is the time driving to pickups. The PDF says "busy with trips", so we report both (D-10). Both are divided by the number of drivers N, not by the number of trips.

**Q7. Why a terminating simulation and not steady state? (A)**
A shift has a real start and end, so each replication is one 480-minute shift that starts empty with all drivers free (D-11). No warm-up debate. The price is a start-up bias: B(t) reaches the fleet size in about 15 minutes, and over 480 minutes the average queue length is about 14 % below its long-run value, while the number in the system and the utilization are about 2 % below. Sections 6 and 10.2 of the notebook say so. For the Erlang-C check, where theory is steady state, we used long runs after a warm-up.

**Q8. How did you validate the model? (A)**
Eight checks, all pass. V1 to V6 verify the logic. Little's law holds within 0.14 % (L = 26.76 against lambda W = 26.80). Erlang-C: with exponential trips and zero pickup the model is an M/M/5 queue with an exact formula; 20 long replications give Wq 2.81 against 2.77 min (1.4 % error).

**Q9. How do you know the code is correct and reproducible? What does your CI do? (A)**
181 tests (pytest) cover distributions, geometry, model, statistics, analysis, plots and the notebook build. GitHub Actions runs `ruff check` and the full `pytest` on every pull request and push to `main`. Nothing reaches `main` without a passing run and a teammate's approval. The notebook is generated by `tools/build_notebook.py` from the tested module, then executed top to bottom from a fresh clone. Seeds are fixed (`SeedSequence([seed, replication])`), so every number can be reproduced.

**Q10. Is the animation a separate simulation? Where does it come from? (Y)**
No. It replays the event log of replication 0 of the real model (and, for the side-by-side version, the same riders under both policies via CRN). Nothing is re-simulated on stage, which is why it cannot disagree with the tables. The figures at the end of the replay (28 against 47 abandonments, rider wait 3.60 against 4.30 min) are for that single shift; the 193-replication averages are on slide 12.

Spare short answers (if asked):
- Why 95 %? Course lets us choose; it is the usual level and D-13 fixes it for every interval.
- Why is d(n) the headline and not the served-only delay? The served-only average ignores abandoners and can look better when the system is worse (D-15).
- Why exponential patience? The PDF gives only an average patience (3 to 8 min); an exponential keeps one parameter. Doruk's patience-mean sweep over 3 to 8 min (notebook section 8) varies exactly that parameter.

## 4. Demo-failure fallback plan

Decide in 5 seconds; never debug on stage. Do not re-execute any notebook cell. The backup kit is `dist/demo-kit-<date>.zip` (built by `scripts/make_demo_kit.py`; instructions in its `README-OFFLINE.md`). Unzip it to the laptop's disk the day before.

| What fails | Detected by | Do this (who) |
|---|---|---|
| Replay on slide 13 does not react | no motion after the click and space | Alt+Tab to the replay tab opened before the start; if that fails too, play `figures/replay_demo.mp4` (Y) |
| Deck stutters (projector, 3D scene) | jerky motion | Press M in the deck (motion off); say the speaker notes as usual (current speaker) |
| Browser or deck will not open | blank or error | Open `slides/SENG331_RideSharing.pdf`; slide 13 is a still, show the video and GIF instead (A) |
| Laptop fails or the projector rejects it | no image | Present the PDF from any teammate's laptop; videos and GIFs from the USB stick (A) |
| No internet or Wi-Fi | no connection | Nothing changes: the deck, replay and notebook HTML need no network |
| RA asks for a number we do not have in mind | question | Open `SENG331_RideSharing.html` (notebook as a web page), or `results/summary.json` (D for statistics, A for model) |
| RA asks to run the code | question | "The notebook is executed and its outputs are embedded; a full run takes minutes." Show the SimPy code in notebook sections 4 and 5 (A) |
| A speaker is missing | day of the demo | The other two split the slides: A takes 1-5 and 14-15, D takes 6-12 (the notes are in the deck), Y takes 13 (Y or A) |
| Running late | timekeeper behind by more than 30 s at a checkpoint | Next speaker switches to the short version; Y shortens slide 13 to the 50-s demo only |
| Running very late (over 12:30 at slide 13) | timekeeper | Skip the live demo, show `animation_policy_compare.gif` for 15 s, go to slide 14 |

Before the slot, once per member (T6.3): laptop on power and charged, notifications off, kit unzipped on local disk, deck opened in Chrome and the replay tab opened and paused, notebook HTML opened at section 9, `replay_demo.mp4` ready in a player, USB stick with the zip in a pocket.
