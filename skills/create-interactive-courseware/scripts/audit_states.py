"""Named visual regression states for trusted local courseware; no network or hosted assets."""
import hashlib
import json
import math
import os
import platform
import re
from pathlib import Path

SCHEMA = 1
DEFAULT_VIEWS = [(1366, 768), (390, 844), (320, 720), (844, 390)]
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")
OPS = {"click", "press", "fill", "range", "route", "visible", "hidden", "contains", "value"}
ASSERTS = {"visible", "hidden", "contains", "value"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_plan(path):
    plan = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(plan, dict) or plan.get("version") != 1:
        raise ValueError("expected plan.version=1")
    states = plan.get("states")
    if not isinstance(states, list) or not states:
        raise ValueError("states must be a nonempty array")
    ids = set()
    for state in states:
        if not isinstance(state, dict):
            raise ValueError("state must be an object")
        name = state.get("name", "")
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in ids:
            raise ValueError(f"unsafe or duplicate state: {name!r}")
        ids.add(name)
        if not isinstance(state.get("page"), str) or not NAME.fullmatch(state["page"]):
            raise ValueError(f"{name}: page must be a slide ID")
        if state.get("media","screen") not in ("screen","print") or state.get("motion","normal") not in ("normal","reduce"):
            raise ValueError(f"{name}: invalid media or motion")
        steps = state.get("steps", [])
        if not isinstance(steps, list):
            raise ValueError(f"{name}: steps must be a list")
        for step in steps:
            if not isinstance(step, dict) or step.get("op") not in OPS:
                raise ValueError(f"{name}: unknown step {step!r}")
            op = step["op"]
            if op != "route" and not isinstance(step.get("selector"), str):
                raise ValueError(f"{name}: {op} needs selector")
            if op in {"route", "press", "fill", "range", "contains", "value"} and not isinstance(step.get("value"), str):
                raise ValueError(f"{name}: {op} needs a string value")
            if op == "route" and not NAME.fullmatch(step["value"]):
                raise ValueError(f"{name}: route needs a slide ID")
        if not any(s["op"] in ASSERTS for s in steps):
            raise ValueError(f"{name}: include an observable assertion")
    return states


def viewports(values):
    if not values:
        return DEFAULT_VIEWS
    views = []
    for v in values:
        if not re.fullmatch(r"[1-9]\d{1,3}x[1-9]\d{1,3}", v):
            raise ValueError("viewport must be WIDTHxHEIGHT (e.g. 390x844)")
        w,h = map(int,v.split("x"))
        if w > 4096 or h > 4096:
            raise ValueError("viewport too large")
        if (w,h) not in views:
            views.append((w,h))
    return views


# SVGAnchorElement does not expose the HTMLAnchorElement.hash string.
# getAttribute preserves encoded fragment text; exactly one decode resolves the DOM id.
ANCHOR_CHECK = """() => {
 const out=[];
 for(const a of document.querySelectorAll('a')){
   const raw=a.getAttribute('href')??a.getAttributeNS('http://www.w3.org/1999/xlink','href')??a.getAttribute('xlink:href');
   if(!raw||!raw.startsWith('#')||raw==='#')continue;
   let id;try{id=decodeURIComponent(raw.slice(1))}catch{out.push('bad-anchor: '+raw);continue}
   if(!document.getElementById(id))out.push('missing-anchor: #'+id);
 }
 return [...new Set(out)]
}"""


# Check actual rendered geometry only. Authors may flag adjacent labels that must
# not overlap, and text/controls that must be unobscured at their central point.
GEOMETRY = """root => {
 const out=[], box=e=>e.getBoundingClientRect(), visible=e=>{
  const r=box(e),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&+s.opacity!==0};
 const tag=e=>e.id||e.getAttribute('aria-label')||e.tagName, issue=(type,e)=>out.push(type+': '+tag(e));
 for(const e of root.querySelectorAll('merror,.katex-error,mjx-merror,[data-mjx-error]'))issue('formula-error',e);
 if(document.documentElement.scrollWidth>innerWidth+2)out.push('viewport-overflow');
 for(const e of root.querySelectorAll('[data-qa-readable],.katex-display,math[display="block"],.eq')){
  if(!visible(e))continue;
  let r=box(e);
  const style=getComputedStyle(e);
  if((e.scrollWidth>e.clientWidth+2&&/(hidden|clip)/.test(style.overflowX))||
     (e.scrollHeight>e.clientHeight+2&&/(hidden|clip)/.test(style.overflowY)))issue('clipped-formula/text',e);
  let checkX=true,checkY=true;
  for(let p=e.parentElement;p&&p!==document.documentElement&&(checkX||checkY);p=p.parentElement){
   let s=getComputedStyle(p),b=box(p);
   if(/scroll|auto/.test(s.overflowX))checkX=false;
   if(/scroll|auto/.test(s.overflowY))checkY=false;
   if((checkX&&/hidden|clip/.test(s.overflowX)&&(r.left<b.left-2||r.right>b.right+2))||
      (checkY&&/hidden|clip/.test(s.overflowY)&&(r.top<b.top-2||r.bottom>b.bottom+2))){issue('clipped-by-parent',e);break}
  }
 }
 const groups=new Map(); for(const e of root.querySelectorAll('[data-qa-label]')){
  if(!visible(e))continue;const k=e.getAttribute('data-qa-label');if(!groups.has(k))groups.set(k,[]);
  for(const other of groups.get(k)){const a=box(e),b=box(other);
   if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2)
    out.push('overlapping-labels: '+tag(e)+' & '+tag(other))}groups.get(k).push(e);
 }
 if(!matchMedia('print').matches)for(const e of root.querySelectorAll('[data-qa-hit]')){
  if(!visible(e))continue;const b=box(e),x=(b.left+b.right)/2,y=(b.top+b.bottom)/2;
  if(x>=0&&x<innerWidth&&y>=0&&y<innerHeight&&!e.contains(document.elementFromPoint(x,y)))issue('occluded',e)
 }
 return [...new Set(out)]
}"""


def compare_png(actual, previous):
    from PIL import Image, ImageChops
    with Image.open(actual) as a, Image.open(previous) as b:
        if a.size != b.size:
            return 1.0
        rgb = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
        r,g,b = rgb.split()
        histogram = ImageChops.lighter(ImageChops.lighter(r,g),b).histogram()
        return 1-histogram[0]/(a.width*a.height)


def run_step(page, step):
    from playwright.sync_api import expect
    op, value = step["op"], step.get("value")
    if op == "route":
        page.evaluate("id => {location.hash=id}", value)
        expect(page.locator("[id="+json.dumps(value)+"].active")).to_be_visible(timeout=2500)
        return
    el = page.locator(step["selector"])
    expect(el).to_have_count(1, timeout=2500) # even hidden assertions must identify a real element
    if op == "click": el.click()
    elif op == "press": el.press(value)
    elif op == "fill": el.fill(value)
    elif op == "range":
        el.evaluate("""(e,val)=>{if(e.type!=='range')throw Error('not a range input');
          const next=val==='max'?e.max:val==='min'?e.min:val;
          if(next===''||!Number.isFinite(+next))throw Error('invalid range value');
          e.value=next; e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));}""", value)
    elif op == "visible": expect(el).to_be_visible(timeout=2500)
    elif op == "hidden": expect(el).to_be_hidden(timeout=2500)
    elif op == "contains": expect(el).to_be_visible(timeout=2500); expect(el).to_contain_text(value,use_inner_text=True,timeout=2500)
    elif op == "value": expect(el).to_have_value(value,timeout=2500)


def host_signature(browser,page):
    # Font metrics catch common fallback-font changes; use a pinned runner/container
    # for baselines. Explicit runner ID can include a font bundle / container digest.
    metrics = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('2d');
      return ['sans-serif','serif','monospace'].map(f=>{c.font='24px '+f;
        return c.measureText('电气 Σ∫x²–88 Wg').width})}""")
    return {"browser":browser.version,"os":platform.system(),"arch":platform.machine(),
            "locale":"en-US","tz":"UTC","dpr":1,"fontsProbe":metrics,
            "runner":os.environ.get("COURSEWARE_QA_ENV","")}


def capture(browser, source, state, width, height, destination):
    from playwright.sync_api import expect
    problems=[]
    ctx=browser.new_context(offline=True,viewport={"width":width,"height":height},device_scale_factor=1,
        locale="en-US",timezone_id="UTC",reduced_motion="reduce" if state.get("motion")=="reduce" else "no-preference",
        service_workers="block",accept_downloads=False)
    page=ctx.new_page(); page.set_default_timeout(3000)
    url=source.resolve().as_uri()
    def network(r):
        if r.url.split("#")[0]!=url and not r.url.startswith(("data:","blob:","about:")):
            problems.append("external-resource: "+r.url[:180])
    page.on("request",network);page.on("pageerror",lambda e:problems.append("JS: "+str(e)[:400]))
    page.on("console", lambda m: problems.append("console: "+m.text[:300]) if m.type=="error" else None)
    info=None; active=None
    try:
        page.goto(url+"#"+state["page"],wait_until="load")
        page.wait_for_function("() => !window.Reveal || (typeof deck !== 'undefined' && deck && deck.isReady())")
        expect(page.locator("[id="+json.dumps(state["page"])+"].active")).to_be_visible(timeout=3000)
        page.evaluate("document.fonts.ready")
        info=host_signature(browser,page)
        if state.get("media")=="print":
            page.emulate_media(media="print")
            page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        if state.get("motion")=="reduce":
            assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"), "reduced media mismatch"
        for step in state["steps"]: run_step(page,step)
        isprint=state.get("media")=="print"
        scope=page.locator("body" if isprint else ".slides > section.active")
        active=page.locator(".slides > section.active").get_attribute("id")
        # Wait for fonts and layout; screenshot cancels CSS transitions, not arbitrary JS.
        page.evaluate("document.fonts.ready");page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        page.evaluate("""async()=>{const a=document.getAnimations().filter(x=>{
          const t=x.effect?.getComputedTiming();return t && Number.isFinite(t.endTime) && t.endTime<=800});
          await Promise.race([Promise.allSettled(a.map(x=>x.finished)),new Promise(r=>setTimeout(r,850))])}""")
        problems.extend(page.evaluate(ANCHOR_CHECK))
        problems.extend(scope.evaluate(GEOMETRY))
        if isprint:
            # Chromium's native paginated output; CSS-media viewport PNG isn't a page-by-page PDF test.
            page.pdf(path=str(destination.with_suffix(".pdf")),print_background=True,prefer_css_page_size=True)
    except Exception as exc:
        problems.append(str(exc)[:900])
    finally:
        try: page.screenshot(path=str(destination), animations="disabled",caret="hide",timeout=5000)
        except Exception as exc: problems.append("screenshot: "+str(exc)[:250])
        ctx.close()
    return {"state":state["name"],"active":active,"viewport":[width,height],"png":destination.name,
            "environment":info,"errors":problems}


def run(browser, source, plan, evidence, views, baseline=None, threshold=0.0):
    states=read_plan(plan)
    if not math.isfinite(threshold) or not 0<=threshold<=1:
        raise ValueError("max diff must be a fraction 0..1")
    if baseline and baseline.resolve()==evidence.resolve(): raise ValueError("baseline and evidence must differ")
    evidence.mkdir(parents=True,exist_ok=True)
    base=json.loads((baseline/"report.json").read_text(encoding="utf8")) if baseline else {}
    report={"schema":SCHEMA,"source":source.name,"sha256":digest(source),"planSha256":digest(plan),
            "runnerSha256":digest(Path(__file__)),"scope":"geometry and stated assertions, not aesthetic scoring",
            "states":[],"errors":[]}
    if baseline and any(report[k]!=base.get(k) for k in ("schema","planSha256","runnerSha256")):
        raise ValueError("baseline plan or audit version differs; capture a new baseline")
    if baseline and (base.get("errors") or not base.get("states") or any(r.get("errors") for r in base["states"])):
        raise ValueError("baseline is incomplete or contains failures")
    for width,height in views:
        for state in states:
            fname=f'{state["name"]}-{width}x{height}.png'
            item=capture(browser,source,state,width,height,evidence/fname)
            if baseline:
                old=next((r for r in base["states"] if r["png"]==fname),None)
                if not old or not item["environment"] or old.get("environment")!=item["environment"]:
                    item["errors"].append("incomparable baseline: missing state or environment changed")
                elif (baseline/fname).is_file() and (evidence/fname).is_file():
                    diff=compare_png(evidence/fname,baseline/fname);item["pixelDiffFraction"]=diff
                    if diff>threshold: item["errors"].append(f"pixel delta {diff:.5%} exceeds {threshold:.5%}; inspect change")
                else: item["errors"].append("missing PNG in run or baseline")
            report["states"].append(item)
            print(fname, item["errors"][:2] or "PASS",flush=True)
    failed=any(r["errors"] for r in report["states"])
    report["status"]="failed" if failed else "passed"
    (evidence/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return int(failed)


def record_unavailable(source, plan, evidence, message):
    # A launch failure is useful evidence, never an empty green run.
    evidence.mkdir(parents=True, exist_ok=True)
    report = {"schema": SCHEMA, "source": source.name, "sha256": digest(source),
              "planSha256": digest(plan), "runnerSha256": digest(Path(__file__)),
              "status": "blocked-before-capture", "states": [], "errors": [str(message)[:1300]]}
    (evidence/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
