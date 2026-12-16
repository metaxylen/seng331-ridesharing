"""Build SENG331_RideSharing.ipynb from notebook/sections/*.md and notebook/cells/*.py (PLAN.md T5.2).

    python tools/build_notebook.py

The notebook is generated: never edit the .ipynb by hand, edit the section files, the cell files or
the modules and rebuild.

Section files (``notebook/sections/NN_*.md``) hold the narrative. Inside them, HTML comments place
code cells (invisible when the file is read on GitHub):

    <!-- cells: NAME -->    cells of notebook/cells/NAME.py (a new cell starts at every ``# %%`` line)
    <!-- module: NAME -->   the full source of src/ridesim/NAME.py as one code cell, followed by a line
                            that registers it as the importable module ``ridesim.NAME``
    <!-- driver -->         the full source of tools/run_experiments.py (the experiment driver)

Placeholders ``{{path.to.value:.3f}}`` in the text are filled from results/ (tools/report_context.py),
so no number in the prose is typed by hand. Local images are embedded in the notebook, which makes
it readable without the repository.
"""

from __future__ import annotations

import argparse
import ast
import base64
import mimetypes
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import report_context

SECTIONS_DIR = ROOT / "notebook" / "sections"
CELLS_DIR = ROOT / "notebook" / "cells"
SRC_DIR = ROOT / "src" / "ridesim"
OUTPUT = ROOT / "SENG331_RideSharing.ipynb"

MODULE_ORDER = ["config", "distributions", "geometry", "model", "stats", "analysis", "plots", "animation", "replay"]
DIRECTIVE = re.compile(r"^<!--\s*(\w+)\s*(?::\s*([\w\-./]+))?\s*-->\s*$", re.MULTILINE)
KNOWN_DIRECTIVES = {"cells", "module", "driver"}
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
FUTURE_IMPORT = re.compile(r"^from __future__ import annotations\s*\n", re.MULTILINE)


def parse_blocks(text: str) -> Iterator[tuple[str, str]]:
    """Yield ('md', text) and (directive, argument) blocks in file order."""
    pos = 0
    for match in DIRECTIVE.finditer(text):
        kind, arg = match.group(1), match.group(2) or ""
        if kind not in KNOWN_DIRECTIVES:
            raise ValueError(f"unknown directive <!-- {kind} --> in a section file")
        if text[pos:match.start()].strip():
            yield "md", text[pos:match.start()].strip("\n")
        yield kind, arg
        pos = match.end()
    if text[pos:].strip():
        yield "md", text[pos:].strip("\n")


def split_cells(text: str) -> list[str]:
    """Split a percent-format file (``# %%`` separators) into cell sources."""
    cells, current = [], []
    for line in text.splitlines():
        if line.strip() == "# %%":
            cells.append("\n".join(current).strip("\n"))
            current = []
        else:
            current.append(line)
    cells.append("\n".join(current).strip("\n"))
    return [c for c in cells if c.strip()]


def markdown_cell(text: str, root: Path = ROOT):
    """Markdown cell; local images are embedded as attachments."""
    attachments: dict = {}

    def embed(match: re.Match) -> str:
        alt, target = match.group(1), match.group(2)
        path = root / target
        if target.startswith(("http://", "https://", "attachment:")) or not path.is_file():
            return match.group(0)
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        attachments[path.name] = {mime: base64.b64encode(path.read_bytes()).decode("ascii")}
        return f"![{alt}](attachment:{path.name})"

    source = IMAGE.sub(embed, text)
    cell = new_markdown_cell(source)
    if attachments:
        cell["attachments"] = attachments
    return cell


def _top_level_names(tree: ast.Module) -> list[str]:
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, ast.Assign):
            names += [t.id for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.append(node.target.id)
        elif isinstance(node, ast.ImportFrom):
            names += [(a.asname or a.name) for a in node.names]
    return names


def module_cell_source(name: str) -> str:
    """Module source for one notebook cell: no ``__future__`` line, plus the registration line."""
    source = FUTURE_IMPORT.sub("", (SRC_DIR / f"{name}.py").read_text(encoding="utf-8"))
    names = sorted(set(_top_level_names(ast.parse(source))))
    listing = ", ".join(repr(n) for n in names)
    return (f"{source.rstrip()}\n\n\n"
            f"# Make this cell importable as ridesim.{name} (used by the cells that follow).\n"
            f"register_module({'ridesim.' + name!r}, globals(), [{listing}])")


def driver_cell_source() -> str:
    """Source of tools/run_experiments.py without its ``__main__`` guard, plus the run gate."""
    source = FUTURE_IMPORT.sub("", (ROOT / "tools" / "run_experiments.py").read_text(encoding="utf-8"))
    tree = ast.parse(source)
    lines = source.splitlines()
    for node in tree.body:
        if isinstance(node, ast.If) and "__name__" in ast.dump(node.test):
            lines = lines[: node.lineno - 1]
    return "\n".join(lines).rstrip() + (
        "\n\n\n# Run the experiments only when asked (RUN_EXPERIMENTS) or when results/ does not exist yet.\n"
        "if RUN_EXPERIMENTS or not (RESULTS_DIR / 'summary.json').exists():\n"
        "    main(['--out', str(RESULTS_DIR)])\n"
        "else:\n"
        "    print('Using the saved results in', RESULTS_DIR, '(set RUN_EXPERIMENTS = True to recompute)')\n")


def inlined_module_cells() -> list[str]:
    """The setup cell of section 04 followed by one cell per module (used by tests and the builder)."""
    cells = split_cells((CELLS_DIR / "04_register.py").read_text(encoding="utf-8"))
    return cells + [module_cell_source(m) for m in MODULE_ORDER]


def build(ctx: dict):
    nb = new_notebook()
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    for path in sorted(SECTIONS_DIR.glob("[0-9][0-9]_*.md")):
        text = report_context.render(path.read_text(encoding="utf-8"), ctx)
        for kind, arg in parse_blocks(text):
            if kind == "md":
                nb.cells.append(markdown_cell(arg))
            elif kind == "cells":
                for src in split_cells((CELLS_DIR / f"{arg}.py").read_text(encoding="utf-8")):
                    nb.cells.append(new_code_cell(src))
            elif kind == "module":
                nb.cells.append(new_code_cell(module_cell_source(arg)))
            elif kind == "driver":
                nb.cells.append(new_code_cell(driver_cell_source()))
    return nb


def refresh_pytest_output(root: Path = ROOT) -> bool:
    """Run ``pytest -q`` and save its output to results/pytest_output.txt (shown by the notebook).

    Returns True when every test passed. The notebook never runs the tests itself: it prints this file.
    """
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=root, check=False,
                          capture_output=True, text=True)
    text = proc.stdout.strip() or proc.stderr.strip()
    text = re.sub(r"\s+in\s+[\d.]+s\b.*$", "", text)   # keep the count, drop the run time: it changes on every rerun
    (root / "results" / "pytest_output.txt").write_text(text + "\n", encoding="utf-8")
    return proc.returncode == 0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-tests", action="store_true", help="do not run pytest (keep results/pytest_output.txt)")
    args = parser.parse_args(argv)
    if not args.no_tests:
        print("running pytest to refresh results/pytest_output.txt ...", flush=True)
        if not refresh_pytest_output():
            raise SystemExit("pytest failed: fix the tests before building the notebook "
                             "(see results/pytest_output.txt)")
    ctx = report_context.load_context(ROOT / "results")
    nb = build(ctx)
    nbformat.validate(nb)
    nbformat.write(nb, OUTPUT)
    n_code = sum(c.cell_type == "code" for c in nb.cells)
    print(f"wrote {OUTPUT} ({len(nb.cells)} cells, {n_code} code cells)")


if __name__ == "__main__":
    main()
