"""Budget view of an existing curriculum schema; validate each exclusive route as well."""
from pathlib import Path
import html, json, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'scripts'))
from validate_curriculum import validate_curriculum

def validate(d):
    errors=validate_curriculum(d)["errors"]
    if errors: raise ValueError('; '.join(errors))
    mods={m['id']:m for m in d['modules']}
    shared={i for i,m in mods.items() if m.get('route_role')=='shared'}
    support={i for i,m in mods.items() if m.get('route_role')=='support'}
    if shared|support!=set(mods): raise ValueError('missing route_role on a stop')
    if len(d['routes'])!=2 or {r['id'] for r in d['routes']}!={'quick','deep'}: raise ValueError('expected two exclusive routes')
    for r in d['routes']:
        seen=set()
        for i in r['nodes']:
            if i in seen or i not in mods: raise ValueError(f'{i}: invalid/repeated stop')
            for pre in mods[i]['prerequisites']:
                if pre not in seen: raise ValueError(f'{i}: missing prerequisite {pre}')
            seen.add(i)
        if not shared<=seen or 'exit' not in seen: raise ValueError(f"{r['id']}: missing shared stop/exit")
        if r['id']=='quick' and seen&support: raise ValueError(f"quick: support incorrectly mandatory: {sorted(seen & support)}")
        if r['id']=='deep' and not support<=seen: raise ValueError('deep: missing deepening stop')
        if any(mods[i]['minutes']!=round(60*mods[i]['estimated_hours']) for i in seen): raise ValueError('inconsistent minutes')
        if sum(mods[i]['minutes'] for i in seen)!=r['budget']: raise ValueError(f"{r['id']}: minute budget mismatch")
    if len(d['questions'])!=4: raise ValueError('expected four exit prompts')
    return True

def build(d):
    validate(d);esc=html.escape
    stops=[];questions=[]
    for m in d['modules']:
        i=m['id'];side=m['route_role']=='support'
        stops.append(f"""<li id="stop-{i}" data-node="{i}" class="{'support' if side else 'core'}"><details><summary><span class="stamp">{'加练' if side else '共用'}</span><b>{esc(m['title'])}</b><small>{m['minutes']} 分</small></summary><div class="task"><p>{esc(m['objectives'][0])}</p><p><strong>交什么：</strong>{esc(m['deliverable'])}</p>{'<a href="#exit-sheet">前往四问出口 ↓</a>' if i=='exit' else ('<details class="key"><summary>做完再对照</summary><p>'+esc(m['key'])+'</p></details>')}<label class="check"><input type="checkbox" data-read="{i}"> 自记：已做此站（不是核验）</label></div></details><div class="printonly"><small>{esc(m['objectives'][0])}　交：{esc(m['deliverable'])}</small></div></li>""")
    for n,q in enumerate(d['questions'],1):
        questions.append(f"""<div class="question"><span class="num">{n:02d}</span><div><p>{esc(q['prompt'])}</p><label>{esc(q['label'])} <input type="text" inputmode="text" pattern="[+−–-]?[0-9]+" required autocomplete="off" name="q{n}" aria-label="第 {n} 题：{esc(q['label'])}"></label><p class="result" id="r{n}"></p></div></div>""".replace('pattern="[+−–-]?[0-9]+"','pattern="[+−–\\-]?[0-9]+"'))
    return ((HERE/'route.html.in').read_text().replace('@@STOPS@@','\n'.join(stops)).replace('@@QUESTIONS@@','\n'.join(questions)).replace('@@DATA@@',json.dumps(d,ensure_ascii=False).replace('</','<\\/')).replace('@@SCRIPT@@',(HERE/'route.js').read_text()).replace('__EDU_RECEIPT_V1__',(HERE.parents[1]/'assets/edu-receipt-v1.js').read_text()).replace('@@BOOKMARK@@',(HERE/'bookmark.js').read_text()))
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parents[3]/'examples/linalg-review-routes.html'
    out.write_text(build(json.loads((HERE/'routes.json').read_text())),encoding='utf-8')
