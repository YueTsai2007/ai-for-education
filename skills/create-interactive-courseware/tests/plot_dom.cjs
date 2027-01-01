"use strict";
const assert=require("node:assert/strict"),{JSDOM}=require("jsdom"),P=require("../assets/runtime/scientific-plot");
const svg=new JSDOM('<svg xmlns="http://www.w3.org/2000/svg"></svg>').window.document.querySelector("svg");
const obs={kind:"samples",name:"only observations",points:[[0,.0005],null,[4,.002]],errors:[[4,.002,.001,.003]],errorMeaning:"illustrative tolerance, not CI"};
const spec={width:500,height:240,title:"synthetic",description:"explicit gaps",xDomain:[0,5],yDomain:[0,.004],xAxis:{name:"t",unit:"s"},yAxis:{name:"U",unit:"V"},series:[obs,{kind:"model",name:"segmented hypothetical",points:[[0,.001],[1,.002],null,[3,.003],[4,.001]]}]};
P.draw(svg,spec);
assert.equal(svg.querySelectorAll('[data-kind="samples"] circle').length,2);assert.equal(svg.querySelectorAll('[data-kind="samples"] path').length,0);
assert.equal(svg.querySelectorAll('[data-part="error-bars"] line').length,3);
const paths=svg.querySelectorAll('[data-kind="model"] path');assert.equal(paths.length,2);assert.ok([...paths].every(p=>p.getAttribute('d').match(/L/g).length===1));assert.equal(svg.querySelector('[data-part=error-bars] title').textContent,obs.errorMeaning);
assert.match(svg.textContent,/t \(s\)/);assert.match(svg.textContent,/U \(V\)/);assert.match(svg.textContent,/0.004/);assert.ok(!svg.outerHTML.includes("NaN"));
const prior=svg.outerHTML;
for(const change of [{xDomain:[2,2]},{series:[{...obs,errorMeaning:""}]},{series:[{...obs,errors:[[1,.002,0,.003]]}]},{series:[{...obs,errors:[[4,.002,0,.01]]}]},{series:[{...obs,errors:[[4,.002,.003,.001]]}]},{series:[{...obs,points:[[6,.001]]}]},{series:[{...obs,kind:"model"}]},{yAxis:{name:"U"}},{series:[{kind:'samples',name:'bad point',points:[[1,NaN]]}]},
 {series:[{...obs,points:[[,.001]]}]},{series:[{...obs,points:[[4,,]]}]},{series:[{...obs,points:Array(1)}]},
 {series:[{...obs,errors:[[4,.002,,.003]]}]},{series:[{...obs,errors:Array(1)}]},{series:Array(1)},{series:""},
 {series:[{kind:"model",name:"isolated prediction",points:[[1,.002]]}]},
 {series:[{kind:"guide",name:"isolated guide",points:[[1,.001],[2,.002],null,[3,.001]]}]},
 {series:[{kind:"model",name:"collapsed stroke",points:[[1,.001],[1,.001]]}]}]){
 assert.throws(()=>P.draw(svg,{...spec,...change}));assert.equal(svg.outerHTML,prior);
}
P.draw(svg,{...spec,series:[{kind:"model",name:"empty",points:[null,null]}]});assert.equal(svg.querySelectorAll("[data-kind=model] path").length,0);
console.log("scientific plot DOM: measured marks vs models, disconnected paths, units, accessible tolerance and 19 negative controls passed");
