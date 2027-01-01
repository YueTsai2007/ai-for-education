"""Ideal sinusoidal steady-state phasor solver for a series RLC circuit."""
from __future__ import annotations

import json
import math
import sys


def solve_rlc(f_hz: float, r_ohm: float, l_mh: float, c_uf: float, v_source: float = 5.0) -> dict:
    """Exact sinusoidal steady-state phasor solution for a series RLC circuit."""
    if f_hz <= 0 or r_ohm <= 0 or l_mh <= 0 or c_uf <= 0 or v_source <= 0:
        raise ValueError("All RLC parameters must be strictly positive")
    l_h = l_mh * 1e-3
    c_f = c_uf * 1e-6
    omega = 2.0 * math.pi * f_hz
    xl = omega * l_h
    xc = 1.0 / (omega * c_f)
    x_net = xl - xc
    z = math.hypot(r_ohm, x_net)
    phi_rad = math.atan2(x_net, r_ohm)  # + means inductive (current lags source voltage)
    phi_deg = math.degrees(phi_rad)
    i_amp = v_source / z
    i_ma = i_amp * 1000.0
    v_r = i_amp * r_ohm
    v_l = i_amp * xl
    v_c = i_amp * xc
    v_lc = i_amp * abs(x_net)
    f0_hz = 1.0 / (2.0 * math.pi * math.sqrt(l_h * c_f))
    q_factor = (1.0 / r_ohm) * math.sqrt(l_h / c_f)
    bw_hz = r_ohm / (2.0 * math.pi * l_h)
    return {
        "f_hz": f_hz,
        "r_ohm": r_ohm,
        "l_mh": l_mh,
        "c_uf": c_uf,
        "v_source": v_source,
        "xl_ohm": xl,
        "xc_ohm": xc,
        "z_ohm": z,
        "phi_deg": phi_deg,
        "i_ma": i_ma,
        "v_r": v_r,
        "v_l": v_l,
        "v_c": v_c,
        "v_lc": v_lc,
        "f0_hz": f0_hz,
        "q_factor": q_factor,
        "bw_hz": bw_hz,
    }


def main() -> int:
    params = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    res = solve_rlc(
        float(params["f_hz"]),
        float(params["r_ohm"]),
        float(params["l_mh"]),
        float(params["c_uf"]),
        float(params.get("v_source", 5.0)),
    )
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
