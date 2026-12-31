"""Exercise real controls in the standalone RC lesson, offline."""

from pathlib import Path
import shutil, math
from playwright.sync_api import sync_playwright

html = Path(__file__).resolve().parents[1] / "examples/rc-studio.html"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    for w, h in [(1366, 768), (390, 844), (320, 640), (844, 390)]:
        q = b.new_page(
            viewport={"width": w, "height": h}, offline=True, has_touch=w < 600
        )
        errors = []
        q.on("pageerror", lambda e: errors.append(str(e)))
        q.on(
            "request",
            lambda r: errors.append(r.url) if r.url.startswith("http") else None,
        )
        q.set_default_timeout(3500)
        q.goto(html.as_uri())

        def layout():
            assert q.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (
                w,
                q.url,
            )
            assert not q.locator("svg:visible").evaluate_all(
                "els=>els.some(e=>/NaN|Infinity/.test(e.innerHTML))"
            )

        def click(s):
            if w < 600:
                q.tap(s)
            else:
                q.click(s)

        layout()
        click(".tile")
        layout()
        click("#contact")
        q.wait_for_function("() => t>0.04")
        click("#contact")
        assert q.evaluate("!on && !playing && model().i===0 && model().q>0")
        before = q.evaluate("model().u")
        click("[data-case=keep]")
        assert q.locator("#forkExplain").inner_text().startswith("判断正确")
        layout()
        click("#branch")
        assert math.isclose(q.evaluate("model().u"), 5 - (5 - before) / math.e)
        click("#resistor")
        click("#capacitor")
        assert q.evaluate("r===20&&c===200&&!on&&t===0")
        click("#tauBtn")
        assert math.isclose(q.evaluate("model().u"), 5 - 5 / math.e)
        old = q.locator("#plates").inner_html()
        click("#yawL")
        assert old != q.locator("#plates").inner_html()
        click("#next")
        q.locator("#work button").nth(2).click()
        assert q.locator("#tangent").is_visible()
        assert math.isclose(q.evaluate("model().slope"), 5 / math.e / 4)
        click("#work summary")
        click("#next")  # last derivation before the comparison scene
        layout()
        click("#next")
        click("#plot")
        assert q.locator("#prediction").input_value()
        q.fill("#prediction", "2")
        q.locator("#trial .row button").nth(1).click()
        assert q.locator("#trialMsg").inner_text().startswith("对")
        click("#normalize")
        assert q.evaluate(
            "document.querySelectorAll('#traces polyline')[0].getAttribute('points')===document.querySelectorAll('#traces polyline')[1].getAttribute('points')"
        )
        layout()
        click("#next")
        for value, expected in [("10", "偏早"), ("20", "偏晚"), ("12.43", "达到要求")]:
            q.fill("#answer", value)
            click("#design button")
            assert expected in q.locator("#feedback").inner_text()
        layout()
        q.reload()
        assert q.locator("#challenge").is_visible()
        click("#homeBtn")
        assert q.locator("#home").is_visible()
        assert not errors, errors
        print(w, "PASS", flush=True)
        q.close()
    b.close()
