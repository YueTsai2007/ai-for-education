/* Optional, no dependencies. Domain and gaps are authored, never inferred from screen size. */
(function(root,factory){
  if(typeof module==="object" && module.exports)module.exports=factory();
  else root.ScientificPlot=factory();
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const finite=Number.isFinite, ns="http://www.w3.org/2000/svg";
  const fail=m=>{throw new RangeError("ScientificPlot: "+m);};
  const owns=(a,i)=>Object.prototype.hasOwnProperty.call(a,i);
  // Array.every silently skips holes; never treat an unprovided coordinate as zero.
  const tuple=(a,n)=>Array.isArray(a)&&a.length===n&&Array.from({length:n},(_,i)=>owns(a,i)&&finite(a[i])).every(Boolean);
  function domain(d){
    if(!tuple(d,2)||!(d[0]<d[1])||!finite(d[1]-d[0])) fail("domain requires two increasing finite bounds");
    return [d[0],d[1]];
  }
  function ticks(d,count=5){
    d=domain(d);
    if(!Number.isInteger(count)||count<2||count>20)fail("tick count 2..20");
    const raw=(d[1]-d[0])/(count-1), p=10**Math.floor(Math.log10(raw));
    if(!(p>0))fail("rescale values to convenient units");
    const f=raw/p, step=p*(f<=1?1:f<=2?2:f<=5?5:10);
    const low=Math.ceil(d[0]/step),high=Math.floor(d[1]/step);
    if(!finite(step)||!Number.isSafeInteger(low)||!Number.isSafeInteger(high))fail("rescale or subtract an explicit reference value");
    const vals=[];
    for(let i=low;i<=high;i++){const x=i===0?0:i*step; if(x>=d[0]&&x<=d[1])vals.push(x);}
    // When fewer than two nice ticks fit, label the *actual* domain endpoints, not rounded nice values.
    if(vals.length<2)return d.map(x=>({value:x,label:String(x)}));
    const digits=Math.max(0,-Math.floor(Math.log10(step)));
    const render=(x)=>{
      if(x===0)return "0";
      if(digits<=8&&Math.abs(x)<1e12)return x.toFixed(digits);
      const s=Math.max(0,Math.min(15,Math.floor(Math.log10(Math.abs(x)))-Math.floor(Math.log10(step))));
      return x.toExponential(s).replace("e+","e");
    };
    let labels=vals.map(render);
    if(new Set(labels).size!==vals.length)labels=vals.map(String);
    return vals.map((value,i)=>({value,label:labels[i]}));
  }
  function frame({xDomain,yDomain,width,height,equal=false,margin={}}){
    xDomain=domain(xDomain);yDomain=domain(yDomain);
    const m={left:58,right:18,top:27,bottom:43,...margin};
    if(![width,height,...Object.values(m)].every(v=>finite(v)&&v>=0))fail("invalid frame dimensions");
    const w=width-m.left-m.right,h=height-m.top-m.bottom;
    if(!(w>0&&h>0&&finite(w)&&finite(h)))fail("margin exceeds frame");
    let sx=w/(xDomain[1]-xDomain[0]),sy=h/(yDomain[1]-yDomain[0]);
    if(equal)sx=sy=Math.min(sx,sy);
    if(![sx,sy].every(v=>finite(v)&&v>0))fail("rescale coordinates");
    const left=m.left+(w-(xDomain[1]-xDomain[0])*sx)/2, top=m.top+(h-(yDomain[1]-yDomain[0])*sy)/2;
    const right=left+(xDomain[1]-xDomain[0])*sx,bottom=top+(yDomain[1]-yDomain[0])*sy;
    if(![left,top,right,bottom].every(finite)||!(right>left&&bottom>top))fail("frame is not representable; use convenient coordinate and viewport units");
    return {sx,sy,left,top,right,bottom,
      map:v=>{
        if(!tuple(v,2))fail("expected a finite 2-D point");
        const [x,y]=v,result=[left+(x-xDomain[0])*sx,top+(yDomain[1]-y)*sy];
        if(!result.every(finite))fail("projection is not representable");
        return result;
      }};

  }
  function segments(points){
    if(!Array.isArray(points))fail("expected ordered points or null separators");
    const out=[];let run=null;
    for(let i=0;i<points.length;i++){
      if(!owns(points,i))fail("sparse samples; use null to mark a missing sample or explicit break");
      const v=points[i];
      if(v===null){run=null;continue;}
      if(!tuple(v,2))fail("invalid sample; use null to mark a missing sample or explicit break");
      if(!run)out.push(run=[]);run.push([v[0],v[1]]);
    }
    return out;
  }
  function angle(a,b){
    if(!tuple(a,2)||!tuple(b,2))fail("expected two finite 2-D vectors");
    const as=Math.max(Math.abs(a[0]),Math.abs(a[1])),bs=Math.max(Math.abs(b[0]),Math.abs(b[1]));
    if(as===0||bs===0)return null;
    // Scale first: angles are invariant under positive scaling, even for subnormal vectors
    // or finite components whose unscaled norm would overflow.
    const [ax,ay]=[a[0]/as,a[1]/as],[bx,by]=[b[0]/bs,b[1]/bs];
    return Math.atan2(Math.abs(ax*by-ay*bx),ax*bx+ay*by)*180/Math.PI;
  }
  const hasText=x=>typeof x==="string"&&x.trim().length>0;
  function draw(svg,spec){
    if(!svg||svg.namespaceURI!==ns||svg.localName!=="svg")fail("expected SVG element");
    const {width,height,xDomain,yDomain,title,description,xAxis,yAxis,series=[],equal=false,margin}=spec;
    if(![title,description,xAxis?.name,yAxis?.name].every(hasText)||![xAxis.unit,yAxis.unit].every(v=>typeof v==="string"))fail("title, description, named axes and units (empty if dimensionless) required");
    const F=frame({width,height,xDomain,yDomain,equal,margin});
    const doc=svg.ownerDocument,frag=doc.createDocumentFragment();
    const node=(name,attrs={},parent=frag,txt)=>{const e=doc.createElementNS(ns,name);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,String(v)));if(txt!==undefined)e.textContent=txt;parent.appendChild(e);return e;};
    node("title",{},frag,title);node("desc",{},frag,description);
    const grid=node("g",{"data-part":"grid",stroke:"#dfe5e8","stroke-width":1});
    const labels=node("g",{"data-part":"axes",fill:"#36444d","font-size":12,"font-family":"system-ui, sans-serif"});
    const line=(p,x1,y1,x2,y2,attrs={})=>node("line",{x1,y1,x2,y2,...attrs},p);
    const axisCaption=a=>a.name+(a.unit?" ("+a.unit+")":"");
    function mark(axis,coord,label){
      if(axis==="x"){const xx=F.map([coord,yDomain[0]])[0];line(grid,xx,F.top,xx,F.bottom,{stroke:coord===0?"#8a989f":"#e2e7e9"});node("text",{x:xx,y:F.bottom+16,"text-anchor":"middle"},labels,label);}
      else {const yy=F.map([xDomain[0],coord])[1];line(grid,F.left,yy,F.right,yy,{stroke:coord===0?"#8a989f":"#e2e7e9"});node("text",{x:F.left-6,y:yy+4,"text-anchor":"end"},labels,label);}
    }
    ticks(xDomain,xAxis.count??5).forEach(t=>mark("x",t.value,t.label));
    ticks(yDomain,yAxis.count??5).forEach(t=>mark("y",t.value,t.label));
    node("text",{x:F.right,y:F.bottom+35,"text-anchor":"end","font-size":13},labels,axisCaption(xAxis));
    node("text",{x:F.left,y:F.top-11,"font-size":13},labels,axisCaption(yAxis));
    function inBounds(v){if(v[0]<xDomain[0]||v[0]>xDomain[1]||v[1]<yDomain[0]||v[1]>yDomain[1])fail("point outside declared domain; enlarge domain or explicitly clip/split in source coordinates");}
    if(!Array.isArray(series))fail("expected an array of named series");
    for(let i=0;i<series.length;i++){
      const s=series[i];
      if(!owns(series,i)||!s||!["samples","model","guide"].includes(s.kind)||!hasText(s.name))fail("named samples/model/guide required");
      const runs=segments(s.points), c=s.color||(s.kind==="samples"?"#066d71":s.kind==="model"?"#34425d":"#566773");
      runs.flat().forEach(inBounds);
      const g=node("g",{"data-kind":s.kind,"aria-label":s.name});node("title",{},g,s.name);
      if(s.kind==="samples"){
        const obs=new Set(runs.flat().map(v=>v.join(",")));
        if(s.errors!==undefined){
          if(!Array.isArray(s.errors)||!hasText(s.errorMeaning))fail("error bars require explicit meaning and endpoints");
          const bars=node("g",{"data-part":"error-bars",stroke:c,"stroke-width":1.35,"aria-label":s.errorMeaning},g);node("title",{},bars,s.errorMeaning);
          for(let j=0;j<s.errors.length;j++){
            const e=s.errors[j];
            if(!owns(s.errors,j)||!tuple(e,4))fail("expected [x,y,absoluteLow,absoluteHigh]");
            const [x,y,lo,hi]=e;if(!(lo<=y&&y<=hi)||!obs.has([x,y].join(",")))fail("bar must belong to observation and bracket its value");
            inBounds([x,lo]);inBounds([x,hi]);
            const [xx,yl]=F.map([x,lo]),yh=F.map([x,hi])[1];line(bars,xx,yl,xx,yh);line(bars,xx-3,yl,xx+3,yl);line(bars,xx-3,yh,xx+3,yh);
          }
        }
        runs.flat().forEach(v=>{const [cx,cy]=F.map(v);node("circle",{cx,cy,r:4,fill:"white",stroke:c,"stroke-width":2.4},g);});
      }else{
        if(s.errors!==undefined)fail("attach observation errors to samples, not a model");
        for(const run of runs){
          const projected=run.map(v=>F.map(v));
          // An isolated prediction is not a curve. A move-only path is invisible,
          // and a collapsed stroke can be mistaken for an observed point.
          if(projected.length<2||!projected.some(v=>v[0]!==projected[0][0]||v[1]!==projected[0][1]))
            fail("each model or guide run needs two distinct projected points; do not label an isolated prediction an observed sample");
          const d=projected.map((v,j)=>(j?"L":"M")+v.join(",")).join(" ");
          node("path",{d,fill:"none",stroke:c,"stroke-width":s.kind==="model"?2.4:1.6,"stroke-dasharray":s.kind==="guide"?"4 4":"none","stroke-linecap":"round","stroke-linejoin":"round"},g);
        }
      }
    }
    svg.setAttribute("viewBox","0 0 "+width+" "+height);svg.setAttribute("preserveAspectRatio","xMidYMid meet");
    svg.setAttribute("role","img");svg.setAttribute("aria-label",title+"。"+description);svg.replaceChildren(frag);
    return F;
  }
  return Object.freeze({ticks,frame,segments,angle,draw});
});
