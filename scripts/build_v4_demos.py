"""Build and verify all seven standalone v4 education-form demos from their skill builders.

python scripts/build_v4_demos.py --rebuild
python scripts/build_v4_demos.py --check

For the eight separate v4.3 flagships, see scripts/build_v43_flagships.py.
Requires Python 3.10+ stdlib only (no browser, npm packages, or network access).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "examples"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    parent = str(path.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    spec.loader.exec_module(mod)
    return mod


class _ResourceScanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.external: list[tuple[str, str]] = []
        self.has_csp = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = dict(attrs)
        if tag == "meta" and (d.get("http-equiv") or "").lower() == "content-security-policy" and d.get("content"):
            self.has_csp = True
        if tag == "link":
            ref = d.get("href")
        elif tag in {"script", "img", "iframe", "audio", "video", "source"}:
            ref = d.get("src")
        else:
            ref = None
        if ref and not ref.startswith(("#", "data:")):
            self.external.append((tag, ref))
        if d.get("srcset"):
            self.external.append((tag, "srcset"))


def verified_html(name: str, text: str) -> bytes:
    low = text.lower()
    if not low.lstrip().startswith("<!doctype html>") or "</html>" not in low:
        raise ValueError(f"{name}: not a standalone HTML document")
    scanner = _ResourceScanner()
    scanner.feed(text)
    if not scanner.has_csp:
        raise ValueError(f"{name}: missing Content-Security-Policy meta tag")
    if scanner.external:
        raise ValueError(f"{name}: external resources forbidden: {scanner.external}")
    return text.encode("utf-8")


def render_all() -> dict[str, bytes]:
    bp = _load_module("v4_build_practice", ROOT / "skills/socratic-tutor-practice/scripts/build_practice.py")
    br = _load_module("v4_build_brief", ROOT / "skills/research-paper-repro/scripts/build_reading_brief.py")
    bm = _load_module("v4_build_roadmap", ROOT / "skills/curriculum-designer/scripts/build_roadmap.py")
    ba = _load_module("v4_build_article", ROOT / "skills/explorable-articles/scripts/build_article.py")
    bv = _load_module("v4_build_lab", ROOT / "skills/virtual-lab-workbench/scripts/build_virtual_lab.py")
    bl = _load_module("v4_build_pbl", ROOT / "skills/project-based-learning/scripts/build_pbl_studio.py")
    be = _load_module("v4_build_exam", ROOT / "skills/exam-prep-coach/scripts/build_exam_studio.py")

    bank = json.loads((ROOT / "skills/socratic-tutor-practice/examples/cross_discipline_bank.json").read_text(encoding="utf-8"))
    study_path = ROOT / "skills/research-paper-repro/examples/polyak_momentum/study.json"
    curriculum = json.loads(
        (ROOT / "skills/curriculum-designer/examples/signals_optimization_track.json").read_text(encoding="utf-8")
    )
    essay_path = ROOT / "skills/explorable-articles/examples/camera_optics_essay.json"
    lab_path = ROOT / "skills/virtual-lab-workbench/examples/rlc_resonance_lab.json"
    proj_path = ROOT / "skills/project-based-learning/examples/sensor_filter_project/project.json"
    exam = json.loads((ROOT / "skills/exam-prep-coach/examples/linear_algebra_final_mock.json").read_text(encoding="utf-8"))

    return {
        "tutor-practice-demo.html": verified_html("tutor-practice-demo.html", bp.build_html(bank)),
        "paper-repro-demo.html": verified_html("paper-repro-demo.html", br.build_brief_html(study_path)),
        "curriculum-roadmap-demo.html": verified_html("curriculum-roadmap-demo.html", bm.build_roadmap_html(curriculum)),
        "explorable-article-demo.html": verified_html("explorable-article-demo.html", ba.build_article_html(essay_path)),
        "virtual-lab-demo.html": verified_html("virtual-lab-demo.html", bv.build_lab_html(lab_path)),
        "pbl-studio-demo.html": verified_html("pbl-studio-demo.html", bl.build_pbl_html(proj_path)),
        "exam-prep-demo.html": verified_html("exam-prep-demo.html", be.build_exam_html(exam)),
    }


def sync(rebuild: bool) -> None:
    outputs = render_all()
    if rebuild:
        PUBLIC.mkdir(parents=True, exist_ok=True)
        for name, data in outputs.items():
            (PUBLIC / name).write_bytes(data)

    mismatches = [
        name
        for name, data in outputs.items()
        if not (PUBLIC / name).is_file() or (PUBLIC / name).read_bytes() != data
    ]
    if mismatches:
        raise SystemExit(
            "Missing or stale v4 demos: " + ", ".join(mismatches) + "; run python scripts/build_v4_demos.py --rebuild"
        )
    for name, data in outputs.items():
        print(f"Verified {name}: {len(data)} bytes, SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rebuild", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = cli.parse_args()
    sync(args.rebuild)
