"""Real offline-browser acceptance for the optional annotation helper. No fixed course template."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
def build():
    html=(ROOT/"tests/fixtures/annotation-graph.html").read_text(encoding="utf8")
    code=(ROOT/"assets/runtime/figure-label-layout.js").read_text(encoding="utf8")
    assert "</script" not in code.lower()
    return html.replace("<!--ANNOTATION-RUNTIME-->", "<script>\n"+code+"\n</script>")

def check(page):
    page.wait_for_function("window.annotationState && window.annotationState()")
    page.evaluate("window.annotationReady()")
    page.wait_for_function("!window.annotationState().naive")
    result=page.evaluate("""async()=>{
      const {input,out}=window.annotationState();
      const actual=[];
      for(const p of out.placements){
        if(p.status==="unresolved")continue;
        const e=document.querySelector('#ink [data-id="'+p.id+'"]:not(.measure)');
        if(!e)return {failure:"missing "+p.id};
        const a=await CourseLabels.measureBox(e);
        if(Math.abs(a.x-p.box.x)>1.5 || Math.abs(a.y-p.box.y)>1.5 ||
           Math.abs(a.width-p.box.width)>1.5 || Math.abs(a.height-p.box.height)>1.5)
          return {failure:"mismatch "+p.id,actual:a,expected:p.box};
        if(input.segments.some(s=>CourseLabels.lineHitsBox(s.a,s.b,a,Math.max(0,s.strokeWidth/2))))
          return {failure:"rendered annotation on protected line",id:p.id};
        if(actual.some(b=>Math.min(a.x+a.width,b.x+b.width)-Math.max(a.x,b.x)>.5&&
           Math.min(a.y+a.height,b.y+b.height)-Math.max(a.y,b.y)>.5))
          return {failure:"rendered label overlap",id:p.id};
        actual.push(a);
      }
      const g=document.querySelector("#graph"), local={x:123.5,y:84.25};
      const screen=CourseLabels.mapSvgPoint(g,local);
      const round=CourseLabels.mapSvgPoint(g,screen,true);
      if(Math.abs(local.x-round.x)>1e-6||Math.abs(local.y-round.y)>1e-6)
        return {failure:"transformed coordinate mismatch"};
      // Compare against the browser's actual circle bounds, not just inverse math.
      const s=document.querySelector("#S"),r=s.getBoundingClientRect();
      const center=CourseLabels.mapSvgPoint(s,{x:72,y:130});
      if(Math.abs(center.x-r.x-r.width/2)>.5||Math.abs(center.y-r.y-r.height/2)>.5)
        return {failure:"geometry and CSS pixels differ"};
      const leg=document.querySelector("#legend");
      for(const row of out.legend){
        if(!Array.from(leg.children).some(li=>li.value===row.number&&li.textContent===row.text))
          return {failure:"number missing full text"};
      }
      return {complete:out.complete,legend:out.legend.length,unresolved:out.unresolved,rows:out.placements,
        overflow:document.documentElement.scrollWidth>document.documentElement.clientWidth+1};
    }""")
    assert not result.get("failure"),result
    assert result["complete"] and not result["overflow"],result
    return result

def run(executable=None, screenshots=None):
    from playwright.sync_api import sync_playwright
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        file=Path(tmp)/"annotation-graph.html";file.write_text(build(),encoding="utf8")
        browser=pw.chromium.launch(executable_path=executable)
        n=0
        for name,size,zoom in [("desktop",(1280,800),1),("mobile",(390,844),1),("small",(320,720),1),("css-zoom200",(1280,900),2)]:
            page=browser.new_page(offline=True,viewport={"width":size[0],"height":size[1]},device_scale_factor=1)
            errors=[];requests=[]
            page.on("pageerror", lambda err:errors.append(str(err)))
            page.on("request", lambda req:requests.append(req.url))
            page.goto(file.as_uri())
            page.wait_for_function("window.annotationState&&window.annotationState()!==null")
            if zoom!=1:
                page.evaluate("(z)=>document.documentElement.style.zoom=z",zoom)
                page.wait_for_timeout(150)
            topo=page.locator("#graph").evaluate("e=>e.outerHTML")
            a=check(page);n+=1
            if name in ("mobile","small"):
                assert a["legend"]>=1,(name,a)
            if screenshots:
                screenshots.mkdir(exist_ok=True,parents=True)
                if name in ("desktop","mobile"):
                    page.evaluate("window.showNaive()")
                    page.screenshot(path=str(screenshots/f"annotation-{name}-fixed-offset-ablation.png"),full_page=True)
                    a=check(page)
                page.screenshot(path=str(screenshots/f"annotation-{name}-layout.png"),full_page=True)
            page.locator("#advance").click()
            page.wait_for_function("window.annotationState().step===1")
            assert "暂定距离由 5 更新为 3" in page.locator("#reading").inner_text()
            check(page);n+=1
            page.locator("#advance").click()
            page.wait_for_function("window.annotationState().step===2")
            check(page);n+=1
            assert "最短距离为 3" in page.locator("#reading").inner_text()
            assert page.locator("#graph").evaluate("e=>e.outerHTML")==topo
            page.emulate_media(media="print");check(page);n+=1
            assert page.locator("#advance").is_hidden()
            assert not errors,errors
            assert all(url.startswith("file:") for url in requests),requests
            page.close()
        browser.close()
    print(f"Annotation browser: {n} checked figure states, actual transformed geometry + measured text, unchanged graph, numbered legends, offline and print, OK (CSS zoom, not OS/native browser zoom)")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chromium",help="Installed Chromium, otherwise Playwright default")
    cli.add_argument("--screenshots",type=Path,help="Optional output directory for actual layout/ablation screenshots")
    args=cli.parse_args();run(args.chromium,args.screenshots)
