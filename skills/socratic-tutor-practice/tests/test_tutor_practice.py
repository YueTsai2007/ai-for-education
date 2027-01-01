"""Unit tests, negative controls, and offline browser checks for socratic-tutor-practice."""
from __future__ import annotations

import copy
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_practice import build_html
from diagnostic_engine import evaluate_session, recommend_next, validate_bank


def check_paths(bank: dict) -> None:
    """Enumerate each example concept separately, using representative numeric errors."""
    for concept in bank["concepts"]:
        cid = concept["id"]
        items = {it["id"]: it for it in bank["items"] if it["concept"] == cid}
        single = dict(bank, concepts=[concept], items=list(items.values()),
                      misconceptions=[m for m in bank["misconceptions"] if m["concept"] == cid])
        pending = [[]]
        outcomes = set()
        while pending:
            history = pending.pop()
            report = evaluate_session(single, history)
            rec = recommend_next(single, report)
            iid = rec["item_id"]
            if iid is None:
                outcomes.add(rec["action"])
                if rec["action"] == "complete":
                    last = report["attempts"][-1]
                    assert last["stage"] == "transfer" and last["correct"] and not last["used_hints"]
                    assert any(a["stage"] != "transfer" and a["correct"] and not a["used_hints"]
                               for a in report["attempts"][:-1])
                    assert not report["concepts"][cid]["active_misconceptions"]
                continue
            assert iid not in {a["item_id"] for a in history}
            item = items[iid]
            if item["kind"] == "choice":
                values = range(len(item["options"]))
            else:
                values = [item["answer"], 177] + [r.get("target", -item["answer"]) for r in item["rules"]]
            for value in values:
                for hints in ([0] if item["stage"] == "transfer" else [0, 1]):
                    pending.append(history + [dict(item_id=iid, response=value, used_hints=hints)])
        assert outcomes == {"complete", "needs_new_items"}, cid


def main() -> None:
    bank_path = ROOT / "examples/cross_discipline_bank.json"
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    errs = validate_bank(bank)
    assert not errs, errs

    check_paths(bank)

    # Independent arithmetic verification of Simpson's paradox example
    assert math.isclose(18 / 20, 0.90) and math.isclose(85 / 100, 0.85)
    assert math.isclose(50 / 100, 0.50) and math.isclose(8 / 20, 0.40)
    assert math.isclose((18 + 50) / (20 + 100), 68 / 120)
    assert math.isclose((85 + 8) / (100 + 20), 93 / 120)
    assert 68 / 120 < 93 / 120
    # Independent RC transfer arithmetic check: 5 - 3/e ≈ 3.8964
    items = {it["id"]: it for it in bank["items"]}
    assert round(5 - 3 / math.e, 2) == items["charge-transfer"]["answer"]
    assert items["rc-transfer"]["answer"] == 1.8
    assert items["eig-transfer"]["answer"] == -9 / 3 == 6 / -2
    assert items["sim-transfer"]["options"][0]["correct"]
    assert math.isclose(.3 * 98 + .7 * 78, 84) and math.isclose(.3 * 96 + .7 * 76, 82)

    # Adaptive session flow check:
    # 1) Wrong answer on rc-diag -> misconception_active -> recommends rc-rem-zero
    rep1 = evaluate_session(bank, [{"item_id": "rc-diag", "response": 0, "used_hints": 0}])
    assert rep1["concepts"]["rc-open-circuit"]["evidence_level"] == "misconception_active"
    rec1 = recommend_next(bank, rep1)
    assert rec1["item_id"] == "rc-rem-zero", rec1

    # 2) Hint-assisted correct answer on remediation does NOT clear active misconception or grant independent status
    rep2 = evaluate_session(
        bank,
        [
            {"item_id": "rc-diag", "response": 0, "used_hints": 0},
            {"item_id": "rc-rem-zero", "response": 2, "used_hints": 1},
        ],
    )
    assert rep2["concepts"]["rc-open-circuit"]["evidence_level"] == "misconception_active"

    # 3) Unhinted correct on remediation clears misconception -> independent_verified -> recommends rc-transfer
    rep3 = evaluate_session(
        bank,
        [
            {"item_id": "rc-diag", "response": 0, "used_hints": 0},
            {"item_id": "rc-rem-zero", "response": 2, "used_hints": 0},
        ],
    )
    assert rep3["concepts"]["rc-open-circuit"]["evidence_level"] == "independent_verified"
    assert recommend_next(bank, rep3)["item_id"] == "rc-transfer"

    # 4) Hint-only correct on diagnostic gives guided_only (never transfer_verified)
    rep_g = evaluate_session(bank, [{"item_id": "eig-diag", "response": 0, "used_hints": 1}])
    assert rep_g["concepts"]["eigen-sign-zero"]["evidence_level"] == "guided_only"
    assert recommend_next(bank, rep_g)["action"] in ("retry_independent", "remediate", "diagnose")

    # 5) Unhinted correct on rc-transfer grants transfer_verified
    rep4 = evaluate_session(
        bank,
        [
            {"item_id": "rc-diag", "response": 0, "used_hints": 0},
            {"item_id": "rc-rem-zero", "response": 2, "used_hints": 0},
            {"item_id": "rc-transfer", "response": 1.8, "used_hints": 0},
        ],
    )
    assert rep4["concepts"]["rc-open-circuit"]["evidence_level"] == "transfer_verified"

    def answer(q, value, hints=0):
        return dict(item_id=q, response=value, used_hints=hints)

    diag, transfer = answer("rc-diag", 1), answer("rc-transfer", 1.8)
    wrong = answer("rc-diag", 2)
    cases = [
        ([transfer], "insufficient"),
        ([transfer, diag], "independent_verified"),
        ([wrong, transfer], "misconception_active"),
        ([wrong, answer("rc-rem-zero", 2)], "misconception_active"),
        ([wrong, answer("rc-rem-rise", 0), transfer], "transfer_verified"),
        ([answer("rc-diag", 1, 1), diag, transfer], "guided_only"),
        ([diag, answer("rc-transfer", 1.8, 1), transfer], "independent_verified"),
        ([diag, answer("rc-transfer", 17), transfer], "independent_verified"),
        ([diag, transfer], "transfer_verified"),
    ]
    for history, expected in cases:
        report = evaluate_session(bank, history)
        assert report["concepts"]["rc-open-circuit"]["evidence_level"] == expected, history
    rise = evaluate_session(bank, [wrong])
    assert recommend_next(bank, rise)["item_id"] == "rc-rem-rise"
    assert evaluate_session(bank, [diag, answer("rc-transfer", 17)])["attempts"][-1]["misconception"] is None
    assert recommend_next(bank, evaluate_session(bank, [answer("eig-diag", 1), diag, transfer,
        answer("charge-diag", 1), answer("charge-transfer", 3.90)]))["item_id"] == "eig-rem-sign"
    incomplete = copy.deepcopy(bank)
    incomplete["items"] = [it for it in incomplete["items"] if it["id"] not in ("rc-transfer", "rc-second")]
    assert any("missing transfer" in e for e in validate_bank(incomplete))
    mismatch = copy.deepcopy(bank)
    mismatch["items"][0]["options"][0]["misconception"] = "eig-no-negative"
    assert any("misconception" in e for e in validate_bank(mismatch))
    # Each concept must be reachable and complete without replay.
    history = []
    for _ in range(len(bank["items"])):
        rec = recommend_next(bank, evaluate_session(bank, history))
        if rec["action"] == "complete":
            break
        it = next(i for i in bank["items"] if i["id"] == rec["item_id"])
        value = it["answer"] if it["kind"] == "numeric" else next(j for j,o in enumerate(it["options"]) if o["correct"])
        history.append(answer(it["id"], value))
    assert rec["action"] == "complete"
    assert recommend_next(bank, evaluate_session(bank, [answer("rc-diag", 1, 1)]))["item_id"] == "rc-diag-alt"
    exhausted = [
        answer(it["id"], next(j for j, opt in enumerate(it["options"]) if opt["correct"]), 1)
        for it in bank["items"] if it["stage"] == "diagnostic"
    ]
    assert recommend_next(bank, evaluate_session(bank, exhausted))["action"] == "needs_new_items"

    for mid in bank["misconceptions"]:
        assert any(it.get("targets_misconception") == mid["id"] for it in bank["items"])
    assert recommend_next(bank, evaluate_session(bank, [diag, answer("rc-transfer", 17)]))["item_id"] == "rc-second"
    assert recommend_next(bank, evaluate_session(bank, [answer("rc-diag", 0),
        answer("rc-rem-zero", 2, 1)]))["item_id"] == "rc-rem-hold"
    # 5 Negative controls
    # (a) Prerequisite cycle
    b_cyc = copy.deepcopy(bank)
    b_cyc["concepts"][0]["prerequisites"] = ["eigen-sign-zero"]
    b_cyc["concepts"][2]["prerequisites"] = ["rc-open-circuit"]
    assert any("cycle" in e for e in validate_bank(b_cyc))

    # (b) Missing misconception binding on wrong option
    b_misc = copy.deepcopy(bank)
    del b_misc["items"][0]["options"][0]["misconception"]
    assert any("misconception" in e for e in validate_bank(b_misc))

    # (c) All choice items correct at index 0
    b_fixed = copy.deepcopy(bank)
    for it in b_fixed["items"]:
        if it["kind"] == "choice":
            correct = [o for o in it["options"] if o.get("correct")]
            wrongs = [o for o in it["options"] if not o.get("correct")]
            it["options"] = correct + wrongs
    assert any("same index" in e for e in validate_bank(b_fixed))

    # (d) Transfer item missing changed_condition
    b_tr = copy.deepcopy(bank)
    for it in b_tr["items"]:
        if it["id"] == "rc-transfer":
            del it["changed_condition"]
    assert any("changed_condition" in e for e in validate_bank(b_tr))

    # (e) hints[0] leaks answer
    b_leak = copy.deepcopy(bank)
    b_leak["items"][0]["hints"][0] = "答案明显是保持在 3.0 V 不变，不用算。"
    assert any("leaks" in e for e in validate_bank(b_leak))
    print("Diagnostic state, evidence and negative controls PASS")

    # Offline Playwright Chromium checks
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "practice.html"
        out.write_text(build_html(bank), encoding="utf-8")
        exe = shutil.which("chromium") or shutil.which("google-chrome")
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
            for w, h in [(1366, 768), (390, 844), (320, 640)]:
                errors = []
                page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None)
                page.goto(out.as_uri())
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), w
                if w == 1366:
                    for samples, expected in cases:
                        state = page.evaluate("""rows => {
                            attempts = rows.map(r => ({ item_id:r.item_id, hints:r.used_hints,
                                ...grade(ITEMS[r.item_id], r.response) }));
                            const map = evaluate();
                            attempts = [];
                            return [map["rc-open-circuit"].level, recommend(map).item_id];
                        }""", samples)
                        assert state == [expected, recommend_next(bank, evaluate_session(bank, samples))["item_id"]]
                    if page.evaluate("() => { try { return !!localStorage; } catch (_) { return false; } }"):
                        page.click("#hint-btn")
                        page.reload()
                        page.locator('[data-opt="1"]').click()
                        assert "提示辅助" in page.locator("#stage").inner_text()
                        page.click("#reset-btn")
                    # Wrong answer triggers misconception -> remediation -> hint-assisted -> independent transfer
                    page.locator('[data-opt="0"]').click()
                    assert "存在活跃误区" in page.locator("#concept-bar").inner_text()
                    assert page.locator('[data-opt="1"]').is_disabled()
                    page.click("#next-btn")
                    assert "反例纠偏" in page.locator("#stage").inner_text()
                    page.click("#hint-btn")
                    page.locator('[data-opt="2"]').click()
                    assert "提示辅助" in page.locator("#stage").inner_text()
                    assert "存在活跃误区" in page.locator("#concept-bar").inner_text()
                    # Reset and complete rc concept cleanly
                    page.click("#reset-btn")
                    page.locator('[data-opt="1"]').click()
                    page.click("#next-btn")
                    assert "条件迁移" in page.locator("#stage").inner_text()
                    assert page.locator("#hint-btn, .cond-box").count() == 0
                    page.fill("#num-in", "1.8")
                    page.click('#num-form button[type="submit"]')
                    assert "已无提示迁移" in page.locator("#concept-bar").inner_text()
                    handoff = json.loads(page.input_value("#session-handoff"))
                    assert handoff["bank_id"] == bank.get("id", bank["title"])
                    assert handoff["concepts"]["rc-open-circuit"]["evidence_level"] == "transfer_verified"
                    has_ls = page.evaluate("() => { try { localStorage.setItem('_t','1'); localStorage.removeItem('_t'); return true; } catch(_) { return false; } }")
                    if has_ls:
                        page.reload(wait_until="load")
                        assert "已无提示迁移" in page.locator("#concept-bar").inner_text()
                        page.click("#reset-btn")
                        page.reload(wait_until="load")
                        assert "已无提示迁移" not in page.locator("#concept-bar").inner_text()
                assert not errors, (w, errors)
                print("practice browser", w, "PASS", flush=True)
                page.close()
            browser.close()


if __name__ == "__main__":
    main()
