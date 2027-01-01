"""Run the opt-in learning fixture in offline Chromium, not a benchmark course.

From the skill directory: python tests/inquiry.py [--chromium /path/to/chromium]
Requires Playwright and a usable Chromium executable.
"""
import argparse
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import build


def check(page, url):
    page.goto(url)
    group = page.locator("[data-inquiry]")
    evidence = group.locator("[data-evidence]")
    solution = group.locator("[data-solution]")
    choices = group.locator("[data-choice]")
    observe = group.locator("[data-observe]")
    revise = group.locator("[data-revise]")
    status = group.get_by_role("status")
    expect(observe).to_be_disabled()
    expect(evidence).to_be_hidden()
    expect(solution).to_be_hidden()
    choices.first.focus()
    choices.first.press("Space")
    expect(choices.first).to_have_attribute("aria-pressed", "true")
    expect(evidence).to_be_hidden()
    expect(solution).to_be_hidden()
    expect(status).not_to_contain_text("正确")
    observe.click()
    expect(evidence).to_be_visible()
    expect(evidence).to_be_focused()
    expect(solution).to_be_hidden()
    choices.last.click()
    revise.click()
    expect(status).to_contain_text("从「变小」改选了「变大」")
    expect(solution).to_be_hidden()
    # The student can reconsider without changing their original prediction.
    choices.first.click()
    revise.click()
    expect(status).to_contain_text("前后都选「变小」")
    group.locator("[data-reveal]").click()
    expect(solution).to_be_visible()
    expect(solution).to_be_focused()
    page.reload()
    group.locator("[data-reveal]").click()
    expect(evidence).to_be_visible()
    expect(solution).to_be_visible()
    expect(status).to_contain_text("没有记录独立预测")
    page.locator("#next").click()

    form = page.locator("form[data-transfer]")
    field = form.get_by_role("spinbutton")
    check_value = form.get_by_role("button", name="核对数值")
    hints = form.locator("[data-hint-step]")
    status = form.get_by_role("status")
    explanation = form.locator("[data-solution]")
    for hint in hints.all():
        expect(hint).to_be_hidden()
    # A negative answer, repeated, cannot prove a specific misconception.
    field.fill("-12")
    for i in range(2):
        check_value.click()
        expect(status).to_have_text(("同题重试" if i else "未开提示或解法") + "：数值与参考值不符；请检查题设、列式和单位。")
        expect(explanation).to_be_hidden()
        expect(hints.first).to_be_hidden()
    for answer in ("12", "12.01", "11.99"):
        field.fill(answer)
        check_value.click()
        expect(status).to_have_text("同题重试：数值符合题设。")
        expect(form).to_have_attribute("data-last-attempt", "retry")
    expect(form).to_have_attribute("data-first-attempt", "unaided-incorrect")
    field.fill("12.011")
    check_value.click()
    expect(status).to_contain_text("不符")
    for i in range(2):
        form.locator("[data-next-hint]").click()
        expect(hints.nth(i)).to_be_visible()
        expect(hints.nth(i)).to_be_focused()
        expect(explanation).to_be_hidden()
    expect(form.locator("[data-next-hint]")).to_be_disabled()
    field.fill("12")
    check_value.click()
    expect(form).to_have_attribute("data-last-attempt", "assisted")
    expect(explanation).to_be_hidden()
    form.locator("[data-reveal]").click()
    expect(explanation).to_be_visible()
    check_value.click()
    expect(form).to_have_attribute("data-last-attempt", "review")
    page.locator("#prev").click()
    expect(solution).to_be_visible()
    page.locator("#next").click()
    expect(explanation).to_be_visible()
    # Verify opt-in controls don't change legacy feedback or second-try hints.
    page.locator("#next").click()
    page.locator("[data-feedback]").click()
    expect(page.locator("#old [role=status]").first).to_have_text("旧版即时反馈。")
    old = page.locator("form[data-answer]")
    old.get_by_role("spinbutton").fill("0")
    for text in ("核对读数", "核对读数 进一步提示：再检查单位"):
        old.get_by_role("button").click()
        expect(old.get_by_role("status")).to_have_text(text)
    page.goto(url + "#transfer")
    page.reload()  # hash-only navigation deliberately preserves state
    form.locator("[data-reveal]").click()
    expect(explanation).to_be_visible()
    expect(hints.first).to_be_hidden()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chromium", default=shutil.which("chromium"))
    args = cli.parse_args()
    with TemporaryDirectory() as d, sync_playwright() as pw:
        out = Path(d) / "fixture.html"
        build(ROOT / "tests/fixtures/inquiry.json", out)
        browser = pw.chromium.launch(executable_path=args.chromium)
        for width, height in ((1366, 768), (390, 844)):
            page = browser.new_page(offline=True, viewport={"width": width, "height": height})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(3500)
            check(page, out.as_uri())
            assert not errors, errors
            print(f"PASS: prediction, evidence, revision, fast review, transfer, legacy ({width}x{height})")
            page.close()
        browser.close()
