"""Seams of tools/build_notebook.py and tools/report_context.py.

Seam 1 (render): every number in the notebook text comes from results/, never typed by hand.
Seam 2 (inlined module cells): the generated code cells are really executable on their own,
  with no repository around them (tested in a fresh interpreter, because the cells register
  modules in ``sys.modules`` and must not pollute this test process).
Seam 3 (markdown directives and images): the section files turn into the right cell sequence.
Catches: missing keys, broken inlining, wrong cell order. Misses: prose quality.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_notebook as bn
import report_context as rc


def test_render_fills_placeholders_with_format_specs():
    ctx = {"S": {"pilot": {"beta_min": 0.02}}, "L": [10, 20]}
    assert rc.render("beta = {{S.pilot.beta_min:.3f}} min, n = {{L.1}}", ctx) == "beta = 0.020 min, n = 20"


def test_render_raises_on_unknown_key_instead_of_inventing_a_number():
    with pytest.raises(KeyError):
        rc.render("{{S.nothing}}", {"S": {}})


def test_context_exposes_results_the_text_needs():
    ctx = rc.load_context(ROOT / "results")
    assert ctx["S"]["pilot"]["beta_min"] > 0
    assert "mean" in ctx["dp"]["7"]["avg_queue_delay"]
    assert ctx["sw"]["nearest"]["30"]["abandonment_rate"]["mean"] < 0.1
    assert "mean" in ctx["eff"]["avg_queue_delay"]["n_drivers"]


def test_split_cells_uses_percent_markers():
    cells = bn.split_cells("# %%\na = 1\n\n# %%\nb = 2\n")
    assert cells == ["a = 1", "b = 2"]


def test_unknown_directive_is_an_error():
    with pytest.raises(ValueError):
        list(bn.parse_blocks("text\n<!-- bogus: x -->\nmore"))


def test_parse_blocks_keeps_text_and_directives_in_order():
    blocks = list(bn.parse_blocks("intro\n<!-- cells: foo -->\nmiddle\n<!-- module: config -->\nend"))
    assert [b[0] for b in blocks] == ["md", "cells", "md", "module", "md"]
    assert blocks[1][1] == "foo" and blocks[3][1] == "config"


def test_images_are_embedded_as_attachments():
    cell = bn.markdown_cell("![Event graph](docs/event_graph/event_graph.png)", ROOT)
    assert "attachment:event_graph.png" in cell["source"]
    assert "event_graph.png" in cell["attachments"]


def test_inlined_modules_run_without_the_repository(tmp_path):
    cells = bn.inlined_module_cells()
    script = tmp_path / "run_cells.py"
    code = "\n\n".join(cells) + """
import json
from ridesim.config import SimConfig
from ridesim.model import run_replication
from ridesim.stats import summarize
res = summarize(run_replication(SimConfig(n_drivers=3, horizon_min=60.0), 0))
print(json.dumps({k: res[k] for k in ("n_requests", "n_served", "avg_queue_delay")}))
"""
    script.write_text(code)
    out = subprocess.run([sys.executable, "-I", str(script)], cwd=tmp_path, capture_output=True,
                         text=True, check=True)
    from ridesim.config import SimConfig
    from ridesim.model import run_replication
    from ridesim.stats import summarize
    expected = summarize(run_replication(SimConfig(n_drivers=3, horizon_min=60.0), 0))
    got = json.loads(out.stdout.strip().splitlines()[-1])
    assert got["n_requests"] == expected["n_requests"]
    assert got["avg_queue_delay"] == pytest.approx(expected["avg_queue_delay"])


def test_sanity_review_fills_every_row_of_the_8_3_table_from_results():
    import write_sanity_review as sr

    text = sr.sanity_review_text(rc.load_context(ROOT / "results"))
    rows = [line for line in text.splitlines() if line.startswith("| ") and "Expected" not in line and "---" not in line]
    assert len(rows) == 5
    assert all(len(r.split("|")) == 6 for r in rows)          # check, expected, observed, verdict
    assert "{{" not in text and "TODO" not in text
