"""Real offline file selection and download; fixtures contain no learner data."""
import json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[3]
with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for w in (1366,390,320):
        c=b.new_context(offline=True,viewport={'width':w,'height':800},accept_downloads=True)
        if w==320:
            c.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('unavailable')}})")
        p=c.new_page();net=[];errors=[]
        p.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto((root/'examples/linalg-review-routes.html').as_uri());loc=p.locator
        # Leave a local preference unchanged while trying optional support.
        loc('#deep').click();loc('#stop-entry summary').first.click();loc('[data-read=entry]').check()
        snapshot=lambda: p.evaluate("""()=>[document.querySelector('#deep').getAttribute('aria-pressed'),document.querySelector('[data-read=entry]').checked,document.querySelector('#progress').textContent,document.querySelector('#next-title').textContent]""")
        old=snapshot(); req=p.evaluate("()=>EduReceiptV1.make('exam.q3',{verdict:'rejected'})")
        def pick(data):
            f=Path(td)/'request.json';f.write_text(json.dumps(data),encoding='utf-8');loc('#rank-file').set_input_files(str(f))
        def show():loc('#rank-bookmark summary').click()
        show();pick({'not':'a request'});expect(loc('#rank-status')).to_contain_text('未改变');expect(loc('#rank-confirm')).to_be_hidden()
        pick(req);expect(loc('#rank-confirm')).to_be_visible();expect(loc('#rank-station')).to_be_hidden();loc('#rank-cancel').click()
        assert snapshot()==old
        show();pick(req);loc('#rank-confirm').click();expect(loc('#rank-choose')).to_be_focused();expect(loc('#rank-download')).to_be_hidden()
        assert snapshot()==old and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        loc('#rank-choose').press('Enter');expect(loc('#rank-download')).to_be_focused()
        with p.expect_download() as dl:loc('#rank-download').click()
        path=Path(td)/'selected.json';dl.value.save_as(str(path));out=json.loads(path.read_text())
        assert (out['task'],out['kind'],out['verdict'],out['origin'],out['parent'])==('plan.rank','observation','unscored',req['event'],req['event'])
        assert p.evaluate("raw=>EduReceiptV1.preview(raw,{target:'tutor',ledger:[]}).status",path.read_text())=='ready'
        loc('#rank-leave').click();assert snapshot()==old
        show();pick(out);expect(loc('#rank-status')).to_contain_text('不适用');expect(loc('#rank-confirm')).to_be_hidden()
        forged={**req,'verdict':'accepted'};pick(forged);expect(loc('#rank-status')).to_contain_text('不同内容');expect(loc('#rank-confirm')).to_be_hidden()
        pick({'oversize':'A'*9000});expect(loc('#rank-status')).to_contain_text('过大');expect(loc('#rank-confirm')).to_be_hidden()
        pick(req);loc('#rank-confirm').click();expect(loc('#rank-download')).to_be_visible()
        with p.expect_download() as dl2:loc('#rank-download').click()
        dl2.value.save_as(str(path));assert json.loads(path.read_text())==out
        loc('#rank-leave').click();assert snapshot()==old and not net and not errors
        c.close()
    b.close()
print("PASS: 3 widths, real request/preview/cancel/confirm/choice/download/replay; no score, route mutation or network.")
