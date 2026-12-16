# SENG 331 Term Project: Ride-Sharing Dispatch in a City Zone

Discrete-event simulation of ride-hailing dispatch (Project 9 of the course description) with Python and SimPy.

- Plan, task list and live status: [PLAN.md](PLAN.md)
- Rules for people and AI agents working here: [AGENTS.md](AGENTS.md)
- Course brief: `SENG 331 - Fall2026-Term Project Description.pdf`

## Team
SENG 331, Fall 2026. Project 9: Ride-Sharing Dispatch in a City Zone.

| Name | Student number | Role |
|---|---|---|
| Alparslan Kılınç | 220205001 | lead, model, integration |
| Doruk Bayram Kılıç | 230205038 | inputs, geometry, output analysis, experiments |
| Yiğit Burak Çetin | 230204005 | event graph, plots, animation, notebook text, slides |

## Setup
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt     # or: pip install -r requirements-lock.txt (exact versions of the final build)
nbstripout --install
git config core.hooksPath .githooks
pytest -q
```

## Reproduce everything
Run from the repository root with the virtual environment active (Setup above). Each step needs the output of the one before it.
```bash
python tools/run_experiments.py      # experiments -> results/ (1 to 3 minutes)
python tools/make_figures.py         # figures/ and both animation GIFs
python tools/build_notebook.py       # builds SENG331_RideSharing.ipynb (also runs pytest)
jupyter nbconvert --to notebook --execute SENG331_RideSharing.ipynb --output SENG331_RideSharing.ipynb   # about 30 seconds
python tools/export_html.py         # SENG331_RideSharing.html for the submission (not committed)
```
Add `--quick` to `run_experiments.py` for a smoke test only (not for results). Edit `notebook/` or the modules, never the `.ipynb`, then rebuild.

## Live demo
Open `figures/replay.html` in any browser (no internet needed). It replays one whole 480-minute shift of replication 0 with random dispatch (left) and nearest dispatch (right), the same riders on both sides: press Play or the space bar, pick 1x, 4x or 16x simulated minutes per second, drag the slider; underneath is the results-at-a-glance panel (nearest against random, from `results/`). `tools/make_figures.py` writes it; the same replay is Figure 20 in section 9 of the notebook.

3D version: open `figures/replay3d.html` (same riders and event logs in a three.js city at dusk, offline; an intro card, a legend, live captions and an end-of-shift summary explain it to a newcomer; cars are drawn on the streets for readability, travel times are the model's; Figure 21).

## Slides
Open `slides/SENG331_RideSharing.html` in Chrome, Edge or Firefox (offline, fonts embedded). Arrow keys or Space step through the slides, F is full screen, P opens the presenter window (speaker notes, speaker, timer, checkpoint), B blanks the screen. M switches motion off. Behind the slides a three.js city (inlined, no network) replays the event log of replication 0, and each slide moves the camera to its own shot. Slide 13 fills the screen with the live replay. `slides/SENG331_RideSharing.pdf` is the printed backup (still frames).
```bash
python tools/make_deck.py --pdf            # rebuild the HTML deck and the PDF from results/ (needs Chrome for --pdf)
python tools/make_deck.py --png /tmp/deck  # one PNG per slide, for a visual check
```
Speakers and the 12-minute timeline come from the table in `slides/demo_script.md`; the build stops if the table and the deck disagree.

Commit message format: AGENTS.md section 2.
