// Optional executable DOM regression. Not a substitute for visual browser QA.
const assert = require("node:assert/strict"), fs = require("node:fs");
const {JSDOM, VirtualConsole} = require("jsdom");
const errors = [], vc = new VirtualConsole(); vc.on("jsdomError", e => errors.push(e.message));
const dom = new JSDOM(fs.readFileSync(process.argv[2],"utf8"), {
  url:"https://lesson.invalid/#eq-area", runScripts:"dangerously", pretendToBeVisual:true, virtualConsole:vc,
  beforeParse(w) {
    w.matchMedia = () => ({matches:true, addListener(){}, addEventListener(){}});
    w.Element.prototype.scrollIntoView = function(){this.dataset.didScroll="yes"};
    // jsdom 26 does not implement computed style for MathML; Reveal traverses
    // all slide descendants to hide assistive nodes. No layout claims here.
    const computed = w.getComputedStyle.bind(w);
    w.getComputedStyle = (el,...args) => el.namespaceURI === "http://www.w3.org/1998/Math/MathML"
      ? computed(w.document.documentElement) : computed(el,...args);
    w.ResizeObserver = class {observe(){} unobserve(){} disconnect(){}};
  },
});
(async()=>{
  const w=dom.window, d=w.document, q=s=>d.querySelector(s);
  // Reflect asynchronous Reveal startup and tab history, without image/layout claims.
  await new Promise(r=>setTimeout(r,250));
  const active=()=>q("main .slides > section.active")?.id;
  assert.equal(active(),"circle");
  assert(q("#circle details").open); assert.equal(d.activeElement.id,"eq-area");
  assert.equal(q("#eq-area").dataset.didScroll,"yes");
  const native=q("button[data-math-term]"), math=q("[data-course-hit]");
  let object=q("[data-math-object=radius]");
  assert(object,"model mounted object");
  native.click();
  assert(object.classList.contains("course-math-active")); assert(math.classList.contains("course-math-active"));
  assert.equal(native.getAttribute("aria-pressed"),"true");
  assert.match(q("[data-math-status]").textContent,/圆心/);
  const original=object;
  w.mathFixtureRepaint();
  await new Promise(r=>setTimeout(r,0));
  object=q("[data-math-object=radius]");
  assert.notEqual(object,original,"object was replaced");
  assert(object.classList.contains("course-math-active"),"replacement retained highlight");
  assert.equal(native.getAttribute("aria-pressed"),"true");
  // New hotspot and controls use delegation rather than listeners captured at mount.
  const mathClone=math.cloneNode(true);
  mathClone.classList.remove("course-math-active");
  math.replaceWith(mathClone);
  await new Promise(r=>setTimeout(r,0));
  assert(mathClone.classList.contains("course-math-active"));
  assert(mathClone.hasAttribute("data-no-advance"));
  mathClone.dispatchEvent(new w.MouseEvent("click",{bubbles:true}));
  assert(!object.classList.contains("course-math-active")); assert.equal(native.getAttribute("aria-pressed"),"false");
  q('a[href="#start"]').click();
  assert.equal(active(),"start");
  assert.equal(q("#answer").open,false);
  assert.match(q("#course-page-announcement").textContent,/看图猜方向/);
  if(w.Reveal){
    const duplicate=q(".reveal > .aria-status");
    assert(duplicate && duplicate.hidden);
    assert.equal(duplicate.getAttribute("aria-hidden"),"true");
    assert.equal(duplicate.getAttribute("aria-live"),"off");
  }
  const live=[...d.querySelectorAll('[aria-live]:not([aria-live=off]),[role=status],[role=alert]')]
    .filter(n=>!n.closest('[hidden],[aria-hidden=true],details:not([open])'));
  assert(live.every(n=>!n.textContent.includes("SECRET-ANSWER")),"closed answer was announced");
  q("#to-eq").click();assert.equal(active(),"circle");assert.equal(w.location.hash,"#eq-area");
  await new Promise(r=>{w.addEventListener("popstate",r,{once:true});w.history.back()});assert.equal(active(),"start");
  await new Promise(r=>{w.addEventListener("popstate",r,{once:true});w.history.forward()});assert.equal(w.location.hash,"#eq-area");assert.equal(active(),"circle");
  // Model a short last slide: 420px into a 700px document with a 500px
  // viewport. The browser clamps its requested scrollTop of 420 to 200.
  // jsdom has no layout, so explicitly model viewport-relative page tops
  // and dispatch the asynchronous scroll notifications that used to be lost.
  const view=q("main");
  let top=0;
  Object.defineProperties(view,{
    scrollTop:{get:()=>top,set:y=>{top=Math.max(0,Math.min(200,y))}},
    clientHeight:{get:()=>500},scrollHeight:{get:()=>700}
  });
  view.getBoundingClientRect=()=>({top:40});
  for(const [id,y] of [["start",0],["circle",420]]){
    const p=d.getElementById(id);
    p.getBoundingClientRect=()=>({top:40+y-top});
    Object.defineProperty(p,"offsetTop",{get:()=>y});
  }
  const scrolled=()=>view.dispatchEvent(new w.Event("scroll"));
  q("#mode").click();assert(d.body.classList.contains("reading"));
  q('a[href="#radius"]').click();assert.equal(w.location.hash,"#radius");assert.equal(d.activeElement.id,"radius");
  assert.equal(top,200);scrolled();assert.equal(active(),"circle","clamped explicit link keeps its owner");
  q("#mode").click();assert(!d.body.classList.contains("reading"));
  assert.equal(active(),"circle","return to presentation keeps the target slide");
  q("#mode").click();
  view.scrollTop=0;scrolled();assert.equal(active(),"start","free scroll away supersedes routed position");
  view.scrollTop=200;scrolled();assert.equal(active(),"circle","last page is reachable by free scrolling");
  view.scrollTop=0;scrolled();q("#mode").click();
  assert.equal(active(),"start","return to presentation follows manual scroll, not a stale hash");
  const old=q("use").getAttribute("href");assert.equal(old,"#circle-shape");
  assert.deepEqual(errors,[]);dom.window.close();console.log("Object links, history, reading and semantic terms: PASS (DOM).");
})().catch(e=>{console.error(e);dom.window.close();process.exitCode=1;});
