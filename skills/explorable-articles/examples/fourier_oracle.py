"""Domain math oracle for the Fourier series & Gibbs phenomenon explorable article."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path


def square_partial_sum(x: float, max_odd_n: int) -> float:
    s = 0.0
    k = 1
    while k <= max_odd_n:
        s += math.sin(k * x) / k
        k += 2
    return (4.0 / math.pi) * s


def max_overshoot_peak(max_odd_n: int, samples: int = 2000) -> float:
    mx = 0.0
    for i in range(1, samples):
        x = (math.pi * i) / samples
        v = square_partial_sum(x, max_odd_n)
        if v > mx:
            mx = v
    return mx


def check_article(data: dict) -> list[str]:
    errs: list[str] = []
    for sec in data.get("sections", []):
        fig = sec.get("figure", {})
        fid = fig.get("id", "?")
        for pr in fig.get("presets", []):
            pid = pr.get("id", "?")
            p = pr.get("params", {})
            exp = pr.get("expect", {})
            if "max_odd_n" not in p:
                continue
            n = int(p["max_odd_n"])
            peak = max_overshoot_peak(n)
            if "peak" in exp and abs(peak - float(exp["peak"])) > 0.02:
                errs.append(f"figure {fid}.preset {pid}: peak expected {exp['peak']}, math gives {peak:.4f}")
            if "coeff_n" in exp:
                c_actual = 4.0 / (math.pi * n)
                if abs(c_actual - float(exp["coeff_n"])) > 0.01:
                    errs.append(f"figure {fid}.preset {pid}: coeff_n expected {exp['coeff_n']}, math gives {c_actual:.4f}")
            if "jump_pct" in exp:
                # Jump height is 2 (-1 to +1)
                jp = ((peak - 1.0) / 2.0) * 100.0
                if abs(jp - float(exp["jump_pct"])) > 0.8:
                    errs.append(f"figure {fid}.preset {pid}: jump_pct expected {exp['jump_pct']}, math gives {jp:.2f}%")
    return errs


def main() -> int:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps({"errors": check_article(data)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
