"""Tests for ridesim.animation (T4.1) on a hand-made event log: 3 drivers, 6 requests."""

import matplotlib

matplotlib.use("Agg")

from types import SimpleNamespace as NS

import matplotlib.pyplot as plt
import pytest
from matplotlib.animation import FuncAnimation
from matplotlib.colors import to_rgb

from ridesim import animation


def ev(t, kind, rid, drv, x, y):
    return {"t": t, "kind": kind, "request_id": rid, "driver_id": drv, "x": x, "y": y}


@pytest.fixture
def events():
    """Hand-made log. Driver 0 serves r0 then r4, driver 1 serves r1 then r5, driver 2 serves r2.

    r3 waits from t=4 and abandons at t=6.5. r4 and r5 wait and are taken at t=8 and t=10.
    """
    return [
        {"t": 0.0, "kind": "init", "drivers": [(0, 0.1, 0.1), (1, 0.9, 0.1), (2, 0.5, 0.9)]},
        ev(1.0, "request", 0, None, 0.2, 0.1),
        ev(1.0, "assign", 0, 0, 0.2, 0.1),
        ev(2.0, "request", 1, None, 0.9, 0.2),
        ev(2.0, "assign", 1, 1, 0.9, 0.2),
        ev(3.0, "request", 2, None, 0.5, 0.7),
        ev(3.0, "assign", 2, 2, 0.5, 0.7),
        ev(3.0, "pickup", 0, 0, 0.2, 0.1),
        ev(4.0, "request", 3, None, 0.4, 0.4),
        ev(4.0, "pickup", 1, 1, 0.9, 0.2),
        ev(5.0, "request", 4, None, 0.6, 0.5),
        ev(5.0, "pickup", 2, 2, 0.5, 0.7),
        ev(6.0, "request", 5, None, 0.8, 0.8),
        ev(6.5, "abandon", 3, None, 0.4, 0.4),
        ev(8.0, "dropoff", 0, 0, 0.2, 0.6),
        ev(8.0, "assign", 4, 0, 0.6, 0.5),
        ev(10.0, "dropoff", 1, 1, 0.7, 0.8),
        ev(10.0, "assign", 5, 1, 0.8, 0.8),
        ev(11.0, "dropoff", 2, 2, 0.1, 0.9),
        ev(11.0, "pickup", 4, 0, 0.6, 0.5),
        ev(11.0, "pickup", 5, 1, 0.8, 0.8),
        ev(14.0, "dropoff", 5, 1, 0.5, 0.5),
        ev(15.0, "dropoff", 4, 0, 0.3, 0.3),
    ]


@pytest.fixture
def result(events):
    return NS(cfg=NS(n_drivers=3, horizon_min=15.0), events=events)


def drivers_by_id(snap):
    return {d[0]: d for d in snap["drivers"]}


# ---------------------------------------------------------------- timeline / snapshots


def test_start_state_all_free_at_initial_positions(events):
    snap = animation.build_timeline(events).at(0.0)
    d = drivers_by_id(snap)
    assert (d[0][1], d[0][2], d[0][3]) == (0.1, 0.1, "free")
    assert (d[1][1], d[1][2], d[1][3]) == (0.9, 0.1, "free")
    assert snap["counts"] == {"waiting": 0, "busy": 0, "served": 0, "abandoned": 0}


def test_driver_moves_linearly_toward_rider_during_pickup(events):
    # driver 0 assigned at t=1 (from (0.1, 0.1)), picks up at t=3 at (0.2, 0.1)
    snap = animation.build_timeline(events).at(2.0)
    _, x, y, state = drivers_by_id(snap)[0]
    assert (x, y) == pytest.approx((0.15, 0.1))
    assert state == "pickup"


def test_driver_moves_linearly_toward_destination_during_trip(events):
    # trip of driver 0: t=3..8 from (0.2, 0.1) to (0.2, 0.6); halfway at t=5.5
    snap = animation.build_timeline(events).at(5.5)
    _, x, y, state = drivers_by_id(snap)[0]
    assert (x, y) == pytest.approx((0.2, 0.35))
    assert state == "trip"


def test_driver_waits_at_destination_after_dropoff(events):
    # driver 2 drops off at t=11 at (0.1, 0.9) and is never reassigned
    snap = animation.build_timeline(events).at(13.0)
    _, x, y, state = drivers_by_id(snap)[2]
    assert state == "free"
    assert (x, y) == pytest.approx((0.1, 0.9))


def test_waiting_riders_and_counters(events):
    tl = animation.build_timeline(events)
    s5 = tl.at(5.5)  # r3 (t=4) and r4 (t=5) wait; r0, r1, r2 are being served
    assert s5["counts"]["waiting"] == 2
    assert s5["counts"]["busy"] == 3
    assert sorted(s5["waiting"]) == [(0.4, 0.4), (0.6, 0.5)]
    s7 = tl.at(7.0)  # r3 abandoned at 6.5, r5 arrived at 6
    assert s7["counts"]["abandoned"] == 1
    assert s7["counts"]["waiting"] == 2


def test_rider_served_immediately_is_never_shown_waiting(events):
    tl = animation.build_timeline(events)
    assert (0.2, 0.1) not in tl.at(1.0)["waiting"]
    assert tl.at(1.0)["counts"]["waiting"] == 0


def test_abandoned_rider_fades_out(events):
    tl = animation.build_timeline(events, fade_min=3.0)
    just_after = tl.at(6.6)["fading"]
    later = tl.at(8.0)["fading"]
    gone = tl.at(9.6)["fading"]
    assert len(just_after) == 1 and len(later) == 1
    assert (just_after[0][0], just_after[0][1]) == (0.4, 0.4)
    assert 0 < later[0][2] < just_after[0][2] <= 1
    assert gone == []


def test_final_counters(events):
    snap = animation.build_timeline(events).at(15.0)
    assert snap["counts"] == {"waiting": 0, "busy": 0, "served": 5, "abandoned": 1}
    assert all(d[3] == "free" for d in snap["drivers"])


def test_unfinished_trips_at_end_of_log_do_not_crash():
    events = [
        {"t": 0.0, "kind": "init", "drivers": [(0, 0.2, 0.2)]},
        ev(1.0, "request", 0, None, 0.4, 0.4),
        ev(1.0, "assign", 0, 0, 0.4, 0.4),
        ev(2.0, "pickup", 0, 0, 0.4, 0.4),  # no dropoff before the horizon
        ev(3.0, "request", 1, None, 0.9, 0.9),  # never assigned
    ]
    tl = animation.build_timeline(events)
    snap = tl.at(10.0)
    assert snap["counts"]["busy"] == 1
    assert snap["counts"]["waiting"] == 1


# ---------------------------------------------------------------- frames, animate, GIF


def test_frame_times_are_bounded():
    times = animation.frame_times(t_end=5000.0, minutes_per_frame=0.5, max_frames=600)
    assert len(times) <= 600
    assert times[0] == 0.0 and times[-1] == pytest.approx(5000.0)


def test_frame_times_regular_when_short():
    times = animation.frame_times(t_end=10.0, minutes_per_frame=0.5, max_frames=600)
    assert len(times) == 21
    assert times[1] - times[0] == pytest.approx(0.5)


def test_animate_returns_funcanimation_and_writes_gif(result, tmp_path):
    out = tmp_path / "run.gif"
    anim = animation.animate(result, fps=5, minutes_per_frame=1.0, out_gif=str(out))
    assert isinstance(anim, FuncAnimation)
    assert out.exists() and out.stat().st_size > 1000
    assert out.read_bytes()[:6] in (b"GIF87a", b"GIF89a")
    assert len(list(anim.new_frame_seq())) == 16  # t = 0..15 step 1
    plt.close("all")


def test_animate_without_gif_and_to_html(result):
    anim = animation.animate(result, fps=5, minutes_per_frame=3.0)
    html = animation.to_html(anim)
    assert isinstance(html, str) and "<script" in html.lower()
    plt.close("all")


def test_animate_rejects_log_without_init():
    bad = NS(cfg=NS(n_drivers=1, horizon_min=10.0), events=[ev(1.0, "request", 0, None, 0.1, 0.1)])
    with pytest.raises(ValueError):
        animation.animate(bad)


# ---------------------------------------------------------------- side by side (T7.4Y)


def test_animate_compare_writes_one_gif_with_both_halves(result, tmp_path):
    out = tmp_path / "compare.gif"
    anim = animation.animate_compare(result, result, fps=5, minutes_per_frame=1.0, out_gif=str(out))
    assert isinstance(anim, FuncAnimation)
    assert out.read_bytes()[:6] in (b"GIF87a", b"GIF89a")
    assert len(list(anim.new_frame_seq())) == 16  # one shared clock, t = 0..15
    plt.close("all")


def test_animate_compare_gif_uses_the_small_fixed_palette(result, tmp_path):
    from PIL import Image, ImageSequence

    out = tmp_path / "compare.gif"
    animation.animate_compare(result, result, fps=5, minutes_per_frame=5.0, out_gif=str(out))
    plt.close("all")
    flat = animation._gif_palette().getpalette()[: 27 * 3]
    allowed = {tuple(flat[i : i + 3]) for i in range(0, len(flat), 3)}
    green = tuple(round(v * 255) for v in to_rgb(animation.STATE_COLORS["free"]))
    with Image.open(out) as gif:
        for frame in ImageSequence.Iterator(gif):
            used = {rgb for _, rgb in frame.convert("RGB").getcolors(maxcolors=4096)}
            assert used <= allowed  # every pixel is one of the 27 palette colours
            assert green in used  # small marker colours survive (the legend shows them all)


def test_animate_compare_refuses_logs_with_different_riders(result, events):
    moved = [dict(e, x=0.99) if e["kind"] == "request" and e["request_id"] == 3 else e for e in events]
    other = NS(cfg=result.cfg, events=moved)
    with pytest.raises(ValueError, match="different riders"):
        animation.animate_compare(result, other)
    plt.close("all")


def test_request_events_lists_every_rider_in_time_order(events):
    riders = animation.request_events(events)
    assert len(riders) == 6
    assert riders[0] == (1.0, 0.2, 0.1)
    assert [t for t, _, _ in riders] == sorted(t for t, _, _ in riders)


def test_both_policies_see_the_same_riders_but_dispatch_differently():
    """CRN (D-12): one replication under random and nearest has identical riders."""
    import dataclasses

    from ridesim.config import SimConfig
    from ridesim.model import run_replication

    cfg = dataclasses.replace(SimConfig(), record_events=True, horizon_min=60.0)
    rand = run_replication(dataclasses.replace(cfg, policy="random"), 0)
    near = run_replication(dataclasses.replace(cfg, policy="nearest"), 0)
    assert animation.request_events(rand.events) == animation.request_events(near.events)
    assert len(animation.request_events(near.events)) > 50
    init = [e for e in rand.events if e["kind"] == "init"]
    assert init == [e for e in near.events if e["kind"] == "init"]  # same starting fleet
    assigns = lambda r: [(e["request_id"], e["driver_id"]) for e in r.events if e["kind"] == "assign"]
    assert assigns(rand) != assigns(near)  # the policy is the only difference
