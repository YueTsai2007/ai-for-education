"""Exact ideal nonlinear simple pendulum solver via AGM complete elliptic integral."""
from __future__ import annotations

import json
import math
import sys


def agm(a: float, b: float, tol: float = 1e-15) -> float:
    """Arithmetic-geometric mean AGM(a, b) for positive real numbers."""
    if a <= 0 or b <= 0:
        raise ValueError("AGM arguments must be strictly positive")
    while abs(a - b) > tol * max(a, b):
        a, b = 0.5 * (a + b), math.sqrt(a * b)
    return 0.5 * (a + b)


def solve_pendulum(l_m: float, theta_deg: float, g_mps2: float = 9.81) -> dict:
    """Exact period of an ideal rigid massless-rod pendulum released from rest at theta_deg."""
    if l_m <= 0 or g_mps2 <= 0:
        raise ValueError("Length and gravity must be strictly positive")
    if not (0.0 < theta_deg < 180.0):
        raise ValueError("Release angle theta_deg must lie in (0, 180)")
    theta_rad = math.radians(theta_deg)
    t_lin_s = 2.0 * math.pi * math.sqrt(l_m / g_mps2)
    # (2/pi) * K(sin(theta/2)) == 1 / AGM(1, cos(theta/2))
    factor = 1.0 / agm(1.0, math.cos(0.5 * theta_rad))
    t_exact_s = t_lin_s * factor
    err_pct = (factor - 1.0) * 100.0
    omega_max = math.sqrt(2.0 * g_mps2 * (1.0 - math.cos(theta_rad)) / l_m)
    slope_theory = (4.0 * math.pi * math.pi / g_mps2) * (factor * factor)
    return {
        "l_m": l_m,
        "theta_deg": theta_deg,
        "g_mps2": g_mps2,
        "t_lin_s": t_lin_s,
        "t_exact_s": t_exact_s,
        "t_sq_s2": t_exact_s * t_exact_s,
        "t_lin_sq_s2": t_lin_s * t_lin_s,
        "factor": factor,
        "err_pct": err_pct,
        "omega_max_rads": omega_max,
        "slope_theory_s2pm": slope_theory,
    }


def main() -> int:
    params = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    res = solve_pendulum(
        float(params["l_m"]),
        float(params["theta_deg"]),
        float(params.get("g_mps2", 9.81)),
    )
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
