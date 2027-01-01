"""Validate a virtual-lab-workbench JSON spec, solve ideal RLC AC steady-state, and audit lab notebooks."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ALLOWED_VAR_ROLES = {"independent", "control", "measured"}


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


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


def validate_lab(spec: object) -> dict:
    errors: list[str] = []
    if not isinstance(spec, dict):
        return {"errors": ["lab spec must be a JSON object"], "summary": {}}

    if type(spec.get("schema")) is not int or spec["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")

    for k in ("id", "title", "subtitle"):
        if not _prose(spec.get(k)):
            errors.append(f"missing non-empty '{k}'")

    for lk in ("model_assumptions", "model_boundaries"):
        arr = spec.get(lk)
        if not isinstance(arr, list) or not [x for x in arr if _prose(x)]:
            errors.append(f"{lk} must be a non-empty list")

    pred = spec.get("prelab_prediction")
    if not isinstance(pred, dict) or not _prose(pred.get("prompt")):
        errors.append("prelab_prediction must include a prompt")
    elif not isinstance(pred.get("options"), list) or len(pred["options"]) < 2:
        errors.append("prelab_prediction.options must contain at least 2 choices")

    variables = spec.get("variables")
    var_ids: set[str] = set()
    var_roles: dict[str, str] = {}
    if not isinstance(variables, list) or not variables:
        errors.append("variables must be a non-empty list")
        variables = []
    for i, v in enumerate(variables):
        if not isinstance(v, dict) or not _prose(v.get("id")) or not _prose(v.get("label")):
            errors.append(f"variables[{i}]: missing id or label")
            continue
        vid = v["id"]
        role = v.get("role")
        if vid in var_ids:
            errors.append(f"duplicate variable id: {vid}")
        if role not in ALLOWED_VAR_ROLES:
            errors.append(f"variable {vid}: invalid role '{role}'")
        var_ids.add(vid)
        var_roles[vid] = str(role)

    tasks = spec.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        errors.append("tasks must be a non-empty list")
        tasks = []
    task_ids: set[str] = set()
    for i, t in enumerate(tasks):
        if not isinstance(t, dict) or not _prose(t.get("id")) or not _prose(t.get("title")):
            errors.append(f"tasks[{i}]: missing id or title")
            continue
        tid = t["id"]
        if tid in task_ids:
            errors.append(f"duplicate task id: {tid}")
        task_ids.add(tid)
        if type(t.get("min_trials")) is not int or t["min_trials"] < 2:
            errors.append(f"task {tid}: min_trials must be integer >= 2")
        vv = t.get("varied_variable")
        if vv not in var_ids:
            errors.append(f"task {tid}: unknown varied_variable '{vv}'")
        hc = t.get("held_constants")
        if not isinstance(hc, list) or not hc:
            errors.append(f"task {tid}: held_constants must be non-empty")
        else:
            for c in hc:
                if c not in var_ids:
                    errors.append(f"task {tid}: unknown held_constant '{c}'")
                if c == vv:
                    errors.append(f"task {tid}: variable '{c}' cannot be both varied and held constant")
        if not _prose(t.get("target_metric")):
            errors.append(f"task {tid}: missing target_metric")
        tol = t.get("tolerance")
        if not _is_num(tol) or float(tol) <= 0:
            errors.append(f"task {tid}: tolerance must be a positive number")

    defaults = spec.get("defaults")
    if not isinstance(defaults, dict):
        errors.append("defaults object missing")
    else:
        for req in ("v_source", "f_hz", "r_ohm", "l_mh", "c_uf"):
            if not _is_num(defaults.get(req)) or float(defaults[req]) <= 0:
                errors.append(f"defaults.{req} must be positive")

    return {
        "errors": errors,
        "summary": {
            "variable_count": len(var_ids),
            "task_count": len(task_ids),
            "independent_vars": [k for k, r in var_roles.items() if r == "independent"],
            "control_vars": [k for k, r in var_roles.items() if r == "control"],
        },
    }


def audit_notebook(spec: dict, trials: list[dict]) -> dict:
    """Audit logged trials for controlled-variable discipline and resonance straddling."""
    errs = validate_lab(spec)["errors"]
    if errs:
        raise ValueError("Invalid lab spec: " + "; ".join(errs))

    task = spec["tasks"][0]
    held = task["held_constants"]
    min_trials = task["min_trials"]
    findings: list[str] = []

    if len(trials) < min_trials:
        return {
            "status": "insufficient_trials",
            "controlled": True,
            "confounded_vars": [],
            "straddles_f0": False,
            "voltage_magnified": False,
            "findings": [f"已记录 {len(trials)} 组数据，至少需要 {min_trials} 组才能完成谐振审计。"],
        }

    confounded_vars: list[str] = []
    for cv in held:
        vals = {round(float(tr[cv]), 6) for tr in trials if cv in tr and _is_num(tr[cv])}
        if len(vals) > 1:
            confounded_vars.append(cv)

    controlled = len(confounded_vars) == 0
    if not controlled:
        findings.append(f"控制变量被中途改动（存在混淆）：{', '.join(confounded_vars)}。")

    ref = trials[0]
    base_sol = solve_rlc(
        float(ref["f_hz"]), float(ref["r_ohm"]), float(ref["l_mh"]), float(ref["c_uf"]), float(spec["defaults"]["v_source"])
    )
    f0 = base_sol["f0_hz"]
    freqs = [float(tr["f_hz"]) for tr in trials if _is_num(tr.get("f_hz"))]
    below = any(f < f0 for f in freqs)
    above = any(f > f0 for f in freqs)
    straddles = below and above
    if not straddles:
        findings.append(f"采样频率尚未同时覆盖谐振频率 f₀ ≈ {f0:.1f} Hz 两侧。")

    peak_tr = max(trials, key=lambda tr: float(tr.get("i_ma", 0.0)))
    v_source = float(spec["defaults"]["v_source"])
    voltage_mag = any(float(tr.get("v_l", 0.0)) > v_source or float(tr.get("v_c", 0.0)) > v_source for tr in trials)
    if not voltage_mag:
        findings.append("尚未观察到谐振附近电感/电容压降高于电源电压的现象（V_L > V_s）。")

    if controlled and straddles and voltage_mag:
        status = "pass"
        findings.append(
            f"控制变量合规，已跨 f₀={f0:.1f} Hz 采样，实测最大电流出现在 {float(peak_tr['f_hz']):.1f} Hz。"
        )
    elif not controlled:
        status = "confounded"
    else:
        status = "incomplete_coverage"

    return {
        "status": status,
        "controlled": controlled,
        "confounded_vars": confounded_vars,
        "straddles_f0": straddles,
        "voltage_magnified": voltage_mag,
        "f0_theory_hz": round(f0, 2),
        "f_peak_hz": round(float(peak_tr["f_hz"]), 2),
        "i_peak_ma": round(float(peak_tr.get("i_ma", 0.0)), 2),
        "findings": findings,
    }


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("validate")
    pv.add_argument("spec", type=Path)
    ps = sub.add_parser("solve")
    ps.add_argument("f_hz", type=float)
    ps.add_argument("r_ohm", type=float)
    ps.add_argument("l_mh", type=float)
    ps.add_argument("c_uf", type=float)
    args = cli.parse_args()
    if args.cmd == "solve":
        print(json.dumps(solve_rlc(args.f_hz, args.r_ohm, args.l_mh, args.c_uf), indent=2))
        return 0
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    res = validate_lab(spec)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print(f"OK: {res['summary']['variable_count']} variables, {res['summary']['task_count']} tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
