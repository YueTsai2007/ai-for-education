"""Reference solution: causal rolling-median/MAD impulse guard + fast EMA with zero-MAD protection."""
from __future__ import annotations

from collections import deque
from statistics import median


def filter_stream(samples: list[float], window: int = 5, alpha: float = 0.62, k_sigma: float = 3.5) -> dict:
    """Causal robust smoother that rejects isolated spikes while tracking genuine steps cleanly."""
    raw_hist: deque[float] = deque(maxlen=window)
    smoothed: list[float] = []
    spikes: list[bool] = []
    ema: float | None = None

    for x in samples:
        val = float(x)
        raw_hist.append(val)
        if len(raw_hist) < 3:
            cleaned = val
            is_spike = False
        else:
            med = median(raw_hist)
            mad = median(abs(v - med) for v in raw_hist)
            sigma = max(1.4826 * mad, 0.35)  # zero-MAD floor avoids flatline sensitivity/div-by-zero
            if abs(val - med) > k_sigma * sigma:
                cleaned = med
                is_spike = True
            else:
                cleaned = val
                is_spike = False

        if ema is None:
            ema = cleaned
        else:
            ema = alpha * cleaned + (1.0 - alpha) * ema
        smoothed.append(ema)
        spikes.append(is_spike)

    return {"smoothed": smoothed, "spikes": spikes}
