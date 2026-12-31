const assert=require("node:assert/strict"),fs=require("node:fs"),{JSDOM,VirtualConsole}=require("jsdom");
const html=fs.readFileSync(process.argv[2],"utf8");
const noJS=new JSDOM(html);
assert.match(noJS.window.document.querySelector("output").textContent,/2.000 mm/);
assert.equal(noJS.window.document.querySelector(".controls").hidden,true);
assert.equal(noJS.window.document.querySelectorAll("script[src],img[src],link[href],iframe").length,0);
assert.match(noJS.window.document.querySelector("noscript").textContent,/√3/);
noJS.window.close();
for(const reduced of [false,true]){
  const errors=[],vc=new VirtualConsole();vc.on("jsdomError",e=>errors.push(e.message));
  const dom=new JSDOM(html,{runScripts:"dangerously",virtualConsole:vc,beforeParse(w){
    w.matchMedia=()=>({matches:reduced});
    for(const api of ["fetch","requestAnimationFrame","setInterval","setTimeout"])
      w[api]=()=>{throw Error("No external data or autoplay expected: "+api);};
  }});
  try {
    const {window:w}=dom,doc=w.document,one=id=>doc.getElementById(id),
      val=(id,v)=>{one(id).value=v;one(id).dispatchEvent(new w.Event("input"));};
    assert.equal(doc.querySelector(".controls").hidden,false);
    val("z",1);
    assert.match(one("reading").textContent,/1.732 mm/);
    const read=one("reading").textContent,r=one("section").getAttribute("r"),
      dy=one("edge").getAttribute("ry"); val("angle",65);
    assert.equal(one("reading").textContent,read);assert.equal(one("section").getAttribute("r"),r);
    assert.notEqual(one("edge").getAttribute("ry"),dy); assert.equal(one("edge").getAttribute("rx"),r);
    val("R",1); assert.match(one("reading").textContent,/相切/);assert.equal(one("touch").getAttribute("visibility"),"visible");
    one("outside").click(); assert.match(one("reading").textContent,/不适用/);
    assert.equal(one("touch").getAttribute("visibility"),"hidden");assert.equal(one("section").getAttribute("visibility"),"hidden");
    one("central").click(); assert.match(one("reading").textContent,/1.000 mm/);
    one("tangent").click(); assert.equal(one("z").value,"1");
    assert.deepEqual(errors,[]);
  } finally {dom.window.close();}
}
console.log("Linked probe DOM: independent camera/probe/model changes, same object and scale in both views, buttons, no-JS static evidence, no network or timers, OK");
