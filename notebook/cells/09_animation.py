# %%
import dataclasses
from types import SimpleNamespace

from ridesim.animation import animate, to_html
from ridesim.config import SimConfig
from ridesim.model import run_replication

# Replication 0 of the base case again, this time with the event log switched on (record_events=True).
logged = run_replication(dataclasses.replace(SimConfig(), record_events=True), 0)
first_hour = SimpleNamespace(events=[e for e in logged.events if e["t"] <= 60.0])
Path("figures").mkdir(exist_ok=True)
anim = animate(first_hour, fps=20, minutes_per_frame=0.5, out_gif="figures/animation_base.gif")
print(f"{len(logged.events)} events logged in 480 min; the animation shows the first 60 minutes")
display(Image(filename="figures/animation_base.gif"))

# %%
# The same animation as an HTML player (play, pause and step through the frames); one frame per
# simulated minute keeps the notebook small.
player = animate(first_hour, fps=10, minutes_per_frame=1.0)
display(HTML(to_html(player)))
