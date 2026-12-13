"""2D animation of a simulation run, replayed from the model's event log.

The log format is the one in PLAN.md section 6: a ``{"kind": "init", "drivers": [(id, x, y), ...]}``
event at t = 0, then ``request`` / ``assign`` / ``pickup`` / ``dropoff`` / ``abandon`` events with
``t``, ``request_id``, ``driver_id``, ``x``, ``y`` (rider origin, or destination for ``dropoff``).
All times are in minutes. The city is the unit square.

Two layers:

* :func:`build_timeline` turns the log into a :class:`Timeline` (pure Python, no matplotlib).
  ``Timeline.at(t)`` returns driver positions and states, waiting riders and the counters.
* :func:`animate` draws those snapshots with ``FuncAnimation`` and optionally saves a GIF;
  :func:`animate_compare` draws two logs side by side (random vs nearest dispatch).
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.colors import to_rgb, to_rgba
from matplotlib.lines import Line2D

# Not "Image": the notebook inlines this module next to IPython's Image.
from PIL import Image as PILImage

from ridesim.plots import BLUE, GREEN, GREY, ORANGE, RED

STATE_COLORS = {"free": GREEN, "pickup": ORANGE, "trip": BLUE}
FADE_FRAMES = 6  # an abandoned rider fades out over this many frames
INF = float("inf")


def _gif_palette() -> PILImage.Image:
    """A fixed 27-colour palette: the backgrounds, plus black and every marker colour mixed
    with 0, 25, 50 and 75 percent white (anti-aliased edges and the fading crosses)."""
    colors = [(1.0, 1.0, 1.0), to_rgb("#FAFAFA"), to_rgb("#E3E3E3")]
    for ink in ((0.0, 0.0, 0.0), *(to_rgb(c) for c in (BLUE, GREEN, ORANGE, RED, GREY))):
        colors += [tuple(c * (1 - w) + w for c in ink) for w in (0.0, 0.25, 0.5, 0.75)]
    flat = [round(v * 255) for rgb in colors for v in rgb]
    palette = PILImage.new("P", (1, 1))
    palette.putpalette(flat + [0] * (768 - len(flat)))
    return palette


class _SmallGifWriter(PillowWriter):
    """PillowWriter that maps every frame to :func:`_gif_palette` without dithering.

    The default writer gives each frame its own 256-colour palette; with only a few flat colours
    on screen, a fixed small palette keeps the colours exact and makes the GIF about 2.5x smaller,
    which keeps the executed notebook under its size limit.
    """

    def finish(self):
        palette = _gif_palette()
        frames = [f.convert("RGB").quantize(palette=palette, dither=PILImage.Dither.NONE) for f in self._frames]
        frames[0].save(self.outfile, save_all=True, append_images=frames[1:],
                       duration=int(1000 / self.fps), loop=0)


@dataclass
class _Segment:
    """One stretch of driver movement: linear from p0 at t0 to p1 at t1."""

    t0: float
    t1: float
    p0: tuple[float, float]
    p1: tuple[float, float]
    state: str  # "pickup" (driving to the rider) or "trip" (rider on board)


class Timeline:
    """Replayable state of a run: ``at(t)`` gives everything needed to draw time ``t``."""

    def __init__(self, init_positions, segments, riders, t_end, fade_min):
        self.init_positions = init_positions  # {driver_id: (x, y)}
        self.segments = segments  # {driver_id: [_Segment, ...]} sorted by t0
        self._starts = {k: [s.t0 for s in segs] for k, segs in segments.items()}
        self.riders = riders  # {request_id: dict}
        self.t_end = t_end
        self.fade_min = fade_min
        self._served_times = sorted(r["t_dropoff"] for r in riders.values() if r["t_dropoff"] is not None)
        self._abandon_times = sorted(r["t_abandon"] for r in riders.values() if r["t_abandon"] is not None)

    def _driver_at(self, k, t):
        segs = self.segments[k]
        i = bisect_right(self._starts[k], t) - 1
        if i < 0:
            return self.init_positions[k], "free"
        s = segs[i]
        if t < s.t1:
            frac = 0.0 if math.isinf(s.t1) else (t - s.t0) / (s.t1 - s.t0)
            pos = (s.p0[0] + frac * (s.p1[0] - s.p0[0]), s.p0[1] + frac * (s.p1[1] - s.p0[1]))
            return pos, s.state
        return s.p1, "free"

    def at(self, t: float) -> dict:
        """Snapshot at time ``t``.

        Keys: ``t``; ``drivers`` = [(id, x, y, state)] with state "free" / "pickup" / "trip";
        ``waiting`` = [(x, y)] riders in the waiting list; ``awaiting_pickup`` = [(x, y)] riders
        assigned to a driver that has not reached them yet; ``fading`` = [(x, y, alpha)] riders
        that just abandoned; ``counts`` = {"waiting", "busy", "served", "abandoned"}.
        """
        drivers = []
        for k in sorted(self.init_positions):
            (x, y), state = self._driver_at(k, t)
            drivers.append((k, x, y, state))

        waiting, awaiting, fading = [], [], []
        for r in self.riders.values():
            leave = r["t_assign"] if r["t_assign"] is not None else r["t_abandon"]
            if leave is None:
                leave = INF
            if r["t_request"] <= t < leave:
                waiting.append(r["origin"])
            if r["t_assign"] is not None and r["t_assign"] <= t < (r["t_pickup"] if r["t_pickup"] is not None else INF):
                awaiting.append(r["origin"])
            if r["t_abandon"] is not None and r["t_abandon"] <= t < r["t_abandon"] + self.fade_min:
                alpha = 1.0 - (t - r["t_abandon"]) / self.fade_min
                fading.append((r["origin"][0], r["origin"][1], alpha))

        counts = {
            "waiting": len(waiting),
            "busy": sum(1 for d in drivers if d[3] != "free"),
            "served": bisect_right(self._served_times, t),
            "abandoned": bisect_right(self._abandon_times, t),
        }
        return {
            "t": t,
            "drivers": drivers,
            "waiting": waiting,
            "awaiting_pickup": awaiting,
            "fading": fading,
            "counts": counts,
        }


def build_timeline(events: list[dict], fade_min: float = 3.0) -> Timeline:
    """Build a :class:`Timeline` from an event log (needs the ``init`` event).

    A driver drives linearly from where it is to the rider between ``assign`` and ``pickup``,
    then linearly to the destination between ``pickup`` and ``dropoff``, and then waits at the
    destination (decision D-5). If the log ends mid-way (the 480-minute horizon cuts it), the
    driver simply stays where it was.
    """
    ordered = sorted(events, key=lambda e: e["t"])  # stable: keeps the log order for ties
    init = next((e for e in ordered if e["kind"] == "init"), None)
    if init is None:
        raise ValueError("the event log has no 'init' event with the initial driver positions")

    init_positions = {int(k): (float(x), float(y)) for k, x, y in init["drivers"]}
    pos = dict(init_positions)
    segments = {k: [] for k in init_positions}
    pending_assign = {}  # driver -> (t_assign, start position, rider origin)
    pending_trip = {}  # driver -> (t_pickup, rider origin)
    riders = {}

    def rider(rid):
        return riders.setdefault(
            rid,
            {"origin": None, "t_request": None, "t_assign": None, "t_pickup": None,
             "t_dropoff": None, "t_abandon": None},
        )

    for e in ordered:
        kind, t = e["kind"], float(e["t"])
        if kind == "init":
            continue
        rid, k = e["request_id"], e["driver_id"]
        xy = (float(e["x"]), float(e["y"]))
        if kind == "request":
            r = rider(rid)
            r["origin"], r["t_request"] = xy, t
        elif kind == "assign":
            r = rider(rid)
            r["t_assign"] = t
            if r["origin"] is None:
                r["origin"], r["t_request"] = xy, t
            pending_assign[k] = (t, pos.get(k, xy), xy)
        elif kind == "pickup":
            rider(rid)["t_pickup"] = t
            if k in pending_assign:
                t_assign, start, origin = pending_assign.pop(k)
                segments[k].append(_Segment(t_assign, t, start, origin, "pickup"))
            pending_trip[k] = (t, xy)
            pos[k] = xy
        elif kind == "dropoff":
            rider(rid)["t_dropoff"] = t
            if k in pending_trip:
                t_pick, origin = pending_trip.pop(k)
                segments[k].append(_Segment(t_pick, t, origin, xy, "trip"))
            pos[k] = xy
        elif kind == "abandon":
            r = rider(rid)
            r["t_abandon"] = t
            if r["origin"] is None:
                r["origin"], r["t_request"] = xy, t

    # Unfinished movements at the end of the log: the driver holds its position.
    for k, (t_assign, start, _origin) in pending_assign.items():
        segments[k].append(_Segment(t_assign, INF, start, start, "pickup"))
    for k, (t_pick, origin) in pending_trip.items():
        segments[k].append(_Segment(t_pick, INF, origin, origin, "trip"))
    for segs in segments.values():
        segs.sort(key=lambda s: s.t0)

    riders = {rid: r for rid, r in riders.items() if r["origin"] is not None}
    t_end = max(float(e["t"]) for e in ordered)
    return Timeline(init_positions, segments, riders, t_end, fade_min)


def frame_times(t_end: float, minutes_per_frame: float = 0.5, max_frames: int = 600) -> np.ndarray:
    """Simulation times of the animation frames, from 0 to ``t_end``.

    Frames are ``minutes_per_frame`` apart. If that would exceed ``max_frames`` the frames are
    spread evenly over ``[0, t_end]`` instead, so GIFs and HTML embeds stay small.
    """
    if minutes_per_frame <= 0:
        raise ValueError("minutes_per_frame must be positive")
    if max_frames < 2:
        raise ValueError("max_frames must be at least 2")
    n = math.ceil(t_end / minutes_per_frame - 1e-9) + 1
    n = max(n, 1)
    if n > max_frames:
        return np.linspace(0.0, t_end, max_frames)
    return np.minimum(np.arange(n) * minutes_per_frame, t_end)


def _legend_handles() -> list[Line2D]:
    """Legend entries shared by the single and the side-by-side animation."""
    return [
        Line2D([], [], marker="o", linestyle="", color=STATE_COLORS["free"], markersize=9, label="Driver free"),
        Line2D([], [], marker="o", linestyle="", color=STATE_COLORS["pickup"], markersize=9,
               label="Driver to pickup"),
        Line2D([], [], marker="o", linestyle="", color=STATE_COLORS["trip"], markersize=9,
               label="Driver on trip"),
        Line2D([], [], marker="x", linestyle="", color=RED, markersize=9, markeredgewidth=2.2,
               label="Rider waiting"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor="none", markeredgecolor=ORANGE,
               markersize=9, label="Rider awaiting pickup"),
        Line2D([], [], marker="x", linestyle="", color=RED, alpha=0.4, markersize=9,
               markeredgewidth=2.2, label="Rider abandoned (fading)"),
    ]


def _city_panel(ax, timeline: Timeline, heading: str = ""):
    """Draw the empty city on ``ax`` and return ``draw(t)``, which shows the state at time ``t``.

    ``heading`` (e.g. the policy name) is put above the counters in the panel title. The
    clock goes into the panel title only when there is no heading; the side-by-side figure
    shows one shared clock instead.
    """
    n_drivers = len(timeline.init_positions)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_facecolor("#FAFAFA")
    ax.set_xlabel("x (city zone, unit square)")
    ax.set_ylabel("y (city zone, unit square)")
    ax.grid(color="#E3E3E3", linewidth=0.8)
    ax.set_axisbelow(True)

    drivers_sc = ax.scatter([], [], s=120, edgecolors="white", linewidths=1.2, zorder=4)
    waiting_sc = ax.scatter([], [], marker="x", s=80, c=RED, linewidths=2.4, zorder=3)
    assigned_sc = ax.scatter([], [], marker="o", s=70, facecolors="none", edgecolors=ORANGE,
                             linewidths=1.6, zorder=3)
    fading_sc = ax.scatter([], [], marker="x", s=80, linewidths=2.4, zorder=3)

    def draw(t: float):
        snap = timeline.at(t)
        d = snap["drivers"]
        drivers_sc.set_offsets(np.array([(x, y) for _, x, y, _ in d]).reshape(-1, 2))
        drivers_sc.set_facecolors([to_rgba(STATE_COLORS[s]) for _, _, _, s in d])
        waiting_sc.set_offsets(np.array(snap["waiting"], dtype=float).reshape(-1, 2))
        assigned_sc.set_offsets(np.array(snap["awaiting_pickup"], dtype=float).reshape(-1, 2))
        f = snap["fading"]
        fading_sc.set_offsets(np.array([(x, y) for x, y, _ in f], dtype=float).reshape(-1, 2))
        fading_sc.set_edgecolors([to_rgba(RED, a) for _, _, a in f] or "none")
        c = snap["counts"]
        counters = (f"Waiting {c['waiting']}  |  Busy {c['busy']}/{n_drivers}  |  "
                    f"Served {c['served']}  |  Abandoned {c['abandoned']}")
        first_line = heading if heading else f"Clock: {snap['t']:6.1f} min"
        ax.set_title(f"{first_line}\n{counters}", fontsize=11)
        return drivers_sc, waiting_sc, assigned_sc, fading_sc

    return draw


def animate(result, fps: int = 20, minutes_per_frame: float = 0.5, out_gif: str | None = None,
            max_frames: int = 600) -> FuncAnimation:
    """Replay ``result.events`` as a 2D animation on the unit square.

    Drivers are dots coloured by state (free green, driving to a pickup orange, on a trip blue)
    and move linearly toward the rider / destination. Waiting riders are red crosses, riders
    assigned but not yet picked up are hollow orange circles, abandoned riders fade out over a
    few frames. The title shows the clock and the counters (waiting, busy, served, abandoned).

    ``minutes_per_frame`` is simulated minutes per frame; at most ``max_frames`` frames are
    drawn (default 600, which keeps GIFs well under 15 MB). If ``out_gif`` is given the
    animation is saved there with ``PillowWriter``. The figure is closed so notebooks do not
    also show a static copy: keep the returned animation object (or call :func:`to_html`).
    """
    events = result.events
    t_end = max(float(e["t"]) for e in events) if events else 0.0
    times = frame_times(t_end, minutes_per_frame, max_frames)
    step = float(times[1] - times[0]) if len(times) > 1 else minutes_per_frame
    timeline = build_timeline(events, fade_min=FADE_FRAMES * step)

    fig, ax = plt.subplots(figsize=(6.0, 6.6), dpi=80)
    draw = _city_panel(ax, timeline)
    ax.legend(handles=_legend_handles(), loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3,
              frameon=False, fontsize=9)

    def update(k):
        return draw(float(times[k]))

    fig.tight_layout()
    anim = FuncAnimation(fig, update, frames=len(times), interval=1000.0 / fps, blit=False)
    if out_gif is not None:
        anim.save(out_gif, writer=PillowWriter(fps=fps), dpi=80)
    plt.close(fig)
    return anim


def request_events(events: list[dict]) -> list[tuple[float, float, float]]:
    """The riders of a log as ``(t, x, y)`` of every ``request`` event, in time order.

    Two logs with equal lists had the same riders: same request times and same origins.
    """
    return sorted((float(e["t"]), float(e["x"]), float(e["y"]))
                  for e in events if e["kind"] == "request")


def animate_compare(left, right, labels: tuple[str, str] = ("Random dispatch", "Nearest dispatch"),
                    fps: int = 20, minutes_per_frame: float = 0.5, out_gif: str | None = None,
                    max_frames: int = 600, dpi: int = 64) -> FuncAnimation:
    """Two event logs side by side on one shared clock, e.g. random (left) vs nearest (right).

    Meant for two runs of the same replication that differ only in the dispatch policy. The
    model draws every rider's attributes when the request arrives (CRN, decision D-12), so
    both halves show the same riders appearing at the same moments in the same places; any
    difference on screen is caused by the policy. A ``ValueError`` is raised if the riders
    differ, because then the comparison would not be fair.

    The counters of each half are in its title, the clock is above both. The GIF is saved at
    ``dpi`` with a fixed small palette (:class:`_SmallGifWriter`), because this file is embedded
    in the notebook next to the base animation. Other arguments as in :func:`animate`.
    """
    if request_events(left.events) != request_events(right.events):
        raise ValueError("the two logs have different riders; run both with the same seed and replication")
    t_end = max(float(e["t"]) for e in [*left.events, *right.events]) if left.events else 0.0
    times = frame_times(t_end, minutes_per_frame, max_frames)
    step = float(times[1] - times[0]) if len(times) > 1 else minutes_per_frame
    timelines = [build_timeline(r.events, fade_min=FADE_FRAMES * step) for r in (left, right)]

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 6.9), dpi=dpi)
    draws = [_city_panel(ax, tl, heading) for ax, tl, heading in zip(axes, timelines, labels)]
    axes[1].set_ylabel("")
    fig.legend(handles=_legend_handles(), loc="lower center", ncol=6, frameon=False, fontsize=9)
    clock = fig.suptitle("", fontsize=13, fontweight="bold")

    def update(k):
        t = float(times[k])
        clock.set_text(f"Same riders, two dispatch policies  -  clock {t:5.1f} min")
        return tuple(artist for draw in draws for artist in draw(t))

    fig.tight_layout(rect=(0, 0.06, 1, 1))
    anim = FuncAnimation(fig, update, frames=len(times), interval=1000.0 / fps, blit=False)
    if out_gif is not None:
        anim.save(out_gif, writer=_SmallGifWriter(fps=fps), dpi=dpi)
    plt.close(fig)
    return anim


def to_html(anim: FuncAnimation) -> str:
    """Return the animation as an HTML/JS player (``anim.to_jshtml()``), e.g. for
    ``IPython.display.HTML(to_html(anim))``.

    Matplotlib truncates embeds above ``rcParams["animation.embed_limit"]`` (20 MB): for long
    logs use a smaller ``max_frames`` in :func:`animate` or raise that limit.
    """
    return anim.to_jshtml()
