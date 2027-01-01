// Ideal model, separate from the legacy pendulum lab whose denominator is T0.
const P = (() => {
  const L=1, g=9.81, t0=2*Math.PI*Math.sqrt(L/g);
  function period(deg) {
    let a=1, b=Math.cos(deg*Math.PI/360);
    for(let n=0;n<20 && Math.abs(a-b)>1e-15;n++) [a,b]=[(a+b)/2,Math.sqrt(a*b)];
    return t0/((a+b)/2);
  }
  const error=t=>100*Math.abs(t-t0)/t;
  const side=e=> e===1 ? '等于' : e>1 ? '超过' : '低于';
  function shot(deg,source) {
    const t=period(deg), start=t/4, end=5*t/4;
    return {angle:deg,start,end,t:end-start,err:error(end-start),source};
  }
  return {L,g,t0,period,error,side,shot};
})();
const $=id=>document.getElementById(id);
$('static-reading').hidden=true;
let lastShot=null, draftValid=true;
let prediction=null, phase=0, deg=15, clock=0, raf=0, rows=[], focusId=0, missingClaim=false;
function rad(x) {return x*Math.PI/180}
function svgPose(theta) {
  const x=140+92*Math.sin(theta), y=26+92*Math.cos(theta);
  $('rod').setAttribute('x2',x); $('rod').setAttribute('y2',y);
  $('bob').setAttribute('cx',x); $('bob').setAttribute('cy',y);
  $('simclock').textContent=clock.toFixed(4)+' s';
}
function poseAt(t) {
  // RK4 is illustrative only. Timing and event coordinates use the model period.
  let q=rad(deg), v=0, n=Math.max(1,Math.ceil(t/.025)), h=t/n;
  const f=x=>-P.g/P.L*Math.sin(x);
  for(let i=0;i<n;i++) {
    const a=f(q), b=f(q+h*v/2), c=f(q+h*(v+h*a/2)/2), d=f(q+h*(v+h*b/2));
    q+=h*(v+2*(v+h*a/2)+2*(v+h*b/2)+(v+h*c))/6;
    v+=h*(a+2*b+2*c+d)/6;
  }
  return q;
}
const angleOk=x=>Number.isInteger(x)&&x>=1&&x<=90;
function controls() {
  const active=!!prediction, busy=!!raf;
  $('angle').disabled=$('dial').disabled=!active||busy;
  $('step').disabled=!active||!draftValid||phase>=2||busy;
  $('play').disabled=!active||!draftValid||phase>=2||busy;
  $('log').disabled=!active||!draftValid||phase!==2||busy;
  $('auto').disabled=!active||!draftValid||busy;
  $('download').disabled=!rows.length;
  $('check').disabled=!rows.some(r=>r.source==='manual');
  if(phase===2){$('play').textContent='播放已到终点';$('step').textContent='两道刻痕已齐';return}
  $('play').textContent=phase===1?'播放到第二道刻痕':'播放到第一道刻痕';
  $('step').textContent=phase===1?'步进至第二道刻痕':'步进至第一道刻痕';
}
function resetShot() {
  phase=0; clock=0; const q=rad(deg);
  const x=140+92*Math.sin(q), y=26+92*Math.cos(q);
  $('releaseRod').setAttribute('x2',x); $('releaseRod').setAttribute('y2',y);
  $('releaseMark').setAttribute('cx',x); $('releaseMark').setAttribute('cy',y);
  $('angleArc').setAttribute('d','M140 48 A22 22 0 0 0 '+(140+22*Math.sin(q))+' '+(26+22*Math.cos(q)));
  svgPose(q); $('theta').textContent=deg+'°';
  $('stamp1').textContent=$('stamp2').textContent='—'; $('reading').textContent='—';
  $('state').textContent=prediction?'已布置 · 从右侧静止释放':'待布置 · 先锁定预测'; controls();
}
function setAngle(x) {
  if(!prediction||raf||!angleOk(x))return;
  draftValid=true; deg=x; $('angle').value=$('dial').value=x; $('dial').setAttribute('aria-valuetext',x+' 度'); resetShot(); notify(deg+'° 已重新布置；从第一道刻痕开始。此前的记录保留在手记中。');
}
$('angle').oninput=()=>{
  const raw=$('angle').value.trim(), x=Number(raw);
  if(/^\d{1,2}$/.test(raw)&&angleOk(x)){setAngle(x);return;}
  draftValid=false;resetShot();$('theta').textContent='—';
  $('state').textContent='待设置 · 尚未计时';notify('请选择 1–90 的整数角度。');
};
$('angle').onblur=()=>{if(!draftValid)setAngle(deg);};
$('dial').oninput=()=>setAngle(Number($('dial').value));
function notify(s){$('notice').textContent=s}
$('predictForm').onsubmit=e=>{
  e.preventDefault();
  const l=Number($('guessL').value),h=Number($('guessH').value);
  if(!angleOk(l)||!angleOk(h)||l>=h){$('predictStatus').textContent='请给两个不同整数，左端小于右端。';return}
  prediction=[l,h]; $('guessL').disabled=$('guessH').disabled=$('lock').disabled=true;
  $('predictStatus').textContent='已封存：'+l+'° 至 '+h+'°。之后用记录检验它。';
  $('spread').dataset.stage='measure'; resetShot(); $('angle').focus();
};
function advance(animate) {
  if(!prediction||!draftValid||phase>=2||raf)return;
  const trigger=document.activeElement, s=P.shot(deg,'manual'), goal=phase===0?s.start:s.end;
  function finish(){
    raf=0; clock=goal; phase++; svgPose(0);
    $(phase===1?'stamp1':'stamp2').textContent=clock.toFixed(6)+' s';
    $('state').textContent=(phase===1?'① 首次':'② 再次')+'过中线 · 向左 ←';
    if(phase===2){
      lastShot=Object.freeze(s);
      $('reading').textContent=s.t.toFixed(6)+' s';
      $('last-shot').textContent='上次完整计时：'+s.angle+'° · '+s.t.toFixed(6)+' s（模拟）。';
    }
    controls();
    if(phase===2){
      notify('两次向左过线已齐。记录后才会生成本人的散点。');
      if([trigger,document.body].includes(document.activeElement) && [ $('play'), $('step') ].includes(trigger)) $('log').focus({preventScroll:true});
    }
  }
  if(!animate||matchMedia('(prefers-reduced-motion: reduce)').matches) {finish();return}
  const tStart=performance.now(),tOld=clock;
  function frame(now){clock=Math.min(goal,tOld+(now-tStart)/1000);
    if(clock>=goal){finish();return} svgPose(poseAt(clock)); raf=requestAnimationFrame(frame)}
  raf=requestAnimationFrame(frame);controls(); $('state').textContent='运行中 · 等待下一次向左过线';
}
$('step').onclick=()=>advance(false); $('play').onclick=()=>advance(true);
const fmt=e=>e.toFixed(6)+'%';
function add(source){
  if(!prediction || !draftValid || raf || (source==='manual' && (phase!==2 || lastShot?.angle!==deg)))return;
  const old=rows.find(r=>r.angle===deg&&r.source===source);
  if(old){showRow(old.id);notify('同角度、同来源已记为 #'+old.id+'。重复不增加证据。');return}
  const r={...(source==='manual'?lastShot:P.shot(deg,source)),id:rows.length+1};rows.push(r);
  const tr=document.createElement('tr');
  [r.id.toString().padStart(2,'0'),deg+'°',r.t.toFixed(6),fmt(r.err),r.source==='manual'?'本人':'演示'].forEach(s=>{const td=document.createElement('td');td.textContent=s;tr.append(td)});
  const pick=document.createElement('button');pick.type='button';pick.className='recbtn';
  pick.textContent=tr.firstChild.textContent;pick.setAttribute('aria-label','查看记录 '+r.id);
  pick.onclick=()=>showRow(r.id);tr.firstChild.replaceChildren(pick);
  tr.id='row-'+r.id; $('records').append(tr); $('empty').hidden=true;
  draw(); showRow(r.id); controls(); $('nmanual').textContent=rows.filter(r=>r.source==='manual').length;
  const manual=rows.filter(r=>r.source==='manual'),lo=manual.filter(s=>s.err<=1),hi=manual.filter(s=>s.err>1);
  if(source==='manual' && missingClaim && [Number($('boundL').value),Number($('boundH').value)].includes(deg)){
    $('claimResult').textContent='端点证据已更新；请重新核对区间。';missingClaim=false;
  }
  const adjacent=lo.length&&hi.length&&Math.min(...hi.map(s=>s.angle))-Math.max(...lo.map(s=>s.angle))===1;
  $('toClaim').hidden=!adjacent;
  const result='已记 #'+r.id+'：'+deg+'°，ε = '+fmt(r.err)+'，'+P.side(r.err)+' 1%。';
  notify(source==='auto'?'演示只入账，不画入本人证据图，也不用于结论。':
    result+(lo.length&&hi.length?(adjacent?'已有相邻的跨线点，可以填写区间结论。':'已有跨线的本人点。它们还不相邻，再选一个中间角。'):'目前只测到一侧，下一次往哪个方向找？'));
}
$('log').onclick=()=>add('manual');$('auto').onclick=()=>add('auto');
function showRow(id) {
  const r=rows.find(v=>v.id===id);if(!r)return;focusId=id;
  document.querySelectorAll('#graph [data-rid]').forEach(pt=>pt.setAttribute('r', Number(pt.dataset.rid)===id?7:5));
  document.querySelectorAll('#records tr').forEach(t=>{const selected=t.id==='row-'+id;t.classList.toggle('selected',selected);t.querySelector('button').setAttribute('aria-pressed',String(selected))});
  $('inspection').textContent='#'+String(id).padStart(2,'0')+' · '+r.angle+'° · '+fmt(r.err)+'（'+P.side(r.err)+' 1%） · '+(r.source==='manual'?'本人计时':'自动演示')+'。时标 ① '+r.start.toFixed(6)+' s，② '+r.end.toFixed(6)+' s。'+(r.source==='manual'&&!document.querySelector('#graph [data-rid=\"'+id+'\"]')?'该点在当前局部坐标外。':'');
}
const ns='http://www.w3.org/2000/svg';
function mark(type,attrs,parent,label){
  const e=document.createElementNS(ns,type);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
  if(label!==undefined)e.textContent=label;parent.append(e);return e;
}
function draw() {
  const pts=rows.filter(r=>r.source==='manual'), plot=$('graph');plot.replaceChildren();
  let xmin=0,xmax=90, ymin=0, inspectBand=false;
  const left=pts.filter(r=>r.err<=1).sort((a,b)=>b.angle-a.angle)[0];
  const right=pts.filter(r=>r.err>1).sort((a,b)=>a.angle-b.angle)[0];
  if($('zoom').checked&&pts.length){xmin=Math.max(0,Math.min(...pts.map(r=>r.angle))-1);xmax=Math.min(90,Math.max(...pts.map(r=>r.angle))+1)}
  if($('zoom').checked&&left&&right){
    xmin=Math.max(0,left.angle-1);xmax=Math.min(90,right.angle+1);inspectBand=true;
  }
  const visible=pts.filter(r=>r.angle>=xmin&&r.angle<=xmax);
  let yy=Math.max(1.6,Math.ceil(Math.max(0,...visible.map(r=>r.err))*1.15*10)/10);
  if(inspectBand){
    const v=visible.map(r=>r.err), pad=Math.max(.025,(Math.max(...v)-Math.min(...v))*.45);
    ymin=Math.max(0,Math.floor((Math.min(...v)-pad)*100)/100);
    yy=Math.ceil((Math.max(...v)+pad)*100)/100;
  }
  $('scope').textContent=($('zoom').checked&&pts.length)?'局部坐标：'+xmin+'–'+xmax+'°；仅显示 '+visible.length+' / '+pts.length+' 个本人点。':'';
  const px=x=>66+(x-xmin)/(xmax-xmin)*384,py=y=>136-(y-ymin)/(yy-ymin)*106;
  const line=(x1,y1,x2,y2,cls)=>mark('line',{x1,y1,x2,y2,class:cls},plot);
  const txt=(x,y,label,attrs={})=>mark('text',{x,y,...attrs},plot,label);
  txt(11,23,'误差 ε / %');line(66,30,66,136,'axis');line(66,136,450,136,'axis');
  txt(61,140,String(ymin),{'text-anchor':'end'});txt(61,34,String(yy),{'text-anchor':'end'});
  line(66,py(1),450,py(1),'limit');line(308,13,340,13,'limit');txt(347,23,'容差 1%',{class:'threshold'});
  let ticks=[xmin,Math.round(xmin+(xmax-xmin)/3),Math.round(xmin+2*(xmax-xmin)/3),xmax];
  for(const t of new Set(ticks)){line(px(t),136,px(t),141,'axis');txt(px(t),157,t+'°',{'text-anchor':'middle'})}
  txt(248,174,'释放角 θ₀',{'text-anchor':'middle'});
  for(const r of visible){
    const x=px(r.angle),y=py(r.err);
    const el=mark('circle',{cx:x,cy:y,r:r.id===focusId?7:5,'data-rid':r.id,class:r.err>1?'filled':'hollow'},plot);
    const caption='#'+r.id+' / '+r.angle+'° / '+fmt(r.err);
    if(inspectBand&&(r===left||r===right)){
      // Point labels face toward the interior at the limits (including 1° / 90°).
      const align=r===left ? (x<130?'start':'end') : (x>346?'end':'start');
      txt(x+(align==='end'?-8:8),y-11,'#'+r.id+' · '+r.angle+'°',{'text-anchor':align});
    }
    mark('title',{},el,caption); el.onclick=()=>showRow(r.id);
  }
}
$('zoom').onchange=()=>{draw(); if(focusId)showRow(focusId)};
$('claimForm').oninput=()=>{missingClaim=false;$('claimResult').textContent='区间已编辑。请核对这两个端点的本人记录。'};
$('claimForm').onsubmit=e=>{
  e.preventDefault();const l=Number($('boundL').value),h=Number($('boundH').value);
  const a=rows.find(r=>r.angle===l&&r.source==='manual'),b=rows.find(r=>r.angle===h&&r.source==='manual');
  let msg; missingClaim=false;
  if(!angleOk(l)||!angleOk(h)||l>=h)msg='区间写法：左端角度必须小于右端。';
  else if(!a||!b){missingClaim=true;msg='缺少对应角度的本人记录。自动演示或未测点不能作为端点。'}
  else if(a.err>1||b.err<=1)msg='这两次读数没有从「不超过」跨到「超过」。请对照记录本。';
  else if(h-l!==1)msg='两点已跨线，但相隔 '+(h-l)+'°。在中间补测，直到两点相邻。';
  else msg='证据成立：#'+a.id+' 与 #'+b.id+' 在 1° 网格上夹住分界。'+(a.err===1?'ε 恰等于 1% 的摆角为 '+l+'°。':'ε 恰等于 1% 的摆角在 ('+l+'°, '+h+'°) 内。')+h+'° 是首个超差的整数角，不是精确临界角。'+(prediction[0]<=l&&prediction[1]>=h?'这段落在你的预测范围内。':'这段不全在你的预测范围内。');
  $('claimResult').textContent=msg;
};
const csvFields=['record_id','source','guess_low_deg','guess_high_deg','release_angle_deg','length_m','gravity_m_s2','release_velocity_rad_s','damping','readout_noise','event1_left_s','event2_left_s','period_exact_s','period_small_s','relative_error_exact_pct','denominator','clock','model'];
function csv(){
  return [csvFields,...rows.map(r=>[r.id,r.source,...prediction,r.angle,P.L,P.g,0,0,0,r.start,r.end,r.t,P.t0,r.err,'period_exact_s','ideal_simulation','undamped_AGM_v1'])].map(row=>row.join(',')).join('\r\n')+'\r\n';
}
$('download').onclick=()=>{
  const url=URL.createObjectURL(new Blob([csv()],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download='pendulum-evidence.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
};
$('t0').textContent=P.t0.toFixed(6)+' s';draw();resetShot();
