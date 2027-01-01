"""Validate an explorable-articles essay JSON (triggers, progressive stages, optics oracle, boundaries)."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ALLOWED_STAGES = {"bare-sensor", "pinhole", "thin-lens", "aperture-dof"}
TRIGGER_RE = re.compile(r"\[([^\]]+)\]\(trigger:([^:\s)]+):([^)\s]+)\)")


def _prose(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def solve_pinhole(so_mm: float, si_mm: float, d_mm: float, d_ref_mm: float = 24.0) -> dict:
    blur_mm = d_mm * (so_mm + si_mm) / so_mm
    rel_flux = (d_mm / d_ref_mm) ** 2
    return {"blur_mm": blur_mm, "rel_flux": rel_flux}


def solve_thin_lens(f_mm: float, so_mm: float, sensor_mm: float, f_number: float) -> dict:
    if so_mm <= f_mm:
        raise ValueError(f"so_mm ({so_mm}) must be > f_mm ({f_mm}) for a real image")
    si_mm = (f_mm * so_mm) / (so_mm - f_mm)
    mag = -si_mm / so_mm
    aperture_mm = f_mm / f_number
    coc_mm = aperture_mm * abs(sensor_mm - si_mm) / si_mm
    return {
        "si_mm": si_mm,
        "magnification": mag,
        "aperture_mm": aperture_mm,
        "coc_mm": coc_mm,
    }


def solve_aperture_dof(f_mm: float, focus_so_mm: float, test_so_mm: float, f_number: float, n_ref: float = 1.4) -> dict:
    sensor_mm = (f_mm * focus_so_mm) / (focus_so_mm - f_mm)
    res = solve_thin_lens(f_mm, test_so_mm, sensor_mm, f_number)
    res["sensor_mm"] = sensor_mm
    res["rel_flux"] = (n_ref / f_number) ** 2
    return res


def validate_article(data: object) -> dict:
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
        if stage not in ALLOWED_STAGES:
            errors.append(f"figure {fid}: invalid stage_kind '{stage}'")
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
            pmap[pid] = params
            # Physics oracle verification per stage
            exp = pr.get("expect")
            if isinstance(exp, dict):
                try:
                    if stage == "pinhole":
                        actual = solve_pinhole(params["so_mm"], params["si_mm"], params["d_mm"])
                    elif stage == "thin-lens":
                        actual = solve_thin_lens(params["f_mm"], params["so_mm"], params["sensor_mm"], params["f_number"])
                    elif stage == "aperture-dof":
                        actual = solve_aperture_dof(
                            params["f_mm"], params["focus_so_mm"], params["test_so_mm"], params["f_number"]
                        )
                    else:
                        actual = {}
                    for mk, mv in exp.items():
                        if mk in actual and _is_num(mv):
                            if abs(actual[mk] - float(mv)) > 0.05:
                                errors.append(
                                    f"figure {fid}.preset {pid}: {mk} expected {mv}, physics gives {actual[mk]:.4f}"
                                )
                except (KeyError, ValueError, ZeroDivisionError) as exc:
                    errors.append(f"figure {fid}.preset {pid}: optics error: {exc}")

        fig_presets[fid] = pmap
        fig_stage[fid] = stage

    # Verify pinhole trade-off monotonicity if pinhole figure present
    for fid, st in fig_stage.items():
        if st == "pinhole":
            pts = []
            for pid, params in fig_presets[fid].items():
                if all(k in params for k in ("so_mm", "si_mm", "d_mm")):
                    pts.append((params["d_mm"], solve_pinhole(params["so_mm"], params["si_mm"], params["d_mm"])))
            pts.sort(key=lambda x: x[0])
            for (d1, r1), (d2, r2) in zip(pts, pts[1:]):
                if d2 > d1 and not (r2["blur_mm"] > r1["blur_mm"] and r2["rel_flux"] > r1["rel_flux"]):
                    errors.append(f"figure {fid}: pinhole trade-off violated between d={d1} and d={d2}")

    # Check all inline triggers resolve cleanly
    for sid, tfid, tpid in trigger_refs:
        if tfid not in fig_presets:
            errors.append(f"section {sid}: dangling trigger figure_id '{tfid}'")
        elif tpid not in fig_presets[tfid]:
            errors.append(f"section {sid}: dangling trigger preset_id '{tpid}' for figure '{tfid}'")

    # Optional structured triggers list
    for tr in data.get("triggers", []):
        if isinstance(tr, dict):
            tfid, tpid = tr.get("figure_id"), tr.get("preset_id")
            if tfid not in fig_presets or tpid not in fig_presets.get(tfid, {}):
                errors.append(f"structured trigger unresolved: {tfid}:{tpid}")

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
    args = cli.parse_args()
    data = json.loads(args.article.read_text(encoding="utf-8"))
    res = validate_article(data)
    if res["errors"]:
        for e in res["errors"]:
            print("ERROR:", e, file=sys.stderr)
        return 1
    s = res["summary"]
    print(f"OK: {s['section_count']} sections, {s['figure_count']} figures, {s['trigger_count']} inline triggers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
