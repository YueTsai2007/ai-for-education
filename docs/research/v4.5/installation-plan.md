# One directory, one working lesson
Static baseline: 0fa5138. This is an acceptance plan, not a passed runtime test.

Each row is a complete install unit under skills/. Copy the whole named directory (not its contents) under ~/.agents/skills/ for a personal Codex installation. Do not overwrite an existing installation silently. From the copied directory, run **python -S** followed by the exact arguments below. Open out.html locally. For Windows use py -3 -S if that is the installed launcher.

|Directory|Builder arguments|What opens|
|---|---|---|
|create-interactive-courseware|examples/column-space-3d/build.py out.html|Three views of column space|
|curriculum-designer|examples/review-routes/build.py out.html|Linear algebra revision routes|
|explorable-articles|examples/quadratic-frame/build.py out.html|Quadratic-form illustrated essay|
|exam-prep-coach|scripts/build_evidence_exam.py examples/four-chapter-evidence-exam.json out.html|Four-chapter practice exam|
|socratic-tutor-practice|scripts/build_witness_dialogue.py examples/rank-witness-bank.json out.html|Guided vector reasoning dialogue|
|virtual-lab-workbench|scripts/build_angle_notebook.py out.html|Pendulum approximation experiment|
|research-paper-repro|scripts/build_reading_brief.py examples/nyquist_evidence/study.json out.html|Nyquist evidence brief, not a reproduction of unrelated papers|
|project-based-learning|examples/sensor_filter_project/build_receipt.py out.html|Sensor-filter project and failure receipt|

Students opening these self-contained outputs need a browser, not Python, npm or an AI account. These commands rebuild specific examples, not arbitrary courses. Python is the builder entry point for all eight. The column-space builder actually calls Node to pre-render three illustrations: Node is **not test-only** for that example. Do not advertise Chromium as a build prerequisite; browser regression suites have separate requirements. Do not impose KaTeX, Reveal.js, Three.js or Playwright on every skill. No global package install. Keep legacy authoring commands and flags intact.

**Docs:** Give both READMEs the same short install and run table and one Windows copy example. Distinguish reading, rebuilding the flagship, and invoking a skill for a new topic. Require skill name and description in SKILL.md; keep recipes and fixtures below the owning directory, not in a new manifest just for discovery. Link one optional author/reference guide per skill. Link README-relative paths from the actual document location.

**Isolation gate:** For each row, copy only the skill to its own new temporary tree, preserving no symlink that resolves outside it. Launch from a different working directory with absolute builder/input/output paths, no checkout in PYTHONPATH/NODE_PATH, explicit output, no network and no site packages. Verify nonempty standalone HTML, no required remote assets, expected semantic heading and byte equality to the checked-in example on the supported toolchain. Keep browser smoke tests separate: open file offline and exercise one meaningful interaction plus keyboard/static fallback. Compare names and examples in both READMEs to the eight real directories and resolve local links/anchors. Negative cases: missing input, malformed JSON, unavailable Node on the affected path, existing destination. Give actionable error and a nonzero exit; never replace an existing install to recover. Keep the existing root-level gallery rebuild and regression checks as separate backward-compatibility gates.

Avoid no-argument sample builders after copying: some existing fallback paths use HERE.parents[3] to locate the source repository gallery. Explicit output paths prevent writing outside the copied skill. The full-checkout driver scripts/build_v43_flagships.py (--check, --rebuild or --test; optional --only SKILL) is a maintainer command, not an installed skill command.
