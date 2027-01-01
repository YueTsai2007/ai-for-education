"""Real offline file round trips against the public exam adapter (synthetic tutor)."""
from pathlib import Path
import json, os, re, shutil, sys, tempfile
from playwright.sync_api import sync_playwright, expect
SKILL=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SKILL/'scripts'))
from build_evidence_exam import build
DATA=json.loads((SKILL/'examples/four-chapter-evidence-exam.json').read_text())
def run():
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        path=Path(td)/'exam.html';path.write_text(build(DATA))
        assert path.read_bytes()==(SKILL.parents[1]/'examples/evidence-exam-30.html').read_bytes()
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'))
        for width in (1366,390,320):
            ctx=b.new_context(viewport={'width':width,'height':820},offline=True)
            page=ctx.new_page();bad=[];page.on('pageerror',lambda error:bad.append(str(error)))
            page.on('request',lambda req:bad.append(req.url) if req.url.startswith(('http:','https:')) else None)
            page.goto(path.as_uri());assert not page.locator('#exam-bookmark').count()
            for i in ['1',None,'0']:
                if i is not None:page.locator(f'[name=q3][value="{i}"]').check()
                page.click('#hand2')
                if i!='0':
                    assert not page.locator('#exam-bookmark').count();page.reload()
            orig=page.input_value('#log');score=(page.inner_text('#auto'),page.inner_text('#self'),page.inner_text('#clock'))
            page.locator('#exam-bookmark>summary').click();page.click('#exam-bookmark-preview')
            assert page.locator('#exam-bookmark-return').is_hidden()
            page.locator('#exam-bookmark button',has_text='取消').click()
            assert page.locator('#exam-bookmark-download').is_hidden()
            def download():
                page.click('#exam-bookmark-preview')
                with page.expect_download() as evt:page.click('#exam-bookmark-download')
                return Path(evt.value.path()).read_text()
            first=download();assert download()==first
            req=json.loads(first);assert req['task']=='exam.q3' and req['verdict']=='rejected'
            assert set(req)==set('schema event attempt source task revision concept kind help verdict basis origin parent via'.split())
            page.locator('#exam-bookmark-return summary').click()
            def select(raw):
                loc=page.locator('#exam-bookmark-file');loc.set_input_files({'name':'bookmark.json','mimeType':'application/json','buffer':raw.encode()})
                expect(page.locator('#exam-bookmark-result')).to_have_text(re.compile('.+'))
            def outcome(task,help,parent):
                return page.evaluate("([task,help,p])=>EduReceiptV1.text(EduReceiptV1.make(task,{parent:p,help,verdict:'accepted'}))",[task,help,parent])
            raw=outcome('tutor.different','none-reported',req);select(raw)
            assert page.locator('#exam-bookmark-confirm').is_visible()
            page.click('#exam-bookmark-cancel');assert page.locator('#exam-bookmark-notes li').count()==0
            select(raw);page.click('#exam-bookmark-confirm');assert page.locator('#exam-bookmark-notes li').count()==1
            for badraw in [raw,json.dumps(dict(json.loads(raw),verdict='rejected')),json.dumps(dict(json.loads(raw),name='not-exported')),'{', 'x'*100000, outcome('tutor.same','hint',page.evaluate("EduReceiptV1.make('exam.q3',{verdict:'rejected'})"))]:
                select(badraw);assert page.locator('#exam-bookmark-confirm').is_hidden()
            assisted=outcome('tutor.same','hint',req);select(assisted);page.click('#exam-bookmark-confirm')
            assert page.locator('#exam-bookmark-notes li').count()==2 and '使用提示' in page.locator('#exam-bookmark-notes li').last.inner_text()
            assert page.input_value('#log')==orig and score==(page.inner_text('#auto'),page.inner_text('#self'),page.inner_text('#clock'))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.emulate_media(media='print');assert page.locator('#exam-bookmark').is_hidden()
            assert not bad,bad
            print(f'PASS exam bookmark offline {width}: wrong-only, download idempotence, preview/cancel/confirm, duplicates/conflict/unlinked/malformed, unchanged locked grade, print.')
            ctx.close()
        b.close()
if __name__=='__main__':run()
