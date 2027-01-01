// Optional, original teaching-figure helper. Orthogonal straight wire segments in drawing units.
// Geometry audits declared connectivity; geometry never creates electrical connectivity.
(function (root, factory) {
  const api = factory(); if (typeof module === "object" && module.exports) module.exports = api;
  else root.SchematicFigure = api;
})(typeof globalThis === "object" ? globalThis : this, function () {
  "use strict";
  function fail(s) { throw new Error(s); }
  function requireThat(p,s) { if (!p) fail(s); }
  const GAP_HALF=3, GAP_MARGIN=1, JUNCTION_MARKER=3.5;
  const pair = (a,b) => [a,b].sort().join("|");
  const between = (v,a,b,strict=false) => strict ? v>Math.min(a,b)&&v<Math.max(a,b) : v>=Math.min(a,b)&&v<=Math.max(a,b);
  function compile(model) {
    const anchors=new Map(), coords=new Set(), wires=new Map(), adj=new Map(), degree=new Map(), pins=new Set();
    const id=s=>typeof s==="string" && /^[A-Za-z][A-Za-z0-9_-]*$/.test(s);
    for (const a of model.anchors) {
      requireThat(id(a.id)&&id(a.net)&&!anchors.has(a.id)&&Number.isFinite(a.x)&&Number.isFinite(a.y),"invalid anchor");
      const xy=a.x+","+a.y; requireThat(!coords.has(xy),"coincident anchors: declare one shared node");
      anchors.set(a.id,{...a});coords.add(xy);adj.set(a.id,[]);degree.set(a.id,0);
    }
    const anchor = n=>anchors.get(n)||fail("unknown anchor: "+n);
    const inc=n=>degree.set(n,degree.get(n)+1);
    for (const p of model.pins||[]) {
      const a=anchor(p.at);
      requireThat(id(p.id)&&!pins.has(p.id)&&p.net===a.net,"invalid pin / wrong terminal net: "+p.id);
      inc(a.id); pins.add(p.id);
    }
    for (const w of model.wires) {
      const a=anchor(w.from), b=anchor(w.to);
      requireThat(id(w.id)&&!wires.has(w.id)&&a.id!==b.id,"invalid wire");
      requireThat(a.net===b.net && w.net===a.net,"wire would short distinct nets: "+w.id);
      requireThat(a.x===b.x || a.y===b.y,"use a named bend rather than a diagonal wire");
      wires.set(w.id,{id:w.id,net:a.net,a,b,h:a.y===b.y,gaps:[],overpasses:[]});
      adj.get(a.id).push(b.id);adj.get(b.id).push(a.id);inc(a.id);inc(b.id);
    }
    const xs=new Map();
    for (const x of model.crossings||[]) {
      const k=pair(x.under,x.over);
      requireThat(!xs.has(k)&&x.under!==x.over&&wires.has(x.under)&&wires.has(x.over),"invalid crossing");
      xs.set(k,x);
    }
    const arr=[...wires.values()];
    for (const [i,u] of arr.entries()) for (const v of arr.slice(i+1)) {
      if (u.h===v.h) {
        const [p,q]=u.h?["x","y"]:["y","x"];
        if(u.a[q]===v.a[q]) requireThat(Math.max(Math.min(u.a[p],u.b[p]),Math.min(v.a[p],v.b[p]))>=Math.min(Math.max(u.a[p],u.b[p]),Math.max(v.a[p],v.b[p])),"collinear wires overlap");
        continue;
      }
      const h=u.h?u:v, z=u.h?v:u, x=z.a.x,y=h.a.y;
      if (!between(x,h.a.x,h.b.x)||!between(y,z.a.y,z.b.y)) continue;
      if ([u.a.id,u.b.id].some(n=>n===v.a.id||n===v.b.id)) continue;
      // An apparent T without a shared explicit endpoint is ambiguous even if net names match.
      requireThat(between(x,h.a.x,h.b.x,true)&&between(y,z.a.y,z.b.y,true),"T junction must share an explicit anchor");
      const k=pair(u.id,v.id), mark=xs.get(k); requireThat(mark,"intersection not classified: "+k);
      const under=wires.get(mark.under), over=wires.get(mark.over);
      under.gaps.push(under.h?x:y); over.overpasses.push(over.h?x:y);xs.delete(k);
    }
    requireThat(!xs.size,"declared crossing does not cross");
    // Named points on any conductor must be explicit endpoints there, never ghost pins or ghost junctions.
    for (const a of anchors.values()) for (const w of arr) {
      const [p,q]=w.h?["x","y"]:["y","x"];
      if (a[q]===w.a[q] && between(a[p],w.a[p],w.b[p],true)) fail("unsplit wire at named anchor: "+a.id);
    }
    const seen=new Set(),nets=new Set();
    for (const a of anchors.values()) {
      if (seen.has(a.id)) continue;
      requireThat(!nets.has(a.net),"same net drawn as disconnected islands: "+a.net);
      nets.add(a.net); const stack=[a.id]; while(stack.length) {const n=stack.pop();if(seen.has(n))continue;seen.add(n);stack.push(...adj.get(n));}
    }
    for (const p of model.pins||[]) requireThat(degree.get(p.at)>=2 && (adj.get(p.at).length>0||degree.get(p.at)>1),"dangling terminal: "+p.id);
    const junctions=[...anchors.values()].filter(a=>degree.get(a.id)>=3);
    const distanceToSegment=(node,p,q,lo,hi,constant)=>Math.hypot(
      node[p]-Math.min(Math.max(node[p],lo),hi), node[q]-constant);
    // Markers have area, unlike topological anchors. A neighboring net's dot can
    // fill an insulated crossing gap even when the center is not on the gap.
    const markerClearance=JUNCTION_MARKER+GAP_MARGIN;
    const paths = arr.map(w=>{
      const [p,q]=w.h?["x","y"]:["y","x"], lo=Math.min(w.a[p],w.b[p]), hi=Math.max(w.a[p],w.b[p]);
      const seg=(a,b)=>w.h?'M'+a+' '+w.a[q]+'H'+b:'M'+w.a[q]+' '+a+'V'+b;
      const cs=w.gaps.sort((a,b)=>a-b); let s=lo,d="";
      for(const c of cs) {
        const left=c-GAP_HALF, right=c+GAP_HALF;
        requireThat(left<c&&right>c&&left-s>GAP_MARGIN&&hi-right>GAP_MARGIN,
          "crossing too close for a visible gap");
        // A conductor which is over one wire and under another must remain continuous at the overpass.
        // Collect *all* crossing roles before drawing, so this is independent of wire declaration order.
        requireThat(w.overpasses.every(x=>Math.abs(c-x)>GAP_HALF+GAP_MARGIN),
          "crossing gap would conceal another overpass");
        requireThat(junctions.every(a=>distanceToSegment(a,p,q,left,right,w.a[q])>markerClearance),
          "crossing gap would overlap a junction marker (possibly on another conductor)");
        d+=seg(s,left);s=right;
      }
      return {id:w.id,net:w.net,d:d+seg(s,hi)};
    });
    // Also reject accidental bridges by a nearby dot outside a crossing gap.
    // Checking the full segment (rather than just its visible pieces) is conservative.
    for(const j of junctions) for(const w of arr) {
      if(j.net===w.net)continue;
      const [p,q]=w.h?["x","y"]:["y","x"];
      requireThat(distanceToSegment(j,p,q,Math.min(w.a[p],w.b[p]),Math.max(w.a[p],w.b[p]),w.a[q])>markerClearance,
        "junction marker would overlap an unrelated conductor");
    }
    return {paths,junctions};
  }
  function readVoltage(v,red,com) {
    requireThat(Object.hasOwn(v,red)&&Object.hasOwn(v,com)&&Number.isFinite(v[red])&&Number.isFinite(v[com]),"unknown probe potential");
    const value=v[red]-v[com];
    requireThat(Number.isFinite(value),"voltage difference outside representable range");
    return value;
  }
  function seriesDivider(vs,r1,r2) {
    requireThat([vs,r1,r2].every(Number.isFinite)&&r1>0&&r2>0,"finite source and positive finite resistances required");
    const sum=r1+r2, scale=Math.max(r1,r2), normalized=r1/scale+r2/scale;
    // Divide by the scaled sum only if the actual sum overflows.
    // Computing voltage from a resistor ratio avoids a premature current underflow.
    const i=Number.isFinite(sum)?vs/sum:(vs/scale)/normalized;
    const fraction=Number.isFinite(sum)?r2/sum:(r2/scale)/normalized;
    // A subnormal resistor ratio may lose useful digits before a large source multiplies it.
    // Here the finite branch current supplies a better intermediate.
    const mid=fraction<2**-1022?i*r2:vs*fraction;
    requireThat(Number.isFinite(i)&&Number.isFinite(mid)&&(vs===0||(i!==0&&mid!==0)),
      "divider output outside representable range (overflow/underflow)");
    return {i,V:{supply:vs,mid,ground:0}};
  }
  return Object.freeze({compile,readVoltage,seriesDivider});
});
