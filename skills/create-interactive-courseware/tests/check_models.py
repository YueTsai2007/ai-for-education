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
    page.close()
    print("10 numerical checks passed")
    bad = Path(tmp) / "broken.html"
    bad.write_text(
        path.read_text(encoding="utf-8").replace(
            "<article>",
            '<article><a id="menu" href="#missing">link</a><p style="width:5px;white-space:nowrap">overflow</p><merror>?</merror>',
            1,
        ),
        encoding="utf-8",
    )
    result = audit(browser, bad, 390, 844)
    for message in ["duplicate ID", "broken #missing", "width P", "math error"]:
        assert any(message in x for x in result), result
    print("4 injected failures detected")
    browser.close()
