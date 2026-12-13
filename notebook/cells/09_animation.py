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
# One embedded copy only: the GIF bytes in an <img> tag. It plays in the notebook and in the HTML export
# (nbconvert's HTML export drops a plain image/gif output, so IPython's Image(format="gif") is not used).
import base64


def show_gif(path, alt):
    """Embed a GIF file as an HTML image (shown by Jupyter and by the HTML export)."""
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    display(HTML(f'<img src="data:image/gif;base64,{data}" alt="{alt}" style="max-width: 100%">'))


show_gif(gif_path, "Animation of the first 60 minutes of the base case")
display(Markdown("*Figure 18. Animation of the first 60 min of the base case, replication 0 (nearest dispatch): green = free drivers, orange = driving to a pickup, blue = rider on board, red crosses = waiting riders.*"))

# %%
from ridesim.animation import animate_compare, request_events

# Same seed and replication 0, only the dispatch policy changed. Every rider's attributes are drawn when
# the request arrives (CRN, D-12), so both halves show the same riders; differences come from the policy.
logged_random = run_replication(dataclasses.replace(SimConfig(), record_events=True, policy="random"), 0)
first_hour_random = SimpleNamespace(events=[e for e in logged_random.events if e["t"] <= 60.0])
compare_path = Path("figures/animation_policy_compare.gif")
animate_compare(first_hour_random, first_hour, fps=10, minutes_per_frame=1.5, out_gif=str(compare_path))
plt.close("all")
same = request_events(first_hour_random.events) == request_events(first_hour.events)
print(f"same riders in both halves: {same} ({len(request_events(first_hour.events))} requests in the first hour); "
      f"{compare_path.stat().st_size / 1e6:.1f} MB GIF")
show_gif(compare_path, "Random versus nearest dispatch, first 60 minutes")
display(Markdown("*Figure 19. The same first hour of replication 0 side by side: random dispatch (left) and nearest dispatch (right), with the same riders (common random numbers).*"))
