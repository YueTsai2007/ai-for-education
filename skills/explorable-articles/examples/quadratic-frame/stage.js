(() => {
  const id = s => document.getElementById(s);
  const part = s => document.querySelector('[data-part="'+s+'"]');
  // Compute R^T A R by mapping the two basis vectors through the original form.
  const dot = (u,v) => u[0]*v[0] + u[1]*v[1];
  const A = v => [2*v[0]+v[1], v[0]+2*v[1]];
  const fmt = x => (Math.abs(x)<0.0005 ? '0' : String(+x.toFixed(3))).replace('-','−');
  const pair = (x,y) => '('+fmt(x)+', '+fmt(y)+')';
  const preset = [...document.querySelectorAll('[data-angle]')];
  function set(val) {
    const t=val*Math.PI/180, c=Math.cos(t), s=Math.sin(t);
    const u=[c,s], v=[-s,c], p=[2,0], a=dot(u,A(u)), b=dot(u,A(v)), d=dot(v,A(v));
    const x=dot(p,u), y=dot(p,v);
    const total=a*x*x+2*b*x*y+d*y*y;
    id('angle').value=val;id('angle').setAttribute('aria-valuetext',fmt(val)+' 度'); id('read-angle').textContent=fmt(val)+'°';
    id('coord').textContent=pair(x,y); id('matrix').textContent='['+[fmt(a), fmt(b)].join(', ')+'; '+[fmt(b),fmt(d)].join(', ')+']';
    id('cross').textContent=fmt(2*b); id('value').textContent=fmt(total);
    id('rebuilt').textContent=pair(x*c-y*s,x*s+y*c);
    part('frame').setAttribute('transform','rotate('+(-val)+' 184 158)');
    const [xl,yl]=part('labels').children;
    for(const [node,X,Y] of [[xl,187+144*c,154-144*s],[yl,189-150*s,161-150*c]]) {
      node.setAttribute('x',X);node.setAttribute('y',Y);
    }
    part('legs').setAttribute('d','M184 158 L'+(184+45*x*c)+' '+(158-45*x*s)+' L274 158');
    const F=46+85*a,G=122-85*b;
    id('mix-fig-angle').textContent='尺角 '+fmt(val)+'°';id('mix-angle').value=val;id('mix-angle').setAttribute('aria-valuetext',fmt(val)+' 度');id('mix-read').textContent=fmt(val)+'°';
    id('mix-foot').setAttribute('d','M46 122H'+F+'V'+G);
    id('mix-ray').setAttribute('d','M46 122L'+F+' '+G);
    for (const [key,x,y] of [['mix-tip',F,G],['mix-label',F+10,G-3]]) {
      const n=id(key);n.setAttribute(key==='mix-tip'?'cx':'x',x);n.setAttribute(key==='mix-tip'?'cy':'y',y);
    }
    id('mix-b').textContent='沿 v：b = '+fmt(b)+(Math.abs(b)<1e-12?'，没有纵向分量':'');
    part('knob').setAttribute('transform','rotate('+(-val)+' 184 158)');
    if(bookmark){
      const note=bookmark.note, K=bookmark.from.dataset.angle;
      note.firstElementChild.textContent=bookmark.kind==='pin'?'看黑钉：两段沿轴位移的终点仍是 '+pair(x*c-y*s,x*s+y*c)+'。':'看 Au 的虚线：沿 v 的分量为 '+fmt(b)+'，交叉项系数是它的两倍。';
      note.querySelector('button').textContent=+K===val?'带着这处证据回原句 ↩':'回原句，复现 '+K+'° ↩';
    }
    preset.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.angle)===val)));
  }
  const handle=part('knob'), paper=handle.ownerSVGElement;
  let pointer=null;
  function drag(e) {
    if(e.pointerId!==pointer)return;
    const pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(paper.getScreenCTM().inverse());
    if(Math.hypot(pt.x-184,158-pt.y)<15)return;
    const deg=Math.atan2(158-pt.y,pt.x-184)*180/Math.PI;
    set(Math.max(-45,Math.min(90,Math.round(deg*2)/2)));
  }
  handle.addEventListener('pointerdown',e=>{if(pointer!==null||e.button!==0)return;pointer=e.pointerId;handle.setPointerCapture(pointer)});
  handle.addEventListener('pointermove',drag);
  handle.addEventListener('lostpointercapture',()=>{pointer=null});
  id('mix-angle').addEventListener('input',e=>set(+e.target.value));
  id('angle').addEventListener('input', e=>set(+e.target.value));
  let bookmark=null;
  document.querySelectorAll('.return-note button').forEach(btn=>btn.onclick=()=>{
    if(!bookmark)return;
    const {from,note}=bookmark; bookmark=null;note.hidden=true;
    set(+from.dataset.angle);from.focus(); // Return to this argument, not the top of the article.
  });
  preset.forEach(b=>b.onclick=()=>{
    if(b.classList.contains('intext')){
      if(bookmark)bookmark.note.hidden=true;
      const kind=b.getAttribute('aria-controls')==='mix-figure'?'mix':'pin', note=id('return-'+kind);
      bookmark={from:b,kind,note};note.hidden=false;set(+b.dataset.angle);
      id(kind==='mix'?'mix-angle':'angle').focus();
    }else set(+b.dataset.angle);
  });
  document.documentElement.classList.add('enhanced');set(20);
})();
