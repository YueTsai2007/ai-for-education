(()=>{
 const D=JSON.parse(document.querySelector('#route-data').textContent), id=i=>document.getElementById(i), M=Object.fromEntries(D.modules.map(m=>[m.id,m])), K='v43.linear.routes.review.1';
 let state={route:'quick',done:{},first:null}, durable=true;
 try{const raw=localStorage.getItem(K); if(raw){const s=JSON.parse(raw); if(D.routes.some(r=>r.id===s.route)&&s.done&&typeof s.done==='object'&&(!s.first||(Array.isArray(s.first.vals)&&s.first.vals.length===4)))state=s;} localStorage.setItem(K,JSON.stringify(state));}catch{durable=false}
 function save(){try{localStorage.setItem(K,JSON.stringify(state))}catch{durable=false}}
 function render(){
  const r=D.routes.find(r=>r.id===state.route), keys=r.nodes, done=keys.filter(k=>state.done[k]);
  D.routes.forEach(z=>id(z.id).setAttribute('aria-pressed',String(z===r)));
  document.querySelectorAll('[data-node]').forEach(li=>{li.hidden=!keys.includes(li.dataset.node); li.querySelector('input').checked=!!state.done[li.dataset.node]});
  const correctChoice=state.probe==='contradiction', reason=state.why;
  const blocked=!!(state.probe && (state.probe!=='unsure'||state.repair==='unique') && (!correctChoice || reason==='zero') && state.repair!=='no-constraint');
  // An unelaborated correct answer may try C as a check, not as an earned pass.
  const ordered=((correctChoice && !blocked && reason!=='skip')||state.repair==='no-constraint')
     ? ['c',...(keys.includes('sc')?['sc']:[]),...keys.filter(k=>!['c','sc'].includes(k))]
     : keys;
  const postponed=blocked?['entry','c','sc','exit','flex']:[];
  const k=ordered.find(k=>!state.done[k]&&!postponed.includes(k)&&!(k==='entry'&&(reason==='equation'||state.repair==='no-constraint'))), m=M[k], name=r.id==='quick'?'快线':'补强线';
  id('route-label').textContent='此刻先做　/　'+r.budget+' 分钟'+name;
  id('next-title').textContent=m?m.title+' · '+m.minutes+' 分':(blocked?'先补入口，再交完整出口':'已无待推荐站，回看记录');
  id('next-action').textContent=m?m.objectives[0]:(blocked?'先把增广行读成等式，再做入口的换行校验。丙站与完整出口仍待办。':state.first?'看出口记录，决定下回先复查哪一行。':'没有出口首答，还不能核验这次复习。');
  if(k==='entry'){
   const row=document.createElement('span');row.className='equation-row';row.textContent='[0　0｜3]';
   id('next-action').replaceChildren('不查书，读出增广矩阵的这一行：',row,'把它念成等式。全部方程能同时成立吗？');
  }
  id('jump').href=m&&k!=='exit'?'#stop-'+k:(blocked&&!m?'#entry-probe':'#exit-sheet');
  const current=id('mark-current');current.checked=false;current.dataset.current=k||'';
  id('paper-check').hidden=!m||k==='exit';id('paper-task').hidden=!m||k==='exit';
  id('paper-task').textContent=k==='entry'?'在纸上写：________，因此 ________。':m?'在纸上留下：'+m.deliverable:'';
  const track=id('minute-track');track.replaceChildren();
  keys.forEach(z=>{const i=document.createElement('i');i.className=M[z].route_role==='support'?'support':(['exit','flex'].includes(z)?'tail':'');
    i.style.setProperty('--minutes',M[z].minutes);track.append(i)});
  if(r.budget<60){const i=document.createElement('i');i.className='pad';i.style.setProperty('--minutes',60-r.budget);track.append(i)}
  id('probe-actions').hidden=!!state.probe;
  id('probe-why').hidden=!correctChoice||!!reason;
  document.querySelectorAll('[data-why]').forEach(b=>{b.disabled=!!reason;b.setAttribute('aria-pressed',String(b.dataset.why===reason))});
  id('probe-repair').hidden=!state.probe||(correctChoice&&reason!=='zero');
  document.querySelectorAll('[data-probe]').forEach(b=>{b.disabled=!!state.probe;b.setAttribute('aria-pressed',String(b.dataset.probe===state.probe))});
  document.querySelectorAll('[data-repair]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.repair===state.repair)));
  id('probe-result').textContent=!state.probe?'':(correctChoice?'入口首答：选了「一定无解」。'+({equation:' 所选依据是等式矛盾。',zero:' 所选依据是左侧全零；这条规则仍需检验。',skip:' 理由跳过，未验证。'}[reason]||' 理由未提供。'):'入口首答：'+(state.probe==='unknown'?'选了「有未知数等于 3」。':'选择暂不判断，原因未定。')+' 先把符号还原为一句等式。');
  id('probe-decision').textContent=!state.probe?'':blocked?((state.repair==='unique'?'一行恒成立不能推出整组唯一。':'')+' 暂缓丙与完整出口。可以先做不依赖增广行的甲、乙、丁；或在此补一行再试。'):(state.repair==='no-constraint'?'换行校验已通过；入口首次仍保留原记录。':reason==='skip'||state.probe==='unsure'?'理由未核验。可按原顺序自选一站，或补看一行；出口照常可做。':!reason?'答案相符，理由未辨。可试丙站作检验，也可先补理由。':'本行的判断和依据相符。')+(reason==='skip'||(state.probe==='unsure'&&!state.repair)?'':r.id==='quick'?' 接着做丙，把右端改成参数检验。短线暂不追问两个解的差。':' 优先做丙，再做丙的支援：找出两个解，检查它们的差。')+' 识别一行不等于已经通过丙站。';
  id('budget').textContent=r.id==='quick'?'预算 30 分钟：入口 3 + 四站 16 + 出口 8 + 机动 3。快线省去四段加练，不深入换边、倍率对照、解的差与边界两侧。':'预算 60 分钟：入口 3 + 四站 16 + 加练 (8 + 8 + 8 + 6) + 出口 8 + 机动 3。两条线共用的四站只算一次。';
  id('print-hint').textContent=state.probe?'入口分诊：'+(blocked?'暂缓丙与完整出口；先做独立站。':(state.repair==='no-constraint'?'经换行校验恢复。':reason==='equation'?'本行结论与依据相符。':state.probe==='unsure'?'未判断，原因未核实。':'本行选项相符，理由未核实。'))+' 当前下一步：'+id('next-title').textContent+'。列表按章排列。':'';
  id('progress').textContent='本线自记 '+done.length+'/'+keys.length+' 站；'+(state.first?'出口首答已封存。':'未提交出口，未核验。')+(durable?' 此浏览器保存进度。':' 存储不可用，本次记录仅在此页保留。');
  if(state.first){
   let count=0;
   D.questions.forEach((q,i)=>{let el=id('answers').elements['q'+(i+1)],v=state.first.vals[i],ok=v===q.answer;
    el.value=v;el.disabled=true;if(ok)count++;
    id('r'+(i+1)).textContent=(ok?'数字相符。':'数字不符；核对 '+q.answer+'。')+q.reason;
   });
   id('alone').checked=!!state.first.alone;id('alone').disabled=true;id('submit').disabled=true;
   id('feedback').textContent='首答数字 '+count+'/4 相符；'+(state.first.alone?'无提示为本人自述':'未声明无提示')+'。纸面理由未自动核验；已见解析，同题重做不能计为新的独立证据。';
  }
 }
 // Read support on demand. This switch deliberately does not touch state or save().
 const example=id('once-example').querySelector('button');
 example.onclick=()=>{const p=id('example-copy');p.hidden=!p.hidden;example.setAttribute('aria-expanded',String(!p.hidden))};
 id('mark-current').onchange=e=>{const k=e.target.dataset.current;if(!k||!e.target.checked)return;state.done[k]=true;save();render()};
 D.routes.forEach(r=>id(r.id).onclick=()=>{state.route=r.id;save();render()});
 document.querySelectorAll('[data-read]').forEach(i=>i.onchange=()=>{state.done[i.dataset.read]=i.checked;save();render()});
 document.querySelectorAll('[data-probe]').forEach(b=>b.onclick=()=>{if(state.probe)return;state.probe=b.dataset.probe;save();render()});
 document.querySelectorAll('[data-why]').forEach(b=>b.onclick=()=>{if(!state.probe||state.why)return;state.why=b.dataset.why;save();render()});
 document.querySelectorAll('[data-repair]').forEach(b=>b.onclick=()=>{state.repair=b.dataset.repair;save();render()});
 id('jump').onclick=()=>{const target=document.querySelector(id('jump').hash+'>details');if(target)target.open=true;else if(id('jump').hash==='#entry-probe')id('entry-probe').open=true};
 id('answers').onsubmit=e=>{e.preventDefault();if(state.first)return;
 const vals=D.questions.map((q,i)=>Number(e.target.elements['q'+(i+1)].value.trim().replace(/[−–]/g,'-')));
 if(vals.some(v=>!Number.isFinite(v)))return;state.first={vals,alone:id('alone').checked};save();render()};
 document.documentElement.classList.add('enhanced');render();
})();
