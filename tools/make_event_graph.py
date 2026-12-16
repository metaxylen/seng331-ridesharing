"""Render docs/event_graph/event_graph.dot to SVG and a sharp PNG (PLAN.md T1.2).

    python tools/make_event_graph.py

Needs Graphviz (`neato` on the PATH). The PNG is rendered at 300 dpi and reduced to a small flat-colour palette
with Pillow: the figure is line art on white, so the palette costs nothing visible and keeps the executed
notebook (which embeds the PNG) small. The SVG is the vector master.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

DIR = Path(__file__).resolve().parents[1] / "docs" / "event_graph"
DOT = DIR / "event_graph.dot"
DPI = 300
COLOURS = 48


def main() -> None:
    subprocess.run(["neato", "-Tsvg", str(DOT), "-o", str(DIR / "event_graph.svg")], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.png"
        subprocess.run(["neato", "-Tpng", f"-Gdpi={DPI}", str(DOT), "-o", str(raw)], check=True)
        img = Image.open(raw).convert("RGB")
        pal = img.quantize(COLOURS, dither=Image.Dither.NONE)
        palette = pal.getpalette()
        i = pal.getpixel((2, 2))                      # the background colour: keep it pure white
        palette[3 * i : 3 * i + 3] = [255, 255, 255]
        pal.putpalette(palette)
        pal.save(DIR / "event_graph.png", optimize=True, dpi=(DPI, DPI))
    out = DIR / "event_graph.png"
    print(f"{out.relative_to(DIR.parents[1])}: {img.size[0]} x {img.size[1]} px, {out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
