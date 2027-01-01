"""Rebuild; independently verify model & shipped HTML using installed Chromium, offline.
Optional --mutations injects broken copies in a temp dir; never changes the delivery.
"""
import argparse
import base64
import hashlib
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[3] / "examples" / "column-space-3d-view.html"

def require(test, reason):
    if not test:
        raise AssertionError(reason)

def oracle(v,xyz):
    x,y,z=xyz
    if v=="top": return 146+52*x,177-52*y
    if v in ("side","section"): return 146+44*x,163-44*z
    if v=="oblique": return 169+35*(4*x+3*y)/5,145-35*(-1.2*x+1.6*y+5*z)/math.sqrt(29)
    return 225+21*(y-x)/math.sqrt(2),118-21*(-x-y+2*z)/math.sqrt(6)

def near(a,b):
    return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<0.0011

def check_geometry(page,v,s):
    g=page.locator('#geometry')
    for role,xyz in [('q',(2,1,1)),('b',(2,1,s))]:
        c=g.locator('[data-role='+role+']')
        point=tuple(float(c.get_attribute(k)) for k in ('cx','cy'))
        require(near(point,oracle(v,xyz)), 'projected marker does not match world camera')
    plane,cut=g.locator('polygon.plane'),g.locator('[data-role=section-line]')
    require(plane.count()==int(v!='section') and cut.count()==int(v=='section'),
            'uncut shadow and true slice must be distinct')
    if v=='section':
        end=tuple(float(cut.get_attribute(k)) for k in ('x1','y1','x2','y2'))
        require(near(end,oracle(v,(-.58,1,-1.58))+oracle(v,(3.62,1,2.62))), 'section endpoints are not analytic intersections')
        ticks=g.locator('.tick').evaluate_all("(ts)=>ts.map(t=>[t.textContent,+t.getAttribute('x'),+t.getAttribute('y')])")
        assert [t for t in ticks if t[0]=='2']==[['2',230,181],['2',123,80]]
    else:
        actual=[tuple(map(float,p.split(','))) for p in plane.get_attribute('points').split()]
        corners=[(-.8,-.7),(3.4,-.7),(3.4,2.6),(-.8,2.6)]
        require(len(actual)==4 and all(near(p,oracle(v,(x,y,x-y))) for p,(x,y) in zip(actual,corners)), 'plane silhouette is not its projected world patch')
        if v=='side':
            # Is the marker actually inside the projected area? Edge cross products for a convex polygon.
            b=oracle(v,(2,1,s))
            turns=[(x2-x1)*(b[1]-y1)-(y2-y1)*(b[0]-x1) for (x1,y1),(x2,y2) in zip(actual,actual[1:]+actual[:1])]
            require(all(i>0 for i in turns) or all(i<0 for i in turns),'side overlap counterexample missing')

def snap(p):
    return p.evaluate("""()=>['mem','inputval','rule','predmsg'].map(id=>document.getElementById(id).textContent)
        .concat(height.value,param.value,document.querySelector('[data-p][aria-pressed=true]').dataset.p,
        document.querySelector('#inGeo').innerHTML)""")

def no_leak(p):
    require(p.locator('#quiz input').evaluate_all('es=>es.every(e=>!e.value)') and
            p.locator('#ansEye').input_value()=='' and not p.locator('#quizmsg').inner_text() and
            not p.locator('#static').is_visible() and not p.locator('#bench').is_visible() and
            not re.search(r'[−-]\s*3',p.locator('body').inner_text()), 'transfer contains an unearned answer')

def require_slide(p,html,sheet):
    # 1.55's URL glob "**#inputs" cannot cross path separators. A predicate
    # checks the whole local file URL, not a glob or a matching suffix alone.
    expected=html.resolve().as_uri()+'#'+sheet
    try:
        p.wait_for_url(lambda url:url==expected,timeout=5000)
        p.locator(f'html[data-slide="{sheet}"] #{sheet}').wait_for(state='visible',timeout=5000)
    except Exception as e:
        state=p.evaluate("({slide:document.documentElement.dataset.slide,step:document.documentElement.dataset.step,events:window.__gestures||[]})")
        raise AssertionError(f'expected {expected}, got {p.url}; {state}') from e

def run_browser(browser,html,width,screens):
    ctx=browser.new_context(viewport={'width':width,'height':870},offline=True,has_touch=width<741,is_mobile=width<741,reduced_motion='reduce')
    try:
        p=ctx.new_page();err=[]; calls=[]
        p.on('pageerror',lambda e:err.append(str(e)))
        p.on('console',lambda m:err.append(m.text) if m.type=='error' else None)
        p.on('request',lambda r:calls.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri()); el=p.locator
        p.evaluate("""()=>{window.__gestures=[];for(const type of ['pointerdown','pointerup','pointercancel','click'])document.addEventListener(type,e=>{window.__gestures.push({type,id:e.pointerId,primary:e.isPrimary,kind:e.pointerType,tag:e.target.tagName,x:e.clientX,y:e.clientY,scroll:scrollY,slide:document.documentElement.dataset.slide});if(window.__gestures.length>16)window.__gestures.shift()},{capture:true})}""")
        click=lambda node:node.tap() if width<741 else node.click()
        def shot(name,sel=None):
            if screens: (el(sel) if sel else p).screenshot(path=screens/(f'{width}-{name}.png'))
        def view_size():
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),width
            assert el('#world').evaluate("""s=>{const box=s.viewBox.baseVal;return [...s.querySelectorAll('text')].every(t=>{
              const b=t.getBBox();return b.x>=box.x&&b.y>=box.y&&b.x+b.width<=box.x+box.width&&b.y+b.height<=box.y+box.height})}""")
        def nav(key):
            el('.mast').evaluate('e=>{document.activeElement.blur();e.setAttribute("tabindex","-1");e.focus()}')
            p.keyboard.press(key)
        check_geometry(p,'top',2);view_size();shot('top')
        assert el('#height-tools').is_hidden()
        require(el('#camera-tools').is_hidden() and el('#paper').is_hidden() and el('#preds button:visible').count()==2,'first slide must ask for one prediction, not expose a control panel')
        assert el('[data-v=section]').is_disabled() and not el('#quiz').is_visible()
        choice='no' if width==390 else 'yes'
        el(f'[data-p={choice}]').focus();p.keyboard.press('Enter')
        assert el('[data-v=section]').evaluate('e=>e===document.activeElement');p.keyboard.press('Space')
        check_geometry(p,'section',2)
        assert el('#height').is_disabled() and not el('#inputs').is_visible()
        # Attack the observation, not the world: keep the marker in precisely the
        # correct screen position but transplant a different trial's provenance.
        el('#geometry [data-role=b]').evaluate("e=>e.dataset.frame='section:0'")
        nav("ArrowRight")
        require('未核实' in el('#camnote').inner_text() and '不沿用' in el('#point-reading').inner_text(),'stale frame presented as current')
        el('#qRead').fill('1');el('#bRead').fill('2');el('#bRead').press('Enter')
        require(el('#height').is_disabled() and '不能确认' in el('#readMsg').inner_text(),'stale frame accepted')
        # Missing marker is equally unknowable. No camera change earns a correct answer.
        click(el('[data-v=section]'));el('#geometry [data-role=q]').evaluate('e=>e.remove()')
        el('#bRead').press('Enter');assert '未核实' in el('#camnote').inner_text() and el('#height').is_disabled()
        click(el('[data-v=section]'));el('#qRead').fill('');el('#bRead').fill('')
        assert '初始组' in el('#point-reading').inner_text() and '上方' in el('#point-reading').inner_text()
        assert el('#point-note').is_visible()

        el('#qRead').focus();p.keyboard.type('2');p.keyboard.press('Tab');p.keyboard.type('1');p.keyboard.press('Enter')
        assert el('#height').is_disabled() and '竖线' in el('#readMsg').inner_text()
        el('#qRead').fill('1');el('#bRead').fill('2');p.keyboard.press('Enter')
        assert el('#height').is_enabled() and el('#height').evaluate('e=>e===document.activeElement')
        for s in [0,1,2]:
            el('#height').select_option(str(s))
            sign=['−1','0','+1'][s]; info=el('#mem').inner_text()
            assert f'0 = {sign}' in info and ('2 / 2' if s==1 else '2 / 3') in info
            assert ('最短距离 0。' if s==1 else '最短距离 1/√3。') in info
            assert el('#param').is_disabled()==(s!=1)
            assert el('#inGeo .solution').count()==int(s==1) and el('#inGeo .empty').count()==int(s!=1)
            if s==1:
                click(el('.mast'));require(el('#rule').is_hidden(),'formula appeared before first teaching step');nav('ArrowRight')
                require(el('#inputs').is_visible() and el('#world').is_hidden() and el('#paper').is_hidden(),'slide competes with another task')
                for t in [-1,0,1]:
                    el('#param').select_option(str(t));u=(2-t,1-2*t,t)
                    assert str(u).replace('-','−') in el('#inputval').inner_text() and '(2, 1, 1)' in el('#inputval').inner_text()
                    inp=el('#inGeo [data-role=input]')
                    assert near(tuple(float(inp.get_attribute(k)) for k in ('cx','cy')),oracle('source',u))
                    check_geometry(p,'section',s)
                shot('input','.input-part')
                nav('PageUp');require(el('#rule').is_hidden(),'reverse step failed');nav('ArrowLeft');require(el('#inputs').is_hidden(),'input slide did not close')
            state=snap(p)
            for v in ('top','oblique','side','section'):
                click(el('[data-v='+v+']'))
                require(snap(p)==state,'camera changed world, answer, compatibility, or input')
                check_geometry(p,v,s);view_size()
                # An unchanged top silhouette may still belong to a new trial.
                note=el('#point-reading').text_content()
                assert ('对照甲','对照乙','初始组')[s] in note and '圆环 b、实点 q' in note and '不沿用' not in note
                if v=='section':assert ('下方','重合','上方')[s] in note
                if v=='side' and s!=1:assert '深度为 '+str(2-s) in note
                if s==2 and v!='top':shot(v,'.instrument')
                if width==320 and s==0 and v=='section':shot('negative','.instrument')
        # Surface click advances; keyboard advances/reverses independently of form focus.
        click(el('.mast'))
        require_slide(p,html,'inputs')
        assert el('#rule').is_hidden()
        nav('Space');assert el('#rule').is_visible()
        assert el('#rule').evaluate("e=>getComputedStyle(e).animationName==='none'")
        nav('PageDown');assert el('.input-fragment[data-step="2"]').is_visible()
        nav('PageDown');require_slide(p,html,'paper')
        assert el('#quiz').is_hidden();nav('ArrowRight');no_leak(p)
        for key,val in [('ansS','−3'),('ansU','−1, 2, 0'),('ansV','−1, 2, 0')]:el('#'+key).fill(val)
        el('#ansU').press('ArrowLeft')
        require(el('#ansU').evaluate('e=>document.activeElement===e') and p.url.endswith('#paper'),'editing an answer advanced the presentation')
        el('#ansEye').select_option('no');click(el('#quiz button'));assert '相同' in el('#quizmsg').inner_text()
        el('#ansV').fill('−3, −2, 2');click(el('#quiz button'));assert '核对通过' in el('#quizmsg').inner_text()
        el('#ansEye').select_option('yes');assert not el('#quizmsg').inner_text()
        click(el('#quiz button'));assert '核对通过' not in el('#quizmsg').inner_text()
        el('#ansS').fill('0');click(el('#quiz button'));assert '可达高度' in el('#quizmsg').inner_text()
        p.go_back()
        require(el('#inputs').is_visible() and el('#quiz').is_hidden() and not el('#bench').is_hidden(),'browser Back left an empty presentation')
        assert el('#ansU').input_value()=='−1, 2, 0'
        p.go_forward()
        require(el('#paper').is_visible() and el('#quiz').is_hidden() and not el('#quizmsg').inner_text(),'forward navigation exposed feedback while the task is closed')
        p.reload()
        require(el('#world').is_visible() and el('#paper').is_hidden() and el('#preds button:enabled').count()==2 and not el('#quizmsg').inner_text(),'reload via transfer hash bypassed the prediction')
        if screens and width==1366:
            p.emulate_media(media='print');assert el('#static article').is_visible()
        assert not err and not calls,(err,calls)
    finally:
        ctx.close()

def show_path_check(browser,html,screens):
    ctx=browser.new_context(viewport={'width':1366,'height':768},reduced_motion='reduce',offline=True)
    try:
        p=ctx.new_page();p.goto(html.resolve().as_uri());el=p.locator
        p.mouse.click(20,100);assert '未作预测' in el('#predmsg').inner_text() and el('#height').is_disabled()
        p.mouse.click(20,100);assert el('#heightCheck').is_visible()
        p.mouse.click(20,100);assert '未提交读数' in el('#predmsg').inner_text() and el('#height').is_enabled()
        assert not el('#qRead').input_value() and not el('#bRead').input_value()
        p.mouse.click(20,100);assert el('#height').input_value()=='1' and '只把目标高度' in el('#slidecue').inner_text()
        p.mouse.click(20,100);require_slide(p,html,'inputs');assert el('#rule').is_hidden()
        p.mouse.move(20,100);p.mouse.down();p.mouse.move(90,160,steps=10);p.mouse.up()
        assert el('#rule').is_hidden(),'drag moved presentation'
        p.mouse.click(20,100);assert el('#rule').is_visible()
        p.mouse.click(20,100);assert el('.input-fragment[data-step="2"]').is_visible()
        p.mouse.click(20,100);require_slide(p,html,'paper');assert el('#quiz').is_hidden()
        if screens:p.screenshot(path=screens/'1366-transfer.png')
        p.mouse.click(20,100);no_leak(p)
    finally:ctx.close()

def gesture_check(browser,html):
    # Regression for two failures in the old implementation:
    # a trusted click whose compatibility ID differs from the pointer sequence,
    # and a drag out and back (same release coordinates, but not a tap).
    ctx=browser.new_context(viewport={'width':1366,'height':768},offline=True,reduced_motion='reduce')
    try:
        p=ctx.new_page();p.goto(html.resolve().as_uri());el=p.locator
        p.mouse.move(20,100);p.mouse.down();p.mouse.move(80,160,steps=10);p.mouse.move(20,100,steps=10);p.mouse.up()
        require(el('#camera-tools').is_hidden(),'round-trip drag became slide advancement')
        # The click remains UA-generated and trusted. Adapt only compatibility
        # metadata to exercise browser differences without retrying the click.
        p.evaluate("window.addEventListener('click',e=>{Object.defineProperty(e,'pointerId',{value:-1});window.__trustedClick=e.isTrusted},{capture:true,once:true})")
        p.mouse.click(20,100)
        require(p.evaluate("window.__trustedClick===true") and el('#camera-tools').is_visible(),'trusted compatibility click lost after pointerup')
        # A script-generated click while a real pointer is held must not advance.
        p.mouse.move(20,100);p.mouse.down()
        p.evaluate("document.body.click()")
        require(el('#heightCheck').is_hidden(),'unreleased pointer accepted a synthetic click')
        p.mouse.up();require(el('#heightCheck').is_visible(),'completed primary pointer tap did not reveal section')
    finally:ctx.close()
    # Real CDP touch pan/cancel, followed by a tap on a presentation surface.
    ctx=browser.new_context(viewport={'width':390,'height':600},offline=True,is_mobile=True,has_touch=True,reduced_motion='reduce')
    try:
        p=ctx.new_page();p.goto(html.resolve().as_uri());el=p.locator
        session=ctx.new_cdp_session(p)
        touch=lambda kind,coords:session.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':coords})
        touch('touchStart',[{'x':12,'y':500}]);touch('touchMove',[{'x':12,'y':390}]);touch('touchMove',[{'x':12,'y':270}]);touch('touchEnd',[])
        require(el('#camera-tools').is_hidden(),'touch pan became slide advancement')
        el('.mast').tap();require(el('#camera-tools').is_visible(),'tap after pan failed')
    finally:ctx.close()

def motion_check(browser,html):
    ctx=browser.new_context(reduced_motion='no-preference',offline=True)
    try:
        p=ctx.new_page();p.goto(html.resolve().as_uri());p.locator('[data-p=no]').click()
        assert p.locator('#camera-tools').evaluate("e=>getComputedStyle(e).animationName==='explain-appear'")
        p.wait_for_timeout(360);assert p.locator('#camera-tools').evaluate("e=>getComputedStyle(e).opacity==='1'")
    finally:ctx.close()

def static_check(browser,html,tmp,screens):
    ctx=browser.new_context(java_script_enabled=False,offline=True,viewport={'width':390,'height':840})
    try:
        p=ctx.new_page();p.goto(html.resolve().as_uri())
        p.keyboard.press('Tab')
        assert p.locator('.static-jump:focus').count()==1, 'first no-JS tab must skip to static content'
        p.keyboard.press('Enter')
        p.wait_for_selector('#static-title:focus')
        assert p.url.endswith('#static-title')
        # Fragment navigation may already open the containing disclosure.
        if p.locator('#static').get_attribute('open') is None:p.keyboard.press('Enter')
        assert not p.locator('#bench').is_visible() and p.locator('.static-pair svg:visible').count()==3
        assert p.locator('.static-pair .plane').count()==2 and p.locator('.static-pair [data-role=section-line]').count()==1
        if screens:p.locator('#static article').screenshot(path=screens/'no-js.png')
        p.locator('#static summary').click();p.emulate_media(media='print')
        receipt=screens/'paper.pdf' if screens else tmp/'paper.pdf'
        p.pdf(path=receipt,prefer_css_page_size=True,print_background=False)
        txt=subprocess.check_output(['pdftotext',str(receipt),'-']).decode()
        assert all(k in txt for k in ['纸笔迁移','俯视','侧视整面','剖面','1/√3']) and len(txt.rstrip('\f\n').split('\f'))==1,txt
    finally:ctx.close()

def mutations(browser,html,tmp):
    original=html.read_text()
    variants=[
        ("false top projection", "return [x+k*dot(i,p),y-k*dot(j,p)];", "return [x+k*dot(i,p),y-k*dot(j,p)+(v==='top'?3*p[2]:0)];", 'projected marker'),
        ("uncut projected as slice","const p=a=>project(a,v);","if(v==='side')v='section';const p=a=>project(a,v);",'uncut shadow'),
        ("camera corrupts right-hand side", "v=k.dataset.v;show();","v=k.dataset.v;if(v==='oblique')s=1;show();",'camera changed world'),
        ("ignores trial stamp", "m.dataset.frame!==v+':'+s", "false", "stale frame presented as current"),
        ("answer prefill","if(writing)$('ansS').focus();","if(writing)$('ansS').value='−3';if(writing)$('ansS').focus();",'unearned answer'),
    ]
    for i,(label,good,bad,expect) in enumerate(variants):
        assert original.count(good)==1
        doc=original.replace(good,bad)
        script=re.search(r'<script>(.*?)</script>',doc,re.S)[1]
        digest=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        doc=re.sub(r"""script-src 'sha256-[^']+'""","script-src 'sha256-"+digest+"'",doc)
        copy=tmp/f'mutant-{i}.html';copy.write_text(doc)
        try:run_browser(browser,copy,1366,None)
        except AssertionError as e:
            if expect not in str(e): raise
            print(f'REJECTED {label}: {e}',flush=True)
        else:raise AssertionError(f'mutation escaped: {label}')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--html',type=Path,default=DEFAULT);ap.add_argument('--screens',type=Path);ap.add_argument('--mutations',action='store_true');args=ap.parse_args()
    if args.screens:args.screens.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);copy=tmp/'copy.html'
        subprocess.run([sys.executable,str(HERE/'build.py'),str(copy)],check=True)
        require(copy.read_bytes()==args.html.read_bytes(),'shipped witness is not a deterministic build')
        subprocess.run(['node',str(HERE/'check-world.js')],check=True)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN') or shutil.which('chromium'),args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
            print('Testing Chromium',browser.version,flush=True)
            for w in [1366,390,320]:run_browser(browser,args.html,w,args.screens)
            static_check(browser,args.html,tmp,args.screens);motion_check(browser,args.html);show_path_check(browser,args.html,args.screens);gesture_check(browser,args.html)
            if args.mutations:mutations(browser,args.html,tmp)
            browser.close()
    print('PASS: deterministic, offline, model + projected surfaces/markers, keyboard, touch emulation, transfer, no-JS, A4 print.')

if __name__=='__main__':main()
