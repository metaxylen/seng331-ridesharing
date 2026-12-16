"""Build the class presentation deck: slides/SENG331_RideSharing.pptx.

All numbers are read from results/*.json and results/*.csv (never typed in by hand);
base-case inputs come from SimConfig. Images come from figures/ and docs/event_graph/.
Run from the repo root:

    .venv/bin/python tools/make_slides.py

Look: a night city map and transit wayfinding. Near-black background, one signal
amber for the key number on each slide, Arial (metric-identical to Liberation Sans, so
PowerPoint and the LibreOffice PDF lay out the same), slide numbers as stop badges and
a route line along the bottom that marks how far the talk has come.
"""
from __future__ import annotations

import io
import itertools
import json
import pickle
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd
from PIL import Image, ImageChops
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ridesim import plots
from ridesim.config import SimConfig

RES = ROOT / "results"
FIG = ROOT / "figures"
OUT = ROOT / "slides" / "SENG331_RideSharing.pptx"


# ---------------------------------------------------------------- design tokens
def _c(h: str) -> RGBColor:
    return RGBColor.from_string(h.lstrip("#"))


BG = _c("#101214")        # night
SURFACE = _c("#1B1E22")   # code panel
STREET = _c("#1C2025")    # minor streets on the map
LINE = _c("#30353C")      # avenues, rules, route line
DIM = _c("#646A73")       # passed stops, footers
MUTED = _c("#A3A9B1")     # secondary text
INK = _c("#ECEDEE")       # primary text
SIGNAL = _c("#FFC72C")    # taxi amber: the key number, the current stop
PANEL = _c("#FFFFFF")     # light panel behind matplotlib charts
FONT, MONO = "Arial", "Courier New"
SW, SH = 13.333, 7.5      # 16:9, inches
MX = 0.7                  # side margin
CW = SW - 2 * MX          # content width
TOP = 1.75                # content starts here, below the one-line title
N_SLIDES = 15

# ---------------------------------------------------------------- data
S = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
V = json.loads((RES / "verification.json").read_text(encoding="utf-8"))
EFF = pd.read_csv(RES / "exp_factorial_effects.csv")
SWEEP = pd.read_csv(RES / "exp_sweep_summary.csv")
PTS = pd.read_csv(RES / "exp_factorial_points.csv")
PILOT = S["pilot"]
ADJ = PILOT["adjusted_ci"]
RUN = S["recorded_replication"]["summary"]
with open(RES / "base_replication.pkl", "rb") as _fh:
    BASE_RUN = pickle.load(_fh)       # the recorded replication 0, for the slide-size Q(t) and B(t)
IM = S["input_model"]
HL = S["headline"]                     # Law's d(n): avg_time_in_queue_all
N_TESTS = int(re.search(r"(\d+) passed", (RES / "pytest_output.txt").read_text(encoding="utf-8")).group(1))
PILOT_SD = PILOT["pilot_ci"][HL]["sd"]
FINAL_SD = ADJ[HL]["sd"]
CFG = SimConfig()
v1, v4, v5, v7, v8 = V["V1"], V["V4"], V["V5"], V["V7"], V["V8"]
v6 = list(V["V6"].values())
CHECKS_PASS = [  # the pass rule of each V&V check, applied to the recorded results
    all(r["balanced"] for r in v1),
    V["V2"]["same_replication_identical"] and V["V2"]["other_replication_differs"],
    V["V3"]["violations"] == 0,
    v4["inf_patience_abandoned"] == 0,
    v5["max_Q"] == 0 and v5["n_abandoned"] == 0,
    all(c["all_identical"] for c in v6),
    max(v7["rel_error_L"], v7["rel_error_Q"]) < 0.01,
    v8["rel_error"] <= v8["tolerance"],
]
TARGET_AB, TARGET_D = 0.05, 0.25       # our service target (assumption, slide 11)


def eff(effect: str, response: str) -> float:
    row = EFF[(EFF.effect == effect) & (EFF.response == response)].iloc[0]
    return float(row["mean"])


def sweep(n: int, policy: str, col: str) -> float:
    row = SWEEP[(SWEEP.n_drivers == n) & (SWEEP.policy == policy)].iloc[0]
    return float(row[col])


def meets(n: int, policy: str) -> bool:
    return (sweep(n, policy, "abandonment_rate_mean") <= TARGET_AB
            and sweep(n, policy, "avg_time_in_queue_all_mean") < TARGET_D)


def fleet_needed(policy: str) -> int:
    return min(n for n in sorted(SWEEP.n_drivers.unique()) if meets(n, policy))


def nearest_never_worse(df: pd.DataFrame, keys: list[str]) -> bool:
    cols = ["avg_rider_wait_mean", "avg_time_in_queue_all_mean", "abandonment_rate_mean"]
    w = df.pivot_table(index=keys, columns="policy", values=cols)
    return all((w[(c, "nearest")] <= w[(c, "random")]).all() for c in cols)


def signed(x: float, fmt: str = "+.2f") -> str:
    return format(x, fmt).replace("-", "−")


N_NEAR, N_RAND = fleet_needed("nearest"), fleet_needed("random")
NEVER_WORSE = (nearest_never_worse(PTS, ["n_drivers", "demand_scale"])
               and nearest_never_worse(SWEEP, ["n_drivers"]))
_hi = PTS[(PTS.n_drivers == N_NEAR) & (PTS.policy == "nearest") & (PTS.demand_scale == PTS.demand_scale.max())]
HIGH_DEMAND_FAILS = bool(_hi.abandonment_rate_mean.iloc[0] > TARGET_AB)
assert all(CHECKS_PASS) and NEVER_WORSE and HIGH_DEMAND_FAILS, "a slide claim no longer holds"

# ---------------------------------------------------------------- helpers
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, runs, size=18, color=INK, bold=False, font=FONT,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=0, line_gap=None):
    """Text box. `runs` is a str, or a list of lines; a line is a str or a list of
    (text, color, bold) runs. `spacing` is letter spacing in 1/100 pt."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = [runs] if isinstance(runs, str) else runs
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if line_gap is not None:
            p.space_after = Pt(line_gap)
        for t, c, b in ([(line, color, bold)] if isinstance(line, str) else line):
            r = p.add_run()
            r.text = t
            r.font.size, r.font.name, r.font.bold = Pt(size), font, b
            r.font.color.rgb = c or color
            if spacing:
                r.font._rPr.set("spc", str(spacing))
    return box


def caps(slide, x, y, w, label, color=MUTED, size=12, align=PP_ALIGN.LEFT):
    """Small spaced capitals, the signage label style."""
    return text(slide, x, y, w, 0.3, label.upper(), size=size, color=color, bold=True,
                spacing=160, align=align)


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb, shp.line.width = line[0], Pt(line[1])
    return shp


def dot(slide, cx, cy, d, fill, line=None):
    return rect(slide, cx - d / 2, cy - d / 2, d, d, fill, line, shape=MSO_SHAPE.OVAL)


def rule(slide, x1, y1, x2, y2, color=LINE, width=1.0, dash=False):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                    Inches(x2), Inches(y2))
    ln.line.color.rgb, ln.line.width = color, Pt(width)
    if dash:
        ln.line.dash_style = MSO_LINE.DASH
    return ln


def path(slide, pts, color, width, dash=False):
    for (x1, y1), (x2, y2) in itertools.pairwise(pts):
        rule(slide, x1, y1, x2, y2, color, width, dash)


def crop_white(im):
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    return im.crop(bbox) if bbox else im


def chart(slide, src, x, y, w, h, pad=0.12):
    """Chart on a light panel at (x, y): fitted into w x h, aspect ratio kept, top-left
    aligned to the grid. Returns the panel's (width, height)."""
    im = src if isinstance(src, Image.Image) else Image.open(src).convert("RGB")
    iw, ih = im.size
    k = min((w - 2 * pad) / iw, (h - 2 * pad) / ih)
    pw, ph = iw * k, ih * k
    rect(slide, x, y, pw + 2 * pad, ph + 2 * pad, PANEL)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    buf.seek(0)
    slide.shapes.add_picture(buf, Inches(x + pad), Inches(y + pad), Inches(pw), Inches(ph))
    return pw + 2 * pad, ph + 2 * pad


def stat(slide, x, y, w, number, label, size=44, color=SIGNAL, label_size=14, label_h=0.55):
    """A big number under a thin rule, with a short label: the signage look."""
    rule(slide, x, y, x + w, y, LINE, 1.0)
    num_h = size / 72 * 1.15
    text(slide, x, y + 0.1, w, num_h, number, size=size, color=color, bold=True)
    text(slide, x, y + 0.12 + num_h, w, label_h, label, size=label_size, color=MUTED)


def city_grid(slide, x0, y0, x1, y1):
    """The night map: a dim street grid in (x0, y0, x1, y1), idle drivers as grey dots and
    one amber route from a pickup (ring) to a drop-off (dot)."""
    xs = [x0 + d for d in (0.3, 0.95, 1.4, 2.35, 2.8, 3.75, 4.45, 4.95, 5.6)]
    ys = [y0 + d for d in (0.4, 1.15, 1.6, 2.5, 3.3, 3.75, 4.6, 5.5, 6.05)]
    for i, x in enumerate(xs):
        rule(slide, x, y0, x, y1, LINE if i % 4 == 2 else STREET, 2.5 if i % 4 == 2 else 1.0)
    for j, y in enumerate(ys):
        rule(slide, x0, y, x1, y, LINE if j % 3 == 1 else STREET, 2.5 if j % 3 == 1 else 1.0)
    for i, j in ((3, 6), (7, 3), (0, 2), (5, 8), (8, 5)):
        dot(slide, xs[i], ys[j], 0.12, DIM)
    pts = [(xs[i], ys[j]) for i, j in ((1, 7), (1, 4), (4, 4), (4, 1), (6, 1))]
    path(slide, pts, SIGNAL, 4.5)
    dot(slide, *pts[0], 0.3, BG, (SIGNAL, 3.5))
    dot(slide, *pts[-1], 0.3, SIGNAL)


def new_slide(no, kicker, title, speaker, notes):
    """Slide with stop badge, kicker, assertion title and the route line footer."""
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    s.notes_slide.notes_text_frame.text = notes
    if title:
        badge = rect(s, MX, 0.6, 0.66, 0.66, SIGNAL)
        tf = badge.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = f"{no:02d}"
        r.font.size, r.font.bold, r.font.name = Pt(22), True, FONT
        r.font.color.rgb = BG
        caps(s, MX + 0.95, 0.58, 8.0, kicker, color=MUTED, size=12)
        text(s, MX + 0.95, 0.9, CW - 0.95, 1.0, title, size=26, bold=True, color=INK)
    # route line: one stop per slide, the current stop in amber
    y, x0, x1 = 6.98, MX, SW - MX
    step = (x1 - x0) / (N_SLIDES - 1)
    if no > 1:
        rule(s, x0, y, x0 + (no - 1) * step, y, DIM, 2.0)
    if no < N_SLIDES:
        rule(s, x0 + (no - 1) * step, y, x1, y, LINE, 2.0)
    for i in range(N_SLIDES):
        cx = x0 + i * step
        if i + 1 == no:
            dot(s, cx, y, 0.24, SIGNAL, (BG, 2.0))
        else:
            dot(s, cx, y, 0.11, DIM if i + 1 < no else BG, (DIM if i + 1 < no else LINE, 1.25))
    caps(s, MX, 7.12, 6.0, f"Speaker  {speaker}", color=MUTED, size=10)
    caps(s, SW - MX - 6.0, 7.12, 6.0, "SENG 331  ·  Ride-sharing dispatch", color=DIM, size=10,
         align=PP_ALIGN.RIGHT)
    return s


def timetable(slide, x, y, cols, rows, row_h, size=17):
    """Rows of text without a table frame: thin rules between rows, like a departure
    board. `cols` = [(width, header, align)], rows = lists of str or (str, color)."""
    xx = x
    for w, head, al in cols:
        caps(slide, xx, y, w, head, color=DIM, size=10, align=al)
        xx += w
    y += 0.38
    width = sum(c[0] for c in cols)
    for i, row in enumerate(rows):
        rule(slide, x, y + i * row_h, x + width, y + i * row_h, LINE, 0.75)
        xx = x
        for (w, _, al), cell_ in zip(cols, row):
            t, c = (cell_, None) if isinstance(cell_, str) else cell_
            text(slide, xx, y + i * row_h, w - 0.1, row_h, t, size=size, align=al,
                 color=c or INK, anchor=MSO_ANCHOR.MIDDLE)
            xx += w
    rule(slide, x, y + len(rows) * row_h, x + width, y + len(rows) * row_h, LINE, 0.75)


# ---------------------------------------------------------------- slide-size figures
# The notebook figures are made for a page. Projected, their text would be 5 to 8 pt, so slides 4 and 8 to 12
# use figures drawn here at the size they are shown (about 1:1), with the same colours and the same numbers.
_SLIDE_RC = {"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False}


def _fig_to_image(fig) -> Image.Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=250, facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def event_graph_image(width: float, height: float) -> Image.Image:
    """The event graph of notebook section 2 with large text: seven events, the edges with their delays and
    conditions, and the dashed cancelling edge from Dropoff to Abandon."""
    node_fill, node_edge, ink = "#E8F0FB", "#1F3A6E", "#14181C"
    with plt.rc_context(_SLIDE_RC):
        fig = plt.figure(figsize=(width, height))
        ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    top, low, box_h = height - 1.05, 0.62, 1.05
    nodes = {   # name: (x centre, y centre, box width, sub text)
        "Run": (0.95, top, 1.6, "t = 0\nQ = 0, all drivers\nfree"),
        "Arrival": (3.75, top, 1.9, "n_system += 1\nQ += 1 if no driver\nis free"),
        "Assign": (6.85, top, 2.0, "choose a driver by\npolicy (nearest or\nrandom)"),
        "Pickup": (10.0, top, 1.6, "n_trip += 1"),
        "End": (0.95, low, 1.6, "t = 480: stop and\ncollect statistics"),
        "Abandon": (3.75, low, 1.9, "Q −= 1\nabandoned += 1"),
        "Dropoff": (10.0, low, 2.4, "served += 1, n_trip −= 1\nif Q = 0: driver is free"),
    }
    for name, (x, y, w, sub) in nodes.items():
        fill, edge = (node_fill, node_edge)
        if name == "Abandon":
            fill, edge = "#FBE9E6", "#A63A2B"
        if name == "End":
            fill, edge = "#EEEEEE", "#555555"
        ax.add_patch(plt.Rectangle((x - w / 2, y - box_h / 2), w, box_h, facecolor=fill, edgecolor=edge,
                                   linewidth=1.8, zorder=3))
        ax.text(x, y + 0.3, name, ha="center", va="center", fontsize=14, fontweight="bold", color=ink, zorder=4)
        ax.text(x, y - 0.1, sub, ha="center", va="center", fontsize=10, color=ink, zorder=4, linespacing=1.15)

    def arrow(p, q, color="#1F3A6E", dashed=False):
        ax.annotate("", xy=q, xytext=p, zorder=2, arrowprops={
            "arrowstyle": "-|>", "color": color, "linewidth": 1.8, "linestyle": "--" if dashed else "-",
            "shrinkA": 0, "shrinkB": 0})

    def label(x, y, txt, ha="center", color=ink, size=10.5):
        ax.text(x, y, txt, ha=ha, va="center", fontsize=size, color=color, zorder=4, linespacing=1.15,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0})

    x_of = {k: v[0] for k, v in nodes.items()}
    w_of = {k: v[2] for k, v in nodes.items()}
    right = lambda n: x_of[n] + w_of[n] / 2
    left = lambda n: x_of[n] - w_of[n] / 2
    mid = (top + low) / 2
    arrow((right("Run"), top), (left("Arrival"), top))
    label((right("Run") + left("Arrival")) / 2, top + 0.2, "0")
    arrow((right("Arrival"), top), (left("Assign"), top))
    label((right("Arrival") + left("Assign")) / 2, top + 0.4, "delay 0\nif driver free")
    arrow((right("Assign"), top), (left("Pickup"), top))
    label((right("Assign") + left("Pickup")) / 2, top + 0.4, "pickup time\np = 2 + 6d/√2")
    arrow((x_of["Run"], top - box_h / 2), (x_of["End"], low + box_h / 2))
    label(x_of["Run"] + 0.08, mid, "480 min", ha="left")
    arrow((x_of["Arrival"] - 0.5, top - box_h / 2), (x_of["Abandon"] - 0.5, low + box_h / 2))
    label(x_of["Arrival"] - 0.42, mid, "patience time,\nif no driver is free", ha="left")
    arrow((x_of["Pickup"], top - box_h / 2), (x_of["Dropoff"], low + box_h / 2))
    label(x_of["Pickup"] + 0.08, mid, "trip time T", ha="left")
    start, end = (left("Dropoff") + 0.35, low + box_h / 2), (x_of["Assign"] + 0.55, top - box_h / 2)
    arrow(start, end)
    label(7.55, mid, "delay 0, if Q > 0:\nthe driver takes the\nhead of the list", ha="right")
    arrow((left("Dropoff"), low - 0.2), (right("Abandon"), low - 0.2), color="#A63A2B", dashed=True)
    label((left("Dropoff") + right("Abandon")) / 2, low + 0.0, "cancels the Abandon of the rider who gets the driver",
          color="#A63A2B")
    # the self-loop of Arrival: the next arrival after t_a
    x0, y0 = x_of["Arrival"], top + box_h / 2
    ax.plot([x0 - 0.35, x0 - 0.35, x0 + 0.35], [y0, y0 + 0.22, y0 + 0.22], color=node_edge, linewidth=1.8, zorder=2)
    arrow((x0 + 0.35, y0 + 0.22), (x0 + 0.35, y0 + 0.01))
    ax.text(x0 + 0.55, y0 + 0.22, "next Arrival after t_a ~ Exp", ha="left", va="center", fontsize=10.5, color=ink)
    return _fig_to_image(fig)


def effects_image(width: float, height: float) -> Image.Image:
    """Factorial effects on d(n) with large text: mean and 95% interval of the six terms."""
    rows = EFF[EFF.response == HL].reset_index(drop=True)
    with plt.rc_context(_SLIDE_RC):
        fig, ax = plt.subplots(figsize=(width, height))
    for i, r in rows.iterrows():
        color = plots.BLUE if (r["low"] > 0 or r["high"] < 0) else plots.GREY
        ax.errorbar(r["mean"], i, xerr=[[r["mean"] - r["low"]], [r["high"] - r["mean"]]], fmt="o", color=color,
                    elinewidth=3.5, capsize=7, capthick=2.5, markersize=9, zorder=3)
        ax.annotate(f"{signed(r['mean'], '+.3f')}", (r["mean"], i), xytext=(0, 13), textcoords="offset points",
                    ha="center", fontsize=12, color="#222222",
                    bbox={"boxstyle": "square,pad=0.15", "facecolor": "white", "edgecolor": "none"})   # keeps the zero line off the number
    ax.axvline(0, color=plots.RED, linestyle="--", linewidth=1.4)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([plots.effect_label(t) for t in rows["effect"]], fontsize=12.5)
    ax.set_ylim(len(rows) - 0.4, -0.8)
    ax.margins(x=0.12)
    ax.tick_params(axis="x", labelsize=12)
    ax.set_xlabel("Effect on d(n) in min (high − low)", fontsize=12)
    ax.grid(axis="x", color="#E3E3E3")
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return _fig_to_image(fig)


def sweep_image(width: float, height: float) -> Image.Image:
    """Abandonment rate against fleet size, both policies, with 95% intervals and the 5% target."""
    with plt.rc_context(_SLIDE_RC):
        fig, ax = plt.subplots(figsize=(width, height))
    for policy, color in (("nearest", plots.BLUE), ("random", plots.ORANGE)):
        d = SWEEP[SWEEP.policy == policy].sort_values("n_drivers")
        ax.errorbar(d.n_drivers, d.abandonment_rate_mean, yerr=[d.abandonment_rate_mean - d.abandonment_rate_low,
                    d.abandonment_rate_high - d.abandonment_rate_mean], fmt="-o", color=color, linewidth=2.4,
                    markersize=7, capsize=4, label=policy.capitalize(), zorder=3)
    ax.axhline(TARGET_AB, color=plots.RED, linestyle="--", linewidth=1.4)
    ax.text(40, TARGET_AB + 0.008, "target: 5%", ha="right", fontsize=12, color=plots.RED)
    ax.set_xlabel("Number of drivers", fontsize=13)
    ax.set_ylabel("Abandonment rate (mean, 95% CI)", fontsize=13)
    ax.set_xticks(sorted(SWEEP.n_drivers.unique()))
    ax.tick_params(labelsize=12)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.grid(color="#E3E3E3")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=13, loc="upper right", bbox_to_anchor=(1.0, 0.92))
    fig.tight_layout()
    return _fig_to_image(fig)


def _step_ax(ax, trace, t_end, **kw):
    t, v = plots._step_xy(trace, t_end)
    ax.plot(t, v, drawstyle="steps-post", **kw)


def _style_projection(ax, fs=14):
    ax.tick_params(labelsize=fs)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5))
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5, integer=True))
    ax.grid(color="#E3E3E3")
    ax.set_axisbelow(True)


def queue_image(width: float, height: float) -> Image.Image:
    """Q(t) of the recorded replication with its time average, 14 pt text."""
    from ridesim.stats import time_average
    t_end = BASE_RUN.cfg.horizon_min
    with plt.rc_context(_SLIDE_RC):
        fig, ax = plt.subplots(figsize=(width, height))
    _step_ax(ax, BASE_RUN.q_trace, t_end, color=plots.ORANGE, linewidth=2.0)
    m = time_average(BASE_RUN.q_trace, t_end)
    ax.axhline(m, color=plots.RED, linestyle=":", linewidth=2.4, label=f"time-average Q = {m:.2f}")
    ax.set_xlim(0, t_end)
    ax.set_ylim(0, max(v for _, v in BASE_RUN.q_trace) * 1.45)
    _style_projection(ax)
    ax.set_title("Queue length Q(t)", fontsize=16, fontweight="bold")
    ax.set_xlabel("Simulation time (min)", fontsize=14)
    ax.set_ylabel("Requests waiting", fontsize=14)
    ax.legend(frameon=False, fontsize=14, loc="upper center")
    fig.tight_layout()
    return _fig_to_image(fig)


def busy_image(width: float, height: float) -> Image.Image:
    """B(t) of the recorded replication with the fleet size and its time average, 14 pt text."""
    from ridesim.stats import time_average
    t_end, n = BASE_RUN.cfg.horizon_min, BASE_RUN.cfg.n_drivers
    with plt.rc_context(_SLIDE_RC):
        fig, ax = plt.subplots(figsize=(width, height))
    _step_ax(ax, BASE_RUN.b_trace, t_end, color=plots.BLUE, linewidth=2.0)
    ax.axhline(n, color=plots.RED, linestyle="--", linewidth=2.0, label=f"fleet N = {n}")
    m = time_average(BASE_RUN.b_trace, t_end)
    ax.axhline(m, color=plots.GREY, linestyle=":", linewidth=2.4, label=f"time-average B = {m:.1f}")
    ax.set_xlim(0, t_end)
    ax.set_ylim(0, n * 1.1)
    _style_projection(ax)
    ax.set_yticks([0, 10, 20, 30])
    ax.set_title("Busy drivers B(t)", fontsize=16, fontweight="bold")
    ax.set_xlabel("Simulation time (min)", fontsize=14)
    ax.set_ylabel("Busy drivers", fontsize=14)
    ax.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.95, fontsize=14, loc="lower right")
    fig.tight_layout()
    return _fig_to_image(fig)


def ci_compare_image(width: float, height: float) -> Image.Image:
    """Pilot versus adjusted 95% interval of the two delay measures, with the headline mean +/- beta band."""
    pilot = pd.read_csv(RES / "pilot_ci.csv").set_index("label")
    adj = pd.read_csv(RES / "pilot_adjusted_ci.csv").set_index("label")
    beta = PILOT["beta_min"]
    measures = (("avg_time_in_queue_all", "d(n), all riders"), ("avg_queue_delay", "served riders"))
    rows = [(f"{nice}\n{kind}, n = {int(fr.loc[m, 'n'])}", fr.loc[m], col)
            for m, nice in measures for kind, fr, col in (("pilot", pilot, plots.ORANGE), ("adjusted", adj, plots.BLUE))]
    with plt.rc_context(_SLIDE_RC):
        fig, ax = plt.subplots(figsize=(width, height))
    centre = float(adj.loc[HL, "mean"])
    ax.axvspan(centre - beta, centre + beta, color=plots.GREEN, alpha=0.18, zorder=0,
               label=f"headline mean ± β (β = {beta} min)")
    for i, (_, r, col) in enumerate(rows):
        ax.errorbar(r["mean"], i, xerr=[[r["mean"] - r["low"]], [r["high"] - r["mean"]]], fmt="o", color=col,
                    elinewidth=3.5, capsize=7, capthick=2.5, markersize=9, zorder=3)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=14)
    ax.set_ylim(len(rows) - 0.4, -0.6)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
    ax.tick_params(axis="x", labelsize=14)
    ax.set_xlabel("Average delay (min), mean and 95% CI", fontsize=14)
    ax.grid(axis="x", color="#E3E3E3")
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=14, loc="upper center", bbox_to_anchor=(0.4, -0.2))
    fig.tight_layout()
    return _fig_to_image(fig)


def policy_image(width: float, height: float) -> Image.Image:
    """Random versus nearest at the four design points: delay in queue and rider wait, mean with 95% CI bars."""
    measures = (("avg_time_in_queue_all", "Delay in queue d(n), min"), ("avg_rider_wait", "Rider wait, min"))
    groups = PTS[["n_drivers", "demand_scale"]].drop_duplicates().sort_values(["n_drivers", "demand_scale"])
    labels = [f"{int(d)}\n×{s}" for d, s in groups.itertuples(index=False)]
    x = range(len(groups))
    with plt.rc_context(_SLIDE_RC):
        fig, axes = plt.subplots(1, 2, figsize=(width, height))
    for ax, (resp, title) in zip(axes, measures, strict=True):
        for k, (policy, color) in enumerate((("random", plots.ORANGE), ("nearest", plots.BLUE))):
            rows = [PTS[(PTS.n_drivers == d) & (PTS.demand_scale == sc) & (PTS.policy == policy)].iloc[0]
                    for d, sc in groups.itertuples(index=False)]
            ax.bar([i + (k - 0.5) * 0.38 for i in x], [r[f"{resp}_mean"] for r in rows], 0.38,
                   yerr=[r[f"{resp}_hw"] for r in rows], capsize=4, color=color, label=policy.capitalize())
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, fontsize=14)
        ax.set_xlabel("drivers / demand", fontsize=14)
        ax.set_title(title, fontsize=15, fontweight="bold")
        ax.tick_params(axis="y", labelsize=14)
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5))
        ax.grid(axis="y", color="#E3E3E3")
        ax.grid(axis="x", visible=False)
        ax.set_axisbelow(True)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=2, frameon=False, fontsize=14, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    return _fig_to_image(fig)


# ================================================================ 1. Title
s = new_slide(1, None, None, "Alparslan", (
    "Hello everyone. We are Alparslan, Doruk and Yiğit Burak, and this is our SENG 331 term project. "
    "We built a discrete-event simulation of a ride-sharing dispatch system in a city zone, using SimPy. "
    "In the next twelve minutes we show the model, how we checked it, and what it tells us about fleet size, "
    "dispatch policy and demand."))
city_grid(s, 7.35, 0, SW, 6.6)
caps(s, MX, 1.0, 6.4, "SENG 331  \u00b7  Modeling and Simulation  \u00b7  Fall 2026", color=SIGNAL, size=13)
text(s, MX, 1.45, 6.5, 2.5, ["Ride-Sharing", "Dispatch in a", "City Zone"], size=48, bold=True)
text(s, MX, 4.1, 6.0, 0.7, ["A SimPy discrete-event simulation",
                           f"of one {CFG.horizon_min / 60:.0f}-hour shift"], size=20, color=MUTED)
rule(s, MX, 5.0, MX + 1.2, 5.0, SIGNAL, 3.0)
text(s, MX, 5.15, 6.4, 1.0, ["Alparslan Kılınç  \u00b7  220205001",
                            "Doruk Bayram Kılıç  \u00b7  230205038",
                            "Yiğit Burak Çetin  \u00b7  230204005"], size=16, bold=True)
text(s, MX, 6.3, 6.2, 0.4, "December 2026", size=14, color=MUTED)

# ================================================================ 2. Problem
s = new_slide(2, "The problem", "A rider with no free driver waits, and may give up", "Yiğit Burak", (
    "We simulate one central district during one eight-hour shift. "
    "Ride requests arrive at random. If a driver is free, the request is matched at once; the driver drives to the "
    "rider and then drives the rider to the destination. If nobody is free, the request joins one waiting list, "
    "and the rider either gets a driver or loses patience and leaves. "
    "We want to know how long riders wait, how many give up, how busy the drivers are, and how fleet size, dispatch "
    "policy and demand change this."))
LY, BY = 2.75, 3.95                     # main line, waiting branch
xs = [1.0, 4.6, 8.2, 11.8]
path(s, [(xs[0], LY), (xs[-1], LY)], INK, 3.0)
path(s, [(xs[0], LY), (xs[0], BY), (xs[1], BY), (xs[1], LY)], MUTED, 2.0)
rule(s, 2.8, BY, 2.8, 4.75, DIM, 2.0, dash=True)
for x, name in zip(xs, ("Request", "Matched", "Picked up", "Dropped off")):
    dot(s, x, LY, 0.3, BG, (INK, 3.0))
    caps(s, x - 1.2, LY - 0.55, 2.4, name, color=INK, size=13, align=PP_ALIGN.CENTER)
for x0, x1, label in ((xs[0], xs[1], "free driver: at once"),
                      (xs[1], xs[2], f"drive to rider, {CFG.pickup_min:.0f} to {CFG.pickup_max:.0f} min"),
                      (xs[2], xs[3], "trip to the destination")):
    text(s, x0 + 0.3, LY + 0.15, x1 - x0 - 0.6, 0.35, label, size=14, color=MUTED, align=PP_ALIGN.CENTER)
dot(s, 2.8, BY, 0.26, BG, (MUTED, 2.0))
text(s, 1.15, BY + 0.12, 1.55, 0.6, ["no free driver:", "FIFO list"], size=13, color=MUTED)
text(s, 2.95, BY + 0.12, 1.5, 0.6, "a driver frees up", size=13, color=MUTED)
dot(s, 2.8, 4.75, 0.26, DIM)
text(s, 3.05, 4.62, 5.0, 0.3, [[("Abandoned", INK, True), ("  patience runs out", MUTED, False)]], size=14)
for i, (num, lab) in enumerate([
        (f"{CFG.n_drivers}", f"drivers ({min(S['sweep']['drivers'])} to {max(S['sweep']['drivers'])} studied)"),
        (f"{CFG.mean_interarrival_min * 60:.0f} s", "mean time between requests"),
        (f"{CFG.trip_mean_min:.0f} min", "mean trip time (lognormal)"),
        (f"{CFG.patience_mean_min:.0f} min", "mean patience (exponential)")]):
    stat(s, MX + i * 3.05, 5.35, 2.75, num, lab, size=36, label_size=13, label_h=0.35)

# ================================================================ 3. Assumptions
s = new_slide(3, "Key modeling assumptions", "Pickup time grows with distance, so the policy matters",
              "Yiğit Burak", (
    "The course gives ranges, so we made a few decisions and wrote each one down. "
    "The most important one is geometry: the city is a unit square, and pickup time depends on the distance between "
    "driver and rider. Without positions, the nearest-driver and random-driver policies would be the same policy. "
    "Drivers stay where they drop a rider, the waiting list is first-in first-out, and we simulate one shift that "
    "starts with an empty system."))
caps(s, MX, TOP + 0.05, 4.5, "The key decision", color=SIGNAL, size=12)
text(s, MX, TOP + 0.45, 4.4, 0.5, "pickup time =", size=20, color=MUTED)
text(s, MX, TOP + 0.9, 4.6, 0.8, "2 + 6·d/√2 min", size=40, bold=True, color=SIGNAL)
text(s, MX, TOP + 1.95, 3.85, 2.4, [
    "d = driver-to-rider distance in a unit-square city, so every pickup takes 2 to 8 min.",
    "Without positions, nearest and random dispatch would be the same policy."],
    size=16, color=MUTED, line_gap=10)
sq, sx, sy = 1.95, 4.75, TOP + 0.5        # the unit square with one driver and one rider
rect(s, sx, sy, sq, sq, None, (DIM, 1.25))
drv, rdr = (sx + 0.45, sy + 1.5), (sx + 1.55, sy + 0.45)
rule(s, *drv, *rdr, SIGNAL, 2.0, dash=True)
dot(s, *drv, 0.2, INK)
dot(s, *rdr, 0.22, BG, (SIGNAL, 2.5))
text(s, sx + 1.05, sy + 1.0, 0.4, 0.3, "d", size=16, bold=True, color=SIGNAL)
text(s, sx, sy + sq + 0.08, sq, 0.3, "driver  ·  rider", size=12, color=DIM, align=PP_ALIGN.CENTER)
rule(s, 7.25, TOP, 7.25, 6.45, LINE, 1.0)
timetable(s, 7.6, TOP, [(5.0, "Other decisions we made", PP_ALIGN.LEFT)], [
    ["Base case inside the course ranges"],
    ["Drivers stay where they drop a rider"],
    ["One FIFO list; a freed driver takes its head"],
    ["Patience runs only while waiting"],
    [f"One {CFG.horizon_min:.0f}-min shift, starting empty"],
], row_h=0.78, size=17)

# ================================================================ 4. Event graph
s = new_slide(4, "Event graph", "A drop-off hands the driver to the head of the list and cancels that rider's abandon",
              "Yiğit Burak", (
    "This is the event graph of the model, redrawn large; the full figure with the legend is in the notebook. "
    "Events are nodes and the edges say which event schedules which. "
    "A request arrives and schedules the next arrival. It is either assigned at once or joins the waiting list. "
    "A pickup is followed by a drop-off, and the drop-off frees the driver. If riders are waiting, the driver "
    "takes the head of the list at once. "
    "The special edge is the cancelling edge: the drop-off cancels the abandon event of that rider."))
pw, ph = chart(s, event_graph_image(CW - 0.24, 3.45), MX, TOP + 0.2, CW, 3.7)
cw3 = (CW - 0.6) / 3
for i, (name, desc, col) in enumerate([
        ("Arrival", "next arrival; assign a driver or join the list", INK),
        ("Dropoff", "frees the driver for the head of the list", INK),
        ("Abandon", "dashed edge: the rider got a driver", SIGNAL)]):
    x, y = MX + i * (cw3 + 0.3), TOP + 0.2 + ph + 0.2
    rule(s, x, y, x + cw3, y, LINE, 1.0)
    text(s, x, y + 0.1, cw3, 0.4, name, size=18, bold=True, color=col)
    text(s, x, y + 0.48, cw3, 0.35, desc, size=15, color=MUTED)

# ================================================================ 5. SimPy design
s = new_slide(5, "SimPy design", "Each waiting rider races a driver against its patience",
              "Alparslan", (
    "Every rider is a SimPy process, and every driver trip is another process. "
    "The key line is the race: the rider yields on a driver-available event OR a patience timeout, whichever comes first. "
    "When a driver finishes a trip, release pops the head of the waiting list and triggers its event in the same step, "
    "so a timeout at the same instant sees it as triggered and the rider does not abandon. "
    "This is how the cancelling edge of the event graph is implemented."))
code = [
    ("def request_process(self, i):", None),
    ("    rec = self.new_record(i)", None),
    ("    if self.free:", "# driver free"),
    ("        assign(select_driver(...))", None),
    ("        return", None),
    ("    got = self.env.event()", "# join the list"),
    ("    self.waiting.append((rec, got))", None),
    ("    yield got | self.env.timeout(patience)", None),
    ("    if not got.triggered:", "# patience won"),
    ("        self.waiting.remove((rec, got))", None),
    ("        rec.t_abandon = self.env.now", None),
]
rect(s, MX, TOP, 7.4, 4.45, SURFACE)
text(s, MX + 0.35, TOP + 0.3, 7.0, 4.0, [
    [(c, SIGNAL if "yield" in c else INK, "yield" in c)] + ([("   " + com, DIM, False)] if com else [])
    for c, com in code], size=15, font=MONO, line_gap=4.2)
text(s, MX, 6.57, 7.4, 0.25, "Simplified from src/ridesim/model.py", size=11, color=DIM)
rx, steps = 8.55, [("Arrival generator", "one request_process per rider", INK),
                   ("request_process", "assign now, or race: driver vs. patience", SIGNAL),
                   ("driver_service", "timeout(pickup), then timeout(trip)", INK),
                   ("release", "freed driver takes the head of the list", INK)]
path(s, [(rx, TOP + 0.25), (rx, TOP + 0.25 + 3 * 1.3)], MUTED, 3.0)
for i, (name, desc, col) in enumerate(steps):
    y = TOP + 0.25 + i * 1.3
    dot(s, rx, y, 0.3, BG if col == INK else SIGNAL, (col, 3.0))
    text(s, rx + 0.4, y - 0.2, SW - MX - rx - 0.4, 0.4, name, size=18, bold=True, color=col, font=MONO)
    text(s, rx + 0.4, y + 0.2, SW - MX - rx - 0.4, 0.6, desc, size=14, color=MUTED)

# ================================================================ 6. Input modeling
s = new_slide(6, "Input modeling", "Sampled inputs match their targets", "Doruk", (
    "These are all the random inputs. Arrivals are exponential with a mean of thirty seconds. "
    "Trip time is lognormal with mean ten and standard deviation four minutes; NumPy needs the parameters of the "
    "underlying normal, so we convert them first, and a check with one hundred thousand samples confirms the mean "
    "and the standard deviation. Pickup time comes from the driver-rider distance. "
    "Each replication has six independent random streams, which gives common random numbers between configurations."))
timetable(s, MX, TOP, [(2.6, "Input", PP_ALIGN.LEFT), (1.85, "Distribution", PP_ALIGN.LEFT),
                       (3.05, "Parameters (min)", PP_ALIGN.LEFT)], [
    ["Between requests", "Exponential", f"mean {CFG.mean_interarrival_min} ÷ demand"],
    ["Trip time", "Lognormal", f"mean {CFG.trip_mean_min:.0f}, sd {CFG.trip_sd_min:.0f}"],
    ["", "", (f"μ = {IM['mu']:.3f}, σ = {IM['sigma']:.3f}", MUTED)],
    ["Pickup time", "2 + 6·d/√2", "d = driver-rider distance"],
    ["Rider patience", "Exponential", f"mean {CFG.patience_mean_min:.0f}"],
    ["Positions", "Uniform", "unit square"],
], row_h=0.66, size=17)
stat(s, 8.75, TOP, 3.9, f"{IM['trip_mean_sample']:.2f} / {IM['trip_sd_sample']:.2f}",
     [f"trip mean / sd, min; target {CFG.trip_mean_min:.0f} / {CFG.trip_sd_min:.0f}", f"({IM['n_trips']:,} draws)"],
     size=40)
stat(s, 8.75, TOP + 1.5, 3.9, f"{IM['pickup_mean_sample']:.2f} min",
     [f"mean pickup; analytic {IM['pickup_mean_analytic']:.2f}", f"({IM['n_pickups']:,} draws)"], size=40)
stat(s, 8.75, TOP + 3.0, 3.9, "6 streams", "per replication: common random numbers across configurations",
     size=40, color=INK)

# ================================================================ 7. V&V
s = new_slide(7, "Verification and validation",
              f"The model matches queueing theory: Erlang-C within {v8['rel_error']:.1%}", "Alparslan", (
    "Verification asks if the code does what we meant, validation asks if it behaves like theory we trust. "
    "Checks one to six are verification tests: every request is counted once, runs are reproducible, no driver is "
    "idle while someone waits, and the extreme settings behave as expected. "
    f"Check seven, Little's law, holds within {max(v7['rel_error_L'], v7['rel_error_Q']):.2%}. "
    "Check eight is the strongest: with exponential trips and zero pickup the model is an M/M/5 queue, and the "
    f"simulated queue delay is within {v8['rel_error']:.1%} of the exact Erlang-C value "
    f"({v8['simulated_wq_min']:.2f} against {v8['erlang_c_wq_min']:.2f} minutes, "
    f"{v8['n_replications']} long replications after a warm-up)."))
stat(s, MX, TOP, 4.6, f"{v8['rel_error']:.1%}",
     f"V8  M/M/{v8['servers']} vs Erlang-C: Wq {v8['simulated_wq_min']:.2f} vs {v8['erlang_c_wq_min']:.2f} min "
     f"({v8['n_replications']} long runs)", size=60, label_h=0.6)
stat(s, MX, TOP + 2.25, 4.6, f"{v7['rel_error_L']:.2%}",
     f"V7  Little's law: L = {v7['avg_L']:.2f} vs λW = {v7['lambda_x_time_in_system']:.2f}",
     size=60, color=INK, label_h=0.6)
r0 = v1[0]
timetable(s, 6.0, TOP, [(0.75, "ID", PP_ALIGN.LEFT), (3.65, "Verification check", PP_ALIGN.LEFT),
                        (2.23, "Result", PP_ALIGN.RIGHT)], [
    [("V1", SIGNAL), "Every request counted once",
     (f"{r0['n_requests']} = {r0['n_served']}+{r0['n_abandoned']}+{r0['n_in_system_end']}", MUTED)],
    [("V2", SIGNAL), "Same seed, same result", ("identical", MUTED)],
    [("V3", SIGNAL), "No idle driver while one waits", (f"{V['V3']['violations']} violations", MUTED)],
    [("V4", SIGNAL), "∞ patience: nobody abandons", (f"{v4['inf_patience_abandoned']} abandoned", MUTED)],
    [("V5", SIGNAL), "500 drivers: nobody waits", (f"max queue {v5['max_Q']}", MUTED)],
    [("V6", SIGNAL), "Same riders in every setup", (f"{v6[0]['requests_compared']} requests", MUTED)],
], row_h=0.58, size=16)
text(s, 6.0, 6.2, 6.63, 0.35, [[(f"{sum(CHECKS_PASS)} of {len(CHECKS_PASS)} checks pass", INK, True),
                                (f"  ·  {N_TESTS} unit tests pass", MUTED, False)]], size=15)

# ================================================================ 8. One replication
s = new_slide(8, "One replication: Q(t) and B(t)",
              f"One shift: the queue peaks at {RUN['max_Q']} and is mostly empty", "Alparslan", (
    "This is replication zero of the base case, one 480-minute shift. "
    "Q of t, on the left, is the number of waiting requests. It is zero most of the time and shows short bursts, "
    "because a queue can only form when all thirty drivers are busy. "
    "B of t, on the right, is the number of busy drivers. It climbs from zero to about thirty in the first fifteen "
    "minutes, since the run starts empty, and then stays between about twelve and thirty. "
    "One run is only one random draw, so the next step is to use many replications."))
cw = (CW - 0.25) / 2
chart(s, queue_image(cw - 0.24, 3.06), MX, TOP, cw, 3.3)
chart(s, busy_image(cw - 0.24, 3.06), MX + cw + 0.25, TOP, cw, 3.3)
for i, (num, lab, col) in enumerate([
        (f"{RUN['max_Q']}", "maximum queue length", SIGNAL),
        (f"{RUN[HL]:.3f} min", "d(n): delay in queue, all riders", INK),
        (f"{RUN['abandonment_rate']:.1%}", f"abandoned ({RUN['n_abandoned']} of {RUN['n_requests']})", INK),
        (f"{RUN['utilization_busy']:.1%}", "drivers busy (pickup or trip)", INK)]):
    stat(s, MX + i * 3.05, 5.5, 2.75, num, lab, size=30, color=col, label_size=13, label_h=0.35)

# ================================================================ 9. Output analysis
q = ADJ[HL]
pq = PILOT["pilot_ci"][HL]
atn = PILOT["ci_at_pilot_n_star"]
FN, SN = S["factorial"]["n"], S["sweep"]["n"]
s = new_slide(9, "Output analysis: how many replications?",
              f"The pilot underestimated variance: n = {PILOT['n_final']}, not {PILOT['n_star_pilot']}", "Doruk", (
    "The headline measure is Law's d of n: the average time in the queue over all riders, including those who "
    "gave up. "
    f"We start with a pilot of {S['n0']} replications. It gives {pq['mean']:.3f} minutes, but the half-width is "
    f"{pq['half_width']:.3f}, which is too wide. We chose an error margin beta of {PILOT['beta_min']} minutes, "
    f"about ten percent of the pilot mean. Law's formula on the pilot says n star equals {PILOT['n_star_pilot']}, "
    f"but with {PILOT['n_at_pilot_n_star']} replications the half-width is still {atn['half_width']:.3f}, above beta. "
    f"The reason is that the formula uses the pilot variance, and ten values underestimate it: the standard "
    f"deviation was {PILOT_SD:.3f} in the pilot and {FINAL_SD:.3f} with {PILOT['n_final']} replications. "
    f"So we use a sequential procedure: after every step we re-estimate the variance and the new n star, and stop "
    f"when the half-width is at most beta. For the base case it stops at n = {PILOT['n_final']} with a half-width of "
    f"{q['half_width']:.3f}. The same procedure gives n = {FN} for the factorial design and n = {SN} for the "
    "fleet sweep, with one common n per group."))
pw, ph = chart(s, ci_compare_image(6.9 - 0.24, 4.36), MX, TOP, 6.9, 4.6)
cx = MX + pw + 0.45
stat(s, cx, TOP, SW - MX - cx, f"n* = {PILOT['n_star_pilot']}",
     [f"Law's formula on {S['n0']} pilot runs (sd {PILOT_SD:.3f})",
      f"at n = {PILOT['n_at_pilot_n_star']}: half-width {atn['half_width']:.3f} > β = {PILOT['beta_min']}"], size=40, color=INK, label_h=0.75)
stat(s, cx, TOP + 1.75, SW - MX - cx, f"n = {PILOT['n_final']}",
     [f"sequential rule (sd {FINAL_SD:.3f}):", f"d(n) = {q['mean']:.3f} ± {q['half_width']:.3f} min ≤ β"],
     size=40, label_h=0.75)
rule(s, cx, TOP + 3.5, SW - MX, TOP + 3.5, LINE, 1.0)
text(s, cx, TOP + 3.62, SW - MX - cx, 0.9, [
    [("Same rule, per point:", MUTED, False)],
    [(f"factorial n = {FN}  ·  sweep n = {SN}", INK, True)]], size=16, line_gap=4)

# ================================================================ 10. Factorial
d_dr, d_dm = eff("n_drivers", HL), eff("demand_scale", HL)
p_q, p_w = eff("policy", HL), eff("policy", "avg_rider_wait")
s = new_slide(10, "Factorial experiment", "Fleet size and demand move the delay; policy barely does",
              "Doruk", (
    "We ran a two-to-the-three full factorial design: 20 or 30 drivers, random or nearest policy, demand times 0.8 "
    f"or 1.2, with {S['factorial']['n']} replications at each of the eight points, chosen by the sequential procedure. "
    "The chart shows the effect on the delay in the queue d of n; each dot is the change from the low to the high level. "
    "Fleet size and demand are the big levers and they pull in opposite directions. "
    "The policy barely changes the queue delay, but it matters a lot for the rider wait, because the nearest "
    "driver shortens the pickup."))
pw, ph = chart(s, effects_image(6.2 - 0.24, 4.3), MX, TOP, 6.2, 4.6)
cx = MX + pw + 0.45
for i, (num, lab, col) in enumerate([
        (f"{signed(d_dr)} min", "drivers 20 → 30", SIGNAL),
        (f"{signed(d_dm)} min", "demand ×0.8 → ×1.2", SIGNAL),
        (f"{signed(p_q)} min", f"policy random → nearest; but rider wait {signed(p_w)} min", INK)]):
    stat(s, cx, TOP + i * 1.42, SW - MX - cx, num, lab, size=36, color=col, label_h=0.45)
text(s, cx, TOP + 4.3, SW - MX - cx, 0.4,
     f"Effect on d(n); 2³ design, n = {S['factorial']['n_per_point']} per point, 95% CI",
     size=12, color=DIM)

# ================================================================ 11. Fleet sweep
s = new_slide(11, "How many drivers do we need?",
              f"{N_NEAR} drivers meet our target with nearest; random needs {N_RAND}", "Doruk", (
    f"We swept the fleet from 15 to 40 drivers at the base demand, {S['sweep']['n']} replications per point. "
    "Our own target, which the course does not give, is at most five percent abandonment and a queue delay under "
    "0.25 minutes, measured as d of n. "
    "With the nearest policy, 30 drivers just meet the target and 25 clearly miss it. "
    "With a random dispatcher, 30 drivers are not enough and 35 are needed. "
    "Beyond 35 drivers we mainly add idle time."))
pw, ph = chart(s, sweep_image(6.6 - 0.24, 3.75), MX, TOP, 6.6, 4.0)
text(s, MX, TOP + ph + 0.15, pw, 0.6, [
    [("Target (our assumption): ", INK, True),
     (f"≤ {TARGET_AB:.0%} abandonment and d(n) < {TARGET_D} min", MUTED, False)],
    [(f"Base demand, n = {S['sweep']['n']} replications per point", DIM, False)],
    [("Assumes riders wait 5 min on average before leaving; with 3 min patience abandonment is the risk, "
      + "with 7 min the delay (sections 8.5, 8.7, 10).", DIM, False)]], size=12, line_gap=2)


def fleet_cell(n, pol):
    col = SIGNAL if n == fleet_needed(pol) else (INK if meets(n, pol) else DIM)
    return (f"{sweep(n, pol, 'abandonment_rate_mean'):.1%}  ·  "
            + f"{sweep(n, pol, 'avg_time_in_queue_all_mean'):.2f}", col)


cx = MX + pw + 0.45
timetable(s, cx, TOP, [(1.0, "Drivers", PP_ALIGN.LEFT), (2.3, "Nearest", PP_ALIGN.LEFT),
                       (SW - MX - cx - 3.3, "Random", PP_ALIGN.LEFT)],
          [[str(n), fleet_cell(n, "nearest"), fleet_cell(n, "random")] for n in (25, 30, 35, 40)],
          row_h=0.62, size=17)
text(s, cx, TOP + 0.38 + 4 * 0.62 + 0.15, SW - MX - cx, 0.9,
     [[("abandonment  ·  d(n) in min", DIM, False)],
      [("amber: smallest fleet that meets the target", DIM, False)]], size=12, line_gap=2)

# ================================================================ 12. Policy comparison
g = lambda col, pol: sweep(N_NEAR, pol, col)
s = new_slide(12, "Dispatch policy: nearest vs. random",
              "Nearest dispatch is never worse and cuts the rider wait", "Doruk", (
    "These bars compare the two policies at the four design points. "
    "The nearest policy is never worse than random. "
    "On the left, the delay in the queue is almost the same, because when every driver is busy, the freed driver takes "
    "the head of the list whatever the policy. "
    "On the right, the rider wait is clearly shorter with nearest dispatch, because the pickup drive is shorter. "
    "The gain is largest when there are several free drivers to choose from."))
pw, ph = chart(s, policy_image(8.4 - 0.24, 3.9), MX, TOP, 8.4, 4.14)
text(s, MX, TOP + ph + 0.15, pw, 0.6,
     f"Nearest is at or below random at all {len(PTS)} design points and all {len(SWEEP) // 2} sweep fleet "
     "sizes, for wait, d(n) and abandonment.", size=14, color=MUTED)
cx = MX + pw + 0.45
text(s, cx, TOP, SW - MX - cx, 0.35, f"At {N_NEAR} drivers, random → nearest", size=14, color=MUTED)
for i, (num, lab, col) in enumerate([
        (f"{g('avg_rider_wait_mean', 'random'):.2f} → {g('avg_rider_wait_mean', 'nearest'):.2f}",
         "rider wait, min", SIGNAL),
        (f"{g('abandonment_rate_mean', 'random'):.1%} → {g('abandonment_rate_mean', 'nearest'):.1%}",
         "abandonment", INK),
        (f"{g('avg_time_in_queue_all_mean', 'random'):.2f} → {g('avg_time_in_queue_all_mean', 'nearest'):.2f}",
         "d(n), min", INK)]):
    stat(s, cx, TOP + 0.45 + i * 1.3, SW - MX - cx, num, lab, size=28, color=col, label_h=0.35)

# ================================================================ 13. Live replay
# The clip is a screen recording of figures/replay.html (tools/make_figures.py), cut to
# the two maps; the deck embeds it, so it plays offline in PowerPoint. The PDF shows the
# poster frame. The full recording, with the results panel, is figures/replay_demo.mp4.
s = new_slide(13, "Live replay (bonus)", "Same riders: random dispatch sends drivers across town",
              "Yiğit Burak", (
    "This is our replay. It does not run its own simulation; it replays the event log of replication zero, so it "
    "shows exactly what the numbers come from. Both maps get the same riders at the same time and place; only the "
    "dispatch rule differs. Grey dots are free drivers, amber dots drive to a pickup and the amber line joins each "
    "one to its rider, white dots carry a rider, and red rings are waiting riders whose ring shrinks with their "
    "patience. On the left the amber lines are long, because a random free driver may be across town. On the right "
    "they are short. By the end of the shift nearest dispatch has fewer abandonments and a shorter mean rider wait, "
    "and the panel under the replay shows the same over all replications. "
    "If the video does not play, we open figures/replay.html in a browser; it works offline."))
VID = FIG / "slide_replay.mp4"
POSTER = FIG / "slide_replay_poster.png"
vw, vh = 6.95, 6.95 * 716 / 1080
rect(s, MX, TOP, vw + 0.16, vh + 0.16, SURFACE)
s.shapes.add_movie(str(VID), Inches(MX + 0.08), Inches(TOP + 0.08), Inches(vw), Inches(vh),
                   poster_frame_image=str(POSTER), mime_type="video/mp4")
cx = MX + vw + 0.6
caps(s, cx, TOP, SW - MX - cx, "Left random  ·  right nearest", color=INK, size=12)
text(s, cx, TOP + 0.32, SW - MX - cx, 0.35, "same riders in both maps (CRN)", size=14, color=MUTED)
for i, (colr, lab, ring) in enumerate([("#5B6570", "free driver", False),
                                       ("#FFB000", "driving to a pickup, line to its rider", False),
                                       ("#F3EFE6", "rider on board", False),
                                       ("#FF5A4E", "waiting rider, ring = patience left", True)]):
    y = TOP + 1.0 + i * 0.5
    dot(s, cx + 0.15, y + 0.15, 0.24, BG if ring else _c(colr), line=(_c(colr), 2.0) if ring else None)
    text(s, cx + 0.45, y, SW - MX - cx - 0.45, 0.35, lab, size=15)
rule(s, cx, TOP + 3.1, SW - MX, TOP + 3.1, LINE, 1.0)
caps(s, cx, TOP + 3.22, SW - MX - cx, "Live demo  ·  plays offline", color=SIGNAL, size=12)
link = text(s, cx, TOP + 3.6, SW - MX - cx, 0.4, "figures/replay.html", size=15, font=MONO, color=SIGNAL)
link.click_action.hyperlink.address = "../figures/replay.html"  # shape link keeps the colour
text(s, cx, TOP + 4.0, SW - MX - cx, 0.7,
     "Opens in any browser, no internet. Space plays, 1/2/3 set the speed. "
     "Backup: figures/replay_demo.mp4", size=13, color=MUTED)

# ================================================================ 14. Conclusions
s = new_slide(14, "Conclusions", f"Send the nearest driver; {N_NEAR} drivers serve base demand",
              "Alparslan", (
    "To sum up. The model is verified and agrees with Little's law and with an exact queueing result. "
    "The base case is busy but stable. Fleet size and demand matter most: twenty drivers cannot serve this demand, "
    "and thirty are enough for the base demand but not for twenty percent more. "
    "Send the nearest free driver. It is never worse and gives riders a shorter wait. "
    "Limits: a simple unit-square city, constant demand, and assumed distributions. "
    "Thank you, we are happy to take questions."))
timetable(s, MX, TOP - 0.38, [(2.4, "", PP_ALIGN.LEFT), (CW - 2.4, "", PP_ALIGN.LEFT)], [
    [("Checked", SIGNAL), (f"{sum(CHECKS_PASS)} of {len(CHECKS_PASS)} checks pass  ·  Erlang-C "
                           f"{v8['rel_error']:.1%}  ·  Little's law {v7['rel_error_L']:.2%}")],
    [("Base case", SIGNAL), (f"{ADJ['utilization_busy']['mean']:.0%} busy  ·  rider wait "
                             f"{ADJ['avg_rider_wait']['mean']:.1f} min  ·  d(n) {q['mean']:.2f} ± "
                             f"{q['half_width']:.3f} min  ·  {ADJ['abandonment_rate']['mean']:.1%} abandon")],
    [("Fleet", SIGNAL), (f"{N_NEAR} drivers with nearest, {N_RAND} with random; {N_NEAR} are not enough "
                         f"at demand ×{PTS.demand_scale.max()}")],
    [("Policy", SIGNAL), f"Nearest: never worse, rider wait {abs(p_w):.2f} min shorter on average"],
    [("Limits", MUTED), ("Unit-square city, constant demand, assumed (not fitted) distributions", MUTED)],
], row_h=0.86, size=20)

# ================================================================ 15. Thank you
s = new_slide(15, None, None, "Alparslan, Doruk, Yiğit Burak", (
    "Thank you for listening. All three of us are happy to answer questions. "
    "The full notebook, with the SimPy code, all results and the animation, is in the repository."))
city_grid(s, 7.35, 0, SW, 6.6)
caps(s, MX, 1.7, 6.4, "End of the line", color=SIGNAL, size=13)
text(s, MX, 2.15, 6.4, 1.2, "Questions?", size=60, bold=True)
rule(s, MX, 3.55, MX + 1.2, 3.55, SIGNAL, 3.0)
text(s, MX, 3.8, 6.4, 1.0, ["Alparslan Kılınç", "Doruk Bayram Kılıç", "Yiğit Burak Çetin"], size=18, bold=True)
text(s, MX, 5.0, 6.2, 0.8, "Notebook with code, results and both animations: SENG331_RideSharing.ipynb",
     size=15, color=MUTED)

assert len(prs.slides) == N_SLIDES
OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
print(f"saved {OUT} ({len(prs.slides)} slides)")
