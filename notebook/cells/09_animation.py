# %%
import dataclasses
from types import SimpleNamespace

from ridesim.animation import animate
from ridesim.config import SimConfig
from ridesim.model import run_replication

# Replication 0 of the base case again, this time with the event log switched on (record_events=True).
logged = run_replication(dataclasses.replace(SimConfig(), record_events=True), 0)
first_hour = SimpleNamespace(events=[e for e in logged.events if e["t"] <= 60.0])
Path("figures").mkdir(exist_ok=True)
gif_path = Path("figures/animation_base.gif")
animate(first_hour, fps=20, minutes_per_frame=0.75, out_gif=str(gif_path))
plt.close("all")   # animate() leaves its figure open; close it so only the GIF is shown
print(f"{len(logged.events)} events logged in 480 min; the animation shows the first 60 minutes "
      f"({gif_path.stat().st_size / 1e6:.1f} MB GIF, embedded once)")
# One embedded copy only: the GIF bytes as an image output (it plays in the notebook and in the HTML export).
display(Image(data=gif_path.read_bytes(), format="gif"))
