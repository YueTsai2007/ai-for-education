// Offline, no dependencies: node tests/annotation_layout.cjs
const assert=require("node:assert/strict");
const api=require("../assets/runtime/figure-label-layout.js");
const {placeLabels:place,segmentIntersection:hit,lineHitsBox:clip,leaderConflict:conflict}=api;
const p=(x,y)=>({x,y}), b=(x,y,width,height)=>({x,y,width,height});
const segment=(a,b,anchorA,anchorB)=>({a,b,anchorA,anchorB});
const bounds=b(0,0,100,100);
const label=(id,anchor,text,others={})=>({id,anchor,text,width:12,height:8,...others});
const c=(key,dx,dy,route="straight")=>({key,dx,dy,route});
const get=(result,id)=>result.placements.find(l=>l.id===id);
function freeze(o){if(o&&typeof o==="object"){Object.freeze(o);Object.values(o).forEach(freeze)}return o}
// Direct crossing, false positive from segment AABB, collinear contact and overlap.
assert.equal(hit(p(10,10),p(90,90),p(10,90),p(90,10)).kind,"point");
assert.equal(hit(p(1,1),p(5,5),p(5,5),p(9,9)).kind,"point");
assert.equal(hit(p(1,1),p(5,5),p(4,4),p(9,9)).kind,"overlap");
assert.equal(hit(p(1,1),p(5,5),p(6,6),p(9,9)).kind,"none");
assert.equal(hit(p(1,1),p(9,9),p(4,5),p(9,10)).kind,"none");
assert.equal(hit(p(3,3),p(3,3),p(1,1),p(5,5)).kind,"point");
assert.equal(hit(p(3,3),p(3,3),p(1,1),p(5,4)).kind,"none");
assert.equal(clip(p(10,40),p(90,40),b(45,35,20,13)),true);
assert.equal(clip(p(10,10),p(90,90),b(15,71,8,8)),false);
assert.equal(clip(p(10,40),p(90,40),b(30,41,20,8),0.5),false);
assert.equal(clip(p(10,40),p(90,40),b(30,41,20,8),1),true);
assert.equal(clip(p(32,45),p(34,46),b(30,40,20,20)),true);
assert.equal(conflict(segment(p(0,0),p(10,10),"S","X"),segment(p(10,10),p(20,10),"X","T")),false);
assert.equal(conflict(segment(p(0,0),p(10,10),"S","X"),segment(p(10,10),p(20,10),"Q","T")),true);
assert.equal(conflict(segment(p(0,0),p(10,10),"S","X"),segment(p(10,10),p(3,3),"X","S")),true);
assert.equal(conflict(segment(p(0,0),p(10,10)),segment(p(10,0),p(0,10))),true);
// Visibly thick nearly-parallel lines conflict even without centerline intersection.
const thick={a:p(0,48),b:p(80,48),strokeWidth:12};
const thin={a:p(0,52),b:p(80,52),strokeWidth:1};
assert.equal(conflict(thick,thin),true); // 4 < 6.5 visible half-widths
assert.equal(conflict(thick,{...thin,a:p(0,55),b:p(80,55)},1),true);
assert.equal(conflict(thick,{...thin,a:p(0,55),b:p(80,55)}),false);
const thickLayout={bounds,gap:0,segments:[{id:"thick",...thick}],labels:[
  label("a",p(10,52),"visible",{width:10,height:4,candidates:[c("r",75,4)]})
]};
assert.ok(place(thickLayout).unresolved[0].reasons.includes("leader-crosses-protected-line"));
const leaderGap=place({bounds,gap:0,leaderWidth:12,labels:[
  label("a",p(10,48),"A",{priority:9,width:8,height:5,candidates:[c("r",75,-2)]}),
  label("b",p(10,52),"B",{width:8,height:5,candidates:[c("r",65,4)]})]});
assert.equal(leaderGap.complete,false);
// A finite protected line is thicker than its centerline for text clearance.
const line={id:"wire",a:p(10,40),b:p(90,40),strokeWidth:4};
const original=freeze({bounds,gap:2,segments:[line],labels:[
  label("a",p(45,30),"电流 −3.2 mA",{candidates:[c("bad",0,6),c("good",0,-12)]})
]});
assert.equal(get(place(original),"a").candidate,"good");
assert.equal(get(place(original),"a").text,"电流 −3.2 mA");
// Same-anchor identity gives a legitimate V shape, not a fake collision.
const shared=place({bounds,gap:0,labels:[
  label("A",p(50,50),"R1",{anchorId:"N1",candidates:[c("UL",-37,-25)]}),
  label("B",p(50,50),"R2",{anchorId:"N1",candidates:[c("LR",25,25)]})
]});
assert.equal(shared.complete,true);
assert.equal(shared.placements.length,2);
// Candidate leader may touch the physical line at the same explicitly named endpoint.
// Removing the ID makes exactly the same joint geometrically ambiguous.
const contact={bounds,gap:1,labels:[label("a",p(40,50),"U",{anchorId:"N",candidates:[c("above",0,-20)]})],
  segments:[{id:"leg",a:p(10,50),b:p(40,50),anchorB:"N"}]};
assert.equal(place(contact).complete,true);
assert.equal(place({...contact,segments:[{...contact.segments[0],anchorB:"different"}]}).unresolved[0].reasons[0],"leader-crosses-protected-line");
// A candidate can have a clear text box but an unacceptable leader.
const leaderThroughRect={bounds,gap:0,rects:[{id:"bar",rect:b(42,39,10,20)}],labels:[
  label("a",p(10,50),"current",{candidates:[c("right",70,-4)]})
]};
assert.ok(place(leaderThroughRect).unresolved[0].reasons.includes("leader-through-protected-rect"));
const twoCross={bounds,gap:1,labels:[
  label("first",p(10,10),"a",{priority:1,candidates:[c("first",60,65)]}),
  label("second",p(10,90),"b",{candidates:[c("cross",60,-65)]})
]};
assert.ok(get(place(twoCross),"second").reasons.includes("leader-crosses-leader"));
// Same result on reversed input array; stable explicit prior candidate when valid.
assert.deepEqual(place({...twoCross,labels:twoCross.labels.slice().reverse()}),place(twoCross));
const stable={bounds,labels:[label("a",p(50,50),"x",{previousKey:"NW"})]};
assert.equal(get(place(stable),"a").candidate,"NW");
assert.equal(get(place({...stable,labels:[{...stable.labels[0],anchor:p(51,50)}]}),"a").candidate,"NW");
// Exact rectangle-to-rectangle gap is legal (labels with explicit leaderless adjacency).
const near={bounds,gap:2,labels:[label("a",p(10,20),"a",{candidates:[c("r",10,0,"none")]}),
  label("b",p(10,40),"b",{candidates:[c("r",10,-10,"none")]})]};
assert.equal(place(near).complete,true);
const over={...near,labels:[near.labels[0],{...near.labels[1],candidates:[c("r",10,-10.01,"none")]}]};
assert.ok(get(place(over),"b").reasons.includes("label-overlap"));
// Unrelated anchor needs protection even if not on a drawn segment.
const unrelated={bounds,gap:1,labels:[
  label("a",p(10,20),"A",{priority:9,candidates:[c("r",70,0)]}),
  label("b",p(40,20),"B",{candidates:[c("down",10,10)]})]};
assert.ok(get(place(unrelated),"a").reasons.includes("leader-through-anchor"));
const fallback=freeze({bounds:b(0,0,52,45),gap:1,labels:[
  label("a",p(10,18),"−3.2 mA（方向与参考箭头相反）",{width:180,height:15,
    legend:{number:17,width:14,height:12,candidates:[c("number",12,-5)]}})
]});
const f=place(fallback);
assert.equal(f.complete,true);
assert.equal(get(f,"a").status,"legend");
assert.equal(get(f,"a").number,17);
assert.deepEqual(f.legend,[{id:"a",number:17,text:"−3.2 mA（方向与参考箭头相反）"}]);
const tiny=place({...fallback,bounds:b(0,0,19,25)});
assert.equal(tiny.complete,false);
assert.deepEqual(tiny.legend,[]);
assert.equal(tiny.unresolved[0].text,f.legend[0].text);
assert.ok(tiny.unresolved[0].legendReasons.includes("bounds"));
const none=place({bounds,labels:[label("a",p(20,20),"a",{candidates:[]})]});
assert.deepEqual(none.unresolved[0].reasons,["no-candidates"]);
// Own declared mark rectangle can be exited once (an author chooses the source mark).
const ownbox={bounds,gap:1,labels:[label("N",p(20,30),"N",{anchorId:"pin",candidates:[c("right",30,-4)]})],
  rects:[{id:"node",rect:b(14,24,12,12),anchorId:"pin"}]};
assert.equal(place(ownbox).complete,true);
assert.equal(place({...ownbox,rects:[{...ownbox.rects[0],anchorId:"other"}]}).complete,false);
// Geometry is translation invariant with offsets held in CSS pixels; no mutation of the frozen input.
const translated={bounds:b(1000,-500,100,100),gap:2,
  segments:[{...line,a:p(1010,-460),b:p(1090,-460)}],
  labels:[{...original.labels[0],anchor:p(1045,-470)}]};
assert.equal(get(place(translated),"a").candidate,"good");
// Prioritize required annotations over optional ones. Report both, even if one is unresolved.
const pr=place({bounds,gap:0,labels:[
  label("optional",p(10,25),"addition",{required:false,priority:100,candidates:[c("one",20,0,"none")]}),
  label("required",p(10,25),"minus sign",{required:true,candidates:[c("one",20,0,"none")]})
]});
assert.equal(get(pr,"required").status,"label");assert.equal(get(pr,"optional").status,"unresolved");
for(const bad of [
  {...original,bounds:b(0,0,0,4)}, {...original,labels:[label("A",p(NaN,20),"x")]},
  {...original,labels:[label("a",p(1,1),"x"),label("a",p(2,2),"x")]},
  {...original,labels:[label("a",p(1,1),"x",{width:0})]},
  {...original,labels:[label("a",p(1,1),"x",{candidates:[c("bad",0,0,"warp")]})]},
  {...original,labels:[label("a",p(1,1),"x",{anchorId:"common"}),label("b",p(1,2),"y",{anchorId:"common"})]},
  {...original,labels:[label("a",p(1,1),"x",{legend:{number:1,width:2,height:2}}), label("b",p(5,5),"y",{legend:{number:1,width:2,height:2}})]}
]) assert.throws(()=>place(bad));
// Discrete non-border cases against an independent closed-box sampling and edge oracle.
let seed=507;const rng=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/2**32};
function strictCross(a,b,c,d) {
  const ori=(p,q,r)=>Math.sign((q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x));
  return ori(a,b,c)*ori(a,b,d)<0&&ori(c,d,a)*ori(c,d,b)<0;
}
for(let i=0;i<1000;i++){
  const a=p(rng()*100,rng()*100),d=p(rng()*100,rng()*100),e=p(rng()*100,rng()*100),g=p(rng()*100,rng()*100);
  assert.equal(hit(a,d,e,g).kind!=="none",strictCross(a,d,e,g));
  const rect=b(15,18,61,33), corners=[p(15,18),p(76,18),p(76,51),p(15,51)];
  const inside=v=>v.x>15&&v.x<76&&v.y>18&&v.y<51;
  assert.equal(clip(a,d,rect),inside(a)||inside(d)||corners.some((v,j)=>strictCross(a,d,v,corners[(j+1)%4])));
}
console.log("Annotation layout: 2,000 independent geometry checks + named fixtures for crossings, legal endpoint contact, text fallback, bounds/ordering/transform invariance, OK");
