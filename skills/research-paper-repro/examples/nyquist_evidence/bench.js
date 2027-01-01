/* Original graphic. The offline reader inspects published rows, never solves sinc. */
window.PAPER_LAB_MOUNT = function(root, D) {
  const E = D.evidence, css = document.createElement('style');
  css.textContent = `
  .witness{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(210px,1fr);background:#173a37;color:#f6f7e9;border-top:4px solid #315d54}
  .witness figure{margin:0;min-width:0;padding:16px clamp(10px,2.5vw,26px) 13px}.witness figcaption{display:flex;justify-content:space-between;gap:7px;color:#d1e3cc;font:600 12px/1.6 ui-monospace,monospace}.witness aside{border-left:1px solid #607c70;padding:clamp(16px,2.6vw,28px);align-self:stretch;display:flex;flex-direction:column;justify-content:center}.witness aside strong{font:italic 38px/1 Georgia,serif;color:#e4ba86}.witness aside h3{font-family:var(--serif);font-size:21px}.witness aside p{font-size:14px;color:#d2e0d3}
  .witness button{color:#e4eee4;border-color:#829c8c}.witness button[aria-pressed=true]{background:#e4ece1;color:#173a37}.witness button:hover{color:#152e28}
  .witness svg,.paired svg{width:100%;display:block}.witness figure .actions{margin-top:7px}.witness .key{font-size:12px;color:#deeadf;margin:4px 0}.strip{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin:8px 0}.strip a{font-size:13px}
  .worktop{margin-top:28px;padding-top:15px;border-top:1px solid var(--ink)}.prediction{margin:8px 0 16px;padding:12px 15px;border-left:3px solid #ab4928;background:#f1e9db}.prediction summary{font-size:15px}.prediction p{color:var(--ink)}.config{display:flex;gap:10px 16px;flex-wrap:wrap;align-items:end;padding:10px 0}.config label{font-size:13px;font-weight:650}.config select{margin-left:3px}
  .paired{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.panel{min-width:0;border-top:2px solid var(--ink);padding-top:7px}.panel header{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}.letters{color:var(--accent);font:italic 28px Georgia,serif}.panel header h3{font-family:var(--serif);font-size:20px}.panel figure{margin:0}.panel figcaption{font-size:12px;color:var(--soft)}.panel .metric{display:flex;justify-content:space-between;align-items:baseline;gap:6px;border-top:1px solid var(--rule);padding:6px 0}.metric b{font:600 21px ui-monospace,monospace}.metric a{font-size:12px}.probe{display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px;padding:10px 0}.probe input{min-width:90px;max-width:320px;flex:1;accent-color:var(--teal)}.probe output{font:600 15px ui-monospace,monospace}.scaleNote{font-size:13px;color:var(--soft)}.trace-read{font-size:14px;font-variant-numeric:tabular-nums}.trace-read th,.trace-read td{text-align:right}.trace-read th:first-child,.trace-read td:first-child{text-align:left}.trace-read caption{text-align:left;font-weight:650}
  @media(max-width:700px){.witness .actions{gap:5px}.witness .actions button{padding:6px 8px;font-size:13px;min-height:44px}.witness{grid-template-columns:1fr}.witness aside{border-left:0;border-top:1px solid #607c70;padding:12px 15px}.witness aside strong{display:none}.witness aside h3{font-size:17px;margin:0}.witness aside p{margin:4px 0 0}.paired{grid-template-columns:1fr;gap:14px}.metric b{font-size:18px}.worktop{margin-top:20px}}

.witness{display:block;background:transparent;border:0;color:var(--ink)}.witness figure{padding:0;margin:1em 0 .5em}.witness figcaption{display:block;font:normal 14px/1.6 system-ui,sans-serif;color:var(--soft)}.witness aside{display:block;border:0;padding:.4em 0;max-width:40em}.witness aside p,.witness .key{color:var(--soft)}.witness button{color:var(--ink);border-color:#afb6af;background:transparent}.witness button[aria-pressed=true]{color:var(--ink);border-color:var(--ink);background:#eeeee8;text-decoration:underline}.witness svg{border-bottom:1px solid var(--rule)}
.prediction{background:transparent;border:0;padding:0}.worktop,.panel,.panel .metric{border-color:var(--rule)}.panel header h3{font-size:1.05rem}.metric b{font:600 1.04rem ui-monospace,monospace}.paired{margin:1em 0}.probe{margin:1.2em 0 .2em}.section-prose{max-width:40em;margin:1em 0}.config select{padding:4px;min-height:34px}
  `;
  document.head.append(css);
  root.innerHTML = `
  <div class="witness"><p class="exposition">看一眼实线经过的八个圆点。把每秒五次起伏换成两次，再看：有没有哪一个圆点落在线外？</p><figure>
  <svg id="witness" role="img" aria-label="7 Hz 的八个固定采样点与所选的连续候选波"></svg>
  <figcaption><b>图 1</b>　横轴为时间（秒），纵轴为归一化幅度。○ 是固定样本；<span id="witness-key" aria-live="polite">当前仅显示实线：5 Hz 原波。</span></figcaption>
  <div class="actions" id="tones" role="group" aria-label="连续候选波"><button data-tone="5" aria-pressed="true">5 Hz 原波</button><button data-tone="2" aria-pressed="false">2 Hz 候选</button><button data-tone="both" aria-pressed="false">叠看两条</button></div><details><summary>逐点核对图 1</summary><div class="scroll"><table><caption>八个采样时刻：两条连续候选波的幅度（无量纲，保留六位小数）</caption><thead><tr><th scope="col">时刻 / 秒</th><th scope="col">5 Hz 原波</th><th scope="col">2 Hz 候选</th></tr></thead><tbody id="witness-data"></tbody></table></div></details></figure>
  <aside><p>在采样时刻，两条波经过同一点；在两点之间，它们走过的起伏次数不同。仅靠这八个点，不能判断是哪一条。</p><p id="witness-note" aria-live="polite"></p></aside></div>
  <div class="strip"><small>SHANNON / 1949　·　独立示例，未运行原作者代码</small><a href="#claims">核对原文与推论 ↓</a></div>
  <section class="worktop"><small>02　/　控制变量</small><h2>多加几项，能把原波找回来吗？</h2>
  <p>K=40 表示只取最近采样点及其左右各 40 点，共 81 项。两组共享同一输入和评价时刻；让 A、B 之间只差一个条件。</p>
  <details class="prediction"><summary>先猜：从半窗 40 加到 160，哪组能明显减小对原波的误差？</summary><p class="actions" id="bets"><button data-bet="safe">16 Hz 组</button><button data-bet="both">两组都能</button><button data-bet="neither">两组都不能</button></p><p id="bet-note" aria-live="polite"></p></details>
  <div class="actions" id="modes"><button data-mode="window" aria-pressed="true">① 只改窗宽</button><button data-mode="rate" aria-pressed="false">② 只改采样率</button></div>
  <div class="config"><details id="rate-wrap"><summary>更换本组固定条件</summary><label>固定采样率 <select id="fixed-fs"><option value="16">16 Hz</option><option value="7">7 Hz</option></select></label></details>
  <label id="target-wrap">B 的半窗 <select id="new-k"><option value="160">160 点</option><option value="80">80 点</option></select></label>
  <label id="k-wrap" hidden>固定半窗 <select id="fixed-k"><option>40</option><option>80</option><option selected>160</option></select> 点</label></div>
  <div id="design" class="subtle" aria-live="polite"></div><div class="paired" id="pair"></div>
  <label class="scaleNote"><input type="checkbox" id="zoom"> 放大 16 Hz 组残差（轴从 ±2.1 改为 ±0.014，放大 150 倍；读数不变，不与未放大组比线高）</label>
  <p class="section-prose">两幅图比较的是整条曲线。若要检验一个瞬间，请将下方读数移到同一个时刻，比较原波、重建和两者之差。</p><div class="probe"><label for="time">联动探针 · 时刻</label><input type="range" min="0" max="100" step="1" value="13" id="time"><output id="time-value" for="time"></output></div>
  <div class="scroll"><table class="trace-read"><caption id="probe-caption"></caption><thead><tr><th>组</th><th>原波 x</th><th>重建 ŷ</th><th>残差 ŷ−x</th></tr></thead><tbody id="probe-rows"></tbody></table></div>
  <p class="subtle">均方根误差 RMSE 使用全部 101 个残差，不是探针这一点。每个数值都来自发布版实跑；切换预设仅查看快照。<a href="#ledger">六组摘要、逐点数据与代码 ↓</a></p></section>`;
  const $ = s => root.querySelector(s);
  const vals = E.records, S = E.summary, ns = 'http://www.w3.org/2000/svg';
  // Link to the exact published row, never the row number from another display order.
  const rowFor=(rate,k)=>S.findIndex(row=>row[0]===rate&&row[1]===k);
  const negative=document.createElement('p');
  negative.className='subtle';
  negative.append('加窗不保证更准。固定 7 Hz，对同一 2 Hz 候选的 RMSE：');
  for(const [j,k] of [80,160].entries()){
    const i=rowFor(7,k),a=document.createElement('a');
    a.href='#summary-'+i; a.textContent='K='+k+'：'+S[i][3].toFixed(6);
    if(j)negative.append(' → ');negative.append(a);
  }
  negative.append('。后者反而更大；这不是对原定理的反驳。');
  document.querySelector('#claim-indistinguishable').append(negative);
  let tone='5', mode='window';
  function press(parent, key, value){$(parent).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[key]===value)));}
  function elem(parent,tag,attrs,txt){const node=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);if(txt!==undefined)node.textContent=txt;parent.append(node);return node;}
  function frame(svg,height,lim,dark,isResidual){
    svg.replaceChildren();
    const width=Math.max(230,Math.floor(svg.getBoundingClientRect().width)), left=dark?38:52,right=18,top=14,bot=height-27;
    svg.setAttribute('viewBox',`0 0 ${width} ${height}`);
    const x=t=>left+t*(width-left-right),y=a=>(top+bot)/2-a*(bot-top)/(2*lim);
    const ink='#435951',grid='#d2d8cd';
    const text=(xx,yy,v,anchor)=>elem(svg,'text',{x:xx,y:yy,fill:ink,'font-size':11,'font-family':'monospace','text-anchor':anchor},v);
    const line=(x1,x2,y1,y2,color,extra={})=>elem(svg,'line',{x1,x2,y1,y2,stroke:color,...extra});
    const tick=isResidual?lim:1;
    for(const v of [-tick,0,tick]){line(left,width-right,y(v),y(v),grid);text(left-8,y(v)+4,String(v),'end');}
    for(const t of [0,.25,.5,.75,1]){line(x(t),x(t),top,bot,grid,{'stroke-dasharray':'1 5'});text(x(t),height-9,t===1?'1 s':String(t),'middle');}
    function path(points,stroke,dash,weight){elem(svg,'polyline',{points:points.map(p=>x(p[0]).toFixed(2)+','+y(p[1]).toFixed(2)).join(' '),fill:'none',stroke,'stroke-width':weight,'stroke-linejoin':'round','stroke-dasharray':dash||'none'});}
    return {x,y,path,line,top,bot};
  }
  function drawWitness(){
    const svg=$('#witness'),f=frame(svg,Math.max(174,Math.min(258,svg.clientWidth*.46)),1.2,true,false);
    // Include the actual acquisition instants as vertices, not just the evaluation grid.
    const points=vals.slice(0,101).map(r=>[r[3],r[4],r[5]])
      .concat(E.samples.slice(1,-1)).sort((a,b)=>a[0]-b[0]);
    if(tone!=='2')f.path(points.map(r=>[r[0],r[1]]),'#96401e','',2.3);
    if(tone!=='5')f.path(points.map(r=>[r[0],r[2]]),'#1e6159','6 4',2.4);
    $('#witness-data').replaceChildren(...E.samples.map(([t,a,b],i)=>{const r=document.createElement('tr');for(const [j,v] of [i+'/7',a.toFixed(6),b.toFixed(6)].entries()){const c=document.createElement(j?'td':'th');if(!j)c.scope='row';c.textContent=v;r.append(c);}return r;}));
    E.samples.forEach(([t,y])=>elem(svg,'circle',{cx:f.x(t),cy:f.y(y),r:4.4,fill:'#fffefa',stroke:'#23372f','stroke-width':2}));
    $('#witness-key').textContent=tone==='5'?'当前仅显示实线：5 Hz 原波。':tone==='2'?'当前仅显示虚线：2 Hz 候选。':'当前叠加实线（5 Hz 原波）与虚线（2 Hz 候选）。';
    $('#witness-note').textContent=tone==='5'?'':tone==='2'?'八个点都没动。叠看两条线，再看点与点之间。':'不止这两条。试想 9 Hz：每隔 1/7 秒，它比 2 Hz 恰好多走一整圈。';
  }
  function signed(v){return v===0?'0':Math.abs(v)<1e-4?v.toExponential(3):v.toFixed(6);}
  function draw(){
    const k=+$('#fixed-k').value, fs=+$('#fixed-fs').value, ki=+$('#new-k').value, idx=+$('#time').value;
    const cases=mode==='window'?[[fs,40],[fs,ki]]:[[16,k],[7,k]];
    $('#rate-wrap').hidden=$('#target-wrap').hidden=mode!=='window';$('#k-wrap').hidden=mode!=='rate';
    $('#design').textContent=mode==='window'?`锁定 ${fs} Hz。A 用 81 项；B 用 ${2*ki+1} 项。采样点不变。`:`锁定 K = ${k}（${2*k+1} 项）。从 16 降至 7 Hz；项数相同，物理窗时长不同。`;
    $('#time-value').textContent=(idx*.01).toFixed(2)+' s';$('#time').setAttribute('aria-valuetext',$('#time-value').textContent);
    $('#probe-caption').textContent='同步读数 · t = '+$('#time-value').textContent+'（归一化幅度）';$('#probe-rows').replaceChildren();
    $('#zoom').disabled=!cases.some(c=>c[0]===16);
    $('#pair').replaceChildren();
    cases.forEach(([rate,span],j)=>{
      const letter=j?'B':'A', data=vals.filter(r=>r[0]===rate&&r[1]===span), r=data[idx], metric=S.find(s=>s[0]===rate&&s[1]===span)[2];
      const zoom=rate===16&&$('#zoom').checked,lim=zoom?.014:2.1;
      const mixedScale=mode==='rate' && $('#zoom').checked;
      const axisNote=zoom?'纵轴 ±0.014 · 放大 ×150':mixedScale?'纵轴 ±2.1 · 未放大':'共同纵轴 ±2.1';
      const pane=document.createElement('div');pane.className='panel';
      pane.innerHTML=`<header><span class="letters">${letter}</span><h3>${rate} Hz · 半窗 ${span}</h3></header><figure><figcaption>幅度（无量纲）　实线：原波　虚线：重建</figcaption><svg role="img" aria-label="${letter}组原波和重建随时间的曲线"></svg></figure><figure><figcaption>残差 ŷ−x（幅度）　${axisNote}</figcaption><svg role="img" aria-label="${letter}组有符号残差与零线"></svg></figure><div class="metric"><small>封存 RMSE · 全部时刻</small><b>${metric.toFixed(6)}</b><a href="#summary-${rowFor(rate,span)}" aria-label="核查封存底稿：${rate} Hz，半窗 ${span}">核查本行 ↘</a></div>`;
      $('#pair').append(pane);
      const [wave,res]=pane.querySelectorAll('svg');
      const w=frame(wave,124,1.1,false,false),f=frame(res,105,lim,false,true);
      w.path(data.map(x=>[x[3],x[4]]),'#25463e','',2.8);w.path(data.map(x=>[x[3],x[6]]),'#aa421e','5 3',1.8);
      f.path(data.map(x=>[x[3],x[7]]),'#8e381c','',2);
      for(const [svg,chart,val] of [[wave,w,r[6]],[res,f,r[7]]]){chart.line(chart.x(r[3]),chart.x(r[3]),chart.top,chart.bot,'#596f62',{'stroke-dasharray':'2 2'});elem(svg,'circle',{cx:chart.x(r[3]),cy:chart.y(val),r:3.7,fill:'#fff',stroke:'#5a452f','stroke-width':2});}
      const tr=document.createElement('tr');for(const txt of [letter,signed(r[4]),signed(r[6]),signed(r[7])]){const td=document.createElement('td');td.textContent=txt;tr.append(td);}$('#probe-rows').append(tr);
    });
  }
  $('#tones').onclick=e=>{const b=e.target.closest('[data-tone]');if(!b)return;tone=b.dataset.tone;press('#tones','tone',tone);drawWitness();};
  $('#modes').onclick=e=>{const b=e.target.closest('[data-mode]');if(!b)return;mode=b.dataset.mode;press('#modes','mode',mode);draw();};
  $('#bets').onclick=e=>{const b=e.target.closest('[data-bet]');if(!b)return;press('#bets','bet',b.dataset.bet);$('#bet-note').textContent=b.dataset.bet==='safe'?'用两组数据检验你的预测：固定 16 Hz 比较，再只把固定组换成 7 Hz。':b.dataset.bet==='both'?'先检验 7 Hz 组：窗加宽后，残差是否还和原波振幅同量级？':'先检验 16 Hz 组：把探针移到采样点之间，再比较 A、B 的全段 RMSE。';};
  for(const id of ['#fixed-fs','#fixed-k','#new-k','#time','#zoom'])$(id).oninput=draw;
  drawWitness();draw();let pending;window.addEventListener('resize',()=>{cancelAnimationFrame(pending);pending=requestAnimationFrame(()=>{drawWitness();draw();});});
};
