"""First-screen regression checks specific to the six sample lessons."""

from pathlib import Path
import shutil, sys
from playwright.sync_api import sync_playwright

if len(sys.argv) < 2:
    raise SystemExit("pass one or more generated all.html paths")
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    for file in sys.argv[1:]:
        for width, height in [(1280, 720), (1366, 768), (390, 844)]:
            page = browser.new_page(
                offline=True,
                viewport=dict(width=width, height=height),
                reduced_motion="reduce",
            )
            page.goto(Path(file).resolve().as_uri())
            page.wait_for_function("() => !window.Reveal || deck.isReady()")
            page.evaluate("document.fonts.ready")
            issues = page.evaluate("""()=>{
                const issues=[];
                for(const [i,s] of pages.entries()){
                    go(i,false);
                    const check=(ok,msg)=>{if(!ok)issues.push(s.id+' '+msg)};
                    const bottom=main.getBoundingClientRect().bottom;
                    const rect=sel=>s.querySelector(sel).getBoundingClientRect();
                    if(innerWidth>=1200)check(main.scrollHeight<=main.clientHeight+1,'scroll');
                    if(s.querySelector('.opening')){
                        if(s.querySelector('.wave-plate')){
                            const rows=Array.from(s.querySelectorAll('.trace-row svg'),e=>e.getBoundingClientRect());
                            check(rows.length===3&&rows.every(r=>r.height>=50&&r.width>=160&&r.x===rows[0].x&&r.width===rows[0].width),'misaligned time axis');
                        } else check(rect('figure svg').height>100,'missing figure');
                        check(rect('.choices button').bottom<=bottom,'prediction below fold');
                    }
                    if(s.querySelector('.chart')){
                        check(rect('.transport').bottom<=bottom,'playback below fold');
                        if(innerWidth<=600){
                            check(rect('.chart').bottom<=rect('.fields').top,'graph after controls');
                            check(rect('input').bottom<=bottom,'first control below fold');
                            check(Boolean(s.querySelector('.chart').compareDocumentPosition(s.querySelector('.instruments')) & Node.DOCUMENT_POSITION_FOLLOWING),'DOM order reversed');
                        }
                    }
                }
                return issues
            }""")
            assert not issues, (file, width, issues)
            print(file, width, "PASS")
            page.close()
