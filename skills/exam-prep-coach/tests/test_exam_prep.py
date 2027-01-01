"""Unit, triage-engine, negative-control, and offline Playwright tests for exam-prep-coach."""
from __future__ import annotations

import copy
import json
import shutil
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


def test_browser_offline() -> None:
    from playwright.sync_api import sync_playwright

    exam = json.loads(EXAM_PATH.read_text(encoding="utf-8"))
    html_text = build_exam_studio.build_exam_html(exam)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "exam.html"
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
                    })"""
                )
                assert metrics["overflow"] <= 1, f"{width} overflow: {metrics['overflow']}px"
                assert metrics["merrors"] == 0, f"{width} merrors"
                assert metrics["mathCount"] == 4, f"{width} mathCount={metrics['mathCount']}"

                if width == 1366:
                    # Cheat sheet and rubric steps hidden during mock mode
                    assert page.locator("#cheat-panel").is_hidden()
                    assert page.locator("#steps-q-diag-judge").is_hidden()
                    # Start timer & focus q-rank-nullity -> per-item elapsed badge ticks
                    page.click("#btn-timer-toggle")
                    page.locator('input[name="ans-q-rank-nullity"][value="2"]').check()
                    page.wait_for_timeout(1250)
                    elapsed_txt = page.inner_text('.item-elapsed[data-item="q-rank-nullity"]')
                    assert elapsed_txt != "用时 00:00", f"timer did not tick: {elapsed_txt}"
                    # Answer remaining objective questions (3 correct = 40/50, miss q-eigen-trap)
                    page.fill("#ans-q-rank-calc", "2")
                    page.locator('input[name="ans-q-eigen-trap"][value="0"]').check()
                    page.select_option('.err-tag[data-item="q-eigen-trap"]', "concept")
                    page.fill("#ans-q-eigen-max", "5")
                    page.locator('.overrun-chk[data-item="q-diag-judge"]').check()
                    page.click("#btn-submit")
                    assert not page.locator("#triage-panel").is_hidden()
                    assert not page.locator("#cheat-panel").is_hidden()
                    assert not page.locator("#steps-q-diag-judge").is_hidden()
                    assert "40 / 50" in page.inner_text("#score-row")
                    assert "相似对角化判别" in page.locator("#triage-body tr").first.inner_text()
                    assert "反例纠偏" in page.inner_text("#triage-body")
                    # Check handoff JSON export parses cleanly
                    handoff_raw = page.input_value("#handoff-json")
                    handoff = json.loads(handoff_raw)
                    assert handoff["exam_id"] == exam["id"]
                    assert len(handoff["triage_ranking"]) == len(exam["topics"])
                    # Check a rubric step -> only self-score updates
                    page.locator('.step-chk[data-item="q-diag-judge"][data-idx="0"]').check()
                    assert "40 / 50" in page.inner_text("#score-row") and "5 / 50" in page.inner_text("#score-row")

                ctx.close()
                print(f"exam prep browser {width} PASS (overflow={metrics['overflow']}px, math={metrics['mathCount']})")
            browser.close()


if __name__ == "__main__":
    test_engine_and_negatives()
    test_browser_offline()
