"""Render the real SVG and measure screen-space vectors, not just stored coordinates."""
import argparse
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from plot_fixture import build

def run(chromium=None,evidence=None):
    if evidence: evidence.mkdir(parents=True,exist_ok=True)
    measured=[]
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        path=Path(tmp)/'scientific-figures.html';path.write_text(build(),encoding='utf-8')
        browser=pw.chromium.launch(executable_path=chromium)
        for device,w,h in [('desktop',1200,800),('phone',360,780),('compact',320,700)]:
            page=browser.new_page(viewport={'width':w,'height':h},offline=True,has_touch=True,reduced_motion='reduce')
            faults=[]; network=[]
            page.on('pageerror',lambda e:faults.append(str(e)))
            page.on('request',lambda req:network.append(req.url) if req.url.startswith(('http:','https:')) else None)
            page.goto(path.as_uri())
            check_layout="""() => ({overflow: document.documentElement.scrollWidth > innerWidth + 1,
                outside: [...document.querySelectorAll('svg')].filter(el=>el.getBoundingClientRect().width>0)
                    .flatMap(el=>[...el.querySelectorAll('text')].filter(t=>{const p=el.getBoundingClientRect(), r=t.getBoundingClientRect();
                        return r.x<p.x-1||r.right>p.right+1||r.y<p.y-1||r.bottom>p.bottom+1;}).map(t=>t.textContent))})"""
            def snap(state):
                page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                layout=page.evaluate(check_layout);assert not layout['overflow'] and not layout['outside'],(device,state,layout)
                if evidence:page.screenshot(path=str(evidence/f'plot-{device}-{state}.png'),full_page=True,animations='disabled')
            def angle():
                return page.locator('#geo').evaluate("""s=>{const vec=[...s.querySelectorAll('[data-vector]')].map(l=>{
                  const point=(x,y)=>new DOMPoint(Number(l.getAttribute(x)),Number(l.getAttribute(y))).matrixTransform(l.getScreenCTM());
                  const a=point('x1','y1'),b=point('x2','y2');return [b.x-a.x,b.y-a.y];});
                  const [[a,b],[c,d]]=vec;return Math.atan2(Math.abs(a*d-b*c),a*c+b*d)*180/Math.PI;}""")
            snap('identity');wide=page.locator('#geo-frame').bounding_box()['width'];before=angle()
            page.locator('#window').focus();page.keyboard.press('Enter');snap('narrow');narrow=page.locator('#geo-frame').bounding_box()['width'];after=angle()
            assert narrow<wide-20 and math.isclose(before,90,abs_tol=0.01) and math.isclose(after,90,abs_tol=0.01),(wide,narrow,before,after)
            page.locator('#matrix').tap();snap('transform');transformed=angle()
            assert math.isclose(transformed,math.degrees(math.acos(.6)),abs_tol=.01) and page.locator('#geo-read').inner_text()=='53.13°'
            page.locator('#show-gap').click();snap('samples')
            assert page.locator('#data [data-kind="samples"] circle').count()==4 and page.locator('#data [data-kind="samples"] path').count()==0
            assert page.locator('#data [data-kind="model"]').count()==0
            page.locator('#model').click();snap('model')
            assert page.locator('#data [data-kind="model"] path').count()==1
            assert '0.0016 V' in page.locator('#gap-proof').inner_text() and page.get_by_text('未测',exact=True).is_visible()
            assert '不是补测值' in page.locator('#model-caption').inner_text()
            assert not network and not faults,(network,faults)
            measured.append(dict(device=device,viewport=[w,h],widthBefore=wide,widthAfter=narrow,angleBefore=before,angleAfterResize=after,angleAfterMatrix=transformed,sampleCount=4,pointAt2Seconds=False))
            page.close()
        page=browser.new_page(offline=True,java_script_enabled=False);page.goto(path.as_uri());assert '53.13°' in page.locator('noscript').inner_text()
        page.close();browser.close()
    if evidence:(evidence/'plot-measurements.json').write_text(json.dumps(measured,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Scientific plot browser: 3 viewports × 5 states; screen geometry, real controls, no clipping, offline and no-JS verified.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--chromium',help='Installed Chromium; default: Playwright-managed Chromium')
    p.add_argument('--evidence',type=Path,help='Optional directory for actual PNGs and screen-space measurements')
    args=p.parse_args();run(args.chromium,args.evidence)
