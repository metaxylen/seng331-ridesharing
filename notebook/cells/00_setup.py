# %%
# Settings of this notebook.
#   RUN_EXPERIMENTS = False  reads the saved results in results/ (the notebook then runs in about a minute).
#   RUN_EXPERIMENTS = True   recomputes every experiment inside the notebook (about 1-2 minutes more).
# If the results/ folder does not exist (for example the notebook was copied alone), the experiments
# run automatically.
RUN_EXPERIMENTS = False

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import HTML, Markdown, display

# Draw figures as images inside the notebook, even when the environment sets a non-interactive
# backend such as MPLBACKEND=Agg (then display(fig) would print only "<Figure size ...>").
get_ipython().run_line_magic("matplotlib", "inline")  # noqa: F821 (defined inside Jupyter)


# Sharp figures at a small file size: every inline figure is drawn at 200 dpi (twice the screen resolution, so it
# stays crisp when zoomed or on a high-density screen), reduced to a flat 96-colour palette (these are charts with
# flat colours, the palette is not visible) and shown at its normal size (the width and height are in the metadata).
from io import BytesIO

from matplotlib.figure import Figure
from PIL import Image

FIGURE_DPI = 200


def _sharp_png(fig):
    raw = BytesIO()
    fig.savefig(raw, format="png", dpi=FIGURE_DPI, bbox_inches="tight", facecolor="white")
    img = Image.open(raw).convert("RGB")
    out = BytesIO()
    img.quantize(96, dither=Image.Dither.NONE).save(out, format="PNG", optimize=True)
    return out.getvalue(), {"width": img.width * 100 // FIGURE_DPI, "height": img.height * 100 // FIGURE_DPI}


get_ipython().display_formatter.formatters["image/png"].for_type(Figure, _sharp_png)  # noqa: F821

RESULTS_DIR = Path("results")
pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 200)
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")   # every table: 3 decimals

# Plot style for the figures drawn directly in this notebook (sections 3 and 10), used as
# `with plt.rc_context(STYLE):`. Same values as the style of ridesim.plots (section 4), so every figure has
# the same fonts, grid and size; the animations of section 9 keep their own style.
STYLE = {"font.family": "DejaVu Sans", "font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.labelsize": 11,
         "legend.fontsize": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
         "axes.axisbelow": True, "grid.color": "#E3E3E3", "grid.linewidth": 0.8, "figure.dpi": 100}


# Human-readable names for the identifiers that appear in the result tables (the glossary of section 7
# lists the definition of each one).
LABELS = {
    "avg_time_in_queue_all": "Delay in queue d(n), all riders (min)",
    "avg_queue_delay": "Queue delay, served riders (min)",
    "avg_rider_wait": "Rider wait (min)",
    "abandonment_rate": "Abandonment rate",
    "utilization_busy": "Utilization, busy B(t)/N",
    "utilization_trip": "Utilization, rider on board",
    "avg_Q": "Average number in queue Q",
    "avg_L": "Average number in system L",
    "avg_time_in_system": "Time in system, all finished (min)",
    "avg_time_in_system_served": "Time in system, served (min)",
    "n_drivers": "Drivers", "policy": "Policy", "demand_scale": "Demand scale",
    "design_point": "Design point", "n": "Replications n", "patience_mean_min": "Mean patience (min)",
    "pickup_mode": "Pickup model", "mean": "Mean", "sd": "Std. dev.", "half_width": "95% half-width",
    "low": "95% low", "high": "95% high", "unit": "Unit", "label": "Measure",
}


def tidy(df):
    """Copy of a DataFrame for display: whole-number float columns (counts) print as integers, columns of
    short numbers such as the demand scale 0.8 or beta 0.02 print as written; the rest uses 3 decimals."""
    out = df.copy()
    for col in out.select_dtypes("float").columns:
        values = out[col].dropna()
        if len(values) and (values == values.round()).all():
            out[col] = out[col].astype("Int64")
        elif len(values) and (values == values.round(2)).all():
            out[col] = out[col].map(lambda v: f"{v:g}")
    return out


def readable(df):
    """Copy of a DataFrame with human-readable column names and tidy numbers."""
    return tidy(df).rename(columns=LABELS)
