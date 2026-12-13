"""Tests for ridesim.replay (T5.4): the interactive replay page and the results-at-a-glance block.

The page itself is JavaScript and runs only in a browser; these tests check what Python puts into
it: both policies' data, the counts of the event log, determinism, and the dashboard numbers.
"""

import dataclasses
import html
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

from ridesim import replay
from ridesim.config import SimConfig
from ridesim.model import run_replication

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def runs():
    """Replication 0 of a 60-minute base case under both policies (same seed: same riders)."""
    cfg = dataclasses.replace(SimConfig(), record_events=True, horizon_min=60.0)
    return {p: run_replication(dataclasses.replace(cfg, policy=p), 0) for p in ("random", "nearest")}


def embedded_data(page: str) -> dict:
    match = re.search(r'<script type="application/json" id="replay-data">(.*?)</script>', page, re.DOTALL)
    assert match, "the page has no data block"
    return json.loads(match.group(1))


def kinds(events, kind):
    return [e for e in events if e["kind"] == kind]


def test_page_is_self_contained_and_holds_both_policies(runs):
    page = replay.replay_html(runs)
    assert page.startswith("<!DOCTYPE html>")
    assert "<script src" not in page and "http://" not in page and "https://" not in page
    assert page.count("<script>") == 1 and "requestAnimationFrame" in page
    data = embedded_data(page)
    assert [p["name"] for p in data["policies"]] == ["random", "nearest"]
    assert data["horizon"] == 60.0 and data["n_drivers"] == 30


def test_counts_match_the_event_log(runs):
    data = replay.replay_data(runs)
    for policy in data["policies"]:
        events = runs[policy["name"]].events
        riders = policy["riders"]
        assert len(riders) == len(kinds(events, "request"))
        assert sum(r[7] is not None for r in riders) == len(kinds(events, "dropoff"))
        assert sum(r[5] is not None for r in riders) == len(kinds(events, "abandon"))
        assert sum(r[4] is not None for r in riders) == len(kinds(events, "assign"))
        assert len(policy["drivers"]) == 30
        moves = sum(len(d[2]) // 5 for d in policy["drivers"])
        assert moves == len(kinds(events, "assign")) + len(kinds(events, "pickup"))
        assert len(policy["queue"]) == 61


def test_riders_are_the_same_and_sorted_with_patience(runs):
    data = replay.replay_data(runs)
    left, right = (p["riders"] for p in data["policies"])
    assert [r[:4] for r in left] == [r[:4] for r in right]          # request time, origin, patience
    assert [r[0] for r in left] == sorted(r[0] for r in left)       # the page relies on this order
    patience = {rec.id: rec.patience_min for rec in runs["nearest"].requests}
    assert sorted(r[3] for r in right) == sorted(round(v, 3) for v in patience.values())


def test_movements_chain_and_stay_in_the_city(runs):
    for policy in replay.replay_data(runs)["policies"]:
        for x0, y0, moves in policy["drivers"]:
            t_prev = 0.0
            for b in range(0, len(moves), 5):
                t0, t1, x1, y1, kind = moves[b:b + 5]
                assert t_prev <= t0 <= t1 and kind in (1, 2)
                assert 0.0 <= x1 <= 1.0 and 0.0 <= y1 <= 1.0
                t_prev = t1


def test_queue_strip_matches_the_model_trace(runs):
    res = runs["random"]
    policy = replay.replay_data(runs)["policies"][0]
    for minute in (10, 30, 59):
        q = [v for t, v in res.q_trace if t <= minute][-1]
        assert policy["queue"][minute] == q


def test_output_is_deterministic(runs):
    again = {p: run_replication(r.cfg, 0) for p, r in runs.items()}
    assert replay.replay_html(runs) == replay.replay_html(again)


def test_different_riders_are_rejected(runs):
    other = run_replication(dataclasses.replace(runs["nearest"].cfg), 1)
    with pytest.raises(ValueError, match="different riders"):
        replay.replay_data({"random": runs["random"], "nearest": other})


def test_iframe_escapes_the_page(runs):
    page = replay.replay_html(runs)
    frame = replay.iframe(page)
    assert frame.startswith("<div><iframe srcdoc=") and '"' not in frame.split('srcdoc="', 1)[1].split('" title=')[0]
    assert html.unescape(frame.split('srcdoc="', 1)[1].split('" title=')[0]) == page


def sweep_rows():
    rows = []
    for n, rand, near in ((25, (0.80, 0.16, 4.3), (0.70, 0.14, 4.0)), (30, (0.29, 0.061, 4.2), (0.21, 0.044, 3.5)),
                          (35, (0.07, 0.015, 4.2), (0.03, 0.007, 3.0))):
        for policy, (d, a, w) in (("random", rand), ("nearest", near)):
            row = {"n_drivers": n, "policy": policy, "n": 193}
            for col, v in (("avg_time_in_queue_all", d), ("abandonment_rate", a), ("avg_rider_wait", w),
                           ("utilization_busy", 0.8), ("utilization_trip", 0.6)):
                row[f"{col}_mean"], row[f"{col}_hw"] = v, v / 100
            rows.append(row)
    return pd.DataFrame(rows)


def test_dashboard_reads_the_numbers_and_the_needed_fleet():
    block = replay.dashboard_html(sweep_rows())
    assert "0.290" in block and "0.210" in block            # d(n) at 30 drivers
    assert "6.1" in block and "4.4" in block                # abandonment in percent
    assert "-28%" in block                                  # (0.21 - 0.29) / 0.29
    assert "35 drivers" in block and "30 drivers" in block  # smallest fleet meeting the target
    assert "n = 193" in block and "<script" not in block


def test_dashboard_needs_both_policies():
    with pytest.raises(ValueError):
        replay.dashboard_html(sweep_rows(), n_drivers=40)


def test_service_target_matches_the_experiments():
    sys.path.insert(0, str(ROOT / "tools"))
    from run_experiments import SERVICE_TARGET

    assert replay.SERVICE_TARGET == SERVICE_TARGET


def test_a_log_without_request_records_still_replays(runs):
    from types import SimpleNamespace

    bare = {p: SimpleNamespace(cfg=r.cfg, events=r.events) for p, r in runs.items()}
    data = replay.replay_data(bare)
    riders = data["policies"][1]["riders"]
    assert all(r[3] is None for r in riders)                              # patience unknown
    assert all((r[8] >= 0) == (r[4] is not None) for r in riders)         # driver known once assigned
