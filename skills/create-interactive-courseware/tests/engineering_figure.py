"""Build the optional self-contained divider teaching excerpt; Chromium checks are opt-in and offline."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/"tests/fixtures/engineering-divider.js"
def build():
    html=(MODEL.with_suffix(".html")).read_text(encoding="utf-8")
    metal=subprocess.run(["node","-e","process.stdout.write(require(process.argv[1]).metal())",str(MODEL)],check=True,text=True,capture_output=True).stdout
    scripts=[]
    for f in (ROOT/"assets/runtime/schematic-figure.js",MODEL):
        text=f.read_text(encoding="utf-8")
        assert "</script" not in text.lower()
        scripts.append("<script>"+text+"</script>")
    return html.replace("<!--DIVIDER-METAL-->",metal).replace("<!--DIVIDER-SCRIPTS-->","".join(scripts)+"<script>DividerLesson.attach(document)</script>")
def browser_checks(chromium,shots):
    from playwright.sync_api import sync_playwright
    with TemporaryDirectory() as tmp,sync_playwright() as pw:
        f=Path(tmp)/"divider.html";f.write_text(build(),encoding="utf-8"); browser=pw.chromium.launch(executable_path=chromium)
        try:
            for name,(width,height) in {"desktop":(1366,768),"phone":(390,844),"small":(320,720)}.items():
                page=browser.new_page(offline=True,viewport={"width":width,"height":height},has_touch=width<500)
                errors=[];page.on("pageerror",lambda e:errors.append(str(e)));page.goto(f.as_uri());p=page.locator
                # The actual drawn bodies, not just the pin records, must touch their declared leads.
                contacts=page.evaluate("""() => {
                    const lookup=Object.fromEntries(DividerLesson.model.anchors.map(n=>[n.id,n]));
                    return [["source-body","sp","sn"],["r1-body","r1u","r1d"],["r2-body","r2u","r2d"]]
                      .every(([id,top,bottom])=>{const b=document.getElementById(id).getBBox(), x=b.x+b.width/2;
                        return x===lookup[top].x && x===lookup[bottom].x && b.y===lookup[top].y && b.y+b.height===lookup[bottom].y});
                }""")
                assert contacts,"component drawn away from its named pin"
                topology=p("[data-wire]").evaluate_all("(els)=>els.map(e=>[e.dataset.wire,e.getAttribute('d')])")
                fixed=p("#i-arrow").get_attribute("d")
                def verify(v,i,state):
                    assert p("#voltage").inner_text()==v and p("#current").inner_text()==i
                    assert p("#i-arrow").get_attribute("d")==fixed
                    assert p("[data-wire]").evaluate_all("(els)=>els.map(e=>[e.dataset.wire,e.getAttribute('d')])")==topology
                    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth+1")
                    assert not errors, errors
                    # Adjacent label/number overlap; verify actual text bounds, not container widths.
                    assert page.evaluate("""() => [...document.querySelectorAll('.measure')].every(e=>{
                        const [a,b]=e.children; const r=document.createRange();r.selectNodeContents(a);
                        return [...r.getClientRects()].every(x=>x.right<=b.getBoundingClientRect().left+1);
                    })""")
                    if shots:
                        shots.mkdir(exist_ok=True,parents=True)
                        page.evaluate("document.fonts.ready");page.screenshot(path=str(shots/f"engineering-{name}-{state}.png"),full_page=True)
                verify("+3.0 V","+3.0 mA","initial")
                p("#probe-switch").focus();page.keyboard.press("Space");verify("−3.0 V","+3.0 mA","swap-probes")
                assert p("#probe-a").text_content()=="−" and p("#probe-b").text_content()=="+"
                p("#source-switch").click();verify("+3.0 V","−3.0 mA","both")
                if width<500:p("#probe-switch").tap()
                else:p("#probe-switch").click()
                verify("−3.0 V","−3.0 mA","reverse-source")
                page.emulate_media(media="print");assert not p("#source-switch").is_visible() and p("#voltage").is_visible()
                page.close()
            page=browser.new_page(java_script_enabled=False,offline=True);page.goto(f.as_uri())
            assert page.locator("[data-wire]").count()==11 and page.locator("#voltage").inner_text()=="+3.0 V"
            assert not page.locator(".actions").is_visible();page.close()
        finally: browser.close()
    print("Engineering SVG: three viewports × four signed states, keyboard/tap, print and no-JS passed")
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--output",type=Path);cli.add_argument("--browser",action="store_true");cli.add_argument("--chromium");cli.add_argument("--shots",type=Path)
    a=cli.parse_args()
    s=build()
    if a.output:
        a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_text(s,encoding="utf-8")
    if a.browser: browser_checks(a.chromium,a.shots)
    if not a.browser and not a.output: print(f"Standalone engineering figure built: {len(s.encode('utf-8'))} bytes")
