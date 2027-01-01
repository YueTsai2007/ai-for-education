"""Validate an explorable-articles essay JSON (triggers, stages, safe plugins, optional domain oracle)."""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BUILTIN_STAGES = {"curve-series"}
TRIGGER_RE = re.compile(r"\[([^\]]+)\]\(trigger:([^:\s)]+):([^)\s]+)\)")


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _safe_rel(base: Path, rel: object, label: str) -> tuple[Path | None, str | None]:
    if not _prose(rel):
        return None, f"{label} must be a non-empty relative path"
    p = Path(str(rel))
    if p.is_absolute() or ".." in p.parts:
        return None, f"{label} must be relative inside article directory: {rel}"
    full = (base / p).resolve()
    if not full.is_relative_to(base):
        return None, f"{label} escapes article directory: {rel}"
    if not full.is_file():
        return None, f"{label} not found: {rel}"
    return full, None


def validate_article(data: object, base: Path | None = None, run_oracle: bool = True) -> dict:
    errors: list[str] = []
    if not isinstance(data, dict):
        return {"errors": ["article must be a JSON object"], "summary": {}}

    if type(data.get("schema")) is not int or data["schema"] != 1:
        errors.append("unsupported schema (expected integer 1)")

    for key in ("id", "title", "subtitle"):
        if not _prose(data.get(key)):
            errors.append(f"missing non-empty '{key}'")
    if not _is_num(data.get("reading_minutes")) or float(data["reading_minutes"]) <= 0:
        errors.append("reading_minutes must be a positive number")

    for list_key in ("model_assumptions", "model_boundaries"):
        vals = data.get(list_key)
        if not isinstance(vals, list) or not [x for x in vals if _prose(x)]:
            errors.append(f"{list_key} must be a non-empty list")

    base_res = base.resolve() if base is not None else None
    has_runtime = False
    if data.get("figure_runtime") is not None:
        if base_res is not None:
            rt_path, err = _safe_rel(base_res, data["figure_runtime"], "figure_runtime")
            if err:
                errors.append(err)
            else:
                has_runtime = rt_path is not None
        else:
            rel_s = data["figure_runtime"]
            if not _prose(rel_s) or Path(str(rel_s)).is_absolute() or ".." in Path(str(rel_s)).parts:
                errors.append(f"figure_runtime must be relative inside article directory: {rel_s}")
            else:
                has_runtime = True

    oracle_path: Path | None = None
    if data.get("oracle_script") is not None:
        if base_res is not None:
            oracle_path, err = _safe_rel(base_res, data["oracle_script"], "oracle_script")
            if err:
                errors.append(err)
        else:
            rel_o = data["oracle_script"]
            if not _prose(rel_o) or Path(str(rel_o)).is_absolute() or ".." in Path(str(rel_o)).parts:
                errors.append(f"oracle_script must be relative inside article directory: {rel_o}")

    sections = data.get("sections")
    if not isinstance(sections, list) or len(sections) < 3:
        errors.append("sections must contain at least 3 progressive stages")
        sections = []

    sec_ids: set[str] = set()
    fig_presets: dict[str, dict[str, dict]] = {}
    fig_stage: dict[str, str] = {}
    trigger_refs: list[tuple[str, str, str]] = []

    for i, sec in enumerate(sections):
        if not isinstance(sec, dict) or not _prose(sec.get("id")) or not _prose(sec.get("heading")):
            errors.append(f"sections[{i}]: missing id or heading")
            continue
        sid = sec["id"]
        if sid in sec_ids:
            errors.append(f"duplicate section id: {sid}")
        sec_ids.add(sid)

        paras = sec.get("paragraphs")
        if not isinstance(paras, list) or not [p for p in paras if _prose(p)]:
            errors.append(f"section {sid}: paragraphs must be non-empty")
        else:
            for p in paras:
                if isinstance(p, str):
                    for m in TRIGGER_RE.finditer(p):
                        trigger_refs.append((sid, m.group(2), m.group(3)))

        fig = sec.get("figure")
        if not isinstance(fig, dict):
            errors.append(f"section {sid}: missing figure object")
            continue
        fid = fig.get("id")
        if not _prose(fid):
            errors.append(f"section {sid}: figure missing id")
            continue
        if fid in fig_presets:
            errors.append(f"duplicate figure id: {fid}")
            continue
        stage = fig.get("stage_kind")
        if not _prose(stage):
            errors.append(f"figure {fid}: missing stage_kind")
            continue
        if stage not in BUILTIN_STAGES and not has_runtime:
            errors.append(f"figure {fid}: custom stage_kind '{stage}' requires figure_runtime")
            continue
        for fkey in ("caption", "what_to_notice"):
            if not _prose(fig.get(fkey)):
                errors.append(f"figure {fid}: missing non-empty '{fkey}'")
        ctrls = fig.get("direct_controls")
        if not isinstance(ctrls, list) or not [c for c in ctrls if _prose(c)]:
            errors.append(f"figure {fid}: direct_controls must be non-empty")

        presets = fig.get("presets")
        if not isinstance(presets, list) or len(presets) < 2:
            errors.append(f"figure {fid}: must define at least 2 presets")
            fig_presets[fid] = {}
            continue
        pmap: dict[str, dict] = {}
        for j, pr in enumerate(presets):
            if not isinstance(pr, dict) or not _prose(pr.get("id")) or not _prose(pr.get("label")):
                errors.append(f"figure {fid}.presets[{j}]: missing id or label")
                continue
            pid = pr["id"]
            if pid in pmap:
                errors.append(f"figure {fid}: duplicate preset id '{pid}'")
            params = pr.get("params")
            if not isinstance(params, dict):
                errors.append(f"figure {fid}.preset {pid}: missing params dict")
                continue
            if params in pmap.values():
                errors.append(f"figure {fid}: duplicate preset parameters cannot show a contrast")
            pmap[pid] = params
        fig_presets[fid] = pmap
        fig_stage[fid] = str(stage)

    for sid, tfid, tpid in trigger_refs:
        if tfid not in fig_presets:
            errors.append(f"section {sid}: dangling trigger figure_id '{tfid}'")
        elif tpid not in fig_presets[tfid]:
            errors.append(f"section {sid}: dangling trigger preset_id '{tpid}' for figure '{tfid}'")

    for tr in data.get("triggers", []):
        if isinstance(tr, dict):
            tfid, tpid = tr.get("figure_id"), tr.get("preset_id")
            if tfid not in fig_presets or tpid not in fig_presets.get(tfid, {}):
                errors.append(f"structured trigger unresolved: {tfid}:{tpid}")

    # Optional domain-specific Python oracle
    if run_oracle and oracle_path is not None and not errors:
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=True) as tf:
            json.dump(data, tf, ensure_ascii=False)
            tf.flush()
            try:
                proc = subprocess.run(
                    [sys.executable, str(oracle_path), tf.name],
                    cwd=str(oracle_path.parent),
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                errors.append("oracle_script timed out after 15s")
            else:
                if proc.returncode != 0:
                    errors.append(f"oracle_script exited {proc.returncode}: {proc.stderr.strip()[:240]}")
                else:
                    try:
                        odata = json.loads(proc.stdout)
                    except json.JSONDecodeError as exc:
                        errors.append(f"oracle_script stdout is not valid JSON: {exc}")
                    else:
                        if not isinstance(odata, dict) or not isinstance(odata.get("errors"), list):
                            errors.append("oracle_script must output JSON {'errors': [...]}")
                        else:
                            errors.extend(str(e) for e in odata["errors"])

    summary = {
        "section_count": len(sec_ids),
        "figure_count": len(fig_presets),
        "trigger_count": len(trigger_refs),
        "stages": list(fig_stage.values()),
    }
    return {"errors": errors, "summary": summary}


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("article", type=Path)
    cli.add_argument("--no-oracle", action="store_true")
    args = cli.parse_args()
    data = json.loads(args.article.read_text(encoding="utf-8"))
    res = validate_article(data, base=args.article.parent, run_oracle=not args.no_oracle)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    s = res["summary"]
    print(f"OK: {s['section_count']} sections, {s['figure_count']} figures, {s['trigger_count']} inline triggers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
