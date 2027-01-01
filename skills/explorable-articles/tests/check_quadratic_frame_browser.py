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
  page.goto((root/'quadratic-frame-essay.html').as_uri());page.evaluate('document.fonts.ready');fit()
  page.screenshot(path=str(out/f'frame-{w}-start.png'))
  loc=page.locator
  assert not loc('.calculation').evaluate('e=>e.open')
  loc('.calculation summary').press('Enter');page.evaluate('scrollTo(0,0)')
  # Keyboard/locator actions may legitimately scroll the document to the local control.
  # Compare document-space, pixel-identical physical geometry, not viewport scroll.
  def paper_geometry():
   return page.evaluate("""() => ['pin','curve'].map(k => {let r=document.querySelector('[data-part='+k+']').getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})""")
  fixed=paper_geometry()
  for t in (0,22.5,45,-45):
   loc('.presets [data-angle="'+str(t)+'"]').click();assert loc('#angle').input_value()==str(t)
   assert paper_geometry()==fixed,(w,t,fixed,paper_geometry())
   c,s=math.cos(math.radians(t)),math.sin(math.radians(t))
   assert abs(float(loc('#mix-tip').get_attribute('cx'))-(46+90*(2+2*c*s)))<1e-6
   assert abs(float(loc('#mix-tip').get_attribute('cy'))-(76-42*(c*c-s*s)))<1e-6
   def nums(sel):return [float(z) for z in loc(sel).inner_text().strip('()[]').replace('−','-').replace(';',',').split(',')]
   for seen,want in zip(nums('#coord')+nums('#matrix')+nums('#cross')+nums('#rebuilt')+nums('#value'),[2*c,-2*s,2+2*c*s,c*c-s*s,c*c-s*s,2-2*c*s,2*(c*c-s*s),2,0,8]):
    assert abs(seen-want)<0.00051,(seen,want)
  loc('.intext[data-angle="45"]').click();assert loc('#angle').evaluate('e=>e===document.activeElement')
  # The page may scroll during actions; compare physical positions at stationary scroll above,
  # and main-figure positions after resetting below.
  loc('#angle').press('ArrowLeft');assert loc('#angle').input_value()=='44.5'
  loc('.presets [data-angle="45"]').click();page.evaluate('scrollTo(0,0)');fit()
  page.screenshot(path=str(out/f'frame-{w}-45.png'));loc('.ledger').screenshot(path=str(out/f'wrong-pair-{w}.png'))
  assert '12 ✗' in loc('.ledger').inner_text() and '4 ✗' in loc('.ledger').inner_text()
  # Drag the actual rim handle, not the range widget. Geometry read below is only
  # for mapping known paper coordinates to the viewport (not for changing state).
  loc('.presets [data-angle="0"]').click()
  paper=loc('.instrument svg');paper.scroll_into_view_if_needed()
  def screen(x,y):
   return paper.evaluate('(e,pt)=>{let p=new DOMPoint(...pt).matrixTransform(e.getScreenCTM());return [p.x,p.y]}',[x,y])
  def drag(p,q):
   page.mouse.move(*screen(*p));page.mouse.down();page.mouse.move(*screen(*q),steps=8);page.mouse.up()
  drag((274,158),(240,120));assert loc('#angle').input_value()=='0' # pin is not the handle
  drag((310,158),(184+126/math.sqrt(2),158-126/math.sqrt(2)))
  assert abs(float(loc('#angle').input_value())-45)<=.5
  loc('.mix-presets [data-angle="90"]').click();assert loc('#angle').input_value()=='90'
  assert '−1' in loc('#mix-b').text_content() and float(loc('#mix-tip').get_attribute('cy'))>76
  loc('#mix-angle').press('Home');assert loc('#angle').input_value()=='-45'
  loc('.mix-presets [data-angle="45"]').click();assert loc('#cross').inner_text()=='0'
  assert abs(float(loc('#mix-tip').get_attribute('cy'))-76)<1e-7
  # Paragraph -> exact object -> change angle -> return to that same sentence and frame.
  for key,angle,slider,note,read in [('pin',45,'angle','return-pin','(2, 0)'),('mix',22.5,'mix-angle','return-mix','0.707')]:
   trigger=loc(f'.intext[data-angle="{angle}"]');trigger.press('Enter')
   assert loc('#'+slider).evaluate('n=>n===document.activeElement')
   assert read in loc('#'+note).inner_text() and loc('.return-note:visible').count()==1
   loc('#'+slider).press('End')
   assert '复现' in loc('#'+note+' button').inner_text()
   if key=='mix':
    assert '−1' in loc('#'+note).inner_text()
    if w==320:loc('#mix-figure').screenshot(path=str(out/'figure-reading-320.png'))
   loc('#'+note+' button').press('Enter')
   assert trigger.evaluate('e=>e===document.activeElement') and loc('#angle').input_value()==str(angle)
   assert loc('#mix-angle').input_value()==str(angle) and loc('.return-note:visible').count()==0
   assert loc('[data-part=pin]').get_attribute('cx')=='274'
  loc('.mix-presets [data-angle="45"]').click()
  loc('#mix-figure').screenshot(path=str(out/f'mix-{w}.png'))
  loc('.witness').screenshot(path=str(out/f'wrong-locations-{w}.png'))
  assert len(set(loc('.witness svg circle,.witness svg rect,.witness svg path[fill="#266773"]').evaluate_all("es=>es.map(e=>e.getBBox().y)")))==3
  if w==1366:page.pdf(path=str(out/'frame.pdf'),prefer_css_page_size=True)
  assert not errs,errs;ctx.close()
 ctx=b.new_context(java_script_enabled=False,offline=True,viewport={'width':320,'height':700});page=ctx.new_page()
 page.goto((root/'quadratic-frame-essay.html').as_uri());assert page.locator('.snapshot:visible').count()==1 and page.locator('.snap svg:visible').count()==2
 ctx.close();b.close()
print('PASS: offline browser and static fallback; evidence:',out)
