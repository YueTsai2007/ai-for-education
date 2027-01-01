(() => {
  const $=id=>document.getElementById(id), all=s=>Array.from(document.querySelectorAll(s));
  let v='top', s=2, t=0, predicted=null, checked=false, writing=false;
  const names={top:'俯视',oblique:'斜视总图',side:'侧视整面',section:'正视 b₂ = 1 剖面'};
  const notes={top:'沿 b₃ 轴往下看，只留下 (b₁, b₂)。',oblique:'平行投影；粗绿线是切片位置。为便于比较，点与轴均保留可见，不按遮挡隐藏。',side:'沿 b₂ 轴看整张面：绿色区域叠加了不同深度。与正视剖面用同一镜头、同一刻度。',section:'只保留 b₂ = 1 的截面，横读 b₁、竖读 b₃。轴的单位长度相同。'};
  const signed=x=>x>0?'+'+x:String(x).replace('-','−'), fmt=u=>'('+u.join(', ').replaceAll('-','−')+')';
  function show(){
    const b=Lab.target(s),d=Lab.residual(b),u=Lab.input(t);
    $('geometry').innerHTML=Lab.draw(v,s);$('stageTitle').textContent=names[v]+'：输出目标 b 与平面参照 q。'+notes[v]+(v==='section'?'横坐标均为 2，参照 q 的高度 1；目标 b 的高度 '+s+'。':'');
    const depthWitness=v==='side'&&checked?' 此时面上点 '+fmt([2,2-s,s])+' 与目标 b = '+fmt(b)+' 的侧影重合。'+(d?'两者的 b₂ 不同。':'此时它就是 b 本身。'):'';
    $('camnote').textContent=notes[v]+depthWitness;$('surfaceText').textContent=v==='section'?'截面交线':'可达面（局部）';$('surfaceKey').classList.toggle('cut-key',v==='section');all('[data-v]').forEach(k=>{k.disabled=!predicted&&k.dataset.v!=='top';k.setAttribute('aria-pressed',String(k.dataset.v===v));});
    $('observation').hidden=!predicted;$('heightCheck').hidden=v!=='section'||checked;$('height').disabled=!checked;$('heightHint').textContent=checked?'只改 s；A 与整张输出平面不变。':'先在正视剖面读出两个高度，再改 s。';
    $('mem').textContent=checked?'输出 b = '+fmt(b)+'。竖直差 Δ = s − 1 = '+signed(d)+'（沿 b₃ 轴）；最短距离 '+(d?'1/√3':'0')+'。消元末行 0 = '+signed(d)+'。秩 A / 增广秩：2 / '+(d?3:2)+'。':'';
    $('inputs').hidden=!checked;$('inGeo').innerHTML=Lab.draw('source',s,t);$('param').disabled=!!d;
    $('rule').textContent=d?'解集 ∅。目标不在输出面上；不是只有零向量这一个解。':'u(t) = (2 − t, 1 − 2t, t)，t 可取任意实数。下列三个值只用来取样。';
    $('inputval').textContent=d?'没有输入解。':'输入 u = '+fmt(u)+'；验算 A u = '+fmt(Lab.apply(u))+'。沿解线多走一步就加 k = (−1, −2, 1)；Ak = 0，所以输出不变。所有 tk 组成 A 的零空间。';
  }
  all('[data-p]').forEach(k=>k.addEventListener('click',()=>{
    if(predicted)return;predicted=k.dataset.p;all('[data-p]').forEach(b=>{b.setAttribute('aria-pressed',String(k===b));b.disabled=true;});
    $('predmsg').textContent=predicted==='yes'?'你把屏上的重合当成了空间重合。先别改点：按「正视剖面」，读出两个高度。':'俯视没有给出第三个坐标。按「正视剖面」，看看缺掉的证据。';show();document.querySelector('[data-v="section"]').focus();
  }));
  all('[data-v]').forEach(k=>k.addEventListener('click',()=>{v=k.dataset.v;show();}));
  $('heightCheck').addEventListener('submit',e=>{e.preventDefault();
    const q=nums($('qRead').value,1),b=nums($('bRead').value,1);
    if(!q||!b||q[0]!==1||b[0]!==2){$('readMsg').textContent='沿 b₁ = 2 的竖线分别找实点 q、圆环 b，再向左对齐纵轴的刻度。';return;}
    checked=true;show();$('height').focus();
  });
  $('height').addEventListener('change',()=>{s=Number($('height').value);show();});
  $('param').addEventListener('change',()=>{t=Number($('param').value);show();});
  $('paperStart').addEventListener('click',()=>{writing=!writing;$('bench').hidden=writing;$('quiz').hidden=!writing;$('paperStart').textContent=writing?'返回观测台':'收起图，开始作答 →';$('static').hidden=writing;$('quizmsg').textContent='';if(writing)$('ansS').focus();else $('paperStart').focus();});
  function nums(str,howMany){const raw=str.trim().replaceAll('−','-').replace(/^[（(]|[）)]$/g,'').split(/[，,、\s]+/);
    return raw.length===howMany&&raw.every(a=>/^[+-]?\d+$/.test(a)&&Number.isSafeInteger(+a)&&Math.abs(+a)<=1e9)?raw.map(Number):null;}
  $('quiz').addEventListener('input',()=>$('quizmsg').textContent='');
  $('quiz').addEventListener('submit',ev=>{ev.preventDefault();const h=nums($('ansS').value,1),u=nums($('ansU').value,3),w=nums($('ansV').value,3),eye=$('ansEye').value;
    const ok=a=>Lab.apply(a).every((x,i)=>x===[-1,2,-3][i]);
    $('quizmsg').textContent=!h||!u||!w||!eye?'请填完四项。示例输入格式：0, 0, 0（每项整数绝对值不超过十亿）。':h[0]!==-3?'先由输出的前两项算出可达高度：第三项等于第一项减第二项。':!ok(u)||!ok(w)?'高度正确。把两组输入分别乘回 A，检查每个输出分量。':u.every((x,i)=>x===w[i])?'这两个输入相同。任选另一个 u₃，再解前两行。':eye!=='no'?'两组不同输入都已验回。再想：俯视留下的是哪两个分量？':'核对通过：两组不同输入都产生 (−1, 2, −3)。输出面没有变；改变目标时，所求的输入集合可以改变。俯视丢掉高度。';});
  show();
})();
