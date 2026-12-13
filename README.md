# SENG 331 Term Project: Ride-Sharing Dispatch in a City Zone

Discrete-event simulation of ride-hailing dispatch (Project 9 of the course description) with Python and SimPy.

- Plan, task list and live status: [PLAN.md](PLAN.md)
- Rules for people and AI agents working here: [AGENTS.md](AGENTS.md)
- Course brief: `SENG 331 - Fall2026-Term Project Description.pdf`

## Team
- Alparslan (lead, model, integration)
- Doruk (inputs, geometry, output analysis, experiments)
- Yiğit Burak (event graph, plots, animation, notebook text, slides)

## Setup
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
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

Commit message format: AGENTS.md section 2.
