"""Validate a research-paper-repro study.json and execute reproduction scripts safely."""
from __future__ import annotations

import argparse
import csv
import io
import hashlib
import json
import math
import platform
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


def _check_evidence_csv(ev: dict, manifest: dict, csv_text: str) -> list[str]:
    """If a case publishes its plot rows alongside the CSV, bind them cell by cell."""
    try:
        table = list(csv.reader(io.StringIO(csv_text, newline=""), strict=True))
    except csv.Error as exc:
        return [f"evidence CSV is malformed: {exc}"]
    if (not table or len(table) < 2 or not table[0] or not all(map(_prose, table[0]))
            or len(set(table[0])) != len(table[0]) or "\r" in csv_text
            or any(len(r) != len(table[0]) for r in table[1:])):
        return ["evidence CSV requires a nonempty, rectangular table with unique headers and LF"]
    if "csv_data_rows" in manifest and (type(manifest["csv_data_rows"]) is not int
            or manifest["csv_data_rows"] != len(table) - 1):
        return ["evidence CSV row count differs from manifest"]
    if "records" not in ev and "columns" not in ev:
        return []
    records = ev.get("records")
    if (ev.get("columns") != table[0] or not isinstance(records, list)
            or len(records) != len(table) - 1):
        return ["evidence plot rows/columns differ from CSV"]
    for i, (row, cells) in enumerate(zip(records, table[1:]), start=1):
        if not isinstance(row, list) or len(row) != len(cells):
            return [f"evidence plot row {i} differs from CSV"]
        for value, cell in zip(row, cells):
            if isinstance(value, str) and value == cell:
                continue
            try:
                if type(value) is int and int(cell) == value:
                    continue
                if type(value) is float and math.isfinite(value) and float(cell) == value:
                    continue
            except ValueError:
                pass
            return [f"evidence plot row {i} differs from CSV"]
    return []


def _publication(study_dir: Path, config: object) -> tuple[dict | None, str | None]:
    if not isinstance(config, dict) or not _prose(config.get("file")):
        return None, "evidence publication requires a local file and its SHA-256"
    rel = Path(config["file"])
    path = (study_dir / rel).resolve()
    if rel.is_absolute() or ".." in rel.parts or not path.is_relative_to(study_dir) or not path.is_file():
        return None, "evidence publication path must be a file inside the study directory"
    if _sha256(path) != config.get("sha256"):
        return None, "evidence publication fingerprint mismatch"
    try:
        seal = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return None, f"invalid evidence publication: {exc}"
    if (not isinstance(seal, dict) or not isinstance(seal.get("manifest"), dict)
            or not _prose(seal["manifest"].get("interpreter")) or not _prose(seal.get("sha256_output"))):
        return None, "evidence publication requires captured manifest and output seal"
    raw_rel = config.get("output_file")
    if not _prose(raw_rel):
        return None, "evidence publication requires the original full output file"
    raw_path = (study_dir / raw_rel).resolve()
    if Path(raw_rel).is_absolute() or ".." in Path(raw_rel).parts or not raw_path.is_relative_to(study_dir) or not raw_path.is_file():
        return None, "evidence publication output path must be inside the study directory"
    if _sha256(raw_path) != config.get("output_sha256"):
        return None, "evidence publication full output fingerprint mismatch"
    try:
        captured = json.loads(raw_path.read_text(encoding="utf-8"))
        canonical = json.dumps(captured, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":"), allow_nan=False)
        ev = captured["evidence"]
    except (ValueError, OSError, KeyError, TypeError) as exc:
        return None, f"invalid evidence publication output: {exc}"
    if (ev["manifest"] != seal["manifest"]
            or hashlib.sha256(canonical.encode("utf-8")).hexdigest() != seal["sha256_output"]
            or hashlib.sha256(ev["csv"].encode("utf-8")).hexdigest() != seal["manifest"]["sha256_csv_utf8_lf"]):
        return None, "evidence publication manifest or output seal mismatch"
    if "records" not in ev or "columns" not in ev:
        return None, "evidence publication requires full CSV records and columns"
    csv_errors = _check_evidence_csv(ev, seal["manifest"], ev["csv"])
    if csv_errors:
        return None, csv_errors[0]
    return {"seal": seal, "output": captured}, None


def _compare_publication(output: dict, publication: dict, exact: bool = False) -> tuple[str | None, dict]:
    """Compare all results, never using tolerance on metadata or integer fields.

    The allowed numeric tolerance is for the unit-amplitude teaching dataset:
    5e-13 covers accumulated floating-point/libm rounding over 321 sinc terms;
    it is far below the smallest meaningful reported RMSE (~2.8e-5).
    """
    frozen = publication["output"]
    live = output["evidence"]["manifest"]
    captured = frozen["evidence"]["manifest"]
    actual_interpreter = platform.python_implementation() + " " + platform.python_version()
    stats = {"exact_numeric_replay": False, "max_abs_delta": 0., "changed_floats": 0}
    if live.get("interpreter") != actual_interpreter:
        return "live evidence interpreter does not match current execution", stats
    ignored = {"interpreter", "sha256_csv_utf8_lf"}
    if {k:v for k,v in live.items() if k not in ignored} != {k:v for k,v in captured.items() if k not in ignored}:
        return "live evidence manifest differs from published snapshot (other than interpreter/CSV hash)", stats
    def check(a, b, location):
        if type(a) is not type(b):
            return f"live evidence output differs at {location} (type)"
        if isinstance(a, dict):
            if set(a) != set(b):
                return f"live evidence output differs at {location} (keys)"
            for k in a:
                if location == "output.evidence" and k in {"csv", "manifest"}:
                    # Each CSV has already been checked against its own hash and
                    # compared cell-by-cell to its own full precision JSON rows.
                    continue
                error = check(a[k], b[k], location + "." + k)
                if error: return error
        elif isinstance(a, list):
            if len(a) != len(b):
                return f"live evidence output differs at {location} (length)"
            for i, (x, y) in enumerate(zip(a, b)):
                error = check(x, y, f"{location}[{i}]")
                if error: return error
        elif type(a) is float:
            if not math.isfinite(a) or not math.isfinite(b):
                return f"nonfinite numeric evidence at {location}"
            delta = abs(a-b)
            stats["max_abs_delta"] = max(stats["max_abs_delta"], delta)
            if delta:
                stats["changed_floats"] += 1
            if not math.isclose(a,b,rel_tol=0.,abs_tol=5e-13):
                return f"live evidence output differs beyond 5e-13 at {location}: Δ={delta:.6g}"
        elif a != b:
            return f"live evidence output differs at {location}"
        return None
    error = check(output, frozen, "output")
    if error:
        return error, stats
    # A different representation of -0.0, exponent formatting, etc. also
    # fails exact replay; portable mode still validates the underlying values.
    recorded = {**output, "evidence": {**output["evidence"], "manifest": captured}}
    canonical = json.dumps(recorded, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    stats["exact_numeric_replay"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest() == publication["seal"]["sha256_output"]
    if exact and not stats["exact_numeric_replay"]:
        return "live evidence output differs from published snapshot in exact replay", stats
    return None, stats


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


def validate_study(study: object, base: Path, run_code: bool = True, exact_publication: bool = False) -> dict:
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

    if isinstance(lab_cfg, dict) and lab_cfg.get("layout") == "evidence-first":
        if not lab_cfg.get("widget_script"):
            errors.append("evidence-first requires a local widget_script")
        publication = None
        if "publication" in lab_cfg:
            publication, message = _publication(base_resolved, lab_cfg["publication"])
            if message:
                errors.append(message)
        if runs:
            # This layout publishes one dataset. Do not silently attach the first
            # script to claims / checks actually backed by another script.
            if len({r["script"] for r in runs.values()}) != 1:
                errors.append("evidence-first requires one shared experiment script")
            run = next(iter(runs.values()))
            ev = run["output"].get("evidence")
            if not isinstance(ev, dict):
                errors.append("missing evidence dataset")
            else:
                manifest = ev.get("manifest")
                csv_text = ev.get("csv")
                if (not isinstance(manifest, dict) or not isinstance(csv_text, str)
                        or manifest.get("sha256_csv_utf8_lf") != hashlib.sha256(csv_text.encode()).hexdigest()
                        or manifest.get("sha256_script") != run["sha256"]):
                    errors.append("evidence manifest: dataset or script fingerprint mismatch")
                else:
                    errors.extend(_check_evidence_csv(ev, manifest, csv_text))
                    if publication is not None:
                        message, parity = _compare_publication(run["output"], publication, exact_publication)
                        if message:
                            errors.append(message)
                        else:
                            # Never change the live run output or its environment.
                            run["publication"] = publication
                            run["publication_parity"] = parity
                labels, rows = ev.get("summary_labels"), ev.get("summary")
                if (not isinstance(labels, list) or not labels or not all(map(_prose, labels))
                        or not isinstance(rows, list) or not rows or
                        any(not isinstance(row, list) or len(row) != len(labels) for row in rows)):
                    errors.append("evidence summary requires labeled, rectangular rows")
                elif "summary_metric_keys" in ev:
                    # Check the public paper table, not just the separate acceptance table.
                    keys, metrics = ev["summary_metric_keys"], run["output"]["metrics"]
                    if (not isinstance(keys, list) or len(keys) != len(rows)
                            or any(not isinstance(ks, list) or len(ks) != len(labels) for ks in keys)):
                        errors.append("evidence summary metric keys must match the summary shape")
                    elif any(not isinstance(key, str) or not _is_num(metrics.get(key)) or
                             not _is_num(value) or value != metrics[key]
                             for row, ks in zip(rows, keys) for value, key in zip(row, ks) if key is not None):
                        errors.append("evidence summary value differs from its metric")

    return {"errors": errors, "runs": runs}


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("--no-run", action="store_true")
    cli.add_argument("--exact-publication", action="store_true", help="Require exact raw numeric replay, not portable per-field tolerance")
    args = cli.parse_args()
    study = json.loads(args.study.read_text(encoding="utf-8"))
    res = validate_study(study, args.study.parent, run_code=not args.no_run, exact_publication=args.exact_publication)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print(f"OK: {len(study['claims'])} claims, {len(res['runs'])} verified runs")
    for run in res["runs"].values():
        if "publication" in run:
            live = run["output"]["evidence"]["manifest"]["interpreter"]
            recorded = run["publication"]["seal"]["manifest"]["interpreter"]
            parity = run["publication_parity"]
            mode = "exact numeric replay" if parity["exact_numeric_replay"] else "portable agreement (not bit-exact replay)"
            print(f"Live execution: {live}; published snapshot from {recorded}; {mode}; "
                  f"{parity['changed_floats']} changed floating values, max absolute Δ={parity['max_abs_delta']:.6g}; "
                  f"live CSV SHA-256={run['output']['evidence']['manifest']['sha256_csv_utf8_lf']}")
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
