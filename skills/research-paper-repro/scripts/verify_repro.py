"""Validate a research-paper-repro study.json and execute reproduction scripts safely."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_assertions(metrics: dict, checks: list[dict], label: str) -> list[str]:
    errs: list[str] = []
    for i, c in enumerate(checks):
        metric = c.get("metric")
        kind = c.get("kind")
        if metric not in metrics or not _is_num(metrics[metric]):
            errs.append(f"{label}.checks[{i}]: missing numeric metric '{metric}'")
            continue
        actual = float(metrics[metric])
        if kind == "match":
            exp = c.get("expected")
            tol = c.get("tolerance", 1e-6)
            if not _is_num(exp) or not _is_num(tol) or tol < 0:
                errs.append(f"{label}.checks[{i}]: invalid expected/tolerance")
            elif abs(actual - float(exp)) > float(tol):
                errs.append(
                    f"{label}.checks[{i}]: {metric}={actual:.6g} != expected {float(exp):.6g} (tol={tol})"
                )
        elif kind == "bound_lt":
            thr = c.get("threshold")
            if not _is_num(thr):
                errs.append(f"{label}.checks[{i}]: invalid threshold")
            elif not (actual < float(thr)):
                errs.append(f"{label}.checks[{i}]: {metric}={actual:.6g} is not < {float(thr):.6g}")
        elif kind == "bound_gt":
            thr = c.get("threshold")
            if not _is_num(thr):
                errs.append(f"{label}.checks[{i}]: invalid threshold")
            elif not (actual > float(thr)):
                errs.append(f"{label}.checks[{i}]: {metric}={actual:.6g} is not > {float(thr):.6g}")
        else:
            errs.append(f"{label}.checks[{i}]: unknown check kind '{kind}'")
    return errs


def validate_study(study: object, base: Path, run_code: bool = True) -> dict:
    errors: list[str] = []
    runs: dict[str, dict] = {}
    base_resolved = base.resolve()

    if not isinstance(study, dict):
        return {"errors": ["study must be a JSON object"], "runs": {}}
    if type(study.get("schema")) is not int or study["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")
    paper = study.get("paper")
    if not isinstance(paper, dict) or not all(_prose(paper.get(k)) for k in ("title", "authors", "venue_year")):
        errors.append("paper must include title, authors, venue_year")

    symbols = study.get("symbols")
    if not isinstance(symbols, list) or not symbols:
        errors.append("symbols must be a non-empty list")

    experiments = study.get("experiments")
    if not isinstance(experiments, list) or not experiments:
        errors.append("experiments must be a non-empty list")
        experiments = []

    counterexamples = study.get("counterexamples")
    if not isinstance(counterexamples, list) or not counterexamples:
        errors.append("counterexamples must include at least 1 runnable counterexample")
        counterexamples = []

    all_ids: set[str] = set()
    script_cache: dict[Path, dict] = {}

    def execute_entry(entry: dict, label: str) -> None:
        if not isinstance(entry, dict) or not _prose(entry.get("id")):
            errors.append(f"{label}: missing id")
            return
        eid = entry["id"]
        if eid in all_ids:
            errors.append(f"duplicate experiment/counterexample id: {eid}")
        all_ids.add(eid)
        rel = entry.get("script")
        if not _prose(rel):
            errors.append(f"{eid}: missing script path")
            return
        p = Path(rel)
        if p.is_absolute() or ".." in p.parts:
            errors.append(f"{eid}: script path must be relative inside study directory: {rel}")
            return
        full = (base_resolved / p).resolve()
        if not full.is_relative_to(base_resolved):
            errors.append(f"{eid}: script path escapes study directory: {rel}")
            return
        if not full.is_file():
            errors.append(f"{eid}: script not found: {rel}")
            return
        checks = entry.get("checks")
        if not isinstance(checks, list) or not checks:
            errors.append(f"{eid}: must include at least 1 numeric check")
            return
        if not run_code:
            return
        if full not in script_cache:
            try:
                proc = subprocess.run(
                    [sys.executable, str(full)],
                    cwd=str(full.parent),
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                errors.append(f"{eid}: script timed out after 15s")
                return
            if proc.returncode != 0:
                errors.append(f"{eid}: script exited {proc.returncode}: {proc.stderr.strip()[:240]}")
                return
            try:
                data = json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                errors.append(f"{eid}: script stdout is not valid JSON: {exc}")
                return
            if not isinstance(data, dict) or not isinstance(data.get("metrics"), dict):
                errors.append(f"{eid}: JSON output must contain a 'metrics' object")
                return
            script_cache[full] = {"sha256": _sha256(full), "output": data}
        cached = script_cache[full]
        runs[eid] = {"script": rel, "sha256": cached["sha256"], "output": cached["output"]}
        errors.extend(_check_assertions(cached["output"]["metrics"], checks, eid))

    for i, exp in enumerate(experiments):
        execute_entry(exp, f"experiments[{i}]")
    experiment_ids = all_ids.copy()
    for i, cx in enumerate(counterexamples):
        if not _prose(cx.get("violated_assumption") if isinstance(cx, dict) else None):
            errors.append(f"counterexamples[{i}]: missing violated_assumption")
        execute_entry(cx, f"counterexamples[{i}]")

    counterexample_ids = all_ids - experiment_ids
    claims = study.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("claims must be a non-empty list")
    else:
        for i, cl in enumerate(claims):
            if not isinstance(cl, dict) or not _prose(cl.get("id")) or not _prose(cl.get("statement")):
                errors.append(f"claims[{i}]: missing id or statement")
                continue
            cid = cl["id"]
            if not _prose(cl.get("paper_locator")):
                errors.append(f"claim {cid}: missing paper_locator")
            if not isinstance(cl.get("assumptions"), list) or not cl["assumptions"]:
                errors.append(f"claim {cid}: missing assumptions")
            st = cl.get("status")
            if st == "reproduced":
                kind = cl.get("evidence_kind", "experiment")
                if kind not in ("experiment", "counterexample"):
                    errors.append(f"claim {cid}: invalid evidence_kind")
                    continue
                allowed = counterexample_ids if kind == "counterexample" else experiment_ids
                refs = cl.get("experiments")
                if not isinstance(refs, list) or not refs:
                    errors.append(f"claim {cid}: reproduced claim must cite experiment IDs")
                else:
                    for r in refs:
                        if not _prose(r) or r not in all_ids:
                            errors.append(f"claim {cid}: unknown experiment id '{r}'")
                        elif r not in allowed:
                            errors.append(f"claim {cid}: expected {kind} evidence, got '{r}'")
            elif st == "gap":
                if not _prose(cl.get("gap_reason")):
                    errors.append(f"claim {cid}: gap claim must include gap_reason")
            elif st == "claimed_only":
                pass
            else:
                errors.append(f"claim {cid}: invalid status '{st}'")

    checks_q = study.get("comprehension_checks")
    if not isinstance(checks_q, list) or not checks_q:
        errors.append("comprehension_checks must be a non-empty list")

    else:
        for i, question in enumerate(checks_q):
            if not isinstance(question, dict) or not all(_prose(question.get(k)) for k in ("prompt", "explanation")):
                errors.append(f"comprehension_checks[{i}]: missing prompt or explanation")
                continue
            options = question.get("options")
            answer = question.get("answer_index")
            if (not isinstance(options, list) or len(options) < 2 or not all(map(_prose, options))
                    or len(set(o.strip() for o in options)) != len(options)):
                errors.append(f"comprehension_checks[{i}]: distinct options required")
            elif type(answer) is not int or not 0 <= answer < len(options):
                errors.append(f"comprehension_checks[{i}]: invalid answer_index")

    lab_cfg = study.get("interactive_lab")
    if lab_cfg is not None:
        if not isinstance(lab_cfg, dict):
            errors.append("interactive_lab must be an object when provided")
        elif lab_cfg.get("widget_script") is not None:
            wrel = lab_cfg.get("widget_script")
            if not _prose(wrel):
                errors.append("interactive_lab.widget_script must be a non-empty relative path")
            else:
                wp = Path(str(wrel))
                if wp.is_absolute() or ".." in wp.parts:
                    errors.append(f"interactive_lab.widget_script must be relative inside study directory: {wrel}")
                else:
                    wfull = (base_resolved / wp).resolve()
                    if not wfull.is_relative_to(base_resolved):
                        errors.append(f"interactive_lab.widget_script escapes study directory: {wrel}")
                    elif not wfull.is_file():
                        errors.append(f"interactive_lab.widget_script not found: {wrel}")

    return {"errors": errors, "runs": runs}


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("--no-run", action="store_true")
    args = cli.parse_args()
    study = json.loads(args.study.read_text(encoding="utf-8"))
    res = validate_study(study, args.study.parent, run_code=not args.no_run)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print(f"OK: {len(study['claims'])} claims, {len(res['runs'])} verified runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
