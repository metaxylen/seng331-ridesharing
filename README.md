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

Commit message format: AGENTS.md section 2.
