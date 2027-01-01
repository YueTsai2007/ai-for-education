"""Check the generated reading shelf with Playwright (set CHROMIUM for a system browser)."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_v45_shelf import OUT, STUDIES, page

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or None, args=["--no-sandbox"])
    for width in (320, 390, 1366):
        for en in (False, True):
            name = "index.en.html" if en else "index.html"
            entry = OUT / name
            assert entry.read_bytes() == page(en).encode()
            ctx = browser.new_context(viewport={"width": width, "height": 840}, offline=True, java_script_enabled=False)
            p = ctx.new_page()
            p.goto(entry.as_uri())
            assert p.locator("h1").count() == 1
            assert [link.get_attribute("href") for link in p.locator("ol a").all()] == [s[0]+".html" for s in STUDIES]
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            p.keyboard.press("Tab")
            assert p.locator("header a").evaluate("node=>node===document.activeElement")
            p.keyboard.press("Tab")
            p.keyboard.press("Enter")
            p.wait_for_url("**/column-space-3d-view.html")
            assert p.url.endswith("column-space-3d-view.html")
            p.go_back()
            for anchor in p.locator("a[href]").all():
                assert (OUT / anchor.get_attribute("href")).is_file()
            for anchor in (p.locator("ol a").all() if width == 320 and not en else []):
                anchor.click()
                assert p.title() and p.url.startswith(OUT.as_uri())
                p.go_back()
            p.locator("summary").last.click()
            assert p.locator("details").last.get_attribute("open") is not None
            p.locator("summary").last.click()
            p.evaluate("window.scrollTo(0,0)")
            if d := os.getenv("SHELF_SCREENSHOTS"):
                Path(d).mkdir(parents=True,exist_ok=True)
                p.screenshot(path=str(Path(d)/f"{name}-{width}.png"),full_page=True)
            ctx.close()
    browser.close()
print("Six offline file:// layouts passed (JS disabled); checked navigation, keyboard, width and author disclosure.")
