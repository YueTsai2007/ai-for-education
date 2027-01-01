"""Unit, physics, notebook-audit, negative-control, and offline Playwright tests for virtual-lab-workbench."""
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
SPEC_PATH = SKILL_DIR / "examples" / "rlc_resonance_lab.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_virtual_lab  # noqa: E402
import lab_verifier  # noqa: E402


def test_physics_and_audit() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    res = lab_verifier.validate_lab(spec)
    assert not res["errors"], f"Unexpected errors: {res['errors']}"

    # Exact default resonance checks (R=50, L=20mH, C=0.5uF, Vs=5V)
    f0 = 1.0 / (2.0 * math.pi * math.sqrt(0.02 * 0.5e-6))
    sol0 = lab_verifier.solve_rlc(f0, 50.0, 20.0, 0.5, 5.0)
    assert math.isclose(sol0["f0_hz"], 1591.5494, rel_tol=1e-5)
    assert math.isclose(sol0["q_factor"], 4.0, rel_tol=1e-9)
    assert math.isclose(sol0["bw_hz"], 397.8874, rel_tol=1e-5)
    assert math.isclose(sol0["v_l"], 20.0, rel_tol=1e-6)
    assert math.isclose(sol0["v_c"], 20.0, rel_tol=1e-6)
    assert math.isclose(sol0["i_ma"], 100.0, rel_tol=1e-6)
    assert math.isclose(sol0["phi_deg"], 0.0, abs_tol=1e-9)

    # Phasor identity V_R^2 + (V_L - V_C)^2 == V_s^2 off resonance
    for f in (400.0, 1200.0, 2400.0):
        s = lab_verifier.solve_rlc(f, 50.0, 20.0, 0.5, 5.0)
        assert math.isclose(s["v_r"] ** 2 + (s["v_l"] - s["v_c"]) ** 2, 25.0, rel_tol=1e-9)

    # Audit: clean sweep passes
    clean_trials = [lab_verifier.solve_rlc(fv, 50.0, 20.0, 0.5) for fv in (600, 1200, 1590, 2000, 2600)]
    au_ok = lab_verifier.audit_notebook(spec, clean_trials)
    assert au_ok["status"] == "pass" and au_ok["controlled"], au_ok

    # Audit: confounded sweep changing R mid-sweep fails
    bad_trials = copy.deepcopy(clean_trials)
    bad_trials[2]["r_ohm"] = 100.0
    au_bad = lab_verifier.audit_notebook(spec, bad_trials)
    assert au_bad["status"] == "confounded" and "r_ohm" in au_bad["confounded_vars"], au_bad

    # 6 negative controls for validate_lab
    b1 = copy.deepcopy(spec); b1["model_boundaries"] = []
    assert any("model_boundaries" in e for e in lab_verifier.validate_lab(b1)["errors"])
    b2 = copy.deepcopy(spec); b2["prelab_prediction"]["options"] = ["only one"]
    assert any("at least 2" in e for e in lab_verifier.validate_lab(b2)["errors"])
    b3 = copy.deepcopy(spec); b3["variables"][0]["role"] = "magic"
    assert any("invalid role" in e for e in lab_verifier.validate_lab(b3)["errors"])
    b4 = copy.deepcopy(spec); b4["tasks"][0]["min_trials"] = 1
    assert any("min_trials" in e for e in lab_verifier.validate_lab(b4)["errors"])
    b5 = copy.deepcopy(spec); b5["tasks"][0]["held_constants"].append("f_hz")
    assert any("both varied and held constant" in e for e in lab_verifier.validate_lab(b5)["errors"])
    b6 = copy.deepcopy(spec); b6["defaults"]["r_ohm"] = -10
    assert any("defaults.r_ohm" in e for e in lab_verifier.validate_lab(b6)["errors"])

    print("RLC physics + notebook audit + 6 negative controls PASS")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    html_text = build_virtual_lab.build_lab_html(spec)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "lab.html"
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
                    # Probe switch updates label and scope note
                    page.click('#probe-row button[data-probe="vc"]')
                    assert "电容 C" in page.inner_text("#probe-label")
                    assert "VC(t)" in page.inner_text("#scope-note")

                    # Theory overlay disabled before 3 trials
                    assert page.locator("#chk-theory").is_disabled()

                    # Auto 9-point sweep enables theory & passes audit
                    page.click("#btn-autosweep")
                    assert page.locator("#nb-body tr").count() == 9
                    assert not page.locator("#chk-theory").is_disabled()
                    assert "审计通过" in page.inner_text("#audit-box")

                    # Toggle theory curve overlay
                    page.check("#chk-theory")
                    assert page.locator("#svg-if polyline").count() == 1

                    # Change R mid-experiment and log a manual trial -> flags confounding!
                    page.click('#r-group button[data-r="100"]')
                    page.click("#btn-log")
                    assert "confounded" in page.inner_text("#audit-box")

                ctx.close()
                print(f"virtual lab browser {width} PASS (overflow={overflow}px)")
            browser.close()


if __name__ == "__main__":
    test_physics_and_audit()
    test_browser_offline()
