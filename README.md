<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <img src="docs/assets/hero-light.svg" alt="Ride-sharing dispatch in a city zone: SENG 331 term project, SimPy discrete-event simulation" width="100%">
</picture>

A discrete-event simulation of ride-hailing dispatch in a city zone (Project 9 of the SENG 331 term project description), written in Python with SimPy. Riders request trips at random, a dispatcher sends a driver by policy (nearest free driver or a random free driver), and impatient riders give up. The repository contains the model, its tests, the experiments, the graded Jupyter notebook, a 2D and 3D replay, and the presentation deck.

**Course:** SENG 331, Fall 2026. **Deliverables:** event graph, SimPy model, notebook, class presentation, animation (bonus).

[Open the 3D replay](figures/replay3d.html) · [Results](#what-the-simulation-shows) · [Run it](#run-it) · [Reproduce everything](#reproduce-everything) · [Team](#team)

## See it run

Same riders, two dispatch policies, one 480-minute shift (replication 0, 30 drivers). The replay is a single offline HTML file: open `figures/replay3d.html` in any browser and press Play.

![3D replay: random dispatch on the left, nearest dispatch on the right, with live counters under each city](figures/replay3d.png)

*Still frame at minute 32. Open [`figures/replay3d.html`](figures/replay3d.html) for the full-size, playable version.*

- [`figures/replay3d.html`](figures/replay3d.html): three.js city at dusk, both policies side by side (Figure 21 of the notebook). Cars are drawn on the streets for readability; travel times are the model's.
- [`figures/replay.html`](figures/replay.html): 2D replay of the same shift with 1x, 4x and 16x speed, a slider and a results panel read from `results/` (Figure 20).
- [`slides/SENG331_RideSharing.html`](slides/SENG331_RideSharing.html): presentation deck with a three.js city behind the slides. Arrow keys or Space step, F full screen, P presenter window, B blank, M motion off.
- [`slides/SENG331_RideSharing.pdf`](slides/SENG331_RideSharing.pdf): printed backup of the deck (still frames).
- [`figures/animation_base.gif`](figures/animation_base.gif) and [`figures/animation_policy_compare.gif`](figures/animation_policy_compare.gif): 2D animations used for the bonus.

## How the model works

The event graph has six event types. Arrivals form a Poisson stream, a free driver is assigned at once, and a rider who finds no free driver waits in a FIFO queue until a dropoff frees one or the rider's patience runs out.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/event-graph-dark.svg">
  <img src="docs/assets/event-graph-light.svg" alt="Event graph: Run (t = 0) schedules Arrival at 0 and End at 480 minutes. Arrival schedules itself after an exponential interarrival time, schedules Assign if a driver is free, and otherwise leads to Abandon. Assign schedules Pickup after 2 + 6d/√2 minutes. Pickup schedules Dropoff after a Lognormal(10, 4) trip. Dropoff schedules Assign if riders wait, and cancels the Abandon of the head-of-queue rider." width="420">
</picture>
</p>

Solid arrows schedule an event, the dashed arrow cancels one. Edges without a time label take 0 minutes; `Exp` is Exp(0.5 / demand scale), and a rider with no free driver abandons after Exp(5) minutes.

All times are in minutes. The full graph with state-variable updates is [`docs/event_graph/event_graph.png`](docs/event_graph/event_graph.png) (also `.svg`, `.drawio`, `.dot`). Base parameters are in [`src/ridesim/config.py`](src/ridesim/config.py): 30 drivers, mean interarrival 0.5 min, 480-minute shift, seed 20261125. Modelling decisions are in [`docs/decisions.md`](docs/decisions.md) and [PLAN.md](PLAN.md).

## What the simulation shows

The factorial experiment crosses fleet size (20, 30), dispatch policy (nearest, random) and demand (x0.8, x1.2), with 175 replications per design point and 95% confidence intervals (`results/exp_factorial_points.csv`).

Average rider wait (min):

| Fleet / demand | Random | Nearest |
|---|---|---|
| 30 / x0.8 | 4.21 | 3.01 |
| 30 / x1.2 | 4.30 | 4.01 |
| 20 / x0.8 | 4.32 | 4.04 |
| 20 / x1.2 | 4.49 | 4.46 |

Riders who gave up (%):

| Fleet / demand | Random | Nearest |
|---|---|---|
| 30 / x0.8 | 1.0 | 0.5 |
| 30 / x1.2 | 15.3 | 13.9 |
| 20 / x0.8 | 16.9 | 15.7 |
| 20 / x1.2 | 41.4 | 41.2 |

Fleet is the number of drivers, demand is the arrival-rate factor. Rider wait runs from request to pickup or abandonment. Nearest dispatch helps most when the fleet has slack; once drivers are saturated the policy matters little and fleet size dominates.

![Bar charts comparing random and nearest dispatch at the four design points, with 95% confidence intervals](figures/policy_comparison.png)

*Delay in queue (left) and average rider wait (right) at the four design points. Full-size figure: [`figures/policy_comparison.png`](figures/policy_comparison.png).*

Everything the course asks for (delay in queue, time in system, time-average queue length and number in system, utilization, B(t) and Q(t) plots, confidence intervals, number of replications for an error margin, factor effects) is in the notebook; the other figures are in [`figures/`](figures/) and the raw numbers in [`results/`](results/).

## Run it

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install \
  -r requirements-dev.txt
nbstripout --install
git config core.hooksPath \
  .githooks
pytest -q
```

`requirements-lock.txt` holds the exact versions of the final build: use `pip install -r requirements-lock.txt` instead of `requirements-dev.txt` to match it.

Expected: `181 passed` (about 20 seconds).

## Reproduce everything

Run from the repository root with the virtual environment active. Each step needs the output of the one before it.

Experiments (1 to 3 minutes), written to `results/`:

```bash
python tools/run_experiments.py
```

Figures and both animation GIFs, written to `figures/`:

```bash
python tools/make_figures.py
```

Build the notebook (this also runs pytest), execute it (about 30 seconds) and export the HTML for submission (not committed):

```bash
python tools/build_notebook.py
jupyter nbconvert \
  --to notebook --execute \
  SENG331_RideSharing.ipynb \
  --output \
  SENG331_RideSharing.ipynb
python tools/export_html.py
```

Bundle the demo-day backup kit (notebook, HTML export, slides, replays, figures, offline instructions) into `dist/demo-kit-<date>.zip`; use the venv Python, because the HTML export needs nbformat:

```bash
.venv/bin/python scripts/make_demo_kit.py
```

Add `--quick` to `run_experiments.py` for a smoke test only (not for results). Edit `notebook/` or the modules, never the `.ipynb`, then rebuild.

To rebuild the slides from `results/` (needs Chrome for `--pdf`); `--png` writes one PNG per slide for a visual check:

```bash
python tools/make_deck.py \
  --pdf
python tools/make_deck.py \
  --png /tmp/deck
```

Speakers and the 12-minute timeline come from the table in [`slides/demo_script.md`](slides/demo_script.md); the build stops if the table and the deck disagree.

## Repository map

- [`src/ridesim/`](src/ridesim/): model (`model.py`), configuration, input distributions, geometry, statistics, analysis, plots, 2D and 3D replay
- [`tests/`](tests/): pytest suite (181 tests), run in CI on every pull request
- [`tools/`](tools/): experiment runner, figure, notebook, deck and HTML export builders
- [`notebook/`](notebook/): sources of the notebook; [`SENG331_RideSharing.ipynb`](SENG331_RideSharing.ipynb) is generated from them
- [`results/`](results/) and [`figures/`](figures/): experiment outputs and plots
- [`docs/`](docs/): event graph, design decisions, review notes
- [`team/`](team/): one profile per team member

## Team

SENG 331, Fall 2026. Project 9: Ride-Sharing Dispatch in a City Zone.

- **Alparslan Kılınç** (220205001): lead, model, integration
- **Doruk Bayram Kılıç** (230205038): inputs, geometry, output analysis, experiments
- **Yiğit Burak Çetin** (230204005): event graph, plots, animation, notebook text, slides

## Working in this repository

- Plan, task list and live status: [PLAN.md](PLAN.md)
- Rules for people and AI agents working here, including the commit message format: [AGENTS.md](AGENTS.md)
- Course brief: `SENG 331 - Fall2026-Term Project Description.pdf`
