"""Native keyboard/touch/mouse and offline static/print behaviour; optional Playwright Chromium."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from linked_probe_fixture import build

def run(executable=None):
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        f = Path(tmp) / "paired-slice.html"
        f.write_text(build(), encoding="utf-8")
        browser = pw.chromium.launch(executable_path=executable)
        for reduced, size in [(False, (1280, 800)), (True, (360, 800))]:
            page = browser.new_page(offline=True, has_touch=True,
                reduced_motion="reduce" if reduced else "no-preference",
                viewport=dict(zip(("width","height"), size)))
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f.as_uri())
            side, reading = page.locator("#side"), page.locator("#reading")
            side.scroll_into_view_if_needed()
            # Tap exactly the position corresponding to z=+1 in the initial projection.
            pt = side.evaluate("""s => {const v = new DOMPoint(100,90-19*Math.cos(Math.PI/6)).matrixTransform(s.getScreenCTM());return [v.x,v.y];}""")
            page.touchscreen.tap(*pt)
            assert "1.732 mm" in reading.inner_text(), reading.inner_text()
            current = reading.inner_text()
            angle = page.locator("#angle")
            angle.focus()
            angle.press("ArrowRight")
            assert angle.input_value()=="31" and reading.inner_text()==current
            page.get_by_role("button",name="切到球顶").click()
            assert "相切" in reading.inner_text()
            page.locator("#z").focus()
            page.locator("#z").press("ArrowRight")
            assert "无交点" in reading.inner_text()
            page.emulate_media(media="print")
            assert reading.is_visible() and not angle.is_visible()
            assert not page.evaluate("document.documentElement.scrollWidth>innerWidth+1")
            assert not errors,errors
            page.close()
        page = browser.new_page(offline=True, java_script_enabled=False)
        page.goto(f.as_uri())
        assert "√3" in page.locator("noscript").inner_text() and "2.000" in page.locator("output").inner_text()
        assert not page.locator(".controls").is_visible()
        page.close()
        browser.close()
    print("Linked probe browser: two viewport/motion modes, native key/tap, shared readout, print and no-JS, OK")
if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chromium",help="Installed Chromium; omit for Playwright default")
    run(cli.parse_args().chromium)
