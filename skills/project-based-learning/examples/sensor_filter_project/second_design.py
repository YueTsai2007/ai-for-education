"""Independent candidate: causal order statistic; no exponential smoother.
Flags are auxiliary indications, not a validated event classifier."""
from statistics import median


def filter_stream(samples):
    y = [median(samples[max(0, t-4):t+1]) for t in range(len(samples))]
    return {"smoothed": y, "spikes": [abs(a-b)>3 for a,b in zip(samples,y)]}
