"""Build the exact rational two-space witness dialogue (matrices are row arrays)."""
from pathlib import Path
import json, argparse

def columns(m):
    if not isinstance(m,list) or len(m)!=2 or any(type(r) is not list or len(r)!=2 or any(type(x) is not int or abs(x)>10000 for x in r) for r in m):
        raise ValueError('expected a small integer 2×2 matrix')
    return list(zip(*m))
def det(v,w):return v[0]*w[1]-v[1]*w[0]
def direction(m):
    c=columns(m)
    if det(*c) or not any(any(x) for x in c): raise ValueError('requires rank one')
    return next(x for x in c if any(x))
def build(d):
    if d['schema']!='witness-dialogue/v1':raise ValueError('unknown schema')
    for name,should_differ in [('contrast',True),('transfer',False)]:
        p=d[name]
        if bool(det(direction(p['U']),direction(p['V'])))!=should_differ:raise ValueError(f'{name}: relation contradicts learning path')
    # The printed bridge uses horizontal/vertical axes and the exit prose names (1,2).
    # Reject otherwise mathematically valid edits until the accompanying story is revised.
    if d['contrast']!={'U':[[1,0],[0,0]],'V':[[0,0],[0,1]]}:
        raise ValueError('contrast columns disagree with the worked coefficients and diagram')
    if d['transfer']!={'U':[[1,2],[2,4]],'V':[[-3,0],[-6,0]]}:
        raise ValueError('transfer matrices disagree with the original worked explanation')
    template=Path(__file__).resolve().parents[1]/'assets/witness-dialogue.html'
    assets=template.parent
    html=template.read_text().replace('<noscript>',(assets/'receipt-clinic.html').read_text()+'<noscript>',1)
    html=html.replace('</html>','<script>'+ (assets/'edu-receipt-v1.js').read_text()+'</script><script>'+ (assets/'receipt-clinic.js').read_text()+'</script></html>')
    return html.replace('@@JSON@@',json.dumps(d,ensure_ascii=False).replace('<','\\u003c'))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(build(json.loads(a.source.read_text())))
