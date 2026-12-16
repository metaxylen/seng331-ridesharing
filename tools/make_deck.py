"""Build the class presentation: slides/SENG331_RideSharing.html (and, with --pdf, the PDF backup).

The deck is one self-contained HTML file: fonts are embedded, charts are inline SVG drawn here
from results/ at the size they are shown, and slide 13 fills the screen with the live replay
(figures/replay3d.html when it exists at build time, else figures/replay.html). Behind the slides a
three.js city at dusk (tools/deck_city.js, three.js inlined from tools/vendor/) replays the event log of
replication 0: every car moves as the log says; each slide has its own camera shot and dimming.
All numbers come from results/*.json and results/*.csv; base-case inputs come from SimConfig;
speakers and timing come from the timeline table in slides/demo_script.md.

Run from the repo root:

    .venv/bin/python tools/make_deck.py            # writes the HTML deck
    .venv/bin/python tools/make_deck.py --pdf      # also prints slides/SENG331_RideSharing.pdf
    .venv/bin/python tools/make_deck.py --png DIR  # also writes one PNG per slide (1920x1080) into DIR

--pdf and --png need Google Chrome or Chromium (run headless, no window opens).

In the browser: Right / Space / PageDown = next step, Left / PageUp = back, Home / End,
F = full screen, P = presenter window (notes, speaker, timer), B = black screen,
M = motion on/off (also off under prefers-reduced-motion). Checks: ?still (static frames, as printed),
?mid=0.5#N (a frame half way through the move into slide N), ?bench (frame rate, in the page title).
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import math
import pickle
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ridesim import plots
from ridesim.config import SimConfig
from ridesim.geometry import pickup_time
from ridesim.replay import replay_data
from ridesim.stats import time_average

RES = ROOT / "results"
FIG = ROOT / "figures"
SLIDES = ROOT / "slides"
OUT = SLIDES / "SENG331_RideSharing.html"
PDF = SLIDES / "SENG331_RideSharing.pdf"
W, H = 1920, 1080        # slide size in CSS px
PX = 128                 # side margin

# ---------------------------------------------------------------- colours
# One dark cinematic palette over the night city; the meaning colours are the replay's:
# amber = nearest dispatch / the key number, slate = random dispatch, red = gave up. No green, no white pages.
PAPER, INK, MUTED, RULE = "#0E1224", "#ECE9E2", "#9BA1B6", "#2B3150"   # PAPER = panel colour behind marks
NIGHT, NIGHT_INK, NIGHT_MUTED, NIGHT_RULE = "#0A0D1A", INK, MUTED, RULE
AMBER = "#FFB000"        # nearest dispatch / the key number (the replay's colour for nearest)
ORANGE = AMBER
RANDOM = "#8A93A8"       # random dispatch (slate)
RED = "#FF5A4F"          # abandonment
NODE, NODE_DIM = "#151A33", "#1C2242"

# ---------------------------------------------------------------- data
S = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
V = json.loads((RES / "verification.json").read_text(encoding="utf-8"))
EFF = pd.read_csv(RES / "exp_factorial_effects.csv")
SWEEP = pd.read_csv(RES / "exp_sweep_summary.csv")
PTS = pd.read_csv(RES / "exp_factorial_points.csv")
SEQ = pd.read_csv(RES / "sequential_history.csv")
PILOT = S["pilot"]
ADJ = PILOT["adjusted_ci"]
HL = S["headline"]                     # Law's d(n): avg_time_in_queue_all
IM = S["input_model"]
RUN = S["recorded_replication"]["summary"]
with open(RES / "base_replication.pkl", "rb") as _fh:
    BASE_RUN = pickle.load(_fh)        # replication 0 of the base case, with its event log
N_TESTS = int(re.search(r"(\d+) passed", (RES / "pytest_output.txt").read_text(encoding="utf-8")).group(1))
CFG = SimConfig()
v1, v4, v5, v7, v8 = V["V1"], V["V4"], V["V5"], V["V7"], V["V8"]
CHECKS_PASS = [  # the pass rule of each V&V check, applied to the recorded results
    all(r["balanced"] for r in v1),
    V["V2"]["same_replication_identical"] and V["V2"]["other_replication_differs"],
    V["V3"]["violations"] == 0,
    v4["inf_patience_abandoned"] == 0,
    v5["max_Q"] == 0 and v5["n_abandoned"] == 0,
    all(c["all_identical"] for c in V["V6"].values()),
    max(v7["rel_error_L"], v7["rel_error_Q"]) < 0.01,
    v8["rel_error"] <= v8["tolerance"],
]
TARGET_AB, TARGET_D = 0.05, 0.25       # our service target (assumption, notebook section 8.4)


def eff(effect: str, response: str) -> float:
    return float(EFF[(EFF.effect == effect) & (EFF.response == response)].iloc[0]["mean"])


def sweep(n: int, policy: str, col: str) -> float:
    return float(SWEEP[(SWEEP.n_drivers == n) & (SWEEP.policy == policy)].iloc[0][col])


def meets(n: int, policy: str) -> bool:
    return (sweep(n, policy, "abandonment_rate_mean") <= TARGET_AB
            and sweep(n, policy, "avg_time_in_queue_all_mean") < TARGET_D)


def fleet_needed(policy: str) -> int:
    return min(n for n in sorted(SWEEP.n_drivers.unique()) if meets(n, policy))


def nearest_never_worse(df: pd.DataFrame, keys: list[str]) -> bool:
    cols = ["avg_rider_wait_mean", "avg_time_in_queue_all_mean", "abandonment_rate_mean"]
    w = df.pivot_table(index=keys, columns="policy", values=cols)
    return all((w[(c, "nearest")] <= w[(c, "random")]).all() for c in cols)


N_NEAR, N_RAND = fleet_needed("nearest"), fleet_needed("random")
N_SETTINGS = len(PTS) // 2 + SWEEP.n_drivers.nunique()   # 8 factorial points + 6 fleet sizes
NEVER_WORSE = (nearest_never_worse(PTS, ["n_drivers", "demand_scale"])
               and nearest_never_worse(SWEEP, ["n_drivers"]))
assert all(CHECKS_PASS) and NEVER_WORSE and N_NEAR == CFG.n_drivers, "a slide claim no longer holds"

WAIT_R, WAIT_N = (sweep(N_NEAR, p, "avg_rider_wait_mean") for p in ("random", "nearest"))
AB_R, AB_N = (sweep(N_NEAR, p, "abandonment_rate_mean") for p in ("random", "nearest"))
D_R, D_N = (sweep(N_NEAR, p, "avg_time_in_queue_all_mean") for p in ("random", "nearest"))
WAIT_CUT = (WAIT_R - WAIT_N) / WAIT_R
N_SWEEP = int(S["sweep"]["n_per_point"])
N_FACT = int(S["factorial"]["n_per_point"])
B_AVG = time_average(BASE_RUN.b_trace, CFG.horizon_min)
Q_AVG = time_average(BASE_RUN.q_trace, CFG.horizon_min)


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f} %"


def signed(x: float, fmt: str = "+.2f") -> str:
    return format(x, fmt).replace("-", "−")


# ---------------------------------------------------------------- timeline from the demo script
def timeline() -> list[dict]:
    """Rows of the timeline table in slides/demo_script.md: slide, title, speaker, time, ends at."""
    rows = []
    for line in (SLIDES / "demo_script.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(\d+)\s*\|([^|]+)\|([^|]+)\|\s*(\d+:\d\d)\s*\|\s*(\d+:\d\d)\s*\|", line)
        if m:
            rows.append({"no": int(m[1]), "title": m[2].strip(), "speaker": m[3].strip(),
                         "time": m[4], "ends": m[5]})
    return rows


# ---------------------------------------------------------------- SVG charts (matplotlib, drawn 1:1)
def _rc(dark: bool = False) -> dict:
    ink, muted, rule = (NIGHT_INK, NIGHT_MUTED, NIGHT_RULE) if dark else (INK, MUTED, RULE)
    return {"font.family": "DejaVu Sans", "font.size": 34, "svg.fonttype": "none",
            "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": muted,
            "axes.labelcolor": muted, "xtick.color": muted, "ytick.color": muted, "text.color": ink,
            "axes.linewidth": 1.6, "xtick.major.width": 1.6, "ytick.major.width": 1.6,
            "xtick.major.size": 8, "ytick.major.size": 0, "xtick.labelsize": 34, "ytick.labelsize": 34,
            "axes.labelsize": 34, "grid.color": rule, "grid.linewidth": 1.4, "axes.facecolor": "none"}


def _svg(fig) -> str:
    """Figure -> inline SVG where 1 user unit = 1 CSS px. figsize is given in px / 72."""
    buf = io.StringIO()
    with plt.rc_context({"svg.fonttype": "none", "svg.hashsalt": "seng331-deck"}):
        fig.savefig(buf, format="svg", transparent=True)
    plt.close(fig)
    s = buf.getvalue()
    s = s[s.index("<svg"):]
    s = re.sub(r'(<svg[^>]*?) width="([\d.]+)pt" height="([\d.]+)pt"',
               lambda m: f'{m[1]} width="{float(m[2]):.0f}" height="{float(m[3]):.0f}"', s, count=1)
    s = s.replace("DejaVu Sans", "IBM Plex Sans")
    # artists with gid "stepN_x" become reveal steps; "draw_", "growl_", "growr_", "pop_" and "wipe_"
    # mark what animates in when the slide opens (lines trace, bars grow, dots and labels appear)
    s = re.sub(r'<g id="step(\d+)_\w+"', r'<g class="step" data-step="\1"', s)
    s = re.sub(r'<g id="(draw|growl|growr|pop|wipe)_\w+"', r'<g class="anim-\1"', s)
    return re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.DOTALL)


def _fig(w: int, h: int, dark: bool = False, **kw):
    with plt.rc_context(_rc(dark)):
        fig, ax = plt.subplots(figsize=(w / 72, h / 72), **kw)
    return fig, ax


PLAYHEAD: dict = {}     # where minute 0 and minute 480 sit in the slide 8 chart (for the live playhead)


def chart_shift(w: int, h: int) -> str:
    """Replication 0: busy drivers B(t) on top, waiting riders Q(t) below, shared time axis."""
    t_end = CFG.horizon_min
    with plt.rc_context(_rc()):
        fig, (ab, aq) = plt.subplots(2, 1, figsize=(w / 72, h / 72), sharex=True,
                                     gridspec_kw={"height_ratios": [1, 1], "hspace": 0.32})
        tb, vb = plots._step_xy(BASE_RUN.b_trace, t_end)
        tq, vq = plots._step_xy(BASE_RUN.q_trace, t_end)
        ab.step(tb, vb, where="post", color=INK, linewidth=2.6)[0].set_gid("draw_b")
        ab.axhline(CFG.n_drivers, color=MUTED, linestyle=(0, (4, 4)), linewidth=1.6)
        ab.set_ylim(0, CFG.n_drivers * 1.12)
        ab.set_yticks([0, CFG.n_drivers])
        ab.text(t_end, CFG.n_drivers * 1.12, "busy drivers B(t)", ha="right", va="bottom", fontsize=36,
                color=INK, fontweight="bold")
        aq.fill_between(tq, vq, step="post", color=ORANGE, alpha=0.9, linewidth=0).set_gid("wipe_q")
        aq.set_ylim(0, max(vq) * 1.15)
        aq.set_yticks([0, int(max(vq))])
        aq.text(t_end, max(vq) * 1.15, "waiting riders Q(t)", ha="right", va="bottom", fontsize=36,
                color=ORANGE, fontweight="bold")
        k = int(np.argmax(vq))
        aq.annotate(f"peak {int(vq[k])}", (tq[k], vq[k]), xytext=(-14, -4), textcoords="offset points",
                    ha="right", va="top", fontsize=34, color=INK)
        for ax in (ab, aq):
            ax.set_xlim(0, t_end)
            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="y", length=0, pad=12)
        aq.set_xticks([0, 120, 240, 360, 480])
        aq.set_xlabel("minute of the shift", labelpad=10)
        fig.subplots_adjust(left=0.05, right=0.99, top=0.9, bottom=0.17)
        top, low = ab.get_position(), aq.get_position()
        PLAYHEAD.update(x0=top.x0 * w, x1=top.x1 * w, y0=(1 - top.y1) * h, y1=(1 - low.y0) * h, t_end=t_end)
    return _svg(fig)


def chart_halfwidth(w: int, h: int) -> str:
    """Half-width of the d(n) interval against the number of replications, base case, with beta."""
    seq = SEQ[SEQ.group == "base"].sort_values("n")
    beta = PILOT["beta_min"]
    fig, ax = _fig(w, h)
    ax.axhspan(0, beta, color=ORANGE, alpha=0.12, linewidth=0, zorder=0)
    ax.axhline(beta, color=ORANGE, linewidth=2.2, zorder=1)
    ax.text(1, beta * 0.5, f"goal: half-width ≤ β = {beta:g} min", ha="left", va="center", fontsize=34,
            color=ORANGE, fontweight="bold")
    labels = {10: "pilot", int(PILOT["n_star_pilot"]): "formula n*", int(PILOT["n_final"]): "stop"}
    pts = list(seq.itertuples())
    for i, r in enumerate(pts):
        step = 1 if i == 0 else (2 if i == 1 else 3)
        ok = r.half_width <= beta
        if i:
            p = pts[i - 1]
            ln = ax.plot([p.n, r.n], [p.half_width, r.half_width], color=INK, linewidth=2.4, zorder=2)[0]
            ln.set_gid(f"step{step}_l{i}")
        dot = ax.scatter([r.n], [r.half_width], s=420, color=ORANGE if ok else INK, zorder=3,
                         edgecolors=PAPER, linewidths=3)
        dot.set_gid(f"step{step}_d{i}")
        name = labels.get(int(r.n))
        if not name:
            continue
        txt = f"n = {int(r.n)}  {name}"
        t = ax.annotate(f"{txt}\n±{r.half_width:.3f}", (r.n, r.half_width), xytext=(0, -30) if ok else (0, 26),
                        textcoords="offset points", ha="right" if ok else "center", va="top" if ok else "bottom",
                        fontsize=34,
                        linespacing=1.15,
                        color=ORANGE if ok else INK, fontweight="bold" if ok or i == 0 else "normal")
        t.set_gid(f"step{step}_t{i}")
    ax.set_xlim(0, seq.n.max() + 6)
    ax.set_ylim(0, max(seq.half_width) * 1.5)
    ax.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.02))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))
    ax.set_xlabel("replications n", labelpad=10)
    ax.set_ylabel("half-width of d(n), min", labelpad=14)
    ax.grid(axis="y")
    ax.tick_params(axis="y", length=0, pad=10)
    ax.spines["left"].set_visible(False)
    fig.subplots_adjust(left=0.13, right=0.98, top=0.97, bottom=0.17)
    return _svg(fig)


def chart_effects(w: int, h: int) -> str:
    """Main effects of the 2^3 design on d(n) and on the rider wait (high - low)."""
    factors = [("n_drivers", "Drivers 20 → 30", INK), ("demand_scale", "Demand ×0.8 → ×1.2", INK),
               ("policy", "Random → nearest", ORANGE)]
    with plt.rc_context(_rc()):
        fig, axes = plt.subplots(1, 2, figsize=(w / 72, h / 72), sharey=True, gridspec_kw={"wspace": 0.12})
    for ax, (resp, title) in zip(axes, [(HL, "delay in queue d(n), min"), ("avg_rider_wait", "rider wait, min")]):
        vals = [eff(f, resp) for f, _, _ in factors]
        bars = ax.barh(range(3), vals, height=0.56, color=[c for *_, c in factors], zorder=2)
        for i, (v, bar) in enumerate(zip(vals, bars)):
            bar.set_gid(f"{'growl' if v >= 0 else 'growr'}_{resp}{i}")
            ax.text(v + (0.05 if v >= 0 else -0.05), i, signed(v), va="center",
                    ha="left" if v >= 0 else "right", fontsize=38, fontweight="bold",
                    color=factors[i][2]).set_gid(f"pop_{resp}{i}")
        ax.axvline(0, color=INK, linewidth=2)
        ax.set_xlim(-1.75, 1.4)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.set_title(title, loc="center", fontsize=38, color=INK, fontweight="bold", pad=24)
        ax.tick_params(axis="y", length=0, pad=18)
    axes[0].set_yticks(range(3))
    axes[0].set_yticklabels([lab for _, lab, _ in factors], fontsize=38, color=INK)
    axes[0].set_ylim(2.6, -0.6)
    fig.subplots_adjust(left=0.23, right=0.97, top=0.86, bottom=0.03)
    return _svg(fig)


def chart_sweep(w: int, h: int) -> str:
    """Abandonment rate against fleet size (25 to 40 drivers), both policies, with the 5 % target."""
    fig, ax = _fig(w, h)
    ns = [n for n in sorted(SWEEP.n_drivers.unique()) if n >= 25]
    ax.axhline(TARGET_AB, color=RED, linewidth=2.2, linestyle=(0, (6, 4)))
    ax.text(ns[-1] + 0.3, TARGET_AB + 0.004, "target ≤ 5 %", ha="right", va="bottom", fontsize=34, color=RED)
    for policy, color in (("random", RANDOM), ("nearest", ORANGE)):
        y = [sweep(n, policy, "abandonment_rate_mean") for n in ns]
        ax.plot(ns, y, color=color, linewidth=4, zorder=2, solid_capstyle="round")[0].set_gid(f"draw_{policy}")
        ax.scatter(ns, y, s=150, color=color, zorder=3).set_gid(f"pop_d{policy}")
        ax.text(ns[0] - 0.4, y[0] + (0.012 if policy == "random" else -0.012), policy, ha="right",
                va="center", fontsize=38, fontweight="bold", color=color)
        need = fleet_needed(policy)
        yn = sweep(need, policy, "abandonment_rate_mean")
        ax.scatter([need], [yn], s=900, facecolors="none", edgecolors=color, linewidths=4,
                   zorder=4).set_gid(f"pop_c{policy}")
        right = policy == "random"
        ax.annotate(f"{need} drivers", (need, yn), xytext=(24, 24) if right else (-28, -28),
                    textcoords="offset points", ha="left" if right else "right", va="bottom" if right else "top",
                    fontsize=38, fontweight="bold", color=color)
    ax.set_xlim(ns[0] - 4.2, ns[-1] + 0.6)
    ax.set_ylim(0, 0.18)
    ax.set_xticks(ns)
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.05))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("drivers in the fleet", labelpad=10)
    ax.set_ylabel("riders who give up", labelpad=14)
    ax.grid(axis="y")
    ax.tick_params(axis="y", length=0, pad=10)
    ax.spines["left"].set_visible(False)
    fig.subplots_adjust(left=0.12, right=0.98, top=0.97, bottom=0.17)
    return _svg(fig)


# ---------------------------------------------------------------- hand-drawn SVG
def svg_lifecycle() -> str:
    """Slide 2: the life of one request, with the waiting branch that can end in abandonment."""
    w, h = 1664, 440
    xs = [40, 560, 1080, 1600]
    y0 = 120
    names = ["request", "matched", "picked up", "dropped off"]
    gaps = ["free driver: at once", "drive to rider", "trip"]
    o = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="diagram">']
    o.append(f'<path d="M{xs[0]},{y0}H{xs[-1]}" stroke="{INK}" stroke-width="5"/>')
    for i, (x, n) in enumerate(zip(xs, names)):
        o.append(f'<circle cx="{x}" cy="{y0}" r="20" fill="{PAPER}" stroke="{INK}" stroke-width="5"/>')
        anchor = "start" if i == 0 else ("end" if i == 3 else "middle")
        o.append(f'<text x="{x - (16 if i == 0 else 0) + (16 if i == 3 else 0)}" y="{y0 - 50}" '
                 f'text-anchor="{anchor}" class="t40 b">{n}</text>')
    for i, g in enumerate(gaps):
        o.append(f'<text x="{(xs[i] + xs[i + 1]) / 2}" y="{y0 + 66}" text-anchor="middle" class="t36 m">{g}</text>')
    # waiting branch
    yb = 330
    o.append(f'<path d="M{xs[0]},{y0 + 20}V{yb}H{xs[1] - 60}" fill="none" stroke="{INK}" stroke-width="4" '
             f'stroke-dasharray="2 12" stroke-linecap="round"/>')
    o.append(f'<path d="M{xs[1] - 60},{yb}H{xs[1]}V{y0 + 20}" fill="none" stroke="{INK}" stroke-width="4" '
             f'stroke-dasharray="2 12" stroke-linecap="round"/>')
    o.append(f'<text x="{xs[0] + 34}" y="{yb + 62}" class="t36">no free driver: waits in one line</text>')
    o.append(f'<path d="M{xs[1]},{yb}H{xs[2] - 220}" stroke="{RED}" stroke-width="4" stroke-dasharray="14 10"/>')
    o.append(f'<circle cx="{xs[2] - 200}" cy="{yb}" r="16" fill="{RED}"/>')
    o.append(f'<text x="{xs[2] - 168}" y="{yb + 13}" class="t40 b" fill="{RED}">gives up when patience runs out</text>')
    o.append("</svg>")
    return "".join(o)


def svg_city() -> str:
    """Slide 3: one rider, a near driver and a far driver in the unit-square city."""
    s, pad = 600, 10
    rider, near, far = (0.62, 0.36), (0.74, 0.47), (0.12, 0.88)
    def p(q):
        return q[0] * s + pad, (1 - q[1]) * s + pad
    def d(a, b):
        return math.dist(a, b)
    o = [f'<svg viewBox="0 0 {s + 2 * pad} {s + 2 * pad}" width="{s + 2 * pad}" height="{s + 2 * pad}" class="diagram">']
    o.append(f'<rect x="{pad}" y="{pad}" width="{s}" height="{s}" fill="{NODE}" stroke="{RULE}" stroke-width="3"/>')
    for k in range(1, 6):
        c = pad + s * k / 6
        o.append(f'<path d="M{c:.0f},{pad}V{pad + s}M{pad},{c:.0f}H{pad + s}" stroke="{RULE}" stroke-width="2"/>')
    (rx, ry), (nx, ny), (fx, fy) = p(rider), p(near), p(far)
    o.append(f'<path d="M{fx},{fy}L{rx},{ry}" stroke="{RANDOM}" stroke-width="5" stroke-dasharray="14 10"/>')
    o.append(f'<path d="M{nx},{ny}L{rx},{ry}" stroke="{ORANGE}" stroke-width="7" stroke-linecap="round"/>')
    o.append(f'<circle cx="{fx}" cy="{fy}" r="18" fill="{RANDOM}"/>')
    o.append(f'<circle cx="{nx}" cy="{ny}" r="18" fill="{ORANGE}"/>')
    o.append(f'<circle cx="{rx}" cy="{ry}" r="20" fill="{PAPER}" stroke="{INK}" stroke-width="6"/>')
    o.append(f'<text x="{rx - 30}" y="{ry + 58}" text-anchor="middle" class="t36 b">rider</text>')
    o.append(f'<text x="{nx + 30}" y="{ny - 10}" class="t36 b" fill="{ORANGE}">'
             f'{pickup_time(d(near, rider)):.1f} min</text>')
    o.append(f'<text x="{fx + 30}" y="{fy - 26}" class="t36 b" fill="{RANDOM}">'
             f'{pickup_time(d(far, rider)):.1f} min</text>')
    o.append("</svg>")
    return "".join(o)


def svg_event_graph() -> str:
    """Slide 4: the event graph, built edge by edge: steps 1-5 add the edges, the last one is the
    dashed cancelling edge."""
    w, h = 1664, 660
    bw, bh = 260, 120
    top, low = 200, 520
    nodes = {"Run": (170, top), "Arrival": (620, top), "Assign": (1070, top), "Pickup": (1494, top),
             "End": (170, low), "Abandon": (620, low), "Dropoff": (1494, low)}
    o = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="diagram">',
         ('<defs>'
         f'<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
         f'<path d="M0,0L10,5L0,10z" fill="{INK}"/></marker>'
         f'<marker id="ahr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
         f'<path d="M0,0L10,5L0,10z" fill="{RED}"/></marker>'
         f'<marker id="aho" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
         f'<path d="M0,0L10,5L0,10z" fill="{ORANGE}"/></marker></defs>')]

    def edge(x1, y1, x2, y2, label="", lx=None, ly=None, anchor="middle", color=INK, marker="ah", dash=""):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        s = (f'<path class="edge" d="M{x1},{y1}L{x2},{y2}" fill="none" stroke="{color}" stroke-width="4"{da} '
             f'marker-end="url(#{marker})"/>')
        if label:
            s += (f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" class="t34" fill="{color}">{label}</text>')
        return s

    L = lambda n: nodes[n][0] - bw / 2
    R = lambda n: nodes[n][0] + bw / 2
    T = lambda n: nodes[n][1] - bh / 2
    B = lambda n: nodes[n][1] + bh / 2
    X = lambda n: nodes[n][0]
    x0, y0 = X("Arrival"), T("Arrival")
    steps = [
        # 1: the run starts the arrivals and ends the shift; an arrival schedules the next one
        [edge(R("Run"), top, L("Arrival") - 4, top),
         (f'<path class="edge" d="M{x0 - 60},{y0}V{y0 - 70}H{x0 + 60}V{y0 - 4}" fill="none" stroke="{INK}" '
          f'stroke-width="4" marker-end="url(#ah)"/><text x="{x0 + 84}" y="{y0 - 52}" class="t34">next arrival</text>'),
         edge(X("Run"), B("Run"), X("Run"), T("End") - 4, "480 min", X("Run") + 20, (top + low) / 2 + 12, "start")],
        # 2: a free driver: assign, pickup, drop-off
        [edge(R("Arrival"), top, L("Assign") - 4, top, "driver free", (R("Arrival") + L("Assign")) / 2, top - 24),
         edge(R("Assign"), top, L("Pickup") - 4, top, "2–8 min", (R("Assign") + L("Pickup")) / 2, top - 24),
         edge(X("Pickup"), B("Pickup"), X("Pickup"), T("Dropoff") - 4, "trip", X("Pickup") + 20,
              (top + low) / 2 + 12, "start")],
        # 3: no free driver: the abandon is scheduled after the rider's patience
        [edge(X("Arrival"), B("Arrival"), X("Arrival"), T("Abandon") - 4, "no driver: patience",
              X("Arrival") + 20, (top + low) / 2 + 12, "start", RED, "ahr")],
        # 4: a drop-off hands the driver to the head of the line
        [edge(L("Dropoff"), low - 30, X("Assign") + 40, B("Assign") + 4, "", marker="aho", color=ORANGE),
         (f'<text x="{L("Dropoff") - 110}" y="{(top + low) / 2 + 60}" text-anchor="end" class="t34 b" '
          f'fill="{ORANGE}">line not empty</text>')],
        # 5: ... and cancels that rider's abandon (the cancelling edge)
        [edge(L("Dropoff"), low + 30, R("Abandon") + 4, low + 30, "", color=RED, marker="ahr", dash="14 10"),
         (f'<text x="{(L("Dropoff") + R("Abandon")) / 2}" y="{low + 76}" text-anchor="middle" class="t34 b" '
          f'fill="{RED}">cancels that rider’s abandon</text>')],
    ]
    for k, parts in enumerate(steps, start=1):
        o.append(f'<g class="step" data-step="{k}">{"".join(parts)}</g>')
    for name, (x, y) in nodes.items():
        stroke = RED if name == "Abandon" else (ORANGE if name == "Dropoff" else INK)
        fill = NODE if name not in ("Run", "End") else NODE_DIM
        o.append(f'<rect x="{x - bw / 2}" y="{y - bh / 2}" width="{bw}" height="{bh}" rx="16" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="4"/>')
        o.append(f'<text x="{x}" y="{y + 15}" text-anchor="middle" class="t44 b" fill="{stroke}">{name}</text>')
    o.append("</svg>")
    return "".join(o)


def svg_hist(values, lo: float, hi: float, bins: int, w: int = 480, h: int = 220, color: str = AMBER) -> str:
    """Slide 6: a histogram of one input as sampled in replication 0 (bars grow when the slide opens)."""
    counts, _ = np.histogram(np.clip(values, lo, hi), bins=bins, range=(lo, hi))
    top = counts.max()
    bwid = w / bins
    o = [f'<svg viewBox="0 -4 {w} {h + 50}" width="{w}" height="{h + 50}" class="diagram hist">']
    for i, c in enumerate(counts):
        bh = (h - 6) * c / top
        o.append(f'<rect class="bar" style="--i:{i}" x="{i * bwid + 1.5:.1f}" y="{h - bh:.1f}" width="{bwid - 3:.1f}" '
                 f'height="{bh:.1f}" rx="2" fill="{color}"/>')
    o.append(f'<path d="M0,{h}H{w}" stroke="{MUTED}" stroke-width="2"/>')
    o.append(f'<text x="0" y="{h + 40}" class="t30 m">{lo:g}</text>')
    o.append(f'<text x="{w}" y="{h + 40}" text-anchor="end" class="t30 m">{hi:g} min</text>')
    o.append("</svg>")
    return "".join(o)


def num(text: str) -> str:
    """A number that counts up when its slide opens; the text itself is the final value (PDF, still frames)."""
    return f'<span class="num">{text}</span>'


# ---------------------------------------------------------------- slides
def notes(*sentences: str) -> str:
    return " ".join(sentences)


def slide_list() -> list[dict]:
    """Each slide: theme, html body and speaker notes. Speaker/time come from demo_script.md."""
    hw = ADJ[HL]["half_width"]
    sl = []
    # 1 title
    sl.append({"theme": "night", "cls": "title", "shot": "title", "dim": 0, "body": """
<div class="title-text">
  <p class="eyebrow">SENG 331 &middot; Modeling and Simulation</p>
  <h1 class="hero">Ride-sharing dispatch in a city zone</h1>
  <p class="lead">A SimPy discrete-event simulation of one 8-hour shift</p>
  <p class="names">Alparslan Kılınç <span>220205001</span><br>Doruk Bayram Kılıç <span>230205038</span><br>Yiğit Burak Çetin <span>230204005</span></p>
</div>
<p class="credit">Behind us: replication 0, nearest dispatch, replayed from its event log</p>""",
        "notes": notes(
            "Hello, we are Alparslan, Doruk and Yiğit Burak.",
            "Our project is a discrete-event simulation of ride dispatch in one city zone, written in SimPy.",
            "The city behind us is real output: every car moves as the event log of one simulated shift says, "
            "amber roof light on the way to a rider, white with a rider on board. We draw the routes on the streets "
            "for readability; the travel times are the model's.",
            "In the next 12 minutes we show the model, how we checked it, and what it tells a dispatcher.",
            "Yiğit Burak starts with the problem.")})
    # 2 problem
    sl.append({"theme": "paper", "shot": "follow", "dim": 0.55, "body": f"""
<h2>A rider with no free driver waits, and may give up</h2>
<div class="center-block">{svg_lifecycle()}</div>
<div class="facts">
  <div><b>{num(f"{CFG.n_drivers}")}</b><span>drivers</span></div>
  <div><b>{num(f"{CFG.mean_interarrival_min * 60:.0f}")} s</b><span>between requests</span></div>
  <div><b>{num(f"{CFG.trip_mean_min:.0f}")} min</b><span>mean trip</span></div>
  <div><b>{num(f"{CFG.patience_mean_min:.0f}")} min</b><span>mean patience</span></div>
</div>""",
        "notes": notes(
            "We model one zone during one 8-hour shift. The camera follows one car on its way to a rider.",
            "When a request comes in and a driver is free, the request is matched at once. "
            "Otherwise the rider waits in one first-come-first-served line, and may lose patience and leave.",
            f"The base case has {CFG.n_drivers} drivers, a request every {CFG.mean_interarrival_min * 60:.0f} seconds, "
            f"trips of {CFG.trip_mean_min:.0f} minutes on average and a mean patience of "
            f"{CFG.patience_mean_min:.0f} minutes.",
            "We ask how long riders wait, how many give up, how busy drivers are, and what fleet size, "
            "dispatch policy and demand change.")})
    # 3 key decision
    lo, hi = CFG.pickup_min, CFG.pickup_max
    sl.append({"theme": "paper", "shot": "district", "dim": 0.7, "body": f"""
<h2>Pickup time grows with distance, so the dispatch rule matters</h2>
<div class="split">
  <div class="split-art">{svg_city()}</div>
  <div class="split-text">
    <p class="formula">pickup = {lo:g} + {hi - lo:g}&middot;<i>d</i>/&radic;2 min</p>
    <p class="big-line">{lo:g} min next door,<br>{hi:g} min across the city</p>
    <p class="quiet">Without positions, nearest and random dispatch would be the same policy.</p>
  </div>
</div>""",
        "notes": notes(
            "Every modeling decision is written down in section 1 of the notebook; this is the key one.",
            "The project text gives the pickup time as uniform between 2 and 8 minutes and calls it an approximate "
            "distance.",
            "We place riders and drivers in a unit square and map the distance linearly into the same 2 to 8 minutes.",
            "Without positions, sending the nearest driver and sending a random driver would be exactly the same "
            "policy, so the policy question would have no answer.")})
    # 4 event graph
    sl.append({"theme": "paper", "steps": 5, "shot": "graph", "dim": 0.78, "body": f"""
<h2>A drop-off hands the driver to the next rider and cancels their abandon</h2>
<div class="center-block eg">{svg_event_graph()}</div>""",
        "notes": notes(
            "Each box is an event; an arrow means this event schedules that one, with the delay on the arrow.",
            "Click: the run starts the arrivals and ends the shift after 480 minutes; every arrival schedules the "
            "next arrival.",
            "Click: if a driver is free, the arrival goes straight to Assign, then Pickup, then Dropoff.",
            "Click: if no driver is free, an Abandon is scheduled after the rider's patience.",
            "Click: the drop-off frees the driver. If the line is not empty, the driver takes the rider at the head "
            "of the line.",
            "Click: and that rider's Abandon is cancelled. This dashed edge is the cancelling edge.",
            "Alparslan shows how this graph became SimPy code.")})
    # 5 SimPy
    code = [
        ("def request_process(self, i):", ""),
        ("    rec = self.new_record(i)", ""),
        ("    if self.free:", "# a driver is free"),
        ("        self.assign(rec, ...)", ""),
        ("        return", ""),
        ("    got = self.env.event()", "# join the line"),
        ("    self.waiting.append((rec, got))", ""),
        ("    yield got | self.env.timeout(rec.patience_min)", "RACE"),
        ("    if not got.triggered:", "# patience won"),
        ("        self.waiting.remove((rec, got))", ""),
        ("        rec.t_abandon = self.env.now", ""),
    ]
    lines = []
    for c, cm in code:
        if cm == "RACE":
            lines.append(f'<span class="race">{html.escape(c)}</span>')
        else:
            lines.append(html.escape(c) + (f'  <span class="cm">{html.escape(cm)}</span>' if cm else ""))
    sl.append({"theme": "night", "steps": 1, "shot": "code", "dim": 0.82, "body": f"""
<h2>Each waiting rider races a driver against their patience</h2>
<pre class="code">{chr(10).join(lines)}</pre>
<p class="code-note step" data-step="1"><span class="swatch"></span>This one line is the cancelling edge: whichever comes first wins.</p>
<p class="src">Simplified from src/ridesim/model.py</p>""",
        "notes": notes(
            "There is one SimPy process per rider and one per driver trip.",
            "If a driver is free, the rider is assigned at once. Otherwise the rider joins the line and waits for "
            "whichever comes first: a driver, or the end of their patience.",
            "That 'or', got or timeout, is the cancelling edge of the event graph.",
            "When a driver is released, it pops the line and triggers the rider in the same step, so a timeout at "
            "exactly the same instant does not count as an abandonment.",
            "Doruk explains the random inputs.")})
    # 6 inputs
    reqs = sorted(BASE_RUN.requests, key=lambda r: r.t_request)
    gaps = np.diff([r.t_request for r in reqs])
    trips = [r.trip_min for r in reqs if r.trip_min is not None]
    picks = [r.pickup_min for r in reqs if r.pickup_min is not None]
    sl.append({"theme": "paper", "shot": "inputs", "dim": 0.74, "body": f"""
<h2>Sampled inputs hit their targets</h2>
<div class="cols3">
  <div><p class="k">between requests</p><p class="v">Exponential</p>{svg_hist(gaps, 0, 2.5, 20)}
    <p class="n">{num(f"{CFG.mean_interarrival_min:g}")} <small>min</small></p><p class="vs">mean, Poisson arrivals</p></div>
  <div><p class="k">trip time</p><p class="v">Lognormal</p>{svg_hist(trips, 0, 25, 20)}
    <p class="n">{num(f"{IM['trip_mean_sample']:.2f}")} <small>min</small></p>
    <p class="vs">sd {IM["trip_sd_sample"]:.2f} &middot; target {CFG.trip_mean_min:g} / {CFG.trip_sd_min:g}</p></div>
  <div><p class="k">pickup time</p><p class="v">From distance</p>{svg_hist(picks, CFG.pickup_min, CFG.pickup_max, 20)}
    <p class="n">{num(f"{IM['pickup_mean_sample']:.2f}")} <small>min</small></p><p class="vs">exact {IM["pickup_mean_analytic"]:.2f}</p></div>
</div>
<p class="band">6 random streams: every configuration sees the same riders</p>""",
        "notes": notes(
            f"Time between requests is exponential with a mean of {CFG.mean_interarrival_min:g} minutes.",
            f"Trip times are lognormal with mean {CFG.trip_mean_min:g} and standard deviation "
            f"{CFG.trip_sd_min:g}; numpy wants the parameters of the underlying normal, so we convert them first, "
            f"mu {IM['mu']:.3f} and sigma {IM['sigma']:.3f}. {IM['n_trips']:,} draws give "
            f"{IM['trip_mean_sample']:.2f} and {IM['trip_sd_sample']:.2f}.",
            f"The pickup time comes from the distance; its sample mean {IM['pickup_mean_sample']:.2f} matches the "
            f"exact value {IM['pickup_mean_analytic']:.2f}.",
            "Each replication has six random streams and draws every rider attribute on arrival, so every "
            "configuration sees exactly the same riders: common random numbers.",
            "The small histograms are the draws of one shift, replication 0.",
            "Alparslan shows how we checked the model.")})
    # 7 verification
    sl.append({"theme": "night", "shot": "street", "dim": 0.62, "body": f"""
<h2>The model matches queueing theory</h2>
<div class="hero-pair">
  <div><p class="huge">{num(f"{100 * v8['rel_error']:.1f}")}<small>%</small></p>
    <p class="cap">Erlang-C error, M/M/{v8["servers"]} special case<br><span>{v8["simulated_wq_min"]:.2f} vs {v8["erlang_c_wq_min"]:.2f} min exact</span></p></div>
  <div><p class="huge">{num(f"{100 * v7['rel_error_L']:.2f}")}<small>%</small></p>
    <p class="cap">Little&rsquo;s law error<br><span>L = {v7["avg_L"]:.2f} vs &lambda;W = {v7["lambda_x_time_in_system"]:.2f}</span></p></div>
</div>
<p class="band">{sum(CHECKS_PASS)} of {len(CHECKS_PASS)} checks pass &middot; {N_TESTS} unit tests pass</p>""",
        "notes": notes(
            "We checked the model in two ways.",
            f"Verification: checks V1 to V6 test the code itself, for example that every request is counted once "
            f"and that the same seed gives the same result. All pass, and so do {N_TESTS} unit tests.",
            f"Validation: with exponential trips and no pickup time our model is an M/M/{v8['servers']} queue, which "
            f"has an exact formula. Over {v8['n_replications']} long runs the queue delay is "
            f"{v8['simulated_wq_min']:.2f} minutes against {v8['erlang_c_wq_min']:.2f} exact, a "
            f"{100 * v8['rel_error']:.1f} percent error.",
            f"Little's law holds within {100 * v7['rel_error_L']:.2f} percent.")})
    # 8 one replication
    shift_svg = chart_shift(1664, 520)
    ph = PLAYHEAD
    sl.append({"theme": "night", "cls": "shift", "shot": "shift", "dim": 0, "body": f"""
<h2>One shift: the line is empty most of the time, with short bursts</h2>
<div class="live"><span>minute</span><b id="live-t">0</b><span>busy drivers</span><b id="live-b">0</b>
  <span>waiting</span><b id="live-q" class="q">0</b></div>
<div class="chart shift-chart">{shift_svg}
  <i class="playhead" style="left:{ph["x0"]:.0f}px;top:{ph["y0"]:.0f}px;height:{ph["y1"] - ph["y0"]:.0f}px"
     data-x0="{ph["x0"]:.1f}" data-x1="{ph["x1"]:.1f}" data-t="{ph["t_end"]:g}"></i></div>""",
        "notes": notes(
            "This is one replication, replication 0, minute by minute; it is the shift the city behind us is "
            "replaying, and the thin line on the chart is where the city is now.",
            f"Busy drivers climb to about {CFG.n_drivers} in the first 15 minutes and then move between about 12 and "
            f"{CFG.n_drivers}; on average {B_AVG:.1f} are busy.",
            f"The line of waiting riders is empty most of the time, with short bursts that peak at {RUN['max_Q']}; "
            f"its time average is {Q_AVG:.2f}.",
            f"In this run {RUN['n_abandoned']} of {RUN['n_requests']} riders gave up. But one run is one random draw, "
            "which is why we need replications.",
            "Doruk: how many replications?")})
    # 9 replications
    sl.append({"theme": "paper", "steps": 3, "shot": "busy", "dim": 0.78, "body": f"""
<h2>The pilot underestimated the variance: we need {PILOT["n_final"]} runs, not {PILOT["n_star_pilot"]}</h2>
<div class="chart-row">
  <div class="chart">{chart_halfwidth(1180, 640)}</div>
  <div class="aside">
    <p class="k">headline measure</p><p class="v">d(n): delay in line,<br>all riders</p>
    <p class="k">same rule, per point</p><p class="v">factorial {N_FACT}<br>fleet sweep {N_SWEEP}</p>
  </div>
</div>""",
        "notes": notes(
            "Our headline measure is Law's d(n), the average delay in the line over all riders, in minutes.",
            f"A pilot with 10 replications gives {PILOT['pilot_mean']:.3f} plus or minus "
            f"{PILOT['pilot_half_width']:.3f}. We want a half-width of at most {PILOT['beta_min']:g} minutes, about "
            "10 percent of the pilot mean.",
            f"Click: Law's formula says {PILOT['n_star_pilot']} replications, but at {PILOT['n_star_pilot']} the "
            f"half-width is still {PILOT['ci_at_pilot_n_star']['half_width']:.3f}, because the pilot underestimated "
            "the variance.",
            f"Click: the sequential procedure re-estimates the variance and stops at {PILOT['n_final']}, with "
            f"{ADJ[HL]['mean']:.3f} plus or minus {hw:.3f}. The same rule gives {N_FACT} replications per point for "
            f"the factorial and {N_SWEEP} for the sweep.")})
    # 10 factorial
    sl.append({"theme": "paper", "shot": "busy2", "dim": 0.78, "body": f"""
<h2>Fleet and demand move the delay; the policy moves the wait</h2>
<div class="chart">{chart_effects(1664, 560)}</div>
<p class="foot">2&sup3; design, {N_FACT} replications per point, effect = high level &minus; low level</p>""",
        "notes": notes(
            f"We ran a two-to-the-three factorial design with {N_FACT} replications at each of the 8 points.",
            f"Fleet size and demand are the big levers and pull in opposite directions: going from 20 to 30 drivers "
            f"cuts d(n) by {abs(eff('n_drivers', HL)):.2f} minutes, and 20 percent more demand adds "
            f"{eff('demand_scale', HL):.2f}.",
            f"The policy barely moves d(n), {signed(eff('policy', HL))} minutes, because the policy only matters when "
            "two or more drivers are free.",
            f"But it cuts the rider's wait until pickup by {abs(eff('policy', 'avg_rider_wait')):.2f} minutes, as "
            "much as ten more drivers.")})
    # 11 fleet
    sl.append({"theme": "paper", "shot": "busy3", "dim": 0.78, "body": f"""
<h2>With nearest dispatch {N_NEAR}&nbsp;drivers meet the target; random needs&nbsp;{N_RAND}</h2>
<div class="chart">{chart_sweep(1664, 620)}</div>
<p class="foot">Target: at most 5 % give up and d(n) &lt; {TARGET_D:g} min &middot; {N_SWEEP} replications per point</p>""",
        "notes": notes(
            "Now the dispatcher's question: how many drivers do we need?",
            f"Our target is that at most 5 percent of riders give up and d(n) stays under {TARGET_D:g} minutes.",
            f"With the nearest policy, {N_NEAR} drivers just meet it: {pct(AB_N)} give up. With random dispatch "
            f"{N_NEAR} drivers lose {pct(AB_R)}, and we need {N_RAND}.",
            "Below 25 drivers the system is overloaded: at 15 drivers almost half the riders leave under both "
            "policies, so the chart starts at 25.")})
    # 12 policy
    sl.append({"theme": "paper", "shot": "busy4", "dim": 0.7, "body": f"""
<h2>Sending the nearest driver cuts the wait by {WAIT_CUT * 100:.0f} %</h2>
<div class="compare">
  <div class="row"><p class="lbl">rider wait until pickup</p>
    <p class="from">{num(f"{WAIT_R:.2f}")}</p><p class="arrow">&rarr;</p><p class="to">{num(f"{WAIT_N:.2f}")}<small> min</small></p></div>
  <div class="row"><p class="lbl">riders who give up</p>
    <p class="from">{num(f"{100 * AB_R:.1f}")}</p><p class="arrow">&rarr;</p><p class="to">{num(f"{100 * AB_N:.1f}")}<small> %</small></p></div>
  <div class="legend-line"><span class="r">random</span><span class="n">nearest</span></div>
</div>
<p class="foot">{N_NEAR} drivers, {N_SWEEP} replications &middot; nearest is never worse at any of the {N_SETTINGS} settings we ran</p>""",
        "notes": notes(
            f"At {N_NEAR} drivers, switching from random to nearest dispatch cuts the rider's wait from "
            f"{WAIT_R:.2f} to {WAIT_N:.2f} minutes, and abandonment from {pct(AB_R)} to {pct(AB_N)}.",
            "Nearest was never worse: at all 8 factorial points and all 6 fleet sizes, for the wait, d(n) and "
            "abandonment.",
            "The reason is simple: a nearer driver means a shorter drive, so the rider is picked up sooner and the "
            "driver is free again sooner.",
            "Yiğit Burak makes this visible.")})
    # 13 live replay: the 3D replay when figures/replay3d.html exists at build time, else the 2D one
    has_3d = (FIG / "replay3d.html").exists()
    demo_src = "../figures/replay3d.html" if has_3d else "../figures/replay.html"
    # for the PDF and still frames: the poster frame of the replay (an iframe does not print), minute 242 of
    # the replay that slide 13 plays; the 3D one fills the slide like the live replay does
    poster_png = "slide_replay3d_poster.png" if has_3d else "slide_replay_poster.png"
    poster = base64.b64encode((FIG / poster_png).read_bytes()).decode()
    sl.append({"theme": "night", "cls": "demo", "shot": "demo", "dim": 0, "body": f"""
<div class="demo-frame{'' if has_3d else ' d2'}"><iframe data-src="{demo_src}" src="about:blank" title="Live replay of one shift"></iframe></div>
<img class="demo-still{' s3' if has_3d else ''}" alt="The replay at minute 242" src="data:image/png;base64,{poster}">
<div class="demo-title"><h2>Same riders. Random dispatch sends drivers across town.</h2></div>""",
        "notes": notes(
            "This replay draws the event log of replication 0; it does not run its own simulation.",
            "Grey is a free driver, amber is a driver on the way to a rider, with a line to that rider, white carries "
            "a rider, and a red ring is a waiting rider whose ring shrinks with their patience.",
            "Random dispatch is on the left, nearest on the right: the same riders at the same times and places; "
            "only the dispatch rule differs.",
            "Click the replay, press 3 for 16 times speed and Space to play. Point at the long amber lines on the "
            "left and the short ones on the right. At minute 480 read the counters, then scroll to Results at a "
            "glance. Click outside the replay (the thin frame) to give the keys back to the slides.",
            "Alparslan sums up.")})
    # 14 conclusions
    sl.append({"theme": "paper", "cls": "concl", "shot": "wide", "dim": 0.62, "body": f"""
<h2>Send the nearest free driver; {N_NEAR}&nbsp;drivers serve the base demand</h2>
<div class="verdict">
  <div class="near"><p class="mega">{num(str(N_NEAR))}</p><p class="cap"><b>nearest</b> dispatch</p></div>
  <div class="rand"><p class="mega">{num(str(N_RAND))}</p><p class="cap">random dispatch</p></div>
</div>
<div class="takeaways">
  <div><p class="k">checked</p><p class="v">{sum(CHECKS_PASS)}/{len(CHECKS_PASS)} checks pass, Erlang-C within {100 * v8["rel_error"]:.1f} %</p></div>
  <div><p class="k">base case</p><p class="v">{100 * ADJ["utilization_busy"]["mean"]:.0f} % busy, {ADJ["avg_rider_wait"]["mean"]:.1f} min wait, {pct(ADJ["abandonment_rate"]["mean"])} give up</p></div>
</div>
<p class="foot">Limits: unit-square city, constant demand, assumed distributions</p>""",
        "notes": notes(
            f"The model is checked: all {len(CHECKS_PASS)} checks pass and it matches Erlang-C within "
            f"{100 * v8['rel_error']:.1f} percent.",
            f"The base case is busy but stable: drivers are busy {100 * ADJ['utilization_busy']['mean']:.0f} percent "
            f"of the time, riders wait {ADJ['avg_rider_wait']['mean']:.1f} minutes for pickup, d(n) is "
            f"{ADJ[HL]['mean']:.2f} plus or minus {hw:.3f} minutes, and {pct(ADJ['abandonment_rate']['mean'])} give "
            "up.",
            f"Our answer: always send the nearest free driver; then {N_NEAR} drivers meet the target, against "
            f"{N_RAND} with random dispatch.",
            "The limits: the city is a unit square, demand is constant over the shift, and the distributions are "
            "assumed, not fitted to data.")})
    # 15 questions
    sl.append({"theme": "night", "cls": "end", "shot": "close", "dim": 0, "body": """
<div class="title-text">
  <h1 class="hero">Thank you.<br>Questions?</h1>
  <p class="names">Alparslan Kılınç <span>220205001</span><br>Doruk Bayram Kılıç <span>230205038</span><br>Yiğit Burak Çetin <span>230204005</span></p>
  <p class="lead small">Notebook, code and the replay: SENG331_RideSharing.ipynb</p>
</div>""",
        "notes": notes(
            "Thank you, we are happy to take questions.",
            "All three of us stand at the front; each question is answered by the person who presented that part.",
            "Short answers to the questions we expect are in slides/demo_script.md.")})
    return sl


# ---------------------------------------------------------------- page
def font_faces() -> str:
    faces = []
    for f in sorted((SLIDES / "fonts").glob("*.woff2")):
        m = re.match(r"ibm-plex-(sans|mono)-(latin(?:-ext)?)-(\d+)-normal", f.stem)
        family = "IBM Plex Sans" if m[1] == "sans" else "IBM Plex Mono"
        rng = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,"
               "U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD" if m[2] == "latin" else
               "U+0100-02AF,U+0304,U+0308,U+0329,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,"
               "U+2113,U+2C60-2C7F,U+A720-A7FF")
        data = base64.b64encode(f.read_bytes()).decode()
        faces.append(f"@font-face{{font-family:'{family}';font-weight:{m[3]};font-style:normal;font-display:block;"
                     f"src:url(data:font/woff2;base64,{data}) format('woff2');unicode-range:{rng}}}")
    return "\n".join(faces)


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:var(--night);overflow:hidden}
body{font-family:'IBM Plex Sans',system-ui,sans-serif;-webkit-font-smoothing:antialiased;
  font-feature-settings:'tnum' 1;color:var(--ink)}
#city{position:fixed;inset:0;width:100vw;height:100vh;display:block;z-index:0;transition:filter 1.1s ease}
#scrim{position:fixed;inset:0;z-index:1;pointer-events:none;opacity:0;transition:opacity 1.1s cubic-bezier(.4,0,.2,1);
  background:radial-gradient(120% 90% at 50% 45%,rgba(10,13,26,.88),rgba(6,8,16,.97))}
.no-webgl #scrim{opacity:1!important}
#stage{position:absolute;left:50%;top:50%;width:1920px;height:1080px;transform-origin:0 0;z-index:2}
.slide{position:absolute;inset:0;z-index:0;width:1920px;height:1080px;padding:96px 128px 0;overflow:hidden;
  opacity:0;visibility:hidden;pointer-events:none;transition:opacity .45s ease,visibility 0s linear .45s;
  background-size:cover;background-position:center}
.slide.on{opacity:1;visibility:visible;pointer-events:auto;transition:opacity .7s ease .4s,visibility 0s}
.slide>*{transform:translateY(22px);opacity:0;transition:transform 1s cubic-bezier(.2,.7,.2,1),opacity .8s ease}
.slide.on>*{transform:none;opacity:1}
.slide.on>*:nth-child(1){transition-delay:.4s}.slide.on>*:nth-child(2){transition-delay:.52s}
.slide.on>*:nth-child(3){transition-delay:.64s}.slide.on>*:nth-child(4){transition-delay:.76s}
.slide.on>*:nth-child(5){transition-delay:.88s}
h2{font-size:68px;line-height:1.1;font-weight:600;letter-spacing:-.018em;max-width:1640px;margin-bottom:60px;
  text-wrap:balance}
.pageno{position:absolute;right:56px;bottom:36px;font-size:24px;color:var(--muted);opacity:.6}
.step{opacity:0;transition:opacity .45s ease}
.slide.on>.step:not(.shown){opacity:0}
.step.shown{opacity:1}
svg text{font-family:'IBM Plex Sans',sans-serif}
.diagram .t30{font-size:30px}.diagram .t34{font-size:34px}.diagram .t36{font-size:36px}.diagram .t40{font-size:40px}
.diagram .t44{font-size:44px}
.diagram .b{font-weight:600}.diagram text:not([fill]){fill:var(--ink)}.diagram text.m{fill:var(--muted)}
.center-block{display:flex;justify-content:center}
.eg{margin-top:-8px}
/* the city shows through on the title, one-shift, demo and closing slides: text gets a soft shadow */
.title,.end,.shift{text-shadow:0 2px 24px rgba(5,7,15,.85)}
.title::before,.end::before{content:"";position:absolute;inset:0;z-index:-1;opacity:1;transform:none;
  background:linear-gradient(90deg,rgba(8,10,20,.86) 0,rgba(8,10,20,.55) 42%,rgba(8,10,20,0) 70%)}
.title,.end{display:flex;align-items:center;padding-top:0}
.title-text{max-width:1060px}
.eyebrow{font-size:32px;color:var(--amber);font-weight:600;letter-spacing:.06em;margin-bottom:36px;text-transform:uppercase}
.hero{font-size:128px;line-height:.98;font-weight:700;letter-spacing:-.035em;margin-bottom:44px}
.lead{font-size:44px;line-height:1.3;color:var(--muted);max-width:860px;margin-bottom:72px}
.lead.small{font-size:34px;margin:44px 0 0}
.names{font-size:40px;font-weight:600;line-height:1.4}
.names span{font-weight:400;color:var(--muted);margin-left:14px;font-variant-numeric:tabular-nums}
.credit{position:absolute;left:128px;bottom:56px;font-size:26px;color:var(--muted)}
/* slide 2 facts */
.facts{display:grid;grid-template-columns:repeat(4,1fr);gap:48px;margin-top:72px;border-top:2px solid var(--rule);
  padding-top:32px}
.facts b{display:block;font-size:96px;font-weight:700;line-height:1;letter-spacing:-.03em}
.facts div>span{display:block;font-size:38px;color:var(--muted);margin-top:14px}
/* slide 3 */
.split{display:flex;gap:96px;align-items:center}
.split-text{flex:1}
.formula{font-size:64px;font-weight:600;color:var(--amber);margin-bottom:48px;white-space:nowrap}
.big-line{font-size:54px;line-height:1.25;font-weight:600;margin-bottom:56px}
.quiet{font-size:40px;line-height:1.35;color:var(--muted);max-width:820px}
/* code */
.code{font-family:'IBM Plex Mono',ui-monospace,monospace;font-size:36px;line-height:1.42;color:var(--ink);
  background:rgba(8,10,22,.82);border:1px solid var(--rule);border-radius:20px;padding:40px 52px;white-space:pre;
  width:fit-content}
.code .cm{color:#7E86A6}
.code .race{color:#12152A;background:var(--amber);border-radius:8px;padding:2px 10px;margin-left:-10px;font-weight:500}
.code-note{font-size:40px;margin-top:32px;display:flex;align-items:center;gap:20px}
.swatch{width:28px;height:28px;border-radius:6px;background:var(--amber);flex:0 0 28px}
.src{position:absolute;right:128px;top:186px;font-size:26px;color:var(--muted)}
/* slide 6 */
.cols3{display:grid;grid-template-columns:repeat(3,1fr);gap:72px}
.cols3>div{border-top:2px solid var(--rule);padding-top:26px}
.k{font-size:32px;color:var(--muted);margin-bottom:8px;letter-spacing:.02em}
.cols3 .v{font-size:46px;font-weight:600;margin-bottom:26px}
.cols3 .hist{display:block;margin-bottom:22px;overflow:visible}
.cols3 .n{font-size:96px;font-weight:700;letter-spacing:-.03em;line-height:1;color:var(--amber)}
.cols3 .n small{font-size:44px;font-weight:600;letter-spacing:0}
.cols3 .vs{font-size:32px;color:var(--muted);margin-top:14px}
.hist .bar{transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(0);
  transition:transform .8s cubic-bezier(.2,.7,.2,1) calc(.5s + var(--i) * 30ms)}
.played .hist .bar{transform:none}
.band{position:absolute;left:128px;right:128px;bottom:84px;font-size:42px;font-weight:600;padding-top:26px;
  border-top:2px solid var(--rule)}
/* slide 7 */
.hero-pair{display:grid;grid-template-columns:1fr 1fr;gap:96px;margin-top:40px}
.huge{font-size:250px;font-weight:700;line-height:.92;letter-spacing:-.05em;color:var(--amber)}
.huge small{font-size:120px;margin-left:8px;letter-spacing:0}
.cap{font-size:44px;line-height:1.3;margin-top:32px;font-weight:600}
.cap span{font-weight:400;color:var(--muted)}
/* charts */
.chart svg{display:block;overflow:visible}
.chart-row{display:flex;gap:72px;align-items:flex-start}
.aside{flex:1;padding-top:40px}
.aside .v{font-size:44px;line-height:1.25;font-weight:600;margin-bottom:56px}
.foot{position:absolute;left:128px;bottom:64px;font-size:34px;color:var(--muted)}
.anim-growl path,.anim-growr path{transform-box:fill-box;transform:scaleX(0);
  transition:transform 1s cubic-bezier(.2,.7,.2,1) .55s}
.anim-growl path{transform-origin:0 50%}.anim-growr path{transform-origin:100% 50%}
.played .anim-growl path,.played .anim-growr path{transform:none}
.anim-pop{opacity:0;transition:opacity .6s ease 1.25s}
.played .anim-pop{opacity:1}
.anim-wipe{clip-path:inset(0 100% 0 0);transition:clip-path 2.2s cubic-bezier(.4,0,.2,1) .5s}
.played .anim-wipe{clip-path:inset(0 0 0 0)}
/* slide 8: the shift, over the visible city */
.shift{padding-top:84px}
.shift h2{max-width:1200px}
.shift::after{content:"";position:absolute;left:0;right:0;bottom:0;height:600px;z-index:-1;opacity:1;transform:none;
  background:linear-gradient(180deg,rgba(8,10,20,0),rgba(8,10,20,.72) 40%,rgba(8,10,20,.9))}
.shift::before{content:"";position:absolute;left:0;right:0;top:0;height:330px;z-index:-1;opacity:1;transform:none;
  background:linear-gradient(180deg,rgba(8,10,20,.8),rgba(8,10,20,0))}
.shift-chart{position:absolute;left:128px;bottom:40px}
.playhead{position:absolute;width:2px;background:var(--amber);box-shadow:0 0 12px var(--amber);opacity:.85}
.live{position:absolute;right:128px;top:96px;display:grid;grid-template-columns:auto auto;gap:4px 22px;
  align-items:baseline;font-size:28px;color:var(--muted)}
.live b{font-size:48px;color:var(--ink);font-weight:600;text-align:right;min-width:3ch}
.live b.q{color:var(--amber)}
/* slide 12 */
.compare{display:flex;flex-direction:column;gap:64px;margin-top:24px}
.compare .row{display:grid;grid-template-columns:520px 400px 140px auto;align-items:baseline}
.compare .lbl{font-size:44px;font-weight:600;align-self:center}
.compare .from{font-size:170px;font-weight:700;color:var(--random);letter-spacing:-.04em;line-height:1;text-align:right}
.compare .arrow{font-size:96px;color:var(--muted);text-align:center}
.compare .to{font-size:170px;font-weight:700;color:var(--amber);letter-spacing:-.04em;line-height:1}
.compare .to small{font-size:56px;font-weight:600;letter-spacing:0}
.legend-line{display:grid;grid-template-columns:520px 400px 140px auto;font-size:40px;font-weight:600}
.legend-line .r{grid-column:2;text-align:right;color:var(--random)}
.legend-line .n{grid-column:4;color:var(--amber)}
/* slide 13: the live replay fills the screen */
.demo{padding:0}
.demo-frame{position:absolute;inset:0;background:#0a0c0f}
.demo-frame iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
/* the 2D replay is laid out at most 1100 px wide: scale it so its maps and controls fill the height */
.demo-frame.d2 iframe{left:183px;top:-134px;width:1160px;height:906px;transform:scale(1.34);
  transform-origin:0 0}
.demo-still{display:none;position:absolute;left:236px;top:118px;width:1448px}
.demo-still.s3{left:0;top:0;width:1920px}
.still .demo-still{display:block}.still .demo-frame{display:none}
.demo-title{position:absolute;left:0;right:0;top:0;padding:40px 128px 120px;pointer-events:none;
  background:linear-gradient(180deg,rgba(8,10,20,.95),rgba(8,10,20,0))}
.demo.on .demo-title{animation:fadeaway 1s ease 4s forwards}
@keyframes fadeaway{to{opacity:0}}
.demo-title h2{margin:0;font-size:60px}
/* slide 14 */
.verdict{display:grid;grid-template-columns:1fr 1fr;gap:96px;margin:8px 0 56px}
.mega{font-size:260px;font-weight:700;line-height:.9;letter-spacing:-.05em}
.verdict .near .mega{color:var(--amber)}.verdict .rand .mega{color:var(--random)}
.verdict .cap{margin-top:18px;font-weight:400;font-size:44px}
.verdict .near .cap b{color:var(--amber);font-weight:600}
.takeaways{display:flex;flex-direction:column}
.takeaways>div{display:grid;grid-template-columns:300px 1fr;align-items:baseline;border-top:2px solid var(--rule);
  padding:26px 0}
.takeaways .k{font-size:38px;margin:0}
.takeaways .v{font-size:46px;font-weight:600;line-height:1.2}
#black{position:fixed;inset:0;background:#000;display:none;z-index:9}
body.black #black{display:block}
#toast{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:8;font-size:18px;color:var(--ink);
  background:rgba(10,13,26,.85);border:1px solid var(--rule);border-radius:10px;padding:8px 16px;opacity:0;
  transition:opacity .3s}
#toast.on{opacity:1}
/* no motion: everything at its final state at once */
.still .slide,.still .slide>*,.still .step,.nomotion .slide,.nomotion .slide>*,.nomotion .step,.mid .slide,.mid .slide>*{
  transition:none!important}
.still .step{opacity:1}
.still .anim-growl path,.still .anim-growr path,.still .hist .bar,.nomotion .anim-growl path,.nomotion .anim-growr path,
.nomotion .hist .bar{transform:none!important;transition:none!important}
.still .anim-pop,.nomotion .anim-pop{opacity:1!important;transition:none!important}
.still .anim-wipe,.nomotion .anim-wipe{clip-path:none!important;transition:none!important}
.still .demo-title,.nomotion .demo-title{animation:none!important}
.still #city,.still #scrim{display:none}
@page{size:1920px 1080px;margin:0}
@media print{
  html,body{overflow:visible;height:auto;background:none}
  #city,#scrim,#toast{display:none}
  #stage{position:static;transform:none!important}
  .slide{position:relative;opacity:1;visibility:visible;break-after:page;page-break-after:always;
    -webkit-print-color-adjust:exact;print-color-adjust:exact;background-color:var(--night)}
  .slide>*{opacity:1;transform:none}
  .step{opacity:1}
  .demo-still{display:block}.demo-frame{display:none}
}
"""

JS = r"""
const slides=[...document.querySelectorAll('.slide')];
const META=JSON.parse(document.getElementById('meta').textContent);
const stage=document.getElementById('stage');
const scrim=document.getElementById('scrim');
const params=new URLSearchParams(location.search);
const still=params.has('still');
const MID=params.has('mid')?Math.min(1,Math.max(0,+params.get('mid'))):null;
const root=document.documentElement;
if(still)root.classList.add('still');
if(MID!==null)root.classList.add('mid');
let motion=!matchMedia('(prefers-reduced-motion: reduce)').matches&&!still;
if(!motion)root.classList.add('nomotion');
let cur=0,step=0,t0=null,pw=null;
const city=()=>window.CITY;
function maxStep(i){return +(slides[i].dataset.steps||0)}
function fit(){const k=Math.min(innerWidth/1920,innerHeight/1080);
  stage.style.transform=`translate(-50%,-50%) scale(${k})`;stage.style.transformOrigin='center';
  stage.style.left='50%';stage.style.top='50%';}
// ---- what animates in when a slide opens: numbers count up, lines trace, bars grow (CSS)
const easeOut=f=>1-Math.pow(1-f,3);
function countUp(el){const txt=el.dataset.final||(el.dataset.final=el.textContent);
  const m=txt.match(/^([^0-9]*)([0-9]+(?:\.[0-9]+)?)(.*)$/);if(!m)return;
  const to=parseFloat(m[2]),dec=(m[2].split('.')[1]||'').length,t1=performance.now()+400,dur=1300;
  function tick(now){const f=Math.min(1,Math.max(0,(now-t1)/dur));
    el.textContent=m[1]+(to*easeOut(f)).toFixed(dec)+m[3];if(f<1&&el.isConnected)requestAnimationFrame(tick);}
  el.textContent=m[1]+(0).toFixed(dec)+m[3];requestAnimationFrame(tick);}
function draw(path,delay,dur){const len=path.getTotalLength?path.getTotalLength():0;if(!len)return;
  path.style.transition='none';path.style.strokeDasharray=len+' '+len;path.style.strokeDashoffset=len;
  path.getBoundingClientRect();
  path.style.transition=`stroke-dashoffset ${dur}s cubic-bezier(.4,0,.2,1) ${delay}s`;path.style.strokeDashoffset=0;
  path.addEventListener('transitionend',()=>{path.style.strokeDasharray='';},{once:true});}
function enter(el){el.classList.remove('played');
  if(!motion){el.classList.add('played');return}
  el.querySelectorAll('.num').forEach(countUp);
  el.querySelectorAll('.anim-draw path').forEach(p=>draw(p,.5,1.8));
  requestAnimationFrame(()=>requestAnimationFrame(()=>el.classList.add('played')));}
function reveal(g){if(!motion)return;g.querySelectorAll('path.edge, path').forEach((p,k)=>{
  const fill=p.getAttribute('fill')||p.style.fill||'';if(p.closest('marker'))return;
  if(p.getAttribute('stroke-dasharray'))return;   // dashed edges fade in with their step
  if(fill==='none'||p.classList.contains('edge')||/fill:\s*none/.test(p.getAttribute('style')||''))draw(p,.05+k*.12,.7);});}
function setDim(d){scrim.style.opacity=d;const c=document.getElementById('city');
  c.style.filter=d>=.5&&motion!==null?`blur(${Math.round(d*7)}px)`:'none'}
function show(i,s){const prev=cur,was=step;
  cur=Math.max(0,Math.min(slides.length-1,i));step=Math.max(0,Math.min(maxStep(cur),s));
  if(still)step=maxStep(cur);
  const el=slides[cur],changed=prev!==cur||!el.classList.contains('on');
  slides.forEach((x,k)=>x.classList.toggle('on',k===cur));
  el.querySelectorAll('.step').forEach(x=>{const on=+x.dataset.step<=step,before=x.classList.contains('shown');
    x.classList.toggle('shown',on);if(on&&!before&&!changed)reveal(x);});
  if(changed){enter(el);onSlide(el,prev)}
  history.replaceState(null,'','#'+(cur+1));
  presenter();}
function onSlide(el,prev){const c=city();setDim(+el.dataset.dim||0);
  const demo=el.classList.contains('demo');
  if(demo){const f=el.querySelector('iframe');if(f&&f.dataset.src&&f.getAttribute('src')!==f.dataset.src)f.src=f.dataset.src;}
  if(!c)return;
  c.pause(demo);
  if(MID!==null&&cur>0){const a=slides[cur-1];c.setMid(a.dataset.shot,el.dataset.shot,MID);
    setDim((+a.dataset.dim||0)*(1-MID)+(+el.dataset.dim||0)*MID);
    const tt=MID*1.25;   // seconds into the 1.25 s move: the old slide is gone after .45 s, the new one fades in from .4 s
    slides.forEach(x=>x.style.opacity='');a.classList.add('on');a.style.opacity=Math.max(0,1-tt/.45);
    el.style.opacity=Math.min(1,Math.max(0,(tt-.4)/.7));
    scrim.style.transition='none';return;}
  c.shot(el.dataset.shot,false,1250);}
function next(){if(step<maxStep(cur))show(cur,step+1);else if(cur<slides.length-1)show(cur+1,0)}
function prev(){if(step>0)show(cur,step-1);else if(cur>0)show(cur-1,maxStep(cur-1))}
function toast(t){const e=document.getElementById('toast');e.textContent=t;e.classList.add('on');
  clearTimeout(toast.h);toast.h=setTimeout(()=>e.classList.remove('on'),1400)}
function setMotion(on){motion=on;root.classList.toggle('nomotion',!on);if(city())city().setMotion(on);
  if(!on)slides[cur].classList.add('played');toast(on?'motion on':'motion off');}
function key(e){const k=e.key;
  if(['ArrowRight','PageDown',' ','Enter'].includes(k)){e.preventDefault();next()}
  else if(['ArrowLeft','PageUp','Backspace'].includes(k)){e.preventDefault();prev()}
  else if(k==='Home')show(0,0);else if(k==='End')show(slides.length-1,0);
  else if(k==='f'||k==='F'){document.fullscreenElement?document.exitFullscreen():root.requestFullscreen()}
  else if(k==='b'||k==='B'||k==='.')document.body.classList.toggle('black');
  else if(k==='p'||k==='P')openPresenter();
  else if(k==='m'||k==='M')setMotion(!motion);
  else if(k==='t'||k==='T'){t0=Date.now();presenter()}}
addEventListener('keydown',key);
addEventListener('resize',fit);
document.addEventListener('click',e=>{if(e.target.closest('a,iframe'))return;window.focus()});
// ---- slide 8: live readout of the city's clock and the playhead on the chart
function live(){const c=city();if(c&&slides[cur].classList.contains('shift')){const s=c.stats(),el=slides[cur];
  el.querySelector('#live-t').textContent=Math.floor(s.t);el.querySelector('#live-b').textContent=s.busy;
  el.querySelector('#live-q').textContent=s.waiting;const ph=el.querySelector('.playhead');
  ph.style.left=(+ph.dataset.x0+(+ph.dataset.x1-ph.dataset.x0)*s.t/ph.dataset.t)+'px';}
  requestAnimationFrame(live)}
// ---- presenter window
function fmt(ms){const s=Math.max(0,Math.round(ms/1000));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}
function sec(t){const [m,s]=t.split(':');return +m*60+ +s}
function openPresenter(){if(t0===null)t0=Date.now();
  pw=window.open('','deck-presenter','width=1200,height=760');if(!pw)return;
  pw.document.open();pw.document.write(`<!doctype html><meta charset="utf-8"><title>Presenter</title><style>
  body{margin:0;font-family:'IBM Plex Sans',system-ui,sans-serif;background:#0A0D1A;color:#ECE9E2;padding:28px 36px}
  .top{display:flex;gap:28px;align-items:baseline;font-size:24px;color:#9BA1B6}
  #clock{font-size:56px;color:#ECE9E2;font-weight:700;font-variant-numeric:tabular-nums}
  #late{font-size:28px;font-weight:600}#who{font-size:34px;color:#FFB000;font-weight:700;margin:18px 0 6px}
  #title{font-size:30px;font-weight:600;margin-bottom:18px}#notes{font-size:30px;line-height:1.45;max-width:1100px}
  #next{margin-top:24px;font-size:22px;color:#9BA1B6}</style>
  <div class="top"><span id="clock">0:00</span><span id="ends"></span><span id="late"></span><span id="pos"></span>
  <span>keys: arrows, T resets the clock, M motion on/off</span></div>
  <div id="who"></div><div id="title"></div><div id="notes"></div><div id="next"></div>`);
  pw.document.close();
  pw.addEventListener('keydown',key);presenter();}
function presenter(){if(!pw||pw.closed)return;const m=META[cur],d=pw.document;
  const el=Date.now()-(t0||Date.now());
  d.getElementById('clock').textContent=fmt(el);
  d.getElementById('ends').textContent='this slide ends at '+m.ends;
  const late=el/1000-sec(m.ends);
  d.getElementById('late').textContent=late>30?('late '+fmt(late*1000)):'';
  d.getElementById('late').style.color='#FF7A6B';
  d.getElementById('pos').textContent=`slide ${cur+1}/${slides.length}`+(maxStep(cur)?` · step ${step}/${maxStep(cur)}`:'');
  d.getElementById('who').textContent=m.speaker+' · '+m.time;
  d.getElementById('title').textContent=m.title;
  d.getElementById('notes').textContent=m.notes;
  d.getElementById('next').textContent=cur+1<META.length?'Next: '+META[cur+1].title+' ('+META[cur+1].speaker+')':'Last slide';}
setInterval(presenter,1000);
// ---- still frames (PDF, PNG): each slide gets a rendered frame of its own camera shot as background
function stills(){const c=city();if(!c)return;
  slides.forEach(el=>{if(el.classList.contains('demo'))return;const img=c.still(el.dataset.shot,240);const d=params.has('nodim')?0:(+el.dataset.dim||0);
    el.style.backgroundImage=`linear-gradient(rgba(10,13,26,${d*.92}),rgba(10,13,26,${d*.92})),url(${img})`;});}
// ---- fps check: ?bench walks through the slides and reports the frame rate in the title
function bench(){const order=[1,2,3,4,5,6,7,8,9,10,11,12,14,15];let k=0;const c=city();if(!c)return;
  const start=c.fps().length;
  const h=setInterval(()=>{if(k>=order.length){clearInterval(h);const f=c.fps().slice(start+1),q=c.quality();
      const mean=f.reduce((a,b)=>a+b,0)/Math.max(1,f.length);
      document.title=`BENCH fps mean=${mean.toFixed(1)} min=${Math.min(...f)} windows=${f.length} dpr=${q.dpr} level=${q.level}`;
      window.BENCH=document.title;return}
    show(order[k++]-1,0);},2000);}
fit();
if(still){stills();}
show((parseInt(location.hash.slice(1))||1)-1,0);
if(city()&&!still&&MID===null&&cur===0){city().shot('establish',true);city().shot('title',false,4200);}
live();
if(params.has('bench'))bench();
"""


# ---------------------------------------------------------------- the background city (three.js)
VENDOR = ROOT / "tools" / "vendor"
THREE_VERSION = "0.187.0"    # same bundle as src/ridesim/vendor/three.min.js of PR #29 (recipe: vendor/three_entry.js)
CITY_JS = (ROOT / "tools" / "deck_city.js").read_text(encoding="utf-8")
SHOTS = set(re.findall(r"^  (\w+): \{ pos:", CITY_JS, flags=re.MULTILINE))


def three_bundle() -> str:
    return (VENDOR / "three.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")


def license_header() -> str:
    text = (VENDOR / "THREE_LICENSE").read_text(encoding="utf-8").strip().replace("--", "- -")
    return (f"<!--\nGenerated by tools/make_deck.py from results/; do not edit by hand.\n"
            f"Includes three.js {THREE_VERSION} (npm package \"three\"), minified and inlined below under its MIT "
            f"license:\n\n{text}\n-->")


def city_data() -> str:
    """Replication 0 of the base case (nearest dispatch), as the arrays of the replay (ridesim.replay)."""
    data = replay_data({"nearest": BASE_RUN})
    return json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")


def build() -> str:
    tl = timeline()
    sl = slide_list()
    assert len(tl) == len(sl), f"demo_script.md timeline has {len(tl)} rows, the deck has {len(sl)} slides"
    parts, meta = [], []
    for i, (s, t) in enumerate(zip(sl, tl), start=1):
        assert t["no"] == i
        cls = " ".join(x for x in (s["theme"], s.get("cls", "")) if x)
        steps = f' data-steps="{s["steps"]}"' if s.get("steps") else ""
        assert s["shot"] in SHOTS, f"slide {i}: unknown camera shot {s['shot']!r}"
        cam = f' data-shot="{s["shot"]}" data-dim="{s["dim"]:g}"'
        parts.append(f'<section class="slide {cls}" id="s{i}"{steps}{cam} aria-label="Slide {i}">{s["body"]}'
                     f'<span class="pageno">{i}</span></section>')
        meta.append({"title": t["title"], "speaker": t["speaker"], "time": t["time"], "ends": t["ends"],
                     "notes": s["notes"]})
        words = len(re.sub(r"<svg.*?</svg>|<pre.*?</pre>|<[^>]+>|&\w+;", " ", s["body"], flags=re.DOTALL).split())
        assert words <= 45, f"slide {i} has {words} words of text outside charts"
    root = (f":root{{--paper:{PAPER};--ink:{INK};--muted:{MUTED};--rule:{RULE};--night:{NIGHT};"
            f"--night-ink:{NIGHT_INK};--night-muted:{NIGHT_MUTED};--night-rule:{NIGHT_RULE};--orange:{ORANGE};"
            f"--amber:{AMBER};--random:{RANDOM};--red:{RED}}}\n"
            f".night .diagram text:not([fill]){{fill:{NIGHT_INK}}}")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ride-sharing dispatch: SENG 331</title>
{license_header()}
<style>
{font_faces()}
{root}
{CSS}</style></head>
<body>
<canvas id="city" aria-hidden="true"></canvas>
<div id="scrim"></div>
<div id="stage">
{chr(10).join(parts)}
</div>
<div id="black"></div>
<div id="toast"></div>
<script type="application/json" id="meta">{json.dumps(meta, ensure_ascii=False).replace("</", "<\\/")}</script>
<script type="application/json" id="city-data">{city_data()}</script>
<script>{three_bundle()}</script>
<script>{CITY_JS}</script>
<script>{JS}</script>
</body></html>
"""


def find_chrome() -> str:
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chrome") or ""):
        if c and Path(c).exists():
            return c
    raise SystemExit("Google Chrome or Chromium is needed for --pdf / --png")


def chrome(args: list[str], profile: str) -> None:
    # software WebGL (SwiftShader) so the still frames of the city also render on machines without a GPU
    subprocess.run([find_chrome(), "--headless=new", "--enable-unsafe-swiftshader", "--no-first-run",
                    "--hide-scrollbars", f"--user-data-dir={profile}", "--virtual-time-budget=8000", *args],
                   check=True, capture_output=True, timeout=180)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pdf", action="store_true", help="also print the PDF backup with headless Chrome")
    ap.add_argument("--png", type=Path, help="also write one PNG per slide into this folder")
    ap.add_argument("--size", default="1920,1080", help="window size for --png, e.g. 1366,768")
    a = ap.parse_args()
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    n = len(timeline())
    with tempfile.TemporaryDirectory() as prof:
        if a.pdf:
            chrome(["--no-pdf-header-footer", f"--print-to-pdf={PDF}", f"{OUT.as_uri()}?still"], prof)
            print(f"wrote {PDF.relative_to(ROOT)}")
        if a.png:
            a.png.mkdir(parents=True, exist_ok=True)
            for i in range(1, n + 1):
                chrome([f"--window-size={a.size}", f"--screenshot={a.png / f'slide-{i:02d}.png'}",
                        f"{OUT.as_uri()}?still#{i}"], prof)
            print(f"wrote {n} PNGs to {a.png}")


if __name__ == "__main__":
    main()
