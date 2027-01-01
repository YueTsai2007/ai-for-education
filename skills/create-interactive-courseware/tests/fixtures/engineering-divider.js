// Pin symbols are kept separate from copper geometry. This is an unloaded DC demonstrator, not SPICE.
(function(root,factory){if(typeof module==="object"&&module.exports)module.exports=factory(require("../../assets/runtime/schematic-figure.js"));else root.DividerLesson=factory(root.SchematicFigure);})(globalThis,function(api){
  "use strict";
  const spec=[
    ["supply", [["sp",60,123],["sl",60,42],["sr",201,42],["r1u",201,81]]],
    ["mid", [["r1d",201,113],["m",201,146],["r2u",201,179],["a",296,146]]],
    ["ground", [["sn",60,169],["bl",60,249],["g",201,249],["r2d",201,211],["b",296,249],["gref",201,273]]]
  ];
  const anchors=spec.flatMap(([net,as])=>as.map(([id,x,y])=>({id,x,y,net})));
  const seq=(net,seq)=>seq.slice(1).map((to,i)=>({id:seq[i]+"_"+to,from:seq[i],to,net}));
  const wires=[...seq("supply",["sp","sl","sr","r1u"]),...seq("mid",["r1d","m","r2u"]),...seq("mid",["m","a"]),
    ...seq("ground",["sn","bl","g","r2d"]),...seq("ground",["g","b"]),...seq("ground",["g","gref"])];
  const pins=[["Vpos","sp"],["Vneg","sn"],["R1pos","r1u"],["R1neg","r1d"],["R2pos","r2u"],["R2neg","r2d"],["REF","gref"],["TPA","a"],["TPB","b"]]
    .map(([id,at])=>({id,at,net:anchors.find(a=>a.id===at).net}));
  const model={anchors,wires,pins};
  function metal(){
    const {paths,junctions}=api.compile(model);
    return paths.map(s=>'<path class="wire" data-net="'+s.net+'" data-wire="'+s.id+'" d="'+s.d+'"/>').join("")+
      junctions.map(a=>'<circle class="dot" data-junction="'+a.id+'" cx="'+a.x+'" cy="'+a.y+'" r="3.5"/>').join("");
  }
  function attach(d){
    let flipped=false,vs=6;const $=s=>d.querySelector(s);
    const print=(v,k,u)=>(v<0?"−":v>0?"+":"") + Math.abs(v).toFixed(k)+" "+u;
    function draw(){
      const {i,V}=api.seriesDivider(vs,1000,1000),red=flipped?"ground":"mid",com=flipped?"mid":"ground";
      const val=api.readVoltage(V,red,com);
      $("#voltage").textContent=print(val,1,"V");$("#current").textContent=print(i*1000,1,"mA");
      $("#voltage-rule").textContent=flipped?"V(B) − V(A)":"V(A) − V(B)";
      $("#probe-a").textContent=flipped?"−":"+";$("#probe-b").textContent=flipped?"+":"−";
      $("#mark-a").setAttribute("class",flipped?"probe minus":"probe plus");
      $("#mark-b").setAttribute("class",flipped?"probe plus":"probe minus");
      $("#source").textContent=vs===6?"+6 V":"−6 V";
      $("#probe-switch").setAttribute("aria-pressed",String(flipped));$("#source-switch").setAttribute("aria-pressed",String(vs<0));
      $("#explain").textContent=(flipped?"红笔在 B，COM 在 A。":"红笔在 A，COM 在 B。")+
        (vs>0?"实际电流沿参考箭头流动。":"实际电流与参考箭头相反。");
    }
    $("#probe-switch").onclick=()=>{flipped=!flipped;draw();};$("#source-switch").onclick=()=>{vs=-vs;draw();};draw();
  }
  return {model,metal,attach};
});
