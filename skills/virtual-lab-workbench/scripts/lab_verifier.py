"""Domain-agnostic validator and notebook auditor for virtual-lab-workbench specs."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

ALLOWED_VAR_ROLES = {"independent", "control", "measured"}
ALLOWED_CHECK_KINDS = {"straddle_value", "span_at_least", "any_gt"}


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _check_safe_rel_path(raw: object, field: str, suffix: str, base: Path | None, errors: list[str]) -> Path | None:
    if not _prose(raw):
        errors.append(f"missing non-empty '{field}'")
        return None
    s = str(raw).strip()
    p = Path(s)
    if p.is_absolute() or ".." in p.parts or "\\" in s:
        errors.append(f"{field} must be a safe relative path without '..': {s}")
        return None
    if not s.endswith(suffix):
        errors.append(f"{field} must end with '{suffix}': {s}")
        return None
    if base is None:
        return None
    base_res = base.resolve()
    full = (base_res / p).resolve()
    try:
        full.relative_to(base_res)
    except ValueError:
        errors.append(f"{field} escapes base directory: {s}")
        return None
    if not full.is_file():
        errors.append(f"{field} not found: {s}")
        return None
    return full


def run_model_script(model_path: Path, params: dict) -> dict:
    """Invoke a local Python model script with JSON params and parse its JSON output."""
    proc = subprocess.run(
        [sys.executable, str(model_path), json.dumps(params, ensure_ascii=False)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"model_script failed ({proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}")
    data = json.loads(proc.stdout)
    if not isinstance(data, dict):
        raise ValueError("model_script must print a JSON object")
    return data


def validate_lab(spec: object, base: Path | None = None) -> dict:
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

    _check_safe_rel_path(spec.get("bench_script"), "bench_script", ".js", base, errors)
    if spec.get("model_script") is not None:
        _check_safe_rel_path(spec.get("model_script"), "model_script", ".py", base, errors)

    pred = spec.get("prelab_prediction")
    if not isinstance(pred, dict) or not _prose(pred.get("prompt")):
        errors.append("prelab_prediction must include a prompt")
    else:
        opts = pred.get("options")
        if not isinstance(opts, list) or len(opts) < 2:
            errors.append("prelab_prediction.options must contain at least 2 choices")
        elif type(pred.get("answer_index")) is not int or not (0 <= pred["answer_index"] < len(opts)):
            errors.append("prelab_prediction.answer_index must be a valid option index")
        if not _prose(pred.get("explanation")):
            errors.append("prelab_prediction.explanation must be non-empty")

    variables = spec.get("variables")
    var_ids: set[str] = set()
    var_roles: dict[str, str] = {}
    var_controls: dict[str, dict] = {}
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
        ctrl = v.get("control")
        if ctrl is not None:
            if not isinstance(ctrl, dict):
                errors.append(f"variable {vid}: control must be an object")
            elif ctrl.get("kind") == "range":
                if not all(_is_num(ctrl.get(x)) for x in ("min", "max", "step")):
                    errors.append(f"variable {vid}: range control requires numeric min, max, step")
                elif float(ctrl["min"]) >= float(ctrl["max"]) or float(ctrl["step"]) <= 0:
                    errors.append(f"variable {vid}: invalid range bounds")
                else:
                    var_controls[vid] = ctrl
            elif ctrl.get("kind") == "options":
                vals = ctrl.get("values")
                if not isinstance(vals, list) or len(vals) < 1 or not all(_is_num(x) for x in vals):
                    errors.append(f"variable {vid}: options control requires non-empty numeric values list")
                else:
                    var_controls[vid] = ctrl
            else:
                errors.append(f"variable {vid}: unsupported control.kind '{ctrl.get('kind')}'")

    defaults = spec.get("defaults")
    if not isinstance(defaults, dict) or not defaults:
        errors.append("defaults object missing")
        defaults = {}
    else:
        for dk, dv in defaults.items():
            if not _is_num(dv):
                errors.append(f"defaults.{dk} must be a finite number")
        for vid, role in var_roles.items():
            if role in ("independent", "control"):
                if not _is_num(defaults.get(vid)):
                    errors.append(f"defaults.{vid} must be defined for {role} variable")
                elif vid in var_controls:
                    ctrl = var_controls[vid]
                    dv = float(defaults[vid])
                    if ctrl["kind"] == "range" and not (float(ctrl["min"]) - 1e-9 <= dv <= float(ctrl["max"]) + 1e-9):
                        errors.append(f"defaults.{vid}={dv} outside range [{ctrl['min']}, {ctrl['max']}]")
                    if ctrl["kind"] == "options" and not any(abs(dv - float(x)) < 1e-9 for x in ctrl["values"]):
                        errors.append(f"defaults.{vid}={dv} not in options {ctrl['values']}")

    plots = spec.get("plots")
    if not isinstance(plots, list) or not plots:
        errors.append("plots must be a non-empty list")
    else:
        seen_plots: set[str] = set()
        for i, pl in enumerate(plots):
            if not isinstance(pl, dict) or not _prose(pl.get("id")) or not _prose(pl.get("title")):
                errors.append(f"plots[{i}]: missing id or title")
                continue
            if pl["id"] in seen_plots:
                errors.append(f"duplicate plot id: {pl['id']}")
            seen_plots.add(pl["id"])
            if not _prose(pl.get("x_key")) or not _prose(pl.get("y_key")):
                errors.append(f"plot {pl['id']}: missing x_key or y_key")
            xr = pl.get("x_range")
            if not isinstance(xr, list) or len(xr) != 2 or not all(_is_num(x) for x in xr) or float(xr[0]) >= float(xr[1]):
                errors.append(f"plot {pl['id']}: x_range must be [min, max]")
            yr = pl.get("y_range")
            if yr != "auto" and (
                not isinstance(yr, list) or len(yr) != 2 or not all(_is_num(x) for x in yr) or float(yr[0]) >= float(yr[1])
            ):
                errors.append(f"plot {pl['id']}: y_range must be [min, max] or 'auto'")

    meters = spec.get("meters")
    if not isinstance(meters, list) or not meters:
        errors.append("meters must be a non-empty list")
    else:
        for i, mt in enumerate(meters):
            if not isinstance(mt, dict) or not _prose(mt.get("key")) or not _prose(mt.get("label")):
                errors.append(f"meters[{i}]: missing key or label")

    nb_cols = spec.get("notebook_columns")
    if not isinstance(nb_cols, list) or not nb_cols:
        errors.append("notebook_columns must be a non-empty list")
    else:
        for i, col in enumerate(nb_cols):
            if not isinstance(col, dict) or not _prose(col.get("key")) or not _prose(col.get("label")):
                errors.append(f"notebook_columns[{i}]: missing key or label")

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
        checks = t.get("coverage_checks", [])
        if not isinstance(checks, list):
            errors.append(f"task {tid}: coverage_checks must be a list")
        else:
            for j, ck in enumerate(checks):
                if not isinstance(ck, dict) or ck.get("kind") not in ALLOWED_CHECK_KINDS:
                    errors.append(f"task {tid}.coverage_checks[{j}]: invalid kind")
                    continue
                kind = ck["kind"]
                if kind == "straddle_value":
                    if not _prose(ck.get("var")) or not (_prose(ck.get("ref_key")) or _is_num(ck.get("threshold"))):
                        errors.append(f"task {tid}.coverage_checks[{j}]: straddle_value needs var and ref_key/threshold")
                elif kind == "span_at_least":
                    if not _prose(ck.get("var")) or not _is_num(ck.get("min_span")) or float(ck["min_span"]) <= 0:
                        errors.append(f"task {tid}.coverage_checks[{j}]: span_at_least needs var and positive min_span")
                elif kind == "any_gt":
                    has_var = _prose(ck.get("var")) or (isinstance(ck.get("vars"), list) and bool(ck["vars"]))
                    has_ref = _prose(ck.get("ref_key")) or _is_num(ck.get("threshold"))
                    if not (has_var and has_ref):
                        errors.append(f"task {tid}.coverage_checks[{j}]: any_gt needs var/vars and ref_key/threshold")

    return {
        "errors": errors,
        "summary": {
            "variable_count": len(var_ids),
            "task_count": len(task_ids),
            "plot_count": len(plots) if isinstance(plots, list) else 0,
            "independent_vars": [k for k, r in var_roles.items() if r == "independent"],
            "control_vars": [k for k, r in var_roles.items() if r == "control"],
        },
    }


def _resolve_ref(ck: dict, ref_sol: dict, defaults: dict) -> float | None:
    if _is_num(ck.get("threshold")):
        return float(ck["threshold"])
    rk = ck.get("ref_key")
    if isinstance(rk, str):
        if _is_num(ref_sol.get(rk)):
            return float(ref_sol[rk])
        if _is_num(defaults.get(rk)):
            return float(defaults[rk])
    return None


def audit_notebook(spec: dict, trials: list[dict], base: Path | None = None, ref_solution: dict | None = None) -> dict:
    """Audit logged trials generically for controlled-variable discipline and declared coverage checks."""
    errs = validate_lab(spec, base=base)["errors"]
    if errs:
        raise ValueError("Invalid lab spec: " + "; ".join(errs))

    task = spec["tasks"][0]
    held = task["held_constants"]
    min_trials = task["min_trials"]
    findings: list[str] = []

    varied = task["varied_variable"]
    missing = any(not isinstance(row, dict) or not all(_is_num(row.get(k)) for k in [varied, *held])
                  for row in trials)
    distinct = len({row[varied] for row in trials}) if not missing else 0
    if distinct < min_trials:
        return {
            "status": "insufficient_trials",
            "controlled": False,
            "confounded_vars": [],
            "coverage_ok": False,
            "checks_passed": [],
            "checks_failed": [],
            "ref_solution": {},
            "findings": ["缺少自变量或控制变量读数。" if missing else f"仅有 {distinct} 个不同设置，至少需要 {min_trials} 个。"],
        }

    confounded_vars: list[str] = []
    for cv in held:
        vals = {float(tr[cv]) for tr in trials if cv in tr and _is_num(tr[cv])}
        if len(vals) > 1:
            confounded_vars.append(cv)

    controlled = len(confounded_vars) == 0
    if not controlled:
        findings.append(f"控制变量被中途改动（存在混淆）：{', '.join(confounded_vars)}。")

    if ref_solution is not None:
        ref_sol = dict(ref_solution)
    elif spec.get("model_script") and base is not None:
        params = dict(spec["defaults"])
        params.update(trials[0])
        ref_sol = run_model_script(base / spec["model_script"], params)
    else:
        ref_sol = dict(trials[0])

    checks_passed: list[str] = []
    checks_failed: list[str] = []
    for ck in task.get("coverage_checks", []):
        kind = ck["kind"]
        label = ck.get("label") or kind
        if kind == "straddle_value":
            ref_v = _resolve_ref(ck, ref_sol, spec["defaults"])
            vname = ck["var"]
            vals = [float(tr[vname]) for tr in trials if _is_num(tr.get(vname))]
            ok = ref_v is not None and any(x < ref_v for x in vals) and any(x > ref_v for x in vals)
            if ok:
                checks_passed.append(label)
            else:
                checks_failed.append(label)
                if ref_v is not None:
                    findings.append(f"{label}（参考值 {ref_v:.2f} 两侧尚未同时覆盖）。")
                else:
                    findings.append(f"{label}（缺少参考值）。")
        elif kind == "span_at_least":
            vname = ck["var"]
            min_span = float(ck["min_span"])
            vals = [float(tr[vname]) for tr in trials if _is_num(tr.get(vname))]
            span = (max(vals) - min(vals)) if vals else 0.0
            if span + 1e-9 >= min_span:
                checks_passed.append(label)
            else:
                checks_failed.append(label)
                findings.append(f"{label}（当前跨度 {span:.2f}，至少需要 {min_span:.2f}）。")
        elif kind == "any_gt":
            ref_v = _resolve_ref(ck, ref_sol, spec["defaults"])
            vlist = ck["vars"] if isinstance(ck.get("vars"), list) else [ck["var"]]
            ok = ref_v is not None and any(
                _is_num(tr.get(vn)) and float(tr[vn]) > ref_v for tr in trials for vn in vlist
            )
            if ok:
                checks_passed.append(label)
            else:
                checks_failed.append(label)
                findings.append(f"{label}（未采到超过 {ref_v if ref_v is not None else '?'} 的记录点）。")

    coverage_ok = len(checks_failed) == 0
    if controlled and coverage_ok:
        status = "pass"
        findings.append("控制变量保持恒定，且已满足全部采样覆盖要求。")
    elif not controlled:
        status = "confounded"
    else:
        status = "incomplete_coverage"

    return {
        "status": status,
        "controlled": controlled,
        "confounded_vars": confounded_vars,
        "coverage_ok": coverage_ok,
        "checks_passed": checks_passed,
        "checks_failed": checks_failed,
        "ref_solution": ref_sol,
        "findings": findings,
    }


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("validate")
    pv.add_argument("spec", type=Path)
    ps = sub.add_parser("solve")
    ps.add_argument("spec", type=Path)
    ps.add_argument("params_json", nargs="?", default="{}")
    args = cli.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    base = args.spec.resolve().parent
    res = validate_lab(spec, base=base)
    if args.cmd == "solve":
        if res["errors"]:
            for e in res["errors"]:
                print("ERROR:", e, file=sys.stderr)
            return 1
        if not spec.get("model_script"):
            print("ERROR: spec does not declare model_script", file=sys.stderr)
            return 1
        params = dict(spec["defaults"])
        params.update(json.loads(args.params_json))
        print(json.dumps(run_model_script(base / spec["model_script"], params), indent=2, ensure_ascii=False))
        return 0
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print(f"OK: {res['summary']['variable_count']} variables, {res['summary']['plot_count']} plots, {res['summary']['task_count']} tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
