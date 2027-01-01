"""Unit, negative-control, and offline Playwright tests for research-paper-repro (2 disciplines)."""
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
STUDY_POLYAK = SKILL_DIR / "examples" / "polyak_momentum" / "study.json"
STUDY_NYQUIST = SKILL_DIR / "examples" / "nyquist_sampling" / "study.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_reading_brief  # noqa: E402
import verify_repro  # noqa: E402


def test_math_and_verifier() -> None:
    study = json.loads(STUDY_POLYAK.read_text(encoding="utf-8"))
    res = verify_repro.validate_study(study, STUDY_POLYAK.parent, run_code=True)
    assert not res["errors"], f"Unexpected Polyak errors: {res['errors']}"
    m = res["runs"]["exp-quadratic-compare"]["output"]["metrics"]
    assert math.isclose(m["alpha_gd_opt"], 1 / 13, rel_tol=1e-9)
    assert math.isclose(m["alpha_hb_opt"], 1 / 9, rel_tol=1e-9)
    assert math.isclose(m["beta_hb_opt"], 4 / 9, rel_tol=1e-9)
    assert math.isclose(m["alpha_max_for_beta_opt"], 26 / 225, rel_tol=1e-9)
    assert math.isclose(m["gd_step40_rel"], (12 / 13) ** 40, rel_tol=1e-9)
    assert m["hb_step40_rel"] < 1e-5
    assert m["divergent_step30_norm"] > 1e6

    # Second discipline: Shannon-Nyquist sampling & aliasing (no custom JS plugin!)
    nq = json.loads(STUDY_NYQUIST.read_text(encoding="utf-8"))
    res_nq = verify_repro.validate_study(nq, STUDY_NYQUIST.parent, run_code=True)
    assert not res_nq["errors"], f"Unexpected Nyquist errors: {res_nq['errors']}"
    mn = res_nq["runs"]["exp-nyquist-safe"]["output"]["metrics"]
    assert mn["recon_rmse_fs16"] < 0.01 and mn["alias_corr_vs_ghost_2hz"] > 0.999

    # Negative controls
    bad1 = copy.deepcopy(study); bad1["experiments"][0]["checks"][0]["expected"] = 0.5
    assert any("alpha_gd_opt" in e for e in verify_repro.validate_study(bad1, STUDY_POLYAK.parent, True)["errors"])

    bad2 = copy.deepcopy(study); bad2["claims"][0]["paper_locator"] = "   "
    assert any("paper_locator" in e for e in verify_repro.validate_study(bad2, STUDY_POLYAK.parent, False)["errors"])

    bad3 = copy.deepcopy(study); bad3["claims"][0]["experiments"] = ["does-not-exist"]
    assert any("unknown experiment id" in e for e in verify_repro.validate_study(bad3, STUDY_POLYAK.parent, False)["errors"])

    bad4 = copy.deepcopy(study); bad4["counterexamples"] = []
    assert any("counterexamples" in e for e in verify_repro.validate_study(bad4, STUDY_POLYAK.parent, False)["errors"])

    bad5 = copy.deepcopy(study); bad5["experiments"][0]["script"] = "../evil.py"
    assert any("relative inside study directory" in e for e in verify_repro.validate_study(bad5, STUDY_POLYAK.parent, False)["errors"])

    bad6 = copy.deepcopy(study)
    for cl in bad6["claims"]:
        if cl["status"] == "gap":
            cl["gap_reason"] = ""
    assert any("gap_reason" in e for e in verify_repro.validate_study(bad6, STUDY_POLYAK.parent, False)["errors"])

    bad7 = copy.deepcopy(study); bad7["interactive_lab"]["widget_script"] = "../evil.js"
    assert any("widget_script" in e for e in verify_repro.validate_study(bad7, STUDY_POLYAK.parent, False)["errors"])

    for key, value in [("options", ["A", " A"]), ("answer_index", 99), ("explanation", "")]:
        bad = copy.deepcopy(study)
        bad["comprehension_checks"][0][key] = value
        assert any("comprehension_checks" in e for e in verify_repro.validate_study(bad, STUDY_POLYAK.parent, False)["errors"])
    exp = study["experiments"][0]["id"]
    cx = study["counterexamples"][0]["id"]
    for kind, refs, message in [
        ("experiment", [cx], "expected experiment evidence"),
        ("experiment", [exp, cx], "expected experiment evidence"),
        ("counterexample", [exp], "expected counterexample evidence"),
        ("unknown", [exp], "invalid evidence_kind"),
        ("experiment", [{}], "unknown experiment id"),
    ]:
        bad = copy.deepcopy(study)
        claim = bad["claims"][0]
        claim["experiments"] = refs
        if kind != "experiment":
            claim["evidence_kind"] = kind
        for run in (False, True):
            errors = verify_repro.validate_study(bad, STUDY_POLYAK.parent, run)["errors"]
            assert any(message in e for e in errors), (kind, refs, errors)
    print("Verifier (Polyak + Nyquist) and negative controls PASS")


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
            metrics = page.evaluate(
                "() => ({ merrors: document.querySelectorAll('merror').length, mathCount: document.querySelectorAll('math').length, overflow: document.documentElement.scrollWidth - window.innerWidth })"
            )
            assert metrics["merrors"] == 0
            assert metrics["mathCount"] >= 2
            assert metrics["overflow"] <= 1, f"{label} {width} overflow={metrics['overflow']}px"
            if width == 1366:
                desktop_cb(page)
            ctx.close()
            print(f"paper brief [{label}] {width} PASS (overflow={metrics['overflow']}px, math={metrics['mathCount']})")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    polyak_html = build_reading_brief.build_brief_html(STUDY_POLYAK)
    nyquist_html = build_reading_brief.build_brief_html(STUDY_NYQUIST)
    exe = shutil.which("chromium") or shutil.which("google-chrome")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()

        def check_polyak(page) -> None:
            page.click("#preset-div")
            assert "发散警告" in page.inner_text("#stability-banner")
            assert page.locator("#stability-banner.divergent").count() == 1
            page.fill("#sym-search", "Lipschitz")
            assert page.locator("#sym-tbody tr").count() == 1
            page.fill("#sym-search", "")
            page.click('#sym-chips button[data-scope="bound"]')
            assert page.locator("#sym-tbody tr").count() == 2
            page.locator(".quiz-item").nth(0).locator("button").nth(1).click()
            assert "回答正确" in page.locator(".quiz-item").nth(0).locator(".quiz-fb").inner_text()
            page.click("#preset-reset")
            assert "稳定收敛" in page.inner_text("#stability-banner")

        def check_nyquist(page) -> None:
            # Built-in generic trace plotter renders 4 series without custom widget JS
            assert page.locator("#svg-trace-generic polyline").count() == 4
            page.click('#sym-chips button[data-scope="error"]')
            assert page.locator("#sym-tbody tr").count() == 2
            # Toggle one trace off
            page.locator("#lab-root .preset-row button").first.click()
            assert page.locator("#svg-trace-generic polyline").count() == 3

        _check_page(browser, polyak_html, "polyak", check_polyak)
        _check_page(browser, nyquist_html, "nyquist", check_nyquist)
        browser.close()


if __name__ == "__main__":
    test_math_and_verifier()
    test_browser_offline()
