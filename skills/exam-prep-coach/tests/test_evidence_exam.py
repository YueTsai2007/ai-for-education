"""Original 30-minute paper, browser state, print integrity and negative controls."""
from pathlib import Path
import copy,json,os,shutil,sys,tempfile
SKILL=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SKILL/'scripts'))
from build_evidence_exam import build
from exam_engine import validate_exam, grade_and_triage
DATA=json.loads((SKILL/'examples/four-chapter-evidence-exam.json').read_text())
def test_oracles():
    assert validate_exam(DATA)['summary']==dict(topic_count=4,item_count=8,total_points=40,auto_points=12,self_rubric_points=28)
    # Recompute instead of comparing the key to itself.
    from itertools import permutations
    def det(m):
        n=len(m);return sum((-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n))*__import__('math').prod(m[i][p[i]] for i in range(n)) for p in permutations(range(n)))
    seq=[2,4,3,1];assert sum(v>w for i,v in enumerate(seq) for w in seq[i+1:])==DATA['items'][1]['answer']
    M,b=[m for _,m in DATA['items'][5]['matrices']];assert det(M)==-24 and det([r[:2]+t for r,t in zip(M,b)])==-48
    A,B=[m for _,m in DATA['items'][4]['matrices']];Y=[[1,-1],[1,1]]; assert [[sum(x*y for x,y in zip(r,c)) for c in zip(*Y)] for r in A]==B
    for t in [-3,0,5]:
        x,y,z=(3-t,t,2-t);assert (x+y,2*x+2*y,y+z)==(3,6,2)
    H=DATA['items'][7]['matrices'][0][1]
    for v,lam in [((2,-1),5),((1,2),0)]:assert [sum(a*b for a,b in zip(row,v)) for row in H]==[a*lam for a in v]
    assert DATA['items'][0]['answer']==1   # V has one column; the result has four.
    assert DATA['items'][2]['answer_index']==1   # span(e1) differs from span(e2).
    assert DATA['items'][3]['answer_index']==1   # dot=0, angle has zero denominator.
    assert sum(u*v for u,v in zip((2,-1),(1,2)))==0 and 2**2+1**2==5
    # Validate all four changed-condition solutions without reusing their answer strings.
    assert (1*2+2*0,1*1+2*1)==(2,3)
    assert det([[1,1],[4,3]])==-1 and det([[2,1],[-1,3]])==7
    assert -1-0!=1 and 1-1==0 and all((1+t)-t==1 for t in (-3,0,5))
    assert (sum(x>0 for x in (-3,0)),sum(x<0 for x in (-3,0)),all(x<0 for x in (-3,0)))==(0,1,False)
    assert grade_and_triage(DATA,{'answers':{'q1':1.00000000001}})['auto_earned']==0
    s=grade_and_triage(DATA,{'answers':{'q1':1,'q2':4,'q3':1,'q4':1},'rubric_checked':{'q7':[2]}});assert (s['auto_earned'],s['self_earned'])==(12,2)
    for mutate in (lambda d:d['items'][0].update(block_product=[[['U','V']],[['W','Z']]]),lambda d:d.update(total_points=100),lambda d:d['items'][0].update(target_minutes=9),lambda d:d['items'][4]['rubric_steps'][0].update(points=6),lambda d:d['items'][4]['rubric_steps'][0].pop('route')):
        b=copy.deepcopy(DATA);mutate(b)
        try:build(b)
        except ValueError:pass
        else:raise AssertionError('broken blueprint accepted')
def test_browser():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        html=Path(td)/'paper.html';html.write_text(build(DATA));assert html.read_bytes()==(SKILL.parents[1]/'examples/evidence-exam-30.html').read_bytes()
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'))
        refs=Path(os.environ.get('EVIDENCE_DIR',td));refs.mkdir(exist_ok=True,parents=True)
        for w in [1120,320]:
            ctx=b.new_context(viewport={'width':w,'height':800},offline=True);p=ctx.new_page();fault=[];net=[]
            p.on('pageerror',lambda e:fault.append(str(e)));p.on('request',lambda r:net.append(r.url) if not r.url.startswith('file:') else None)
            p.goto(html.as_uri());p.evaluate('document.fonts.ready')
            def fits():assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            coords=p.locator('.block-matrix i').evaluate_all("es=>Object.fromEntries(es.map(e=>{const {x,y,width,height}=e.getBoundingClientRect();return [e.textContent,[x+width/2,y+height/2]]}))")
            u,v,w1,z=(coords[k] for k in 'UVWZ')
            assert abs(u[1]-v[1])<1 and u[0]<v[0] and abs(w1[0]-z[0])<1 and w1[1]<z[1], 'matrix row/column geometry was lost'
            fits(); assert p.locator('#start').is_visible() and p.locator('#study').is_hidden() and p.locator('#hand').is_hidden()
            assert p.locator('#report').is_hidden() and p.locator('#guide').is_hidden()
            for key in [q['explanation'] for q in DATA['items']]+[f['answer'] for f in DATA['followups']]:
                assert key not in p.locator('main').aria_snapshot() and key not in p.locator('body').inner_text()

            if w>320:p.screenshot(path=str(refs/'exam-paper.jpg'),type='jpeg',quality=80)
            p.click('#start');p.locator('#clock').filter(has_text="29:59").wait_for(timeout=5000);p.click('#start');t=p.inner_text('#clock');p.wait_for_timeout(1100);assert p.inner_text('#clock')==t
            p.fill('[name=q1]','1');p.fill('[name=q2]','4');p.check('[name=q3][value="1"]');p.check('[name=q4][value="1"]');p.fill('[name=q7]','方向 (1,−1,1)；特解 (-1,0,2)。')
            if w==320:p.locator('#paper-tools summary').focus();p.keyboard.press('Enter');p.fill('[name=q1]','7');p.locator('#study').focus();p.keyboard.press('Enter');assert p.evaluate('document.activeElement.id')=='guide-title';p.keyboard.press('Tab');assert p.evaluate('document.activeElement.id')=='close';fits();p.screenshot(path=str(refs/'exam-study-320.jpg'),type='jpeg',quality=78);p.keyboard.press('Enter');assert p.evaluate('document.activeElement.id')=='study';p.fill('[name=q1]','1');p.click('#study');p.click('#close')
            p.click('#hand' if w==320 else '#hand2');fits();assert p.inner_text('#auto')=='12 / 12' and '待核' in p.inner_text('#self');assert p.locator('[name=q7]').is_disabled()
            assert ('辅助' in p.inner_text('#mode'))==(w==320)
            p.locator('select[aria-label="q7 第 3 条证据"]').select_option('有');p.locator('select[aria-label="q7 第 2 条证据"]').select_option('缺');assert p.inner_text('#self')=='2 分自认有据 · 未核 24 分'
            rec=json.loads(p.input_value('#log'));assert rec['first']['q7'].startswith('方向') and rec['first']['q1']=='1' and rec['study']==(w==320)
            if w==320:assert rec['before_first_hint']['q1']=='7' and rec['first']['q1']=='1' and '交卷前有改动' in p.inner_text('#feedback')
            else:assert rec['before_first_hint'] is None
            assert '常量项' in p.inner_text('#priority')
            f=p.locator('#feedback details').nth(2);f.locator('summary').click();f.locator('button').click();assert f.locator('textarea').is_enabled();f.locator('textarea').fill('甲方向对，乙少参数。');f.locator('button').click();assert f.locator('textarea').is_disabled() and json.loads(p.input_value('#log'))['first']==rec['first']
            if w==320:p.locator('#report').scroll_into_view_if_needed();p.evaluate("document.querySelector('#report').scrollIntoView()");p.screenshot(path=str(refs/'exam-report-320.jpg'),type='jpeg',quality=80)
            assert p.locator('#solution-q7').is_hidden()
            why=p.locator('[aria-controls="solution-q7"]');why.focus();p.keyboard.press('Enter');assert p.locator('#solution-q7').is_visible();p.keyboard.press('Enter')
            assert p.locator('#solution-q7').is_hidden() and json.loads(p.input_value('#log'))['first']==rec['first']
            if w>320:
                p.evaluate("window.print=()=>{}");p.click('#printreview');p.emulate_media(media='print')
                assert p.locator('#solution-q7').is_visible() and DATA['items'][6]['explanation'] in p.locator('main').aria_snapshot()
                p.evaluate("window.onafterprint()")
                p.emulate_media(media='print')
                tree=p.locator('main').aria_snapshot()
                assert not any(s in tree for s in ('radio ', '[checked]', 'textbox ', '速查笺', '首答：','h=6',rec['first']['q7']))
                pdf=refs/'exam-paper.pdf';p.pdf(path=str(pdf),prefer_css_page_size=True);p.emulate_media(media='screen')
                import subprocess
                pages=subprocess.check_output(['pdftotext','-layout',str(pdf),'-']).decode().split('\f');pages=[v for v in pages if v.strip()]
                assert len(pages)==2, len(pages);assert all(c in pages[0] for c in ('01','04')) and all(c in pages[1] for c in ('05','08'))
                assert not any(v in ''.join(pages) for v in ('特解 (-1,0,2)','待核','h=6','速查笺'))
            assert not fault and not net,(fault,net);ctx.close()
        ctx=b.new_context(offline=True,viewport={'width':320,'height':800});p=ctx.new_page();p.goto(html.as_uri());p.fill('[name=q1]','8')
        p.locator('#paper-tools summary').click();p.click('#warmMap');assert p.locator('#warm h3').count()==4 and 'p145' in p.inner_text('#warm');p.locator('#warm button').last.click()
        for id,wrong,key in [('A','2','5'),('B','8','9')]:
            p.click('#warm'+id);p.fill('#warm-value',wrong);p.locator('#warm form button').click();assert not p.inner_text('#warm [role=status]').startswith('对。')
            p.fill('#warm-value',key);p.locator('#warm form button').click();assert p.inner_text('#warm [role=status]').startswith('对。')
            assert p.evaluate('document.documentElement.scrollWidth===innerWidth');assert DATA['items'][6]['explanation'] not in p.locator('main').aria_snapshot()
            if id=='A':
                p.locator('#warm').scroll_into_view_if_needed();p.screenshot(path=str(refs/'exam-primer-320.jpg'),type='jpeg',quality=80)
            p.locator('#warm button').last.click()
        p.fill('[name=q1]','1');p.click('#hand');rec=json.loads(p.input_value('#log'))
        assert rec['before_first_support']['q1']=='8' and rec['before_first_hint'] is None and rec['first']['q1']=='1' and rec['primer_views']==['map','A','B'] and '辅助' in p.inner_text('#mode') and p.inner_text('#auto')=='3 / 12'
        assert all([a['ok'] for a in rec['primer_attempts'][id]]==[False,True] for id in ('A','B'));ctx.close()
        ctx=b.new_context(offline=True,viewport={'width':320,'height':640});p=ctx.new_page();p.goto(html.as_uri())
        p.fill('[name=q1]','1.00000000000000000001');p.fill('[name=q2]','40e-1')
        p.fill('[name=q5]','a'*400);p.click('#hand2')
        assert p.inner_text('#auto')=='3 / 12' and p.evaluate('document.documentElement.scrollWidth===innerWidth')
        for sel in p.locator('.rub select').all():sel.select_option('有')
        assert p.inner_text('#self')=='28 分自认有据 · 未核 0 分' and 'Q1' in p.inner_text('#priority')
        ctx.close()
        ctx=b.new_context(offline=True);p=ctx.new_page();p.goto(html.as_uri());p.clock.install();p.click('#start');p.clock.fast_forward(1800001);assert p.inner_text('#clock')=='00:00' and json.loads(p.input_value('#log'))['reason']=='到时';ctx.close();b.close()
def test_equal_scores_different_repairs():
    from playwright.sync_api import sync_playwright
    clinics=[s['clinic'] for s in DATA['items'][6]['rubric_steps'] if 'clinic' in s]
    a,b=clinics;assert 2*(-1)-3*a['answer']==7 and 3*4-2*b['answer']==0
    assert 1+2*2==5 and -2+2*1==0  # two worked examples, not the fresh answers
    for field in ('id','task','answer'):
        d=copy.deepcopy(DATA);x,y=[s['clinic'] for s in d['items'][6]['rubric_steps'] if 'clinic' in s]
        y[field]=None if field=='answer' else x[field]
        try:build(d)
        except ValueError:pass
        else:raise AssertionError('accepted invalid/undifferentiated repair '+field)
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'));pairs=[]
        refs=Path(os.environ.get('EVIDENCE_DIR',td));refs.mkdir(parents=True,exist_ok=True)
        for c,missing,original,raw in [(a,2,'起点 (0,0,0)；方向 (−1,1,−1)。','-3'),(b,3,'起点 (3,0,2)；方向 (0,0,0)。','6'),(b,3,'起点 (3,0,2)；以零向量作方向。','8')]:
            ctx=br.new_context(offline=True,viewport={'width':320,'height':740});p=ctx.new_page();net=[];err=[]
            p.on('request',lambda r:net.append(r.url) if not r.url.startswith('file:') else None);p.on('pageerror',lambda e:err.append(str(e)))
            p.goto((SKILL.parents[1]/'examples/evidence-exam-30.html').as_uri())
            def key(selector):
                p.locator(selector).focus();p.keyboard.press('Enter');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            def receipt():return json.loads(p.input_value('#log'))
            def leakcheck():
                tree=p.locator('main').aria_snapshot();txt=p.inner_text('main')
                for z in clinics: assert z['check'] not in tree and z['check'] not in txt
            leakcheck()
            p.fill('[name=q1]','1');p.fill('[name=q7]',original);key('#hand2')
            assert not p.locator('#priority [data-clinic]').count()  # free text does not automatically diagnose
            for j in (2,3):
                sel=p.locator(f'select[aria-label="q7 第 {j} 条证据"]');sel.focus()
                p.keyboard.press('End' if j==missing else 'Home')
                if j!=missing:p.keyboard.press('ArrowDown')
                p.keyboard.press('Tab')
            assert p.inner_text('#self')=='2 分自认有据 · 未核 24 分'
            before=receipt();link='#priority [data-clinic="'+c['id']+'"]';key(link)
            assert c['name'] in p.inner_text('#clinic') and c['task'] not in p.inner_text('#clinic')
            if raw!='8':
                key('#clinic-worked');assert c['worked'] in p.inner_text('#clinic') and not p.locator('#clinic-value').count()
                key('#clinic-close');assert p.locator('#clinic').is_hidden() and receipt()['repairs'][c['id']]['new_first'] is None
                key(link)
            key('#clinic-fresh');assert c['task'] in p.inner_text('#clinic') and c['worked'] not in p.inner_text('#clinic');leakcheck()
            key('#clinic-seal');assert receipt()['repairs'][c['id']]['new_first'] is None
            p.locator('#clinic-value').focus();p.keyboard.type(raw);p.keyboard.press('Enter')
            assert not p.locator('#clinic-value').count() and c['check'] in p.inner_text('#clinic')
            done=receipt();r=done['repairs'][c['id']]['new_first'];assert r['correct']==(raw!='8') and r['after_worked_example']==(raw!='8') and r['source']=='exact_numeric'
            assert p.inner_text('#auto')=='3 / 12' and p.inner_text('#self')=='2 分自认有据 · 未核 24 分'
            for k in ('first','objective','steps','self_assessment'):assert before[k]==done[k]
            if raw!='8':
                pairs.append((done['objective'],done['self_assessment'],c['task']))
                p.locator('#clinic').screenshot(path=str(refs/('exam-clinic-'+c['id']+'-320.png')))
            key('#clinic-close');key(link);assert not p.locator('#clinic-value').count() and receipt()['repairs']==done['repairs']
            # Withdrawing the self-diagnosis removes its live panel, not the sealed evidence.
            sel=p.locator(f'select[aria-label="q7 第 {missing} 条证据"]')
            sel.select_option('有');assert p.locator('#clinic').is_hidden() and not p.locator(link).count()
            assert receipt()['repairs']==done['repairs'] and receipt()['first']==done['first']
            sel.select_option('缺');key(link);assert not p.locator('#clinic-value').count() and receipt()['repairs']==done['repairs']
            assert not net and not err,(net,err);ctx.close()
        assert pairs[0][:2]==pairs[1][:2] and pairs[0][2]!=pairs[1][2]
        br.close()
if __name__=='__main__':test_oracles();test_browser();test_equal_scores_different_repairs();print('PASS: score oracles, 5 malformed blueprints, deadline/lock, transfer, 320px, 2-page print, same-score divergent repairs, 3 repair negatives.')
