"""Export the executed notebook to SENG331_RideSharing.html at the repository root (PLAN.md T5.5, T6.1).

    python tools/export_html.py

Run it after the notebook has been built and executed (README, "Reproduce everything"). The HTML has
no In/Out prompts, every image is embedded (the file opens on its own) and the text column has a
readable width. It is a submission file, not part of the repository (.gitignore).
"""

from __future__ import annotations

from pathlib import Path

import nbformat
from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "SENG331_RideSharing.ipynb"
OUTPUT = ROOT / "SENG331_RideSharing.html"

# Centre the notebook in a column of readable width; wide tables scroll inside their own box.
STYLE = """<style>
  .jp-Notebook { max-width: 1150px; margin: 0 auto; padding: 24px 32px; }
  .jp-RenderedHTMLCommon table { font-size: 12px; }
  .jp-OutputArea-output.jp-RenderedHTMLCommon { display: block; overflow-x: auto; }
</style>
"""


def export(notebook: Path = NOTEBOOK, output: Path = OUTPUT) -> Path:
    exporter = HTMLExporter(template_name="lab", exclude_input_prompt=True, exclude_output_prompt=True,
                            embed_images=True)
    body, _ = exporter.from_notebook_node(nbformat.read(notebook, as_version=4))
    output.write_text(body.replace("</head>", STYLE + "</head>", 1), encoding="utf-8")
    return output


if __name__ == "__main__":
    path = export()
    print(f"wrote {path} ({path.stat().st_size / 1e6:.1f} MB)")
