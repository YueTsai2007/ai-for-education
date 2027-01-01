"""Unit, negative-control, and offline Playwright tests for curriculum-designer."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
EXAMPLE_PATH = SKILL_DIR / "examples" / "signals_optimization_track.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_roadmap  # noqa: E402
import validate_curriculum  # noqa: E402


def test_validator_and_negatives() -> None:
    data = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    res = validate_curriculum.validate_curriculum(data)
    assert not res["errors"], f"Unexpected errors: {res['errors']}"
    s = res["summary"]
    assert s["module_count"] == 8
    assert s["total_hours"] == 28.0
    assert s["layers"]["m-eigen-cw"] == 0
    assert s["layers"]["m-capstone"] > s["layers"]["m-opt-diag"] > s["layers"]["m-polyak-repro"]

    # Negative control 1: DAG cycle
    bad1 = copy.deepcopy(data)
    bad1["modules"][0]["prerequisites"] = ["m-eigen-tutor"]
    e1 = validate_curriculum.validate_curriculum(bad1)["errors"]
    assert any("cycle" in e for e in e1), e1

    # Negative control 2: missing prerequisite
    bad2 = copy.deepcopy(data)
    bad2["modules"][0]["prerequisites"] = ["nonexistent"]
    e2 = validate_curriculum.validate_curriculum(bad2)["errors"]
    assert any("unknown prerequisite" in e for e in e2), e2

    # Negative control 3: prerequisite scheduled in later week
    bad3 = copy.deepcopy(data)
    bad3["modules"][0]["week"] = 3  # m-eigen-cw after m-eigen-tutor (week 2)
    e3 = validate_curriculum.validate_curriculum(bad3)["errors"]
    assert any("scheduled before prerequisite" in e for e in e3), e3

    # Negative control 4: weekly overload
    bad4 = copy.deepcopy(data)
    bad4["modules"][0]["estimated_hours"] = 5.0  # week 1 becomes 7.5 > 6
    e4 = validate_curriculum.validate_curriculum(bad4)["errors"]
    assert any("max_hours_per_week" in e for e in e4), e4

    # Negative control 5: uncovered outcome
    bad5 = copy.deepcopy(data)
    bad5["outcomes"].append({"id": "out-ghost", "statement": "未覆盖目标"})
    e5 = validate_curriculum.validate_curriculum(bad5)["errors"]
    assert any("uncovered outcomes" in e for e in e5), e5

    # Negative control 6: invalid skill routing mismatch
    bad6 = copy.deepcopy(data)
    bad6["modules"][0]["recommended_skill"] = "wrong-skill"
    e6 = validate_curriculum.validate_curriculum(bad6)["errors"]
    assert any("must route to" in e for e in e6), e6

    # Verify all 7 supported teaching forms validate cleanly
    all7 = copy.deepcopy(data)
    all7["total_hours_budget"] = 60
    all7["max_hours_per_week"] = 12
    all7["modules"].extend([
        {
            "id": "m-exp-art", "title": "交互长文示例", "week": 1, "estimated_hours": 1.0,
            "form": "explorable-article", "recommended_skill": "explorable-articles",
            "prerequisites": [], "outcomes": ["out-geom"], "objectives": ["阅读长文"], "deliverable": "长文笔记",
        },
        {
            "id": "m-vlab", "title": "虚拟实验示例", "week": 3, "estimated_hours": 2.0,
            "form": "virtual-lab", "recommended_skill": "virtual-lab-workbench",
            "prerequisites": ["m-rc-tutor"], "outcomes": ["out-circuit"], "objectives": ["受控扫频"], "deliverable": "实验记录表",
        },
        {
            "id": "m-exam", "title": "应试模拟示例", "week": 6, "estimated_hours": 1.5,
            "form": "exam-prep", "recommended_skill": "exam-prep-coach",
            "prerequisites": ["m-opt-diag"], "outcomes": ["out-repro"], "objectives": ["计时模考"], "deliverable": "分诊报告",
        },
    ])
    assert not validate_curriculum.validate_curriculum(all7)["errors"], validate_curriculum.validate_curriculum(all7)["errors"]
    html7 = build_roadmap.build_roadmap_html(all7)
    assert "explorable-articles" in html7 and "virtual-lab-workbench" in html7 and "exam-prep-coach" in html7

    print("Curriculum validator + 7 forms + 6 negative controls PASS")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    data = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    html_text = build_roadmap.build_roadmap_html(data)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "roadmap.html"
        out.write_text(html_text, encoding="utf-8")
        exe = shutil.which("chromium") or shutil.which("google-chrome")
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
            for width, height in ((1366, 768), (390, 844), (320, 640)):
                ctx = browser.new_context(viewport={"width": width, "height": height})
                page = ctx.new_page()
                console_errs: list[str] = []
                page_errs: list[str] = []
                ext_reqs: list[str] = []
                page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errs.append(str(e)))
                page.on("request", lambda r: ext_reqs.append(r.url) if not r.url.startswith("file:") else None)

                page.goto(out.as_uri(), wait_until="load")
                page.wait_for_timeout(120)

                assert not console_errs, f"{width} console errors: {console_errs}"
                assert not page_errs, f"{width} page errors: {page_errs}"
                assert not ext_reqs, f"{width} external requests: {ext_reqs}"

                metrics = page.evaluate(
                    """() => {
                        const overflow = document.documentElement.scrollWidth - window.innerWidth;
                        const svg = document.getElementById('dag-svg');
                        const vb = svg.viewBox.baseVal;
                        const rects = [...svg.querySelectorAll('rect.node-bg')].map(r => ({
                          x: parseFloat(r.getAttribute('x')),
                          y: parseFloat(r.getAttribute('y')),
                          w: parseFloat(r.getAttribute('width')),
                          h: parseFloat(r.getAttribute('height')),
                        }));
                        let overlap = 0;
                        let outOfBounds = 0;
                        for (let i = 0; i < rects.length; i++) {
                          const a = rects[i];
                          if (a.x < 0 || a.y < 0 || a.x + a.w > vb.width + 1 || a.y + a.h > vb.height + 1) outOfBounds++;
                          for (let j = i + 1; j < rects.length; j++) {
                            const b = rects[j];
                            if (a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y) overlap++;
                          }
                        }
                        return { overflow, nodes: rects.length, overlap, outOfBounds };
                    }"""
                )
                assert metrics["overflow"] <= 1, f"{width} overflow: {metrics['overflow']}px"
                assert metrics["nodes"] == 8, f"{width} nodes: {metrics['nodes']}"
                assert metrics["overlap"] == 0, f"{width} overlapping nodes!"
                assert metrics["outOfBounds"] == 0, f"{width} out-of-bounds nodes!"

                if width == 1366:
                    page.locator('g.dag-node[data-id="m-polyak-repro"]').click()
                    assert page.locator("#btn-toggle-complete").is_disabled()
                    ins_txt = page.inner_text("#inspector")
                    assert "Polyak (1964)" in ins_txt, ins_txt
                    assert "research-paper-repro" in ins_txt, ins_txt

                    page.click('#form-filters button[data-form="tutor-practice"]')
                    dimmed = page.locator("#mod-grid .mod-card.dimmed").count()
                    assert dimmed == 5, f"expected 5 dimmed cards, got {dimmed}"

                    page.click('#form-filters button[data-form="all"]')
                    page.locator('g.dag-node[data-id="m-eigen-cw"]').click()
                    page.click("#btn-toggle-complete")
                    assert "✓" in (page.locator('g.dag-node[data-id="m-eigen-cw"]').text_content() or "")
                    assert "1 / 8" in page.inner_text("#progress-summary")
                    tutor_card = page.locator('.mod-card[data-id="m-eigen-tutor"]')
                    assert "unlocked" in (tutor_card.get_attribute("class") or "")
                    assert "当前可学" in tutor_card.inner_text()
                    page.locator('g.dag-node[data-id="m-eigen-tutor"]').click()
                    page.click("#btn-toggle-complete")
                    assert "2 / 8" in page.inner_text("#progress-summary")
                    page.locator('g.dag-node[data-id="m-eigen-cw"]').click()
                    page.click("#btn-toggle-complete")
                    assert "0 / 8" in page.inner_text("#progress-summary")
                    page.click("#btn-toggle-complete")
                    page.click("#btn-reset-progress")
                    assert "0 / 8" in page.inner_text("#progress-summary")
                    assert page.locator("#btn-reset-progress").is_hidden()

                ctx.close()
                print(f"curriculum roadmap browser {width} PASS (overflow={metrics['overflow']}px, nodes={metrics['nodes']})")
            browser.close()


if __name__ == "__main__":
    test_validator_and_negatives()
    test_browser_offline()
