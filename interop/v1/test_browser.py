"""Offline file: smoke for the distributed core (no product UI or learner claims)."""
import json, os, shutil, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    doc=Path(td)/'test.html'
    doc.write_text('<!doctype html><meta charset=utf-8><meta http-equiv="Content-Security-Policy" content="default-src '+ "'none'; script-src 'unsafe-inline'" +'"><script>'+(root/'edu-receipt-v1.js').read_text()+'</script>')
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        ctx=browser.new_context(offline=True);page=ctx.new_page()
        network=[]; errors=[]
        page.on('request',lambda req: network.append(req.url) if req.url.startswith(('http:','https:')) else None)
        page.on('pageerror',lambda msg:errors.append(str(msg)))
        page.goto(doc.as_uri()); result=page.evaluate("""() => {
          const A=EduReceiptV1, e=[],t=[];
          const r=A.make('exam.q3',{verdict:'rejected'}); A.remember(e,r);
          if(A.preview(A.text(r),{target:'tutor',ledger:t}).status!=='ready'||t.length)throw Error('preview');
          A.apply(A.text(r),{target:'tutor',ledger:t});
          const child=A.make('tutor.different',{parent:t[0],help:'none-reported',verdict:'accepted'});
          if(A.apply(A.text(child),{target:'exam',ledger:e}).status!=='ready')throw Error('return');
          return [e[0].verdict,e[1].verdict,e.length,typeof A.maxBytes];
        }""")
        assert result==['rejected','accepted',2,'number'] and not network and not errors
        browser.close()
print('PASS file: CSP inline runtime offline, preview leaves ledger alone, returning record cannot change original.')
