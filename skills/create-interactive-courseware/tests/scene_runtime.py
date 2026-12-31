"""Build a tiny real-lesson fixture and exercise the scene/legacy API, offline."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from build import build


def laboratory(attr):
    surface = ('<div data-scene-surface></div>' if attr == 'text-surface' else
               '<svg width="180" height="60" viewBox="0 0 120 40" aria-label="坐标图"></svg>')
    return f"""<div data-lab data-{attr}><div class="fields"></div>
    {surface}
    <output></output><p class="saved"></p>
    <select aria-label="播放速度"><option value="1">1×</option></select>
    <button class="play">播放</button><button class="back">后退</button><button class="step">前进</button>
    <button class="save">对照</button><button class="reset">复位</button><button class="nudge">坐标加一</button></div>"""


def build_fixture(directory):
    src, dst = directory / "fixture.json", directory / "fixture.html"
    src.write_text(json.dumps({"title": "Scene contract test", "pages": [
        {"id": "operate", "title": "探针", "body": laboratory("stable") + laboratory("legacy") + laboratory("text-surface")},
        {"id": "end", "title": "下一页", "body": "<p>不应误翻到此页。</p>"}]}))
    shutil.copyfile(HERE / "fixtures" / "scene.js", src.with_suffix(".js"))
    build(src, dst)
    return dst


def browser(path, executable, evidence=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=executable)
        for reduce in [False, True]:
            page = b.new_page(reduced_motion="reduce" if reduce else "no-preference", offline=True, has_touch=True)
            try:
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(path.as_uri())
                assert page.evaluate("checkScene()")
                # A real keypress and a real tap without dragging choose the same position.
                box = page.locator("[data-stable]")
                box.locator(".reset").click()
                slider = box.get_by_role("slider")
                slider.focus()
                slider.press("Home")
                for _ in range(4):
                    slider.press("ArrowRight")
                page.wait_for_function("() => probe.getSnapshot().params[0]===4")
                box.locator("svg").scroll_into_view_if_needed()
                xy = box.locator("svg").evaluate("""svg => {
                    const pt = new DOMPoint(70, 20).matrixTransform(svg.getScreenCTM());
                    return [pt.x, pt.y];
                }""")
                page.touchscreen.tap(*xy)
                page.wait_for_function("() => document.querySelector('[data-stable] circle').getAttribute('cx')==='70'")
                assert page.locator("#operate").is_visible()
                if not reduce:
                    box.locator(".play").click()
                    page.emulate_media(reduced_motion="reduce")
                    page.wait_for_function("() => !probe.getSnapshot().playing && document.querySelector('[data-stable]').dataset.reduced==='true'")
                assert page.evaluate("checkSceneDisposal()")
                assert not errors, errors
            except Exception:
                if evidence:
                    try:
                        evidence.mkdir(parents=True,exist_ok=True)
                        page.screenshot(path=str(evidence/f"scene-failure-{'reduced' if reduce else 'normal'}.png"),
                                        animations="disabled",timeout=4000)
                    except Exception as exc:
                        print("Unable to capture scene failure:",exc)
                raise
            finally:
                page.close()
        b.close()
    print("Scene browser PASS: two motion modes; keyboard, tap, identity, compare/restore and teardown")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chromium", help="path to a working Chromium")
    cli.add_argument("--evidence", type=Path, default=os.environ.get("COURSEWARE_QA_EVIDENCE"), help="save failure screenshot")
    cli.add_argument("--dom", action="store_true", help="DOM contract only, requires optional jsdom")
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        path = build_fixture(Path(tmp))
        if args.dom:
            subprocess.run(["node", str(HERE / "scene_dom.cjs"), str(path)], check=True)
        else:
            browser(path, args.chromium or shutil.which("chromium"), args.evidence)
