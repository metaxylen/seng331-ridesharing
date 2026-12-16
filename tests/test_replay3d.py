"""Tests for ridesim.replay3d (T5.5): the three.js replay page holds the event data and works offline."""

import dataclasses
import json
import re

import pytest

from ridesim import replay, replay3d
from ridesim.config import SimConfig
from ridesim.model import run_replication


@pytest.fixture(scope="module")
def runs():
    """Replication 0 of a 60-minute base case under both policies (same seed: same riders)."""
    cfg = dataclasses.replace(SimConfig(), record_events=True, horizon_min=60.0)
    return {p: run_replication(dataclasses.replace(cfg, policy=p), 0) for p in ("random", "nearest")}


def test_page_holds_the_event_data_and_no_url(runs, tmp_path):
    out = tmp_path / "replay3d.html"
    out.write_text(replay3d.replay3d_html(runs), encoding="utf-8")
    page = out.read_text(encoding="utf-8")
    assert page.startswith("<!DOCTYPE html>")
    match = re.search(r'<script type="application/json" id="replay-data">(.*?)</script>', page, re.DOTALL)
    assert match, "the page has no data block"
    assert json.loads(match.group(1)) == json.loads(json.dumps(replay.replay_data(runs)))
    assert re.search(r"https?://", page) is None, "the page must not load anything from the network"
    assert "<script src" not in page
    assert f"three.js {replay3d.THREE_VERSION}" in page and "MIT License" in page
    assert "WebGLRenderer" in page and "OrbitControls" in page
