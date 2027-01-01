# AI for Education

**English** · [简体中文](README.zh-CN.md)

[Root Skill entrypoint](SKILL.md): choose a teaching mode based on the learning goal and then load its specialized Skill.

Build offline lessons, experiments and practice sessions from lecture notes, papers or problem sets. Each of the eight Agent Skills works independently. Students can open the resulting HTML in a browser without installing the authoring tools. Most examples and authoring guides are in Chinese.

[Try six short lessons](examples/all.html) · [Choose a skill](#choose-a-skill) · [Install](#install-a-skill) · [Run the checks](#verification) · [Changelog](CHANGELOG.md)

[v4.2 engineering checks](evals/v4.2/README.md) cover the four-chapter linear algebra review, offline exam and A4 printout. Two independent AI reviewers scored [six sealed first drafts](evals/v4.2/comparison/reviews/README.md) for the same task. Both gave the three control drafts an average of **14.33/16** and the three Skill drafts **15.00/16**. All three Skill drafts had a live exam timer; none of the controls did. Visual design and creativity scores were tied. No teachers or learners took part.

The [v4.3–v5.0 roadmap (中文)](docs/roadmap-v4.3-v5.md) uses one working branch, `astra/v4.2`, throughout.

## Technical integration candidate · v5 (not a release)

[Readiness ledger](docs/v5-readiness.md) and [integration gate](docs/v5-integration-runner.md) separate deterministic engineering checks from textbook design approval and genuine human learning evidence. Current editorial direction remains open for further revision; the public artifacts are not a claim of artistic parity or educational efficacy.

## Quality and accessibility · v4.6 candidate

[Accessibility and evaluation status (中文)](docs/v4.6-status.md): browser task checks and a creative teaching rubric are distinct from teacher/learner evidence. The consented-pilot package contains empty records; no human learning effects are claimed.

## Start reading · v4.5 candidate

Open the [English reading shelf](examples/index.en.html) or [中文读本目录](examples/index.html) from a local checkout. The three-chapter [learning path](examples/learning-path.en.html) opens independent works without transferring data. The works themselves are primarily Chinese. For authors, use the [installation and independent build guide](docs/v4.5-installation.en.md). A reader ZIP contains only public lesson files, not the Skill sources.

## A learning thread · v4.4 candidate

[The file-based learning journey (中文)](docs/v4.4-learning-linkage.md) connects exam, planning and tutoring only when the learner chooses to export and import a minimal receipt. Returned evidence is a source report alongside the original work, never a rewritten score. The [eight-work editorial revision (中文)](docs/v4.4-editorial-retrospective.md) traces which mechanisms from excellent examples actually appear in the redesigned textbook pages, what changed, and what still remains below the benchmark.

## Eight offline works to try · v4.3 candidate

Download a raw HTML file, then open it locally. Choose by **what the learner needs to do next**:

| I want to… | Open this work |
|---|---|
| Distinguish two spatial points whose overhead shadows coincide | [Do coincident shadows imply a solution?](examples/column-space-3d-view.html) |
| Choose two beginner micro-lessons and a problem-type map, or take a blank timed paper and find missing steps | [30-minute exam and step rubric](examples/evidence-exam-30.html) |
| Learn vectors and rank from two tiny exercises, then explain why two spaces differ | [Vector witness dialogue](examples/vector-witness-dialogue.html) |
| Use an entry question to choose the next station within a 30- or 60-minute budget | [30- and 60-minute review routes](examples/linalg-review-routes.html) |
| Follow one point through a change of coordinates | [Quadratic forms: turn the ruler, not the point](examples/quadratic-frame-essay.html) |
| Choose the next measurement to bracket an error threshold | [Pendulum boundary notebook](examples/pendulum-boundary-notebook.html) |
| Decide whether a short window or a low sampling rate explains a residual | [Sampling evidence spread](examples/nyquist-evidence.html) |
| Revise a design against a failed contract and test the same submission again | [Sensor filter failure receipt](examples/sensor-failure-receipt.html) |

[Author’s field guide (中文)](docs/v4.3-methodology.md): eight ways to turn a source into a teaching decision, a counterexample and an acceptance check. For instance, a longform article should earn each new figure; a plan should earn each optional detour. [Bartosz benchmark](docs/research/v4.3/bartosz-benchmark.md) and [portfolio visual review](docs/research/v4.3/portfolio-visual-review.md) document observed strengths, revisions and remaining gaps; they do not certify artistic parity or learner outcomes.

**Competitive and framework decisions:** [seven education projects](docs/research/v4.4/competitive-synthesis.md) and [eight framework choices](docs/research/v4.4/education-frameworks.md) inform the next revision. Teaching slides use one focus per page; other formats retain their own reading flow. Adopt a dependency when it improves the learner experience, not merely to increase technical complexity.

**Public-release scope:** The eight public examples include the independent column-space lesson as the courseware representative. The full textbook-aligned review is a separately verified private deliverable, not part of this repository; its source and evidence are not redistributed. See the [public 3D design study](docs/research/v4.3/v43-3d-learning-plan.md) and [candidate verification record](docs/v4.3-verification.md). The first public checkpoint passed [CI](https://github.com/YueTsai2007/ai-for-education/actions/runs/53109509024); the following refinements require their own run. No human learning-effect trial has been performed.

## Start with a question

What happens to the voltage across a charged ideal capacitor when you disconnect it? Ask students to predict the result, then open the [RC experiment](skills/create-interactive-courseware/examples/rc-studio.html) and compare two switch positions from the same initial state. Ask them to identify the current path that would allow the voltage to change.

On GitHub, download the raw HTML file and open it locally. The [24-page collection](examples/all.html) covers RC charging, common-emitter amplification, eigendirections, sine projection, optical fiber cutoff and laser absorption spectroscopy. On page 13, drag the cursor across the signal, trial wave and product. Can one positive sample establish the sign of the integral?

![A shared time cursor links the signal, trial wave and their product](examples/layout-preview.jpg)

[Mobile view](examples/mobile-preview.jpg) · [Eigendirections](examples/eigen-preview.jpg) · [RC experiment](examples/rc-preview.jpg)

## Choose a skill

| Skill | What students do | Offline example |
|---|---|---|
| [create-interactive-courseware](skills/create-interactive-courseware/SKILL.md) | Test competing explanations and solve a new problem without hints. | [Fiber cutoff](examples/fiber-studio.html) |
| [explorable-articles](skills/explorable-articles/SKILL.md) | Change an optical system while reading. The second example uses Fourier partial sums. | [Pinhole and aperture](examples/explorable-article-demo.html) |
| [virtual-lab-workbench](skills/virtual-lab-workbench/SKILL.md) | Predict a result, record points and compare them with theory. The second lab models a pendulum. | [Series RLC resonance](examples/virtual-lab-demo.html) |
| [socratic-tutor-practice](skills/socratic-tutor-practice/SKILL.md) | Identify a misconception, request hints and try an independent transfer problem. | [Cross-subject practice](examples/tutor-practice-demo.html) |
| [research-paper-repro](skills/research-paper-repro/SKILL.md) | Check numerical claims against a local experiment and examine a failed assumption. Also includes Nyquist sampling. | [Polyak momentum](examples/paper-repro-demo.html) |
| [project-based-learning](skills/project-based-learning/SKILL.md) | Compare implementations, record design trade-offs and check milestones. Also includes an LRU cache. | [Causal filtering](examples/pbl-studio-demo.html) |
| [exam-prep-coach](skills/exam-prep-coach/SKILL.md) | Take a timed mock exam, then review errors by cause. | [Linear algebra exam](examples/exam-prep-demo.html) |
| [curriculum-designer](skills/curriculum-designer/SKILL.md) | Plan prerequisites and weekly hours, then track completed modules. | [Six weeks of signals and optimization](examples/curriculum-roadmap-demo.html) |

The seven additional v4 skills include 11 worked examples. Four support local extensions for diagrams, instruments or experiments. Only run scripts and plugins you trust. Path validation restricts file locations but does not sandbox execution.

## Install a skill

From the repository root, copy the entire skill directory into a client that supports Agent Skills. For Codex, set `skill` to any name in the table. This command skips an existing installation.

```sh
skill=create-interactive-courseware
mkdir -p ~/.agents/skills
test ! -e "$HOME/.agents/skills/$skill" && cp -R "skills/$skill" ~/.agents/skills/
```

Example request after installation

> Use $create-interactive-courseware to build an offline lesson from my notes and exercises. The students know Ohm’s law but confuse an open switch with a short circuit. Ask for a prediction before showing the voltage trace. Finish with a different circuit and no hints.

### Build directly

Python 3.10 or later is sufficient for the default build. Native MathML needs no Node.js package. Edit the source lesson and regenerate the output. Files under the top-level `examples/` directory are published copies.

```bash
cd skills/create-interactive-courseware
python examples/course.py out
python scripts/build.py out/rc.json out/lesson.html
```

For optional TeX rendering, run the following from the repository root with your own lesson JSON.

```bash
cd skills/create-interactive-courseware
npm install --prefix vendor --ignore-scripts katex@0.16.22
python scripts/build.py lesson.json lesson.html --katex vendor/node_modules/katex
```

Add `--reveal vendor/node_modules/reveal.js` for a local Reveal.js 5.x installation. See the [runtime guide](skills/create-interactive-courseware/references/runtime.md) for the flat section format, rendering options and regression commands.

## Design and review a lesson

Start with a decision the learner should be able to make independently. Identify a plausible wrong explanation and find a condition where the two predictions differ. For example, doubling resistance changes the charging time of an ideal RC circuit, while the final voltage stays the same. Show students the interval where the distinction is visible.

| Authoring question | Guide |
|---|---|
| Which evidence distinguishes two explanations? | [Teaching design](skills/create-interactive-courseware/references/teaching-design.md), [intuition](skills/create-interactive-courseware/references/intuition.md) and [seven approaches](skills/create-interactive-courseware/references/seven-methods.md) |
| How should the lesson use the supplied material? | [Source material](skills/create-interactive-courseware/references/teaching.md), [evidence map](skills/create-interactive-courseware/references/evidence-map.md) and [transfer activities](skills/create-interactive-courseware/references/activities.md) |
| How can learners follow an object through a transition? | [Continuous scenes](skills/create-interactive-courseware/references/continuous-scenes.md), [equation links](skills/create-interactive-courseware/references/math-and-links.md) and [linked probes](skills/create-interactive-courseware/assets/runtime/linked-probe.js) |
| Does a change affect the camera or the physical model? | [Spatial models](skills/create-interactive-courseware/references/spatial-models.md), [model limits](skills/create-interactive-courseware/references/models.md) and [scientific illustration](skills/create-interactive-courseware/references/scientific-illustration.md) |
| Which layout keeps the evidence together? | [Design system](skills/create-interactive-courseware/references/design-system.md) and [composition recipes](skills/create-interactive-courseware/references/composition-recipes.md) |
| Can a reader interpret signs and labels on a phone? | [Visual review](skills/create-interactive-courseware/references/visual-editorial-review.md), [six review perspectives](skills/create-interactive-courseware/references/review-cycle.md) and [release review](skills/create-interactive-courseware/references/review-release.md) |

The fiber example uses orthographic SVG projection. Rotate it, change the core radius, then change the wavelength at fixed radius. The model illustrates a cutoff criterion. It does not solve the optical field. The optional Three.js adapter has separate tests for clipping and fallback behavior.

### Scientific diagrams

- [Math and data](skills/create-interactive-courseware/references/math-data-illustration.md) · [Try coordinate transforms and missing data](examples/scientific-plot-demo.html). Check scale and perpendicularity when resizing.
- [Engineering drawings](skills/create-interactive-courseware/references/engineering-illustration.md) · [Swap meter leads or reverse the supply](examples/engineering-divider-demo.html). Track the difference between a measurement convention and a circuit change.
- [Annotation layout](skills/create-interactive-courseware/references/annotation-layout.md) · [Explore queue order and shortest paths](examples/annotation-graph-demo.html). Move labels while preserving graph geometry.

See [discipline conventions](skills/create-interactive-courseware/references/discipline-figure-standards.md), [visual research](skills/create-interactive-courseware/references/visual-research.md) and [sources](skills/create-interactive-courseware/references/sources.md). The drawing tools leave model selection and scientific checks to the author.

### Eight teaching references

- [Ciechanowski on cameras](https://ciechanow.ski/cameras-and-lenses/) — Start with a bare sensor so the need for a lens becomes clear.
- [3Blue1Brown on Fourier transforms](https://www.3blue1brown.com/lessons/fourier-transforms/) — Connect winding speed and center of mass to the formula.
- [Distill on t-SNE](https://distill.pub/2016/misread-tsne/) — Compare known inputs with their projections to expose misleading patterns.
- [PhET Wave Interference](https://phet.colorado.edu/en/simulations/wave-interference) — Pick one location and vary one factor.
- [Mathigon on rigid transformations](https://mathigon.org/course/transformations/rigid) — Move from identifying a reflection to constructing one.
- [Tufte on evidence](https://www.edwardtufte.com/book/beautiful-evidence/) and [Tufte CSS](https://edwardtufte.github.io/tufte-css/) — Keep captions close to the observations they explain.
- [IBM 2x Grid](https://www.ibm.com/design/language/2x-grid/) — Align the equation, drawing and prose.
- [OpenStax on Kirchhoff’s rules](https://openstax.org/books/university-physics-volume-2/pages/10-3-kirchhoffs-rules) and [Interactive Linear Algebra](https://textbooks.math.gatech.edu/ila/diagonalization.html) — Make sign conventions and mathematical conditions explicit.

These references illustrate teaching choices. Check permissions before reusing any source material.

### Existing interfaces

Scoped `.cw-compose` layouts and empty `data-tex` placeholders support optional composition and equation rendering. Authors define the links between formulas and diagrams. Persistent `lab({scene:{mount}})` scenes support snapshots and cleanup alongside the original `render/mount` API. The optional `data-inquiry` and `form[data-transfer]` interfaces track answers and hints within a document.

## Verification

See the [v4.1 teaching review](docs/v4.1-review.md) for evidence rules, counterexamples and compatibility notes (Chinese).

Check [GitHub Actions](.github/workflows/courseware-checks.yml) for the environment and [workflow runs](https://github.com/YueTsai2007/ai-for-education/actions/workflows/courseware-checks.yml) for the exact commit. Browser checks use Playwright and Chromium on PATH. The optional spatial checks also need `three@0.180.0` on `NODE_PATH`.

From the repository root, compare published files with their builders. Use `--rebuild` after intentional source changes. Capturing previews also needs Pillow, Chromium and CJK fonts.

```sh
python scripts/refresh_examples.py --check
python scripts/build_figure_demos.py --check
python scripts/refresh_examples.py --capture /tmp/courseware-public-previews
```

Run the seven v4 suites from the repository root. They include negative cases and offline browser checks.

```sh
python3 -W error scripts/build_v4_demos.py --check
python3 -W error skills/explorable-articles/tests/test_explorable_article.py
python3 -W error skills/virtual-lab-workbench/tests/test_virtual_lab.py
python3 -W error skills/socratic-tutor-practice/tests/test_tutor_practice.py
python3 -W error skills/research-paper-repro/tests/test_paper_repro.py
python3 -W error skills/project-based-learning/tests/test_pbl.py
python3 -W error skills/exam-prep-coach/tests/test_exam_prep.py
python3 -W error skills/curriculum-designer/tests/test_curriculum.py
```

For courseware checks, run this block from the repository root.

```sh
cd skills/create-interactive-courseware
node tests/timeline.cjs
python tests/skill_decisions.py
python scripts/contrast.py tests/fixtures/contrast.json
python scripts/build_studio.py ../../examples/fiber-studio.html --check
python tests/fiber_studio.py ../../examples/fiber-studio.html
python tests/scene_tools.py
python tests/check_teaching_contrasts.py
node tests/linked_probe.cjs
python tests/evidence_map.py
python tests/editorial_review.py
```

Follow the [release gates](skills/create-interactive-courseware/references/release-gates.md) and [regression catalog](skills/create-interactive-courseware/references/regression-catalog.md). From the courseware skill directory, `python scripts/release_gate.py path/to/release.json` checks file digests, required evidence and closure of blocking issues. Inspect labels, signs, units and controls in the actual rendered states. Track anything left untested. See the [routing scenarios](skills/create-interactive-courseware/tests/skill-routing.md) and [v3.1 verification notes](docs/v3.1-verification.md).

### How to interpret the results

- A reproduced claim cites regular experiments by default. For an explicit failure case, set `"evidence_kind": "counterexample"` on the claim and cite only counterexample IDs. Review older studies before adding this field. See [evidence rules](skills/research-paper-repro/references/repro-verification.md).
- The paper examples cover a quadratic objective and ideal sampling. The optics example omits diffraction and aberrations. The RLC bench omits parasitics. The pendulum uses an AGM period calculation and a simplified cosine animation.
- Project benchmarks use synthetic inputs. Completion data, study hours and practice scores cannot establish lasting mastery or predict exam performance.
- Historical v2.4 browser checks covered desktop, portrait and landscape layouts. The [v2.5](https://github.com/YueTsai2007/ai-for-education/actions/runs/53003322787) and [v2.6](https://github.com/YueTsai2007/ai-for-education/actions/runs/53003946518) runs apply only to those revisions. Automated checks do not establish accessibility compliance or learning outcomes.

[License](LICENSE)
