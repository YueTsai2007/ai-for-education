"""Browser-backed, concrete screenshot states, not a learned-aesthetic score.

Run on generated all.html (or its Reveal variant), with an independent evidence
directory. These are six-short-lesson regression checks, not requirements for
every course. A runner that cannot launch Chromium has not captured evidence.
"""
import argparse
import math
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit import launch


def goto(page, ident):
    page.evaluate("(id) => go(pages.findIndex(p => p.id === id), false)", ident)
    page.locator(f"#{ident}").wait_for(state="visible")
    page.evaluate("document.fonts.ready")


def take(page, evidence, name):
    page.screenshot(path=str(evidence / (name + ".png")), animations="disabled")


def rc_first_screen(page, width, height, state):
    if width < 1200:
        return
    assert page.evaluate("main.scrollHeight <= main.clientHeight + 1"), (
        width, height, state, "RC lesson requires scrolling"
    )
    clipped = page.locator("#rc-lab").evaluate("""section => {
      const viewport = document.querySelector('main').getBoundingClientRect();
      const important = [
        ['title', 'h1'], ['chart', '.chart svg'], ['readout', '.chart output'],
        ['note', 'small'], ['unit conversion', '.rc-units'],
        ['sliders', '.fields input'], ['save/reset', '.instruments button'],
        ['playback', '.transport button, .transport select']
      ];
      if(section.querySelector('.saved').textContent.trim()) {
        important.push(['saved comparison', '.saved']);
      }
      return important.flatMap(([name, selector]) => {
        const items=[...section.querySelectorAll(selector)];
        if(!items.length) return [name+' missing'];
        return items.filter(e=>{
          const r=e.getBoundingClientRect();
          return r.height<=0 || r.width<=0 || r.top<viewport.top-1 ||
            r.bottom>viewport.bottom+1 || r.left<viewport.left-1 ||
            r.right>viewport.right+1;
        }).map(e=>name+' '+(e.getAttribute('aria-label')||e.textContent.slice(0,30)));
      });
    }""")
    assert not clipped, (width, height, state, clipped)


def check(path, browser, width, height, evidence):
    page = browser.new_page(
        viewport={"width": width, "height": height}, offline=True,
        reduced_motion="reduce", device_scale_factor=1,
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    try:
        page.goto(path.resolve().as_uri())
        page.wait_for_function("() => !window.Reveal || deck.isReady()")
        goto(page, "fourier-start")
        plate = page.locator("#fourier-start .wave-plate")
        assert plate.locator(".axis-ticks span").all_text_contents() == ["0", "1"]
        assert plate.locator(".point-heading").inner_text() == "瞬时值"
        assert plate.locator(".area-key").inner_text().split()[0] == "整段面积："
        assert plate.locator(".area-key .positive-key").inner_text() == "上方 (+)"
        assert plate.locator(".area-key .negative-key").inner_text() == "下方 (−)"
        assert plate.locator(".product .above").evaluate(
            "(e) => getComputedStyle(e).fill"
        ) == "rgb(197, 205, 216)"
        assert "wave-negative-fill" in plate.locator(".product .below").evaluate(
            "(e) => getComputedStyle(e).fill"
        )
        dimensions = plate.evaluate("""figure => {
          const r = s => figure.querySelector(s).getBoundingClientRect();
          const axis = r('.axis-ticks'), rows = [...figure.querySelectorAll('.trace-row svg')].map(e=>e.getBoundingClientRect());
          const labels = [...figure.querySelectorAll('.trace-row')].map(row=>[...row.children].map(e=>e.getBoundingClientRect()));
          const read = r('.point-heading'), box=figure.getBoundingClientRect();
          const labelMargin = [...figure.querySelectorAll('.signal > span, .probe > span')].every(label=>{
            const text=document.createRange(); text.selectNodeContents(label);
            const glyphs=text.getBoundingClientRect(), curve=label.nextElementSibling.getBoundingClientRect();
            return curve.left-glyphs.right>=3;
          });
          return {
            matchedAxis: rows.length===3 && rows.every(b=>Math.abs(b.left-axis.left)<1 && Math.abs(b.width-axis.width)<1 && b.height>=50),
            labelsSeparate: labels.every(([left,plot,right]) => left.right<=plot.left+1 && plot.right<=right.left+1),
            headingFits: read.left >= box.left && read.right<=box.right+1,
            labelMargin,
            noOverflow: figure.scrollWidth <= figure.clientWidth+2
          };
        }""")
        assert all(dimensions.values()), (width, dimensions)
        status = page.locator("#fourier-start .choices p[role=status]")
        before = status.inner_text()
        assert before == "选一个判断，看看理由。"
        sample = plate.locator(".product b")
        assert sample.inner_text() == "0.559"
        take(page, evidence, "fourier-200ms-prediction")
        if width >= 1200:
            assert page.evaluate("main.scrollHeight <= main.clientHeight + 1"), (
                width, height, "Fourier prediction first screen requires scrolling"
            )
        control = plate.locator("input")
        control.fill("150")
        assert "异号" in plate.locator("output").inner_text()
        v = math.sin(2 * math.pi * 3 * .15) * math.sin(2 * math.pi * 4 * .15)
        assert math.isclose(float(sample.inner_text().replace("−", "-")), v, abs_tol=.00051)
        assert status.inner_text() == before, "moving the sample revealed a hypothesis answer"
        take(page, evidence, "fourier-150ms-prediction")
        control.press("Home")
        assert "乘积为零" in plate.locator("output").inner_text()
        control.press("End")
        assert "乘积为零" in plate.locator("output").inner_text()
        take(page, evidence, "fourier-1s-endpoint")
        assert status.inner_text() == before

        goto(page, "eigen-start")
        eigen = page.locator("#eigen-start")
        assert "沿轴反向" in eigen.locator(".choices h2").inner_text()
        assert eigen.locator(".directions button").first.get_attribute("aria-pressed") == "true"
        assert "斜向" in eigen.locator(".opening > p").inner_text()
        take(page, evidence, "eigen-slanted-comparison")
        eigen.get_by_role("button", name="沿轴反向", exact=True).click()
        assert "方向反转" in eigen.locator("figcaption").inner_text()
        assert eigen.locator(".directions button").nth(1).get_attribute("aria-pressed") == "true"
        assert eigen.locator(".choices p[role=status]").inner_text() == before
        take(page, evidence, "eigen-reversed-before-answer")
        eigen.get_by_role("button", name="算", exact=True).click()
        assert "负特征值" in eigen.locator(".choices p[role=status]").inner_text()

        goto(page, "rc-lab")
        rc = page.locator("#rc-lab")
        assert "横虚线" in rc.locator("small").inner_text()
        assert "空心标记" in rc.locator("small").inner_text()
        units = rc.locator(".rc-units")
        assert units.inner_text() == "kΩ × μF = ms。"
        assert units.evaluate("""e => {
          const text=document.createRange();text.selectNodeContents(e);
          const bounds=e.getBoundingClientRect(), parent=e.parentElement.getBoundingClientRect();
          return getComputedStyle(e).whiteSpace==='nowrap' &&
            text.getClientRects().length===1 && bounds.right<=parent.right+1 &&
            bounds.left>=parent.left-1;
        }"""), "RC unit note wrapped or overflowed"
        threshold = rc.locator('svg path[stroke-dasharray="5 4"]')
        ghost = rc.locator('svg polyline[stroke-dasharray="6 4"]')
        assert threshold.count() == 1 and ghost.count() == 0
        saved = rc.locator(".instruments .saved")
        assert saved.count() == 1 and rc.locator(".chart .saved").count() == 0
        assert not saved.is_visible(), "empty comparison should consume no room"
        take(page, evidence, "rc-before-baseline")
        rc_first_screen(page, width, height, "before baseline")
        rc.locator(".save").click()
        rc.locator(".fields input").nth(1).fill("2")
        assert rc.locator("[data-lab]").get_attribute("data-has-baseline") == "1"
        assert threshold.count() == 1 and ghost.count() == 1
        assert rc.locator('svg circle[fill="white"][stroke="#64748b"]').count() == 1
        assert "对照组" in saved.inner_text()
        assert saved.is_visible()
        assert all(x in saved.inner_text() for x in ("3.161 V", "1.839 mA", "1 ms"))
        assert saved.evaluate(
            """e => e.getBoundingClientRect().top >=
                  e.parentElement.querySelector('.reset').getBoundingClientRect().bottom-1
                  && e.scrollWidth<=e.clientWidth+2"""
        ), "saved comparison overlaps controls or overflows"
        take(page, evidence, "rc-after-baseline")
        rc_first_screen(page, width, height, "after baseline")
        assert not errors, errors
    finally:
        page.close()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("course", type=Path)
    cli.add_argument("--evidence", required=True, type=Path)
    args = cli.parse_args()
    # Refuse to overwrite old visual evidence. Keep revisions in separate dirs.
    args.evidence.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as p:
        browser = launch(p)
        try:
            for width, height in [(1280, 720), (1366, 768), (390, 844)]:
                target = args.evidence / f"{width}x{height}"
                target.mkdir()
                check(args.course, browser, width, height, target)
                print(f"{args.course}: figure states PASS {width}x{height}")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
