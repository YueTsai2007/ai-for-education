"""Standalone offline Playwright walk. Optional argument: screenshot/PDF output directory."""
import math, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[3]/'examples'
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp())
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
 for w in (1366,390,320):
  ctx=b.new_context(viewport={'width':w,'height':820},offline=True,reduced_motion='reduce')
  page=ctx.new_page();errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
  def fit():
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,page.url)
  loc=page.locator
  page.goto((root/'linalg-review-routes.html').as_uri());page.evaluate('document.fonts.ready');fit();page.screenshot(path=str(out/f'route-{w}-start.png'))
  assert loc('#entry-probe').evaluate('e=>e.open')
  assert loc('#entry-probe').bounding_box()['y']<loc('.switcher').bounding_box()['y']<loc('#next-title').bounding_box()['y']
  loc('#entry-probe summary').press('Enter');assert not loc('#entry-probe').evaluate('e=>e.open')
  loc('#entry-probe summary').press('Enter');assert loc('#entry-probe').evaluate('e=>e.open')
  row=loc('#next-action .equation-row')
  assert row.inner_text()=='[0　0｜3]' and row.evaluate("""e=>{let r=document.createRange();r.selectNodeContents(e);return r.getClientRects().length===1 && getComputedStyle(e).display==='block'}""")
  assert '3 分' in loc('#next-title').inner_text() and '入口' in loc('#next-title').inner_text()
  assert loc('.schedule li:visible').count()==7
  assert not loc('.time-ledger').evaluate('e=>e.open')
  loc('.time-ledger summary').press('Enter');assert '30 分钟' in loc('#budget').inner_text()
  loc('.time-ledger summary').press('Enter')
  loc('#deep').focus();loc('#deep').press('Enter');assert loc('#deep').get_attribute('aria-pressed')=='true'
  loc('#quick').focus();loc('#quick').press('Space');assert loc('#quick').get_attribute('aria-pressed')=='true'
  loc('#jump').click();loc('[data-read=entry]').check();assert '甲' in loc('#next-title').inner_text()
  loc('#deep').click();assert loc('.schedule li:visible').count()==11
  assert loc('[data-read=entry]').is_checked() and '未提交' in loc('#progress').inner_text()
  page.evaluate('scrollTo(0,0)');page.screenshot(path=str(out/f'route-{w}-deep.png'))
  if w==1366:page.pdf(path=str(out/'route-deep.pdf'),prefer_css_page_size=True)
  loc('#quick').click();assert loc('.schedule li:visible').count()==7
  if w==1366:page.pdf(path=str(out/'route-quick.pdf'),prefer_css_page_size=True)
  # Enter a plausible wrong prediction, then fail the contrast and pass it.
  assert loc('#entry-probe').evaluate('e=>e.open');loc('[data-probe=unknown]').focus();page.keyboard.press('Enter')
  assert '未知数' in loc('#probe-result').inner_text() and loc('#probe-repair').is_visible()
  loc('[data-repair=unique]').click();assert '暂缓丙' in loc('#probe-decision').inner_text()
  assert loc('#jump').get_attribute('href')=='#stop-a'
  loc('#entry-probe').screenshot(path=str(out/f'route-diagnosis-{w}.png'))
  loc('[data-repair=no-constraint]').click();assert loc('#jump').get_attribute('href')=='#stop-c'
  assert loc('[data-probe=unknown]').is_disabled() and '首答' in loc('#probe-result').inner_text()
  loc('#deep').click();assert '丙的支援' in loc('#probe-decision').inner_text()
  for i,v in enumerate([2,-32,-8,4],1):loc(f'[name=q{i}]').fill(str(v).replace('-','−'))
  loc('#alone').check();loc('#submit').click()
  assert '3/4' in loc('#feedback').inner_text(),(w,loc('#feedback').inner_text(),page.evaluate("Array.from(document.querySelectorAll('.question input')).map(e=>[e.validity.valid,e.validationMessage])"))
  assert '未自动核验' in loc('#feedback').inner_text()
  loc('#deep').click();page.reload();assert '3/4' in loc('#feedback').inner_text() and loc('[name=q4]').is_disabled()
  assert not errs,errs;fit();ctx.close()
 ctx=b.new_context(java_script_enabled=False,offline=True,viewport={'width':320,'height':700});page=ctx.new_page()
 page.goto((root/'linalg-review-routes.html').as_uri());assert page.locator('.schedule li:visible').count()==11 and page.locator('.noscript').is_visible()
 ctx.close()
 ctx=b.new_context(offline=True);page=ctx.new_page();page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})")
 page.goto((root/'linalg-review-routes.html').as_uri());assert '仅在此页' in page.locator('#progress').inner_text();page.locator('#deep').click();assert page.locator('.schedule li:visible').count()==11;page.locator('#submit').click();assert page.locator('#feedback').inner_text()==''
 for i,v in enumerate([2,-32,-8,3],1):page.locator(f'[name=q{i}]').fill(str(v))
 page.locator('#submit').click();assert '4/4' in page.locator('#feedback').inner_text() and '未声明无提示' in page.locator('#feedback').inner_text()
 ctx=b.new_context(offline=True);page=ctx.new_page();page.goto((root/'linalg-review-routes.html').as_uri())
 loc=page.locator;assert loc('#entry-probe').evaluate('e=>e.open');loc('[data-probe=contradiction]').click()
 assert loc('#jump').get_attribute('href')=='#stop-c' and loc('#probe-repair').is_hidden()
 assert '未提交' in loc('#progress').inner_text()
 page.reload();assert loc('[data-probe=contradiction]').is_disabled() and loc('#jump').get_attribute('href')=='#stop-c'
 # Same correct choice, opposite rules. A temporary worked example is not an attempt.
 for why,jump in [('equation','#stop-c'),('zero','#stop-a'),('skip','#stop-entry')]:
  ctx=b.new_context(offline=True,viewport={'width':320,'height':790},reduced_motion='reduce');page=ctx.new_page();loc=page.locator
  page.goto((root/'linalg-review-routes.html').as_uri())
  assert loc('#entry-probe').evaluate('e=>e.open');loc('[data-probe=contradiction]').press('Enter')
  assert '理由未提供' in loc('#probe-result').inner_text() and '理由未辨' in loc('#probe-decision').inner_text()
  loc(f'[data-why={why}]').press('Enter');assert loc('#jump').get_attribute('href')==jump
  assert not loc('[data-read=entry]').is_checked() and '未提交出口' in loc('#progress').inner_text()
  if why=='zero':
   read=lambda:page.evaluate("JSON.parse(localStorage.getItem('v43.linear.routes.review.1'))")
   prior=read();loc('#once-example button').press('Enter');assert loc('#once-example p').is_visible() and read()==prior
   loc('#deep').click();loc('#quick').click();assert read()==prior
   loc('#entry-probe').screenshot(path=str(out/'route-same-answer-320.png'))
   page.reload();assert loc('#once-example button').get_attribute('aria-expanded')=='false'
   assert loc('#entry-probe').evaluate('e=>e.open');loc('[data-repair=no-constraint]').press('Enter')
   assert loc('#jump').get_attribute('href')=='#stop-c' and read()['why']=='zero' and read()['done']==prior['done']
  elif why=='skip':
   assert '未验证' in loc('#probe-result').inner_text() and loc('#probe-repair').is_hidden()
  ctx.close()
 ctx=b.new_context(offline=True);page=ctx.new_page();loc=page.locator
 page.goto((root/'linalg-review-routes.html').as_uri());assert loc('#entry-probe').evaluate('e=>e.open');loc('[data-probe=unsure]').click()
 assert '原因未定' in loc('#probe-result').inner_text() and '相符' not in loc('#probe-decision').inner_text()
 assert loc('#jump').get_attribute('href')=='#stop-entry' and '暂缓' not in loc('#probe-decision').inner_text()
 ctx.close()
 # Writing a line at the recommendation records only that stop, never an exam attempt.
 ctx=b.new_context(offline=True,viewport={'width':320,'height':740})
 page=ctx.new_page();page.goto((root/'linalg-review-routes.html').as_uri());loc=page.locator
 station=loc('#mark-current').get_attribute('data-current');assert station=='entry'
 loc('#mark-current').press('Space')
 assert loc('[data-read=entry]').is_checked() and loc('#mark-current').get_attribute('data-current')!=station
 page.reload();assert loc('[data-read=entry]').is_checked() and '未提交' in loc('#progress').inner_text()
 ctx.close()
 b.close()
print('PASS: offline browser and static fallback; evidence:',out)
