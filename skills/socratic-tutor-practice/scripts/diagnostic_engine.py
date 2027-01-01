"""Diagnostic question bank validator, session evaluator, and adaptive scheduler."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

VALID_STAGES = ("diagnostic", "remediation", "transfer")
VALID_KINDS = ("choice", "numeric")
VALID_RULE_MATCHES = ("sign_flip", "lt", "gt", "near")
GENERIC_FEEDBACK = {"错误", "答错了", "不正确", "不对", "再试试", "请重试"}


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def topo_sort(concepts: list[dict]) -> tuple[list[str], list[str] | None]:
    by_id = {c["id"]: c for c in concepts if isinstance(c, dict) and _prose(c.get("id"))}
    state: dict[str, int] = {}
    order: list[str] = []
    stack: list[str] = []

    def dfs(cid: str) -> list[str] | None:
        state[cid] = 1
        stack.append(cid)
        for pre in by_id[cid].get("prerequisites", []):
            if pre not in by_id:
                continue
            st = state.get(pre, 0)
            if st == 1:
                idx = stack.index(pre)
                return stack[idx:] + [pre]
            if st == 0:
                cyc = dfs(pre)
                if cyc:
                    return cyc
        stack.pop()
        state[cid] = 2
        order.append(cid)
        return None

    for cid in by_id:
        if state.get(cid, 0) == 0:
            cyc = dfs(cid)
            if cyc:
                return [], cyc
    return order, None


def validate_bank(bank: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(bank, dict):
        return ["bank must be a JSON object"]
    if type(bank.get("schema")) is not int or bank["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")
    if not _prose(bank.get("title")):
        errors.append("missing title")

    concepts = bank.get("concepts")
    misconceptions = bank.get("misconceptions")
    items = bank.get("items")
    if not isinstance(concepts, list) or not concepts:
        errors.append("concepts must be a non-empty list")
        return errors
    if not isinstance(misconceptions, list) or not misconceptions:
        errors.append("misconceptions must be a non-empty list")
        return errors
    if not isinstance(items, list) or not items:
        errors.append("items must be a non-empty list")
        return errors

    concept_ids: set[str] = set()
    for i, c in enumerate(concepts):
        if not isinstance(c, dict) or not _prose(c.get("id")) or not _prose(c.get("title")):
            errors.append(f"concepts[{i}]: missing id or title")
            continue
        cid = c["id"]
        if cid in concept_ids:
            errors.append(f"duplicate concept id: {cid}")
        concept_ids.add(cid)

    for c in concepts:
        if not isinstance(c, dict) or not _prose(c.get("id")):
            continue
        for pre in c.get("prerequisites", []):
            if pre not in concept_ids:
                errors.append(f"concept {c['id']}: unknown prerequisite {pre}")

    _, cycle = topo_sort(concepts)
    if cycle:
        errors.append("prerequisite cycle detected: " + " -> ".join(cycle))

    misc_ids: set[str] = set()
    for i, m in enumerate(misconceptions):
        if not isinstance(m, dict) or not _prose(m.get("id")) or not _prose(m.get("label")):
            errors.append(f"misconceptions[{i}]: missing id or label")
            continue
        mid = m["id"]
        if mid in misc_ids:
            errors.append(f"duplicate misconception id: {mid}")
        misc_ids.add(mid)
        if m.get("concept") not in concept_ids:
            errors.append(f"misconception {mid}: unknown concept {m.get('concept')}")

    owners = {m["id"]: m.get("concept") for m in misconceptions if isinstance(m, dict) and _prose(m.get("id"))}
    prompts = set()
    item_ids: set[str] = set()
    correct_positions: list[int] = []
    for i, it in enumerate(items):
        if not isinstance(it, dict) or not _prose(it.get("id")):
            errors.append(f"items[{i}]: missing id")
            continue
        iid = it["id"]
        if iid in item_ids:
            errors.append(f"duplicate item id: {iid}")
        item_ids.add(iid)
        if it.get("concept") not in concept_ids:
            errors.append(f"item {iid}: unknown concept {it.get('concept')}")
        stage = it.get("stage")
        if stage not in VALID_STAGES:
            errors.append(f"item {iid}: invalid stage {stage}")
        if not _prose(it.get("prompt")):
            errors.append(f"item {iid}: missing prompt")
        else:
            prompt = "".join(it["prompt"].split())
            if prompt in prompts:
                errors.append(f"item {iid}: repeated prompt cannot count as fresh evidence")
            prompts.add(prompt)
        if stage == "transfer":
            if not _prose(it.get("changed_condition")):
                errors.append(f"item {iid}: transfer item missing changed_condition")
            if not _prose(it.get("why_transfer")):
                errors.append(f"item {iid}: transfer item missing why_transfer")
        if stage == "remediation":
            if owners.get(it.get("targets_misconception")) != it.get("concept"):
                errors.append(
                    f"item {iid}: unknown targets_misconception {it.get('targets_misconception')}"
                )

        hints = it.get("hints")
        if not isinstance(hints, list) or len(hints) < 2 or not all(_prose(h) for h in hints):
            errors.append(f"item {iid}: hints must contain at least 2 non-empty strings")
            hints = []

        kind = it.get("kind")
        if kind not in VALID_KINDS:
            errors.append(f"item {iid}: invalid kind {kind}")
            continue

        if kind == "choice":
            opts = it.get("options")
            if not isinstance(opts, list) or len(opts) < 2:
                errors.append(f"item {iid}: choice needs at least 2 options")
                continue
            correct_idx = [j for j, o in enumerate(opts) if isinstance(o, dict) and o.get("correct") is True]
            if len(correct_idx) != 1:
                errors.append(f"item {iid}: choice must have exactly 1 correct option")
                continue
            correct_positions.append(correct_idx[0])
            correct_text = str(opts[correct_idx[0]].get("text", "")).strip()
            if hints and len(correct_text) >= 3 and correct_text in hints[0]:
                errors.append(f"item {iid}: hints[0] leaks the correct option text")
            for j, o in enumerate(opts):
                if not isinstance(o, dict) or not _prose(o.get("text")):
                    errors.append(f"item {iid}: options[{j}] missing text")
                    continue
                fb = str(o.get("feedback", "")).strip()
                if len(fb) < 6 or fb in GENERIC_FEEDBACK:
                    errors.append(f"item {iid}: options[{j}] needs specific feedback (>= 6 chars)")
                if type(o.get("correct")) is not bool:
                    errors.append(f"item {iid}: correct must be boolean")
                if not o.get("correct"):
                    mid = o.get("misconception")
                    if owners.get(mid) != it.get("concept"):
                        errors.append(f"item {iid}: wrong options[{j}] must bind a valid misconception")
        else:
            ans = it.get("answer")
            tol = it.get("tolerance", 0)
            if not _is_num(ans):
                errors.append(f"item {iid}: numeric item missing finite answer")
                continue
            if not _is_num(tol) or tol < 0:
                errors.append(f"item {iid}: invalid tolerance")
            rules = it.get("rules")
            if not isinstance(rules, list) or not rules:
                errors.append(f"item {iid}: numeric item must provide at least 1 diagnostic rule")
            else:
                for j, r in enumerate(rules):
                    if not isinstance(r, dict) or r.get("match") not in VALID_RULE_MATCHES:
                        errors.append(f"item {iid}: rules[{j}] invalid match type")
                        continue
                    if r["match"] == "near" and not _is_num(r.get("target")):
                        errors.append(f"item {iid}: near rule needs a target")
                    if r["match"] in ("lt", "gt") and not _is_num(r.get("bound")):
                        errors.append(f"item {iid}: threshold rule needs a finite bound")
                    if "tolerance" in r and (not _is_num(r["tolerance"]) or r["tolerance"] < 0):
                        errors.append(f"item {iid}: invalid rule tolerance")
                    if owners.get(r.get("misconception")) != it.get("concept"):
                        errors.append(f"item {iid}: rules[{j}] must bind a valid misconception")
                    fb = str(r.get("feedback", "")).strip()
                    if len(fb) < 6 or fb in GENERIC_FEEDBACK:
                        errors.append(f"item {iid}: rules[{j}] needs specific feedback")
            if hints:
                ans_str = re.escape(str(ans).rstrip("0").rstrip(".") if isinstance(ans, float) and str(ans).endswith(".0") else str(ans))
                ans_pat = rf"(?:=|是|为|等于)\s*{ans_str}(?![0-9.])"
                if re.search(ans_pat, hints[0]):
                    errors.append(f"item {iid}: hints[0] leaks the numeric answer")

    for cid in concept_ids:
        stages = {i.get("stage") for i in items if isinstance(i, dict) and i.get("concept") == cid}
        for missing in {"diagnostic", "transfer"} - stages:
            errors.append(f"concept {cid}: missing {missing} item")
    if len(correct_positions) >= 2 and len(set(correct_positions)) == 1:
        errors.append("choice items all place the correct option at the same index")

    return errors


def _grade_attempt(item: dict, response: object) -> tuple[bool, str | None, str]:
    if item["kind"] == "choice":
        idx = response
        if type(idx) is not int:
            return False, None, "请选择一个有效选项。"
        opts = item["options"]
        if idx < 0 or idx >= len(opts):
            return False, None, "选项超出范围。"
        opt = opts[idx]
        return bool(opt.get("correct")), opt.get("misconception"), str(opt.get("feedback", ""))

    if not _is_num(response):
        return False, None, "请输入有效数值。"
    x = float(response)
    ans = float(item["answer"])
    tol = float(item.get("tolerance", 0))
    if abs(x - ans) <= tol + min(tol * 1e-9, 1e-10):
        return True, None, str(item.get("correct_feedback", "回答正确，请核对单位与成立条件。"))

    for rule in item.get("rules", []):
        m = rule["match"]
        hit = False
        if m == "sign_flip":
            hit = ans != 0 and abs(x + ans) <= max(tol, 1e-6) + 1e-6
        elif m == "near":
            target = float(rule.get("target", 0))
            rtol = float(rule.get("tolerance", max(tol, 0.05)))
            hit = abs(x - target) <= rtol + 1e-10
        elif m == "lt":
            bound = float(rule.get("bound", ans))
            hit = x < bound
        elif m == "gt":
            bound = float(rule.get("bound", ans))
            hit = x > bound
        if hit:
            return False, rule.get("misconception"), str(rule.get("feedback", ""))

    return False, None, "数值不符，尚不能判断错因。请核对条件、计算和单位。"


def evaluate_session(bank: dict, attempts: list[dict]) -> dict:
    errs = validate_bank(bank)
    if errs:
        raise ValueError("invalid bank: " + "; ".join(errs))

    items_by_id = {it["id"]: it for it in bank["items"]}
    concept_order, _ = topo_sort(bank["concepts"])
    concepts_state = {
        cid: {
            "active_misconceptions": [],
            "attempted_items": [],
            "correct_items": [],
            "unhinted_correct_stages": set(),
            "guided_correct_stages": set(),
            "evidence_level": "untested",
        }
        for cid in concept_order
    }
    graded: list[dict] = []

    for att in attempts:
        iid = att.get("item_id")
        if iid not in items_by_id:
            raise ValueError(f"unknown attempt item_id: {iid}")
        item = items_by_id[iid]
        cid = item["concept"]
        st = concepts_state[cid]
        used_hints = att.get("used_hints", 0)
        if type(used_hints) is not int or used_hints < 0:
            raise ValueError("invalid used_hints")
        ok, mid, fb = _grade_attempt(item, att.get("response"))
        if iid in st["attempted_items"]:
            continue  # first submission only, as in the offline UI
        st["attempted_items"].append(iid)
        stages = st["unhinted_correct_stages"]
        active = st["active_misconceptions"]
        if not ok:
            stages.discard("transfer")
            if mid and mid not in active:
                active.append(mid)
        else:
            st["correct_items"].append(iid)
            stage = item["stage"]
            if used_hints:
                st["guided_correct_stages"].add(stage)
            elif stage == "diagnostic":
                stages.add(stage)
            elif stage == "remediation":
                target = item["targets_misconception"]
                if target in active:
                    active.remove(target)
                    stages.add(stage)
            elif not active and stages.intersection({"diagnostic", "remediation"}):
                stages.add("transfer")

        graded.append(
            {
                "item_id": iid,
                "concept": cid,
                "stage": item["stage"],
                "correct": ok,
                "used_hints": used_hints,
                "misconception": mid,
                "feedback": fb,
            }
        )

    out_concepts: dict[str, dict] = {}
    for cid in concept_order:
        st = concepts_state[cid]
        if not st["attempted_items"]:
            level = "untested"
        elif st["active_misconceptions"]:
            level = "misconception_active"
        elif "transfer" in st["unhinted_correct_stages"]:
            level = "transfer_verified"
        elif "diagnostic" in st["unhinted_correct_stages"] or "remediation" in st["unhinted_correct_stages"]:
            level = "independent_verified"
        elif st["guided_correct_stages"]:
            level = "guided_only"
        else:
            level = "insufficient"
        out_concepts[cid] = {
            "evidence_level": level,
            "active_misconceptions": list(st["active_misconceptions"]),
            "attempted_items": list(st["attempted_items"]),
            "correct_items": list(st["correct_items"]),
            "unhinted_correct_stages": sorted(st["unhinted_correct_stages"]),
            "guided_correct_stages": sorted(st["guided_correct_stages"]),
        }

    return {
        "concept_order": concept_order,
        "concepts": out_concepts,
        "attempts": graded,
        "boundary": "仅反映当前会话在本题库样本上的表现，不等同于长期保持、推导书写或正式考试成绩。",
    }


def recommend_next(bank: dict, report: dict) -> dict:
    items = bank["items"]
    by_id = {c["id"]: c for c in bank["concepts"]}
    concepts = report["concepts"]

    for cid in report["concept_order"]:
        st = concepts[cid]
        if st["evidence_level"] == "transfer_verified":
            continue
        if any(concepts[p]["evidence_level"] not in ("independent_verified", "transfer_verified")
               for p in by_id[cid].get("prerequisites", [])):
            continue
        unused = [i for i in items if i["concept"] == cid and i["id"] not in st["attempted_items"]]
        active = st["active_misconceptions"]
        if active:
            pick = next((i for i in unused if i["stage"] == "remediation"
                         and i["targets_misconception"] in active), None)
            action, reason = "remediate", "用新情境核对上次判断。"
        elif st["evidence_level"] == "independent_verified":
            pick = next((i for i in unused if i["stage"] == "transfer"), None)
            action, reason = "transfer", "请独立完成变式题。"
        else:
            pick = next((i for i in unused if i["stage"] == "diagnostic"), None)
            action = "retry_independent" if st["attempted_items"] else "diagnose"
            reason = "先独立判断。"
        if pick:
            return dict(action=action, item_id=pick["id"], concept=cid, reason=reason)

    done = all(st["evidence_level"] == "transfer_verified" for st in concepts.values())
    return dict(action="complete" if done else "needs_new_items", item_id=None, concept=None,
                reason="当前题库迁移验证完成。" if done else "独立证据不足，请补充未见过的针对性新题。",
                boundary=report["boundary"])


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    p_val = sub.add_parser("validate")
    p_val.add_argument("bank", type=Path)
    p_sim = sub.add_parser("simulate")
    p_sim.add_argument("bank", type=Path)
    p_sim.add_argument("attempts", type=Path)
    args = cli.parse_args()

    bank = json.loads(args.bank.read_text(encoding="utf-8"))
    errs = validate_bank(bank)
    if errs:
        for e in errs:
            print("ERROR:", e, file=sys.stderr)
        return 1
    if args.cmd == "validate":
        print(f"OK: {len(bank['concepts'])} concepts, {len(bank['misconceptions'])} misconceptions, {len(bank['items'])} items")
        return 0
    attempts = json.loads(args.attempts.read_text(encoding="utf-8"))
    report = evaluate_session(bank, attempts)
    rec = recommend_next(bank, report)
    print(json.dumps({"report": report, "next": rec}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
