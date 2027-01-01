"""Unit, physics, generic notebook-audit, negative-control, and offline Playwright tests for virtual-lab-workbench."""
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
RLC_SPEC = EXAMPLES_DIR / "rlc_resonance_lab.json"
PEND_SPEC = EXAMPLES_DIR / "pendulum_lab.json"

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(EXAMPLES_DIR))
import build_virtual_lab  # noqa: E402
import lab_verifier  # noqa: E402
import pendulum_model  # noqa: E402
import rlc_model  # noqa: E402


def test_physics_and_audit() -> None:
    rlc = json.loads(RLC_SPEC.read_text(encoding="utf-8"))
    pend = json.loads(PEND_SPEC.read_text(encoding="utf-8"))
    assert not lab_verifier.validate_lab(rlc, base=EXAMPLES_DIR)["errors"]
    assert not lab_verifier.validate_lab(pend, base=EXAMPLES_DIR)["errors"]

    # RLC exact resonance checks (R=50, L=20mH, C=0.5uF, Vs=5V)
    f0 = 1.0 / (2.0 * math.pi * math.sqrt(0.02 * 0.5e-6))
    sol0 = rlc_model.solve_rlc(f0, 50.0, 20.0, 0.5, 5.0)
    assert math.isclose(sol0["f0_hz"], 1591.5494, rel_tol=1e-5)
    assert math.isclose(sol0["q_factor"], 4.0, rel_tol=1e-9)
    assert math.isclose(sol0["bw_hz"], 397.8874, rel_tol=1e-5)
    assert math.isclose(sol0["v_l"], 20.0, rel_tol=1e-6)
    assert math.isclose(sol0["i_ma"], 100.0, rel_tol=1e-6)
    for f in (400.0, 1200.0, 2400.0):
        s = rlc_model.solve_rlc(f, 50.0, 20.0, 0.5, 5.0)
        assert math.isclose(s["v_r"] ** 2 + (s["v_l"] - s["v_c"]) ** 2, 25.0, rel_tol=1e-9)

    clean_rlc = [rlc_model.solve_rlc(fv, 50.0, 20.0, 0.5) for fv in (600, 1200, 1590, 2000, 2600)]
    au_ok = lab_verifier.audit_notebook(rlc, clean_rlc, base=EXAMPLES_DIR)
    assert au_ok["status"] == "pass" and au_ok["controlled"], au_ok

    repeated = [clean_rlc[0]] * 4 + clean_rlc[-1:]
    assert lab_verifier.audit_notebook(rlc, repeated, base=EXAMPLES_DIR)["status"] == "insufficient_trials"
    incomplete = copy.deepcopy(clean_rlc)
    del incomplete[0]["r_ohm"]
    assert not lab_verifier.audit_notebook(rlc, incomplete, base=EXAMPLES_DIR)["controlled"]
    bad_rlc = copy.deepcopy(clean_rlc)
    bad_rlc[2]["r_ohm"] = 100.0
    au_bad = lab_verifier.audit_notebook(rlc, bad_rlc, base=EXAMPLES_DIR)
    assert au_bad["status"] == "confounded" and "r_ohm" in au_bad["confounded_vars"], au_bad

    # Pendulum exact AGM elliptic integral checks
    p5 = pendulum_model.solve_pendulum(1.0, 5.0, 9.81)
    p60 = pendulum_model.solve_pendulum(1.0, 60.0, 9.81)
    assert math.isclose(p5["err_pct"], 0.0476, abs_tol=0.005), p5
    assert math.isclose(p60["factor"], 1.073182, rel_tol=1e-5), p60
    assert math.isclose(p60["err_pct"], 7.3182, abs_tol=0.01), p60

    clean_pend = [pendulum_model.solve_pendulum(lm, 5.0, 9.81) for lm in (0.2, 0.5, 0.8, 1.2, 1.6)]
    p_ok = lab_verifier.audit_notebook(pend, clean_pend, base=EXAMPLES_DIR)
    assert p_ok["status"] == "pass" and p_ok["coverage_ok"], p_ok

    bad_span = [pendulum_model.solve_pendulum(lm, 5.0, 9.81) for lm in (0.8, 0.9, 1.0, 1.1, 1.2)]
    p_inc = lab_verifier.audit_notebook(pend, bad_span, base=EXAMPLES_DIR)
    assert p_inc["status"] == "incomplete_coverage", p_inc

    bad_conf = copy.deepcopy(clean_pend)
    bad_conf[3]["theta_deg"] = 60.0
    p_conf = lab_verifier.audit_notebook(pend, bad_conf, base=EXAMPLES_DIR)
    assert p_conf["status"] == "confounded" and "theta_deg" in p_conf["confounded_vars"], p_conf

    # 9 negative controls including path traversal on bench_script & model_script
    b1 = copy.deepcopy(rlc); b1["model_boundaries"] = []
    assert any("model_boundaries" in e for e in lab_verifier.validate_lab(b1)["errors"])
    b2 = copy.deepcopy(rlc); b2["prelab_prediction"]["options"] = ["only one"]
    assert any("at least 2" in e for e in lab_verifier.validate_lab(b2)["errors"])
    b3 = copy.deepcopy(rlc); b3["variables"][0]["role"] = "magic"
    assert any("invalid role" in e for e in lab_verifier.validate_lab(b3)["errors"])
    b4 = copy.deepcopy(rlc); b4["tasks"][0]["min_trials"] = 1
    assert any("min_trials" in e for e in lab_verifier.validate_lab(b4)["errors"])
    b5 = copy.deepcopy(rlc); b5["tasks"][0]["held_constants"].append("f_hz")
    assert any("both varied and held constant" in e for e in lab_verifier.validate_lab(b5)["errors"])
    b6 = copy.deepcopy(rlc); b6["defaults"]["r_ohm"] = 999
    assert any("not in options" in e for e in lab_verifier.validate_lab(b6)["errors"])
    b7 = copy.deepcopy(rlc); b7["bench_script"] = "../evil.js"
    assert any("safe relative path" in e for e in lab_verifier.validate_lab(b7, base=EXAMPLES_DIR)["errors"])
    b8 = copy.deepcopy(rlc); b8["model_script"] = "/etc/passwd.py"
    assert any("safe relative path" in e for e in lab_verifier.validate_lab(b8, base=EXAMPLES_DIR)["errors"])
    b9 = copy.deepcopy(pend); b9["tasks"][0]["coverage_checks"][0]["kind"] = "bogus"
    assert any("invalid kind" in e for e in lab_verifier.validate_lab(b9)["errors"])

    print("Virtual lab physics (RLC + Pendulum) + generic audit + 9 negative controls PASS")


def _check_lab_page(browser, html_path: Path, tag: str, desktop_cb) -> None:
    for width, height in ((1366, 768), (390, 844), (320, 640)):
        ctx = browser.new_context(viewport={"width": width, "height": height})
        page = ctx.new_page()
        console_errs: list[str] = []
        page_errs: list[str] = []
        ext_reqs: list[str] = []
        page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errs.append(str(e)))
        page.on("request", lambda r: ext_reqs.append(r.url) if not r.url.startswith("file:") else None)

        page.goto(html_path.as_uri(), wait_until="load")
        page.wait_for_timeout(120)

        assert not console_errs, f"{tag} {width} console errors: {console_errs}"
        assert not page_errs, f"{tag} {width} page errors: {page_errs}"
        assert not ext_reqs, f"{tag} {width} external requests: {ext_reqs}"

        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, f"{tag} {width} overflow: {overflow}px"

        if width == 1366:
            desktop_cb(page)
        ctx.close()
        print(f"virtual lab [{tag}] {width} PASS (overflow={overflow}px)")


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    h_rlc = build_virtual_lab.build_lab_html(RLC_SPEC)
    h_pend = build_virtual_lab.build_lab_html(PEND_SPEC)
    with tempfile.TemporaryDirectory() as td:
        p_rlc = Path(td) / "rlc.html"
        p_pend = Path(td) / "pend.html"
        p_rlc.write_text(h_rlc, encoding="utf-8")
        p_pend.write_text(h_pend, encoding="utf-8")

        def check_rlc(page):
            for _ in range(3):
                page.click("#btn-log")
            assert page.locator("#chk-theory").is_disabled()
            page.click("#btn-clear")
            page.click('#probe-row button[data-probe="vc"]')
            assert "电容 C" in page.inner_text("#probe-label")
            assert "VC(t)" in page.inner_text("#scope-note")
            assert page.locator("#chk-theory").is_disabled()
            page.click("#btn-autosweep")
            assert page.locator("#nb-body tr").count() == 9
            assert not page.locator("#chk-theory").is_disabled()
            assert "审计通过" in page.inner_text("#audit-box")
            page.check("#chk-theory")
            assert page.locator("#plot-if polyline").count() == 1
            page.click('button.opt-btn[data-var="r_ohm"][data-val="100"]')
            page.click("#btn-log")
            assert page.locator("#chk-theory").is_disabled()
            assert "confounded" in page.inner_text("#audit-box")

        def check_pend(page):
            assert page.locator("#chk-theory").is_disabled()
            page.click('button.opt-btn[data-var="theta_deg"][data-val="60"]')
            assert "7.32%" in page.inner_text("#pend-err-tag")
            assert "7.32%" in page.inner_text("#meter-bar")
            page.click("#btn-autosweep")
            assert page.locator("#nb-body tr").count() == 7
            assert "审计通过" in page.inner_text("#audit-box")
            page.check("#chk-theory")
            # Both exact (dashed blue) and small-angle compare (dotted gray) curves render
            assert page.locator("#plot-tl polyline").count() == 2
            assert page.locator("#plot-t2l polyline").count() == 2
            page.click('button.opt-btn[data-var="theta_deg"][data-val="5"]')
            page.click("#btn-log")
            assert page.locator("#chk-theory").is_disabled()
            assert "confounded" in page.inner_text("#audit-box")

        exe = shutil.which("chromium") or shutil.which("google-chrome")
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
            _check_lab_page(browser, p_rlc, "rlc-resonance", check_rlc)
            _check_lab_page(browser, p_pend, "simple-pendulum", check_pend)
            browser.close()


if __name__ == "__main__":
    test_physics_and_audit()
    test_browser_offline()
