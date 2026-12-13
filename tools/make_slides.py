"""Build the class presentation deck: slides/SENG331_RideSharing.pptx.

All numbers are read from results/*.json and results/*.csv (never typed in by hand).
Images come from figures/ and docs/event_graph/. Run from the repo root:

    .venv/bin/python tools/make_slides.py
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pandas as pd
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = ROOT / "figures"
OUT = ROOT / "slides" / "SENG331_RideSharing.pptx"

# ---------------------------------------------------------------- design tokens
ACCENT = RGBColor(0x0E, 0x4D, 0x64)    # the one dark accent colour
TINT = RGBColor(0xE8, 0xF0, 0xF3)      # light tint of the accent for cards
INK = RGBColor(0x1F, 0x29, 0x33)       # body text
MUTED = RGBColor(0x5B, 0x67, 0x70)     # footer, captions
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"
MONO = "Courier New"
SW, SH = 13.333, 7.5                   # 16:9 in inches
MX = 0.6                               # side margin
TITLE_SIZE, BODY, SMALL = 34, 20, 14

# ---------------------------------------------------------------- data
S = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
V = json.loads((RES / "verification.json").read_text(encoding="utf-8"))
EFF = pd.read_csv(RES / "exp_factorial_effects.csv")
SWEEP = pd.read_csv(RES / "exp_sweep_summary.csv")
PTS = pd.read_csv(RES / "exp_factorial_points.csv")
PILOT = S["pilot"]
ADJ = PILOT["adjusted_ci"]
RUN = S["recorded_replication"]["summary"]
IM = S["input_model"]
HL = S["headline"]                     # Law's d(n): avg_time_in_queue_all
SEQ = pd.read_csv(RES / "sequential_history.csv")
N_TESTS = int(re.search(r"(\d+) passed", (RES / "pytest_output.txt").read_text(encoding="utf-8")).group(1))
PILOT_SD = PILOT["pilot_ci"][HL]["sd"]
FINAL_SD = ADJ[HL]["sd"]


def eff(effect: str, response: str) -> float:
    row = EFF[(EFF.effect == effect) & (EFF.response == response)].iloc[0]
    return float(row["mean"])


def sweep(n: int, policy: str, col: str) -> float:
    row = SWEEP[(SWEEP.n_drivers == n) & (SWEEP.policy == policy)].iloc[0]
    return float(row[col])


# ---------------------------------------------------------------- helpers
prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]
_page = {"n": 0}


def rgb_hex(c: RGBColor) -> str:
    return str(c)


def add_text(slide, x, y, w, h, text, size=BODY, bold=False, color=INK, align=PP_ALIGN.LEFT,
             font=FONT, anchor=MSO_ANCHOR.TOP, italic=False):
    """Plain text box; `text` is a str or a list of (str, bold) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    runs = [(text, bold)] if isinstance(text, str) else text
    for t, b in runs:
        r = p.add_run()
        r.text = t
        r.font.size = Pt(size)
        r.font.bold = b
        r.font.italic = italic
        r.font.name = font
        r.font.color.rgb = color
    return box


def add_bullets(slide, x, y, w, h, items, size=BODY, color=INK, gap=10):
    """Bulleted list; each item is a str or (bold lead, rest)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "285750")
        pPr.set("indent", "-285750")
        for tag in ("buNone", "buChar", "buAutoNum"):
            for el in pPr.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}" + tag):
                pPr.remove(el)
        clr = etree.SubElement(pPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}buClr")
        etree.SubElement(clr, "{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr").set(
            "val", rgb_hex(ACCENT))
        bu = etree.SubElement(pPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}buChar")
        bu.set("char", "•")
        parts = [(item, False)] if isinstance(item, str) else [(item[0], True), (item[1], False)]
        for t, b in parts:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(size)
            r.font.bold = b
            r.font.name = FONT
            r.font.color.rgb = color
    return box


def add_card(slide, x, y, w, h, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    shp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    return shp


def add_stat(slide, x, y, w, h, number, label, num_size=36):
    """Large number with a small label on a tinted card."""
    add_card(slide, x, y, w, h)
    add_text(slide, x + 0.2, y + 0.12, w - 0.4, h * 0.55, number, size=num_size, bold=True,
             color=ACCENT, anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, x + 0.2, y + h * 0.60, w - 0.4, h * 0.36, label, size=SMALL, color=MUTED)


def add_picture_fit(slide, path_or_img, x, y, w, h):
    """Insert an image scaled to fit the (x, y, w, h) box, centred."""
    if isinstance(path_or_img, Image.Image):
        buf = io.BytesIO()
        path_or_img.save(buf, "PNG")
        buf.seek(0)
        src, (iw, ih) = buf, path_or_img.size
    else:
        src = str(path_or_img)
        iw, ih = Image.open(path_or_img).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(src, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                    Inches(pw), Inches(ph))


def new_slide(title, speaker, notes, dark=False):
    s = prs.slides.add_slide(BLANK)
    _page["n"] += 1
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = ACCENT if dark else WHITE
    if title:
        add_text(s, MX, 0.45, SW - 2 * MX, 0.85, title, size=TITLE_SIZE, bold=True,
                 color=WHITE if dark else ACCENT, anchor=MSO_ANCHOR.MIDDLE)
    fcol = TINT if dark else MUTED
    add_text(s, MX, 7.0, 6, 0.3, f"Speaker: {speaker}", size=12, color=fcol)
    add_text(s, SW - MX - 3, 7.0, 3, 0.3, f"SENG 331 · {_page['n']}", size=12, color=fcol,
             align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def add_table(slide, x, y, w, col_w, rows, header, row_h=0.5, size=15):
    nrows, ncols = len(rows) + 1, len(header)
    gt = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w),
                                Inches(row_h * nrows))
    tbl = gt.table
    # drop the default table style banding so our own fills are the only styling
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i in range(nrows):
        tbl.rows[i].height = Inches(row_h)
        for j in range(ncols):
            cell = tbl.cell(i, j)
            txt = header[j] if i == 0 else rows[i - 1][j]
            cell.text = ""
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT if i == 0 else (TINT if i % 2 == 0 else WHITE)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(size)
            r.font.name = FONT
            r.font.bold = i == 0 or j == 0
            r.font.color.rgb = WHITE if i == 0 else INK
    return tbl


def _crop_white(path):
    from PIL import ImageChops
    im = Image.open(path).convert("RGB")
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    return im.crop(bbox) if bbox else im


# ================================================================ 1. Title
s = new_slide(None, "Alparslan", (
    "Hello everyone. We are Alparslan, Doruk and Yiğit Burak, and this is our SENG 331 term project. "
    "We built a discrete-event simulation of a ride-sharing dispatch system in a city zone, using SimPy. "
    "In the next twelve minutes we show the model, how we checked it, and what it tells us about fleet size, "
    "dispatch policy and demand."), dark=True)
add_text(s, MX, 1.9, SW - 2 * MX, 1.8, "Ride-Sharing Dispatch in a City Zone", size=48, bold=True,
         color=WHITE, anchor=MSO_ANCHOR.BOTTOM)
add_text(s, MX, 3.85, SW - 2 * MX, 0.6, "A discrete-event simulation with SimPy", size=28, color=TINT)
add_text(s, MX, 5.2, SW - 2 * MX, 0.45, "SENG 331 · Modeling and Simulation · Fall 2026", size=20, color=WHITE)
add_text(s, MX, 5.7, SW - 2 * MX, 0.45, "Alparslan · Doruk · Yiğit Burak", size=20, color=WHITE)
add_text(s, MX, 6.2, SW - 2 * MX, 0.45, "December 2026", size=20, color=TINT)

# ================================================================ 2. Problem and system
s = new_slide("The problem: dispatching rides in one city zone", "Yiğit Burak", (
    "We simulate one central district during one eight-hour shift. "
    "Ride requests arrive at random. If a driver is free, the request is matched at once; the driver drives to the "
    "rider and then drives the rider to the destination. If nobody is free, the request joins one waiting list, "
    "and the rider either gets a driver or loses patience and leaves. "
    "We want to know how long riders wait, how many give up, how busy the drivers are, and how fleet size, dispatch "
    "policy and demand change this."))
add_bullets(s, MX, 1.7, 6.6, 4.8, [
    ("Requests ", "arrive at random during an 8-hour shift"),
    ("Free driver: ", "matched at once, drives to the rider, then to the destination"),
    ("No free driver: ", "the request joins one first-in first-out waiting list"),
    ("Patience: ", "a waiting rider who runs out of patience abandons"),
    ("Questions: ", "wait, abandonment, utilization; effect of fleet size, policy, demand"),
], size=BODY, gap=14)
cards = [("30", "drivers (control parameter, 20 to 40)"), ("30 s", "mean time between requests"),
         ("10 min", "mean trip time (lognormal)"), ("5 min", "mean rider patience (exponential)")]
for i, (n, lab) in enumerate(cards):
    add_stat(s, 7.7 + (i % 2) * 2.7, 1.8 + (i // 2) * 2.35, 2.5, 2.1, n, lab)
add_text(s, 7.7, 6.5, 5.1, 0.3, "Base case, all times in minutes", size=12, color=MUTED)

# ================================================================ 3. Assumptions
s = new_slide("Key modeling assumptions", "Yiğit Burak", (
    "The course gives ranges, so we made a few decisions and wrote each one down with a label. "
    "The most important one is geometry: the city is a unit square, and pickup time depends on the distance between "
    "driver and rider. Without positions, the nearest-driver and random-driver policies would be the same policy. "
    "Drivers stay where they drop a rider, the waiting list is first-in first-out, and we simulate one shift that "
    "starts with an empty system."))
rows = [
    ("D-1", "Base case inside the course ranges: 30 drivers, a request every 30 s, patience mean 5 min"),
    ("D-3", "City = unit square; pickup time = 2 + 6·d/√2 min, so it always lies in [2, 8]"),
    ("D-5", "After a drop-off the driver stays at the destination and does not reposition"),
    ("D-6", "One FIFO waiting list; a freed driver takes the head of the list"),
    ("D-7", "Patience runs only while waiting; after assignment the rider does not cancel"),
    ("D-11", "Terminating run: one 480-min shift, starting empty with all drivers free"),
]
for i, (tag, txt) in enumerate(rows):
    y = 1.65 + i * 0.84
    chip = add_card(s, MX, y, 0.95, 0.62, fill=ACCENT)
    chip.text_frame.text = tag
    para = chip.text_frame.paragraphs[0]
    para.alignment = PP_ALIGN.CENTER
    para.runs[0].font.size = Pt(18)
    para.runs[0].font.bold = True
    para.runs[0].font.name = FONT
    para.runs[0].font.color.rgb = WHITE
    chip.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_text(s, MX + 1.2, y, SW - 2 * MX - 1.2, 0.62, txt, size=18, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 4. Event graph
s = new_slide("Event graph", "Yiğit Burak", (
    "This is the event graph of the model. Events are nodes and the edges say which event schedules which. "
    "A request arrives and schedules the next arrival. It is either assigned at once or joins the waiting list. "
    "A pickup is followed by a drop-off, and the drop-off frees the driver, who takes the head of the list. "
    "The special edge is the cancelling edge: when a driver takes a rider, the rider's abandon event is cancelled."))
add_picture_fit(s, _crop_white(ROOT / "docs/event_graph/event_graph.png"), MX - 0.1, 1.45, 9.4, 5.4)
chips = [("Arrival", "schedules the next arrival, then assigns a free driver or joins the list"),
         ("Dropoff", "frees the driver, who takes the head of the waiting list"),
         ("Abandon", "patience timeout; cancelled if a driver is assigned first")]
for i, (h, t_) in enumerate(chips):
    y = 1.6 + i * 1.75
    add_card(s, 10.05, y, 2.7, 1.6)
    add_text(s, 10.2, y + 0.1, 2.4, 0.4, h, size=20, bold=True, color=ACCENT)
    add_text(s, 10.2, y + 0.5, 2.4, 1.05, t_, size=13)

# ================================================================ 5. SimPy design
s = new_slide("SimPy design: one process per rider", "Alparslan", (
    "Every rider is a SimPy process, and every driver trip is another process. "
    "The key line is the race: the rider yields on a driver-available event OR a patience timeout, whichever comes first. "
    "When a driver finishes a trip, release pops the head of the waiting list and triggers its event in the same step, "
    "so a timeout at the same instant sees it as triggered and the rider does not abandon. "
    "This is how the cancelling edge of the event graph is implemented."))
code = [
    "def request_process(self, i):",
    "    rec = self.new_record(i)",
    "    if self.free:            # driver free",
    "        assign(select_driver(...))",
    "        return",
    "    got = self.env.event()   # join the list",
    "    self.waiting.append((rec, got))",
    "    yield got | self.env.timeout(patience)",
    "    if not got.triggered:    # patience won",
    "        self.waiting.remove((rec, got))",
    "        rec.t_abandon = self.env.now",
]
add_card(s, MX, 1.6, 7.3, 4.95, fill=TINT, radius=0.03)
box = s.shapes.add_textbox(Inches(MX + 0.25), Inches(1.75), Inches(6.9), Inches(4.7))
tf = box.text_frame
tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
for i, line in enumerate(code):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.space_after = Pt(5)
    r = p.add_run()
    r.text = line
    r.font.name = MONO
    r.font.size = Pt(15)
    r.font.bold = "yield" in line
    r.font.color.rgb = ACCENT if "yield" in line else INK
add_text(s, MX, 6.6, 7.3, 0.3, "Simplified from src/ridesim/model.py", size=12, color=MUTED)
steps = [("Arrival generator", "creates one request_process per rider"),
         ("request_process", "assign now, or race: driver vs. patience"),
         ("driver_service", "timeout(pickup), then timeout(trip)"),
         ("release", "driver takes the head of the list")]
for i, (h, t) in enumerate(steps):
    y = 1.6 + i * 1.3
    card = add_card(s, 8.3, y, 4.4, 0.98, fill=ACCENT)
    add_text(s, 8.5, y + 0.08, 4.0, 0.4, h, size=18, bold=True, color=WHITE)
    add_text(s, 8.5, y + 0.5, 4.0, 0.4, t, size=14, color=TINT)
    if i < len(steps) - 1:
        arr = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(10.3), Inches(y + 1.0), Inches(0.4),
                                 Inches(0.28))
        arr.fill.solid()
        arr.fill.fore_color.rgb = MUTED
        arr.line.fill.background()

# ================================================================ 6. Input modeling
s = new_slide("Input modeling", "Doruk", (
    "These are all the random inputs. Arrivals are exponential with a mean of thirty seconds. "
    "Trip time is lognormal with mean ten and standard deviation four minutes; NumPy needs the parameters of the "
    "underlying normal, so we convert them first, and a check with one hundred thousand samples confirms the mean "
    "and the standard deviation. Pickup time comes from the driver-rider distance. "
    "Each replication has six independent random streams, which gives common random numbers between configurations."))
rows = [
    ("Time between requests", "Exponential", "mean 0.5 min ÷ demand scale"),
    ("Trip time", "Lognormal", f"mean 10, sd 4 min (μ = {IM['mu']:.3f}, σ = {IM['sigma']:.3f})"),
    ("Pickup time", "2 + 6·d/√2", "d = driver-rider distance, 2 to 8 min"),
    ("Rider patience", "Exponential", "mean 5 min"),
    ("Positions", "Uniform", "unit square"),
]
add_table(s, MX, 1.7, 7.9, [2.6, 1.7, 3.6], rows, ["Input", "Distribution", "Parameters"], row_h=0.7, size=15)
add_stat(s, 8.9, 1.7, 3.8, 1.55, f"{IM['trip_mean_sample']:.2f} / {IM['trip_sd_sample']:.2f}",
         f"trip mean / sd in min ({IM['n_trips']:,} draws)", num_size=32)
add_stat(s, 8.9, 3.45, 3.8, 1.55, f"{IM['pickup_mean_sample']:.2f} min",
         f"mean pickup ({IM['n_pickups']:,} draws); analytic {IM['pickup_mean_analytic']:.2f}", num_size=32)
add_stat(s, 8.9, 5.2, 3.8, 1.55, "6 streams", "per replication: common random numbers", num_size=32)

# ================================================================ 7. V&V
v1 = V["V1"][0]
v4, v5, v7, v8 = V["V4"], V["V5"], V["V7"], V["V8"]
v6 = list(V["V6"].values())
s = new_slide("Verification and validation", "Alparslan", (
    "Verification asks if the code does what we meant, validation asks if it behaves like theory we trust. "
    "Checks one to six are verification tests: every request is counted once, runs are reproducible, no driver is "
    "idle while someone waits, and the extreme settings behave as expected. "
    f"Check seven, Little's law, holds within {max(V['V7']['rel_error_L'], V['V7']['rel_error_Q']):.2%}. "
    "Check eight is the strongest: with exponential trips and zero pickup the model is an M/M/5 queue, and the "
    f"simulated queue delay is within {V['V8']['rel_error']:.1%} of the exact Erlang-C value "
    f"({V['V8']['simulated_wq_min']:.2f} against {V['V8']['erlang_c_wq_min']:.2f} minutes, "
    f"{V['V8']['n_replications']} long replications after a warm-up)."))
rows = [
    ("V1", "Every request counted exactly once",
     f"5/5 replications balance (rep 0: {v1['n_requests']} = {v1['n_served']} + {v1['n_abandoned']} + {v1['n_in_system_end']})"),
    ("V2", "Same seed, same results", "identical; a different replication differs"),
    ("V3", "No idle driver while a request waits", f"{V['V3']['violations']} violations at {V['V3']['time_points_with_waiting_request']:,} checked times"),
    ("V4", "Patience limits", f"∞ patience: {v4['inf_patience_abandoned']} abandon; 0.01 min: {v4['tiny_patience_abandonment_rate']:.1%}"),
    ("V5", "500 drivers: nobody waits", f"delay {v5['avg_queue_delay']:.0f}, max queue {v5['max_Q']}, utilization {v5['utilization_busy']:.1%}"),
    ("V6", "Common random numbers", f"same riders in {len(v6)} changed configurations ({v6[0]['requests_compared']} requests)"),
    ("V7", "Little's law L = λW", f"L = {v7['avg_L']:.2f} vs λW = {v7['lambda_x_time_in_system']:.2f} ({v7['rel_error_L']:.2%} error)"),
    ("V8", "M/M/5 vs Erlang-C", f"Wq = {v8['simulated_wq_min']:.2f} vs {v8['erlang_c_wq_min']:.2f} min ({v8['rel_error']:.1%} error)"),
]
add_table(s, MX, 1.55, SW - 2 * MX, [0.8, 4.4, 6.9], rows, ["ID", "Check", "Result"], row_h=0.52, size=15)
add_text(s, MX, 6.5, SW - 2 * MX, 0.35,
         f"All eight pass; the full unit-test suite has {N_TESTS} tests, all passing.", size=16, bold=True,
         color=ACCENT)

# ================================================================ 8. Single run
s = new_slide("One replication: Q(t) and B(t)", "Alparslan", (
    "This is replication zero of the base case, one 480-minute shift. "
    "Q of t, on the left, is the number of waiting requests. It is zero most of the time and shows short bursts, "
    "because a queue can only form when all thirty drivers are busy. "
    "B of t, on the right, is the number of busy drivers. It climbs from zero to about thirty in the first fifteen "
    "minutes, since the run starts empty, and then stays between about twelve and thirty. "
    "One run is only one random draw, so the next step is to use many replications."))
add_picture_fit(s, FIG / "q_t_base.png", MX, 1.55, 6.0, 3.3)
add_picture_fit(s, FIG / "b_t_base.png", MX + 6.25, 1.55, 6.0, 3.3)
add_stat(s, MX, 5.1, 2.9, 1.6, f"{RUN[HL]:.3f} min", "delay in queue d(n), all riders (rep 0)", num_size=30)
add_stat(s, MX + 3.1, 5.1, 2.9, 1.6, f"{RUN['abandonment_rate']:.1%}",
         f"abandoned ({RUN['n_abandoned']} of {RUN['n_requests']})", num_size=30)
add_stat(s, MX + 6.2, 5.1, 2.9, 1.6, f"{RUN['max_Q']}", "maximum queue length", num_size=30)
add_stat(s, MX + 9.3, 5.1, 2.9, 1.6, f"{RUN['utilization_busy']:.1%}", "driver utilization (busy)",
         num_size=30)

# ================================================================ 9. Output analysis
q = ADJ[HL]
pq = PILOT["pilot_ci"][HL]
atn = PILOT["ci_at_pilot_n_star"]
FN, SN = S["factorial"]["n"], S["sweep"]["n"]
s = new_slide("Output analysis: how many replications?", "Doruk", (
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
add_picture_fit(s, FIG / "ci_pilot.png", MX, 1.55, 6.9, 4.3)
add_stat(s, 7.9, 1.55, 2.35, 1.5, f"{pq['mean']:.3f} ± {pq['half_width']:.3f}", f"pilot d(n), n = {S['n0']} (min)", num_size=22)
add_stat(s, 10.4, 1.55, 2.35, 1.5, f"β = {PILOT['beta_min']} min", "≈ 10% of the pilot mean", num_size=24)
add_stat(s, 7.9, 3.25, 2.35, 1.5, f"n* = {PILOT['n_star_pilot']}", f"pilot's n*; at n = {PILOT['n_at_pilot_n_star']} half-width {atn['half_width']:.3f} > β", num_size=24)
add_stat(s, 10.4, 3.25, 2.35, 1.5, f"n = {PILOT['n_final']}", f"final: {q['mean']:.3f} ± {q['half_width']:.3f} ≤ β", num_size=24)
add_card(s, 7.9, 4.95, 4.85, 0.9)
add_text(s, 8.1, 4.95, 4.45, 0.9, f"Factorial: n = {FN} per point · Sweep: n = {SN} per point",
         size=16, bold=True, color=ACCENT, anchor=MSO_ANCHOR.MIDDLE)
add_card(s, MX, 6.0, SW - 2 * MX, 0.85, fill=ACCENT)
add_text(s, MX + 0.3, 6.0, SW - 2 * MX - 0.6, 0.85,
         [("Why the pilot's n* was too low: ", True),
          ((f"n* grows with the variance, and the pilot's sd ({PILOT_SD:.3f}) underestimated the true one "
            f"({FINAL_SD:.3f} at n = {PILOT['n_final']}); the sequential procedure re-estimates it at every step."),
           False)],
         size=15, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 10. Factorial
d_dr = eff("n_drivers", HL)
d_dm = eff("demand_scale", HL)
a_dr = eff("n_drivers", "abandonment_rate")
a_dm = eff("demand_scale", "abandonment_rate")
i_dd = eff("n_drivers:demand_scale", HL)
p_q = eff("policy", HL)
p_w = eff("policy", "avg_rider_wait")
s = new_slide("Factorial experiment: what matters most", "Doruk", (
    "We ran a two-to-the-three full factorial design: 20 or 30 drivers, random or nearest policy, demand times 0.8 "
    f"or 1.2, with {S['factorial']['n']} replications at each of the eight points, chosen by the sequential procedure. "
    "The chart shows the effect on the delay in the queue d of n; each dot is the change from the low to the high level. "
    "Fleet size and demand are the big levers and they pull in opposite directions. "
    "The policy barely changes the queue delay, but it matters a lot for the rider wait, because the nearest "
    "driver shortens the pickup."))
add_picture_fit(s, FIG / "factorial_effects.png", MX, 1.55, 6.9, 4.9)
add_bullets(s, 7.8, 1.7, 4.95, 4.9, [
    ("Drivers 20 → 30: ", f"d(n) {d_dr:+.2f} min, abandonment {a_dr * 100:+.1f} points"),
    ("Demand ×0.8 → ×1.2: ", f"d(n) {d_dm:+.2f} min, abandonment {a_dm * 100:+.1f} points"),
    ("Interaction: ", f"{i_dd:+.2f} min, extra drivers help most when demand is high"),
    ("Policy: ", f"d(n) only {p_q:+.2f} min, but rider wait {p_w:+.2f} min"),
], size=20, gap=18)
add_text(s, MX, 6.5, 6.9, 0.3, f"2³ design, n = {S['factorial']['n_per_point']} replications per point (sequential, β = {PILOT['beta_min']} min), 95% CI.",
         size=12, color=MUTED)

# ================================================================ 11. Fleet sweep
s = new_slide("How many drivers do we need?", "Doruk", (
    f"We swept the fleet from 15 to 40 drivers at the base demand, {S['sweep']['n']} replications per point. "
    "Our own target, which the course does not give, is at most five percent abandonment and a queue delay under "
    "0.25 minutes, measured as d of n. "
    "With the nearest policy, 30 drivers just meet the target and 25 clearly miss it. "
    "With a random dispatcher, 30 drivers are not enough and 35 are needed. "
    "Beyond 35 drivers we mainly add idle time."))
add_picture_fit(s, FIG / "sweep_drivers.png", MX, 1.55, 6.9, 3.6)
rows = []
for n in (25, 30, 35, 40):
    rows.append((str(n), f"{sweep(n, 'nearest', 'abandonment_rate_mean'):.1%}",
                 f"{sweep(n, 'nearest', 'avg_time_in_queue_all_mean'):.3f}",
                 f"{sweep(n, 'random', 'abandonment_rate_mean'):.1%}",
                 f"{sweep(n, 'random', 'avg_time_in_queue_all_mean'):.3f}"))
add_table(s, 7.8, 1.65, 4.95, [0.8, 1.05, 1.05, 1.05, 1.0], rows,
          ["N", "nearest aband.", "nearest delay", "random aband.", "random delay"], row_h=0.62, size=13)
add_text(s, 7.8, 4.85, 4.95, 0.5, f"d(n) in minutes; demand ×1.0, {S['sweep']['n']} replications.", size=12, color=MUTED)
add_card(s, MX, 5.45, SW - 2 * MX, 1.3)
add_text(s, MX + 0.3, 5.45, SW - 2 * MX - 0.6, 1.3,
         [("Target: ", True), ("≤ 5% abandonment and d(n) < 0.25 min (our assumption). ", False),
          ("Nearest: 30 drivers. Random: 35 drivers.", True)],
         size=20, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 12. Policy comparison
g = lambda col, pol: sweep(30, pol, col)
s = new_slide("Dispatch policy: nearest vs. random", "Doruk", (
    "These bars compare the two policies at the four design points. "
    "The nearest policy is never worse than random. "
    "On the left, the delay in the queue is almost the same, because when every driver is busy, the freed driver takes "
    "the head of the list whatever the policy. "
    "On the right, the rider wait is clearly shorter with nearest dispatch, because the pickup drive is shorter. "
    "The gain is largest when there are several free drivers to choose from."))
add_picture_fit(s, Image.open(FIG / "policy_comparison.png").convert("RGB"), MX, 1.5, SW - 2 * MX, 4.5)
add_text(s, MX, 6.15, SW - 2 * MX, 0.7,
         [("At 30 drivers, base demand: ", True),
          ((f"rider wait {g('avg_rider_wait_mean', 'random'):.2f} → {g('avg_rider_wait_mean', 'nearest'):.2f} min, "
           f"abandonment {g('abandonment_rate_mean', 'random'):.1%} → {g('abandonment_rate_mean', 'nearest'):.1%}, "
           f"d(n) {g('avg_time_in_queue_all_mean', 'random'):.2f} → {g('avg_time_in_queue_all_mean', 'nearest'):.2f} min "
           "(random → nearest)."), False)], size=18)

# ================================================================ 13. Animation
gif = Image.open(FIG / "animation_policy_compare.gif")
gif.seek(30)  # 1.5 min per frame, so minute 45: random has twice the abandonments of nearest
frame = gif.convert("RGB")
s = new_slide("Animation (bonus)", "Yiğit Burak", (
    "We also built a two-dimensional animation of the first sixty simulated minutes of the base case. "
    "It does not run its own simulation; it replays the event log of replication zero, so it shows exactly what the "
    "numbers come from. Green dots are free drivers, orange are driving to a pickup, and blue carry a rider. "
    "Red crosses are riders waiting in the queue. The picture is our second animation: the same riders, with random "
    "dispatch on the left and nearest dispatch on the right. With random dispatch drivers cross the whole city, so "
    "more riders wait and more give up. We will show both live in the notebook, and the GIFs are also saved in the "
    "figures folder as a backup."))
add_picture_fit(s, frame, MX, 1.5, 6.2, 5.3)
add_bullets(s, 7.0, 1.7, 5.7, 3.2, [
    ("Left vs right: ", "random vs nearest, same riders (CRN)"),
    ("Green: ", "free driver"),
    ("Orange: ", "driver on the way to a pickup"),
    ("Blue: ", "driver with a rider on board"),
    ("Red cross: ", "rider waiting in the queue"),
], size=18, gap=10)
add_card(s, 7.0, 4.5, 5.7, 1.6, fill=ACCENT)
add_text(s, 7.3, 4.5, 5.1, 1.6,
         [("Live demo in the notebook", True), ((" (section 9). It replays the event logs of replication 0; "
                                                 "backup: figures/animation_base.gif and "
                                                 "animation_policy_compare.gif"), False)],
         size=18, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================ 14. Conclusions
s = new_slide("Conclusions", "Alparslan", (
    "To sum up. The model is verified and agrees with Little's law and with an exact queueing result. "
    "The base case is busy but stable. Fleet size and demand matter most: twenty drivers cannot serve this demand, "
    "and thirty are enough for the base demand but not for twenty percent more. "
    "Send the nearest free driver. It is never worse and gives riders a shorter wait. "
    "Limits: a simple unit-square city, constant demand, and assumed distributions. "
    "Thank you, we are happy to take questions."))
add_bullets(s, MX, 1.6, SW - 2 * MX, 5.2, [
    ("Model is checked: ", f"all V1 to V8 pass; Little's law {v7['rel_error_L']:.2%} off, Erlang-C {v8['rel_error']:.1%} off"),
    ("Base case is busy but stable: ",
     (f"utilization {ADJ['utilization_busy']['mean']:.0%}, rider wait {ADJ['avg_rider_wait']['mean']:.1f} min, "
     f"d(n) {q['mean']:.2f} ± {q['half_width']:.3f} min (n = {PILOT['n_final']}), {ADJ['abandonment_rate']['mean']:.1%} abandon")),
    ("How many drivers? ", "30 with nearest dispatch, 35 with random; 30 are not enough at demand ×1.2"),
    ("Which policy? ", f"nearest: never worse, rider wait {abs(p_w):.2f} min shorter on average"),
    ("Limits: ", "unit-square city, constant demand, assumed (not fitted) distributions"),
], size=24, gap=24)

# ================================================================ 15. Thank you
s = new_slide(None, "Alparslan, Doruk, Yiğit Burak", (
    "Thank you for listening. All three of us are happy to answer questions. "
    "The full notebook, with the SimPy code, all results and the animation, is in the repository."), dark=True)
add_text(s, MX, 2.3, SW - 2 * MX, 1.3, "Thank you", size=60, bold=True, color=WHITE, anchor=MSO_ANCHOR.BOTTOM)
add_text(s, MX, 3.8, SW - 2 * MX, 0.8, "Questions?", size=36, color=TINT)
add_text(s, MX, 5.4, SW - 2 * MX, 0.5, "Alparslan · Doruk · Yiğit Burak", size=22, color=WHITE)
add_text(s, MX, 5.95, SW - 2 * MX, 0.5, "Notebook: SENG331_RideSharing.ipynb", size=18, color=TINT)

OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
print(f"saved {OUT} ({len(prs.slides)} slides)")
