"""Generate the self-contained JS locally. --sync-skills also writes standalone copies."""
import argparse
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--sync-skills', action='store_true')
    args=p.parse_args()
    template=(HERE/'core.js.in').read_text()
    assert template.count('__EDU_CATALOG__')==1
    out=template.replace('__EDU_CATALOG__',json.dumps(json.loads((HERE/'catalog.json').read_text()),ensure_ascii=False,separators=(',',':'))).encode()
    paths=[HERE/'edu-receipt-v1.js']
    if args.sync_skills:
        paths += [ROOT/'skills'/s/'assets'/'edu-receipt-v1.js' for s in ('exam-prep-coach','curriculum-designer','socratic-tutor-practice')]
    for path in paths:
        if args.check:
            if not path.is_file() or path.read_bytes()!=out: raise SystemExit('stale or missing: '+str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(out)
    print('verified' if args.check else 'wrote',len(paths),'runtime(s)')
if __name__=='__main__':main()
