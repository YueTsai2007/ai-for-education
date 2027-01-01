"""Minimal reproducible script for Polyak (1964) Heavy Ball momentum on a 2D ill-conditioned quadratic."""
from __future__ import annotations

import json
import math

MU = 1.0
L = 25.0
KAPPA = L / MU


def grad(x: float, y: float) -> tuple[float, float]:
    return MU * x, L * y


def run_gd(alpha: float, steps: int = 40, x0: float = 1.0, y0: float = 1.0) -> list[dict]:
    x, y = x0, y0
    norm0 = math.hypot(x0, y0)
    hist = [{"step": 0, "x": x, "y": y, "norm": norm0, "rel": 1.0}]
    for k in range(1, steps + 1):
        gx, gy = grad(x, y)
        x -= alpha * gx
        y -= alpha * gy
        n = math.hypot(x, y)
        hist.append({"step": k, "x": x, "y": y, "norm": n, "rel": n / norm0})
    return hist


def run_hb(alpha: float, beta: float, steps: int = 40, x0: float = 1.0, y0: float = 1.0) -> list[dict]:
    x, y = x0, y0
    px, py = x0, y0
    norm0 = math.hypot(x0, y0)
    hist = [{"step": 0, "x": x, "y": y, "norm": norm0, "rel": 1.0}]
    for k in range(1, steps + 1):
        gx, gy = grad(x, y)
        nx = x - alpha * gx + beta * (x - px)
        ny = y - alpha * gy + beta * (y - py)
        px, py = x, y
        x, y = nx, ny
        n = math.hypot(x, y)
        hist.append({"step": k, "x": x, "y": y, "norm": n, "rel": n / norm0})
    return hist


def main() -> None:
    alpha_gd = 2.0 / (L + MU)  # 1/13
    rho_gd_theory = (KAPPA - 1.0) / (KAPPA + 1.0)  # 12/13

    alpha_hb = 4.0 / ((math.sqrt(L) + math.sqrt(MU)) ** 2)  # 1/9
    beta_hb = ((math.sqrt(L) - math.sqrt(MU)) / (math.sqrt(L) + math.sqrt(MU))) ** 2  # 4/9
    rho_hb_theory = (math.sqrt(KAPPA) - 1.0) / (math.sqrt(KAPPA) + 1.0)  # 2/3
    alpha_max = 2.0 * (1.0 + beta_hb) / L  # 26/225

    gd_hist = run_gd(alpha_gd, steps=40)
    hb_hist = run_hb(alpha_hb, beta_hb, steps=40)
    div_hist = run_hb(0.14, beta_hb, steps=30)

    out = {
        "metrics": {
            "alpha_gd_opt": alpha_gd,
            "rho_gd_theory": rho_gd_theory,
            "gd_step20_ratio": gd_hist[20]["rel"] / gd_hist[19]["rel"],
            "gd_step20_rel": gd_hist[20]["rel"],
            "gd_step40_rel": gd_hist[40]["rel"],
            "alpha_hb_opt": alpha_hb,
            "beta_hb_opt": beta_hb,
            "rho_hb_theory": rho_hb_theory,
            "hb_step20_rel": hb_hist[20]["rel"],
            "hb_step40_rel": hb_hist[40]["rel"],
            "hb_step40_ratio": hb_hist[40]["rel"] / hb_hist[39]["rel"],
            "alpha_max_for_beta_opt": alpha_max,
            "divergent_alpha": 0.14,
            "divergent_step30_norm": div_hist[30]["norm"],
        },
        "traces": {
            "gd": gd_hist[:26],
            "hb": hb_hist[:26],
            "divergent": div_hist[:26],
        },
    }
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
