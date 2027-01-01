"""Browser file transfer, refusal, exact numeric proof, assistance and independent outcomes."""
from pathlib import Path
import os, shutil, tempfile, json, sys
from playwright.sync_api import sync_playwright, expect
S=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(S/'scripts'))
from build_witness_dialogue import build
with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
    f=Path(td)/'tutor.html'; f.write_text(build(json.loads((S/'examples/rank-witness-bank.json').read_text())))
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'))
    for width,via,good in [(320,'exam',True),(390,'plan',False),(1366,'exam',False)]:
        ctx=b.new_context(offline=True,viewport={'width':width,'height':768});p=ctx.new_page();requests=[];p.on('request',lambda r:requests.append(r.url));p.goto(f.as_uri())
        L=p.locator;L('#tutor-bookmark summary').first.click()
        raw=p.evaluate("""via=>{const a=EduReceiptV1,r=a.make('exam.q3',{verdict:'rejected'});return a.text(via==='plan'?a.make('plan.rank',{parent:r}):r)}""",via)
        def upload(s): L('#tutor-receipt-file').set_input_files({'name':'local.json','mimeType':'application/json','buffer':s.encode()})
        upload('{"name":"no"}');p.wait_for_function("document.querySelector('#tutor-incoming').textContent.length>0");assert not L('#tutor-review').is_visible()
        def ready():
            # File.text() is asynchronous; wait for the validated preview, not
            # for set_input_files() to return or a stale live-status message.
            expect(L('#tutor-review')).to_be_visible()
            expect(L('#tutor-import')).to_be_enabled()
        upload(raw);ready();L('#tutor-cancel').click();assert not L('#tutor-station').is_visible()
        # Deliberately hold the browser read to prove the pending state cannot
        # be confirmed and exercise the same keyboard route on a slow machine.
        p.evaluate("""() => {const original=File.prototype.text; let release;
          const gate=new Promise(resolve=>{release=resolve;}); window.releaseRead=release;
          File.prototype.text=async function(){ await gate; return original.call(this); };
        }""")
        upload(raw);expect(L('#tutor-review')).to_be_hidden()
        L('#tutor-receipt-file').focus();p.keyboard.press('Tab')
        expect(L('#tutor-import')).not_to_be_focused()
        assert not L('#tutor-station').is_visible() and not L('#tutor-download').count()
        p.evaluate('window.releaseRead()');ready()
        L('#tutor-receipt-file').focus();p.keyboard.press('Tab')
        expect(L('#tutor-import')).to_be_focused();p.keyboard.press('Enter')
        expect(L('#tutor-wx')).to_be_visible();assert not L('#tutor-download').count()
        if width==1366:
            L('#tutor-wx').fill('0');L('#tutor-wy').fill('0');L('#tutor-witness').click();assert '两边都' in L('#tutor-page').inner_text()
        L('#tutor-wx').fill('-1/3');L('#tutor-wy').fill('0')
        # Synchronous activation deliberately preempts delayed/coalesced toggle.
        p.evaluate("""w=>{const s=document.querySelector('#tutor-page summary');
            if(w===320)s.addEventListener('click',e=>e.preventDefault(),{once:true});
            s.click();
            if(w===390){if(!s.parentElement.open)throw Error('hint not open');s.click();}
            document.querySelector('#tutor-witness').click();
        }""",width)
        def read_receipt():
            L('#tutor-page summary').click()
            with p.expect_download() as dl:L('#tutor-download').click()
            return json.loads(dl.value.path().read_text())
        corr=read_receipt();assert corr['task']=='tutor.same' and corr['help']==('none-reported' if width==320 else 'hint') and corr['verdict']=='accepted'
        L('#tutor-new').click();assert not L('#tutor-download').count();L('#tutor-submit').click();assert not L('#tutor-download').count()
        L('#tutor-k').fill('-4/2');L('#tutor-z').fill('-6' if good else '6');L('#tutor-choice').select_option('different');L('#tutor-submit').click()
        new=read_receipt();assert (new['task'],new['help'],new['verdict'])==('tutor.different','none-reported','accepted' if good else 'rejected')
        assert new['origin']==json.loads(raw)['origin'] and new['parent']==json.loads(raw)['event'] and new['via']==json.loads(raw)['task']
        assert set(new)==set(corr) and not {'raw','answer','score','name','time','url'}.intersection(new)
        assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and not any(r.startswith(('http:','https:')) for r in requests)
        ctx.close()
    b.close()
print('PASS: offline tutor receipts, 3 viewports; cancel, invalid, exact negative rational, hint, genuine 3D vs first-two-only, parent/origin, no raw answers.')
