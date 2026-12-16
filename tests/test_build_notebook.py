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
    script.write_text(code, encoding="utf-8")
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


# ---- review fixes: text equals what the cells print, no Styler, no run-time argument ---------------


def test_numbers_quoted_for_the_input_cells_equal_what_those_cells_print():
    import contextlib
    import io
    import math

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    ctx = rc.load_context(ROOT / "results")["cell"]
    source = (ROOT / "notebook" / "cells" / "03_input.py").read_text(encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(source, {"math": math, "np": np, "plt": plt, "STYLE": {}, "display": lambda fig: None})  # noqa: S102
    printed = out.getvalue()
    for key, fmt in (("sigma", ".4f"), ("mu", ".4f"), ("trip_mean", ".3f"), ("trip_sd", ".3f"),
                     ("pickup_min", ".2f"), ("pickup_max", ".2f"), ("pickup_mean", ".3f"),
                     ("pickup_analytic", ".3f")):
        assert format(ctx[key], fmt) in printed, key
    plt.close("all")


def test_notebook_has_no_styler_no_run_time_argument_and_no_unfilled_placeholder():
    nb = bn.build(rc.load_context(ROOT / "results"))
    text = "\n".join(c.source for c in nb.cells)
    assert ".style" not in "\n".join(c.source for c in nb.cells if c.cell_type == "code"
                                     and "RUN_EXPERIMENTS or not" not in c.source and "def " not in c.source[:5])
    assert "for run time" not in text.lower()
    assert "{{" not in text
    assert "to_html" not in "\n".join(c.source for c in nb.cells if c.cell_type == "code"
                                      and "animation_base" in c.source)


def test_differences_of_rates_are_quoted_in_percentage_points():
    ctx = rc.load_context(ROOT / "results")
    pp = ctx["D"]["pp"]["abandonment_rate"]["demand_scale"]
    assert pp == pytest.approx(100.0 * ctx["eff"]["abandonment_rate"]["demand_scale"]["mean"])
    text = (ROOT / "notebook" / "sections" / "08_experiments.md").read_text(encoding="utf-8")
    assert "demand_scale.mean:+.1%" not in text and "n_drivers.mean:+.1%" not in text


def test_patience_sweep_limits_are_judged_with_the_interval_not_the_mean():
    ctx = rc.load_context(ROOT / "results")
    pts, hws = ctx["S"]["patience_sweep"]["by_point"]["nearest"], ctx["S"]["patience_sweep"]["hw_by_point"]["nearest"]
    m, h = pts["3"]["abandonment_rate"], hws["3"]["abandonment_rate"]
    expected = ("clearly above" if m - h > rc.ABANDON_LIMIT
                else "clearly below" if m + h < rc.ABANDON_LIMIT else "not distinguishable from")
    assert ctx["D"]["patience3_abandon_vs_limit"] == expected
    for level in ("7", "8"):
        assert ctx["D"][f"patience{level}_vs_limit"] in ("clearly above", "clearly below", "not distinguishable from")
