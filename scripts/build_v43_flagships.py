"""Build, check or test the eight public standalone v4.3 education works.

  python scripts/build_v43_flagships.py --check
  python scripts/build_v43_flagships.py --rebuild
  python scripts/build_v43_flagships.py --test [--only SKILL]

Build/check run the skill's own trusted builder with a temporary output, using
stdlib Python and no network. The column-space 3D builder also needs Node
(22 in CI, with no npm dependencies). --check never repairs a stale release.
--test runs each work's distinct numerical/content and offline-browser suites.
Install Python Playwright, Chromium (on PATH as chromium), CJK fonts and Poppler;
the courseware-checks workflow pins the CI environment.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from build_v4_demos import PUBLIC, ROOT, verified_html


@dataclass(frozen=True)
class Work:
    skill: str
    name: str
    builder: str
    tests: tuple[str, ...]
    source: str | None = None
    test_args: tuple[str, ...] = ()


WORKS = (
    Work("create-interactive-courseware", "column-space-3d-view.html",
         "examples/column-space-3d/build.py", ("examples/column-space-3d/verify.py",),
         test_args=("--mutations",)),
    Work("exam-prep-coach", "evidence-exam-30.html", "scripts/build_evidence_exam.py",
         ("tests/test_evidence_exam.py",), "examples/four-chapter-evidence-exam.json"),
    Work("socratic-tutor-practice", "vector-witness-dialogue.html", "scripts/build_witness_dialogue.py",
         ("tests/test_witness_dialogue.py",), "examples/rank-witness-bank.json"),
    Work("curriculum-designer", "linalg-review-routes.html", "examples/review-routes/build.py",
         ("tests/test_review_routes.py", "tests/check_review_routes_browser.py")),
    Work("explorable-articles", "quadratic-frame-essay.html", "examples/quadratic-frame/build.py",
         ("tests/test_quadratic_frame.py", "tests/check_quadratic_frame_browser.py")),
    Work("virtual-lab-workbench", "pendulum-boundary-notebook.html", "scripts/build_angle_notebook.py",
         ("tests/test_angle_notebook.py",)),
    Work("research-paper-repro", "nyquist-evidence.html", "scripts/build_reading_brief.py",
         ("tests/test_nyquist_evidence.py",), "examples/nyquist_evidence/study.json"),
    Work("project-based-learning", "sensor-failure-receipt.html",
         "examples/sensor_filter_project/build_receipt.py",
         ("tests/test_failure_receipt.py", "tests/test_receipt_oracle.py")),
)


def build(works: list[Work], rebuild: bool) -> None:
    with tempfile.TemporaryDirectory(prefix="v43-build-") as scratch:
        stale = []
        for work in works:
            owner = ROOT / "skills" / work.skill
            out = Path(scratch) / work.name
            source = [owner / work.source] if work.source else []
            subprocess.run([sys.executable, "-S", owner / work.builder, *source, out], cwd=ROOT, check=True)
            data = out.read_bytes()
            verified_html(work.name, data.decode("utf-8"))
            public = PUBLIC / work.name
            if not public.is_file() or public.read_bytes() != data:
                stale.append(work.name)
            print(f"{work.skill}: {len(data)} bytes; sha256 {sha256(data).hexdigest()}", flush=True)
        if stale and not rebuild:
            raise SystemExit("Missing or stale v4.3 works: " + ", ".join(stale)
                             + "; run python scripts/build_v43_flagships.py --rebuild")
        if rebuild:
            PUBLIC.mkdir(exist_ok=True)
            for name in stale:
                (PUBLIC / name).write_bytes((Path(scratch) / name).read_bytes())
                print(f"Updated examples/{name}")


def test(works: list[Work]) -> None:
    # Keep per-work browser diagnostics, while allowing later suites to run if
    # one fails. The owners' scripts exercise different interactions and oracles.
    failures = []
    for work in works:
        grouped = bool(os.environ.get("GITHUB_ACTIONS"))
        if grouped:
            print(f"::group::{work.skill} / {work.name}", flush=True)
        before = len(failures)
        for script in work.tests:
            env = os.environ.copy()
            if work.skill == "research-paper-repro":
                env["EVIDENCE_ARTIFACT"] = str(PUBLIC / work.name)
            path = Path("skills") / work.skill / script
            print(f"Testing {work.name}: {path}", flush=True)
            if subprocess.run([sys.executable, ROOT / path, *work.test_args], cwd=ROOT, env=env).returncode:
                failures.append(str(path))
        if grouped:
            print("::endgroup::", flush=True)
        print(f"{'PASS' if len(failures) == before else 'FAIL'}: {work.skill} / {work.name}", flush=True)
    if failures:
        raise SystemExit("Failed: " + ", ".join(failures))
    print(f"Passed the individual suites for {len(works)} work(s).")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = cli.add_mutually_exclusive_group(required=True)
    for flag in ("--rebuild", "--check", "--test"):
        mode.add_argument(flag, action="store_true")
    cli.add_argument("--only", choices=[w.skill for w in WORKS], help="select one skill (default: all eight)")
    args = cli.parse_args()
    chosen = [w for w in WORKS if args.only is None or w.skill == args.only]
    if args.test:
        test(chosen)
    else:
        build(chosen, args.rebuild)
