"""Minimal reproducible script for Shannon-Nyquist sinc reconstruction and sub-Nyquist aliasing."""
from __future__ import annotations

import json
import math

F_SIG = 5.0  # 5 Hz cosine; Nyquist rate = 2 * F_SIG = 10 Hz


def sinc(x: float) -> float:
    if abs(x) < 1e-12:
        return 1.0
    return math.sin(math.pi * x) / (math.pi * x)


def reconstruct(fs: float, t_eval: list[float], half_span: int = 120) -> list[float]:
    ts = 1.0 / fs
    vals: list[float] = []
    # Truncated sinc interpolation sum centered near each t
    for t in t_eval:
        n0 = round(t / ts)
        s = 0.0
        for n in range(n0 - half_span, n0 + half_span + 1):
            tn = n * ts
            s += math.cos(2.0 * math.pi * F_SIG * tn) * sinc((t - tn) / ts)
        vals.append(s)
    return vals


def corr(a: list[float], b: list[float]) -> float:
    ma = sum(a) / len(a)
    mb = sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den > 0 else 0.0


def rmse(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))


def main() -> None:
    t_eval = [i * 0.01 for i in range(101)]  # 0..1.0 s (101 points)
    true_5hz = [math.cos(2.0 * math.pi * F_SIG * t) for t in t_eval]
    ghost_2hz = [math.cos(2.0 * math.pi * 2.0 * t) for t in t_eval]  # |5 - 7| = 2 Hz alias

    recon_fs16 = reconstruct(16.0, t_eval, half_span=160)
    aliased_fs7 = reconstruct(7.0, t_eval, half_span=160)

    out = {
        "metrics": {
            "f_sig_hz": F_SIG,
            "nyquist_hz": 2.0 * F_SIG,
            "fs_safe_hz": 16.0,
            "fs_alias_hz": 7.0,
            "recon_rmse_fs16": rmse(true_5hz, recon_fs16),
            "recon_corr_fs16": corr(true_5hz, recon_fs16),
            "alias_rmse_vs_true": rmse(true_5hz, aliased_fs7),
            "alias_corr_vs_ghost_2hz": corr(ghost_2hz, aliased_fs7),
        },
        "traces": {
            "true_5hz": [{"x": round(t, 2), "y": round(v, 4)} for t, v in zip(t_eval, true_5hz)],
            "recon_fs16": [{"x": round(t, 2), "y": round(v, 4)} for t, v in zip(t_eval, recon_fs16)],
            "aliased_fs7": [{"x": round(t, 2), "y": round(v, 4)} for t, v in zip(t_eval, aliased_fs7)],
            "ghost_2hz": [{"x": round(t, 2), "y": round(v, 4)} for t, v in zip(t_eval, ghost_2hz)],
        },
    }
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
