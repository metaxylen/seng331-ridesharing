<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <img src="docs/assets/hero-light.svg" alt="Ride-sharing dispatch in a city zone: SENG 331 term project, SimPy discrete-event simulation" width="100%">
</picture>

A discrete-event simulation of ride-hailing dispatch in a city zone (Project 9 of the SENG 331 term project description), written in Python with SimPy. Riders request trips at random, a dispatcher sends a driver by policy (nearest free driver or a random free driver), and impatient riders give up. The repository contains the model, its tests, the experiments, the graded Jupyter notebook, a 2D and 3D replay, and the presentation deck.

**Course:** SENG 331, Fall 2026. **Deliverables:** event graph, SimPy model, notebook, class presentation, animation (bonus).

[Try the 3D replay](#see-it-run) · [Results](#what-the-simulation-shows) · [Run it](#run-it) · [Reproduce everything](#reproduce-everything) · [Team](#team)

## See it run

Same riders, two dispatch policies, one 480-minute shift (replication 0, 30 drivers). The replay is a single offline HTML file: open `figures/replay3d.html` in any browser and press Play.

![3D replay: random dispatch on the left, nearest dispatch on the right, with live counters under each city](figures/replay3d.png)

| File | What it is |
|---|---|
| [`figures/replay3d.html`](figures/replay3d.html) | three.js city at dusk, both policies side by side (Figure 21 of the notebook). Cars are drawn on the streets for readability; travel times are the model's. |
| [`figures/replay.html`](figures/replay.html) | 2D replay of the same shift with 1x, 4x and 16x speed, a slider and a results panel read from `results/` (Figure 20). |
| [`slides/SENG331_RideSharing.html`](slides/SENG331_RideSharing.html) | Presentation deck with a three.js city behind the slides. Arrow keys or Space step, F full screen, P presenter window, B blank, M motion off. |
| [`slides/SENG331_RideSharing.pdf`](slides/SENG331_RideSharing.pdf) | Printed backup of the deck (still frames). |
| [`figures/animation_base.gif`](figures/animation_base.gif), [`figures/animation_policy_compare.gif`](figures/animation_policy_compare.gif) | 2D animations used for the bonus. |

## How the model works

The event graph has six event types. Arrivals form a Poisson stream, a free driver is assigned at once, and a rider who finds no free driver waits in a FIFO queue until a dropoff frees one or the rider's patience runs out.

```mermaid
flowchart LR
    Run["Run (t = 0)"] -->|0| Arrival
    Run -->|"480 (horizon)"| End["End (t = 480)"]
    Arrival -->|"Exp(0.5 / demand scale)"| Arrival
    Arrival -->|"0, if a driver is free"| Assign
    Arrival -->|"Exp(5) patience, if none"| Abandon
    Assign -->|"2 + 6d/√2"| Pickup
    Pickup -->|"Lognormal(10, 4)"| Dropoff
    Dropoff -->|"0, if riders wait"| Assign
    Dropoff -.->|cancels Abandon of the head rider| Abandon
```

All times are in minutes. The full graph with state-variable updates is [`docs/event_graph/event_graph.png`](docs/event_graph/event_graph.png) (also `.svg`, `.drawio`, `.dot`). Base parameters are in [`src/ridesim/config.py`](src/ridesim/config.py): 30 drivers, mean interarrival 0.5 min, 480-minute shift, seed 20261125. Modelling decisions are in [`docs/decisions.md`](docs/decisions.md) and [PLAN.md](PLAN.md).

## What the simulation shows

The factorial experiment crosses fleet size (20, 30), dispatch policy (nearest, random) and demand (x0.8, x1.2), with 175 replications per design point and 95% confidence intervals (`results/exp_factorial_points.csv`).

| Fleet | Demand | Rider wait, random | Rider wait, nearest | Abandoned, random | Abandoned, nearest |
|---|---|---|---|---|---|
| 30 | x0.8 | 4.21 min | 3.01 min | 1.0% | 0.5% |
| 30 | x1.2 | 4.30 min | 4.01 min | 15.3% | 13.9% |
| 20 | x0.8 | 4.32 min | 4.04 min | 16.9% | 15.7% |
| 20 | x1.2 | 4.49 min | 4.46 min | 41.4% | 41.2% |

Rider wait is the time from request to pickup or abandonment. Nearest dispatch helps most when the fleet has slack; once drivers are saturated the policy matters little and fleet size dominates.

![Bar charts comparing random and nearest dispatch at the four design points, with 95% confidence intervals](figures/policy_comparison.png)

Everything the course asks for (delay in queue, time in system, time-average queue length and number in system, utilization, B(t) and Q(t) plots, confidence intervals, number of replications for an error margin, factor effects) is in the notebook; the other figures are in [`figures/`](figures/) and the raw numbers in [`results/`](results/).

## Run it

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt     # or: pip install -r requirements-lock.txt (exact versions of the final build)
nbstripout --install
git config core.hooksPath .githooks
pytest -q
```

Expected: `181 passed` (about 20 seconds).

## Reproduce everything

Run from the repository root with the virtual environment active. Each step needs the output of the one before it.

```bash
python tools/run_experiments.py      # experiments -> results/ (1 to 3 minutes)
python tools/make_figures.py         # figures/ and both animation GIFs
python tools/build_notebook.py       # builds SENG331_RideSharing.ipynb (also runs pytest)
jupyter nbconvert --to notebook --execute SENG331_RideSharing.ipynb --output SENG331_RideSharing.ipynb   # about 30 seconds
python tools/export_html.py         # SENG331_RideSharing.html for the submission (not committed)
```

Add `--quick` to `run_experiments.py` for a smoke test only (not for results). Edit `notebook/` or the modules, never the `.ipynb`, then rebuild.

To rebuild the slides (needs Chrome for `--pdf`):

```bash
python tools/make_deck.py --pdf            # HTML deck and PDF from results/
python tools/make_deck.py --png /tmp/deck  # one PNG per slide, for a visual check
```

Speakers and the 12-minute timeline come from the table in [`slides/demo_script.md`](slides/demo_script.md); the build stops if the table and the deck disagree.

## Repository map

| Path | Contents |
|---|---|
| [`src/ridesim/`](src/ridesim/) | Model (`model.py`), configuration, input distributions, geometry, statistics, analysis, plots, 2D and 3D replay |
| [`tests/`](tests/) | pytest suite (181 tests), run in CI on every pull request |
| [`tools/`](tools/) | Experiment runner, figure, notebook, deck and HTML export builders |
| [`notebook/`](notebook/) | Sources of the notebook (sections and code cells); [`SENG331_RideSharing.ipynb`](SENG331_RideSharing.ipynb) is generated from them |
| [`results/`](results/), [`figures/`](figures/) | Experiment outputs and plots |
| [`docs/`](docs/) | Event graph, design decisions, review notes |
| [`team/`](team/) | One profile per team member |

## Team

SENG 331, Fall 2026. Project 9: Ride-Sharing Dispatch in a City Zone.

| Name | Student number | Role |
|---|---|---|
| Alparslan Kılınç | 220205001 | lead, model, integration |
| Doruk Bayram Kılıç | 230205038 | inputs, geometry, output analysis, experiments |
| Yiğit Burak Çetin | 230204005 | event graph, plots, animation, notebook text, slides |

## Working in this repository

- Plan, task list and live status: [PLAN.md](PLAN.md)
- Rules for people and AI agents working here, including the commit message format: [AGENTS.md](AGENTS.md)
- Course brief: `SENG 331 - Fall2026-Term Project Description.pdf`
