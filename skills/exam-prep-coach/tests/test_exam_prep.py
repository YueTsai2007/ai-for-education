"""Unit, triage-engine, negative-control, and offline Playwright tests for exam-prep-coach."""
from __future__ import annotations

import copy
import json
import shutil
import re
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
EXAM_PATH = SKILL_DIR / "examples" / "linear_algebra_final_mock.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import build_exam_studio  # noqa: E402
import exam_engine  # noqa: E402


def test_engine_and_negatives() -> None:
    exam = json.loads(EXAM_PATH.read_text(encoding="utf-8"))
    res = exam_engine.validate_exam(exam)
    assert not res["errors"], f"Unexpected errors: {res['errors']}"
    assert res["summary"]["auto_points"] == 50
    assert res["summary"]["self_rubric_points"] == 50

    # Grade & triage check
    sub = {
        "answers": {
            "q-rank-nullity": 2,   # +10
            "q-rank-calc": 2,      # +10
            "q-eigen-trap": 0,     # wrong (0/10)
            "q-eigen-max": 5,      # +20
        },
        "rubric_checked": {
            "q-diag-judge": [0, 1],  # +13 / 25
            "q-ortho-proj": [0, 1, 2, 3],  # +25 / 25
        },
        "elapsed_sec": {
            "q-diag-judge": 900,  # > 12 min (overrun!)
        },
        "error_tags": {
            "q-eigen-trap": "concept",
            "q-diag-judge": "time",
        },
    }
    malformed = {"answers": {"q-eigen-trap": True}, "rubric_checked": {"q-diag-judge": [True]}}
    invalid = exam_engine.grade_and_triage(exam, malformed)
    assert invalid["auto_earned"] == invalid["self_earned"] == 0
    gr = exam_engine.grade_and_triage(exam, sub)
    assert gr["auto_earned"] == 40 and gr["auto_total"] == 50
    assert gr["self_earned"] == 38 and gr["self_total"] == 50
    assert gr["triage_ranking"][0]["topic_id"] == "t-diag"
    assert gr["triage_ranking"][0]["priority_score"] == 14.0  # 12 lost + 2*1 overrun
    assert gr["triage_ranking"][0]["dominant_error_tag"] == "time"
    assert "限时快写" in gr["triage_ranking"][0]["action_advice"]
    eig_row = next(r for r in gr["triage_ranking"] if r["topic_id"] == "t-eigen")
    assert eig_row["dominant_error_tag"] == "concept"
    assert "反例纠偏" in eig_row["action_advice"]

    # 6 negative controls
    b1 = copy.deepcopy(exam); b1["topics"][0]["weight"] = 10
    assert any("topic weights must sum to 100" in e for e in exam_engine.validate_exam(b1)["errors"])
    b2 = copy.deepcopy(exam); b2["items"][0]["points"] = 5
    assert any("item points" in e for e in exam_engine.validate_exam(b2)["errors"])
    b3 = copy.deepcopy(exam); b3["items"][4]["rubric_steps"][0]["points"] = 1
    assert any("rubric_steps sum" in e for e in exam_engine.validate_exam(b3)["errors"])
    b4 = copy.deepcopy(exam); b4["items"][0]["common_traps"] = []
    assert any("common_traps" in e for e in exam_engine.validate_exam(b4)["errors"])
    b5 = copy.deepcopy(exam); b5["items"][0]["target_minutes"] = 0
    assert any("target_minutes" in e for e in exam_engine.validate_exam(b5)["errors"])
    b6 = copy.deepcopy(exam); b6["items"][1]["id"] = b6["items"][0]["id"]
    assert any("duplicate item id" in e for e in exam_engine.validate_exam(b6)["errors"])

    print("Exam engine + dual-track triage + error-tag advice + 6 negative controls PASS")


def long_content_exam(exam: dict) -> dict:
    """Stress text hidden until study/submit and a deliberately wide, valid MathML line."""
    stress = copy.deepcopy(exam)
    item = stress["items"][0]
    identity = "dim(ker(A))+rank(A)=dim(ker(A))+dim(col(A))=dim(ker(A))+dim(row(A))=5"
    item["method_cue"] += " 核对：" + identity
    item["explanation"] += " 验算：" + identity
    terms = "<mo>+</mo>".join(f"<mn>{i}</mn>" for i in range(1, 21))
    item["mathml"] = f'<math display="block"><mrow>{terms}<mo>=</mo><mn>210</mn></mrow></math>'
    return stress


def assert_fits(page, state):
    excess = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert excess <= 1, f"{page.viewport_size['width']}px {state}: page overflows by {excess}px"
    return excess


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    exam = json.loads(EXAM_PATH.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
        exe = shutil.which("chromium") or shutil.which("google-chrome")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        for width, height in ((1366, 768), (390, 844), (320, 640)):
            narrow = width == 320
            blueprint = long_content_exam(exam) if narrow else exam
            out = Path(td) / f"exam-{width}.html"
            out.write_text(build_exam_studio.build_exam_html(blueprint), encoding="utf-8")
            ctx = browser.new_context(viewport={"width": width, "height": height}, offline=True)
            page = ctx.new_page()
            console_errs, page_errs, ext_reqs = [], [], []
            page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errs.append(str(e)))
            page.on("request", lambda r: ext_reqs.append(r.url) if not r.url.startswith("file:") else None)
            page.goto(out.as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready")
            initial = assert_fits(page, "mock")
            assert not page.locator("merror").count()
            assert page.locator("math").count() == (5 if narrow else 4)
            assert page.locator("#cheat-panel").is_hidden()
            assert page.locator("#steps-q-diag-judge").is_hidden()

            # Do not confuse an updated button label or per-item badge with a live total countdown.
            def remaining():
                minutes, seconds = map(int, page.inner_text("#timer-display").split(":"))
                return minutes * 60 + seconds

            before = remaining()
            assert before == exam["total_minutes"] * 60
            page.locator('input[name="ans-q-rank-nullity"][value="2"]').check()
            page.click("#btn-timer-toggle")
            # Locator waits do not ask Chromium to eval a predicate under the strict CSP.
            page.locator('.item-elapsed[data-item="q-rank-nullity"]').filter(
                has_text=re.compile(r"用时 (?!00:00)\d{2}:\d{2}")
            ).wait_for(timeout=5000)
            page.click("#btn-timer-toggle")
            after = remaining()
            assert 0 < after < before, f"countdown did not decrease: {before} -> {after}"
            if narrow:
                page.wait_for_timeout(1150)  # more than one tick while paused
                assert remaining() == after, "countdown continued while paused"

            if narrow:
                page.click("#mode-study")
                assert page.locator("#steps-q-diag-judge").is_visible()
                assert page.locator("#rev-q-rank-nullity").is_visible()
                study = assert_fits(page, "study with long formula")
                # Both ends of the wide MathML must be reachable inside its own scroller.
                eq = page.locator(".eq").first
                assert eq.evaluate("""el => {
                    const terms = el.querySelectorAll('mn');
                    const box = el.getBoundingClientRect();
                    const startsInside = terms[0].getBoundingClientRect().left >= box.left - 1;
                    el.scrollLeft = el.scrollWidth;
                    const last = terms[terms.length - 1].getBoundingClientRect();
                    return startsInside && el.scrollLeft > 0 && last.right <= box.right + 1
                        && last.left >= box.left - 1;
                }"""), "wide equation is clipped, not locally scrollable"
                page.click("#mode-mock")
                assert page.locator("#rev-q-rank-nullity").is_hidden()
            page.fill("#ans-q-rank-calc", "2")
            page.locator('input[name="ans-q-eigen-trap"][value="0"]').check()
            page.select_option('.err-tag[data-item="q-eigen-trap"]', "concept")
            page.fill("#ans-q-eigen-max", "5")
            page.locator('.overrun-chk[data-item="q-diag-judge"]').check()
            page.click("#btn-submit")
            assert page.locator("#triage-panel").is_visible()
            assert page.locator("#cheat-panel").is_visible()
            assert page.locator("#steps-q-diag-judge").is_visible()
            assert page.locator("#ans-q-rank-calc").is_disabled()
            assert page.locator("#btn-timer-toggle").is_disabled()
            assert page.inner_text("#btn-timer-toggle") == "已交卷"
            assert "40 / 50" in page.inner_text("#score-row") and "0 / 50" in page.inner_text("#score-row")
            assert "相似对角化判别" in page.locator("#triage-body tr").first.inner_text()
            assert "反例纠偏" in page.inner_text("#triage-body")

            page.locator('.step-chk[data-item="q-diag-judge"][data-idx="0"]').check()
            assert "40 / 50" in page.inner_text("#score-row") and "5 / 50" in page.inner_text("#score-row")
            page.locator("#handoff-details summary").click()
            assert page.locator("#handoff-json").is_visible()
            handoff = json.loads(page.input_value("#handoff-json"))
            assert handoff["exam_id"] == exam["id"]
            assert len(handoff["triage_ranking"]) == len(exam["topics"])
            assert (handoff["auto_earned"], handoff["auto_total"], handoff["self_earned"], handoff["self_total"]) == (40, 50, 5, 50)
            assert handoff["study_opened_before_submit"] is narrow
            report = assert_fits(page, "submitted report with open handoff")
            if narrow:
                assert page.locator("#triage-panel .table-wrap").evaluate("""el => {
                    el.scrollLeft = el.scrollWidth;
                    return el.scrollLeft > 0 && el.querySelector('th:last-child').getBoundingClientRect().right
                        <= el.getBoundingClientRect().right + 1;
                }"""), "report's last column cannot be reached"
            assert not (console_errs or page_errs or ext_reqs), (console_errs, page_errs, ext_reqs)
            ctx.close()
            widths = f"mock={initial}px, " + (f"study={study}px, " if narrow else "") + f"report={report}px"
            print(f"exam prep offline {width} PASS ({widths}; countdown {before}->{after}s; objective 40/50, self 5/50, handoff verified)")
        browser.close()


if __name__ == "__main__":
    test_engine_and_negatives()
    test_browser_offline()
