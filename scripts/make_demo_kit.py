#!/usr/bin/env python3
"""Bundle the demo-day backup kit into dist/demo-kit-<date>.zip (PLAN.md T6.4).

    .venv/bin/python scripts/make_demo_kit.py            # date = today
    .venv/bin/python scripts/make_demo_kit.py --date 2026-12-21

Run it with the repository's virtual-environment Python (.venv/bin/python), not the system Python: the
notebook HTML export needs nbformat and nbconvert, which only the venv has.

Everything is copied from committed or already-generated files; nothing is simulated. The only file
that may be regenerated is the notebook HTML export (a gitignored submission file), and only when it
is missing or older than the notebook; that takes a few seconds (tools/export_html.py).
The zip keeps the repository layout, because the slides load ../figures/replay3d.html.
dist/ is gitignored: the zip is a build output, not part of the repository.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (repository path, or glob relative to ROOT). Every entry must match at least one file.
INCLUDE = [
    "SENG331_RideSharing.ipynb",
    "SENG331_RideSharing.html",
    "slides/SENG331_RideSharing.html",
    "slides/SENG331_RideSharing.pdf",
    "slides/demo_script.md",
    "slides/fonts/*",
    "figures/*",
    "results/summary.json",
    "results/verification.json",
    "results/*.csv",
    "docs/event_graph/event_graph.png",
    "docs/event_graph/event_graph.svg",
    "docs/rehearsal.md",
    "docs/decisions.md",
]
README_SOURCE = ROOT / "scripts" / "README-OFFLINE.md"
# The kit must at least contain these; the script stops if one is missing.
REQUIRED = [
    "SENG331_RideSharing.ipynb",
    "SENG331_RideSharing.html",
    "slides/SENG331_RideSharing.html",
    "slides/SENG331_RideSharing.pdf",
    "figures/replay3d.html",
    "figures/replay.html",
    "figures/replay_demo.mp4",
    "figures/animation_base.gif",
    "figures/animation_policy_compare.gif",
    "docs/event_graph/event_graph.png",
    "docs/rehearsal.md",
]


def ensure_notebook_html() -> None:
    html, nb = ROOT / "SENG331_RideSharing.html", ROOT / "SENG331_RideSharing.ipynb"
    if html.exists() and html.stat().st_mtime >= nb.stat().st_mtime:
        return
    try:
        import nbconvert  # noqa: F401
        import nbformat  # noqa: F401
    except ModuleNotFoundError as exc:
        sys.exit(
            f"error: {exc.name} is not installed for {sys.executable}.\n"
            "The notebook HTML must be re-exported. Run this script with the repo virtual environment:\n"
            "    .venv/bin/python scripts/make_demo_kit.py\n"
            "(create it first with: python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt)"
        )
    print("notebook HTML missing or older than the notebook: exporting (no re-execution)")
    subprocess.run([sys.executable, str(ROOT / "tools" / "export_html.py")], check=True, cwd=ROOT)


def collect() -> list[Path]:
    files: list[Path] = []
    for pattern in INCLUDE:
        hits = sorted(p for p in ROOT.glob(pattern) if p.is_file())
        if not hits:
            sys.exit(f"error: nothing matches {pattern!r}")
        files.extend(hits)
    seen: set[Path] = set()
    unique = [p for p in files if not (p in seen or seen.add(p))]
    missing = [r for r in REQUIRED if ROOT / r not in seen]
    if missing:
        sys.exit(f"error: required files not in the kit: {missing}")
    return unique


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="YYYY-MM-DD for the file name")
    args = parser.parse_args()

    ensure_notebook_html()
    files = collect()
    out_dir = ROOT / "dist"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"demo-kit-{args.date}.zip"
    prefix = f"demo-kit-{args.date}/"

    lines = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
    manifest = "\n".join(lines) + "\n"

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(README_SOURCE, prefix + "README-OFFLINE.md")
        z.writestr(prefix + "MANIFEST.sha256", manifest)
        for p in files:
            z.write(p, prefix + p.relative_to(ROOT).as_posix())

    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None, "zip failed its integrity test"
        n = len(z.namelist())
    raw = sum(p.stat().st_size for p in files)
    print(f"wrote {out.relative_to(ROOT)}: {n} files, {raw / 1e6:.1f} MB raw, {out.stat().st_size / 1e6:.1f} MB zipped")


if __name__ == "__main__":
    main()
