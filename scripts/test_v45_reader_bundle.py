"""Real file: navigation in a fresh extracted directory, with no implicit records."""
import os
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright
from build_v45_reader_bundle import build, pages, EX, WORKS

def run():
    with tempfile.TemporaryDirectory() as t, sync_playwright() as pw:
        root=Path(t); folder=root/'离线 书'; folder.mkdir()
        z=root/'book.zip'; build(z); build(root/'again.zip')
        assert z.read_bytes()==(root/'again.zip').read_bytes()
        with ZipFile(z) as archive: archive.extractall(folder)
        assert all((folder/n).read_bytes()==(EX/n).read_bytes() for n in WORKS)
        assert all((EX/n).read_bytes()==b for n,b in pages().items())
        shelf=root/'shelf.zip'; build(shelf,shelf=True); build(root/'shelf-again.zip',shelf=True)
        assert shelf.read_bytes()==(root/'shelf-again.zip').read_bytes()
        with ZipFile(shelf) as archive:
            names=set(archive.namelist())
            assert len(names)==12
            assert all('/' not in name and name.endswith('.html') for name in names)
            class LocalLinks(HTMLParser):
                def __init__(self): super().__init__(); self.paths=set()
                def handle_starttag(self, tag, attrs):
                    for key,value in attrs:
                        if key in ('href','src') and value:
                            u=urlsplit(value)
                            if not (u.scheme or u.netloc) and u.path:
                                self.paths.add(unquote(u.path).removeprefix('./'))
            for entry, notice in [('index.html','本阅读包不包含技能'),('index.en.html','This reading package does not contain the skills')]:
                source=archive.read(entry).decode('utf-8')
                assert notice in source
                assert '~/.agents/skills' not in source and 'skills/create-interactive-courseware' not in source
                assert '../docs/' not in source and 'examples/index' not in source
                assert '~/.agents/skills' in (EX/entry).read_text(encoding='utf-8')
                links=LocalLinks(); links.feed(source)
                assert len(links.paths)==10 and links.paths <= names
            assert all(archive.read(name)==(EX/name).read_bytes() for name in names-{'index.html','index.en.html'})
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        for width in (320,390,1366):
            for lang,entry in [('zh','index.html'),('en','learning-path.en.html')]:
                ctx=browser.new_context(offline=True,viewport={'width':width,'height':800})
                external=[]; events=[]
                ctx.on('request',lambda r: external.append(r.url) if r.url.startswith(('http:','https:')) else None)
                def hook(p):
                    p.on('download',lambda d:events.append('download'))
                    p.on('filechooser',lambda f:events.append('filechooser'))
                ctx.on('page',hook)
                page=ctx.new_page(); page.goto((folder/entry).as_uri()); assert len(ctx.pages)==1
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.keyboard.press('Tab'); assert page.locator(':focus').get_attribute('href')=='#text'
                for i,n in enumerate(WORKS):
                    link=page.locator('nav a').nth(i); link.focus()
                    with ctx.expect_page() as opened: page.keyboard.press('Enter')
                    chapter=opened.value; chapter.wait_for_load_state()
                    assert chapter.url==(folder/n).as_uri()
                    assert chapter.evaluate('window.opener===null && window.name===""')
                    if i==0:
                        exam=chapter; exam.locator('[name=q3][value="0"]').check();exam.locator('#hand2').click()
                        score=exam.locator('#auto').inner_text()
                    else: chapter.close()
                assert exam.locator('#auto').inner_text()==score
                assert not events and not external
                ctx.close()
        (folder/WORKS[-1]).unlink(); ctx=browser.new_context(offline=True)
        page=ctx.new_page(); page.goto((folder/'index.html').as_uri())
        with ctx.expect_page() as opened: page.locator('nav a').last.click()
        assert opened.value!=page and page.locator('aside').is_visible()
        assert '(1, 0, 1)' in page.locator('aside').inner_text()
        ctx.close(); browser.close()
    print('PASS: byte identity, repeatable ZIP, 18 chapter opens; no downloads, file dialogs or HTTP; missing chapter leaves fallback available.')

if __name__=='__main__': run()
