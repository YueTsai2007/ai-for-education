"""Unit, negative-control, and offline Playwright tests for explorable-articles."""
from __future__ import annotations

import copy
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
EXAMPLE_PATH = SKILL_DIR / "examples" / "camera_optics_essay.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_article  # noqa: E402
import validate_article  # noqa: E402


def test_validator_and_optics() -> None:
    data = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    res = validate_article.validate_article(data)
    assert not res["errors"], f"Unexpected errors: {res['errors']}"
    assert res["summary"]["figure_count"] == 4
    assert res["summary"]["trigger_count"] >= 8

    # Independent optics checks
    p_small = validate_article.solve_pinhole(120, 60, 4)
    p_wide = validate_article.solve_pinhole(120, 60, 20)
    assert p_small["blur_mm"] < p_wide["blur_mm"]
    assert p_small["rel_flux"] < p_wide["rel_flux"]
    assert math.isclose(p_small["blur_mm"], 6.0, rel_tol=1e-9)

    l_2f = validate_article.solve_thin_lens(50, 100, 100, 2.8)
    assert math.isclose(l_2f["si_mm"], 100.0, rel_tol=1e-9)
    assert math.isclose(l_2f["magnification"], -1.0, rel_tol=1e-9)
    assert math.isclose(l_2f["coc_mm"], 0.0, abs_tol=1e-9)

    d_f2 = validate_article.solve_aperture_dof(50, 120, 220, 2.0)
    d_f11 = validate_article.solve_aperture_dof(50, 120, 220, 11.0)
    assert d_f11["coc_mm"] < d_f2["coc_mm"]
    assert d_f11["rel_flux"] < d_f2["rel_flux"]

    # Negative control 1: missing model_boundaries
    bad1 = copy.deepcopy(data)
    bad1["model_boundaries"] = []
    assert any("model_boundaries" in e for e in validate_article.validate_article(bad1)["errors"])

    # Negative control 2: dangling trigger preset_id
    bad2 = copy.deepcopy(data)
    bad2["sections"][1]["paragraphs"][1] += " [假触发](trigger:fig-pinhole:ghost)"
    assert any("dangling trigger preset_id" in e for e in validate_article.validate_article(bad2)["errors"])

    # Negative control 3: dangling trigger figure_id
    bad3 = copy.deepcopy(data)
    bad3["sections"][0]["paragraphs"][0] += " [假图](trigger:fig-missing:x)"
    assert any("dangling trigger figure_id" in e for e in validate_article.validate_article(bad3)["errors"])

    # Negative control 4: <2 presets
    bad4 = copy.deepcopy(data)
    bad4["sections"][0]["figure"]["presets"] = bad4["sections"][0]["figure"]["presets"][:1]
    assert any("at least 2 presets" in e for e in validate_article.validate_article(bad4)["errors"])

    # Negative control 5: empty what_to_notice
    bad5 = copy.deepcopy(data)
    bad5["sections"][2]["figure"]["what_to_notice"] = "  "
    assert any("what_to_notice" in e for e in validate_article.validate_article(bad5)["errors"])

    # Negative control 6: duplicate section id
    bad6 = copy.deepcopy(data)
    bad6["sections"][1]["id"] = bad6["sections"][0]["id"]
    assert any("duplicate section id" in e for e in validate_article.validate_article(bad6)["errors"])

    print("Article validator + optics oracle + 6 negative controls PASS")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    data = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    html_text = build_article.build_article_html(data)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "essay.html"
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
                    """() => ({
                        overflow: document.documentElement.scrollWidth - window.innerWidth,
                        merrors: document.querySelectorAll('merror').length,
                        mathCount: document.querySelectorAll('math').length,
                        figCount: document.querySelectorAll('figure.interactive-fig svg').length,
                        triggers: document.querySelectorAll('.inline-trigger').length,
                    })"""
                )
                assert metrics["overflow"] <= 1, f"{width} overflow: {metrics['overflow']}px"
                assert metrics["merrors"] == 0, f"{width} merrors"
                assert metrics["mathCount"] == 3, f"{width} mathCount={metrics['mathCount']}"
                assert metrics["figCount"] == 4, f"{width} figCount={metrics['figCount']}"
                assert metrics["triggers"] >= 8, f"{width} triggers={metrics['triggers']}"

                if width == 1366:
                    # Inline trigger switches pinhole to 4 mm small hole
                    page.locator('.inline-trigger[data-fig="fig-pinhole"][data-preset="small-hole"]').click()
                    ro = page.inner_text("#readout-fig-pinhole")
                    assert "4.0 mm" in ro and "6.00 mm" in ro, ro

                    # Inline trigger switches thin-lens to defocused far subject
                    page.locator('.inline-trigger[data-fig="fig-lens"][data-preset="far-defocus"]').click()
                    ro_l = page.inner_text("#readout-fig-lens")
                    assert "失焦弥散" in ro_l and "66.67 mm" in ro_l, ro_l

                    # Inline trigger switches aperture DoF to f/11
                    page.locator('.inline-trigger[data-fig="fig-dof"][data-preset="stop-f11"]').click()
                    ro_d = page.inner_text("#readout-fig-dof")
                    assert "f/11.0" in ro_d and "1.48 mm" in ro_d, ro_d

                ctx.close()
                print(f"explorable article browser {width} PASS (overflow={metrics['overflow']}px, math={metrics['mathCount']})")
            browser.close()


if __name__ == "__main__":
    test_validator_and_optics()
    test_browser_offline()
