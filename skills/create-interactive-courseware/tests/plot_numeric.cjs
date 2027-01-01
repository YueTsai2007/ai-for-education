"use strict";
const assert=require("node:assert/strict"), P=require("../assets/runtime/scientific-plot");
const eq=(a,b)=>assert.ok(Math.abs(a-b)<1e-9, a+" != "+b);
assert.deepEqual(P.ticks([0,.004]).map(t=>t.label),["0","0.001","0.002","0.003","0.004"]);
for(const range of [[-4,4],[-.003,-.001],[-.004,.004],[0,1e-12],[19,20],[2.04e14,2.1e14],[.13,.17],[-1e12,1.8e12],[.34,.7],[.00215,.00231]]){
 for(const n of [2,3,5,10,19]){
  const ts=P.ticks(range,n);assert.ok(ts.length>=2);const labels=ts.map(v=>v.label);
  assert.equal(labels.length,new Set(labels).size);assert.ok(ts.every(t=>Math.abs(Number(t.label)-t.value)<=Math.max(1e-300,Math.abs(t.value)*1e-14)));assert.ok(ts.every((t,k)=>t.value>=range[0]&&t.value<=range[1]&&(!k||ts[k-1].value<t.value)));
 }
}
for(const a of [[],[0,0],[1,0],[0,NaN],[0,Infinity],[-1e308,1e308],[,1],Array(2)])assert.throws(()=>P.ticks(a));
assert.throws(()=>P.ticks([0,2],300));assert.throws(()=>P.frame({xDomain:[0,1],yDomain:[0,1],width:10,height:10}));
assert.deepEqual(P.segments([null,[3,0],[2,4],null,null,[6,2],null]),[[[3,0],[2,4]],[[6,2]]]);
assert.deepEqual(P.segments([null,null]),[]);for(const item of [[NaN,2],false,"0",[1,null],[1,2,3],undefined,[,1],[1,,],Array(2)])assert.throws(()=>P.segments([item]));
assert.throws(()=>P.segments(Array(1)));
const inherited=Array(2);Object.setPrototypeOf(inherited,{0:1,1:2});
assert.throws(()=>P.segments([inherited]));assert.throws(()=>P.angle(inherited,[2,3]));
for(const bad of [[,2],[2,,],Array(2),[NaN,1]])assert.throws(()=>P.angle(bad,[2,3]));
const Fbad=P.frame({xDomain:[0,1e-305],yDomain:[0,1e-305],width:300,height:300});
assert.throws(()=>Fbad.map([,1]));assert.throws(()=>Fbad.map([1e308,0]));
assert.throws(()=>P.frame({xDomain:[0,1],yDomain:[0,1e300],width:300,height:300,equal:true}));
eq(P.angle([Number.MIN_VALUE,2*Number.MIN_VALUE],[1,0]),Math.atan2(2,1)*180/Math.PI);
eq(P.angle([Number.MAX_VALUE,Number.MAX_VALUE],[1,0]),45);
eq(P.angle([1,1],[1,-1]),90);eq(P.angle([2,1],[2,-1]),Math.acos(3/5)*180/Math.PI);assert.equal(P.angle([0,0],[2,2]),null);
eq(P.angle([0,1],[0,-1]),180);eq(P.angle([1e250,1e250],[1e250,-1e250]),90);
let ct=0;
for(const w of [240,320,412,1000,1611])for(const h of [176,232,360,600])for(const t of [1,1.2,1.65,2]){
 const f=P.frame({xDomain:[-1.3,2.75],yDomain:[-1.5,1.5],width:w,height:h,equal:true});eq(f.sx,f.sy);
 const [ox,oy]=f.map([0,0]),a=f.map([t,1]),b=f.map([t,-1]);eq(P.angle([a[0]-ox,a[1]-oy],[b[0]-ox,b[1]-oy]),Math.acos((t*t-1)/(t*t+1))*180/Math.PI);ct++;
}
console.log("scientific plot: tick precision, gaps, invalid inputs &",ct,"world/screen angle comparisons passed");
