"""Behavior contract for teaching interactions. Pass one or more generated all.html files."""

import math
from pathlib import Path
import sys, shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]


def mouse_drag(q, selector, start, end):
    el = q.locator(selector)
    el.scroll_into_view_if_needed()
    pos = el.bounding_box()

    def move(pt, steps):
        q.mouse.move(
            pos["x"] + pos["width"] * pt[0],
            pos["y"] + pos["height"] * pt[1],
            steps=steps,
        )

    move(start, 1)
    q.mouse.down()
    move(end, 8)
    q.mouse.up()


def studio(q, reduced):
    q.goto((root / "examples/rc-studio.html").as_uri())
    q.click("h1")
    assert q.evaluate("mode===1")
    if reduced:
        assert q.evaluate("document.getAnimations().length===0")
    else:
        assert q.evaluate("document.getAnimations().length>0")
    q.click("#tauBtn")
    q.click("#sideView")
    q.wait_for_function("() => Math.abs(angle-.045)<.00001")
    assert q.evaluate("mode===1&&t===tau()")
    q.click("#spaceView")
    q.wait_for_function("() => Math.abs(angle-.81)<.00001")
    q.click("#toggle")
    q.click("[data-case=keep]")
    q.click("#guide")
    assert q.evaluate("mode===2&&step===0")
    q.click("#guide")
    assert q.evaluate("mode===2&&step===1")
    q.keyboard.press("ArrowRight")
    assert q.evaluate("step===2")
    q.keyboard.press("ArrowLeft")
    assert q.evaluate("step===1")
    q.click("#prev")
    q.click("#prev")
    assert q.evaluate("mode===1&&!on&&hold===tau()")
    assert q.is_visible("#forkResult")
    q.click("#action")
    q.click("#guide")
    q.click("#guide")
    q.click("#guide")
    assert q.evaluate("mode===2&&step===3")
    q.click("#guide")
    assert q.evaluate("mode===3")
    q.fill("#prediction", "1.8")
    q.click("#guide")
    assert q.evaluate("mode===3")
    q.locator("#trial .row button").nth(1).click()
    q.click("#normalize")
    assert q.evaluate("normalized && t===1")
    q.click("#action")
    q.fill("#answer", "12.43")
    q.click("#design button")
    q.click("#prev")
    assert q.evaluate("mode===3&&normalized&&guess===1.8")
    q.click("#action")
    assert "达到要求" in q.locator("#feedback").inner_text()


def deck(q, file):
    q.goto(Path(file).resolve().as_uri())
    q.wait_for_function("() => !window.Reveal || deck.isReady()")
    q.locator("section.active [data-feedback]").first.click()
    assert q.evaluate("index===0")
    mouse_drag(q, "section.active h1", (0.05, 0.5), (0.29, 0.5))
    assert q.evaluate("index===0")
    q.evaluate("getSelection().removeAllRanges()")
    q.click("section.active h1")
    assert q.evaluate("index===1")
    for count in [1, 2, 3]:
        q.click("section.active h1")
        assert q.locator("section.active details[open]").count() == count
    q.keyboard.press("ArrowLeft")
    assert q.locator("section.active details[open]").count() == 2
    q.click("#next")
    assert q.evaluate("index===2")
    q.click("#mode")
    q.wait_for_timeout(1250)
    assert q.evaluate("index===2 && main.scrollTop>0")
    q.click("#rc-lab h1")
    assert q.evaluate("reading && index===2")
    q.click("#mode")
    q.click("#menu")
    q.click('#toc a[href="#rc-test"]')
    q.wait_for_timeout(300)
    q.locator("#rc-test input").first.focus()
    q.click("#rc-test h1")
    assert q.evaluate("index===3")
    q.click("#menu")
    q.click('#toc a[href="#fourier-start"]')
    q.wait_for_timeout(350)
    mouse_drag(q, ".signal svg", (0.2, 0.45), (0.15, 0.55))
    assert q.evaluate("index===12")
    assert "异号" in q.locator(".wave-plate output").inner_text()
    q.locator(".wave-plate input").press("Home")
    assert "乘积为零" in q.locator(".wave-plate output").inner_text()
    q.locator(".wave-plate input").press("ArrowRight")
    assert "同号" in q.locator(".wave-plate output").inner_text()
    q.click("#menu")
    q.click('#toc a[href="#eigen-start"]')
    for i, text in [(1, "反转"), (2, "原点"), (0, "加倍")]:
        q.locator(".directions button").nth(i).click()
        assert text in q.locator("#eigen-start figcaption").inner_text()
        assert q.evaluate("index===8")
    for name in ["eigen", "fourier"]:
        q.click("#menu")
        q.click('#toc a[href="#' + name + '-lab"]')
        q.wait_for_timeout(400)
        if name == "eigen":
            mouse_drag(q, "#eigen-lab svg", (0.58, 0.35), (0.68, 0.5))
            assert q.evaluate(
                "Math.abs(JSON.parse(document.querySelector('#eigen-lab [data-lab]').dataset.values)[2])<1e-6"
            )
            q.get_by_role("button", name="压到原点").click()
            assert "λ = 0" in q.locator("#eigen-lab output").inner_text()
            q.get_by_role("button", name="反向").click()
            assert "λ = -2" in q.locator("#eigen-lab output").inner_text()
        else:
            mouse_drag(q, "#fourier-lab svg", (0.2, 0.4), (0.524, 0.4))
            assert math.isclose(
                float(q.locator("#fourier-lab input").last.input_value()),
                0.5,
                abs_tol=0.01,
            )
            assert q.evaluate("index===14")
            q.locator("#fourier-lab input").first.focus()
            q.keyboard.press("ArrowRight")
            assert q.evaluate("index===14")
        assert q.locator("#" + name + "-lab").is_visible()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("pass the path to all.html")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which("chromium"))
        for reduced in (False, True):
            q = b.new_page(
                offline=True,
                viewport=dict(width=1366, height=768),
                reduced_motion="reduce" if reduced else "no-preference",
            )
            q.set_default_timeout(4000)
            errors = []
            q.on("pageerror", lambda e: errors.append(str(e)))
            studio(q, reduced)
            print("RC navigation PASS", reduced, flush=True)
            for f in sys.argv[1:]:
                deck(q, f)
                print("Deck PASS", f, reduced, flush=True)
            assert not errors, errors
            q.close()
        b.close()
