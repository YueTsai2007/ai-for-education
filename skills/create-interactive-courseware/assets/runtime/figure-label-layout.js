// Optional offline annotation helper. Screen-space geometry only: never edits a model.
// Include this trusted script once before author figure code. No external dependencies.
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.CourseLabels = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  const EPS = 1e-7; // CSS px; contact tolerance, NOT a pedagogical clearance.
  const finite = (n, name) => {
    if (!Number.isFinite(n)) throw new TypeError(name + " must be finite");
    return n;
  };
  const positive = (n, name) => {
    finite(n, name);
    if (n <= 0) throw new RangeError(name + " must be positive");
    return n;
  };
  const nonnegative = (n, name) => {
    finite(n, name);
    if (n < 0) throw new RangeError(name + " must not be negative");
    return n;
  };
  const identifier = (s, name) => {
    if (typeof s !== "string" || !s.trim()) throw new TypeError(name + " must be a nonempty string");
    return s;
  };
  const point = (p, name = "point") => ({
    x: finite(p.x, name + ".x"), y: finite(p.y, name + ".y")
  });
  const box = (b, name = "box") => ({
    x: finite(b.x, name + ".x"), y: finite(b.y, name + ".y"),
    width: positive(b.width, name + ".width"), height: positive(b.height, name + ".height")
  });
  const r = b => b.x + b.width, bot = b => b.y + b.height;
  const expand = (b, pad) => ({x:b.x-pad, y:b.y-pad, width:b.width+2*pad, height:b.height+2*pad});
  const inside = (p,b) => p.x >= b.x-EPS && p.x <= r(b)+EPS && p.y >= b.y-EPS && p.y <= bot(b)+EPS;
  const containsBox = (b,c) => c.x >= b.x-EPS && c.y >= b.y-EPS && r(c) <= r(b)+EPS && bot(c) <= bot(b)+EPS;
  const boxesHit = (a,b) =>
    Math.min(r(a),r(b))-Math.max(a.x,b.x)>EPS && Math.min(bot(a),bot(b))-Math.max(a.y,b.y)>EPS;
  const same = (a,b) => Math.hypot(a.x-b.x,a.y-b.y)<=EPS;
  const sub = (a,b) => ({x:a.x-b.x,y:a.y-b.y});
  const cross = (a,b) => a.x*b.y-a.y*b.x;
  const clamp = (v,a,b) => Math.max(a,Math.min(b,v));
  const along = (a,b,t) => ({x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t});

  // Liang–Barsky clip against a closed axis-aligned screen rectangle. This tests the
  // entire finite segment, not merely its endpoints or its (usually larger) AABB.
  function clip(a,b,c) {
    const d=sub(b,a);
    let lo=0, hi=1;
    for (const [p,v] of [[-d.x,a.x-c.x],[d.x,r(c)-a.x],[-d.y,a.y-c.y],[d.y,bot(c)-a.y]]) {
      if (Math.abs(p)<=EPS) { if (v < -EPS) return null; continue; }
      const t=v/p;
      if (p<0) lo=Math.max(lo,t); else hi=Math.min(hi,t);
      if (hi < lo-EPS) return null;
    }
    return [clamp(lo,0,1),clamp(hi,0,1)];
  }
  function lineHitsBox(a,b,c,pad=0) {
    return !!clip(point(a),point(b),expand(box(c),nonnegative(pad,"padding")));
  }
  // Distinguish an isolated point of contact from positive-length overlap.
  // Segment intersection is geometric only: no implication about connectivity.
  function intersection(a,b,c,d) {
    const u=sub(b,a), v=sub(d,c), w=sub(c,a);
    const ul=Math.hypot(u.x,u.y), vl=Math.hypot(v.x,v.y);
    if (ul<=EPS && vl<=EPS) return same(a,c)?{kind:"point",point:a}:{kind:"none"};
    const on=(p,s,e)=>{
      const f=sub(e,s), n=Math.hypot(f.x,f.y);
      return n<=EPS?same(p,s):Math.abs(cross(sub(p,s),f))/n<=EPS &&
        p.x>=Math.min(s.x,e.x)-EPS && p.x<=Math.max(s.x,e.x)+EPS &&
        p.y>=Math.min(s.y,e.y)-EPS && p.y<=Math.max(s.y,e.y)+EPS;
    };
    if (ul<=EPS) return on(a,c,d)?{kind:"point",point:a}:{kind:"none"};
    if (vl<=EPS) return on(c,a,b)?{kind:"point",point:c}:{kind:"none"};
    const den=cross(u,v);
    if (Math.abs(den) <= EPS*Math.max(ul,vl)) {
      if (Math.abs(cross(w,u))/ul>EPS) return {kind:"none"};
      const dim=Math.abs(u.x)>=Math.abs(u.y)?"x":"y";
      const t0=(c[dim]-a[dim])/u[dim], t1=(d[dim]-a[dim])/u[dim];
      const lo=Math.max(0,Math.min(t0,t1)), hi=Math.min(1,Math.max(t0,t1));
      if ((hi-lo)*ul < -EPS) return {kind:"none"};
      if ((hi-lo)*ul <= EPS) return {kind:"point",point:along(a,b,clamp((lo+hi)/2,0,1))};
      return {kind:"overlap"};
    }
    const t=cross(w,v)/den, s=cross(w,u)/den;
    if (t*ul< -EPS || (t-1)*ul>EPS || s*vl< -EPS || (s-1)*vl>EPS) return {kind:"none"};
    return {kind:"point",point:along(a,b,clamp(t,0,1))};
  }
  function segmentIntersection(a,b,c,d) {
    return intersection(point(a),point(b),point(c),point(d));
  }
  const endpointIds = (s,p) => [same(s.a,p)?s.anchorA:null,same(s.b,p)?s.anchorB:null].filter(Boolean);
  function pointSegmentDistance(p,a,b) {
    const u=sub(b,a), q=sub(p,a), n=u.x*u.x+u.y*u.y;
    const t=n<=EPS*EPS?0:clamp((q.x*u.x+q.y*u.y)/n,0,1);
    const nearest=along(a,b,t);return Math.hypot(p.x-nearest.x,p.y-nearest.y);
  }
  function segmentsConflict(a,b,gap=0) {
    const hit=intersection(a.a,a.b,b.a,b.b);
    if (hit.kind==="none") {
      const clearance=gap+(a.strokeWidth+b.strokeWidth)/2;
      if(clearance<=0)return false;
      const dist=Math.min(pointSegmentDistance(a.a,b.a,b.b),pointSegmentDistance(a.b,b.a,b.b),
        pointSegmentDistance(b.a,a.a,a.b),pointSegmentDistance(b.b,a.a,a.b));
      return dist<clearance-EPS;
    }
    // The same semantic anchor must be named on BOTH touching endpoints.
    // Collinear overlap or different IDs never gain an exemption.
    if (hit.kind==="point" && endpointIds(a,hit.point).some(id=>endpointIds(b,hit.point).includes(id))) return false;
    return true;
  }
  function segment(s) {
    const v={a:point(s.a),b:point(s.b),anchorA:s.anchorA==null?null:identifier(s.anchorA,"anchorA"),
      anchorB:s.anchorB==null?null:identifier(s.anchorB,"anchorB"),
      strokeWidth:nonnegative(s.strokeWidth??0,"strokeWidth")};
    if (same(v.a,v.b)) throw new RangeError("Protected/leader segments must have nonzero length; use a rectangle for a point obstacle");
    return v;
  }
  function leaderConflict(a,b,gap=0) { return segmentsConflict(segment(a),segment(b),nonnegative(gap,"leader gap")); }
  // Optional rigid transforms for a browser author; getScreenCTM includes the SVG
  // viewBox, ancestor SVG transforms, and the browser's viewport transform.
  function mapSvgPoint(element, p, inverse=false) {
    const m=element.getScreenCTM();
    if (!m) throw new Error("SVG element must be mounted and rendered");
    const a=inverse ? m.inverse() : m;
    const q=point(p);
    return point({x:a.a*q.x+a.c*q.y+a.e, y:a.b*q.x+a.d*q.y+a.f},"mapped point");
  }
  async function measureBox(element) {
    if (!element?.isConnected) throw new Error("Measure a mounted element");
    const fonts=element.ownerDocument.fonts;
    if (fonts?.ready) await fonts.ready;
    const b=element.getBoundingClientRect(); // CSS viewport px for HTML AND SVG text.
    return box(b,"measured text"); // display:none / unavailable glyph geometry is not a successful measurement.
  }

  const isArray = (a,name) => { if (!Array.isArray(a)) throw new TypeError(name+" must be an array"); return a; };
  const cmp=(a,b)=>a<b?-1:a>b?1:0; // locale-independent, deterministic ID order.
  // Ordered candidates, offsets relative to the anchor. Authored choices can override
  // both the offset and routing style. No arbitrary auto-scaling of font or geometry.
  function defaults(w,h,pad) {
    return [
      ["NE",pad,-pad-h], ["NW",-pad-w,-pad-h], ["SE",pad,pad], ["SW",-pad-w,pad],
      ["E",pad,-h/2], ["W",-pad-w,-h/2], ["N",-w/2,-pad-h], ["S",-w/2,pad]
    ].map(([key,dx,dy])=>({key,dx,dy,route:"straight"}));
  }
  function variants(raw,w,h,gap) {
    const out=raw==null?defaults(w,h,gap+8):isArray(raw,"candidates").map(v=>{
      const route=v.route??"straight";
      if (!["straight","hv","vh","none"].includes(route)) throw new RangeError("Unknown leader route");
      return {key:identifier(v.key,"candidate key"),dx:finite(v.dx,"dx"),dy:finite(v.dy,"dy"),route};
    });
    if (out.length>128 || new Set(out.map(v=>v.key)).size!==out.length)
      throw new RangeError("Provide at most 128 candidates with unique keys");
    return out;
  }
  function pathFor(a,b,c,anchorId,strokeWidth) {
    if(c.route==="none") return [];
    const q={x:clamp(a.x,b.x,r(b)),y:clamp(a.y,b.y,bot(b))};
    const ps=[a];
    if(c.route==="hv") ps.push({x:q.x,y:a.y});
    if(c.route==="vh") ps.push({x:a.x,y:q.y});
    ps.push(q);
    const unique=ps.filter((p,i)=>i===0 || !same(p,ps[i-1]));
    return unique.slice(1).map((p,i)=>({a:unique[i],b:p,anchorA:i===0?anchorId:null,anchorB:null,strokeWidth}));
  }
  function normalise(input) {
    const gap=nonnegative(input.gap??3,"gap"),leaderWidth=nonnegative(input.leaderWidth??1,"leaderWidth");
    const bounds=box(input.bounds,"bounds");
    const rects=isArray(input.rects??[],"rects").map(o=>({
      id:identifier(o.id,"rect ID"),rect:box(o.rect,"protected rect"),anchorId:o.anchorId==null?null:identifier(o.anchorId,"rect anchor ID")
    }));
    const segs=isArray(input.segments??[],"segments").map(o=>({id:identifier(o.id,"segment ID"),...segment(o)}));
    const pids=[...rects,...segs].map(o=>o.id);
    if(new Set(pids).size!==pids.length) throw new RangeError("Protected IDs must be unique");
    rects.sort((a,b)=>cmp(a.id,b.id)); segs.sort((a,b)=>cmp(a.id,b.id));
    const labels=isArray(input.labels??[],"labels").map(l=>{
      const id=identifier(l.id,"label ID"), text=identifier(l.text,"label text");
      const width=positive(l.width,"label width"),height=positive(l.height,"label height");
      if (l.required!=null&&typeof l.required!=="boolean") throw new TypeError("required must be boolean");
      let legend=null;
      if(l.legend!=null) {
        const z=l.legend;
        if(!Number.isSafeInteger(z.number)||z.number<=0) throw new RangeError("Legend number must be a positive integer");
        const w=positive(z.width,"legend number width"),h=positive(z.height,"legend number height");
        legend={number:z.number,width:w,height:h,candidates:variants(z.candidates,w,h,gap)};
      }
      return {id,text,width,height,anchor:point(l.anchor,"label anchor"),anchorId:identifier(l.anchorId??id,"anchor ID"),
        priority:finite(l.priority??0,"priority"),required:l.required!==false,
        candidates:variants(l.candidates,width,height,gap),previousKey:l.previousKey??null,legend};
    });
    if(new Set(labels.map(l=>l.id)).size!==labels.length) throw new RangeError("Label IDs must be unique");
    const ns=labels.flatMap(l=>l.legend?[l.legend.number]:[]);
    if(new Set(ns).size!==ns.length) throw new RangeError("Legend numbers must be unique");
    labels.sort((a,b)=>Number(b.required)-Number(a.required)||b.priority-a.priority||cmp(a.id,b.id));
    // Repeated semantic anchor IDs must actually refer to the same screen point.
    const anchors=new Map();
    function nameAnchor(id,p) {
      if(id==null)return;
      if(anchors.has(id)&&!same(anchors.get(id),p)) throw new RangeError("Inconsistent position for anchor "+id);
      anchors.set(id,p);
    }
    for(const l of labels) nameAnchor(l.anchorId,l.anchor);
    for(const s of segs){nameAnchor(s.anchorA,s.a);nameAnchor(s.anchorB,s.b);}
    return {gap,leaderWidth,bounds,rects,segs,labels};
  }
  function placeLabels(input) {
    const {gap,leaderWidth,bounds,rects,segs,labels}=normalise(input);
    const placements=[], legend=[], placed=[];
    const anchorObstacles = labels.map(l=>({id:l.id,anchorId:l.anchorId,p:l.anchor}));
    function choose(l,mode) {
      const m=mode==="label"?l:l.legend;
      const cs=m.candidates.slice();
      if(mode==="label"&&l.previousKey!=null) cs.sort((a,b)=>Number(b.key===l.previousKey)-Number(a.key===l.previousKey));
      const failures=new Set();
      for(const c of cs) {
        const b={x:l.anchor.x+c.dx,y:l.anchor.y+c.dy,width:m.width,height:m.height};
        const fail=reason=>{failures.add(reason);return false;};
        // Closed bounds; exact gap to another rectangle is valid, overlap isn't.
        if(!containsBox(bounds,b)) {fail("bounds");continue;}
        const padded=expand(b,gap);
        if(anchorObstacles.some(o=>inside(o.p,padded))) {fail("covers-anchor");continue;}
        if(rects.some(o=>boxesHit(padded,o.rect))) {fail("protected-rect");continue;}
        if(segs.some(s=>clip(s.a,s.b,expand(b,gap+s.strokeWidth/2)))) {fail("protected-line");continue;}
        if(placed.some(q=>boxesHit(padded,q.box))) {fail("label-overlap");continue;}
        if(placed.some(q=>q.leader.some(s=>clip(s.a,s.b,expand(b,gap+s.strokeWidth/2))))) {fail("prior-leader-through-label");continue;}
        const leader=pathFor(l.anchor,b,c,l.anchorId,leaderWidth);
        // A route="none" candidate is an explicit author choice; never remove an
        // automatically-required leader merely to fit. Legends always have a route.
        if (mode==="legend"&&c.route==="none") {fail("legend-needs-leader");continue;}
        if(leader.some((s,i)=>{
          const hit=clip(s.a,s.b,b);
          return !!hit && !(i===leader.length-1&&Math.abs(1-hit[0])*Math.hypot(s.b.x-s.a.x,s.b.y-s.a.y)<=EPS);
        })) {fail("own-leader-through-label");continue;}
        if(leader.some(s=>!containsBox(bounds,{x:Math.min(s.a.x,s.b.x),y:Math.min(s.a.y,s.b.y),width:Math.abs(s.a.x-s.b.x),height:Math.abs(s.a.y-s.b.y)}))) {fail("leader-bounds");continue;}
        if(leader.some(s=>placed.some(q=>clip(s.a,s.b,expand(q.box,gap+s.strokeWidth/2))))) {fail("leader-through-label");continue;}
        if(leader.some(s=>segs.some(o=>segmentsConflict(s,o,gap)))) {fail("leader-crosses-protected-line");continue;}
        if(leader.some(s=>anchorObstacles.some(o=>{
          if(o.anchorId===s.anchorA&&same(o.p,s.a)) return false;
          const pad=gap+s.strokeWidth/2+EPS;
          return !!clip(s.a,s.b,{x:o.p.x-pad,y:o.p.y-pad,width:2*pad,height:2*pad});
        }))) {fail("leader-through-anchor");continue;}
        if(leader.some(s=>placed.some(q=>q.leader.some(t=>segmentsConflict(s,t,gap))))) {fail("leader-crosses-leader");continue;}
        // A leader may leave only its explicitly associated rectangle on the first
        // segment, if starting inside the expanded box. It must exit that box,
        // and the rest of the path may not re-enter it.
        if(leader.some((s,i)=>rects.some(o=>{
          const p=expand(o.rect,gap+s.strokeWidth/2), hit=clip(s.a,s.b,p);
          return !!hit && !(i===0 && o.anchorId===l.anchorId && inside(s.a,p) && hit[0]<=EPS && !inside(s.b,p));
        }))) {fail("leader-through-protected-rect");continue;}
        return {ok:true,candidate:c.key,box:b,leader};
      }
      return {ok:false,reasons:cs.length?[...failures].sort():["no-candidates"]};
    }
    for(const l of labels){
      const q=choose(l,"label");
      if(q.ok){
        const out={id:l.id,text:l.text,status:"label",required:l.required,anchor:l.anchor,anchorId:l.anchorId,...q};
        delete out.ok; placements.push(out); placed.push(out); continue;
      }
      const f=l.legend?choose(l,"legend"):null;
      if(f?.ok){
        const out={id:l.id,text:l.text,status:"legend",required:l.required,anchor:l.anchor,anchorId:l.anchorId,
          number:l.legend.number,reasons:q.reasons,...f};
        delete out.ok; placements.push(out); placed.push(out);
        legend.push({id:l.id,number:l.legend.number,text:l.text}); continue;
      }
      // Retain the full source text, anchor and diagnostic even for optional labels.
      // The caller must show this as unresolved (NOT a successfully numbered mark).
      placements.push({id:l.id,text:l.text,status:"unresolved",required:l.required,anchor:l.anchor,anchorId:l.anchorId,
        reasons:q.reasons,legendReasons:f?.reasons??null});
    }
    return {placements,legend:legend.sort((a,b)=>a.number-b.number),
      unresolved:placements.filter(p=>p.status==="unresolved"),
      complete:placements.every(p=>p.status!=="unresolved")};
  }

  return Object.freeze({placeLabels,segmentIntersection,lineHitsBox,leaderConflict,measureBox,mapSvgPoint});
});
