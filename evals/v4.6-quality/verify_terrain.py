from pathlib import Path
from fractions import Fraction
import os, shutil
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parent
out=p/'terrain-proof';out.mkdir(exist_ok=True)
assert [Fraction(y,x)*100 for y,x in [(10,100),(20,100),(18,120),(24,200)]]==[10,20,15,12]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
 for width in [320,390,1200]:
  c=b.new_context(viewport={'width':width,'height':850},offline=True)
  page=c.new_page();page.goto((p/'terrain-lesson.html').as_uri())
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  page.screenshot(path=str(out/f'{width}.png'),full_page=True)
  page.keyboard.press('Tab');page.keyboard.press('Space');assert page.locator('.maps.hide').count()
  page.keyboard.press('Space');page.keyboard.press('Tab');page.keyboard.press('Enter');assert page.locator('details[open]').count()
  page.keyboard.press('Tab');assert page.locator('textarea').evaluate('x=>document.activeElement===x && !x.value')
  c.close()
 c=b.new_context(java_script_enabled=False,offline=True);q=c.new_page();q.goto((p/'terrain-lesson.html').as_uri());assert q.locator('noscript p').is_visible() and not q.locator('.toggle').is_visible();b.close()
print('PASS: offline, keyboard, widths, no-script, arithmetic')
