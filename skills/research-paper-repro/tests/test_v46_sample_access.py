"""Public Nyquist flagship: frozen numeric counterpart of the keyboard-operated graphic."""
import math
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    pagefile = Path(__file__).resolve().parents[3] / 'examples/nyquist-evidence.html'
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','chromium'),args=['--no-sandbox'])
        p=b.new_page(viewport={'width':320,'height':780},reduced_motion='reduce')
        p.context.set_offline(True)
        p.goto(pagefile.as_uri())
        more=p.locator('summary').filter(has_text='逐点核对图 1')
        for _ in range(20):
            p.keyboard.press('Tab')
            if more.evaluate('(n)=>n===document.activeElement'):break
        assert more.evaluate('(n)=>n===document.activeElement')
        p.keyboard.press('Enter')
        rows=p.locator('#witness-data tr')
        assert rows.count()==8
        for i,row in enumerate(rows.all()):
            t,a,c=row.locator('th,td').all_text_contents()
            assert t == f'{i}/7'
            # Matching columns alone also accept two all-zero columns.
            for text, hz in [(a, 5), (c, 2)]:
                assert abs(float(text) - math.cos(2 * math.pi * hz * i / 7)) < 0.00000051
        ax=p.context.new_cdp_session(p).send('Accessibility.getFullAXTree')['nodes']
        assert any(n.get('role',{}).get('value')=='table' and '八个采样时刻' in n.get('name',{}).get('value','') for n in ax)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        pj=b.new_page(java_script_enabled=False,viewport={"width":320,"height":780})
        pj.goto(pagefile.as_uri())
        summary=pj.locator("summary").filter(has_text="逐点核对图 1")
        summary.focus()
        pj.keyboard.press("Enter")
        sample=pj.locator("#static-witness-data tr")
        assert sample.count()==8 and sample.first.is_visible()
        for i,row in enumerate(sample.all()):
            t,a,c=row.locator("th,td").all_text_contents()
            assert t==f"{i}/7"
            for value,hz in ((a,5),(c,2)):
                assert abs(float(value)-math.cos(2*math.pi*hz*i/7))<0.00000051
        assert pj.evaluate("document.documentElement.scrollWidth<=innerWidth")
        b.close()
if __name__=='__main__': main()
