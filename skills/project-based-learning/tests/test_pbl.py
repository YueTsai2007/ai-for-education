"""Unit, starter/reference acceptance, negative-control, and offline Playwright tests for project-based-learning."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
PROJ_PATH = SKILL_DIR / "examples" / "sensor_filter_project" / "project.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_pbl_studio  # noqa: E402
import validate_project  # noqa: E402


def test_validator_and_negatives() -> None:
    spec = json.loads(PROJ_PATH.read_text(encoding="utf-8"))
    res = validate_project.validate_project(spec, PROJ_PATH.parent, run_code=True)
    assert not res["errors"], f"Unexpected errors: {res['errors']}"

    st_checks = {c["id"]: c["passed"] for c in res["run"]["starter"]["checks"]}
    rf_checks = {c["id"]: c["passed"] for c in res["run"]["reference"]["checks"]}
    assert st_checks["chk-causal"] is True
    assert st_checks["chk-spike-reject"] is False
    assert all(rf_checks.values()), rf_checks

    # Negative control 1: rubric weights != 100
    b1 = copy.deepcopy(spec); b1["rubric"][0]["weight"] = 10
    assert any("sum to 100" in e for e in validate_project.validate_project(b1, PROJ_PATH.parent, run_code=False)["errors"])

    # Negative control 2: unknown check ID in rubric
    b2 = copy.deepcopy(spec); b2["rubric"][0]["check_ids"] = ["chk-ghost"]
    assert any("unknown check_id" in e for e in validate_project.validate_project(b2, PROJ_PATH.parent, run_code=True)["errors"])

    # Negative control 3: milestone cycle
    b3 = copy.deepcopy(spec); b3["milestones"][0]["prerequisites"] = ["M2"]
    assert any("cycle" in e for e in validate_project.validate_project(b3, PROJ_PATH.parent, run_code=False)["errors"])

    # Negative control 4: missing scope_note
    b4 = copy.deepcopy(spec); b4["scope_note"] = ""
    assert any("scope_note" in e for e in validate_project.validate_project(b4, PROJ_PATH.parent, run_code=False)["errors"])

    # Negative control 5: path traversal ../
    b5 = copy.deepcopy(spec); b5["starter_script"] = "../evil.py"
    assert any("relative inside project directory" in e for e in validate_project.validate_project(b5, PROJ_PATH.parent, run_code=False)["errors"])

    # Negative control 6: ADR with 1 option
    b6 = copy.deepcopy(spec); b6["design_decisions"][0]["options"] = b6["design_decisions"][0]["options"][:1]
    assert any("at least 2 concrete options" in e for e in validate_project.validate_project(b6, PROJ_PATH.parent, run_code=False)["errors"])

    print("PBL validator + starter/reference + 6 negative controls PASS")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    html_text = build_pbl_studio.build_pbl_html(PROJ_PATH)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "pbl.html"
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
                overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow <= 1, f"{width} overflow: {overflow}px"

                if width == 1366:
                    # Canonical integer value for range input (Playwright 1.55 rejects "12.0")
                    page.locator("#sl-k").fill("12")
                    assert page.inner_text("#val-k").strip() == "12.0"
                    # Tightening kSigma to 1.5 increases false-positive spike flags (5 -> 14)
                    page.locator("#sl-k").fill("1.5")
                    assert "拦截异常点数：14" in page.inner_text("#sig-readout"), page.inner_text("#sig-readout")
                    # Lowering EMA alpha to 0.15 increases step latency (5 -> 17 samples)
                    page.locator("#sl-alpha").fill("0.15")
                    assert "阶跃 90% 延迟：17 点" in page.inner_text("#sig-readout"), page.inner_text("#sig-readout")
                    # Self-report checkbox updates only self-reported score
                    page.locator(".rub-self").first.check()
                    sc = page.inner_text("#score-summary")
                    assert "75 / 75" in sc and "15 / 25" in sc, sc

                ctx.close()
                print(f"pbl studio browser {width} PASS (overflow={overflow}px)")
            browser.close()


if __name__ == "__main__":
    test_validator_and_negatives()
    test_browser_offline()
