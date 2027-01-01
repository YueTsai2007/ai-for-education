"""Domain physics oracle for the camera optics explorable article."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def solve_pinhole(so_mm: float, si_mm: float, d_mm: float, d_ref_mm: float = 24.0) -> dict:
    return {"blur_mm": d_mm * (so_mm + si_mm) / so_mm, "rel_flux": (d_mm / d_ref_mm) ** 2}


def solve_thin_lens(f_mm: float, so_mm: float, sensor_mm: float, f_number: float) -> dict:
    if so_mm <= f_mm:
        raise ValueError(f"so_mm ({so_mm}) must be > f_mm ({f_mm})")
    si_mm = (f_mm * so_mm) / (so_mm - f_mm)
    mag = -si_mm / so_mm
    aperture_mm = f_mm / f_number
    coc_mm = aperture_mm * abs(sensor_mm - si_mm) / si_mm
    return {"si_mm": si_mm, "magnification": mag, "aperture_mm": aperture_mm, "coc_mm": coc_mm}


def solve_aperture_dof(f_mm: float, focus_so_mm: float, test_so_mm: float, f_number: float, n_ref: float = 1.4) -> dict:
    sensor_mm = (f_mm * focus_so_mm) / (focus_so_mm - f_mm)
    res = solve_thin_lens(f_mm, test_so_mm, sensor_mm, f_number)
    res["sensor_mm"] = sensor_mm
    res["rel_flux"] = (n_ref / f_number) ** 2
    return res


def check_article(data: dict) -> list[str]:
    errs: list[str] = []
    for sec in data.get("sections", []):
        fig = sec.get("figure", {})
        fid = fig.get("id", "?")
        stage = fig.get("stage_kind")
        pin_pts = []
        for pr in fig.get("presets", []):
            pid = pr.get("id", "?")
            p = pr.get("params", {})
            exp = pr.get("expect", {})
            if stage == "pinhole":
                actual = solve_pinhole(p["so_mm"], p["si_mm"], p["d_mm"])
                pin_pts.append((p["d_mm"], actual))
            elif stage == "thin-lens":
                actual = solve_thin_lens(p["f_mm"], p["so_mm"], p["sensor_mm"], p["f_number"])
            elif stage == "aperture-dof":
                actual = solve_aperture_dof(p["f_mm"], p["focus_so_mm"], p["test_so_mm"], p["f_number"])
            else:
                actual = {}
            for k, v in exp.items():
                if k in actual and abs(actual[k] - float(v)) > 0.05:
                    errs.append(f"figure {fid}.preset {pid}: {k} expected {v}, optics gives {actual[k]:.4f}")
        if stage == "pinhole":
            pin_pts.sort(key=lambda x: x[0])
            for (d1, r1), (d2, r2) in zip(pin_pts, pin_pts[1:]):
                if d2 > d1 and not (r2["blur_mm"] > r1["blur_mm"] and r2["rel_flux"] > r1["rel_flux"]):
                    errs.append(f"figure {fid}: pinhole trade-off violated between d={d1} and d={d2}")
    return errs


def main() -> int:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps({"errors": check_article(data)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
