"""Replay synthetic learner inputs; not learner outcome data."""
from pathlib import Path
import copy,json,os,shutil,sys,tempfile
SKILL=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SKILL/'scripts'))
from build_witness_dialogue import build
DATA=json.loads((SKILL/'examples/rank-witness-bank.json').read_text())
def test_negative():
    for item,m in [('contrast',[[1,0],[0,0]]),('contrast',[[0,0],[0,0]]),('transfer',[[1,0],[0,1]]),('transfer',[[1,0],[0,0]])]:
        b=copy.deepcopy(DATA);b[item]['V']=m
        try:build(b)
        except ValueError:pass
        else:raise AssertionError('mismatched or non-rank-one fixture accepted')
def test_dialogue():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        tmp=Path(td)/'dialogue.html';tmp.write_text(build(DATA));assert tmp.read_bytes()==(SKILL.parents[1]/'examples/vector-witness-dialogue.html').read_bytes()
        br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'));refs=Path(os.environ.get('EVIDENCE_DIR',td));refs.mkdir(parents=True,exist_ok=True)
        for path,w in [('clean',1040),('zero',320),('hint',320),('wrong',390),('explain',320),('stop',320),('quit-transfer',320),('stop-after-choice',320),('long',320),('beginner',320)]:
            ctx=br.new_context(viewport={'width':w,'height':800},offline=True);p=ctx.new_page();errors=[];net=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:net.append(r.url) if not r.url.startswith('file:') else None)
            p.goto(tmp.as_uri());p.evaluate('document.fonts.ready')
            def fits():assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            def click(selector):p.click('#'+selector);fits()
            def vec(x,y):p.fill('#x',x);p.fill('#y',y);click('commit')
            def log():return json.loads(p.locator('.log').input_value())
            fits()
            fig=p.locator('#body figure.first-example')
            assert fig.count()==1 and '(2, 2)' in fig.locator('figcaption').inner_text()
            assert not p.locator('.plot').count() and p.locator('#body p').first.inner_text().startswith('从方格纸')
            def enter(id):
                p.locator('#'+id).focus();p.keyboard.press('Enter');fits()
            assert p.locator('#learn').is_visible() and p.locator('#begin').is_hidden()
            if path!='beginner':p.locator('#other-entry summary').focus();p.keyboard.press('Enter')
            if path=='explain':click('definition');assert log()['first_judgment'] is None and log()['direct_explanation'] and not p.locator('form').count()
            else:
                if path=='beginner':
                    enter('learn');click('warm-opt-0');assert '横向' in p.inner_text('#warm-feedback');click('warm-opt-1');assert '刚刚生成' in p.inner_text('#warm-feedback')
                    enter('warm-next');click('warm-opt-1');click('warm-opt-0');assert '没有增加' in p.inner_text('#warm-feedback')
                    p.screenshot(path=str(refs/'tutor-primer-320.jpg'),type='jpeg',quality=80);enter('warm-next')
                else:enter('begin')
                if path=='stop':enter('leave');assert log()['transfer'] is None and not p.locator('form').count()
                else:
                    click('yes' if path=='wrong' else 'no')
                    assert not p.locator('.plot').count() and p.locator('form').count()==1
                    if path=='zero':
                        vec('0','0');assert '两个系数' in p.inner_text('h2');vec('0','1');assert '不是零' in p.inner_text('#msg');vec('1/3','0');assert '换一个证人' in p.inner_text('#msg')
                    if path=='hint':click('hint');assert '一般形式' in p.inner_text('#msg')
                    if path=='wrong':vec('0','5');assert '却不在甲里' in p.inner_text('#msg')
                    if path=='clean':vec('1/0','0');assert '尚未提交' in p.inner_text('#msg')
                    first='1'*34 if path=='long' else '-3/2';vec(first,'0');assert p.locator('.plot').count()==1
                    if path=='clean':p.screenshot(path=str(refs/'tutor-witness.jpg'),type='jpeg',quality=80)
                    click('next');assert not p.locator('#hint').count() and not p.locator('.plot').count()
                    if path=='quit-transfer':click('tell');assert log()['direct_explanation'] and log()['transfer'] is None
                    elif path=='stop-after-choice':
                        enter('different');enter('leave');assert log()['transfer_first_judgment'] is False and log()['transfer'] is None and '不能' in p.inner_text('#body')
                    else:
                        if path=='long':enter('same');vec('1'*34,'2'*34)
                        elif path=='wrong':click('different');vec('1','2')
                        elif path=='hint':click('same');vec('0','0')
                        else:click('same');vec('−1/2','-1')
                        summary=log();assert summary['transfer']['passed']==(path not in ('hint','wrong'))
                        assert summary['help_used']==(path in ('zero','wrong','hint'))
                        assert summary['first_judgment']==(path=='wrong') and summary['first_witness']==({'zero':['0','0'],'wrong':['0','5']}.get(path,[first,'0']))
                        if path=='beginner':
                            assert summary['primer_views']==[1,2] and summary['primer_attempts_unscored']=={'1':[0,1],'2':[1,0]} and '起步教学后' in summary['diagnostic'] and '不是零曝光基线' in p.inner_text('#body')
                        assert summary['transfer_first_judgment']==(path!='wrong')
                        if path=='zero':p.screenshot(path=str(refs/'tutor-assisted-independent-320.jpg'),type='jpeg',quality=80);assert '辅助' in summary['diagnostic'] and summary['transfer']['passed']
            assert not errors and not net,(errors,net);ctx.close()
        br.close()
def test_phrase_receipts():
    """Paired synthetic receipts: identical fresh answer; different first evidence/action."""
    from playwright.sync_api import sync_playwright
    # Contrasting directions still fit the old sketch but would falsify the new coefficient line.
    altered=copy.deepcopy(DATA);altered['contrast']['U']=[[2,0],[0,0]]
    try:build(altered)
    except ValueError:pass
    else:raise AssertionError('printed worked calculation and matrices diverged')
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'))
        path=SKILL.parents[1]/'examples/vector-witness-dialogue.html';receipts={}
        refs=Path(os.environ.get('EVIDENCE_DIR',td));refs.mkdir(parents=True,exist_ok=True)
        for route in ('direct','corrected','unsent','ask-only'):
            ctx=b.new_context(viewport={'width':320,'height':740},offline=True);p=ctx.new_page();net=[];err=[]
            p.on('request',lambda r:net.append(r.url) if not r.url.startswith('file:') else None);p.on('pageerror',lambda e:err.append(str(e)))
            p.goto(path.as_uri())
            def key(id):
                p.locator('#'+id).focus();p.keyboard.press('Enter')
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            def vec(x,y):
                p.locator('#x').focus();p.keyboard.type(x);p.keyboard.press('Tab');assert p.evaluate('document.activeElement.id')=='y'
                p.keyboard.type(y);p.keyboard.press('Enter')
            def log():return json.loads(p.input_value('.log'))
            assert p.locator('#begin').is_hidden() and p.locator('#learn').is_visible()
            p.locator('#other-entry summary').focus();p.keyboard.press('Enter');key('begin');key('no')
            if route=='corrected':vec('0','5');assert '却不在甲里' in p.inner_text('#msg')
            key('local-help');assert not p.locator('#local-reading,.plot').count()
            key('phrase-V');assert p.evaluate('document.activeElement.id')=='lens-geometry' and '(2, 0)' not in p.inner_text('#body')
            if route=='direct':key('return-witness')  # selecting a phrase alone isn't help
            elif route=='ask-only':
                key('tell');assert log()['direct_explanation'] and log()['transfer'] is None and not log()['help_used']
            else:
                key('lens-geometry');assert '点与直线' in p.inner_text('#body')
                raw='0, 5' if route=='corrected' else '2, 0'
                assert raw in p.locator('#local-reading svg').get_attribute('aria-label')
                if route=='corrected':p.locator('#local-reading').screenshot(path=str(refs/'tutor-phrase-geometry-320.png'))
                key('lens-coefficients');assert not p.locator('.plot').count() and '(0,b)' in p.inner_text('#local-reading') and raw in p.inner_text('#local-reading')
                if route=='corrected':p.locator('#local-reading').screenshot(path=str(refs/'tutor-phrase-coefficients-320.png'))
                if route=='unsent':
                    key('exit-local');assert log()['before_local_explanation']['first_submitted'] is None and log()['witness_attempts']==0 and log()['transfer'] is None
                else:
                    key('phrase-U');key('lens-coefficients');assert '(a,0)' in p.inner_text('#local-reading') and '无法等于 5' in p.inner_text('#local-reading')
                    key('return-witness');assert p.input_value('#x')=='0' and p.input_value('#y')=='5'
                    p.fill('#x','');p.fill('#y','')
            if route in ('direct','corrected'):
                vec('2','0');key('next');assert '2, 0' not in p.inner_text('#body') and not p.locator('.plot,#local-reading,#local-help').count()
                key('same');vec('1','2');r=log();receipts[route]=r
                assert r['transfer']['passed'] and not r['next_activity']
                assert (r['diagnostic']=='首次独立举证')==(route=='direct')
                assert r['help_used']==(route=='corrected') and ('(0, 5)' in p.inner_text('#receipt'))==(route=='corrected')
                p.locator('#receipt').screenshot(path=str(refs/('tutor-receipt-'+route+'-320.png')))
                key('open-next');assert not log()['next_activity']
                key('extension-0');assert log()['next_activity']==({'task':'planes','choice':0,'correct':False} if route=='direct' else {'task':'fresh','choice':0,'correct':True})
            assert not net and not err,(net,err);ctx.close()
        assert receipts['direct']['transfer']==receipts['corrected']['transfer']
        c=receipts['corrected'];assert c['first_witness']==['0','5'] and c['before_local_explanation']=={'first_judgment':False,'first_submitted':['0','5'],'submissions':1} and c['last_witness']['raw']==['2','0'] and c['last_witness']['assisted']
        assert [v['form'] for v in c['local_explanations']]==['geometry','coefficients','coefficients'] and all(v['point']==['0','5'] for v in c['local_explanations'])
        b.close()
if __name__=='__main__':test_negative();test_dialogue();test_phrase_receipts();print('PASS: 10 synthetic dialogue paths, rational / zero witnesses, exposure, 5 geometry negatives, 4 phrase/receipt paths, 320px keyboard.')
