"""Physical oracle, reversible timeline, input isolation and layout, offline."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import math, shutil, sys

src = Path(sys.argv[1]).resolve()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    for w,h in [(1366,768),(1280,720),(390,844),(320,720),(844,390)]:
        q=b.new_page(viewport=dict(width=w,height=h),offline=True,has_touch=w<500,reduced_motion="reduce")
        errors=[]
        q.on("pageerror",lambda e:errors.append(str(e)))
        q.on("request",lambda r:errors.append(r.url) if r.url.startswith("http") else None)
        q.set_default_timeout(3000)
        q.goto(src.as_uri())
        def check(a,l):
            box = q.locator("#number").bounding_box()
            assert box and box["width"] > 0 and box["height"] > 0, (w, h, box)
            v=2*math.pi*a*.12/l
            assert abs(float(q.inner_text("#number"))-v)<.00051
            assert ("仅基模" in q.inner_text("#result")) == (v < 2.405)
            radii=q.evaluate("""()=>[core.r.baseVal.value,measure.x2.baseVal.value-570,
                document.querySelector('#solid path:last-of-type').getTotalLength()]""")
            for got,expected in zip(radii,[68*a/9,68*a/9,107*a/9]):
                assert abs(got-expected)<.01,(got,expected)
            assert q.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert q.evaluate("""()=>Array.from(document.querySelectorAll('#solid path')).every(el=>{
                const b=el.getBBox();return !/NaN|Infinity/.test(el.outerHTML)&&b.x>=0&&b.y>=0&&b.x+b.width<=640&&b.y+b.height<=328})""")
        check(4,1.55)
        def shape():
            return q.eval_on_selector_all("#solid path","els=>els.map(e=>e.getAttribute('d'))")
        home=shape()
        for control in ['#explode','#cut']:
            q.click(control)
            assert shape()!=home
            check(4,1.55)
            q.click(control)
            assert shape()==home
        for sel in ['#cut','#explode','#end','#reset']:
            (q.tap if w<500 else q.click)(sel)
            check(4,1.55)
        for a,l in [(4,1.55),(6,1.55),(4,1.55),(4,1.2)]:
            q.click('#next')
            check(a,l)
        q.click('#prev');check(4,1.55)
        q.locator('#radius').press('End');check(7,1.55)
        q.locator('#wave').press('Home');check(7,1.2)
        q.click('#reset');q.click('#title');assert q.input_value('#time')=='1'
        q.click('#title');check(6,1.55)
        q.click('#prev');check(4,1.55)
        if w==390:
            q.click('#reset')
            slider=q.locator('#radius')
            slider.scroll_into_view_if_needed()
            box=slider.bounding_box()
            session=q.context.new_cdp_session(q)
            def touch(kind,fraction):
                points=[] if fraction is None else [dict(x=box['x']+box['width']*fraction,y=box['y']+box['height']/2)]
                session.send('Input.dispatchTouchEvent',dict(type=kind,touchPoints=points))
            for finish in ['touchEnd','touchCancel']:
                touch('touchStart',.3)
                touch('touchMove',.85)
                touch(finish,None)
                assert q.input_value('#time')=='0'
                assert float(slider.input_value())>4
                q.click('#reset')
            q.tap('#title')
            assert q.input_value('#time')=='1'
        if w==1366:
            q.emulate_media(reduced_motion='no-preference')
            q.click('#play');q.wait_for_timeout(450);assert float(q.input_value('#time'))>1.0
            q.click('#play');pos=q.input_value('#time');q.wait_for_timeout(150)
            assert q.input_value('#time')==pos
            q.click('#reset')
        assert not errors,errors
        print(w,'PASS')
        q.close()
