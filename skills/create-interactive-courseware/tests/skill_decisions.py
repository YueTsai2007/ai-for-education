"""Cross-subject decision and adversarial review checks. Synthetic evidence only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,math,copy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from contrast import analyze
from review_cycle import draft,inspect,queue,digest

plan=json.loads((root/'tests/fixtures/contrast.json').read_text(encoding='utf8'))
report=analyze(plan)
assert [r['id'] for r in report['options']]==['during']
case=plan['cases'][1]
assert abs(5*(math.exp(-.5)-math.exp(-1))-case['expected'])<1e-5
case.update(expected=.3,alternative=.1,uncertainty=.1)
assert not analyze(plan)['options']
case.update(kind='category',codes=['公布','执行'],expected='公布',alternative='执行')
assert len(analyze(plan)['options'])==1
case['expected']='未知'
try:
    analyze(plan)
except ValueError: pass
else: raise AssertionError('undeclared result')
with TemporaryDirectory() as tmp:
    base=Path(tmp)
    file=base/'fixture.html'
    file.write_text('<h1>Fixture</h1>')
    r=draft(file)
    assert inspect(r,base)
    evidence=base/'observations.txt'
    evidence.write_text('synthetic fixture')
    refs=[dict(path=evidence.name,sha256=digest(evidence))]
    for row in r['checks']+r['regression_cases']:
        row.update(reviewer="fixture",method="test",coverage="page",observation="fixture",status="pass",evidence=refs)
    for role,row in r['perspectives'].items():
        row.update(location="p1",challenge=role+" question",observed=role+" result",evidence=refs)
    assert not inspect(r,base)
    broken=copy.deepcopy(r)
    broken['perspectives']['visual'].update(challenge=" SUBJECT  question",observed="subject result ")
    assert any("duplicate challenge" in e for e in inspect(broken,base))
    evidence.write_text('changed')
    assert inspect(r,base)
    evidence.write_text('synthetic fixture')
    assert not inspect(r,base)
    broken=copy.deepcopy(r)
    del broken['perspectives']['novice']
    assert inspect(broken,base)
    broken=copy.deepcopy(r)
    broken['perspectives']['editor']['evidence']=[{}]
    assert inspect(broken,base)
    broken=copy.deepcopy(r)
    broken['issues']=[dict(id='a',status='open',severity='P1',area='style',location='p1',finding='overlap'),
                      dict(id='b',status='open',severity='P0',area='model',location='p2',finding='wrong unit')]
    assert inspect(broken,base) and queue(broken)[0]['id']=='b' and 'assessment' in queue(broken)[0]['retest']
    file.write_text('<h1>new</h1>')
    assert inspect(r,base)
print('PASS: contrast, uncertainty, role omissions, evidence, repair order, stale HTML')
