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
from IPython.display import HTML, Image, display

RESULTS_DIR = Path("results")
pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 200)
pd.set_option("display.float_format", lambda v: f"{v:,.4f}")
