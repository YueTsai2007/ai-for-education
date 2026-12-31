"""Opt-in responsive-layout QA fixture, not a course template or teaching benchmark."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "assets/runtime/design.css").read_text()
BEGIN, END = "/* BEGIN CW-COMPOSE */", "/* END CW-COMPOSE */"


def composition_module(css):
    assert css.count(BEGIN) == css.count(END) == 1, "Missing or duplicate layout module markers"
    prefix, rest = css.split(BEGIN, 1)
    module, suffix = rest.split(END, 1)
    # Do not let new layout selectors escape the scope audit simply by living
    # outside the markers; independent modules such as inquiry/transfer may
    # append their own unrelated selectors.
    outside = re.sub(r"/\*.*?\*/", "", prefix + suffix, flags=re.S)
    assert not re.search(r"\.cw-compose(?![\w-])", outside), "Layout selectors outside module"
    return module


MODULE = composition_module(CSS)
SPEC = (ROOT / "references/composition-recipes.md").read_text()
GRAPH = """<figure class="cw-figure"><svg width="240" height="130" viewBox="0 0 240 130" role="img" aria-label="原点到二秒、二伏的电压直线"><path d="M24 8V102H218 M24 102L192 20" fill="none" stroke="currentColor" stroke-width="2"/><text x="6" y="14">V</text><text x="207" y="122">s</text></svg><figcaption>0 至 2 s，电压由 0 升至 2 V。</figcaption></figure>"""
NOTE = '<p class="cw-copy">同一段 2 秒里，电压增加了 2 伏。斜率是每秒的电压变化，不是最后的电压。</p>'
STEPS = '<ol class="cw-steps"><li>读出起点：0 V。</li><li>读出两秒后：2 V。</li><li>用电压差除以时间差：1 V/s。</li></ol>'
ALT = '<p class="cw-note">另一种读法：每秒上升 1 V。</p>'
TASK = '<p class="cw-prompt">从图上怎样读出电压的变化率？</p>'
LINK = '<a href="#fixture-end">到夹具末尾</a>'
# These fragments deliberately share one tiny data set. No non-functional sliders.
BODIES = [
    f'<div class="cw-stack">{TASK}{LINK}</div>{GRAPH}',
    f'<div class="cw-focus">{TASK}<details><summary>看图核对</summary>{GRAPH}</details></div>',
    GRAPH+NOTE, NOTE+GRAPH, GRAPH+STEPS,
    '<div class="cw-model">'+GRAPH+'</div><div class="cw-flow cw-annotations">'+ALT+NOTE+'</div>',
    GRAPH+'<div class="cw-explainer">'+NOTE+'</div>',
    '<div class="cw-board">'+TASK+STEPS+'</div>',
    '<div class="cw-stage">'+GRAPH+'<details><summary>比较另一个起点</summary><p>若起点改为 1 V，末值就是 3 V；斜率不变。</p></details></div>',
    GRAPH+'<div class="cw-stack">'+ALT+'<p>同一时刻，平移后的值比图中大 1 V。</p></div>',
    GRAPH+'<output class="cw-readout">同一时刻 t = 2 s，u = 2 V。</output>',
    GRAPH+'<div class="cw-stack">'+NOTE+'<details><summary>查看模型条件</summary>在所画时间内，上升率恒定。</details></div>',
    '<div class="cw-prose">'+NOTE+ALT+'</div>',
    NOTE+STEPS,
    '<div class="cw-response"><label>变化率（V/s） <input inputmode="decimal" autocomplete="off"></label><details><summary>自查依据</summary>'+STEPS+'</details></div>',
    '<div class="cw-flow cw-map"><p>读出两点 → 得到电压差。</p><p>电压差 ÷ 对应时间差 → 得到平均变化率。</p></div>',
]


def fixture():
    parts = []
    for n, body in enumerate(BODIES, 1):
        k = f"L{n:02d}"
        parts.append(f'<section class="cw-compose" data-layout="{k}"><h2>{k} · 排版夹具</h2><div class="cw-flow">{body}</div></section>')
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>构图排查夹具</title><style>body{margin:8px;font:18px/1.6 system-ui}*{box-sizing:border-box}section{padding:8px}'+CSS+'</style><main>'+''.join(parts)+'</main><p id="fixture-end">末尾</p></html>'


class Parse(HTMLParser):
    def __init__(self):
        super().__init__()
        self.layouts, self.ids = [], []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-layout" in attrs:
            self.layouts.append(attrs["data-layout"])
        if "id" in attrs:
            self.ids.append(attrs["id"])


def selectors(head):
    # Split selector lists only at top level, not inside :is(), an attribute
    # value or a quoted string. In particular a bare "body" after a comma
    # must never pass merely because the first selector is scoped.
    nesting, quote, escaped, start, result = [], None, False, 0, []
    for i, ch in enumerate(head):
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in "([":
            nesting.append(ch)
        elif ch in ")]":
            assert nesting and (nesting.pop(), ch) in (("(", ")"), ("[", "]")), head
        elif ch == "," and not nesting:
            result.append(head[start:i].strip())
            start = i + 1
    assert not nesting and not quote, head
    return result + [head[start:].strip()]


def scoped(head):
    return all(re.match(r"^\.cw-compose(?=$|[\s.#[>:])", s) for s in selectors(head))


def check_contract():
    ids = [f"L{n:02d}" for n in range(1, 17)]
    parsed = Parse()
    parsed.feed(fixture())
    assert parsed.layouts == ids and len(parsed.ids) == len(set(parsed.ids))
    assert set(re.findall(r'data-layout="(L\d{2})"', MODULE)) == set(ids)
    assert set(re.findall(r'\| (L\d{2}) ', SPEC)) == set(ids)
    # Check rule heads, skipping at-rules / comments. A root-level stray selector
    # would otherwise change a v2.4 page even when no .cw-compose is present.
    part = re.sub(r'/\*.*?\*/', '', MODULE, flags=re.S)
    heads = re.findall(r'(?:^|[{}])\s*([^{}]+?)\s*\{', part)
    for head in heads:
        if head.startswith('@'): continue
        assert scoped(head), head
    assert scoped(".cw-compose[data-x='a,b'] :is(svg, img), .cw-compose .cw-flow")
    assert not scoped(".cw-compose .cw-flow, body")
    assert not scoped(".cw-compose-copy")
    assert not re.search(r'(?<![-\w])order\s*:|row-reverse|column-reverse|grid-auto-flow\s*:\s*dense', part)
    assert '@container cw-layout' in part and '@media print' in part
    print("PASS: 16 documented layouts, scoped opt-in stylesheet, source-order contract, standalone fixture.")


def check_browser(path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        installed = Path(p.chromium.executable_path)
        system = shutil.which("chromium") or shutil.which("google-chrome")
        browser = p.chromium.launch(executable_path=str(installed) if installed.is_file() else system)
        try:
            for w,h in [(320,640),(390,844),(844,390),(1366,768)]:
                page=browser.new_page(viewport=dict(width=w, height=h), offline=True, reduced_motion="reduce")
                try:
                    page.goto(path.resolve().as_uri())
                    problems=page.evaluate("""()=>{const bad=[];for(const [i,e] of [...document.querySelectorAll('.cw-compose')].entries()){
                      const f=e.querySelector('.cw-flow'), children=[...f.children].map(n=>n.getBoundingClientRect()), key=e.dataset.layout;
                      if(e.scrollWidth>e.clientWidth+1||f.scrollWidth>f.clientWidth+1)bad.push(key+': overflow');
                      if(innerWidth<=390&&children.some((r,j)=>j&&r.top<children[j-1].bottom-1))bad.push(key+': reading order');
                      if(innerWidth>=844&&['L01','L04','L05','L10','L11','L12','L14'].includes(key)&&children[1].left<children[0].right-1)bad.push(key+': not two columns');}
                      return bad}""")
                    assert not problems,(w,problems)
                    page.locator('[data-layout="L15"] input').focus()
                    page.keyboard.press('Tab')
                    assert page.evaluate("document.activeElement.matches('[data-layout=L15] summary')")
                    # Narrow embedded component in a wide host should collapse too.
                    if w==1366:
                        page.locator('[data-layout=L04]').evaluate("el=>el.style.width='340px'")
                        assert page.locator('[data-layout=L04] .cw-flow').evaluate("el=>el.children[1].getBoundingClientRect().top>=el.children[0].getBoundingClientRect().bottom")
                    page.emulate_media(media="print")
                    assert page.locator('.cw-compose .cw-flow').first.evaluate("el=>getComputedStyle(el).display==='block'")
                    print(f"PASS: offline Chromium {w}×{h}, DOM/geometry, keyboard, print.")
                finally:
                    page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser',action='store_true')
    parser.add_argument('--fixture',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path=args.fixture or Path(tmp)/'layout-fixture.html'
        path.write_text(fixture(),encoding='utf-8')
        check_contract()
        if args.browser: check_browser(path)
