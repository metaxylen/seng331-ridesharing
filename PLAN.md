# SENG 331 Term Project Plan: Ride-Sharing Dispatch in a City Zone

> **Single source of truth.** The **Status Board** (section 1) is the only place where task status lives. Every person and every AI agent working in this repo reads it before starting work and updates it when claiming, submitting or finishing a task. The rules for doing that are in section 2 and in `AGENTS.md`. Never mark a task in two places.

**Team:** Alparslan (A, lead + integrator + reviewer), Doruk (D, GitHub `DorukSanchezz`), Yiğit Burak (Y, GitHub `yigitbc`).
**Course deliverable:** one Jupyter notebook (event graph + SimPy code + explanations + results), a class presentation, 10% bonus for an animation.
**Project:** Project 9 in `SENG 331 - Fall2026-Term Project Description.pdf` (pages 9-10).

---

## 0. At a glance

| Item | Value |
|---|---|
| Delivery | **Wed 16 Dec 2026** (the PDF says "16 December 2025"; the demo weekdays only match the 2026 calendar, so 2025 is a typo. Confirm with the RAs, task T0.1) |
| Demo slots | Mon-Tue 21-22 Dec 2026 or Mon-Tue 28-29 Dec 2026 (class hours) |
| Days left from plan date (25 Nov 2026) | 21 days to delivery |
| Language / libs | Python 3.12, SimPy 4.1.2, NumPy, SciPy, pandas, Matplotlib, Jupyter, nbformat, pytest |
| Time unit | **minutes everywhere** (input 45 s is written as 0.75 min) |
| Code layout | Code lives in `src/ridesim/*.py` (tested, reviewable, no notebook merge conflicts). The final notebook is **generated** by `tools/build_notebook.py`, which inlines the module source into code cells, so the notebook still "includes the SimPy code" as the course requires |
| Merge rule | Code reaches `main` only through a pull request that Alparslan approved and CI passed. `PLAN.md` status-only edits are pushed straight to `main` (section 2) |

### What the course requires (checklist, from the PDF page 1-2)
- [x] R1 Event graph of the problem
- [x] R2 Discrete-event program in Python + SimPy
- [x] R3 Jupyter notebook with comments and explanations, containing **both** the event graph and the SimPy code
- [ ] R4 Presentation of the design (event graph) and the implementation in class
- [x] R5 Average delay in each queue
- [x] R6 Average time in system
- [x] R7 Time-average number in each queue
- [x] R8 Time-average number in system
- [x] R9 Server utilization for each service point
- [x] R10 B(t) plot for each service point
- [x] R11 Q(t) plot for each queue
- [x] R12 Multiple replications with an initial estimate, confidence intervals for the average delay in every queue (we use 95%)
- [x] R13 Number of replications needed for an error margin β, and the adjusted confidence intervals
- [x] R14 Impact of selected factors on key outcomes
- [x] R15 Project-specific outputs: average rider waiting time (request to pickup or abandonment), abandonment rate, driver utilization (busy with trips), time-average number of waiting requests
- [x] R16 Project-specific factors: number of drivers (20, 30), dispatch policy (nearest vs random free driver), demand level (arrival rate × 0.8, × 1.2)
- [x] R17 (bonus +10%) 2D animation of the simulation
- [ ] R18 Group and project title sent by e-mail to the RAs, instructor in CC

Each requirement maps to tasks in the Status Board column "Covers".

---

## 1. Status Board

Allowed status values (exact spelling, so agents can parse them):
`TODO` · `IN PROGRESS (Name, YYYY-MM-DD)` · `REVIEW (PR #n)` · `DONE (Name, YYYY-MM-DD, PR #n or commit sha)` · `BLOCKED (reason)`

| ID | Task | Owner | Depends on | Due | Covers | Status |
|---|---|---|---|---|---|---|
| T0.1 | Send group + project title e-mail to both RAs, instructor in CC; ask to confirm the 2026 dates and the submission channel | A | - | Nov 26 | R18 | TODO |
| T0.2 | Create private GitHub repo, add D and Y, push this scaffold | A | - | Nov 26 | - | DONE (Alparslan, 2026-11-25, invites accepted) |
| T0.3 | Repo scaffold: `requirements.txt`, `pytest.ini`, `.gitignore`, CI workflow, status-guard workflow, `CODEOWNERS`, PR template, `nbstripout`, `docs/decisions.md`, `team/` folder | A | T0.2 | Nov 26 | - | DONE (Alparslan, 2026-11-25, PR #2) |
| T0.4A | Alparslan local setup check (clone, venv, `pytest` green, git identity, agent reads `AGENTS.md`) | A | T0.3 | Nov 27 | - | DONE (Alparslan, 2026-11-25, PR #2, PR #7) |
| T0.4D | Doruk local setup check (same steps) | D | T0.3 | Nov 27 | - | DONE (Doruk, 2026-12-06, PR #11) |
| T0.4Y | Yiğit Burak local setup check (same steps) | Y | T0.3 | Nov 27 | - | DONE (Yiğit Burak, 2026-11-30, PR #9) |
| T1.1 | Write interface stubs in `src/ridesim/` exactly as in section 6 (signatures, dataclasses, `NotImplementedError` bodies) + `config.py` complete | A | T0.3 | Nov 27 | - | DONE (Alparslan, 2026-11-25, PR #2) |
| T1.2 | Event graph v1: `docs/event_graph/event_graph.drawio` + exported `event_graph.png` + `event_graph.dot` (Graphviz) | Y | T0.4Y | Nov 29 | R1 | DONE (Alparslan, 2026-11-25, PR #1) |
| T1.3 | Review event graph against section 5 and the model; request fixes | A | T1.2 | Nov 30 | R1 | DONE (Alparslan, 2026-11-25, PR #1) |
| T1.4 | Input modeling write-up `notebook/sections/03_input_modeling.md` (parameter table, lognormal conversion, geometry calibration) | D | T2.1, T2.2 | Dec 2 | R2 | DONE (Alparslan, 2026-11-25, PR #4) |
| T2.1 | `distributions.py`: `InputStreams`, `lognormal_params` + tests | D | T1.1 | Nov 30 | R2 | DONE (Alparslan, 2026-11-25, PR #2) |
| T2.2 | `geometry.py`: distance, pickup time, nearest/random selection + tests | D | T1.1 | Dec 1 | R2, R16 | DONE (Alparslan, 2026-11-25, PR #2) |
| T2.3 | `model.py`: SimPy model (arrivals, patience/abandonment, dispatcher, driver service, traces, event log) | A | T1.1, T2.1(stub), T2.2(stub) | Dec 4 | R2, R15 | DONE (Alparslan, 2026-11-25, PR #2) |
| T2.4 | `stats.py`: time-weighted averages + `summarize()` + tests | A | T1.1 | Dec 3 | R5-R9, R15 | DONE (Alparslan, 2026-11-25, PR #2) |
| T2.5 | Verification and validation tests V1-V8 (section 8), including an `erlang_c()` helper in `tests/` for V8 | A | T2.3, T2.4 | Dec 6 | R2 | DONE (Alparslan, 2026-11-25, PR #2) |
| T2.6 | `plots.py`: Q(t), B(t), L(t) step plots, histograms, CI plot, factorial plots + smoke tests (synthetic data only; real data comes in T4.2) | Y | T1.1 | Dec 4 | R10, R11 | DONE (Alparslan, 2026-11-25, PR #3) |
| T3.1 | `analysis.py`: `confidence_interval`, `required_replications` + tests against hand-computed values | D | T1.1 | Dec 3 | R12, R13 | DONE (Alparslan, 2026-11-25, PR #3) |
| T3.2 | `analysis.py`: `run_replications` (DataFrame, CSV export) | D | T2.3, T2.4, T3.1 | Dec 6 | R12 | DONE (Alparslan, 2026-11-25, PR #3) |
| T3.3 | `analysis.py`: `factorial_design`, `factorial_effects` + tests | D | T3.1 | Dec 6 | R14, R16 | DONE (Alparslan, 2026-11-25, PR #3) |
| T3.4 | Pilot study: n0 = 10 replications, choose β, compute n*, rerun, adjusted CIs; save `results/pilot_*.csv` | D | T3.2, T2.5 | Dec 8 | R12, R13 | DONE (Alparslan, 2026-11-25, PR #4) |
| T3.5 | Experiments: 2^3 full factorial with CRN, fleet-size sweep 15-40, patience sensitivity; save `results/exp_*.csv` | D | T3.3, T3.4 | Dec 10 | R14, R16 | DONE (Alparslan, 2026-11-25, PR #4) |
| T3.6 | Review all numbers (sanity table in section 8.3), sign off results | A | T3.5 | Dec 11 | R14 | DONE (Alparslan, 2026-11-25, PR #6) |
| T4.1 | `animation.py`: event-log replay animation (Matplotlib), GIF + inline HTML | Y | T1.1, T2.3(stub) | Dec 10 | R17 | DONE (Alparslan, 2026-11-25, PR #4) |
| T4.2 | `tools/make_figures.py`: regenerate every figure into `figures/` from `results/` | Y | T2.6, T3.5 | Dec 11 | R10, R11, R14 | DONE (Alparslan, 2026-11-25, PR #4) |
| T5.1A | Notebook text: sections 04, 05, 06 (implementation, V&V, single run) | A | T2.5 | Dec 12 | R3 | DONE (Alparslan, 2026-11-25, PR #4) |
| T5.1D | Notebook text: sections 07, 08 (replications/CI, experiments and interpretation) | D | T3.6, T4.2 | Dec 12 | R3, R14 | DONE (Alparslan, 2026-11-25, PR #4) |
| T5.1Y | Notebook text: sections 00, 01, 02, 09, 10, 11 (title, problem, event graph, animation, conclusions, references) | Y | T1.3, T4.1, T3.6 | Dec 12 | R3 | DONE (Alparslan, 2026-11-25, PR #1, PR #4) |
| T5.2 | `tools/build_notebook.py`: assemble `SENG331_RideSharing.ipynb` from section files + module source | A | T1.1 | Dec 9 | R3 | DONE (Alparslan, 2026-11-25, PR #4) |
| T5.3 | **Code freeze** (Dec 13) + fresh-clone execution check: `jupyter nbconvert --execute` runs top to bottom with no error | A | T5.1A, T5.1D, T5.1Y, T5.2, T4.1, T4.2, T3.6 | Dec 14 | R3 | DONE (Alparslan, 2026-12-13, PR #18) |
| T5.4 | Proofreading pass of the generated notebook (language, figure captions, units, every R-item visible); text fixes go into the section `.md` files | Y | T5.3 | Dec 15 (noon) | R3 | DONE (Yiğit Burak, 2026-12-14, PR #26) |
| T5.5 | Final rebuild + execute from a fresh clone after proofreading, export HTML, tag `v1.0-rc` | A | T5.4 | Dec 15 | R3 | DONE (Alparslan, 2026-12-16, PR #27) |
| T6.1 | Submit the notebook (+ HTML export + figures zip) through the channel confirmed in T0.1 | A | T5.5 | Dec 16 | R3 | TODO |
| T6.2Y | Slide deck skeleton + Yiğit Burak's slides (problem, event graph, animation) | Y | T5.3 | Dec 17 | R4 | DONE (Alparslan, 2026-11-25, PR #5) |
| T6.2A | Alparslan's slides (SimPy design, V&V, conclusion) in the shared deck | A | T6.2Y(stub) | Dec 18 | R4 | DONE (Alparslan, 2026-11-25, PR #5) |
| T6.2D | Doruk's slides (input modeling, output analysis, experiments) in the shared deck | D | T6.2Y(stub) | Dec 18 | R4 | DONE (Alparslan, 2026-11-25, PR #5) |
| T6.3A | Rehearsal attendance x2 + own Q&A answers (Alparslan) | A | T6.2A, T6.2D, T6.2Y | Dec 20 | R4 | TODO |
| T6.3D | Rehearsal attendance x2 + own Q&A answers (Doruk) | D | T6.2A, T6.2D, T6.2Y | Dec 20 | R4 | TODO |
| T6.3Y | Rehearsal attendance x2 + own Q&A answers (Yiğit Burak) | Y | T6.2A, T6.2D, T6.2Y | Dec 20 | R4 | TODO |
| T6.4 | Demo-day backup kit: offline notebook, pre-rendered GIF, PDF slides, laptop check (the deck redesign and the replay clip landed in #23 and #25; only the USB kit is open) | A | T6.2A, T6.2D, T6.2Y | Dec 20 | R4, R17 | IN PROGRESS (Alparslan, 2026-12-20) |
| T7.1D | Independent re-run and review: fresh clone, full pipeline (`run_experiments`, `make_figures`, `build_notebook`, execute), compare every headline number with the notebook, review `model.py` and `stats.py` line by line; write `docs/review_doruk.md` | D | T0.4D | Dec 3 | R2, R12 | DONE (Doruk, 2026-12-10, PR #15) |
| T7.2D | Extension experiment: patience-mean sweep over the PDF range 3, 4, 5, 6, 7, 8 min × both policies at 30 drivers, sequential replications to β; new function in `tools/run_experiments.py`, figure `sweep_patience.png`, subsection in `notebook/sections/08_experiments.md` | D | T7.1D | Dec 8 | R14 | DONE (Doruk, 2026-12-12, PR #17) |
| T7.3Y | Event graph: open `docs/event_graph/event_graph.drawio` in diagrams.net, tidy edge routing so it matches `event_graph.png`, re-export; check section 02 text against the figure | Y | T0.4Y | Dec 2 | R1 | DONE (Yiğit Burak, 2026-11-30, PR #10) |
| T7.4Y | Animation extension: side-by-side GIF "random vs nearest" (same riders via CRN, same 60 minutes) in `animation.py` + `figures/animation_policy_compare.gif`, shown in notebook section 09 and on slide 13 | Y | T7.3Y | Dec 9 | R17 | DONE (Yiğit Burak, 2026-12-10, PR #12) |
| T7.5Y | Demo script `slides/demo_script.md`: 12-minute timeline, who says what per slide, live-demo steps, answers to the Q&A list in section 11 | Y | T7.4Y | Dec 17 | R4 | DONE (Yiğit Burak, 2026-12-11, PR #16) |

**Workload balance** (rough hours): A ≈ 30 h (core model, stats, V&V, integration, reviews), D ≈ 24 h (inputs, geometry, statistics, experiments), Y ≈ 24 h (event graph, plots, animation, notebook narrative, slides). Every person has visible commits in every week.

---

## 2. How the plan is tracked (rules for people and agents)

This is the part that stops two people from doing the same work. `AGENTS.md` repeats these rules for Claude Code, Codex, Cursor and any other agent.

1. **Pull first.** Before reading or editing `PLAN.md`: `git pull --rebase origin main`.
2. **Know who you are working for.** Map `git config user.name` to A, D or Y. If it is unclear, ask the person. Never guess.
3. **Claim before you start.** "Depends on" is a comma-separated list of task IDs. A plain ID must be `DONE`. An ID with the suffix `(stub)` may be `IN PROGRESS` or `REVIEW` when you claim (you code against the frozen interface), but it must be `DONE` before your own task moves to `REVIEW`. A task can be claimed only when its status is `TODO` and its dependencies satisfy this rule. Set it to `IN PROGRESS (Name, date)`, commit only `PLAN.md` with message `plan: claim T2.1 (Doruk)` and push to `main` right away.
4. **Push conflict means somebody was faster.** If the push is rejected: `git pull --rebase`, read the row again. If someone else claimed it, undo your claim and pick another task. Never overwrite another person's status.
5. **Only your own rows.** Change the status of tasks whose Owner is you. Two exceptions, both for Alparslan only: setting `DONE` on a merged PR whose owner forgot, and reassigning (rule 11).
5b. **Commit messages** follow `AGENTS.md` section 2 (type, task ID, what, why, `Task:` and `By:` trailers); the `.githooks/commit-msg` hook rejects other formats.
6. **Submit.** When the task's "Done when" list (section 9) passes locally, open a PR from `feat/<name>-<task-id>-<topic>` (example `feat/doruk-T2.1-distributions`). The status is **not** changed inside the PR. Right after opening it, push a separate status-only commit setting the row to `REVIEW (PR #n)`.
7. **Approval.** Every PR needs one approval from someone other than its author, plus green CI. PRs by Doruk or Yiğit Burak need Alparslan's approval. Alparslan's PRs are approved by Doruk (Yiğit Burak if Doruk is unavailable for 24 h). GitHub does not allow approving your own PR.
8. **Done.** After the PR is merged, push a status-only commit `DONE (Name, date, PR #n)`. A task is never `DONE` before its PR is merged.
9. **Blocked and release.** Allowed transitions: `TODO → IN PROGRESS`, `IN PROGRESS → REVIEW`, `REVIEW → IN PROGRESS` (changes requested), `REVIEW → DONE`, `IN PROGRESS ↔ BLOCKED`, `IN PROGRESS → TODO` (the owner releases a task they will not do; close their branch). If you cannot continue, set `BLOCKED (reason)` and tell the team in the group chat with the task ID.
10. **Merge style.** Always merge PRs with "Create a merge commit" (never squash or rebase); the status-guard job treats a squashed commit as a direct push.
10b. **Status-only commits go straight to `main`.** A commit that touches only Status cells of `PLAN.md` may be pushed directly. Everything else goes through a PR. The status-guard CI job flags any direct push to `main` that touches another file.
11. **Stale claims and reassignment.** A task that is `IN PROGRESS` with no commit on its branch for 3 days, or 2 days past due and not `REVIEW`, may be reset by Alparslan: commit `plan: reassign T2.1 from Doruk to Yiğit Burak`, the old branch is closed (not merged), and the new owner claims it as usual.
12. **Plan content changes** (new task, new due date, changed interface) are made only by Alparslan, through a PR titled `plan: ...`, approved by Doruk or Yiğit Burak.
13. **Shared files.** `docs/decisions.md` is append-only: anyone adds a dated line with their name, nobody edits old lines. `README.md` is owned by Alparslan. Each person's onboarding file is `team/<name>.md`.

---

## 3. Technology choices and why

| Tool | Version | Why |
|---|---|---|
| Python | 3.12 (3.11+ works) | Course language; 3.12 has wheels for every library below |
| SimPy | 4.1.2 (latest on PyPI, checked 2026-11-25) | Required by the course. Process-based DES: each request and the arrival stream are generator processes |
| NumPy | latest | `numpy.random.Generator` with `SeedSequence` gives independent, reproducible random streams (needed for CRN) |
| SciPy | latest | `scipy.stats.t.ppf` for t critical values in confidence intervals |
| pandas | latest | One row per replication, CSV export, group-by for factorial analysis |
| Matplotlib | latest | Step plots for Q(t), B(t), L(t); `FuncAnimation` + Pillow writer for the bonus animation (no extra install) |
| Jupyter + nbformat + nbconvert | latest | Deliverable format; `nbformat` builds the notebook, `nbconvert --execute` proves it runs |
| pytest | latest | Unit tests for every module; CI runs them on each PR |
| ruff | latest | One linter/formatter so diffs stay small |
| nbstripout | latest | Strips notebook outputs on commit (no giant merge conflicts in `.ipynb`) |
| draw.io (diagrams.net) + Graphviz | desktop app / `dot` | Event graph: draw.io for the nice figure, Graphviz `.dot` as a text version that diffs cleanly |
| GitHub + GitHub Actions | free tier | Shared repo, PR review, CI on every PR |

Not used, on purpose: pygame (animation works inside the notebook with Matplotlib, nothing to install on the demo PC), OOP frameworks, Docker.

Reference reading for the team:
- SimPy docs, events and process interaction: https://simpy.readthedocs.io/en/latest/topical_guides/events.html
- SimPy "Bank Renege" example (the same reneging pattern we use for patience): https://simpy.readthedocs.io/en/latest/examples/bank_renege.html
- NumPy random generator and seeding: https://numpy.org/doc/stable/reference/random/generator.html
- Law, *Simulation Modeling and Analysis* (5th ed.), chapters on output analysis (CI, number of replications) and experimental design (2^k factorial). This is the standard course text; use the chapter matching your lecture slides.

---

## 4. Modeling decisions (assumptions)

Each decision has an ID so the notebook and slides can cite it. Changing one needs Alparslan's OK.

| ID | Decision | Reason |
|---|---|---|
| D-1 | Base case: 30 drivers, mean interarrival 30 s = 0.5 min, demand scale 1.0, patience mean 5 min, nearest-driver policy | Inside the PDF ranges (30-60 s, 3-8 min, 20-40 drivers). The reviewer's prototype showed that 45 s leaves 30 drivers almost idle (delay ≈ 0.002 min, no abandonment), which makes the CI and β analysis meaningless. 30 s gives a congested but stable system |
| D-2 | Trip time ~ Lognormal with mean 10 min and standard deviation 4 min. Underlying normal: σ = sqrt(ln(1 + (4/10)²)) = 0.3853, μ = ln(10) - σ²/2 = 2.2284. Call `rng.lognormal(mean=μ, sigma=σ)` | PDF fixes only the mean; SD 4 min gives a realistic right tail. NumPy's `mean` argument is μ of the underlying normal, not the trip mean (classic bug) |
| D-3 | City zone = unit square. Rider origin, rider destination and initial driver positions are uniform in the square. Pickup time = 2 + 6 · d / √2, where d is the Euclidean distance driver→rider. This always lies in [2, 8] min | PDF says pickup ~ uniform(2, 8) "approximate distance". A geometry is needed, otherwise "nearest driver" and "random driver" are identical. Mapping distance linearly into [2, 8] keeps the PDF range |
| D-4 | `pickup_mode="uniform"` keeps the literal PDF model (pickup ~ U(2, 8), positions ignored) for verification and for one comparison run | Shows we also ran the model exactly as written |
| D-5 | After a drop-off the driver stays at the rider's destination | Simple, realistic, makes the nearest policy matter over time |
| D-6 | Waiting list is FIFO. When a driver frees up and requests are waiting, the driver takes the head of the list (the policy only matters when ≥ 2 drivers are free at a request's arrival) | Matches "request waits until a driver becomes free" |
| D-7 | Patience applies only while waiting for assignment. Once a driver is assigned, the rider does not cancel | PDF: abandonment when "waiting time exceeds their patience" in the waiting list |
| D-8 | Queue delay D = assignment time - request time (0 if a driver was free), averaged over served requests (`avg_queue_delay`). Time in the waiting list including abandoned riders (abandon - request) is reported separately (`avg_time_in_queue_all`, used for Little's law). Rider waiting time W = pickup time - request time for served riders, abandonment time - request time for abandoned riders | D is the course's "delay in queue"; W is the PDF's "rider waiting time" |
| D-9 | Time in system = drop-off - request (served), abandonment - request (abandoned). Reported for all requests and for served only | Course asks for time in system; abandoned riders also spent time in the system |
| D-10 | One queue (the waiting list) and one service point (the driver fleet, N parallel servers). B(t) = number of busy drivers (pickup or trip). Utilization = time-average B(t) / N. Also report "trip-only" utilization (with a rider on board), since the PDF says "busy with trips". Pickup and trip are phases of the same server, not separate service points | Course asks utilization per service point; we report both definitions and say which is which |
| D-11 | Terminating simulation of one 8-hour shift (480 min). Starts empty with all drivers free. Requests still in the system at 480 min are excluded from per-request averages but counted in time averages and in a "still in system" column | Clear start/end, no warm-up debate. Optional extra: Welch plot for a steady-state variant |
| D-12 | Six independent random streams per replication (interarrival, trip, pickup-uniform, patience, locations, random-policy choice), created by `SeedSequence([seed, replication]).spawn(6)`. **Every per-request attribute (interarrival, origin, destination, trip time, patience, uniform pickup time) is drawn at the request's arrival and stored in its record**, even if it is never used (a rider who is served immediately still gets a patience value). Only the random-policy driver choice is drawn at assignment | Common random numbers: two policies and two fleet sizes see exactly the same riders, so differences come from the system, not from luck. Drawing at assignment time would hand different values to different riders across configurations |
| D-13 | Confidence level 95%, Student t intervals. β is an **absolute** half-width in minutes for the headline delay (D-15), about 10% of its pilot mean, chosen after the pilot in T3.4. Replications are added sequentially (re-estimate S² and extend until the half-width ≤ β) because the pilot variance can underestimate S² and written in `docs/decisions.md` | Course lets us pick the level; the n*(β) formula in T3.1 is the absolute-error version |
| D-14 | Factor design: 2^3 full factorial, drivers {20, 30} × policy {random, nearest} × demand {0.8, 1.2}, same n replications per design point, CRN | Exactly the PDF factors; factorial gives main effects and interactions |
| D-15 | Headline "delay in queue" for R5 and R12 is `avg_time_in_queue_all` (Law's d(n): every rider who entered the system, zero delays included, abandoners counted with their time until abandonment). `avg_queue_delay` (served riders only) and `avg_rider_wait` get CIs as secondary metrics | Matches the textbook definition of average delay in queue; the served-only average is biased low because it drops the riders who waited longest (changed 2026-11-25 after the independent review) |

**Sanity expectation** (to catch bugs, not a result). Numbers from the independent reviewer's prototype (SimPy, 20 replications per setting, 2026-11-25). Our model must land near them:

| Setting | avg_queue_delay | abandonment | utilization_busy |
|---|---|---|---|
| 30 drivers, 0.5 min (base case) | ≈ 0.17 min | ≈ 3.8% | ≈ 0.84 |
| 20 drivers, 0.5 min | ≈ 1.5 min | ≈ 29% | close to 1 |
| 30 drivers, 0.75 min (old base) | ≈ 0.002 min | ≈ 0% | ≈ 0.56 |
| 20 drivers, 0.75 min, nearest | ≈ 0.24 min | ≈ 6% | ≈ 0.83 |

Nearest has lower busy utilization than random at the same load, because pickups are shorter.

---

## 5. Event graph specification (input for T1.2)

**State variables:** `Q` = number of waiting requests (FIFO list), `F` = set of free drivers with positions (|F| = number free), `B = N - |F|` busy drivers, counters `served`, `abandoned`.

**Events and their state changes**

| Event | State change | Schedules |
|---|---|---|
| Run (t = 0) | `Q = 0`, all N drivers free at random positions | Arrival (delay 0) |
| Arrival(i) | record request time | Arrival(i+1) after `ta ~ Exp(0.5 / demand_scale)`; if `|F| > 0`: Assign(i) after 0; if `|F| = 0`: `Q += 1`, Abandon(i) after `patience ~ Exp(5)` |
| Assign(i, k) | pick driver k by policy (nearest or random); for a new request remove k from F (a driver coming from Dropoff was never in F); record assignment time | Pickup(i, k) after pickup time from D-3 |
| Pickup(i, k) | record pickup time | Dropoff(i, k) after trip time ~ Lognormal (D-2) |
| Dropoff(i, k) | `served += 1`, driver position = destination | if `Q > 0`: `Q -= 1`, Assign(head j, k) after 0 **and cancel Abandon(j)**; if `Q = 0`: add k to F |
| Abandon(i) | `Q -= 1`, `abandoned += 1`, remove i from the list | - |
| End (t = 480) | stop | - |

**Drawing rules for the figure:** circles = events, solid arrows = scheduling edges with the delay written on the arrow, `~` condition label under the arrow (e.g. `|F|>0`), **dashed arrow from Dropoff to Abandon = cancelling edge** (Dropoff takes the waiting rider before patience runs out). Put the state-change box under each event. Include a legend.

**SimPy mapping** (goes into notebook section 04): Arrival = `arrival_process()` generator; each request = `request_process(i)`; waiting with patience = `yield got_driver | env.timeout(patience)` (the "or" of two events, as in the Bank Renege example); Pickup and Dropoff = timeouts inside `driver_service(i, k)`; cancelling edge = the patience timeout is simply ignored once `got_driver` fired.

---

## 6. Repository layout and frozen interfaces (contract for T1.1)

```
seng331-ridesharing/
  PLAN.md  AGENTS.md  CLAUDE.md  README.md
  requirements.txt  requirements-dev.txt  pytest.ini  .gitignore
  .github/workflows/tests.yml  .github/CODEOWNERS  .github/pull_request_template.md
  SENG 331 - Fall2026-Term Project Description.pdf
  src/ridesim/
    __init__.py
    config.py         SimConfig dataclass (A)
    distributions.py  InputStreams, lognormal_params (D)
    geometry.py       distance, pickup time, driver selection (D)
    model.py          SimPy model, run_replication (A)
    stats.py          time_average, summarize (A)
    analysis.py       replications, CI, n*, factorial (D)
    plots.py          all figures (Y)
    animation.py      event-log replay animation (Y)
  tests/              test_<module>.py, one file per module, owned like the module
  docs/event_graph/   event_graph.drawio, event_graph.png, event_graph.dot (Y)
  notebook/sections/  00_title.md ... 11_references.md (owners in Status Board)
  tools/build_notebook.py (A), tools/make_figures.py (Y)
  results/            CSV outputs (generated, committed at code freeze)
  figures/            PNG/GIF outputs (generated)
  slides/             final PDF of the deck
  SENG331_RideSharing.ipynb   generated, never edited by hand
```

**File ownership:** only the owner edits a file. Need a change in someone else's file? Open an issue or ask them. `CODEOWNERS` makes GitHub request the owner's and Alparslan's review automatically.

**Frozen interfaces.** Signatures below are a contract. Changing one requires Alparslan's approval and a `plan:` PR.

```python
# config.py
@dataclass(frozen=True)
class SimConfig:
    n_drivers: int = 30
    mean_interarrival_min: float = 0.5    # 30 s (D-1)
    demand_scale: float = 1.0             # 0.8 / 1.2 factor
    trip_mean_min: float = 10.0
    trip_sd_min: float = 4.0
    trip_dist: str = "lognormal"          # "lognormal" | "exponential" (V&V only)
    pickup_mode: str = "geometry"         # "geometry" | "uniform" | "zero" (V&V only)
    pickup_min: float = 2.0
    pickup_max: float = 8.0
    patience_mean_min: float = 5.0        # float("inf") = nobody abandons (V&V)
    policy: str = "nearest"               # "nearest" | "random"
    horizon_min: float = 480.0
    seed: int = 20261125
    record_events: bool = False           # True only for the animation run

# distributions.py
def lognormal_params(mean: float, sd: float) -> tuple[float, float]: ...   # (mu, sigma)
class InputStreams:
    def __init__(self, seed: int, replication: int): ...
    def interarrival(self, mean: float) -> float: ...
    def trip_time(self, cfg: SimConfig) -> float: ...
    def pickup_uniform(self, lo: float, hi: float) -> float: ...
    def patience(self, mean: float) -> float: ...        # returns inf if mean is inf
    def location(self) -> tuple[float, float]: ...       # uniform in unit square
    def choice(self, n: int) -> int: ...                 # 0..n-1, for the random policy

# geometry.py
def distance(a: tuple[float, float], b: tuple[float, float]) -> float: ...
def pickup_time(d: float, lo: float = 2.0, hi: float = 8.0) -> float: ...   # lo + (hi-lo) * d / sqrt(2)
def select_driver(free: list[tuple[int, tuple[float, float]]], rider: tuple[float, float],
                  policy: str, streams: InputStreams) -> int: ...          # index into `free`

# model.py
@dataclass
class RequestRecord:
    id: int
    t_request: float
    t_assign: float | None = None
    t_pickup: float | None = None
    t_dropoff: float | None = None
    t_abandon: float | None = None
    driver_id: int | None = None
    pickup_min: float | None = None       # set at assignment (geometry) or arrival (uniform mode)
    trip_min: float | None = None         # drawn at arrival (D-12)
    patience_min: float | None = None     # drawn at arrival (D-12)
    pickup_uniform_min: float | None = None  # drawn at arrival, used only in uniform mode
    origin: tuple[float, float] | None = None       # drawn at arrival
    destination: tuple[float, float] | None = None  # drawn at arrival

@dataclass
class ReplicationResult:
    cfg: SimConfig
    replication: int
    requests: list[RequestRecord]
    q_trace: list[tuple[float, int]]   # (time, Q) at every change, starts with (0, 0)
    b_trace: list[tuple[float, int]]   # (time, busy drivers)
    trip_trace: list[tuple[float, int]]  # (time, drivers with a rider on board)
    l_trace: list[tuple[float, int]]   # (time, number in system)
    events: list[dict]                 # empty unless cfg.record_events

def run_replication(cfg: SimConfig, replication: int) -> ReplicationResult: ...

# event dict format (for animation.py):
# {"t": float, "kind": "request"|"assign"|"pickup"|"dropoff"|"abandon",
#  "request_id": int, "driver_id": int|None, "x": float, "y": float}
# x, y = rider origin for request/assign/pickup/abandon, destination for dropoff.
# A "positions" event at t=0 lists initial driver positions:
# {"t": 0.0, "kind": "init", "drivers": [(id, x, y), ...]}

# stats.py
def time_average(trace: list[tuple[float, int]], t_end: float) -> float: ...
def summarize(result: ReplicationResult) -> dict[str, float]: ...
# keys: n_requests, n_served, n_abandoned, n_in_system_end, abandonment_rate,
#       avg_queue_delay, avg_time_in_queue_all, avg_rider_wait, avg_time_in_system, avg_time_in_system_served,
#       avg_Q, avg_L, utilization_busy, utilization_trip, max_Q, pct_wait_over_5min

# analysis.py
def run_replications(cfg: SimConfig, n: int, start: int = 0) -> pd.DataFrame: ...  # one row per replication
def confidence_interval(x, level: float = 0.95) -> dict: ...  # mean, sd, n, half_width, low, high
def required_replications(x, beta: float, level: float = 0.95, n_max: int = 1000) -> int: ...
def factorial_design(base: SimConfig, factors: dict[str, tuple], n: int) -> pd.DataFrame: ...
def factorial_effects(df: pd.DataFrame, factors: list[str], response: str, level: float = 0.95) -> pd.DataFrame: ...

# plots.py (every function returns a matplotlib Figure and never calls plt.show())
def plot_step(trace, title: str, ylabel: str, t_end: float): ...
def plot_queue(result): ...           # Q(t)
def plot_busy(result): ...            # B(t) with N line and trip-only curve
def plot_in_system(result): ...       # L(t)
def plot_histograms(result): ...      # D, W, time in system
def plot_ci(ci_table: pd.DataFrame): ...
def plot_factorial(effects: pd.DataFrame): ...
def plot_sweep(df: pd.DataFrame, x: str, y: str): ...

# animation.py
def animate(result, fps: int = 20, minutes_per_frame: float = 0.5, out_gif: str | None = None): ...
```

---

## 7. Phase-by-phase detail

### Phase 0: Setup (Nov 25-27)
- **T0.1 e-mail** to Emine Yıldırım and Mehmet Emin Çetinkaya, instructor in CC: group members, project title "Project 9: Ride-Sharing Dispatch in a City Zone", and two questions: (1) is the delivery 16 Dec 2026 and are the demos 21-22 / 28-29 Dec 2026, (2) how do we submit (e-mail, LMS, link). Paste the reply into `docs/decisions.md`.
- **T0.2 repo:** https://github.com/metaxylen/seng331-ridesharing (created 2026-11-25, private, plan pushed). Doruk (`DorukSanchezz`) invited with write access on 2026-11-25, invite pending acceptance. Yiğit Burak (`yigitbc`) invited with write access on 2026-11-25, invite pending acceptance. Name `seng331-ridesharing`, private, collaborators D and Y with write access. Keep branch protection off for `main` so status-only pushes work (rule 9); the PR rule is enforced by the team rules, `CODEOWNERS` and CI. Tradeoff: GitHub cannot stop a direct code push without also blocking status pushes, so Alparslan checks `git log --first-parent main` weekly for code commits that skipped a PR.
- **T0.3 scaffold:**
  - `requirements.txt`: `simpy==4.1.2`, `numpy`, `scipy`, `pandas`, `matplotlib`, `pillow`, `jupyter`, `nbformat`, `nbconvert`.
  - `requirements-dev.txt`: `-r requirements.txt`, `pytest`, `ruff`, `nbstripout`.
  - `pytest.ini`: `pythonpath = src`, `testpaths = tests`.
  - `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ipynb_checkpoints/`, `.DS_Store`.
  - `.github/workflows/tests.yml`: on pull request and on push to main; Python 3.12; install dev requirements; `ruff check src tests`; `pytest -q`.
  - `.github/CODEOWNERS`: default `* @<alparslan>`; D's and Y's files list their owner and `@<alparslan>`; Alparslan's own files (`model.py`, `stats.py`, `config.py`, `tools/build_notebook.py`, `tests/test_model.py`, `tests/test_stats.py`) list `@<doruk> @<yigit>` so someone else reviews them (rule 7). Fill in real GitHub usernames.
  - PR template: Task ID, What changed, How tested (paste `pytest -q` output), Screenshots for figures, "I only edited files I own" checkbox.
  - `nbstripout --install` in each clone (T0.4).
- **Status guard:** `.github/workflows/status-guard.yml` runs on push to `main`; for each non-merge commit it lists changed files and fails if anything other than `PLAN.md` changed. A failed run e-mails the repo owner.
- **`docs/decisions.md`:** created with the D-table and an empty "Log" section (rule 13).
- **T0.4 per person:** `git clone`, `python3.12 -m venv .venv`, `source .venv/bin/activate`, `pip install -r requirements-dev.txt`, `nbstripout --install`, `git config core.hooksPath .githooks` (commit-message check, `AGENTS.md` section 2), `pytest -q` (green), `git config user.name/user.email` = own GitHub identity, open the repo with your agent and confirm it read `AGENTS.md` (ask it "what is my next task?"; it must answer from the Status Board).

### Phase 1: Design (Nov 27-Dec 1)
- **T1.1 stubs:** every function and class in section 6 exists with the exact signature and `raise NotImplementedError`. `config.py` is complete. `pytest` passes (tests for stubs are `xfail` or not written yet). From this moment D and Y can code against the interfaces without waiting for the model.
- **T1.2 event graph:** follow section 5. Export PNG at 200 dpi, white background. The `.dot` version must render with `dot -Tpng docs/event_graph/event_graph.dot -o /tmp/eg.png`.
- **T1.3 review:** Alparslan checks every event, condition, delay and the cancelling edge against section 5 and the code. Any mismatch is fixed in the graph or the code, and the reason goes into `docs/decisions.md`.
- **T1.4 input modeling write-up:** one table of all inputs (name, distribution, parameters, unit, source = PDF or decision ID), the lognormal derivation from D-2, the pickup mapping from D-3, and a histogram of 10,000 pickup times under the random policy (shows values in [2, 8]; mean is about 4.2 min, while a literal U(2, 8) has mean 5. State this difference honestly and justify it with D-3/D-4).

### Phase 2: Core modules (Nov 28-Dec 5)
- **T2.1 distributions:** `InputStreams` builds six `numpy.random.Generator`s from `SeedSequence([seed, replication]).spawn(6)`. Exponential uses `rng.exponential(scale=mean)` (scale is the mean, not the rate). Tests: same seed+replication gives identical sequences; different replication gives different ones; 100,000 lognormal samples have mean within 1% of 10 and SD within 2% of 4; exponential mean within 1%; `patience(inf)` returns `inf`.
- **T2.2 geometry:** `pickup_time(0) == 2`, `pickup_time(sqrt(2)) == 8`; `select_driver(..., "nearest")` returns the closest (test with 3 hand-placed drivers, include a tie, tie → lowest driver id); `"random"` returns every index over many draws and is reproducible with the same stream.
- **T2.3 model:** core logic sketch (Alparslan implements, the real code goes in `model.py`):

  ```python
  def request_process(env, i, sim):
      rec = sim.new_record(i, env.now)   # draws origin, destination, trip, patience, uniform pickup NOW (D-12)
      if sim.free:                                   # Arrival -> Assign
          sim.assign(rec, sim.pick_driver(rec))
      else:                                          # Arrival -> join queue + Abandon timer
          got = env.event()
          sim.waiting.append((rec, got))
          sim.trace_q()
          if rec.patience_min == float("inf"):
              yield got                              # nobody abandons (V&V); no infinite timeout
          else:
              yield got | env.timeout(rec.patience_min)
          if not got.triggered:                      # Abandon(i)
              sim.waiting.remove((rec, got))
              rec.t_abandon = env.now
              sim.trace_q(); sim.trace_l()
              return
      # assignment already started driver_service(rec, k)

  def driver_service(env, rec, k, sim):
      yield env.timeout(rec.pickup_min)              # Assign -> Pickup
      rec.t_pickup = env.now
      yield env.timeout(rec.trip_min)                # Pickup -> Dropoff
      rec.t_dropoff = env.now
      sim.release(k, rec)  # FIFO head of waiting list gets k (got.succeed), else k joins free
  ```
  Important details: `release` must pop the waiting request **and** call `got.succeed()` in the same step, so an abandon that fires at the same instant sees `got.triggered`. Every change of Q, B, trip-busy and L appends to its trace. Arrivals stop at `horizon_min`; `env.run(until=horizon_min)`.
- **T2.4 stats:** `time_average` = Σ value_k · (t_{k+1} - t_k) / t_end, last segment runs to t_end. Never average the trace values without weights. Test: trace [(0,0),(2,3),(5,1)], t_end 10 → (0·2 + 3·3 + 1·5)/10 = 1.4. `summarize` uses only requests finished (served or abandoned) by the horizon for per-request averages (D-11).
- **T2.5 V&V:** section 8.
- **T2.6 plots:** build and test with synthetic traces. Step plots use `drawstyle="steps-post"`. Every figure: title, axis labels with units, legend if more than one line, `fig.tight_layout()`. B(t) plot shows a horizontal line at N. Smoke test: each function returns a `Figure` and `fig.savefig(tmp_path / "x.png")` works.

### Phase 3: Output analysis and experiments (Dec 2-11)
- **T3.1 confidence interval:** mean ± t_{n-1, 1-α/2} · S / √n with `scipy.stats.t.ppf`. Test against a hand-computed case (x = [1, 2, 3, 4, 5], 95% → mean 3, S = 1.5811, t_{4,0.975} = 2.7764, half-width = 1.9632).
- **T3.1 required replications** (Law's approximate number of replications): starting from the pilot sample (n0 replications, sample variance S²(n0)), n*(β) = min { i ≥ n0 : t_{i-1, 1-α/2} · √(S²(n0) / i) ≤ β }. Test: with the sample above and β = 1.0, compute by hand and assert the same integer.
- **T3.2 run_replications:** loop replication ids `start..start+n-1`, call `run_replication` and `summarize`, return a DataFrame with one row per replication plus config columns. Write `results/<name>.csv`.
- **T3.3 factorial:** `factorial_design` runs all 2^k combinations with the same replication ids (CRN). `factorial_effects`: for each replication r compute main effects e_j(r) = (mean of response at + level) - (mean at - level) and two-factor interactions the same way with the product of signs; then a t confidence interval over r for each effect. An effect is significant when its interval does not contain 0. With 7 effects × 5 responses, also report the Bonferroni-adjusted intervals (level 1 - 0.05/7 per response) and say which effects survive. Test with a fabricated DataFrame where the response = 5·x1 exactly (effect of x1 = 10 for ±1 coding, others 0).
- **T3.4 pilot:** base case (D-1), n0 = 10. CI for avg_queue_delay (the only queue, R12) and also for avg_rider_wait and abandonment_rate. Pick β (written in `docs/decisions.md` with reason). Compute n*, run the missing replications (`start = 10`), report the adjusted CI and check its half-width ≤ β. The base case (D-1) has a non-trivial delay, so its variance is meaningful. Repeat the n* calculation for the worst design point (20 drivers, demand 1.2), because its variance is the largest; use the larger n for all experiments.
- **T3.5 experiments:**
  1. 2^3 factorial (D-14) with n replications per point: responses avg_queue_delay, avg_rider_wait, abandonment_rate, utilization_trip, avg_Q. Table of the 8 design points (mean ± half-width) + effects table + interaction plot.
  2. Fleet sweep: drivers 15, 20, 25, 30, 35, 40 at demand 1.0, both policies: curve of abandonment rate and utilization with CI bars. This answers "how many drivers are enough".
  3. Patience sensitivity: patience mean 3 vs 8 min at the base case.
  4. One literal-PDF run (`pickup_mode="uniform"`, D-4) to show the geometry assumption's influence.
- **T3.6 review:** Alparslan compares results with section 8.3; anything outside expectation is investigated before writing interpretation.

### Phase 4: Figures and animation (Dec 2-11)
- **T4.1 animation:** reads `result.events` (record_events=True, base case, first 60 simulated minutes). Unit square; drivers as dots colored by state (free = green, going to pickup = orange, on trip = blue), waiting riders as red crosses, abandoned riders fade out, clock and counters (Q, busy, served, abandoned) in the title. `FuncAnimation`, save GIF with `PillowWriter`, show inline with `HTML(anim.to_jshtml())`. Keep the GIF under 15 MB. Develop with a hand-made fake event list first, switch to the real one when T2.3 is merged.
- **T4.2 make_figures:** one command regenerates every figure in `figures/` from `results/` with fixed file names (`q_t_base.png`, `b_t_base.png`, `l_t_base.png`, `hist_base.png`, `ci_pilot.png`, `factorial_effects.png`, `sweep_drivers.png`, `animation_base.gif`).

### Phase 5: Notebook (Dec 9-15)
**Notebook outline** (file `notebook/sections/NN_*.md`; `build_notebook.py` puts code cells between them):

| # | Section | Owner | Contains |
|---|---|---|---|
| 00 | Title, team, contribution table | Y | names, who did what (from Status Board) |
| 01 | Problem and assumptions | Y | scenario, D-1..D-15 table |
| 02 | Event graph | Y | `event_graph.png`, state variables, event table, cancelling edge explanation |
| 03 | Input modeling | D | from T1.4 |
| 04 | SimPy implementation | A | code cells: config, distributions, geometry, model, stats (inlined source, each with a markdown explanation) |
| 05 | Verification and validation | A | V1-V8 results with numbers |
| 06 | Single replication | A | summary table, Q(t), B(t), L(t), histograms |
| 07 | Replications, CI, n*(β) | D | pilot table, β choice, n*, adjusted CI, plot |
| 08 | Experiments | D | factorial table and effects, sweep curves, patience, literal-PDF comparison, interpretation |
| 09 | Animation (bonus) | Y | inline animation + GIF link |
| 10 | Conclusions and limitations | Y | answers in plain words: how many drivers, which policy, what demand does |
| 11 | References | Y | SimPy docs, Law textbook, course PDF |

- **T5.2 build_notebook:** uses `nbformat` to create markdown cells from section files and code cells from module source (strip the module docstring header, keep comments). Heavy experiments read the CSVs in `results/` by default, with a flag `RUN_EXPERIMENTS = False` at the top so the notebook runs in a few minutes; setting it to `True` reruns everything.
- **T5.3 code freeze (Sun Dec 13 23:59):** after this only bug fixes approved by Alparslan and text fixes in `notebook/sections/*.md` (T5.4). Every change after the freeze is followed by the T5.5 rebuild. Fresh clone → setup → `python tools/build_notebook.py` → `jupyter nbconvert --to notebook --execute SENG331_RideSharing.ipynb --output SENG331_RideSharing.ipynb` → no error, all figures visible, runtime noted. Also export HTML (`--to html`) for the submission.
- **T5.4 proofreading:** every R-item from the checklist is visibly answered in the notebook; units on every number; no "TODO" text; figure numbers match the text.

### Phase 7: Team extensions (Doruk, Yiğit Burak)
The core project was built end to end on 2026-11-25. These tasks give each teammate their own reviewable contribution: an independent re-run and review, one extension experiment, the editable event graph, a policy-comparison animation and the demo script. Each follows the normal flow: claim, branch `feat/<name>-<ID>-<topic>`, hook-compliant commits, PR reviewed by Alparslan.

### Phase 6: Delivery and presentation (Dec 15-29)
- **T6.1 submit** by Dec 16 through the channel from T0.1: `.ipynb` (executed, with outputs), `.html` export, `figures/` zip, repo link if allowed. Tag the commit `v1.0-submission`.
- **T6.2 slides** (12-15 slides, about 12 minutes): problem (Y), event graph (Y), input modeling (D), SimPy design (A), V&V (A), output analysis (D), experiments and findings (D), animation demo (Y), conclusion (A). Each person presents their own slides.
- **T6.3 rehearsals:** two full runs with a timer, the second on the laptop used for the demo. Go through the Q&A list in section 11.
- **T6.4 backup kit:** notebook already executed (no live rerun needed), GIF, slides as PDF on a USB stick and in the cloud.

---

## 8. Verification, validation and sanity checks (T2.5, T3.6)

### 8.1 Verification tests (`tests/test_model.py`)
| ID | Test | Pass condition |
|---|---|---|
| V1 | Conservation | n_requests = n_served + n_abandoned + n_in_system_end |
| V2 | Reproducibility | same cfg + replication → identical summary; different replication → different |
| V3 | Invariant | at no traced time is a driver free while Q > 0 (checked in a debug run) |
| V4 | Extreme patience | patience = inf → n_abandoned = 0 and no infinite timeout is created; patience mean 0.01 with 5 drivers and high demand → abandonment rate > 0.5 |
| V5 | Huge fleet | 500 drivers → every queue delay = 0, utilization small |
| V6 | CRN | changing the policy or the fleet size does not change any request's arrival time, origin, destination, trip time, patience or uniform pickup time (compare per request id) |
| V7 | Little's law | avg_L ≈ λ · avg_time_in_system over all finished requests, within 5% (long run, 5,000 min) |
| V8 | M/M/c validation | `trip_dist="exponential"`, `pickup_mode="zero"`, patience = inf, c = 5, λ = 0.8/min, mean service 5 min (ρ = 0.8): long-run average queue delay within 10% of the Erlang-C value Wq = C(c, a) / (cμ - λ), a = λ/μ = 4 (run 20,000 min, 5 replications averaged) |

### 8.2 What a reviewer checks in each PR
- Only files owned by the author changed.
- Tests added for new behavior and `pytest -q` output pasted.
- Minutes everywhere, no seconds sneaking in.
- No global `random` or `np.random.seed`; only the `InputStreams` generators.
- No `plt.show()` inside library code; figures are returned.
- No notebook outputs committed (nbstripout).

### 8.3 Result sanity table (filled from `results/sanity_review.md`, generated by `tools/write_sanity_review.py`)
| Check | Expected | Observed |
|---|---|---|
| Base case (30 drivers, 0.5 min) | delay ≈ 0.17 min, abandonment ≈ 4%, utilization_busy ≈ 0.84 | served-riders delay 0.186 ± 0.018 min (d(n) 0.209 ± 0.019 min), abandonment 4.4%, utilization_busy 0.844, n = 60: matches |
| 20 drivers, demand 1.2 | abandonment clearly highest of all 8 points | 41.4% (random), 41.2% (nearest); next highest 16.9%: matches |
| Nearest vs random | nearest has lower rider wait and lower busy utilization at 30 drivers; difference shrinks when overloaded (few free drivers to choose from) | 30 drivers, demand 1.0: rider wait 3.51 vs 4.24 min, busy 0.844 vs 0.875; gain 28.5% at 30/0.8, 0.7% at 20/1.2: matches |
| Demand 0.8 → 1.2 | delay and abandonment rise | rises at all four (drivers, policy) points; main effect on d(n) +0.948 min, abandonment +0.194: matches |
| avg_Q vs λ · avg_time_in_queue_all | Little's law within 5%, checked only in V7's long runs (480-min runs start empty and drop unfinished requests, so they are biased) | 5000-min run (V7): avg_Q 0.510 vs 0.510 (0.11%), avg_L 26.76 vs 26.80 (0.14%): matches |

---

## 9. "Done when" per task (acceptance criteria)

A task is `DONE` only when all its items are true and its PR is merged.

- **T0.1:** e-mail sent, reply (or "no reply yet" + date) recorded in `docs/decisions.md`.
- **T0.2-T0.3:** repo exists, D and Y accepted invites, CI runs green on an empty test.
- **T0.4x:** person's first PR is merged. It adds `team/<name>.md` (name, GitHub username, the exact `git config user.email`) and writes that email into the person's own row of the identity table in `AGENTS.md` (the only `AGENTS.md` edit a teammate makes). Edit `AGENTS.md` before the first `git commit`: the commit hook reads the table from the working tree, so the first commit passes once the row is filled. This proves clone, branch, commit hook, push and PR all work.
- **T7.1D:** `docs/review_doruk.md` lists every headline number with notebook value vs re-run value, and each finding as a GitHub issue or a fix PR.
- **T7.2D:** every patience point meets β; figure and subsection merged; notebook rebuilt.
- **T7.3Y:** draw.io export matches the PNG; screenshot in the PR.
- **T7.4Y:** both halves use identical riders (same request times and origins), GIF under 15 MB, shown in notebook and slides.
- **T7.5Y:** a timed run-through with the script fits in 12 minutes.
- **T1.1:** all section 6 names importable (`python -c "from ridesim import config, distributions, geometry, model, stats, analysis, plots, animation"`), CI green.
- **T1.2-T1.3:** PNG + drawio + dot in repo; Alparslan's approval comment on the PR.
- **T1.4:** markdown section merged, histogram figure attached.
- **T2.1, T2.2, T2.4, T3.1, T3.3:** functions implemented, tests from section 7 pass, CI green.
- **T2.3:** base case runs in < 2 s per replication, V1-V3 pass.
- **T2.5:** V1-V8 pass in CI (V7/V8 may be marked `slow` but must pass locally; paste output).
- **T2.6:** every function works on synthetic traces, screenshots attached.
- **T4.1, T4.2:** figures and animation produced from real model output, attached to the PR as screenshots.
- **T5.5:** fresh clone → build → execute passes after the proofreading edits; `v1.0-rc` tag pushed.
- **T3.2, T3.4, T3.5:** CSVs in `results/`, β and n written in `docs/decisions.md`.
- **T3.6:** section 8.3 table filled in.
- **T5.x:** fresh-clone execution passes, proofreading checklist ticked.
- **T6.x:** submission confirmation saved, slides PDF in `slides/`, two rehearsals done.

---

## 10. Calendar

| Week | Dates | Alparslan | Doruk | Yiğit Burak |
|---|---|---|---|---|
| 1 | Wed Nov 25 - Tue Dec 1 | T0.1-T0.3, T1.1 stubs, start T2.4, T1.3 review | T0.4D, T2.1, T2.2 | T0.4Y, T1.2 event graph, start T2.6 |
| 2 | Wed Dec 2 - Tue Dec 8 | T2.3 model, T2.5 V&V, T5.2 builder, review D's and Y's PRs | T1.4, T3.1, T3.2, T3.3, T3.4 pilot, review A's PRs | T2.6 plots, T4.1 animation on fake log |
| 3 | Wed Dec 9 - Tue Dec 15 | T3.6, T5.1A, **T5.3 code freeze Sun Dec 13**, T5.5 final rebuild Dec 15 | T3.5 experiments, T5.1D | T4.1 final, T4.2, T5.1Y, T5.4 |
| Delivery | **Wed Dec 16** | T6.1 submit | | |
| 4 | Thu Dec 17 - Sun Dec 20 | T6.2A, T6.4, T6.3A | T6.2D, T6.3D | T6.2Y, T6.3Y |
| Demo | Dec 21-22 or 28-29 | present | present | present |

**Milestones:** M1 Nov 27 interfaces frozen · M2 Dec 1 event graph approved + inputs/geometry merged · M3 Dec 6 model + V&V green · M4 Dec 8 pilot CI and n* done · M5 Dec 13 code freeze, all results in · M6 Dec 15 notebook runs from a fresh clone · M7 Dec 16 submitted · M8 Dec 20 rehearsed.

**If someone falls behind:** Alparslan resets and reassigns the task by rule 11. Stubs in T1.1 make sure nobody's lateness blocks the others.

---

## 11. Known pitfalls (read before coding)

1. `np.random.lognormal(mean, sigma)` takes the parameters of the underlying normal, not the trip mean. Use `lognormal_params`.
2. `rng.exponential(scale)` takes the mean, not the rate.
3. Time-average of Q(t) must be time-weighted. The plain mean of trace values is wrong.
4. Reneging race: a driver frees up at the same instant patience expires. Always check `got.triggered` after `yield got | timeout` and pop + `succeed()` together in `release`.
5. Utilization divided by N, not by the number of trips.
6. CI with Student t and n-1 degrees of freedom, not z.
7. Mixing seconds and minutes. Everything is minutes.
8. Using one random stream for everything breaks CRN between policies.
9. Editing the generated `.ipynb` by hand: the next build overwrites it. Edit the section `.md` or the module.
10. Committing notebook outputs causes merge conflicts. nbstripout prevents it.
11. Working on a task that is not claimed, or claimed by someone else.

**Q&A to prepare for the demo:** Why a geometry model if the PDF says uniform pickup? What does the cancelling edge mean? Why CRN? How did you pick β and n? Why is "nearest" better and when does it stop mattering? What is the difference between busy and trip-only utilization? Why terminating and not steady state? How did you validate the model (Erlang-C)?
