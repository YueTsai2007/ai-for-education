"""Compile a print-first timed paper with a separately gated evidence review."""
import argparse
import json
from html import escape as e
from pathlib import Path
from exam_engine import validate_exam

def matrix(pair):
    name, rows = pair
    return '<span class="matrix"><b>'+e(name)+'</b> = <span class="bracket"><table aria-label="'+e(name)+'">' + ''.join('<tr>'+''.join('<td>'+e(str(v).replace("-","−"))+'</td>' for v in row)+'</tr>' for row in rows)+'</table></span></span>'

def build(d):
    errors = validate_exam(d)['errors']
    if len(d.get('items',[]))!=8 or d.get('total_points')!=40 or d.get('total_minutes')!=30:
        errors.append('this print layout expects the eight-question 30-minute 40-point edition')
    if any(q.get('points')!=(3 if i<4 else 7) or (q.get('kind')=='rubric_steps')!=(i>=4) for i,q in enumerate(d.get('items',[]))):
        errors.append('expected four 3-point objective then four 7-point written responses')
    if sum(q['target_minutes'] for q in d['items']) != d['total_minutes']: errors.append('item minute budget mismatch')
    for q in d['items']:
        if 'block_product' in q and q['block_product'] != [[['U','V']],[['W'],['Z']]]:
            errors.append('block labels and row geometry must match this edition’s question')
        if any(not s.get('route') for s in q.get('rubric_steps', [])): errors.append('missing step repair')
    if len(d['topics'])!=len(d['followups']): errors.append('each topic needs a fresh follow-up')
    clinics=[s['clinic'] for q in d['items'] for s in q.get('rubric_steps',[]) if 'clinic' in s]
    if any(not isinstance(c,dict) or not all(isinstance(c.get(k),str) and c[k].strip() for k in ('id','name','worked','task','label','check')) or type(c.get('answer')) is not int for c in clinics):
        errors.append('incomplete worked or fresh repair step')
    elif len({c['id'] for c in clinics})!=len(clinics) or len({c['task'] for c in clinics})!=len(clinics):
        errors.append('different repair steps must not share an id or the same fresh question')
    if errors: raise ValueError('; '.join(errors))
    cards=[]
    for n,q in enumerate(d['items'],1):
        label=e(q['id']); kind=q['kind']
        display=''.join(map(matrix,q.get('matrices',[])))
        prompt=e(q['prompt'])
        if q.get('block_product'):
            a,b=q['block_product']
            display = ('<figure class="block-product"><div role="math" aria-label="一行两块 U、V，乘以一列两块 W、Z">'
                       + ''.join('<span class="block-matrix">'+''.join('<span class="block-row">'+''.join('<i>'+e(v)+'</i>' for v in row)+'</span>' for row in mat)+'</span>' for mat in (a,b))
                       + '</div><figcaption>图 1　两块横排，乘两块竖排。</figcaption></figure>') + display
        lines=''.join('<div>'+e(l)+'</div>' for l in q.get('lines',[]))
        if kind=='mcq':
            inp=''.join(f'<label class="option"><input type="radio" name="{label}" value="{i}"> {e(o)}</label>' for i,o in enumerate(q['options']))
        elif kind=='numeric':inp=f'<label>数值 <input name="{label}" type="number" step="any" autocomplete="off"></label>'
        else:inp=f'<label>解答与检验<textarea name="{label}" rows="3" autocomplete="off"></textarea></label>'
        cards.append(f'<article id="{label}"><div class="qn"><b>{n:02d}</b><span>{q["points"]} 分 · {q["target_minutes"]} 分钟</span></div><p id="{label}-prompt">{prompt}</p><div class="formulas">{display}{lines}</div><div class="controls" role="group" aria-labelledby="{label}-prompt">{inp}</div><div class="writing" aria-hidden="true"></div></article>')
    template=(Path(__file__).resolve().parents[1]/'assets/evidence-exam.html').read_text()
    assets=Path(__file__).resolve().parents[1]/'assets'
    return template.replace('@@RECEIPT_CORE@@',(assets/'edu-receipt-v1.js').read_text()).replace('@@EXAM_BOOKMARK@@',(assets/'exam-bookmark.js').read_text()).replace('@@TITLE@@',e(d['title'])).replace('@@OBJ@@',''.join(cards[:4])).replace('@@WORK@@',''.join(cards[4:])).replace('@@JSON@@',json.dumps(d,ensure_ascii=False).replace('<','\\u003c'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(build(json.loads(a.source.read_text())))
