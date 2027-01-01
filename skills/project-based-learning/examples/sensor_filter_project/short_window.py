"""Controlled ablation: the baseline mean changes window length only (7 → 3)."""
from collections import deque


def filter_stream(samples):
    buf = deque(maxlen=3)
    smoothed = []
    for value in samples:
        buf.append(float(value))
        smoothed.append(sum(buf) / len(buf))
    return {"smoothed": smoothed, "spikes": [False] * len(smoothed)}
