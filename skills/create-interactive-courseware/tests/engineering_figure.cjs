"use strict";
// No browser/framework dependency. Independent KCL at A, sign and topology regression fixtures.
const assert=require("node:assert/strict"), C=require("../assets/runtime/schematic-figure.js"), D=require("./fixtures/engineering-divider.js");
const built=C.compile(D.model);assert.equal(built.paths.length,11);assert.deepEqual(built.junctions.map(a=>a.id).sort(),["g","m"]);assert(!D.metal().includes("NaN"));
const clone=o=>JSON.parse(JSON.stringify(o));
for(const s of [-12,-6,0,6,12])for(const r1 of [50,1000,10000])for(const r2 of [100,1000,10000]){
  const {V,i}=C.seriesDivider(s,r1,r2),independent=(s/r1)/(1/r1+1/r2);
  assert(Math.abs(V.mid-independent)<1e-12);
  assert(Math.abs((s-independent)/r1-i)<1e-14);
  assert(Math.abs(C.readVoltage(V,"mid","ground")+C.readVoltage(V,"ground","mid"))<1e-14);
}
assert.equal(C.readVoltage({a:-3,b:0},"a","b"),-3);assert.throws(()=>C.readVoltage({a:2},"a","x"));
assert.throws(()=>C.seriesDivider(1,0,1));assert.throws(()=>C.seriesDivider(Infinity,1,1));
// Extreme, finite inputs must never print Infinity, NaN or an underflow disguised as exactly zero.
assert.throws(()=>C.readVoltage({a:1e308,b:-1e308},"a","b"),/representable/);
assert.throws(()=>C.seriesDivider(1e308,.01,.01),/representable/);
assert.throws(()=>C.seriesDivider(1e-308,1e308,1e308),/representable/);
assert.throws(()=>C.seriesDivider(1e-300,1e10,1e-300),/representable/);
const huge=C.seriesDivider(1e308,1e308,1e308);assert.equal(huge.i,.5);assert.equal(huge.V.mid,5e307);
const skew=C.seriesDivider(1e308,1e308,1e-30);assert.equal(skew.i,1);assert.equal(skew.V.mid,1e-30);
assert.equal(C.seriesDivider(0,1e308,1e308).V.mid,0);
{
  const m=clone(D.model);m.wires[0].net="ground";assert.throws(()=>C.compile(m),/short/);
}
{
  const m=clone(D.model);m.pins[0].net="ground";assert.throws(()=>C.compile(m),/wrong terminal net/);
}
{
  const m=clone(D.model);m.anchors[1].x=61;assert.throws(()=>C.compile(m),/diagonal/);
}
{
  const m=clone(D.model);m.wires=m.wires.slice(1);assert.throws(()=>C.compile(m),/islands|dangling/);
}
function crossing(){
  const anchors=[["l",0,12,"sig"],["r",30,12,"sig"],["t",15,0,"clk"],["b",15,24,"clk"]].map(([id,x,y,net])=>({id,x,y,net}));
  return {anchors,wires:[{id:"u",from:"l",to:"r",net:"sig"},{id:"v",from:"t",to:"b",net:"clk"}],crossings:[{under:"u",over:"v"}]};
}
{
  const m=crossing();const result=C.compile(m);
  assert.equal(result.paths[0].d,"M0 12H12M18 12H30");assert(!result.junctions.length);
  delete m.crossings;assert.throws(()=>C.compile(m),/intersection not classified/);
}
{
  const m=crossing();m.anchors[0].x=15;assert.throws(()=>C.compile(m),/T junction/);
}
{
  const m=crossing();m.anchors[2].y=17;assert.throws(()=>C.compile(m),/does not cross/);
}
{
  const m=crossing();m.anchors.push({id:"pin",x:8,y:12,net:"sig"});assert.throws(()=>C.compile(m),/unsplit/);
}
{
  const m=crossing();m.anchors.push({id:"x",x:0,y:12,net:"clk"});assert.throws(()=>C.compile(m),/coincident/);
}
{
  const m=crossing();m.wires.push({id:"duplicate",net:"sig",from:"r",to:"l"});assert.throws(()=>C.compile(m),/collinear/);
}
// Cross-role negative controls: a gap for one crossing cannot remove a conductor's overpass at another.
// A, C are distinct horizontal nets; B is the vertical middle net.
function stacked(delta,roles) {
  const m={
    anchors:[["a0",0,20,"a"],["a1",40,20,"a"],["b0",20,0,"b"],["b1",20,60,"b"],["c0",0,20+delta,"c"],["c1",40,20+delta,"c"]]
      .map(([id,x,y,net])=>({id,x,y,net})),
    wires:[{id:"A",from:"a0",to:"a1",net:"a"},{id:"B",from:"b0",to:"b1",net:"b"},{id:"C",from:"c0",to:"c1",net:"c"}],
    crossings:roles.map(([under,over])=>({under,over}))
  };
  return m;
}
for(const order of [false,true])for(const delta of [2,3,4,-2,-3,-4]) {
  const m=stacked(delta,[["A","B"],["B","C"]]);
  if(order)m.wires.reverse();
  assert.throws(()=>C.compile(m),/conceal another overpass/);
}
{
  const m=stacked(8,[["A","B"],["B","C"]]);
  assert.equal(C.compile(m).paths.find(w=>w.id==="B").d,"M20 0V25M20 31V60");
  m.crossings=[{under:"B",over:"A"},{under:"B",over:"C"}];
  assert.equal(C.compile(m).paths.find(w=>w.id==="B").d,"M20 0V17M20 23V25M20 31V60");
}
for(const delta of [2,6,7]) {
  const m=stacked(delta,[["B","A"],["B","C"]]);assert.throws(()=>C.compile(m),/too close/);
}
{
  const m=crossing();
  m.anchors[0].x=11;assert.throws(()=>C.compile(m),/too close/);
}
{
  const m=crossing();
  m.anchors[0].x=8;
  // Junction at x=8: gap starts at x=12; r=3.5 dot and 1 drawing unit margin overlap.
  m.anchors.push({id:"aux",x:8,y:3,net:"sig"},{id:"tail",x:1,y:12,net:"sig"});
  m.wires.push({id:"tailWire",from:"tail",to:"l",net:"sig"},{id:"branch",from:"aux",to:"l",net:"sig"});
  assert.throws(()=>C.compile(m),/conceal a junction marker/);
  m.anchors[0].x=6; m.anchors.find(a=>a.id==="aux").x=6;
  assert.equal(C.compile(m).junctions[0].id,"l");
}
console.log("Engineering figure: divider KCL, probe sign and declared-topology fixtures passed.");
