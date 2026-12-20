# Demo backup kit: how to present with no internet and no Python

SENG 331 term project, "Ride-Sharing Dispatch in a City Zone". Everything in this kit is pre-computed. Nothing here runs a simulation, installs a package or opens a network connection. Do not re-run notebook cells on stage.

Keep the folder structure as it is: the slides load the 3D replay from `../figures/`.

## What is in the kit

| Path | What it is | Needs |
|---|---|---|
| `slides/SENG331_RideSharing.html` | The live deck (15 slides, speaker notes, 3D replay on slide 13) | a browser |
| `slides/SENG331_RideSharing.pdf` | The same deck as a PDF (slide 13 is a still) | any PDF viewer |
| `figures/replay3d.html` | 3D replay, random vs nearest dispatch, same riders | a browser |
| `figures/replay.html` | 2D replay of replication 0 | a browser |
| `figures/replay_demo.mp4`, `figures/slide_replay.mp4` | Recordings of the replay | any video player |
| `figures/animation_base.gif`, `figures/animation_policy_compare.gif` | The two animation GIFs | a browser or image viewer |
| `figures/*.png` | Every figure used in the notebook and slides | any image viewer |
| `SENG331_RideSharing.html` | The executed notebook as one self-contained web page (all outputs and images embedded) | a browser |
| `SENG331_RideSharing.ipynb` | The executed notebook (outputs included) | Jupyter or VS Code (needs Python) |
| `results/summary.json`, `results/*.csv` | Committed numbers behind every table | any text editor or spreadsheet |
| `docs/event_graph/event_graph.png`, `.svg` | The event graph | any image viewer |
| `docs/decisions.md` | Modeling decisions D-1 to D-15 and the decision log | any text editor |
| `results/verification.json` | Raw numbers of the verification checks V1 to V8 | any text editor |
| `docs/rehearsal.md`, `slides/demo_script.md` | Talking points, timing, Q&A, fallback plan | any text editor |
| `MANIFEST.sha256` | Checksums of every file | `shasum -a 256 -c MANIFEST.sha256` |

## Setup (5 minutes before the slot, no internet needed)

1. Copy the whole unzipped folder to the laptop's local disk (not only to the USB stick, so a slow stick cannot stutter the video).
2. Open `slides/SENG331_RideSharing.html` in Chrome (Edge or Firefox also work). Press **F** for full screen on the projector and **P** for the presenter window with the speaker notes. **M** switches the motion off if the projector stutters.
3. In a second tab open `figures/replay3d.html` (or `figures/replay.html`), leave it paused at minute 0. This is the fallback if the replay on slide 13 does not react.
4. In a third tab open `SENG331_RideSharing.html` (the notebook as a web page) and scroll to section 9. This is what we show if a question needs a number or a figure from the notebook.
5. Have `figures/replay_demo.mp4` ready in a video player.

If the replay inside slide 13 stays blank, open `figures/replay3d.html` directly in its own tab. It is a single file with no dependencies.

## If something fails

| Failure | Do this |
|---|---|
| Browser cannot open the deck | Open `slides/SENG331_RideSharing.pdf` |
| Replay is blank or slow | Play `figures/replay_demo.mp4`, or show `figures/animation_policy_compare.gif` |
| Projector rejects the laptop | Present the PDF from any machine and use the video and GIFs from the USB stick |
| A question needs a number | Open `SENG331_RideSharing.html`, or `results/summary.json` |
| Someone asks to see the code | Open `SENG331_RideSharing.html`: the SimPy source is in the code cells of sections 4 and 5 |

## Facts to know without opening anything

- Base case: 30 drivers, a request every 30 s, trips lognormal mean 10 and sd 4 min, patience mean 5 min, 8-hour shift (480 min), nearest-driver policy.
- Base case result (60 replications, 95%): d(n) = 0.209 +/- 0.019 min, busy utilization 84.4%, rider wait about 3.5 min, abandonment 4.4%.
- 30 drivers with nearest dispatch meet the target (at most 5% abandonment, d(n) below 0.25 min); with random dispatch 35 drivers are needed.

## Rebuilding this kit (before the demo, on the team's machine)

From the repository root, with the repo's virtual environment (not the system Python, which lacks nbformat): `.venv/bin/python scripts/make_demo_kit.py`. The zip appears in `dist/`.

## Optional: run it with Python (only if there is time and Python)

Not needed for the demo. From the repository (not from this kit): `python -m venv .venv`, `pip install -r requirements.txt`, then see the README section "Reproduce everything".
