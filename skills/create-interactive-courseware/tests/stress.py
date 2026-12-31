"""Exercise long-course navigation without pretending to validate course content."""

from pathlib import Path
import sys, tempfile, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import build
from audit import launch, sync_playwright

with tempfile.TemporaryDirectory() as name, sync_playwright() as p:
    folder = Path(name)
    src = folder / "long.json"
    pages = [
        dict(
            id=f"p-{i}",
            title=f"练习 {i}",
            body=f'<p>{i} × 2 = {2*i}</p><a href="#p-0">首页</a>',
        )
        for i in range(704)
    ]
    src.write_text(
        json.dumps(dict(title="Navigation test", pages=pages)), encoding="utf-8"
    )
    out = folder / "long.html"
    build(src, out)
    browser = launch(p)
    page = browser.new_page(offline=True)
    page.goto(out.as_uri() + "#p-703")
    page.locator("#p-703 a").click()
    page.wait_for_selector("#p-0")
    page.locator("#menu").click()
    page.locator("#toc a").nth(500).click()
    page.wait_for_selector("#p-500")
    page.keyboard.press("ArrowRight")
    page.wait_for_selector("#p-501")
    page.reload()
    page.wait_for_selector("#p-501")
    assert page.locator("section:visible").count() == 1
    print("704-page navigation passed")
    browser.close()
