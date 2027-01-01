"""Run directly. CHROMIUM_PATH and NOTEBOOK_SHOTS (optional evidence dir) supported."""
import copy
import csv
import io
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[1]/'scripts'))
from build_angle_notebook import build
from audit_angle_csv import audit, reference


def test_model_and_browser():
    from playwright.sync_api import sync_playwright, expect
    for d,expected in [(22,.920770),(23,1.006309),(60,6.819161)]:
        assert math.isclose(reference(d)[1],expected,abs_tol=.000001)
    assert abs(reference(1e-6)[1]) < 1e-10
    shots = os.environ.get('NOTEBOOK_SHOTS')
    if shots: Path(shots).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
        built = Path(td)/'notebook.html'
        built.write_text(build(),encoding='utf-8')
        assert built.read_bytes()==(HERE.parents[3]/'examples/pendulum-boundary-notebook.html').read_bytes(), 'published page differs from builder'
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),
                                  args=['--no-sandbox'])
        def inspect(page,w,tag):
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if shots: page.screenshot(path=str(Path(shots)/f'{w}-{tag}.png'), full_page=True)
        for w,h in [(1366,768),(390,844),(320,640)]:
            context=browser.new_context(viewport={'width':w,'height':h},reduced_motion='reduce',offline=True)
            page=context.new_page(); problems=[]
            page.on('console',lambda msg:problems.append(msg.text) if msg.type=='error' else None)
            page.on('pageerror',lambda exc:problems.append(str(exc)))
            page.on('request',lambda r:problems.append(r.url) if not r.url.startswith('file:') else None)
            page.goto(built.as_uri())
            assert page.locator('#step').is_disabled() and page.locator('#log').is_disabled()
            assert page.locator('#graph circle, #graph polyline, #graph path').count()==0
            assert '22°' not in page.locator('main').inner_text()
            assert not page.locator('.right').is_visible() and not page.locator('.run-controls').is_visible()
            assert page.locator('.tape').is_visible() and page.locator('#lock').is_visible()
            assert '小角公式预测' in page.locator('.intro').inner_text()
            assert '同一方向' in page.locator('figure.tape figcaption').inner_text()
            assert page.locator('figure.tape #stamp1').count()==page.locator('figure.tape #stamp2').count()==1
            inspect(page,w,'blank')
            def key(id):
                page.locator('#'+id).focus();page.keyboard.press('Enter')
            page.fill('#guessL','8'); page.fill('#guessH','34');key('lock')
            assert page.evaluate("document.activeElement.id")=='angle' and page.locator('.right').is_visible()
            def angle(a):
                page.locator('#angle').fill(str(a));page.locator('#angle').press('Tab')
            def measure(a):
                angle(a);key('step')
                assert page.inner_text('#stamp2')=='—' and page.locator('#log').is_disabled()
                key('play') # reduced motion lands on the exact event without waiting
                assert '再次过中线' in page.inner_text('#state')
                key('log')
            def claim(l,h):
                page.fill('#boundL',str(l));page.fill('#boundH',str(h));key('check')
                return page.inner_text('#claimResult')
            # A new setting cannot inherit a first timestamp (including before the second).
            angle(35);key('step');angle(10)
            assert all(page.inner_text('#'+i)=='—' for i in ('stamp1','stamp2','reading'))
            assert page.locator('#log').is_disabled() and '10°' in page.inner_text('#notice')
            # A complete, unlogged A run remains attributed to A while B is typed.
            key('step');key('play')
            last=page.inner_text('#last-shot')
            assert '10°' in last and page.inner_text('#reading') in last
            page.fill('#angle','11') # before blur, even a keyboard submit cannot log A as B
            assert page.inner_text('#last-shot')==last and page.inner_text('#theta')=='11°'
            assert page.locator('#log').is_disabled() and page.inner_text('#reading')=='—'
            page.fill('#angle','0')
            assert page.locator('#step').is_disabled() and page.locator('#auto').is_disabled()
            page.locator('summary:visible').focus();page.keyboard.press('Enter')
            assert page.inner_text('#last-shot')==last and page.inner_text('#nmanual')=='0'
            assert page.locator('#records tr').count()==0 and page.inner_text('#predictStatus').startswith('已封存：8°')
            page.keyboard.press('Enter')
            measure(10)
            assert '低于 1%' in page.inner_text('#notice') and '0.190356%' in page.inner_text('#notice')
            key('log')
            assert page.locator('#records tr').count()==1 and '重复' in page.inner_text('#notice')
            inspect(page,w,'one-side')
            measure(22);assert '没有从' in claim(10,22)
            angle(23);page.locator('summary:visible').click();key('auto')
            assert page.locator('#graph circle').count()==2 and '缺少' in claim(22,23)
            # In this exact example every trace point uses the same units; no silent clipping.
            measure(60);assert '在中间补测' in claim(22,60)
            assert '6.819161%' in page.inner_text('#inspection')
            assert '缺少' in claim(22,23)
            measure(23)
            assert '相邻的跨线点' in page.inner_text('#notice') and '重新核对' in page.inner_text('#claimResult')
            assert '(22°, 23°)' in claim(22,23)
            assert '严格递增' in page.locator('.boundary').inner_text()
            assert '不是精确临界角' in page.inner_text('#claimResult')
            assert page.locator('#graph polyline, #graph path').count()==0
            page.locator('summary:visible').click();page.locator('#zoom').check()
            assert '2 / 4' in page.inner_text('#scope')
            inspect(page,w,'bracket')
            page.locator('#row-1 button').click()
            assert '局部坐标外' in page.inner_text('#inspection')
            page.locator('#zoom').uncheck();assert '坐标外' not in page.inner_text('#inspection')
            page.locator('#row-4 button').click()
            assert '2.691093 s' in page.inner_text('#inspection')
            with page.expect_download() as dl:key('download')
            file=dl.value.path()
            if shots and w==1366: shutil.copyfile(file,Path(shots)/'browser-regression.csv')
            rows=list(csv.DictReader(io.StringIO(file.read_text(encoding='utf-8'))))
            assert audit(rows)['adjacent_grid_endpoints_deg']==[[22,23]]
            assert len(rows)==5 and [r['source'] for r in rows].count('auto')==1
            assert audit(rows[:4])['status']=='incomplete'  # privileged demo can't complete
            dup=copy.deepcopy(rows);dup[1].update({k:v for k,v in dup[0].items() if k!='record_id'})
            assert 'duplicate' in str(audit(dup)['errors'])
            bad=copy.deepcopy(rows);bad[3]['length_m']='1.01'
            assert 'control values changed' in str(audit(bad)['errors'])
            bad=copy.deepcopy(rows);bad[3]['denominator']='period_small_s'
            assert 'wrong denominator' in str(audit(bad)['errors'])
            bad=copy.deepcopy(rows);t=float(bad[3]['period_exact_s']);t0=float(bad[3]['period_small_s'])
            bad[3]['relative_error_exact_pct']=str(100*(t-t0)/t0)
            assert 'reference mismatch' in str(audit(bad)['errors'])
            bad=copy.deepcopy(rows);bad[1]['event2_left_s']=bad[1]['event1_left_s']
            assert 'reference mismatch' in str(audit(bad)['errors'])
            assert page.evaluate("P.side(1)==='等于' && P.side(1.00000001)==='超过'")
            if w==320:
                # Widely spaced samples used to clip labels at the SVG boundary.
                page.locator('#zoom').uncheck();page.reload()
                page.fill('#guessL','1');page.fill('#guessH','90');key('lock')
                measure(1);measure(90);page.locator('#zoom').check()
                assert '相隔 89°' in claim(1,90)
                assert page.locator('#graph text').evaluate_all('''els=>els.every(e=>{
                  const {x,y,width,height}=e.getBBox();
                  return x>=0 && y>=0 && x+width<=480 && y+height<=186
                })''')
                # Check the sign on either side of each crossing, not just its timestamp.
                signs=page.evaluate('''() => {
                  const t=P.period(90);
                  return [.25,.75,1.25].map(n=>
                    [Math.sign(poseAt((n-.005)*t)),Math.sign(poseAt((n+.005)*t))]);
                }''')
                assert signs==[[1,-1],[-1,1],[1,-1]]
                for d,t in enumerate(page.evaluate('Array.from({length:90},(_,i)=>P.period(i+1))'),1):
                    assert math.isclose(t,reference(d)[0],rel_tol=1e-12)
            assert not problems,problems
            context.close()
            print(f'{w}: keyboard + gates + provenance + 22/23 + CSV + negatives OK')
        ctx=browser.new_context(reduced_motion='no-preference');page=ctx.new_page();page.goto(built.as_uri())
        page.fill('#guessL','7');page.fill('#guessH','42');page.click('#lock');page.click('#play')
        expect(page.locator('#stamp1')).not_to_have_text('—')
        page.click('#play');expect(page.locator('#log')).to_be_enabled()
        assert page.inner_text('#stamp2')!='—'
        ctx.close()
        ctx=browser.new_context(java_script_enabled=False,offline=True,viewport={'width':320,'height':800})
        page=ctx.new_page();page.goto(built.as_uri())
        page.locator('#static-reading summary').focus();page.keyboard.press('Enter')
        table=page.locator('#static-reading table');assert table.is_visible()
        for row in table.locator('tbody tr').all():
            d,t1,t2,e=row.locator('th,td').all_text_contents()
            t,err=reference(int(d[:-1]))
            assert abs(float(t2)-float(t1)-t)<1.1e-6 and abs(float(e)-err)<6e-7
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        ctx.close();browser.close()
        print('normal motion: both direction-sensitive event stamps + reading OK')


if __name__=='__main__':
    test_model_and_browser()
