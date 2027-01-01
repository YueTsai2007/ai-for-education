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
            def enter(id):
                p.locator('#'+id).focus();p.keyboard.press('Enter');fits()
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
if __name__=='__main__':test_negative();test_dialogue();print('PASS: 10 synthetic dialogue paths, rational / zero witnesses, exposure, 4 geometry negatives.')
