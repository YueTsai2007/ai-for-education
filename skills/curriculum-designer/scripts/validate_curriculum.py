"""Validate a curriculum-designer JSON roadmap (DAG, pacing, outcome coverage, and skill routing)."""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path

ALLOWED_FORMS = {
    "courseware": "create-interactive-courseware",
    "explorable-article": "explorable-articles",
    "tutor-practice": "socratic-tutor-practice",
    "virtual-lab": "virtual-lab-workbench",
    "paper-repro": "research-paper-repro",
    "project": None,  # accepts project-based-learning or custom non-empty workflow label
    "exam-prep": "exam-prep-coach",
}
ALLOWED_EVIDENCE = {"independent", "transfer", "repro", "project", "lab", "exam"}


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_pos_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def topo_layers(modules: list[dict]) -> tuple[list[str], dict[str, int], list[str]]:
    """Return (topological order, longest-path depth layer per module id, cycle error ids)."""
    ids = [m["id"] for m in modules]
    id_set = set(ids)
    indeg: dict[str, int] = {mid: 0 for mid in ids}
    children: dict[str, list[str]] = {mid: [] for mid in ids}
    for m in modules:
        mid = m["id"]
        for pre in m.get("prerequisites", []):
            if pre in id_set:
                children[pre].append(mid)
                indeg[mid] += 1

    q = deque(sorted(mid for mid, d in indeg.items() if d == 0))
    order: list[str] = []
    depth: dict[str, int] = {mid: 0 for mid in ids}
    while q:
        u = q.popleft()
        order.append(u)
        for v in sorted(children[u]):
            depth[v] = max(depth[v], depth[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)

    cyclic = [mid for mid in ids if mid not in set(order)]
    return order, depth, cyclic


def validate_curriculum(data: object) -> dict:
    errors: list[str] = []
    if not isinstance(data, dict):
        return {"errors": ["curriculum must be a JSON object"], "summary": {}}

    if type(data.get("schema")) is not int or data["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")

    for field in ("id", "title", "target_learner", "scope_note"):
        if not _prose(data.get(field)):
            errors.append(f"missing non-empty '{field}'")

    budget = data.get("total_hours_budget")
    max_week_h = data.get("max_hours_per_week")
    if not _is_pos_num(budget):
        errors.append("total_hours_budget must be a positive number")
    if not _is_pos_num(max_week_h):
        errors.append("max_hours_per_week must be a positive number")

    outcomes = data.get("outcomes")
    outcome_ids: set[str] = set()
    if not isinstance(outcomes, list) or not outcomes:
        errors.append("outcomes must be a non-empty list")
        outcomes = []
    for i, o in enumerate(outcomes):
        if not isinstance(o, dict) or not _prose(o.get("id")) or not _prose(o.get("statement")):
            errors.append(f"outcomes[{i}]: missing id or statement")
            continue
        oid = o["id"]
        if oid in outcome_ids:
            errors.append(f"duplicate outcome id: {oid}")
        outcome_ids.add(oid)

    modules = data.get("modules")
    mod_by_id: dict[str, dict] = {}
    if not isinstance(modules, list) or not modules:
        errors.append("modules must be a non-empty list")
        modules = []
    for i, m in enumerate(modules):
        if not isinstance(m, dict) or not _prose(m.get("id")) or not _prose(m.get("title")):
            errors.append(f"modules[{i}]: missing id or title")
            continue
        mid = m["id"]
        if mid in mod_by_id:
            errors.append(f"duplicate module id: {mid}")
        mod_by_id[mid] = m

    covered_outcomes: set[str] = set()
    week_hours: dict[int, float] = {}
    total_hours = 0.0
    form_counts: dict[str, int] = {}

    for mid, m in mod_by_id.items():
        if not _is_pos_num(m.get("estimated_hours")):
            errors.append(f"module {mid}: estimated_hours must be > 0")
            hrs = 0.0
        else:
            hrs = float(m["estimated_hours"])
        total_hours += hrs

        wk = m.get("week")
        if type(wk) is not int or wk < 1:
            errors.append(f"module {mid}: week must be an integer >= 1")
        else:
            week_hours[wk] = week_hours.get(wk, 0.0) + hrs

        form = m.get("form")
        skill = m.get("recommended_skill")
        if form not in ALLOWED_FORMS:
            errors.append(f"module {mid}: invalid form '{form}' (allowed: {sorted(ALLOWED_FORMS)})")
        else:
            form_counts[form] = form_counts.get(form, 0) + 1
            expected_skill = ALLOWED_FORMS[form]
            if not _prose(skill):
                errors.append(f"module {mid}: missing recommended_skill")
            elif expected_skill is not None and skill != expected_skill:
                errors.append(
                    f"module {mid}: form '{form}' must route to '{expected_skill}', got '{skill}'"
                )

        if not isinstance(m.get("objectives"), list) or not [x for x in m["objectives"] if _prose(x)]:
            errors.append(f"module {mid}: objectives must be a non-empty list")
        if not _prose(m.get("deliverable")):
            errors.append(f"module {mid}: missing deliverable")

        m_outs = m.get("outcomes")
        if not isinstance(m_outs, list) or not m_outs:
            errors.append(f"module {mid}: must map to at least 1 outcome")
        else:
            for oid in m_outs:
                if oid not in outcome_ids:
                    errors.append(f"module {mid}: unknown outcome id '{oid}'")
                else:
                    covered_outcomes.add(oid)

        prereqs = m.get("prerequisites")
        if not isinstance(prereqs, list):
            errors.append(f"module {mid}: prerequisites must be a list")
        else:
            seen_pre: set[str] = set()
            for pre in prereqs:
                if pre == mid:
                    errors.append(f"module {mid}: self-loop prerequisite")
                elif pre not in mod_by_id:
                    errors.append(f"module {mid}: unknown prerequisite '{pre}'")
                elif pre in seen_pre:
                    errors.append(f"module {mid}: duplicate prerequisite '{pre}'")
                else:
                    seen_pre.add(pre)
                    pwk = mod_by_id[pre].get("week")
                    if type(wk) is int and type(pwk) is int and pwk > wk:
                        errors.append(
                            f"module {mid} (week {wk}) scheduled before prerequisite {pre} (week {pwk})"
                        )

    uncovered = sorted(outcome_ids - covered_outcomes)
    if uncovered:
        errors.append(f"uncovered outcomes: {', '.join(uncovered)}")

    if _is_pos_num(budget) and total_hours > float(budget) + 1e-9:
        errors.append(f"total_hours {total_hours:.2f} exceeds budget {float(budget):.2f}")
    if _is_pos_num(max_week_h):
        for wk, wh in sorted(week_hours.items()):
            if wh > float(max_week_h) + 1e-9:
                errors.append(f"week {wk} load {wh:.2f}h exceeds max_hours_per_week {float(max_week_h):.2f}h")

    valid_modules = list(mod_by_id.values())
    order, depth, cyclic = topo_layers(valid_modules)
    if cyclic:
        errors.append(f"DAG cycle detected involving modules: {', '.join(cyclic)}")

    milestones = data.get("milestones")
    ms_ids: set[str] = set()
    if not isinstance(milestones, list) or not milestones:
        errors.append("milestones must be a non-empty list")
        milestones = []
    for i, ms in enumerate(milestones):
        if not isinstance(ms, dict) or not _prose(ms.get("id")) or not _prose(ms.get("title")):
            errors.append(f"milestones[{i}]: missing id or title")
            continue
        msid = ms["id"]
        if msid in ms_ids:
            errors.append(f"duplicate milestone id: {msid}")
        ms_ids.add(msid)
        if not _prose(ms.get("criteria")):
            errors.append(f"milestone {msid}: missing criteria")
        ev = ms.get("evidence_type")
        if ev not in ALLOWED_EVIDENCE:
            errors.append(f"milestone {msid}: invalid evidence_type '{ev}'")
        refs = ms.get("module_ids")
        if not isinstance(refs, list) or not refs:
            errors.append(f"milestone {msid}: must cite at least 1 module_id")
        else:
            for r in refs:
                if r not in mod_by_id:
                    errors.append(f"milestone {msid}: unknown module id '{r}'")

    summary = {
        "module_count": len(mod_by_id),
        "outcome_count": len(outcome_ids),
        "milestone_count": len(ms_ids),
        "total_hours": round(total_hours, 2),
        "week_hours": {str(k): round(v, 2) for k, v in sorted(week_hours.items())},
        "form_counts": form_counts,
        "topo_order": order,
        "layers": depth,
    }
    return {"errors": errors, "summary": summary}


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "summary"):
        p = sub.add_parser(name)
        p.add_argument("curriculum", type=Path)
    args = cli.parse_args()
    data = json.loads(args.curriculum.read_text(encoding="utf-8"))
    res = validate_curriculum(data)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    s = res["summary"]
    if args.cmd == "summary":
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print(
            f"OK: {s['module_count']} modules, {len(s['week_hours'])} weeks, "
            f"{s['total_hours']}h/{data['total_hours_budget']}h, "
            f"{s['outcome_count']} outcomes, {s['milestone_count']} milestones"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
