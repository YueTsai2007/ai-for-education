"""Unit, negative-control, and offline Playwright tests for research-paper-repro."""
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
STUDY_PATH = SKILL_DIR / "examples" / "polyak_momentum" / "study.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_reading_brief  # noqa: E402
import verify_repro  # noqa: E402


def test_math_and_verifier() -> None:
    study = json.loads(STUDY_PATH.read_text(encoding="utf-8"))
    res = verify_repro.validate_study(study, STUDY_PATH.parent, run_code=True)
    assert not res["errors"], f"Unexpected errors: {res['errors']}"
    assert "exp-quadratic-compare" in res["runs"]
    assert "cx-oversize-alpha" in res["runs"]

    m = res["runs"]["exp-quadratic-compare"]["output"]["metrics"]
    assert math.isclose(m["alpha_gd_opt"], 1 / 13, rel_tol=1e-9)
    assert math.isclose(m["rho_gd_theory"], 12 / 13, rel_tol=1e-9)
    assert math.isclose(m["alpha_hb_opt"], 1 / 9, rel_tol=1e-9)
    assert math.isclose(m["beta_hb_opt"], 4 / 9, rel_tol=1e-9)
    assert math.isclose(m["rho_hb_theory"], 2 / 3, rel_tol=1e-9)
    assert math.isclose(m["alpha_max_for_beta_opt"], 26 / 225, rel_tol=1e-9)
    assert m["hb_step40_rel"] < 1e-5
    assert m["divergent_step30_norm"] > 1e6

    # Negative control 1: tampered metric expectation must fail
    bad1 = copy.deepcopy(study)
    bad1["experiments"][0]["checks"][0]["expected"] = 0.5
    e1 = verify_repro.validate_study(bad1, STUDY_PATH.parent, run_code=True)["errors"]
    assert any("alpha_gd_opt" in e for e in e1), e1

    # Negative control 2: missing paper_locator must fail
    bad2 = copy.deepcopy(study)
    bad2["claims"][0]["paper_locator"] = "   "
    e2 = verify_repro.validate_study(bad2, STUDY_PATH.parent, run_code=False)["errors"]
    assert any("paper_locator" in e for e in e2), e2

    # Negative control 3: reproduced claim citing unknown experiment must fail
    bad3 = copy.deepcopy(study)
    bad3["claims"][0]["experiments"] = ["does-not-exist"]
    e3 = verify_repro.validate_study(bad3, STUDY_PATH.parent, run_code=False)["errors"]
    assert any("unknown experiment id" in e for e in e3), e3

    # Negative control 4: empty counterexamples must fail
    bad4 = copy.deepcopy(study)
    bad4["counterexamples"] = []
    e4 = verify_repro.validate_study(bad4, STUDY_PATH.parent, run_code=False)["errors"]
    assert any("counterexamples" in e for e in e4), e4

    # Negative control 5: path traversal ../ must fail
    bad5 = copy.deepcopy(study)
    bad5["experiments"][0]["script"] = "../evil.py"
    e5 = verify_repro.validate_study(bad5, STUDY_PATH.parent, run_code=False)["errors"]
    assert any("relative inside study directory" in e for e in e5), e5

    # Negative control 6: gap claim without gap_reason must fail
    bad6 = copy.deepcopy(study)
    for cl in bad6["claims"]:
        if cl["status"] == "gap":
            cl["gap_reason"] = ""
    e6 = verify_repro.validate_study(bad6, STUDY_PATH.parent, run_code=False)["errors"]
    assert any("gap_reason" in e for e in e6), e6

    print("Verifier + 6 negative controls PASS")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    html_text = build_reading_brief.build_brief_html(STUDY_PATH)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "brief.html"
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
                        const merrors = document.querySelectorAll('merror').length;
                        const mathCount = document.querySelectorAll('math').length;
                        const overflow = document.documentElement.scrollWidth - window.innerWidth;
                        const svgErr = document.getElementById('svg-err');
                        const svgTraj = document.getElementById('svg-traj');
                        return {
                          merrors,
                          mathCount,
                          overflow,
                          errShapes: svgErr ? svgErr.querySelectorAll('polyline').length : 0,
                          trajShapes: svgTraj ? svgTraj.querySelectorAll('ellipse,polyline').length : 0,
                        };
                    }"""
                )
                assert metrics["merrors"] == 0, f"{width} merrors: {metrics}"
                assert metrics["mathCount"] >= 4, f"{width} mathCount: {metrics}"
                assert metrics["overflow"] <= 1, f"{width} horizontal overflow: {metrics['overflow']}px"
                assert metrics["errShapes"] == 3, f"{width} err polylines: {metrics['errShapes']}"
                assert metrics["trajShapes"] >= 5, f"{width} traj shapes: {metrics['trajShapes']}"

                # Test interactive controls on desktop
                if width == 1366:
                    # Divergent preset
                    page.click("#preset-div")
                    banner_txt = page.inner_text("#stability-banner")
                    assert "发散警告" in banner_txt, banner_txt
                    assert page.locator("#stability-banner.divergent").count() == 1
                    assert "指数发散" in page.inner_text("#readout-bar")

                    # Symbol filter
                    page.fill("#sym-search", "Lipschitz")
                    assert page.locator("#sym-tbody tr").count() == 1
                    page.fill("#sym-search", "")
                    page.click('#sym-chips button[data-scope="bound"]')
                    assert page.locator("#sym-tbody tr").count() == 2

                    # Comprehension self-checks
                    page.locator(".quiz-item").nth(0).locator("button").nth(1).click()
                    assert "回答正确" in page.locator(".quiz-item").nth(0).locator(".quiz-fb").inner_text()
                    page.locator(".quiz-item").nth(1).locator("button").nth(0).click()
                    assert "判断有偏差" in page.locator(".quiz-item").nth(1).locator(".quiz-fb").inner_text()

                    # Reset back to optimal HB
                    page.click("#preset-reset")
                    assert "稳定收敛" in page.inner_text("#stability-banner")

                ctx.close()
                print(f"paper brief browser {width} PASS (overflow={metrics['overflow']}px, math={metrics['mathCount']})")
            browser.close()


if __name__ == "__main__":
    test_math_and_verifier()
    test_browser_offline()
