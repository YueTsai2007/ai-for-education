"""Validate a release evidence ledger, not the truth of its recorded findings."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

CHECKS = ("scope", "pedagogy", "science", "assessment", "visual",
          "interaction", "packaging", "regression")
NA_ALLOWED = {"assessment", "interaction"}
REGRESSION_CASES = ("scope-coverage", "content-consistency", "math-model",
                    "figure-labels", "layout-states", "navigation-interaction",
                    "assessment-feedback", "print-offline-delivery")
CASE_NA_ALLOWED = {"math-model", "figure-labels", "assessment-feedback"}
SHA = re.compile(r"[a-f0-9]{64}\Z")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for piece in iter(lambda: f.read(65536), b""):
            h.update(piece)
    return h.hexdigest()


def validate(record: object, base: Path) -> list[str]:
    errors: list[str] = []
    base = base.resolve()
    def require(condition: bool, message: str) -> bool:
        if not condition:
            errors.append(message)
        return condition

    def prose(value: object) -> bool:
        return isinstance(value, str) and bool(value.strip())

    def file_ref(ref: object, label: str) -> tuple[Path | None, str | None]:
        if not require(isinstance(ref, dict), label + ": file ref must be an object"):
            return None, None
        name, claimed = ref.get("path"), ref.get("sha256")
        if not (require(prose(name), label + ": missing file path") and
                require(isinstance(claimed, str) and bool(SHA.fullmatch(claimed)), label + ": invalid sha256")):
            return None, None
        rel = Path(name)
        if not require(not rel.is_absolute() and ".." not in rel.parts, label + ": use a local relative path"):
            return None, None
        path = (base / rel).resolve()
        if not require(path.is_relative_to(base), label + ": path escapes ledger folder"):
            return None, None
        try:
            if not require(path.is_file() and path.stat().st_size > 0, label + ": missing/empty evidence file"):
                return None, None
            actual = digest(path)
        except OSError as exc:
            errors.append(f"{label}: cannot read file: {exc}")
            return None, None
        require(actual == claimed, label + ": file sha256 mismatch")
        return path, actual

    def evidence(value: object, label: str, artifact: Path | None) -> None:
        if not require(isinstance(value, list) and bool(value), label + ": no evidence"):
            return
        for i, item in enumerate(value):
            path, _ = file_ref(item, f"{label}.evidence[{i}]")
            require(path is None or path != artifact, label + ": the course file alone is not review evidence")

    def fields(row: dict, names: tuple[str, ...], label: str) -> None:
        for name in names:
            require(prose(row.get(name)), f"{label}: missing {name}")

    if not require(isinstance(record, dict), "ledger must be an object"):
        return errors
    require(type(record.get("schema")) is int and record["schema"] == 1, "unsupported schema")
    require(record.get("review_mode") in ("independent", "separate-pass"), "missing/invalid review_mode")
    artifact, actual = file_ref(record.get("artifact"), "artifact")
    if artifact is not None:
        require(artifact.suffix.lower() in (".html", ".htm"), "artifact must be the delivery HTML")
    limitations = record.get("limitations")
    require(isinstance(limitations, list) and all(prose(x) for x in limitations), "limitations must be a list of actual notes (or [])")

    rows = record.get("checks")
    seen: set[str] = set()
    if require(isinstance(rows, list), "checks must be an array"):
        for i, row in enumerate(rows):
            label = f"check[{i}]"
            if not require(isinstance(row, dict), label + ": invalid check"):
                continue
            key = row.get("id")
            if not require(isinstance(key, str) and key in CHECKS, label + ": unknown id"):
                continue
            label = key
            require(key not in seen, key + ": duplicate check")
            seen.add(key)
            fields(row, ("reviewer", "method", "coverage", "observation"), label)
            require(actual is not None and row.get("artifact_sha256") == actual, label + ": stale/missing candidate binding")
            status = row.get("status")
            if status == "pass":
                evidence(row.get("evidence"), label, artifact)
            elif status == "na":
                require(key in NA_ALLOWED, label + ": mandatory check cannot be N/A")
                require(prose(row.get("reason")), label + ": N/A must be justified")
            elif status in ("fail", "blocked"):
                errors.append(f"{label}: {status} is not a release pass")
            else:
                errors.append(f"{label}: invalid status")
    require(seen == set(CHECKS), "missing checks: " + ", ".join(sorted(set(CHECKS) - seen)))

    # Prevent a generic "regression passed" from hiding old, applicable failure classes.
    cases = record.get("regression_cases")
    case_ids: set[str] = set()
    if require(isinstance(cases, list), "regression_cases must be an array"):
        for i, row in enumerate(cases):
            label = f"regression_case[{i}]"
            if not require(isinstance(row, dict), label + ": invalid case"):
                continue
            key = row.get("id")
            if not require(isinstance(key, str) and key in REGRESSION_CASES, label + ": unknown id"):
                continue
            label = key
            require(key not in case_ids, key + ": duplicate case")
            case_ids.add(key)
            fields(row, ("observation",), label)
            status = row.get("status")
            if status == "pass":
                require(actual is not None and row.get("artifact_sha256") == actual, label + ": stale/missing candidate binding")
                evidence(row.get("evidence"), label, artifact)
            elif status == "na":
                require(key in CASE_NA_ALLOWED, label + ": recurring mandatory risk cannot be N/A")
                require(prose(row.get("reason")), label + ": N/A requires a concrete reason")
            else:
                errors.append(label + ": unverified, failed or invalid regression status")
    require(case_ids == set(REGRESSION_CASES), "missing historical regression cases: " +
            ", ".join(sorted(set(REGRESSION_CASES) - case_ids)))

    issues = record.get("issues")
    finding_ids: set[str] = set()
    if require(isinstance(issues, list), "issues must be an array"):
        for i, row in enumerate(issues):
            label = f"issue[{i}]"
            if not require(isinstance(row, dict), label + ": invalid issue"):
                continue
            fields(row, ("id", "location", "finding"), label)
            ident = row.get("id")
            if prose(ident):
                require(ident not in finding_ids, label + ": duplicate issue")
                finding_ids.add(ident)
                label = ident
            severity, status = row.get("severity"), row.get("status")
            require(severity in ("P0", "P1", "P2"), label + ": invalid severity")
            if status == "closed":
                require(actual is not None and row.get("verified_on") == actual, label + ": stale/missing recheck")
                require(prose(row.get("verification")), label + ": missing verification")
                evidence(row.get("evidence"), label, artifact)
            elif status == "open":
                require(severity == "P2", label + ": open blocking issue")
                require(prose(row.get("reason")), label + ": open issue requires rationale")
            else:
                errors.append(label + ": invalid issue status")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.ledger.read_text(encoding="utf-8"))
        errors = validate(record, args.ledger.parent)
    except (OSError, ValueError) as exc:
        errors = [str(exc)]
    if errors:
        print("RELEASE RECORD BLOCKED:\n- " + "\n- ".join(errors))
        return 1
    print("Release record integrity passed. Scientific correctness, pedagogical and actual visual quality remain human/agent review responsibilities.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
