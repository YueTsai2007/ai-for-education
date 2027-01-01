"""Unit, starter/reference acceptance, negative-control, and offline Playwright tests for PBL (2 disciplines)."""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
PROJ_FILTER = SKILL_DIR / "examples" / "sensor_filter_project" / "project.json"
PROJ_LRU = SKILL_DIR / "examples" / "lru_cache_project" / "project.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_pbl_studio  # noqa: E402
import validate_project  # noqa: E402


def test_validator_and_negatives() -> None:
    # Discipline 1: Signal Processing (custom sandbox JS plugin)
    spec = json.loads(PROJ_FILTER.read_text(encoding="utf-8"))
    res = validate_project.validate_project(spec, PROJ_FILTER.parent, run_code=True)
    assert not res["errors"], f"Unexpected filter errors: {res['errors']}"
    st_checks = {c["id"]: c["passed"] for c in res["run"]["starter"]["checks"]}
    rf_checks = {c["id"]: c["passed"] for c in res["run"]["reference"]["checks"]}
    assert st_checks["chk-causal"] is True and st_checks["chk-spike-reject"] is False
    assert all(rf_checks.values())

    rows = res["run"]["reference"]["checks"]
    for altered in (rows[:-1], rows + rows[:1], [dict(rows[0], passed="false"), *rows[1:]],
                    [dict(rows[0], threshold="different budget"), *rows[1:]]):
        assert not validate_project.comparable_checks(altered, rows)
    # Discipline 2: CS / Systems LRU Cache (NO custom JS plugin -> generic chart!)
    lru_spec = json.loads(PROJ_LRU.read_text(encoding="utf-8"))
    res_lru = validate_project.validate_project(lru_spec, PROJ_LRU.parent, run_code=True)
    assert not res_lru["errors"], f"Unexpected LRU errors: {res_lru['errors']}"
    lst = {c["id"]: c["passed"] for c in res_lru["run"]["starter"]["checks"]}
    lrf = {c["id"]: c["passed"] for c in res_lru["run"]["reference"]["checks"]}
    assert lst["chk-basic"] is True and lst["chk-get-promote"] is False
    assert all(lrf.values())

    # 7 negative controls
    b1 = copy.deepcopy(spec); b1["rubric"][0]["weight"] = 10
    assert any("sum to 100" in e for e in validate_project.validate_project(b1, PROJ_FILTER.parent, False)["errors"])
    b2 = copy.deepcopy(spec); b2["rubric"][0]["check_ids"] = ["chk-ghost"]
    assert any("unknown check_id" in e for e in validate_project.validate_project(b2, PROJ_FILTER.parent, True)["errors"])
    b3 = copy.deepcopy(spec); b3["milestones"][0]["prerequisites"] = ["M2"]
    assert any("cycle" in e for e in validate_project.validate_project(b3, PROJ_FILTER.parent, False)["errors"])
    b4 = copy.deepcopy(spec); b4["scope_note"] = ""
    assert any("scope_note" in e for e in validate_project.validate_project(b4, PROJ_FILTER.parent, False)["errors"])
    b5 = copy.deepcopy(spec); b5["starter_script"] = "../evil.py"
    assert any("relative inside project directory" in e for e in validate_project.validate_project(b5, PROJ_FILTER.parent, False)["errors"])
    b6 = copy.deepcopy(spec); b6["design_decisions"][0]["options"] = b6["design_decisions"][0]["options"][:1]
    assert any("at least 2 concrete options" in e for e in validate_project.validate_project(b6, PROJ_FILTER.parent, False)["errors"])
    b7 = copy.deepcopy(spec); b7["sandbox"]["widget_script"] = "../evil.js"
    assert any("sandbox.widget_script" in e for e in validate_project.validate_project(b7, PROJ_FILTER.parent, False)["errors"])

    print("PBL validator (filter + LRU) + 7 negative controls PASS")


def _check_page(browser, html_text: str, label: str, desktop_cb) -> None:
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
            overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 1, f"{label} {width} overflow={overflow}px"
            if width == 1366:
                desktop_cb(page)
            ctx.close()
            print(f"pbl studio [{label}] {width} PASS (overflow={overflow}px)")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    h_filter = build_pbl_studio.build_pbl_html(PROJ_FILTER)
    h_lru = build_pbl_studio.build_pbl_html(PROJ_LRU)
    exe = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or shutil.which("chromium") or shutil.which("google-chrome")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()

        def check_filter(page) -> None:
            # Canonical integer value for range input (Playwright 1.55 rejects "12.0")
            page.locator("#sl-k").fill("12")
            assert page.inner_text("#val-k").strip() == "12.0"
            page.locator("#sl-k").fill("1.5")
            assert "拦截异常点数：14" in page.inner_text("#sig-readout")
            page.locator("#sl-alpha").fill("0.15")
            assert "阶跃 90% 延迟：17 点" in page.inner_text("#sig-readout")
            page.locator(".rub-self").first.check()
            sc = page.inner_text("#score-summary")
            assert "75 / 75" in sc and "15 / 25" in sc

        def check_lru(page) -> None:
            # Built-in generic Starter vs Reference SVG summary renders without custom widget JS
            assert page.locator("#svg-pbl-generic rect").count() >= 10
            page.locator(".rub-self").first.check()
            sc = page.inner_text("#score-summary")
            assert "75 / 75" in sc and "15 / 25" in sc

        _check_page(browser, h_filter, "sensor-filter", check_filter)
        _check_page(browser, h_lru, "lru-cache", check_lru)
        browser.close()


if __name__ == "__main__":
    test_validator_and_negatives()
    test_browser_offline()
