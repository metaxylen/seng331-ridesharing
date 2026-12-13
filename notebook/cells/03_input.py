# %%
from IPython.display import Markdown  # also imported in the setup cell; repeated so this file runs alone

# Trip time: lognormal with mean 10 min and standard deviation 4 min (D-2).
mean_trip, sd_trip = 10.0, 4.0
sigma = math.sqrt(math.log(1 + (sd_trip / mean_trip) ** 2))
mu = math.log(mean_trip) - sigma**2 / 2
print(f"sigma = {sigma:.4f}   mu = {mu:.4f}   (parameters of the underlying normal)")

rng = np.random.default_rng(1)
trips = rng.lognormal(mean=mu, sigma=sigma, size=100_000)
print(f"100,000 samples: mean = {trips.mean():.3f} min (target {mean_trip}), "
      f"sd = {trips.std(ddof=1):.3f} min (target {sd_trip})")

with plt.rc_context(STYLE):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.hist(trips, bins=80, range=(0, 40), color="#0072B2", density=True)
    ax.axvline(trips.mean(), color="#D55E00", linestyle="--", label=f"mean = {trips.mean():.2f} min")
    ax.set_xlabel("Trip time (minutes)")
    ax.set_ylabel("Density")
    ax.set_title("Lognormal trip time, mean 10 min, sd 4 min", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout()
display(fig)
display(Markdown("*Figure 2. Density of 100,000 sampled lognormal trip times (mean 10 min, sd 4 min); the dashed line is the sample mean. The right tail holds the few long trips.*"))
plt.close(fig)

# %%
# Pickup time: 2 + 6 * d / sqrt(2), d = distance between a driver and a rider, both uniform in the unit
# square (D-3). Under the random policy the driver is a uniform point, so we sample random pairs of points.
rng = np.random.default_rng(2)
a, b = rng.random((10_000, 2)), rng.random((10_000, 2))
d = np.hypot(*(a - b).T)
pickup = 2 + 6 * d / math.sqrt(2)
mean_distance = (2 + math.sqrt(2) + 5 * math.log(1 + math.sqrt(2))) / 15   # known value for two uniform points
analytic = 2 + 6 * mean_distance / math.sqrt(2)
print(f"10,000 pickup times: min = {pickup.min():.2f}, max = {pickup.max():.2f}, mean = {pickup.mean():.3f} min")
print(f"analytic mean = {analytic:.3f} min; the literal uniform(2, 8) has mean 5.000 min")

with plt.rc_context(STYLE):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.hist(pickup, bins=40, range=(2, 8), color="#E69F00", density=True, label="geometry model (D-3)")
    ax.hlines(1 / 6, 2, 8, color="#555555", linestyle="--", label="literal uniform(2, 8)")
    ax.axvline(pickup.mean(), ymax=0.75, color="#D55E00", label=f"geometry mean = {pickup.mean():.2f} min")
    ax.set_xlabel("Pickup time (minutes)")
    ax.set_ylabel("Density")
    ax.set_title("Pickup time under random driver choice", fontweight="bold")
    ax.set_ylim(top=ax.get_ylim()[1] * 1.3)   # room for the legend above the bars
    ax.legend(frameon=False, ncol=3, loc="upper center", fontsize=9)
    fig.tight_layout()
display(fig)
display(Markdown("*Figure 3. Density of 10,000 pickup times under random driver choice (geometry model, D-3), with the flat density of a literal uniform(2, 8) dashed and the geometry mean as a solid line: short pickups are more likely.*"))
plt.close(fig)
