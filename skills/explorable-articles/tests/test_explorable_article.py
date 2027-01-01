"""Unit, domain-oracle, negative-control, and offline Playwright tests for explorable-articles (2 disciplines)."""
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
EXAMPLES_DIR = SKILL_DIR / "examples"
OPTICS_PATH = EXAMPLES_DIR / "camera_optics_essay.json"
FOURIER_PATH = EXAMPLES_DIR / "fourier_epicycles_essay.json"

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(EXAMPLES_DIR))
import build_article  # noqa: E402
import camera_optics_oracle  # noqa: E402
import fourier_oracle  # noqa: E402
import validate_article  # noqa: E402


def test_validators_and_oracles() -> None:
    optics = json.loads(OPTICS_PATH.read_text(encoding="utf-8"))
    res_o = validate_article.validate_article(optics, base=OPTICS_PATH.parent, run_oracle=True)
    assert not res_o["errors"], f"Unexpected optics errors: {res_o['errors']}"
    assert res_o["summary"]["figure_count"] == 4 and res_o["summary"]["trigger_count"] >= 8

    # Optics math sanity
    assert math.isclose(camera_optics_oracle.solve_pinhole(120, 60, 4)["blur_mm"], 6.0, rel_tol=1e-9)
    assert math.isclose(camera_optics_oracle.solve_thin_lens(50, 100, 100, 2.8)["coc_mm"], 0.0, abs_tol=1e-9)

    # 2nd discipline: Fourier series & Gibbs phenomenon
    fourier = json.loads(FOURIER_PATH.read_text(encoding="utf-8"))
    res_f = validate_article.validate_article(fourier, base=FOURIER_PATH.parent, run_oracle=True)
    assert not res_f["errors"], f"Unexpected fourier errors: {res_f['errors']}"
    assert res_f["summary"]["figure_count"] == 3 and res_f["summary"]["trigger_count"] >= 6
    assert 1.17 < fourier_oracle.max_overshoot_peak(39) < 1.19

    identical = copy.deepcopy(optics)
    presets = identical["sections"][0]["figure"]["presets"]
    presets[1]["params"] = presets[0]["params"]
    assert any("duplicate preset parameters" in e for e in validate_article.validate_article(identical)["errors"])
    # 8 negative controls (including safe relative path checks!)
    b1 = copy.deepcopy(optics); b1["model_boundaries"] = []
    assert any("model_boundaries" in e for e in validate_article.validate_article(b1)["errors"])
    b2 = copy.deepcopy(optics); b2["sections"][1]["paragraphs"][1] += " [假触发](trigger:fig-pinhole:ghost)"
    assert any("dangling trigger preset_id" in e for e in validate_article.validate_article(b2)["errors"])
    b3 = copy.deepcopy(optics); b3["sections"][0]["paragraphs"][0] += " [假图](trigger:fig-missing:x)"
    assert any("dangling trigger figure_id" in e for e in validate_article.validate_article(b3)["errors"])
    b4 = copy.deepcopy(optics); b4["sections"][0]["figure"]["presets"] = b4["sections"][0]["figure"]["presets"][:1]
    assert any("at least 2 presets" in e for e in validate_article.validate_article(b4)["errors"])
    b5 = copy.deepcopy(optics); b5["sections"][2]["figure"]["what_to_notice"] = "  "
    assert any("what_to_notice" in e for e in validate_article.validate_article(b5)["errors"])
    b6 = copy.deepcopy(optics); b6["sections"][1]["id"] = b6["sections"][0]["id"]
    assert any("duplicate section id" in e for e in validate_article.validate_article(b6)["errors"])
    b7 = copy.deepcopy(optics); b7["figure_runtime"] = "../evil.js"
    assert any("figure_runtime" in e for e in validate_article.validate_article(b7, base=OPTICS_PATH.parent, run_oracle=False)["errors"])
    b8 = copy.deepcopy(optics); b8["oracle_script"] = "/etc/passwd"
    assert any("oracle_script" in e for e in validate_article.validate_article(b8, base=OPTICS_PATH.parent, run_oracle=False)["errors"])

    print("Article validator (optics + Fourier) + 8 negative controls PASS")


def _check_page(browser, html_text: str, label: str, expected_figs: int, expected_math: int, desktop_cb) -> None:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / f"{label}.html"
        out.write_text(html_text, encoding="utf-8")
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
            assert not console_errs, f"{label} {width} console errors: {console_errs}"
            assert not page_errs, f"{label} {width} page errors: {page_errs}"
            assert not ext_reqs, f"{label} {width} external requests: {ext_reqs}"
            metrics = page.evaluate(
                "() => ({ overflow: document.documentElement.scrollWidth - window.innerWidth, merrors: document.querySelectorAll('merror').length, mathCount: document.querySelectorAll('math').length, figCount: document.querySelectorAll('figure.interactive-fig svg').length })"
            )
            assert metrics["overflow"] <= 1, f"{label} {width} overflow={metrics['overflow']}px"
            assert metrics["merrors"] == 0
            assert metrics["mathCount"] == expected_math, metrics
            assert metrics["figCount"] == expected_figs, metrics
            if width == 1366:
                desktop_cb(page)
            ctx.close()
            print(f"explorable article [{label}] {width} PASS (overflow={metrics['overflow']}px, math={metrics['mathCount']})")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    h_optics = build_article.build_article_html(OPTICS_PATH)
    h_fourier = build_article.build_article_html(FOURIER_PATH)
    exe = shutil.which("chromium") or shutil.which("google-chrome")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()

        def check_optics(page) -> None:
            page.locator('.inline-trigger[data-fig="fig-pinhole"][data-preset="small-hole"]').click()
            assert "4.0 mm" in page.inner_text("#readout-fig-pinhole")
            page.locator('.inline-trigger[data-fig="fig-lens"][data-preset="far-defocus"]').click()
            assert "失焦弥散" in page.inner_text("#readout-fig-lens")
            page.locator('.inline-trigger[data-fig="fig-dof"][data-preset="stop-f11"]').click()
            assert "f/11.0" in page.inner_text("#readout-fig-dof")

        def check_fourier(page) -> None:
            page.locator('.inline-trigger[data-fig="fig-sum"][data-preset="n19"]').click()
            assert "10 项" in page.inner_text("#readout-fig-sum")
            page.locator('.inline-trigger[data-fig="fig-gibbs"][data-preset="g39"]').click()
            ro = page.inner_text("#readout-fig-gibbs")
            assert "39" in ro and "1.179" in ro, ro

        _check_page(browser, h_optics, "camera-optics", 4, 3, check_optics)
        _check_page(browser, h_fourier, "fourier-gibbs", 3, 1, check_fourier)
        browser.close()


if __name__ == "__main__":
    test_validators_and_oracles()
    test_browser_offline()
