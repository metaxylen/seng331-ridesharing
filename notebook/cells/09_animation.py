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
animate(first_hour, fps=12, minutes_per_frame=1.25, out_gif=str(gif_path))   # 48 frames keep the notebook small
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

# %%
from ridesim.replay import iframe, replay_html

# The same two runs (replication 0, random and nearest), now the whole 480-minute shift, as an interactive
# page: the event data and a small script are embedded, the browser draws the frames. The page sits in an
# <iframe> so its own style and script stay separate from the notebook. tools/make_figures.py writes the same
# replay (plus the results panel of section 8.7) to figures/replay.html, which opens on its own in a browser.
replay_page = replay_html({"random": logged_random, "nearest": logged})
print(f"interactive replay: {len(replay_page) / 1e3:.0f} kB page, {len(logged_random.events)} + "
      f"{len(logged.events)} events (random + nearest)")
display(HTML(iframe(replay_page, height=900)))
display(Markdown("*Figure 20. Interactive replay of the full 480-min shift of replication 0, random dispatch (left) and nearest dispatch (right), same riders (common random numbers). Press Play or the space bar, pick 1x, 4x or 16x simulated minutes per second, or drag the slider; the strip above the slider is the number of waiting riders over the shift (grey random, amber nearest). Grey dots are free drivers, amber dots drive to a pickup (the thin line points to their rider), white dots carry a rider; a red ring around a waiting rider is the patience left, and it empties until the driver arrives or the rider abandons. If the replay does not appear (a notebook viewer that does not run scripts), open figures/replay.html in a browser.*"))

# %%
from IPython.display import Image as StillImage

# The 3D replay (figures/replay3d.html, written by tools/make_figures.py) needs WebGL and is 0.9 MB, so the
# notebook shows one frame of it: minute 32, the minute of replication 0 with the most riders waiting (6 under each policy).
display(StillImage(filename="figures/replay3d_still.jpg"))
display(Markdown("*Figure 21. A frame of the 3D replay (figures/replay3d.html) at minute 32 of replication 0: random dispatch (left) and nearest dispatch (right), the same riders. Cars drive on the streets: silver = free, amber = driving to a pickup (amber line = its route to the rider), blue = rider on board; a red pin is a waiting rider, its ground ring is the patience left. Routes are drawn on the streets for readability; travel times are the model's. Open the HTML file in a browser to play it with the intro, captions and the end-of-shift summary.*"))
