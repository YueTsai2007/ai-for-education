"""Starter implementation: naive causal moving average (passes baseline noise, fails spikes & fast step)."""
from __future__ import annotations

from collections import deque


def filter_stream(samples: list[float], window: int = 7) -> dict:
    """Return smoothed signal and boolean spike flags using only past/current samples."""
    buf: deque[float] = deque(maxlen=window)
    smoothed: list[float] = []
    spikes: list[bool] = []
    for x in samples:
        buf.append(float(x))
        smoothed.append(sum(buf) / len(buf))
        spikes.append(False)
    return {"smoothed": smoothed, "spikes": spikes}
