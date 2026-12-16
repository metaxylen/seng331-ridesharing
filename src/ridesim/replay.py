"""Interactive HTML replay of one replication under two dispatch policies, plus a results panel.

:func:`replay_html` turns the event logs of the SAME replication run with "random" and with
"nearest" dispatch (common random numbers, so both runs see the same riders) into one
self-contained HTML page: two night-map city panels side by side on one clock, with play/pause,
three speeds and a scrubber over the whole shift. Everything (data, CSS, JavaScript) is inline,
so the page works offline. :func:`dashboard_html` is a small "results at a glance" block that
compares the two policies from the fleet-sweep summary in ``results/``.

Python precomputes compact arrays and the browser only interpolates:

* driver ``[x0, y0, moves]``; ``moves`` is a flat list, 5 numbers per movement:
  ``t0, t1, x1, y1, kind`` (kind 1 = driving to a pickup, 2 = rider on board). A movement starts
  where the previous one ended (the driver waits there, free, in between; decision D-5).
* rider ``[t_request, x, y, patience, t_assign, t_abandon, t_pickup, t_dropoff, driver]``
  (``None`` = did not happen before the end of the shift, driver -1 = never assigned).
* ``queue``: riders in the waiting list at every whole minute (the strip above the scrubber).

All times are in minutes, the city is the unit square.
"""

from __future__ import annotations

import html
import json
import math

from ridesim.animation import build_timeline, request_events

POLICY_TEXT = {"random": ("Random", "any free driver"), "nearest": ("Nearest", "the closest free driver")}
# The service target of section 8.4 (our own assumption; same values as tools/run_experiments.py).
SERVICE_TARGET = {"abandonment_rate": 0.05, "avg_time_in_queue_all": 0.25}
AMBER, GREY_BAR = "#ffb000", "#6b7580"


def _num(value, digits: int):
    """Round for the JSON payload; ``None`` and infinity become ``None`` (JSON null)."""
    if value is None or math.isinf(value):
        return None
    return round(float(value), digits)


def _movement_end(k, seg, requests, horizon):
    """End time and point of a movement the shift cut off (``t1`` is infinite in the timeline).

    The request record knows where the driver was going and how long it takes, so the replay
    keeps it moving until the horizon. Without records the driver holds its position.
    """
    for rec in requests:
        if rec.driver_id != k:
            continue
        if seg.state == "pickup" and rec.t_assign == seg.t0 and rec.pickup_min is not None:
            return rec.t_assign + rec.pickup_min, rec.origin
        if seg.state == "trip" and rec.t_pickup == seg.t0 and rec.trip_min is not None:
            return rec.t_pickup + rec.trip_min, rec.destination
    return max(horizon, seg.t0), seg.p0


def _policy_data(name: str, result, horizon: float) -> dict:
    timeline = build_timeline(result.events)
    requests = list(getattr(result, "requests", []) or [])
    patience = {rec.id: rec.patience_min for rec in requests}
    driver_of = {e["request_id"]: e["driver_id"] for e in result.events if e["kind"] == "assign"}

    drivers = []
    for k in sorted(timeline.init_positions):
        x0, y0 = timeline.init_positions[k]
        moves = []
        for seg in timeline.segments[k]:
            t1, p1 = seg.t1, seg.p1
            if math.isinf(t1):
                t1, p1 = _movement_end(k, seg, requests, horizon)
            moves += [_num(seg.t0, 3), _num(t1, 3), _num(p1[0], 4), _num(p1[1], 4),
                      1 if seg.state == "pickup" else 2]
        drivers.append([_num(x0, 4), _num(y0, 4), moves])

    riders = []
    for rid in sorted(timeline.riders, key=lambda i: (timeline.riders[i]["t_request"], i)):
        r = timeline.riders[rid]
        riders.append([_num(r["t_request"], 3), _num(r["origin"][0], 4), _num(r["origin"][1], 4),
                       _num(patience.get(rid), 3), _num(r["t_assign"], 3), _num(r["t_abandon"], 3),
                       _num(r["t_pickup"], 3), _num(r["t_dropoff"], 3), driver_of.get(rid, -1)])

    queue = []
    for minute in range(int(horizon) + 1):
        queue.append(sum(1 for r in riders if r[0] <= minute < _leave(r)))
    label, rule = POLICY_TEXT.get(name, (name.title(), ""))
    return {"name": name, "label": label, "rule": rule, "drivers": drivers, "riders": riders,
            "queue": queue}


def _leave(rider) -> float:
    """When a rider leaves the waiting list: assigned, abandoned, or never (infinity)."""
    for t in (rider[4], rider[5]):
        if t is not None:
            return t
    return math.inf


def replay_data(results: dict) -> dict:
    """The JSON payload of :func:`replay_html` (a plain dict, also used by the tests).

    ``results`` maps a policy name to a replication result with ``events`` (from a run with
    ``record_events=True``), ``cfg`` and, optionally, ``requests``. The riders must be the same
    in every run (same seed and replication), otherwise a ``ValueError`` is raised.
    """
    items = list(results.items())
    if not items:
        raise ValueError("no event logs given")
    reference = request_events(items[0][1].events)
    for name, res in items[1:]:
        if request_events(res.events) != reference:
            raise ValueError(f"the {name!r} log has different riders; use the same seed and replication")
    first = items[0][1]
    horizon = float(first.cfg.horizon_min)
    return {"horizon": horizon, "seed": first.cfg.seed, "replication": getattr(first, "replication", 0),
            "n_drivers": first.cfg.n_drivers,
            "policies": [_policy_data(name, res, horizon) for name, res in items]}


def replay_html(results: dict, dashboard: str = "", title: str = "Same riders, two dispatch policies") -> str:
    """One self-contained HTML page that replays ``results`` side by side (see the module docstring).

    ``results`` is ``{"random": result, "nearest": result}`` (left panel first). ``dashboard`` is
    optional HTML placed under the replay, e.g. :func:`dashboard_html`.
    """
    data = replay_data(results)
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    page = _PAGE.replace("__TITLE__", html.escape(title))
    page = page.replace("__SUBTITLE__", html.escape(
        f"Replication {data['replication']}, seed {data['seed']}, {data['n_drivers']} drivers, "
        f"{data['horizon']:.0f}-minute shift. Every rider arrives at the same time and place in both "
        "panels (common random numbers); only the dispatch policy differs."))
    page = page.replace("__DASHBOARD__", dashboard).replace("__SCRIPT__", _SCRIPT)
    return page.replace("__DATA__", payload)


def iframe(page: str, height: int = 900) -> str:
    """``page`` inside an ``<iframe srcdoc>``: the replay keeps its own CSS and script inside a notebook."""
    return (f'<div><iframe srcdoc="{html.escape(page, quote=True)}" title="Interactive replay" '
            f'style="width: 100%; height: {height}px; border: 0; border-radius: 10px; background: #0a0c0f;">'
            "</iframe></div>")


def dashboard_html(sweep_summary, n_drivers: int = 30, target: dict | None = None) -> str:
    """"Results at a glance": random versus nearest dispatch at ``n_drivers`` (base demand).

    Every number comes from ``sweep_summary`` (``results/exp_sweep_summary.csv``, columns
    ``<response>_mean`` / ``<response>_hw``): mean ± 95% half-width per policy, the relative change
    of nearest against random, and the smallest swept fleet that meets ``target`` (default
    :data:`SERVICE_TARGET`). Inline styles only, so the block looks the same in the notebook, in
    the HTML export and in the standalone replay.
    """
    target = SERVICE_TARGET if target is None else target
    rows = {p: sweep_summary[(sweep_summary["n_drivers"] == n_drivers) & (sweep_summary["policy"] == p)]
            for p in ("random", "nearest")}
    if any(len(r) != 1 for r in rows.values()):
        raise ValueError(f"the sweep summary needs one row per policy at {n_drivers} drivers")
    n = int(rows["nearest"]["n"].iloc[0])
    metrics = [("avg_time_in_queue_all", "Delay in queue d(n)", "min", 1.0, 3),
               ("avg_rider_wait", "Rider wait (to pickup)", "min", 1.0, 2),
               ("abandonment_rate", "Abandonment", "%", 100.0, 1),
               ("utilization_busy", "Drivers busy (pickup + trip)", "%", 100.0, 1),
               ("utilization_trip", "Drivers with a rider on board", "%", 100.0, 1)]

    def cell(value, hw, unit, digits):
        return (f'<span style="font-size:17px;color:#eceae4;font-variant-numeric:tabular-nums">{value:.{digits}f}</span>'
                f'<span style="display:block;color:#8a939c;font-size:12px">± {hw:.{digits}f} {unit}</span>')

    def bar(value, top, color):
        width = 0.0 if top <= 0 else 100.0 * value / top
        return (f'<div style="height:5px;background:#1b2128;border-radius:3px;margin-top:5px">'
                f'<div style="height:5px;width:{width:.1f}%;background:{color};border-radius:3px"></div></div>')

    lines = []
    for col, label, unit, scale, digits in metrics:
        r = float(rows["random"][f"{col}_mean"].iloc[0])
        q = float(rows["nearest"][f"{col}_mean"].iloc[0])
        r_hw = float(rows["random"][f"{col}_hw"].iloc[0])
        q_hw = float(rows["nearest"][f"{col}_hw"].iloc[0])
        change = 100.0 * (q - r) / r if r else 0.0
        top = max(r, q)
        lines.append(
            '<div style="display:grid;grid-template-columns:minmax(90px,1.25fr) minmax(0,1fr) minmax(0,1fr) 46px;gap:10px;'
            'align-items:end;padding:10px 0;border-top:1px solid #1b2128">'
            f'<div style="color:#b9bfc6;font-size:13px">{label}</div>'
            f'<div>{cell(r * scale, r_hw * scale, unit, digits)}{bar(r, top, GREY_BAR)}</div>'
            f'<div>{cell(q * scale, q_hw * scale, unit, digits)}{bar(q, top, AMBER)}</div>'
            f'<div style="text-align:right;color:{AMBER if change < 0 else "#b9bfc6"};font-size:15px;'
            f'font-variant-numeric:tabular-nums">{change:+.0f}%</div></div>')

    def needed(policy):
        part = sweep_summary[sweep_summary["policy"] == policy].sort_values("n_drivers")
        ok = part[(part["abandonment_rate_mean"] <= target["abandonment_rate"])
                  & (part["avg_time_in_queue_all_mean"] <= target["avg_time_in_queue_all"])]
        return f"{int(ok['n_drivers'].iloc[0])} drivers" if len(ok) else "more than swept"

    fleets = sorted(int(v) for v in sweep_summary["n_drivers"].unique())
    lines.append(
        '<div style="display:grid;grid-template-columns:minmax(90px,1.25fr) minmax(0,1fr) minmax(0,1fr) 46px;gap:10px;'
        'align-items:center;padding:12px 0 2px;border-top:1px solid #1b2128">'
        '<div style="color:#b9bfc6;font-size:13px">Smallest fleet that meets the target</div>'
        f'<div style="font-size:17px;color:#eceae4">{needed("random")}</div>'
        f'<div style="font-size:17px;color:{AMBER}">{needed("nearest")}</div><div></div></div>')
    head = ('<div style="display:grid;grid-template-columns:minmax(90px,1.25fr) minmax(0,1fr) minmax(0,1fr) 46px;gap:10px;'
            'color:#8a939c;font-size:11px;letter-spacing:.08em;text-transform:uppercase;padding-bottom:6px">'
            '<div></div><div>Random</div><div style="color:#ffb000">Nearest</div>'
            '<div style="text-align:right">Change</div></div>')
    note = (f"Base demand, mean patience 5 min, {n_drivers} drivers; mean ± 95% half-width over n = {n} "
            "replications per policy (common random numbers). Target (section 8.4): at most "
            f"{target['abandonment_rate']:.0%} abandonment and d(n) at most "
            f"{target['avg_time_in_queue_all']:.2f} min; fleets swept: {', '.join(map(str, fleets))}.")
    return ('<div style="background:#0a0c0f;color:#eceae4;border-radius:10px;padding:18px 14px;'
            'font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:1060px;margin:6px 0">'
            '<div style="font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#ffb000">'
            'Results at a glance</div>'
            '<div style="font-size:19px;margin:4px 0 14px">Nearest against random dispatch, '
            f'{n_drivers} drivers</div>{head}{"".join(lines)}'
            f'<div style="color:#6f7882;font-size:12px;margin-top:12px;line-height:1.5">{html.escape(note)}</div>'
            '</div>')


_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { --bg: #0a0c0f; --ink: #eceae4; --dim: #8a939c; --line: #1b2128; --amber: #ffb000; }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  #app { max-width: 1100px; margin: 0 auto; padding: 18px 16px 22px; }
  .kicker { font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: var(--amber); }
  h1 { font-size: 22px; font-weight: 600; margin: 4px 0 4px; }
  .sub { color: var(--dim); font-size: 13px; margin: 0 0 14px; line-height: 1.45; }
  .panels { display: flex; gap: 16px; justify-content: center; flex-wrap: wrap; }
  .panel { flex: 0 0 auto; }
  .ph { display: flex; align-items: baseline; gap: 10px; margin-bottom: 6px; }
  .ph b { font-size: 13px; letter-spacing: .14em; text-transform: uppercase; }
  .ph span { color: var(--dim); font-size: 12px; }
  canvas.city { display: block; border-radius: 8px; }
  .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2px 8px; margin-top: 8px; }
  .stat { border-top: 1px solid var(--line); padding-top: 5px; }
  .stat i { display: block; font-style: normal; color: var(--dim); font-size: 10px;
            letter-spacing: .06em; text-transform: uppercase; }
  .stat em { font-style: normal; font-size: 18px; font-variant-numeric: tabular-nums; }
  .stat small { display: block; min-height: 15px; font-size: 11px; color: var(--dim);
                font-variant-numeric: tabular-nums; }
  .bar { display: flex; align-items: center; gap: 12px; margin: 16px 0 6px; flex-wrap: wrap; }
  button { background: #151a20; color: var(--ink); border: 1px solid #262e37; border-radius: 6px;
           padding: 6px 12px; font: inherit; font-size: 13px; cursor: pointer; }
  button.on { border-color: var(--amber); color: var(--amber); }
  #play { min-width: 82px; }
  #clock { font-variant-numeric: tabular-nums; font-size: 15px; min-width: 150px; }
  .track { flex: 1 1 300px; min-width: 240px; }
  #strip { display: block; width: 100%; height: 46px; cursor: pointer; }
  #scrub { width: 100%; margin: 4px 0 0; accent-color: var(--amber); }
  .legend { display: flex; gap: 18px; flex-wrap: wrap; color: var(--dim); font-size: 12px; margin: 6px 0 16px; }
  .legend span::before { content: ""; display: inline-block; width: 9px; height: 9px; border-radius: 50%;
                         margin-right: 6px; vertical-align: -1px; background: var(--c); }
  .legend .ring::before { background: none; border: 2px solid var(--c); width: 7px; height: 7px; }
  .hint { color: #5d6670; font-size: 11px; }
</style>
</head>
<body>
<div id="app">
  <div class="kicker">SENG 331 ride-sharing simulation &middot; interactive replay</div>
  <h1>__TITLE__</h1>
  <p class="sub">__SUBTITLE__</p>
  <div class="panels" id="panels"></div>
  <div class="bar">
    <button id="play" type="button">&#9654; Play</button>
    <span id="speeds"></span>
    <span id="clock"></span>
    <div class="track"><canvas id="strip"></canvas><input id="scrub" type="range" min="0" step="0.1" value="0"
      aria-label="Simulation time in minutes"></div>
  </div>
  <div class="legend">
    <span style="--c:#5b6570">driver free</span>
    <span style="--c:#ffb000">driving to a pickup (line = to its rider)</span>
    <span style="--c:#f3efe6">rider on board</span>
    <span class="ring" style="--c:#ff5a4e">waiting rider, ring = patience left</span>
    <span class="ring" style="--c:#ff5a4e;opacity:.45">abandoned</span>
    <span class="hint">space = play/pause, arrows = &plusmn;5 min, 1/2/3 = speed; strip = riders waiting</span>
  </div>
  __DASHBOARD__
</div>
<script type="application/json" id="replay-data">__DATA__</script>
<script>
__SCRIPT__
</script>
</body>
</html>
"""

_SCRIPT = r"""
"use strict";
const DATA = JSON.parse(document.getElementById("replay-data").textContent);
const H = DATA.horizon;
const C = { bg: "#0a0c0f", minor: "#12161b", major: "#1a2028", free: "#5b6570", pickup: "#ffb000",
            trip: "#f3efe6", rider: "#ff5a4e", random: "#9aa3ad", nearest: "#ffb000" };
const SPEEDS = [1, 4, 16];                  // simulated minutes per real second
// Rider row fields (see ridesim/replay.py).
const T_REQ = 0, X = 1, Y = 2, PAT = 3, T_ASG = 4, T_ABN = 5, T_PCK = 6, T_DRP = 7, DRV = 8;

let t = 0, playing = false, speed = 4, lastNow = null, dirty = true, size = 500;

// Index of the last movement that started at or before t (-1 if none); moves has 5 numbers each.
function lastStart(moves, time) {
  let lo = 0, hi = moves.length / 5 - 1, found = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (moves[mid * 5] <= time) { found = mid; lo = mid + 1; } else { hi = mid - 1; }
  }
  return found;
}

// Position and state of one driver at time: [x, y, kind], kind 0 free, 1 to pickup, 2 on board.
function driverAt(driver, time) {
  const m = driver[2], i = lastStart(m, time);
  if (i < 0) return [driver[0], driver[1], 0];
  const b = i * 5, t0 = m[b], t1 = m[b + 1], x1 = m[b + 2], y1 = m[b + 3];
  const x0 = i > 0 ? m[b - 3] : driver[0], y0 = i > 0 ? m[b - 2] : driver[1];
  if (time >= t1) return [x1, y1, 0];
  const f = t1 > t0 ? (time - t0) / (t1 - t0) : 1;
  return [x0 + f * (x1 - x0), y0 + f * (y1 - y0), m[b + 4]];
}

// Everything one panel shows at time: positions, riders to draw and the counters.
function snapshot(policy, time, fadeMin) {
  const drivers = policy.drivers.map(d => driverAt(d, time));
  const waiting = [], enroute = [], fading = [];
  let served = 0, abandoned = 0, waitSum = 0, finished = 0, pickupSum = 0, pickedUp = 0;
  for (const r of policy.riders) {
    if (r[T_REQ] > time) break;             // riders are sorted by request time
    const leave = r[T_ASG] !== null ? r[T_ASG] : (r[T_ABN] !== null ? r[T_ABN] : Infinity);
    if (time < leave) waiting.push(r);
    if (r[T_ASG] !== null && r[T_ASG] <= time && (r[T_PCK] === null || time < r[T_PCK])) enroute.push(r);
    if (r[T_PCK] !== null && r[T_PCK] <= time) { pickedUp++; pickupSum += r[T_PCK] - r[T_ASG]; }
    if (r[T_DRP] !== null && r[T_DRP] <= time) { served++; finished++; waitSum += r[T_PCK] - r[T_REQ]; }
    if (r[T_ABN] !== null && r[T_ABN] <= time) {
      abandoned++; finished++; waitSum += r[T_ABN] - r[T_REQ];
      if (time - r[T_ABN] < fadeMin) fading.push(r);
    }
  }
  const busy = drivers.filter(d => d[2] !== 0).length;
  return { drivers, waiting, enroute, fading, busy, served, abandoned,
           meanWait: finished > 0 ? waitSum / finished : NaN, meanPickup: pickedUp > 0 ? pickupSum / pickedUp : NaN };
}

// ---- drawing --------------------------------------------------------------------------------
const PAD = 10;
function px(x) { return PAD + x * (size - 2 * PAD); }
function py(y) { return size - PAD - y * (size - 2 * PAD); }   // y grows upwards in the model

function drawMap(ctx) {
  ctx.fillStyle = C.bg;
  ctx.fillRect(0, 0, size, size);
  for (let k = 0; k <= 20; k++) {
    const v = k / 20, major = k % 5 === 0;
    ctx.strokeStyle = major ? C.major : C.minor;
    ctx.lineWidth = major ? 2 : 1;
    ctx.beginPath();
    ctx.moveTo(px(v), py(0)); ctx.lineTo(px(v), py(1));
    ctx.moveTo(px(0), py(v)); ctx.lineTo(px(1), py(v));
    ctx.stroke();
  }
}

function ring(ctx, x, y, radius, fraction, color, width) {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.beginPath();
  ctx.arc(x, y, radius, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * fraction);
  ctx.stroke();
}

function drawPanel(panel, snap, time, fadeMin) {
  const ctx = panel.ctx, s = size / 500;    // sizes below are for a 500 px panel
  ctx.drawImage(panel.map, 0, 0, size, size);
  ctx.lineWidth = 1.2 * s;
  ctx.strokeStyle = "rgba(255, 176, 0, 0.55)";
  for (const r of snap.enroute) {            // dispatched driver -> its rider
    const d = snap.drivers[r[DRV]];
    if (!d) continue;
    ctx.beginPath(); ctx.moveTo(px(d[0]), py(d[1])); ctx.lineTo(px(r[X]), py(r[Y])); ctx.stroke();
    ring(ctx, px(r[X]), py(r[Y]), 4 * s, 1, C.pickup, 1.5 * s);
  }
  for (const r of snap.waiting) {            // waiting rider: the ring drains with the patience
    const left = r[PAT] === null ? 1 : Math.max(0, 1 - (time - r[T_REQ]) / r[PAT]);
    ring(ctx, px(r[X]), py(r[Y]), 8 * s, 1, "rgba(255, 90, 78, 0.18)", 2.5 * s);
    ring(ctx, px(r[X]), py(r[Y]), 8 * s, left, C.rider, 2.5 * s);
    ctx.fillStyle = C.rider;
    ctx.beginPath(); ctx.arc(px(r[X]), py(r[Y]), 2.5 * s, 0, 2 * Math.PI); ctx.fill();
  }
  for (const r of snap.fading) {             // abandoned: a ring that grows and fades out
    const age = (time - r[T_ABN]) / fadeMin;
    ring(ctx, px(r[X]), py(r[Y]), (8 + 14 * age) * s, 1, `rgba(255, 90, 78, ${0.9 * (1 - age)})`, 2 * s);
  }
  const colors = [C.free, C.pickup, C.trip];
  for (const d of snap.drivers) {
    ctx.fillStyle = colors[d[2]];
    ctx.beginPath(); ctx.arc(px(d[0]), py(d[1]), (d[2] === 0 ? 3.5 : 4.5) * s, 0, 2 * Math.PI); ctx.fill();
  }
}

function drawStrip(canvas, time) {
  const ratio = window.devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.round(w * ratio)) { canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio); }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const top = Math.max(1, ...DATA.policies.flatMap(p => p.queue));
  for (const p of DATA.policies) {
    ctx.strokeStyle = C[p.name] || C.random;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    p.queue.forEach((q, m) => {
      const x = (m / H) * w, y = h - 3 - (q / top) * (h - 8);
      if (m === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  ctx.font = "11px system-ui, sans-serif";
  let x = 4;
  for (const p of DATA.policies) {            // tiny key in the top-left corner
    ctx.fillStyle = C[p.name] || C.random;
    ctx.fillText(p.label.toLowerCase(), x, 11);
    x += ctx.measureText(p.label).width + 12;
  }
  ctx.fillStyle = "#eceae4";
  ctx.fillRect((time / H) * w - 1, 0, 2, h);
}

// ---- page -----------------------------------------------------------------------------------
const panels = DATA.policies.map(policy => {
  const box = document.createElement("div");
  box.className = "panel";
  box.innerHTML = `<div class="ph"><b style="color:${C[policy.name] || C.random}">${policy.label}</b>` +
    `<span>dispatch to ${policy.rule}</span></div><canvas class="city"></canvas><div class="stats">` +
    ["Waiting now", "Busy drivers", "Served", "Abandoned", "Mean rider wait", "Mean pickup drive"].map(n => `<div class="stat"><i>${n}</i><em>-</em><small></small></div>`).join("") +
    "</div>";
  document.getElementById("panels").appendChild(box);
  const canvas = box.querySelector("canvas");
  return { policy, canvas, ctx: canvas.getContext("2d"), map: document.createElement("canvas"),
           cells: [...box.querySelectorAll(".stat em")], deltas: [...box.querySelectorAll(".stat small")] };
});

function layout() {
  const ratio = window.devicePixelRatio || 1;
  const width = document.getElementById("panels").clientWidth;
  size = Math.max(240, Math.floor(Math.min(500, width >= 620 ? (width - 16) / 2 : width)));
  for (const p of panels) {
    p.canvas.width = p.map.width = Math.round(size * ratio);
    p.canvas.height = p.map.height = Math.round(size * ratio);
    p.canvas.setAttribute("style", `width: ${size}px; height: ${size}px`);
    p.ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const mctx = p.map.getContext("2d");
    mctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    drawMap(mctx);
    p.canvas.parentElement.setAttribute("style", `width: ${size}px`);
  }
  dirty = true;
}

const playButton = document.getElementById("play"), scrub = document.getElementById("scrub");
const clock = document.getElementById("clock"), strip = document.getElementById("strip");
scrub.max = H;

// Counters as numbers, and which way is better (-1 lower, +1 higher, 0 neither) for the difference line.
function counters(snap) {
  return [snap.waiting.length, snap.busy, snap.served, snap.abandoned, snap.meanWait, snap.meanPickup];
}
const BETTER = [-1, 0, 1, -1, -1, -1];

// The line under each counter of the second panel: its difference to the first panel.
function showDelta(cell, diff, i, other) {
  const isMinutes = i >= 4;
  if (Number.isNaN(diff) || Math.abs(diff) < (isMinutes ? 0.005 : 0.5)) { cell.textContent = ""; return; }
  const text = isMinutes ? Math.abs(diff).toFixed(2) + " min" : String(Math.abs(diff));
  cell.textContent = `${diff < 0 ? "\u2212" : "+"}${text} vs ${other}`;
  const sign = Math.sign(diff) * BETTER[i];
  cell.setAttribute("style", `color: ${sign > 0 ? C.pickup : sign < 0 ? C.rider : "var(--dim)"}`);
}

function render() {
  const fadeMin = Math.max(2, 0.6 * speed);
  let first = null;
  for (const p of panels) {
    const snap = snapshot(p.policy, t, fadeMin);
    drawPanel(p, snap, t, fadeMin);
    const values = counters(snap);
    const shown = [values[0], `${values[1]}/${p.policy.drivers.length}`, values[2], values[3],
                   minutes(values[4]), minutes(values[5])];
    shown.forEach((v, i) => { p.cells[i].textContent = v; });
    if (first === null) first = values;
    else values.forEach((v, i) => showDelta(p.deltas[i], v - first[i], i, panels[0].policy.label.toLowerCase()));
  }
  drawStrip(strip, t);
  const hh = Math.floor(t / 60), mm = Math.floor(t % 60);
  clock.textContent = `minute ${t.toFixed(1)} / ${H}  (${hh}h ${String(mm).padStart(2, "0")}m)`;
  scrub.value = t;
}

function minutes(v) { return Number.isNaN(v) ? "-" : v.toFixed(2) + " min"; }

function setPlaying(on) {
  if (on && t >= H) t = 0;
  playing = on;
  lastNow = null;
  playButton.innerHTML = playing ? "&#10074;&#10074; Pause" : "&#9654; Play";
  dirty = true;
}

function setSpeed(v) {
  speed = v;
  document.querySelectorAll("#speeds button").forEach(b => b.classList.toggle("on", Number(b.dataset.v) === v));
  dirty = true;
}

function seek(time) { t = Math.min(H, Math.max(0, time)); dirty = true; }

SPEEDS.forEach(v => {
  const b = document.createElement("button");
  b.type = "button"; b.dataset.v = v; b.textContent = v + "x";
  b.title = `${v} simulated minute${v > 1 ? "s" : ""} per second`;
  b.addEventListener("click", () => { setSpeed(v); b.blur(); });
  document.getElementById("speeds").appendChild(b);
});
playButton.addEventListener("click", () => { setPlaying(!playing); playButton.blur(); });
scrub.addEventListener("input", () => seek(Number(scrub.value)));
strip.addEventListener("click", e => seek((e.offsetX / strip.clientWidth) * H));
document.addEventListener("keydown", e => {
  if (e.target === scrub && e.key.startsWith("Arrow")) return;   // the slider moves itself
  if (e.code === "Space") { e.preventDefault(); setPlaying(!playing); }
  else if (e.key === "ArrowRight") seek(t + 5);
  else if (e.key === "ArrowLeft") seek(t - 5);
  else if (e.key >= "1" && e.key <= "3") setSpeed(SPEEDS[Number(e.key) - 1]);
});
window.addEventListener("resize", layout);

function frame(now) {
  if (playing) {
    if (lastNow !== null) t = Math.min(H, t + ((now - lastNow) / 1000) * speed);
    lastNow = now;
    if (t >= H) setPlaying(false);
    dirty = true;
  }
  if (dirty) { render(); dirty = false; }
  requestAnimationFrame(frame);
}

setSpeed(4);
layout();
requestAnimationFrame(frame);
"""
