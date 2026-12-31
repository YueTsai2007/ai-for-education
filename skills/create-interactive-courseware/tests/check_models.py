"""Run independent numerical checks against JS as rendered, plus fault injection."""

import math, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit import launch, audit, sync_playwright

path = Path(sys.argv[1]).resolve()
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    browser = launch(p)
    page = browser.new_page(offline=True)
    page.goto(path.as_uri())

    def check(slug, params, expected):
        vals = page.evaluate(
            """([s,v])=>{
          let root=document.querySelector('#'+s+'-lab [data-lab]');
          root.querySelectorAll('input').forEach((e,i)=>{e.value=v[i];e.dispatchEvent(new Event('input'))});
          return JSON.parse(root.dataset.values)
        }""",
            [slug, params],
        )
        assert len(vals) == len(expected) and all(
            math.isclose(a, b, abs_tol=1e-8) for a, b in zip(vals, expected)
        ), (slug, vals, expected)

    check("rc", [0, 2, 3], [6, 0, 2.5])
    check("rc", [6, 2, 3], [6, 5 - 5 / math.e, 2.5 / math.e])
    check("bjt", [90, 3, 2], [-40, -120])
    check("eigen", [180, -2], [2, 0, 0])
    check("eigen", [45, 1], [2**-0.5, 2**-0.5, 0])
    check("fourier", [3, 3], [1])
    check("fourier", [4, 3], [0])
    check("fiber", [4, 0.12, 1.55], [1.945760611255613])
    check("tdlas", [0, 0, 0.1], [0])
    # Independent midpoint quadrature with a different grid
    t = [2 * math.pi * (i + 0.5) / 4096 for i in range(4096)]
    x = (
        sum(math.exp(-0.05 / (1 + math.cos(u) ** 2)) * math.cos(2 * u) for u in t)
        / 2048
    )
    check("tdlas", [0, 1, 0.05], [x])
    page.evaluate("go(7)")
    form = page.locator("form[data-follow]")
    form.locator("..").evaluate("d=>d.open=true")
    for a, b, expected in [
        (-40, -120, "两步都正确"),
        (-30, -90, "第二步与所填增益一致"),
        (-40, 120, "第一步正确"),
        (20, 1, "先检查"),
    ]:
        form.locator("input").first.fill(str(a))
        form.locator("input").last.fill(str(b))
        form.locator("button").click()
        assert expected in form.locator("[role=status]").inner_text()
    print("4 follow-through branches passed")
    # Shuffled correct option positions across the six lessons
    correct_positions = page.evaluate("""()=>{
      return Array.from(document.querySelectorAll('.choices'), g => {
        const btns = Array.from(g.querySelectorAll('[data-feedback]'));
        return btns.findIndex(b => b.dataset.correct === 'true');
      });
    }""")
    assert len(correct_positions) == 6 and len(set(correct_positions)) > 1, correct_positions
    # Cross-page prediction echo
    page.evaluate("go(0)")
    page.locator("#rc-start [data-feedback]").first.click()
    page.evaluate("go(2)")
    echo_text = page.locator('#rc-lab [data-echo="rc"]').inner_text()
    assert page.locator('#rc-lab [data-echo="rc"]').is_visible() and "仍为 5 V" in echo_text, echo_text
    # Baseline overlay trace on rc-lab
    page.locator("#rc-lab .save").click()
    page.locator("#rc-lab input[type=range]").nth(1).evaluate(
        "s=>{s.value=2;s.dispatchEvent(new Event('input'))}"
    )
    assert page.locator("#rc-lab [data-lab]").get_attribute("data-has-baseline") == "1"
    assert page.locator("#rc-lab svg polyline[stroke-dasharray]").count() >= 1
    page.locator("#rc-lab .reset").click()
    # Directional / sign / tiered numeric hints
    page.evaluate("go(11)")  # eigen-test
    eform = page.locator("#eigen-test form[data-answer]")
    eform.locator("input").fill("2")
    eform.locator("button").click()
    assert "符号反了" in eform.locator("[role=status]").inner_text()
    page.evaluate("go(3)")  # rc-test
    rform = page.locator("#rc-test form[data-answer]")
    rform.locator("input").fill("2")
    rform.locator("button").click()
    assert "偏小" in rform.locator("[role=status]").inner_text()
    rform.locator("input").fill("10")
    rform.locator("button").click()
    msg2 = rform.locator("[role=status]").inner_text()
    assert "偏大" in msg2 and "进一步提示" in msg2, msg2
    print("pedagogy checks passed")
    page.close()
    print("10 numerical checks passed")
    bad = Path(tmp) / "broken.html"
    bad.write_text(
        path.read_text(encoding="utf-8").replace(
            "<article>",
            '<article><a id="menu" href="#missing">link</a><p style="width:5px;white-space:nowrap">overflow</p><merror>?</merror>'
            '<svg viewBox="0 0 100 60" width="100" height="60"><text x="20" y="32" font-size="18">ABC</text>'
            '<text x="20" y="32" font-size="18">XYZ</text></svg>',
            1,
        ),
        encoding="utf-8",
    )
    result = audit(browser, bad, 390, 844)
    for message in ["duplicate ID", "missing-anchor: #missing", "width P", "math error", "SVG text overlap"]:
        assert any(message in x for x in result), result
    print("5 injected failures detected")
    browser.close()
