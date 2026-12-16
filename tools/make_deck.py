"""Build the class presentation: slides/SENG331_RideSharing.html (and, with --pdf, the PDF backup).

The deck is one self-contained HTML file: fonts are embedded, charts are inline SVG drawn here
from results/ at the size they are shown, and slide 13 embeds the live replay figures/replay.html.
All numbers come from results/*.json and results/*.csv; base-case inputs come from SimConfig;
speakers and timing come from the timeline table in slides/demo_script.md.

Run from the repo root:

    .venv/bin/python tools/make_deck.py            # writes the HTML deck
    .venv/bin/python tools/make_deck.py --pdf      # also prints slides/SENG331_RideSharing.pdf
    .venv/bin/python tools/make_deck.py --png DIR  # also writes one PNG per slide (1920x1080) into DIR

--pdf and --png need Google Chrome or Chromium (run headless, no window opens).

In the browser: Right / Space / PageDown = next step, Left / PageUp = back, Home / End,
F = full screen, P = presenter window (notes, speaker, timer), B = black screen.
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
from ridesim.stats import time_average

RES = ROOT / "results"
FIG = ROOT / "figures"
SLIDES = ROOT / "slides"
OUT = SLIDES / "SENG331_RideSharing.html"
PDF = SLIDES / "SENG331_RideSharing.pdf"
W, H = 1920, 1080        # slide size in CSS px
PX = 128                 # side margin

# ---------------------------------------------------------------- colours
PAPER, INK, MUTED, RULE = "#F3EFE7", "#15182B", "#5B6175", "#D9D3C7"
NIGHT, NIGHT_INK, NIGHT_MUTED, NIGHT_RULE = "#12152A", "#EDEAE2", "#A2A7BA", "#2A2F4A"
ORANGE = "#C9540A"       # nearest dispatch / the key number, on paper
AMBER = "#FFB000"        # the same role on the night slides (the replay's colour for nearest)
RANDOM = "#7D8294"       # random dispatch, on paper
RED = "#B3302A"          # abandonment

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
    # artists with gid "stepN_x" become reveal steps
    s = re.sub(r'<g id="step(\d+)_\w+"', r'<g class="step" data-step="\1"', s)
    return re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.DOTALL)


def _fig(w: int, h: int, dark: bool = False, **kw):
    with plt.rc_context(_rc(dark)):
        fig, ax = plt.subplots(figsize=(w / 72, h / 72), **kw)
    return fig, ax


def chart_shift(w: int, h: int) -> str:
    """Replication 0: busy drivers B(t) on top, waiting riders Q(t) below, shared time axis."""
    t_end = CFG.horizon_min
    with plt.rc_context(_rc()):
        fig, (ab, aq) = plt.subplots(2, 1, figsize=(w / 72, h / 72), sharex=True,
                                     gridspec_kw={"height_ratios": [1, 1], "hspace": 0.32})
        tb, vb = plots._step_xy(BASE_RUN.b_trace, t_end)
        tq, vq = plots._step_xy(BASE_RUN.q_trace, t_end)
        ab.step(tb, vb, where="post", color=INK, linewidth=2.6)
        ab.axhline(CFG.n_drivers, color=MUTED, linestyle=(0, (4, 4)), linewidth=1.6)
        ab.set_ylim(0, CFG.n_drivers * 1.12)
        ab.set_yticks([0, CFG.n_drivers])
        ab.text(t_end, CFG.n_drivers * 1.12, "busy drivers B(t)", ha="right", va="bottom", fontsize=36,
                color=INK, fontweight="bold")
        aq.fill_between(tq, vq, step="post", color=ORANGE, alpha=0.9, linewidth=0)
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
        ax.barh(range(3), vals, height=0.56, color=[c for *_, c in factors], zorder=2)
        for i, v in enumerate(vals):
            ax.text(v + (0.05 if v >= 0 else -0.05), i, signed(v), va="center",
                    ha="left" if v >= 0 else "right", fontsize=38, fontweight="bold", color=factors[i][2])
        ax.axvline(0, color=INK, linewidth=2)
        ax.set_xlim(-2.0, 1.6)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.set_title(title, loc="center", fontsize=38, color=INK, fontweight="bold", pad=24)
        ax.tick_params(axis="y", length=0, pad=18)
    axes[0].set_yticks(range(3))
    axes[0].set_yticklabels([lab for _, lab, _ in factors], fontsize=38, color=INK)
    axes[0].set_ylim(2.6, -0.6)
    fig.subplots_adjust(left=0.27, right=0.995, top=0.86, bottom=0.03)
    return _svg(fig)


def chart_sweep(w: int, h: int) -> str:
    """Abandonment rate against fleet size (25 to 40 drivers), both policies, with the 5 % target."""
    fig, ax = _fig(w, h)
    ns = [n for n in sorted(SWEEP.n_drivers.unique()) if n >= 25]
    ax.axhline(TARGET_AB, color=RED, linewidth=2.2, linestyle=(0, (6, 4)))
    ax.text(ns[-1] + 0.3, TARGET_AB + 0.004, "target ≤ 5 %", ha="right", va="bottom", fontsize=34, color=RED)
    for policy, color in (("random", RANDOM), ("nearest", ORANGE)):
        y = [sweep(n, policy, "abandonment_rate_mean") for n in ns]
        ax.plot(ns, y, color=color, linewidth=4, zorder=2, solid_capstyle="round")
        ax.scatter(ns, y, s=150, color=color, zorder=3)
        ax.text(ns[0] - 0.4, y[0] + (0.012 if policy == "random" else -0.012), policy, ha="right",
                va="center", fontsize=38, fontweight="bold", color=color)
        need = fleet_needed(policy)
        yn = sweep(need, policy, "abandonment_rate_mean")
        ax.scatter([need], [yn], s=900, facecolors="none", edgecolors=color, linewidths=4, zorder=4)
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
def svg_pickup_legs(size: int, n_legs: int = 260) -> str:
    """Title art from replication 0 (nearest dispatch): the first pickup drives, driver -> rider."""
    pos = {d: (x, y) for d, x, y in BASE_RUN.events[0]["drivers"]}
    legs = []
    for e in BASE_RUN.events[1:]:
        if e["kind"] == "assign":
            legs.append((pos[e["driver_id"]], (e["x"], e["y"])))
        elif e["kind"] == "dropoff":
            pos[e["driver_id"]] = (e["x"], e["y"])
        if len(legs) == n_legs:
            break
    def p(x, y):
        return f"{x * size:.1f},{(1 - y) * size:.1f}"
    out = [f'<svg viewBox="-12 -12 {size + 24} {size + 24}" width="{size + 24}" height="{size + 24}" aria-hidden="true">']
    for k in range(1, 4):
        c = size * k / 4
        out.append(f'<path d="M{c:.0f},0V{size}M0,{c:.0f}H{size}" stroke="{NIGHT_RULE}" stroke-width="1.5"/>')
    out.append(f'<rect width="{size}" height="{size}" fill="none" stroke="{NIGHT_RULE}" stroke-width="2"/>')
    for a, b in legs:
        out.append(f'<path d="M{p(*a)}L{p(*b)}" stroke="{AMBER}" stroke-opacity=".55" stroke-width="2.5" '
                   f'stroke-linecap="round"/>')
    for _, b in legs:
        out.append(f'<circle cx="{b[0] * size:.1f}" cy="{(1 - b[1]) * size:.1f}" r="4.5" fill="{NIGHT_INK}"/>')
    out.append("</svg>")
    return "".join(out)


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
    o.append(f'<rect x="{pad}" y="{pad}" width="{s}" height="{s}" fill="#ECE6DA" stroke="{RULE}" stroke-width="3"/>')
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
    """Slide 4: the event graph. Step 1 adds the edges that start from a drop-off."""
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
        s = (f'<path d="M{x1},{y1}L{x2},{y2}" stroke="{color}" stroke-width="4"{da} '
             f'marker-end="url(#{marker})"/>')
        if label:
            s += (f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" class="t34" fill="{color}">{label}</text>')
        return s

    L = lambda n: nodes[n][0] - bw / 2
    R = lambda n: nodes[n][0] + bw / 2
    T = lambda n: nodes[n][1] - bh / 2
    B = lambda n: nodes[n][1] + bh / 2
    X = lambda n: nodes[n][0]
    o.append(edge(R("Run"), top, L("Arrival") - 4, top))
    o.append(edge(R("Arrival"), top, L("Assign") - 4, top, "driver free", (R("Arrival") + L("Assign")) / 2, top - 24))
    o.append(edge(R("Assign"), top, L("Pickup") - 4, top, "2–8 min", (R("Assign") + L("Pickup")) / 2, top - 24))
    o.append(edge(X("Pickup"), B("Pickup"), X("Pickup"), T("Dropoff") - 4, "trip", X("Pickup") + 20,
                  (top + low) / 2 + 12, "start"))
    o.append(edge(X("Run"), B("Run"), X("Run"), T("End") - 4, "480 min", X("Run") + 20, (top + low) / 2 + 12, "start"))
    o.append(edge(X("Arrival"), B("Arrival"), X("Arrival"), T("Abandon") - 4, "no driver: patience",
                  X("Arrival") + 20, (top + low) / 2 + 12, "start", RED, "ahr"))
    # self loop of Arrival: the next arrival
    x0, y0 = X("Arrival"), T("Arrival")
    o.append(f'<path d="M{x0 - 60},{y0}V{y0 - 70}H{x0 + 60}V{y0 - 4}" fill="none" stroke="{INK}" stroke-width="4" '
             f'marker-end="url(#ah)"/>')
    o.append(f'<text x="{x0 + 84}" y="{y0 - 52}" class="t34">next arrival</text>')
    # step 1: what a drop-off schedules
    o.append('<g class="step" data-step="1">')
    o.append(edge(L("Dropoff"), low - 30, X("Assign") + 40, B("Assign") + 4, "", marker="aho", color=ORANGE))
    o.append(f'<text x="{L("Dropoff") - 110}" y="{(top + low) / 2 + 60}" text-anchor="end" class="t34 b" '
             f'fill="{ORANGE}">line not empty</text>')
    o.append(edge(L("Dropoff"), low + 30, R("Abandon") + 4, low + 30, "", color=RED, marker="ahr", dash="14 10"))
    o.append(f'<text x="{(L("Dropoff") + R("Abandon")) / 2}" y="{low + 76}" text-anchor="middle" class="t34 b" '
             f'fill="{RED}">cancels that rider’s abandon</text>')
    o.append("</g>")
    for name, (x, y) in nodes.items():
        stroke = RED if name == "Abandon" else (ORANGE if name == "Dropoff" else INK)
        fill = "#FFFFFF" if name not in ("Run", "End") else "#ECE6DA"
        o.append(f'<rect x="{x - bw / 2}" y="{y - bh / 2}" width="{bw}" height="{bh}" rx="16" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="4"/>')
        o.append(f'<text x="{x}" y="{y + 15}" text-anchor="middle" class="t44 b" fill="{stroke}">{name}</text>')
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- slides
def notes(*sentences: str) -> str:
    return " ".join(sentences)


def slide_list() -> list[dict]:
    """Each slide: theme, html body and speaker notes. Speaker/time come from demo_script.md."""
    hw = ADJ[HL]["half_width"]
    sl = []
    # 1 title
    sl.append({"theme": "night", "cls": "title", "body": f"""
<div class="title-text">
  <p class="eyebrow">SENG 331 &middot; Modeling and Simulation</p>
  <h1 class="hero">Ride-sharing dispatch in a city zone</h1>
  <p class="lead">A SimPy discrete-event simulation of one 8-hour shift</p>
  <p class="names">Alparslan Kılınç <span>220205001</span><br>Doruk Bayram Kılıç <span>230205038</span><br>Yiğit Burak Çetin <span>230204005</span></p>
</div>
<figure class="title-art">{svg_pickup_legs(760)}
  <figcaption>The first 260 pickup drives of one simulated shift</figcaption></figure>""",
        "notes": notes(
            "Hello, we are Alparslan, Doruk and Yiğit Burak.",
            "Our project is a discrete-event simulation of ride dispatch in one city zone, written in SimPy.",
            "The picture on the right is real output: every orange line is a driver driving to a rider in the first "
            "part of one simulated shift.",
            "In the next 12 minutes we show the model, how we checked it, and what it tells a dispatcher.",
            "Yiğit Burak starts with the problem.")})
    # 2 problem
    sl.append({"theme": "paper", "body": f"""
<h2>A rider with no free driver waits, and may give up</h2>
<div class="center-block">{svg_lifecycle()}</div>
<div class="facts">
  <div><b>{CFG.n_drivers}</b><span>drivers</span></div>
  <div><b>{CFG.mean_interarrival_min * 60:.0f} s</b><span>between requests</span></div>
  <div><b>{CFG.trip_mean_min:.0f} min</b><span>mean trip</span></div>
  <div><b>{CFG.patience_mean_min:.0f} min</b><span>mean patience</span></div>
</div>""",
        "notes": notes(
            "We model one zone during one 8-hour shift.",
            "When a request comes in and a driver is free, the request is matched at once. "
            "Otherwise the rider waits in one first-come-first-served line, and may lose patience and leave.",
            f"The base case has {CFG.n_drivers} drivers, a request every {CFG.mean_interarrival_min * 60:.0f} seconds, "
            f"trips of {CFG.trip_mean_min:.0f} minutes on average and a mean patience of "
            f"{CFG.patience_mean_min:.0f} minutes.",
            "We ask how long riders wait, how many give up, how busy drivers are, and what fleet size, "
            "dispatch policy and demand change.")})
    # 3 key decision
    lo, hi = CFG.pickup_min, CFG.pickup_max
    sl.append({"theme": "paper", "body": f"""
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
    sl.append({"theme": "paper", "steps": 1, "body": f"""
<h2>A drop-off hands the driver to the next rider and cancels their abandon</h2>
<div class="center-block eg">{svg_event_graph()}</div>""",
        "notes": notes(
            "Each box is an event; an arrow means this event schedules that one, with the delay on the arrow.",
            "An arrival schedules the next arrival. If a driver is free it goes straight to Assign, then Pickup, "
            "then Dropoff. If no driver is free, an Abandon is scheduled after the rider's patience.",
            "Click: the drop-off frees the driver. If the line is not empty, the driver takes the rider at the head "
            "of the line, and that rider's Abandon is cancelled. That dashed edge is the cancelling edge.",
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
    sl.append({"theme": "night", "steps": 1, "body": f"""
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
    sl.append({"theme": "paper", "body": f"""
<h2>Sampled inputs hit their targets</h2>
<div class="cols3">
  <div><p class="k">between requests</p><p class="v">Exponential</p><p class="n">{CFG.mean_interarrival_min:g} <small>min</small></p>
    <p class="vs">mean, Poisson arrivals</p></div>
  <div><p class="k">trip time</p><p class="v">Lognormal</p><p class="n">{IM["trip_mean_sample"]:.2f} <small>min</small></p>
    <p class="vs">sd {IM["trip_sd_sample"]:.2f} &middot; target {CFG.trip_mean_min:g} / {CFG.trip_sd_min:g}</p></div>
  <div><p class="k">pickup time</p><p class="v">From distance</p><p class="n">{IM["pickup_mean_sample"]:.2f} <small>min</small></p>
    <p class="vs">exact {IM["pickup_mean_analytic"]:.2f}</p></div>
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
            "Alparslan shows how we checked the model.")})
    # 7 verification
    sl.append({"theme": "night", "body": f"""
<h2>The model matches queueing theory</h2>
<div class="hero-pair">
  <div><p class="huge">{100 * v8["rel_error"]:.1f}<small>%</small></p>
    <p class="cap">Erlang-C error, M/M/{v8["servers"]} special case<br><span>{v8["simulated_wq_min"]:.2f} vs {v8["erlang_c_wq_min"]:.2f} min exact</span></p></div>
  <div><p class="huge">{100 * v7["rel_error_L"]:.2f}<small>%</small></p>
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
    sl.append({"theme": "paper", "body": f"""
<h2>One shift: the line is empty most of the time, with short bursts</h2>
<div class="chart">{chart_shift(1664, 640)}</div>""",
        "notes": notes(
            "This is one replication, replication 0, minute by minute.",
            f"Busy drivers climb to about {CFG.n_drivers} in the first 15 minutes and then move between about 12 and "
            f"{CFG.n_drivers}; on average {B_AVG:.1f} are busy.",
            f"The line of waiting riders is empty most of the time, with short bursts that peak at {RUN['max_Q']}; "
            f"its time average is {Q_AVG:.2f}.",
            f"In this run {RUN['n_abandoned']} of {RUN['n_requests']} riders gave up. But one run is one random draw, "
            "which is why we need replications.",
            "Doruk: how many replications?")})
    # 9 replications
    sl.append({"theme": "paper", "steps": 3, "body": f"""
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
    sl.append({"theme": "paper", "body": f"""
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
    sl.append({"theme": "paper", "body": f"""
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
    sl.append({"theme": "paper", "body": f"""
<h2>Sending the nearest driver cuts the wait by {WAIT_CUT * 100:.0f} %</h2>
<div class="compare">
  <div class="row"><p class="lbl">rider wait until pickup</p>
    <p class="from">{WAIT_R:.2f}</p><p class="arrow">&rarr;</p><p class="to">{WAIT_N:.2f}<small> min</small></p></div>
  <div class="row"><p class="lbl">riders who give up</p>
    <p class="from">{100 * AB_R:.1f}</p><p class="arrow">&rarr;</p><p class="to">{100 * AB_N:.1f}<small> %</small></p></div>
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
    # 13 live replay
    has_3d = (FIG / "replay3d.html").exists()
    link3d = ('<a class="btn" href="../figures/replay3d.html" target="_blank">Open the 3D replay</a>'
              if has_3d else "")
    sl.append({"theme": "night", "cls": "demo", "body": f"""
<div class="demo-text">
  <h2>Same riders. Random dispatch sends drivers across town.</h2>
  <ul class="key">
    <li><i style="--c:#5b6570"></i>free driver</li>
    <li><i style="--c:{AMBER}"></i>driving to a rider</li>
    <li><i style="--c:#eceae4"></i>rider on board</li>
    <li><i class="ring" style="--c:#ff5a4f"></i>waiting rider</li>
  </ul>
  {link3d}
</div>
<div class="demo-frame"><iframe src="../figures/replay.html" title="Live replay of one shift" loading="eager"></iframe></div>""",
        "notes": notes(
            "This replay draws the event log of replication 0; it does not run its own simulation.",
            "Grey is a free driver, amber is a driver on the way to a rider, with a line to that rider, white carries "
            "a rider, and a red ring is a waiting rider whose ring shrinks with their patience.",
            "Random dispatch is on the left, nearest on the right: the same riders at the same times and places; "
            "only the dispatch rule differs.",
            "Click the replay, press 3 for 16 times speed and Space to play. Point at the long amber lines on the "
            "left and the short ones on the right. At minute 480 read the counters, then scroll to Results at a "
            "glance.",
            "Alparslan sums up.")})
    # 14 conclusions
    sl.append({"theme": "paper", "body": f"""
<h2>Send the nearest free driver; {N_NEAR}&nbsp;drivers serve the base demand</h2>
<div class="takeaways">
  <div><p class="k">checked</p><p class="v">{sum(CHECKS_PASS)}/{len(CHECKS_PASS)} checks pass, Erlang-C within {100 * v8["rel_error"]:.1f} %</p></div>
  <div><p class="k">base case</p><p class="v">{100 * ADJ["utilization_busy"]["mean"]:.0f} % busy, {ADJ["avg_rider_wait"]["mean"]:.1f} min wait, {pct(ADJ["abandonment_rate"]["mean"])} give up</p></div>
  <div><p class="k">decision</p><p class="v accent">nearest dispatch: {N_NEAR} drivers <span>(random: {N_RAND})</span></p></div>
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
    sl.append({"theme": "night", "cls": "end", "body": f"""
<div class="title-text">
  <h1 class="hero">Thank you.<br>Questions?</h1>
  <p class="names">Alparslan Kılınç <span>220205001</span><br>Doruk Bayram Kılıç <span>230205038</span><br>Yiğit Burak Çetin <span>230204005</span></p>
  <p class="lead small">Notebook, code and the replay: SENG331_RideSharing.ipynb</p>
</div>
<figure class="title-art">{svg_pickup_legs(760)}</figure>""",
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
html,body{height:100%;background:#0B0D19;overflow:hidden}
body{font-family:'IBM Plex Sans',system-ui,sans-serif;-webkit-font-smoothing:antialiased;
  font-feature-settings:'tnum' 1}
#stage{position:absolute;left:50%;top:50%;width:1920px;height:1080px;transform-origin:0 0}
.slide{position:absolute;inset:0;width:1920px;height:1080px;padding:96px 128px 0;overflow:hidden;
  opacity:0;visibility:hidden;pointer-events:none;transition:opacity .35s ease}
.slide.on{opacity:1;visibility:visible;pointer-events:auto}
.paper{background:var(--paper);color:var(--ink)}
.night{background:var(--night);color:var(--night-ink)}
h2{font-size:64px;line-height:1.12;font-weight:600;letter-spacing:-.012em;max-width:1600px;margin-bottom:64px;
  text-wrap:balance}
.pageno{position:absolute;right:56px;bottom:36px;font-size:26px;color:var(--muted);opacity:.7}
.night .pageno{color:var(--night-muted)}
.step{opacity:0;transition:opacity .35s ease}
.step.shown{opacity:1}
svg text{font-family:'IBM Plex Sans',sans-serif}
.diagram .t34{font-size:34px}.diagram .t36{font-size:36px}.diagram .t40{font-size:40px}.diagram .t44{font-size:44px}
.diagram .b{font-weight:600}.diagram text:not([fill]){fill:var(--ink)}.diagram text.m{fill:var(--muted)}
.center-block{display:flex;justify-content:center}
.eg{margin-top:-8px}
/* title and end */
.title,.end{display:flex;align-items:center;gap:72px;padding-top:0}
.title-text{flex:1}
.eyebrow{font-size:32px;color:var(--amber);font-weight:600;letter-spacing:.04em;margin-bottom:36px}
.hero{font-size:112px;line-height:1.02;font-weight:700;letter-spacing:-.025em;margin-bottom:40px}
.lead{font-size:44px;line-height:1.3;color:var(--night-muted);max-width:820px;margin-bottom:72px}
.lead.small{font-size:36px;margin:40px 0 0}
.names{font-size:40px;font-weight:600;line-height:1.35}
.names span{font-weight:400;color:var(--night-muted);margin-left:14px;font-variant-numeric:tabular-nums}
.title-art{flex:0 0 784px;display:flex;flex-direction:column;align-items:center;gap:14px}
.title-art figcaption{font-size:28px;color:var(--night-muted)}
/* slide 2 facts */
.facts{display:grid;grid-template-columns:repeat(4,1fr);gap:48px;margin-top:72px;border-top:3px solid var(--ink);
  padding-top:32px}
.facts b{display:block;font-size:84px;font-weight:700;line-height:1;letter-spacing:-.02em}
.facts span{display:block;font-size:40px;color:var(--muted);margin-top:14px}
/* slide 3 */
.split{display:flex;gap:96px;align-items:center}
.split-text{flex:1}
.formula{font-size:64px;font-weight:600;color:var(--orange);margin-bottom:48px;white-space:nowrap}
.big-line{font-size:52px;line-height:1.3;font-weight:600;margin-bottom:56px}
.quiet{font-size:40px;line-height:1.35;color:var(--muted);max-width:820px}
/* code */
.code{font-family:'IBM Plex Mono',ui-monospace,monospace;font-size:36px;line-height:1.4;color:var(--night-ink);
  background:#0B0E1F;border-radius:20px;padding:40px 52px;white-space:pre;width:fit-content}
.code .cm{color:#7E86A6}
.code .race{color:#12152A;background:var(--amber);border-radius:8px;padding:2px 10px;margin-left:-10px;font-weight:500}
.code-note{font-size:40px;margin-top:32px;display:flex;align-items:center;gap:20px}
.swatch{width:28px;height:28px;border-radius:6px;background:var(--amber);flex:0 0 28px}
.src{position:absolute;right:128px;top:178px;font-size:26px;color:var(--night-muted)}
/* slide 6 */
.cols3{display:grid;grid-template-columns:repeat(3,1fr);gap:64px}
.cols3>div{border-top:3px solid var(--ink);padding-top:28px}
.k{font-size:34px;color:var(--muted);margin-bottom:10px}
.night .k{color:var(--night-muted)}
.cols3 .v{font-size:48px;font-weight:600;margin-bottom:28px}
.cols3 .n{font-size:96px;font-weight:700;letter-spacing:-.02em;line-height:1;color:var(--orange)}
.cols3 .n small{font-size:44px;font-weight:600}
.cols3 .vs{font-size:34px;color:var(--muted);margin-top:16px}
.band{position:absolute;left:128px;right:128px;bottom:88px;font-size:44px;font-weight:600;padding-top:28px;
  border-top:3px solid currentColor}
.night .band{border-color:var(--night-rule)}
/* slide 7 */
.hero-pair{display:grid;grid-template-columns:1fr 1fr;gap:96px;margin-top:8px}
.huge{font-size:220px;font-weight:700;line-height:.95;letter-spacing:-.04em;color:var(--amber)}
.huge small{font-size:120px;margin-left:8px}
.cap{font-size:44px;line-height:1.3;margin-top:28px;font-weight:600}
.cap span{font-weight:400;color:var(--night-muted)}
/* charts */
.chart svg{display:block;overflow:visible}
.chart-row{display:flex;gap:72px;align-items:flex-start}
.aside{flex:1;padding-top:40px}
.aside .v{font-size:44px;line-height:1.25;font-weight:600;margin-bottom:56px}
.foot{position:absolute;left:128px;bottom:64px;font-size:36px;color:var(--muted)}
/* slide 12 */
.compare{display:flex;flex-direction:column;gap:56px;margin-top:8px}
.compare .row{display:grid;grid-template-columns:520px 360px 140px auto;align-items:baseline}
.compare .lbl{font-size:44px;font-weight:600;align-self:center}
.compare .from{font-size:150px;font-weight:700;color:var(--random);letter-spacing:-.03em;line-height:1;text-align:right}
.compare .arrow{font-size:96px;color:var(--muted);text-align:center}
.compare .to{font-size:150px;font-weight:700;color:var(--orange);letter-spacing:-.03em;line-height:1}
.compare .to small{font-size:56px;font-weight:600;letter-spacing:0}
.legend-line{display:grid;grid-template-columns:520px 360px 140px auto;font-size:40px;font-weight:600}
.legend-line .r{grid-column:2;text-align:right;color:var(--random)}
.legend-line .n{grid-column:4;color:var(--orange)}
/* slide 13 */
.demo{display:flex;gap:56px;padding:72px 64px 72px 128px}
.demo-text{flex:0 0 520px;display:flex;flex-direction:column}
.demo h2{font-size:60px;margin-bottom:56px}
.key{list-style:none;font-size:40px;display:flex;flex-direction:column;gap:22px;margin-bottom:auto}
.key i{display:inline-block;width:30px;height:30px;border-radius:50%;background:var(--c);margin-right:22px;
  vertical-align:-3px}
.key i.ring{background:none;border:5px solid var(--c)}
.hint{font-size:28px;line-height:1.4;color:var(--night-muted);margin-top:40px}
.btn{display:inline-block;margin-top:28px;font-size:34px;font-weight:600;color:#12152A;background:var(--amber);
  border-radius:12px;padding:16px 28px;text-decoration:none;width:fit-content}
.demo-frame{flex:1;position:relative;overflow:hidden;border-radius:16px;background:#0a0c0f}
.demo-frame iframe{position:absolute;left:0;top:-104px;width:1140px;height:1060px;border:0;
  transform:scale(1.07);transform-origin:0 104px}
/* slide 14 */
.takeaways{display:flex;flex-direction:column}
.takeaways>div{display:grid;grid-template-columns:300px 1fr;align-items:baseline;border-top:3px solid var(--rule);
  padding:30px 0}
.takeaways .k{font-size:40px;margin:0}
.takeaways .v{font-size:52px;font-weight:600;line-height:1.2}
.takeaways .accent{color:var(--orange)}
.takeaways .accent span{color:var(--muted);font-weight:400}
#black{position:fixed;inset:0;background:#000;display:none;z-index:9}
body.black #black{display:block}
/* still and print: everything visible, no motion */
.still .slide,.still .step{transition:none}
.still .step{opacity:1}
@page{size:1920px 1080px;margin:0}
@media print{
  html,body{overflow:visible;height:auto;background:none}
  #stage{position:static;transform:none!important}
  .slide{position:relative;opacity:1;visibility:visible;break-after:page;page-break-after:always}
  .step{opacity:1}
}
"""

JS = r"""
const slides=[...document.querySelectorAll('.slide')];
const META=JSON.parse(document.getElementById('meta').textContent);
const stage=document.getElementById('stage');
const params=new URLSearchParams(location.search);
const still=params.has('still');
if(still)document.documentElement.classList.add('still');
let cur=0,step=0,t0=null,pw=null;
function maxStep(i){return +(slides[i].dataset.steps||0)}
function fit(){const k=Math.min(innerWidth/1920,innerHeight/1080);
  stage.style.transform=`translate(-50%,-50%) scale(${k})`;stage.style.transformOrigin='center';
  stage.style.left='50%';stage.style.top='50%';}
function show(i,s){cur=Math.max(0,Math.min(slides.length-1,i));step=Math.max(0,Math.min(maxStep(cur),s));
  if(still)step=maxStep(cur);
  slides.forEach((el,k)=>el.classList.toggle('on',k===cur));
  slides[cur].querySelectorAll('.step').forEach(el=>el.classList.toggle('shown',+el.dataset.step<=step));
  history.replaceState(null,'','#'+(cur+1)+(location.search?'':''));
  presenter();}
function next(){if(step<maxStep(cur))show(cur,step+1);else if(cur<slides.length-1)show(cur+1,0)}
function prev(){if(step>0)show(cur,step-1);else if(cur>0)show(cur-1,maxStep(cur-1))}
function key(e){const k=e.key;
  if(['ArrowRight','PageDown',' ','Enter'].includes(k)){e.preventDefault();next()}
  else if(['ArrowLeft','PageUp','Backspace'].includes(k)){e.preventDefault();prev()}
  else if(k==='Home')show(0,0);else if(k==='End')show(slides.length-1,0);
  else if(k==='f'||k==='F'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()}
  else if(k==='b'||k==='B'||k==='.')document.body.classList.toggle('black');
  else if(k==='p'||k==='P')openPresenter();
  else if(k==='t'||k==='T'){t0=Date.now();presenter()}}
addEventListener('keydown',key);
addEventListener('resize',fit);
document.addEventListener('click',e=>{if(e.target.closest('a,iframe'))return;window.focus()});
function fmt(ms){const s=Math.max(0,Math.round(ms/1000));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}
function sec(t){const [m,s]=t.split(':');return +m*60+ +s}
function openPresenter(){if(t0===null)t0=Date.now();
  pw=window.open('','deck-presenter','width=1200,height=760');if(!pw)return;
  pw.document.open();pw.document.write(`<!doctype html><meta charset="utf-8"><title>Presenter</title><style>
  body{margin:0;font-family:'IBM Plex Sans',system-ui,sans-serif;background:#12152A;color:#EDEAE2;padding:28px 36px}
  .top{display:flex;gap:28px;align-items:baseline;font-size:24px;color:#A2A7BA}
  #clock{font-size:56px;color:#EDEAE2;font-weight:700;font-variant-numeric:tabular-nums}
  #late{font-size:28px;font-weight:600}#who{font-size:34px;color:#FFB000;font-weight:700;margin:18px 0 6px}
  #title{font-size:30px;font-weight:600;margin-bottom:18px}#notes{font-size:30px;line-height:1.45;max-width:1100px}
  #next{margin-top:24px;font-size:22px;color:#A2A7BA}</style>
  <div class="top"><span id="clock">0:00</span><span id="ends"></span><span id="late"></span><span id="pos"></span>
  <span>keys: arrows, T resets the clock</span></div>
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
fit();
show((parseInt(location.hash.slice(1))||1)-1,0);
"""


def build() -> str:
    tl = timeline()
    sl = slide_list()
    assert len(tl) == len(sl), f"demo_script.md timeline has {len(tl)} rows, the deck has {len(sl)} slides"
    parts, meta = [], []
    for i, (s, t) in enumerate(zip(sl, tl), start=1):
        assert t["no"] == i
        cls = " ".join(x for x in (s["theme"], s.get("cls", "")) if x)
        steps = f' data-steps="{s["steps"]}"' if s.get("steps") else ""
        parts.append(f'<section class="slide {cls}" id="s{i}"{steps} aria-label="Slide {i}">{s["body"]}'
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
<!-- Generated by tools/make_deck.py from results/; do not edit by hand. -->
<style>
{font_faces()}
{root}
{CSS}</style></head>
<body>
<div id="stage">
{chr(10).join(parts)}
</div>
<div id="black"></div>
<script type="application/json" id="meta">{json.dumps(meta, ensure_ascii=False).replace("</", "<\\/")}</script>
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
    subprocess.run([find_chrome(), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                    f"--user-data-dir={profile}", "--virtual-time-budget=3000", *args],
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
