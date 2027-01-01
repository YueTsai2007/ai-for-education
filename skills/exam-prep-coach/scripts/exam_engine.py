"""Validate an exam-prep-coach blueprint JSON and compute dual-track scoring + revision triage."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ALLOWED_KINDS = {"mcq", "numeric", "rubric_steps"}
ERROR_TAG_PRIORITY = ("concept", "condition", "sign", "time")
DEFAULT_ACTION_ADVICE = "重做本题并对照解析核对题眼与关键步骤"
ERROR_TAG_ADVICE = {
    "concept": "先回到概念辨析与反例纠偏（切勿直接背答案），再独立重做变式题",
    "condition": "专门练习圈出题干前提与边界条件（如实对称、可对角化、适用范围）",
    "sign": "保留草稿分步验算正负号与系数，交卷前用 trace/特殊值反代核对",
    "time": "压缩第一步识别耗时，针对该专题做 3–5 分钟限时快写训练",
}


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_pos_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate_exam(exam: object) -> dict:
    errors: list[str] = []
    if not isinstance(exam, dict):
        return {"errors": ["exam must be a JSON object"], "summary": {}}

    if type(exam.get("schema")) is not int or exam["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")
    for k in ("id", "title", "subtitle", "scope_note"):
        if not _prose(exam.get(k)):
            errors.append(f"missing non-empty '{k}'")
    if type(exam.get("total_minutes")) is not int or exam["total_minutes"] <= 0:
        errors.append("total_minutes must be a positive integer")

    target = exam.get("total_points", 100)
    if type(target) is not int or target <= 0:
        errors.append("total_points must be a positive integer")
        target = 100

    topics = exam.get("topics")
    topic_weights: dict[str, int] = {}
    topic_item_sums: dict[str, int] = {}
    if not isinstance(topics, list) or not topics:
        errors.append("topics must be a non-empty list")
        topics = []
    for i, t in enumerate(topics):
        if not isinstance(t, dict) or not _prose(t.get("id")) or not _prose(t.get("title")):
            errors.append(f"topics[{i}]: missing id or title")
            continue
        tid = t["id"]
        w = t.get("weight")
        if tid in topic_weights:
            errors.append(f"duplicate topic id: {tid}")
        if type(w) is not int or w <= 0:
            errors.append(f"topic {tid}: weight must be positive integer")
            continue
        topic_weights[tid] = w
        topic_item_sums[tid] = 0

    if sum(topic_weights.values()) != 100:
        errors.append(f"topic weights must sum to 100, got {sum(topic_weights.values())}")

    items = exam.get("items")
    item_ids: set[str] = set()
    total_pts = 0
    if not isinstance(items, list) or not items:
        errors.append("items must be a non-empty list")
        items = []

    for i, it in enumerate(items):
        if not isinstance(it, dict) or not _prose(it.get("id")) or not _prose(it.get("prompt")):
            errors.append(f"items[{i}]: missing id or prompt")
            continue
        iid = it["id"]
        if iid in item_ids:
            errors.append(f"duplicate item id: {iid}")
        item_ids.add(iid)

        tid = it.get("topic_id")
        if tid not in topic_weights:
            errors.append(f"item {iid}: unknown topic_id '{tid}'")

        pts = it.get("points")
        if type(pts) is not int or pts <= 0:
            errors.append(f"item {iid}: points must be positive integer")
            pts = 0
        else:
            total_pts += pts
            if tid in topic_item_sums:
                topic_item_sums[tid] += pts

        if not _is_pos_num(it.get("target_minutes")):
            errors.append(f"item {iid}: target_minutes must be > 0")
        if not _prose(it.get("method_cue")):
            errors.append(f"item {iid}: missing method_cue")
        traps = it.get("common_traps")
        if not isinstance(traps, list) or not [x for x in traps if _prose(x)]:
            errors.append(f"item {iid}: common_traps must be a non-empty list")

        kind = it.get("kind")
        if kind not in ALLOWED_KINDS:
            errors.append(f"item {iid}: invalid kind '{kind}'")
        elif kind == "mcq":
            opts = it.get("options")
            ans = it.get("answer_index")
            if not isinstance(opts, list) or len(opts) < 2:
                errors.append(f"item {iid}: mcq needs at least 2 options")
            elif type(ans) is not int or not (0 <= ans < len(opts)):
                errors.append(f"item {iid}: invalid answer_index '{ans}'")
        elif kind == "numeric":
            tol = it.get("tolerance", 0.01)
            if not _is_num(it.get("answer")) or not _is_num(tol) or tol < 0:
                errors.append(f"item {iid}: numeric item needs finite answer and non-negative tolerance")
        elif kind == "rubric_steps":
            steps = it.get("rubric_steps")
            if not isinstance(steps, list) or len(steps) < 2:
                errors.append(f"item {iid}: rubric_steps needs at least 2 scoring steps")
            else:
                step_sum = 0
                for j, st in enumerate(steps):
                    if not isinstance(st, dict) or not _prose(st.get("label")) or type(st.get("points")) is not int or st["points"] <= 0:
                        errors.append(f"item {iid}.rubric_steps[{j}]: invalid step")
                    else:
                        step_sum += st["points"]
                if step_sum != pts:
                    errors.append(f"item {iid}: rubric_steps sum ({step_sum}) != item points ({pts})")

    if total_pts != target:
        errors.append(f"item points must sum to {target}, got {total_pts}")
    for tid, w in topic_weights.items():
        if topic_item_sums.get(tid, 0) * 100 != w * target:
            errors.append(f"topic {tid}: item points ({topic_item_sums.get(tid, 0)}) != topic allocation ({w}% of {target})")

    return {
        "errors": errors,
        "summary": {
            "topic_count": len(topic_weights),
            "item_count": len(item_ids),
            "total_points": total_pts,
            "auto_points": sum(it["points"] for it in items if isinstance(it, dict) and it.get("kind") in ("mcq", "numeric") and type(it.get("points")) is int),
            "self_rubric_points": sum(it["points"] for it in items if isinstance(it, dict) and it.get("kind") == "rubric_steps" and type(it.get("points")) is int),
        },
    }


def grade_and_triage(exam: dict, submission: dict) -> dict:
    """Grade objective items automatically, aggregate self-checked rubric steps separately, and rank topics."""
    errs = validate_exam(exam)["errors"]
    if errs:
        raise ValueError("Invalid exam: " + "; ".join(errs))

    answers = submission.get("answers", {})
    rubric_checked = submission.get("rubric_checked", {})
    elapsed_sec = submission.get("elapsed_sec", {})
    error_tags = submission.get("error_tags", {})

    topic_map = {t["id"]: t for t in exam["topics"]}
    tstats = {
        tid: {
            "topic_id": tid,
            "title": t["title"],
            "weight": t["weight"],
            "lost_points": 0,
            "overrun_count": 0,
            "auto_earned": 0,
            "self_earned": 0,
            "error_tag_counts": {},
        }
        for tid, t in topic_map.items()
    }

    auto_earned = 0
    auto_total = 0
    self_earned = 0
    self_total = 0
    item_results = []

    for it in exam["items"]:
        iid = it["id"]
        tid = it["topic_id"]
        pts = it["points"]
        overrun = float(elapsed_sec.get(iid, 0)) > float(it["target_minutes"]) * 60.0
        if overrun:
            tstats[tid]["overrun_count"] += 1
        tag = error_tags.get(iid) if isinstance(error_tags, dict) else None
        if tag in ERROR_TAG_ADVICE:
            cnts = tstats[tid]["error_tag_counts"]
            cnts[tag] = cnts.get(tag, 0) + 1

        if it["kind"] == "mcq":
            auto_total += pts
            ok = type(answers.get(iid)) is int and answers.get(iid) == it["answer_index"]
            earned = pts if ok else 0
            auto_earned += earned
            tstats[tid]["auto_earned"] += earned
            tstats[tid]["lost_points"] += pts - earned
            item_results.append({"id": iid, "kind": "mcq", "earned": earned, "max": pts, "overrun": overrun, "passed": ok, "error_tag": tag if tag in ERROR_TAG_ADVICE else None})
        elif it["kind"] == "numeric":
            auto_total += pts
            val = answers.get(iid)
            ok = _is_num(val) and abs(float(val) - float(it["answer"])) <= float(it.get("tolerance", 0.01))
            earned = pts if ok else 0
            auto_earned += earned
            tstats[tid]["auto_earned"] += earned
            tstats[tid]["lost_points"] += pts - earned
            item_results.append({"id": iid, "kind": "numeric", "earned": earned, "max": pts, "overrun": overrun, "passed": ok, "error_tag": tag if tag in ERROR_TAG_ADVICE else None})
        else:
            self_total += pts
            checked_idxs = {i for i in rubric_checked.get(iid, []) if type(i) is int}
            earned = sum(st["points"] for idx, st in enumerate(it["rubric_steps"]) if idx in checked_idxs)
            self_earned += earned
            tstats[tid]["self_earned"] += earned
            tstats[tid]["lost_points"] += pts - earned
            item_results.append({"id": iid, "kind": "rubric_steps", "earned": earned, "max": pts, "overrun": overrun, "passed": earned == pts, "error_tag": tag if tag in ERROR_TAG_ADVICE else None})

    ranking = []
    for st in tstats.values():
        priority = st["lost_points"] + 2.0 * st["overrun_count"]
        rec = topic_map[st["topic_id"]].get("remediation_skill", "socratic-tutor-practice")
        cnts = st["error_tag_counts"]
        dominant = None
        if cnts:
            dominant = max(cnts.keys(), key=lambda k: (cnts[k], -ERROR_TAG_PRIORITY.index(k)))
        if dominant:
            advice = ERROR_TAG_ADVICE[dominant]
        elif st["overrun_count"] > 0:
            advice = ERROR_TAG_ADVICE["time"]
        else:
            advice = DEFAULT_ACTION_ADVICE
        ranking.append({
            **st,
            "priority_score": priority,
            "recommended_skill": rec,
            "dominant_error_tag": dominant,
            "action_advice": advice,
        })
    ranking.sort(key=lambda x: (-x["priority_score"], -x["lost_points"], x["topic_id"]))

    return {
        "auto_earned": auto_earned,
        "auto_total": auto_total,
        "self_earned": self_earned,
        "self_total": self_total,
        "items": item_results,
        "triage_ranking": ranking,
    }


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("validate")
    pv.add_argument("exam", type=Path)
    args = cli.parse_args()
    exam = json.loads(args.exam.read_text(encoding="utf-8"))
    res = validate_exam(exam)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    s = res["summary"]
    print(
        f"OK: {s['topic_count']} topics, {s['item_count']} items, "
        f"auto={s['auto_points']} + self_rubric={s['self_rubric_points']} = {s['total_points']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
