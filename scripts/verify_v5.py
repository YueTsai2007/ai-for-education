"""Local technical candidate gate; see docs/v5-integration-runner.md."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess as sp
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = "7457c7150bbfe5ef9bdded9c1fc7d2d13c717b36"
WORKS = """column-space-3d-view.html evidence-exam-30.html linalg-review-routes.html
nyquist-evidence.html pendulum-boundary-notebook.html quadratic-frame-essay.html
sensor-failure-receipt.html vector-witness-dialogue.html""".split()
ENTRIES = "index.html index.en.html learning-path.html learning-path.en.html".split()
SEALED = "evals/v4.2/comparison/verify.py"
PYTHON = sys.executable
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
SHA = lambda b: hashlib.sha256(b).hexdigest()


def run(*args, cwd=ROOT):
    print("+", *args, flush=True)
    sp.run(args, cwd=cwd, env=ENV, check=True)


def historical(tmp):
    check = sp.run(["git", "cat-file", "-e", BASE + "^{commit}"], cwd=ROOT,
                   stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    if check.returncode:
        return False
    skill = "skills/exam-prep-coach"
    scopes = [skill + "/" + name for name in ("SKILL.md", "assets", "scripts", "references")]
    records = sp.check_output(["git", "ls-tree", "-rz", BASE, "--", *scopes], cwd=ROOT)
    for record in records.split(b"\0"):
        if not record:
            continue
        info, raw = record.split(b"\t", 1)
        mode, kind, oid = info.split()
        path = Path(os.fsdecode(raw))
        if (kind != b"blob" or mode not in (b"100644", b"100755")
                or path.is_absolute() or ".." in path.parts or not path.is_relative_to(skill)):
            raise ValueError("Invalid sealed source entry")
        target = tmp / path
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(sp.check_output(["git", "cat-file", "blob", oid], cwd=ROOT))
    run(PYTHON, SEALED, "--check-skill", tmp / skill)
    return True


def public_pack(tmp):
    packages = []
    for number in ("one", "two"):
        dest = tmp / number / "reader.zip"
        run(PYTHON, "scripts/build_v45_reader_bundle.py", "--shelf", "--output", dest)
        packages.append(dest)
    if packages[0].read_bytes() != packages[1].read_bytes():
        raise ValueError("Reader archive differs across two fresh builds")
    manifest = {}
    with zipfile.ZipFile(packages[0]) as z:
        if sorted(z.namelist()) != sorted(WORKS + ENTRIES):
            raise ValueError("Unexpected, missing, or duplicate reader archive member")
        for member in z.infolist():
            name = member.filename
            if member.create_system != 3 or not stat.S_ISREG(member.external_attr >> 16):
                raise ValueError("Not a regular file: " + name)
            data = z.read(member)
            if name in WORKS:
                src = ROOT / "examples" / name
                if src.is_symlink() or src.read_bytes() != data:
                    raise ValueError("Public work does not match independent source: " + name)
            manifest[name] = SHA(data)
    return {"archive_sha256": SHA(packages[0].read_bytes()), "members_sha256": manifest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="also run browser and isolated offline builds")
    parser.add_argument("--manifest", type=Path, help="write a NEW external public artifact hash JSON")
    a = parser.parse_args()
    if sys.flags.optimize or os.environ.get("PYTHONOPTIMIZE") not in (None, "", "0"):
        parser.error("Python optimization disables test assertions; unset PYTHONOPTIMIZE and omit -O")
    if a.manifest and (a.manifest.resolve().is_relative_to(ROOT) or a.manifest.exists()):
        parser.error("--manifest must be a new file outside this repository")
    if not all(shutil.which(tool) for tool in ("node", "git")):
        print("BLOCKED: Node.js and Git are required", file=sys.stderr)
        return 2
    if a.full and (not sys.platform.startswith("linux") or
                   sp.run([PYTHON, "-c", "import playwright.sync_api"], env=ENV).returncode):
        print("BLOCKED: full gate requires Linux offline isolation and Python Playwright", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="edu-v5-") as td:
        tmp = Path(td)
        run(PYTHON, SEALED, "--sealed")
        has_history = historical(tmp)
        if not has_history:
            print("BLOCKED historical source: fixed v4.2 commit absent", flush=True)
        for script in ("scripts/build_v43_flagships.py", "scripts/build_v4_demos.py",
                       "scripts/build_v45_shelf.py"):
            run(PYTHON, script, "--check")
        run(PYTHON, "interop/v1/pack.py", "--check", "--sync-skills")
        run("node", "interop/v1/test.cjs")
        run(PYTHON, "-m", "unittest", "discover", "-s", "evals/v4.2/comparison", "-p", "test_verify.py")
        for args in (("validate.py", "roster.csv", "responses.csv"), ("-m", "unittest", "test_validate")):
            run(PYTHON, *args, cwd=ROOT / "evals/v4.6")
        manifest = public_pack(tmp)
        if a.full:
            legacy = (
                ("socratic-tutor-practice", "test_tutor_practice"),
                ("research-paper-repro", "test_paper_repro"),
                ("curriculum-designer", "test_curriculum"),
                ("explorable-articles", "test_explorable_article"),
                ("virtual-lab-workbench", "test_virtual_lab"),
                ("project-based-learning", "test_pbl"),
                ("exam-prep-coach", "test_exam_prep"),
            )
            for skill, test in legacy:
                run(PYTHON, f"skills/{skill}/tests/{test}.py")
            run(PYTHON, "evals/v4.2/verify.py", "--browser", "--print-pdf", tmp / "historical-proof.pdf")
            run(PYTHON, "scripts/test_v45_standalone.py", "--offline")
            run(PYTHON, "scripts/build_v43_flagships.py", "--test")
            for script in ("scripts/test_v45_shelf.py", "scripts/test_v45_reader_bundle.py",
                           "interop/v1/test_browser.py",
                           "skills/exam-prep-coach/tests/test_exam_bookmark.py",
                           "skills/curriculum-designer/tests/check_rank_bookmark_browser.py",
                           "skills/socratic-tutor-practice/tests/test_receipt_clinic.py",
                           "interop/v1/test_roundtrip.py",
                           "docs/research/v4.6/check_learning.py",
                           "skills/research-paper-repro/tests/test_v46_sample_access.py"):
                run(PYTHON, script)
            for name in ("verify_terrain.py", "terrain-lesson.html"):
                shutil.copyfile(ROOT / "evals/v4.6-quality" / name, tmp / name)
            run(PYTHON, tmp / "verify_terrain.py", cwd=tmp)
        print(json.dumps(manifest, indent=2, sort_keys=True))
        if a.manifest:
            with a.manifest.open("x", encoding="utf8") as f:
                json.dump(manifest, f, indent=2, sort_keys=True)
                f.write("\n")
        print("Technical scope only. Eight independent builds and three-work browser journey:",
              "tested" if a.full else "NOT tested in quick mode",
              "| reader approval, human learning effects and remote CI: NOT assessed")
        return 0 if has_history else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (sp.CalledProcessError, OSError, ValueError, zipfile.BadZipFile) as e:
        print("FAILED:", e, file=sys.stderr)
        sys.exit(1)
