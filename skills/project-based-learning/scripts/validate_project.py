"""Validate a project-based-learning project.json and run acceptance tests on starter & reference."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import deque
from pathlib import Path


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_script(base: Path, rel: object, label: str) -> tuple[Path | None, str | None]:
    if not _prose(rel):
        return None, f"missing {label}"
    p = Path(str(rel))
    if p.is_absolute() or ".." in p.parts:
        return None, f"{label} must be relative inside project directory: {rel}"
    full = (base / p).resolve()
    if not full.is_relative_to(base):
        return None, f"{label} escapes project directory: {rel}"
    if not full.is_file():
        return None, f"{label} not found: {rel}"
    return full, None


def _check_dag(milestones: list[dict]) -> list[str]:
    ids = [m["id"] for m in milestones]
    id_set = set(ids)
    indeg = {mid: 0 for mid in ids}
    children: dict[str, list[str]] = {mid: [] for mid in ids}
    for m in milestones:
        for pre in m.get("prerequisites", []):
            if pre in id_set:
                children[pre].append(m["id"])
                indeg[m["id"]] += 1
    q = deque(sorted(mid for mid, d in indeg.items() if d == 0))
    seen: list[str] = []
    while q:
        u = q.popleft()
        seen.append(u)
        for v in sorted(children[u]):
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return [mid for mid in ids if mid not in set(seen)]


def comparable_checks(starter, reference):
    def ids(rows):
        if not isinstance(rows, list) or not rows:
            return None
        seen = {}
        for row in rows:
            if (not isinstance(row, dict) or not _prose(row.get("id"))
                    or row["id"] in seen or type(row.get("passed")) is not bool):
                return None
            if not _prose(row.get("threshold")):
                return None
            seen[row["id"]] = (row["threshold"], row.get("milestone"))
        return seen
    baseline = ids(starter)
    return bool(baseline) and baseline == ids(reference)


def validate_project(spec: object, base: Path, run_code: bool = True) -> dict:
    errors: list[str] = []
    run_data: dict = {}
    base_res = base.resolve()

    if not isinstance(spec, dict):
        return {"errors": ["project spec must be a JSON object"], "run": {}}
    if type(spec.get("schema")) is not int or spec["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")
    for k in ("id", "title", "subtitle", "brief", "scope_note"):
        if not _prose(spec.get(k)):
            errors.append(f"missing non-empty '{k}'")
    if not isinstance(spec.get("constraints"), list) or not [c for c in spec["constraints"] if _prose(c)]:
        errors.append("constraints must be a non-empty list")

    # Scripts safety check
    p_start, e_s = _safe_script(base_res, spec.get("starter_script"), "starter_script")
    p_ref, e_r = _safe_script(base_res, spec.get("reference_script"), "reference_script")
    p_acc, e_a = _safe_script(base_res, spec.get("acceptance_script"), "acceptance_script")
    for e in (e_s, e_r, e_a):
        if e:
            errors.append(e)
    sandbox_cfg = spec.get("sandbox")
    if sandbox_cfg is not None:
        if not isinstance(sandbox_cfg, dict):
            errors.append("sandbox must be an object when provided")
        elif sandbox_cfg.get("widget_script") is not None:
            _, e_w = _safe_script(base_res, sandbox_cfg.get("widget_script"), "sandbox.widget_script")
            if e_w:
                errors.append(e_w)

    # Milestones DAG check
    milestones = spec.get("milestones")
    ms_ids: set[str] = set()
    valid_ms: list[dict] = []
    if not isinstance(milestones, list) or not milestones:
        errors.append("milestones must be a non-empty list")
        milestones = []
    for i, m in enumerate(milestones):
        if not isinstance(m, dict) or not _prose(m.get("id")) or not _prose(m.get("title")):
            errors.append(f"milestones[{i}]: missing id or title")
            continue
        mid = m["id"]
        if mid in ms_ids:
            errors.append(f"duplicate milestone id: {mid}")
        ms_ids.add(mid)
        valid_ms.append(m)
    for m in valid_ms:
        for pre in m.get("prerequisites", []):
            if pre == m["id"] or pre not in ms_ids:
                errors.append(f"milestone {m['id']}: invalid prerequisite '{pre}'")
    cyclic = _check_dag(valid_ms)
    if cyclic:
        errors.append(f"milestone DAG cycle detected: {', '.join(cyclic)}")

    # ADRs check
    adrs = spec.get("design_decisions")
    if not isinstance(adrs, list) or not adrs:
        errors.append("design_decisions must be a non-empty list")
    else:
        for i, a in enumerate(adrs):
            opts = a.get("options") if isinstance(a, dict) else None
            if not isinstance(opts, list) or len(opts) < 2:
                errors.append(f"design_decisions[{i}]: must include at least 2 concrete options")

    # Rubric check
    rubric = spec.get("rubric")
    total_weight = 0
    rubric_check_refs: list[tuple[str, str]] = []
    if not isinstance(rubric, list) or not rubric:
        errors.append("rubric must be a non-empty list")
    else:
        for i, r in enumerate(rubric):
            if not isinstance(r, dict) or not _prose(r.get("id")) or not _prose(r.get("label")):
                errors.append(f"rubric[{i}]: missing id or label")
                continue
            w = r.get("weight")
            if type(w) is not int or w <= 0:
                errors.append(f"rubric {r['id']}: weight must be positive integer")
            else:
                total_weight += w
            ev = r.get("evidence_source")
            if ev == "automated":
                cids = r.get("check_ids")
                if not isinstance(cids, list) or not cids:
                    errors.append(f"rubric {r['id']}: automated item must cite check_ids")
                else:
                    for cid in cids:
                        rubric_check_refs.append((r["id"], str(cid)))
            elif ev == "self_reported":
                pass
            else:
                errors.append(f"rubric {r['id']}: invalid evidence_source '{ev}'")
        if total_weight != 100:
            errors.append(f"rubric weights must sum to 100, got {total_weight}")

    # Run acceptance suite on starter and reference
    if run_code and p_acc and p_start and p_ref and not any(e for e in (e_s, e_r, e_a)):
        try:
            proc = subprocess.run(
                [sys.executable, str(p_acc)],
                cwd=str(p_acc.parent),
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if proc.returncode != 0:
                errors.append(f"acceptance_script exited {proc.returncode}: {proc.stderr.strip()[:240]}")
            else:
                data = json.loads(proc.stdout)
                st_checks = data.get("starter", {}).get("checks", [])
                rf_checks = data.get("reference", {}).get("checks", [])
                if not comparable_checks(st_checks, rf_checks):
                    return {"errors": errors + ["starter/reference need matching unique checks and boolean results"], "run": {}}
                for role, path in (("starter", p_start), ("reference", p_ref)):
                    evidence = data[role]
                    for key, expected in (("impl_sha256", _sha256(path)), ("evaluator_sha256", _sha256(p_acc))):
                        if key in evidence and evidence[key] != expected:
                            errors.append(f"{role}: {key} evidence mismatch")
                rf_ids = {c["id"] for c in rf_checks}

                # Check starter non-triviality: passes >=1 baseline, fails >=1 core
                if not any(c["passed"] for c in st_checks):
                    errors.append("starter must pass at least 1 baseline check")
                if all(c["passed"] for c in st_checks):
                    errors.append("starter must fail at least 1 core check (project must be non-trivial)")
                # Check reference passes 100%
                failed_ref = [c["id"] for c in rf_checks if not c["passed"]]
                if failed_ref:
                    errors.append(f"reference failed automated checks: {', '.join(failed_ref)}")
                # Check all rubric & milestone check_ids exist
                for rid, cid in rubric_check_refs:
                    if cid not in rf_ids:
                        errors.append(f"rubric {rid}: unknown check_id '{cid}'")
                for m in valid_ms:
                    for cid in m.get("acceptance_checks", []):
                        if cid not in rf_ids:
                            errors.append(f"milestone {m['id']}: unknown check_id '{cid}'")

                run_data = {
                    "signal": data.get("signal", {}),
                    "starter": data.get("starter", {}),
                    "reference": data.get("reference", {}),
                    "sha256": {
                        spec["starter_script"]: _sha256(p_start),
                        spec["reference_script"]: _sha256(p_ref),
                        spec["acceptance_script"]: _sha256(p_acc),
                    },
                }
        except subprocess.TimeoutExpired:
            errors.append("acceptance_script timed out after 15s")
        except json.JSONDecodeError as exc:
            errors.append(f"acceptance_script output is not valid JSON: {exc}")

    return {"errors": errors, "run": run_data}


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("--no-run", action="store_true")
    args = cli.parse_args()
    spec = json.loads(args.project.read_text(encoding="utf-8"))
    res = validate_project(spec, args.project.parent, run_code=not args.no_run)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    st = res["run"].get("starter", {}).get("checks", [])
    rf = res["run"].get("reference", {}).get("checks", [])
    print(
        f"OK: {len(spec['milestones'])} milestones, starter {sum(c['passed'] for c in st)}/{len(st)}, "
        f"reference {sum(c['passed'] for c in rf)}/{len(rf)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
