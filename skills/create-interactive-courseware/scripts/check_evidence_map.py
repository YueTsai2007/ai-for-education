#!/usr/bin/env python3
"""Lint an optional author-side evidence map. Never reads textbooks or student data."""
import argparse
import json
import sys
from pathlib import Path


def text(v):
    return isinstance(v, str) and bool(v.strip())


def check(data):
    errors, gaps = [], []
    if not isinstance(data, dict):
        return ["文档须为 JSON 对象"], []

    def table(key):
        raw = data.get(key)
        result = {}
        if not isinstance(raw, list):
            errors.append(f"{key}: 需要数组")
            return result
        for i, row in enumerate(raw, 1):
            if not isinstance(row, dict) or not text(row.get("id")):
                errors.append(f"{key}[{i}]: 缺少字符串 id")
            elif row["id"] in result:
                errors.append(f"{key}: 重复 id {row['id']}")
            else:
                result[row["id"]] = row
        return result

    sources, claims, tasks = (table(k) for k in ("sources", "claims", "tasks"))

    def require(row, owner, *keys):
        for key in keys:
            if not text(row.get(key)):
                errors.append(f"{owner}: 缺少 {key}")

    def enum(row, owner, key, choices):
        if row.get(key) not in choices:
            errors.append(f"{owner}: 无效 {key}（可选 {' / '.join(choices)}）")

    def links(row, owner, key, pool):
        vals = row.get(key)
        if not isinstance(vals, list) or not vals:
            errors.append(f"{owner}: {key} 需要非空引用数组")
            return []
        result = []
        for ident in vals:
            if not text(ident) or ident not in pool:
                errors.append(f"{owner}: {key} 指向不存在的记录 {ident!r}")
            else:
                result.append(pool[ident])
        return result

    for sid, s in sources.items():
        ctx = f"来源 {sid}"
        require(s, ctx, "title")
        enum(s, ctx, "kind", ("exam_scope", "teacher_practice", "past_exam",
                               "textbook", "external", "original_note"))
        enum(s, ctx, "status", ("checked", "missing"))
        if s.get("status") == "checked":
            require(s, ctx, "locator")
        elif s.get("status") == "missing":
            require(s, ctx, "gap")
            gaps.append(f"{ctx}: 未核原文；{s.get('gap', '')}")

    if not claims:
        gaps.append("无逐条知识主张可核查")
    dependencies = {cid: [] for cid in claims}
    for cid, c in claims.items():
        ctx = f"主张 {cid}"
        require(c, ctx, "statement", "conditions")
        refs = links(c, ctx, "sources", sources)
        seen = [s.get("kind") for s in refs if s.get("status") == "checked"]
        if not any(k != "exam_scope" for k in seen):
            gaps.append(f"{ctx}: 没有已核的内容来源（范围说明不等于定理或推导）")
        scope_refs = (links(c, ctx, "scope_sources", sources)
                      if c.get("scope") in ("exam_confirmed", "practice_seen") or "scope_sources" in c else [])
        scope_seen = [s.get("kind") for s in scope_refs if s.get("status") == "checked"]
        enum(c, ctx, "scope", ("exam_confirmed", "practice_seen", "supplement", "not_established"))
        if c.get("scope") == "exam_confirmed" and "exam_scope" not in scope_seen:
            errors.append(f"{ctx}: 已确认本次考试范围需要已核 exam_scope；样题或教材不能代替")
        if c.get("scope") == "practice_seen" and not any(k in scope_seen for k in ("teacher_practice", "past_exam")):
            errors.append(f"{ctx}: 声称在练习/往年卷出现，须关联已核相应试题")
        if c.get("scope") == "not_established":
            gaps.append(f"{ctx}: 本次考试范围未核实")
        prereq = c.get("prerequisites", [])
        if not isinstance(prereq, list):
            errors.append(f"{ctx}: prerequisites 须为数组")
        else:
            for p in prereq:
                if not isinstance(p, dict) or len(p) != 1:
                    errors.append(f"{ctx}: 先修项须为 assumed 或 taught")
                elif "assumed" in p and text(p["assumed"]):
                    pass
                elif "taught" in p and text(p["taught"]) and p["taught"] in claims and p["taught"] != cid:
                    dependencies[cid].append(p["taught"])
                else:
                    errors.append(f"{ctx}: 先修项无效、自指或未定义 {p!r}")

    # Only taught prerequisites are directional requirements. Ordinary cross references
    # and shared assessment targets are not dependencies. Iterative DFS avoids Python's
    # recursion limit for long course outlines and reports a concrete cycle witness.
    visited, active = set(), set()
    for cid in dependencies:
        if cid in visited:
            continue
        path = [cid]
        stack = [iter(dependencies[cid])]
        active.add(cid)
        while stack:
            nxt = next(stack[-1], None)
            if nxt is None:
                finished = path.pop()
                active.remove(finished)
                visited.add(finished)
                stack.pop()
            elif nxt in active:
                cycle = path[path.index(nxt):] + [nxt]
                errors.append("taught 先修依赖成环: " + " → ".join(cycle))
            elif nxt not in visited:
                active.add(nxt)
                path.append(nxt)
                stack.append(iter(dependencies[nxt]))

    assessed = set()
    if not tasks:
        gaps.append("没有学习任务记录（尚无可观察的验收设计）")
    for tid, t in tasks.items():
        ctx = f"任务 {tid}"
        refs = links(t, ctx, "claims", claims)
        assessed.update(c["id"] for c in refs)
        require(t, ctx, "action", "observation", "limit")
        enum(t, ctx, "mode", ("guided", "independent", "transfer"))
        enum(t, ctx, "origin", ("teacher_original", "textbook_original", "adapted", "original"))
        origin = t.get("origin")
        if origin in ("teacher_original", "textbook_original", "adapted") or "sources" in t:
            refs = links(t, ctx, "sources", sources)
            seen = [s.get("kind") for s in refs if s.get("status") == "checked"]
            acceptable = {"teacher_original": ("teacher_practice", "past_exam"),
                          "textbook_original": ("textbook",)}.get(origin if text(origin) else "")
            if acceptable and not any(k in acceptable for k in seen):
                errors.append(f"{ctx}: 不可将未核或类别不符的题目标作原题")
            if origin == "adapted" and not seen:
                gaps.append(f"{ctx}: 改编依据尚未核对，不应标作原题")
        if t.get("mode") == "transfer":
            require(t, ctx, "changed", "why")
    for cid in claims:
        if cid not in assessed:
            gaps.append(f"主张 {cid}: 没有任务直接关联此主张（验收设计未记录）")
    return errors, gaps


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path)
    parser.add_argument("--strict", action="store_true", help="也将显式缺口视为非零退出")
    args = parser.parse_args(argv)
    try:
        errors, gaps = check(json.loads(args.map.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"无法读取: {exc}", file=sys.stderr)
        return 2
    for msg in errors:
        print(f"ERROR {msg}")
    for msg in gaps:
        print(f"GAP   {msg}")
    print(f"结构错误 {len(errors)}；已标出的证据缺口 {len(gaps)}。不验证原文、科学正确性或学生掌握度。")
    return int(bool(errors or (args.strict and gaps)))


if __name__ == "__main__":
    sys.exit(main())
