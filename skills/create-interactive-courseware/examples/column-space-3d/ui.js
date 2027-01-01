(() => {
  const $=id=>document.getElementById(id), all=s=>Array.from(document.querySelectorAll(s));
  let v='top', s=2, t=0, predicted=null, checked=false, writing=false, step=0, page='#output-slide', demoNeedsCompatible=false;
  const names={top:'俯视',oblique:'斜视总图',side:'侧视整面',section:'正视 b₂ = 1 剖面'};
  const notes={top:'沿 b₃ 轴往下看，只留下 (b₁, b₂)。',oblique:'平行投影；粗绿线是切片位置。为便于比较，点与轴均保留可见，不按遮挡隐藏。',side:'沿 b₂ 轴看整张面：绿色区域叠加了不同深度。与正视剖面用同一镜头、同一刻度。',section:'只保留 b₂ = 1 的截面，横读 b₁、竖读 b₃。轴的单位长度相同。'};
  const signed=x=>x>0?'+'+x:String(x).replace('-','−'), fmt=u=>'('+u.join(', ').replaceAll('-','−')+')';
  // Read the *rendered* pair, not just the requested camera or target. Graphs
  // can look identical from above even when they belong to different trials.
  function currentPair(){
    const marks=['q','b'].map(id=>$('geometry').querySelector('[data-role="'+id+'"]'));
    return marks.every((m,i)=>{
      if(!m||m.dataset.frame!==v+':'+s)return false;
      const p=Lab.project(i?Lab.target(s):Lab.plane(2,1),v);
      return ['cx','cy'].every((k,j)=>m.hasAttribute(k)&&Math.abs(Number(m.getAttribute(k))-p[j])<.001);
    });
  }
  function readPair(){
    const fresh=currentPair(), tag=['对照甲','对照乙','初始组'][s];
    $('point-note').hidden=!predicted;
    if(!fresh){
      $('camnote').textContent='图版 01 · 当前点对未核实。请重新选择观察方向，再读标记。';
      $('stageTitle').textContent='当前视图缺少或不匹配的点对，不能读数。';
      $('point-reading').textContent='这不是当前条件下可核验的 b、q 点对；不沿用上次读数。';
    }else{
      const yes=s===1, depth=2-s;
      $('point-reading').textContent='图版 01 · '+tag+' / '+names[v]+' · 圆环 b、实点 q：'+
        (v==='top'?'横、纵位置都读作 (2, 1)。镜头舍去了高度；即使套在一起，也不能由这幅图断言空间重合。':
        v==='side'?('镜头舍去深度 b₂。'+(yes?'此时 b 与 q 确实是同一点，但不能只拿阴影作证。':checked?'与圆环同影的面上点深度为 '+depth+'，不是目标的深度 1。':'同影的面上点不一定在目标的深度；切到 b₂ = 1 再读。')):
        v==='section'?'深度同为 1，横坐标同为 2。只需比较纵轴高度：'+(yes?'两标记重合。':'圆环在实点'+(s>1?'上方。':'下方。')):
        '沿粗线寻找固定深度的切口。斜视只帮助定位；要量高度，请在正视剖面的刻度上读。');
    }
    return fresh;
  }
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
    $('camera-tools').hidden=!predicted;
    $('preds').hidden=!!predicted;
    $('question').classList.toggle('answered',!!predicted);
    $('height-tools').hidden=!checked;
    $('paper').hidden=!checked;
    all('[data-v]').forEach(k=>k.hidden=!!predicted&&!checked&&k.dataset.v!=='section');
    $('observation').querySelector('h2').textContent=checked?'只改目标高度，会怎样？':'在同一个横坐标，读两个高度。';
    $('observation').querySelector('div>p:not(.eyebrow)').textContent=checked?'换一个 s，用圆环与实点核对相容条件。':'选「正视剖面」，沿 b₁ = 2 的竖线读 q 和 b。';
    readPair();
  }

  all('[data-p]').forEach(k=>k.addEventListener('click',()=>{
    if(predicted)return;predicted=k.dataset.p;all('[data-p]').forEach(b=>{b.setAttribute('aria-pressed',String(k===b));b.disabled=true;});
    $('predmsg').textContent=predicted==='yes'?'你的预测：能。让剖面的高度检验它。':'你的预测：不能。俯视没有给出高度。';show();document.querySelector('[data-v="section"]').focus();
  }));
  all('[data-v]').forEach(k=>k.addEventListener('click',()=>{v=k.dataset.v;show();}));
  $('heightCheck').addEventListener('submit',e=>{e.preventDefault();
    if(v!=='section'||!readPair()){$('readMsg').textContent='当前剖面没有可核验的点对，不能确认读数。';return;}
    const q=nums($('qRead').value,1),b=nums($('bRead').value,1);
    if(!q||!b||q[0]!==1||b[0]!==2){$('readMsg').textContent='沿 b₁ = 2 的竖线分别找实点 q、圆环 b，再向左对齐纵轴的刻度。';return;}
    checked=true;show();$('height').focus();
  });
  $('height').addEventListener('change',()=>{demoNeedsCompatible=false;s=Number($('height').value);show();});
  $('param').addEventListener('change',()=>{t=Number($('param').value);show();});
  // One sheet at a time; only the current question participates in tab order.
  // Native links and Back retain their meaning. No arrow key is stolen from a form.
  const sheets={'#output-slide':'output','#inputs':'inputs','#paper':'paper'};
  function present(hash,focus=true){
    const id=sheets[hash]&&checked?hash:'#output-slide';
    if(id!=='#paper'&&writing){
      writing=false;$('quizmsg').textContent='';$('bench').hidden=false;$('static').hidden=false;$('quiz').hidden=true;
      $('paperStart').textContent='开始作答 →';
    }
    page=id;step=0;
    document.documentElement.dataset.slide=sheets[id];
    renderSteps();
    if(focus)$(id.slice(1)).focus({preventScroll:true});
    window.scrollTo(0,0);
  }

  // A skip link is a focus movement, not an asynchronous slide transition.
  // Replacing the address synchronously avoids a queued hashchange stealing
  // focus back from the learner's very next Tab.
  document.querySelector('a.reader-jump[href="#predict-title"]').addEventListener('click',e=>{
    e.preventDefault();
    present('#output-slide',false);
    if(location.hash && location.hash!=='#output-slide')history.replaceState(null,'','#output-slide');
    $('predict-title').focus();
  });
  window.addEventListener('hashchange',()=>{if(location.hash==='#predict-title'){present('#output-slide',false);$('predict-title').focus()}else present(location.hash)});
  $('paperStart').addEventListener('click',()=>{
    writing=!writing;$('bench').hidden=writing;$('quiz').hidden=!writing;
    $('paperStart').textContent=writing?'回看输出图':'开始作答 →';$('static').hidden=writing;$('quizmsg').textContent='';
    if(writing)$('ansS').focus();else {moveTo('#output-slide');}
  });

  const cue=msg=>$('slidecue').textContent=msg;
  function renderSteps(){
    document.documentElement.dataset.step=step;
    $('folio').textContent=({'#output-slide':'01 / 03　观察','#inputs':'02 / 03　解释','#paper':'03 / 03　迁移'})[page]+(page==='#inputs'?'　·　'+(step+1)+'/3':'');
    all('.input-fragment').forEach(el=>{
      const showNow=Number(el.dataset.step)<=step, wasHidden=el.hidden;
      el.hidden=!showNow;
      if(showNow&&wasHidden){el.classList.remove('appear');void el.offsetWidth;el.classList.add('appear');}
    });
    cue('');
  }
  function moveTo(id){
    if(id===page)return;
    present(id);
    history.pushState(null,'',id);
  }
  function advance(dir){
    if(dir<0){
      if(page==='#inputs'&&step>0){step--;renderSteps();return;}
      if(page==='#inputs'){moveTo('#output-slide');return;}
      if(page==='#paper'&&writing){writing=false;$('quiz').hidden=true;$('quizmsg').textContent='';$('bench').hidden=false;$('static').hidden=false;cue('已隐藏答题，继续向左返回解释。');return;}
      if(page==='#paper'){moveTo('#inputs');step=2;renderSteps();return;}
      cue('已经是第一页。');return;
    }
    if(page==='#output-slide'){
      if(!predicted){predicted='skip';$('predmsg').textContent='未作预测 · 演示：图上重合还不能断定两个点在空间中重合。';show();cue('下一步用同一空间的剖面检验。');return;}
      if(!checked&&v!=='section'){v='section';show();cue('现在读同一竖线上的两个高度。');return;}
      if(!checked){if(!readPair()){cue('当前标记无法核实，请重新选择剖面。');return;}checked=true;demoNeedsCompatible=true;show();$('predmsg').textContent+=' 未提交读数 · 演示读数：q 高度为 1，b 高度为 2。';cue('这组读数来自演示，不记作你的作答。');return;}
      if(demoNeedsCompatible){demoNeedsCompatible=false;s=1;$('height').value='1';show();cue('演示：只把目标高度移至 1；圆环落在平面上。下一步寻找输入。');return;}
      moveTo('#inputs');return;
    }
    if(page==='#inputs'){
      if(step<2){step++;renderSteps();return;}
      moveTo('#paper');return;
    }
    if(!writing){$('paperStart').click();$('quiz').classList.add('appear');return;}
    cue('这是最后一页。完成四项并核对自己的证据。');
  }
  const interactive='button,input,select,textarea,label,a,summary,[contenteditable=true],svg';
  const stopped=e=>e.target instanceof Element&&e.target.closest(interactive);
  document.addEventListener('keydown',e=>{
    if(stopped(e)||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.isComposing||e.keyCode===229||e.repeat)return;
    if(['ArrowRight','PageDown',' ','ArrowLeft','PageUp'].includes(e.key)){
      e.preventDefault();advance(['ArrowLeft','PageUp'].includes(e.key)?-1:1);
    }
  });
  // Validate input on the pointer sequence, not on the compatibility click.
  // A browser can synthesize a click after pointerup with a different pointerId
  // or after layout/scroll has settled. Track the whole path (including a drag
  // which returns to its starting point) and consume the completed gesture once.
  let contact=null, completed=null;
  const clearGesture=()=>{contact=null;completed=null;};
  const beyond=(e,g)=>Math.hypot(e.clientX-g.x,e.clientY-g.y)>8;
  document.addEventListener('pointerdown',e=>{
    clearGesture();
    if(!e.isPrimary||e.button!==0||stopped(e))return;
    contact={x:e.clientX,y:e.clientY,id:e.pointerId,moved:false,selection:String(getSelection())};
  });
  document.addEventListener('pointermove',e=>{
    if(contact&&e.pointerId===contact.id&&beyond(e,contact))contact.moved=true;
  });
  document.addEventListener('pointerup',e=>{
    const g=contact;contact=null;completed=null;
    if(!g||!e.isPrimary||e.pointerId!==g.id||e.button!==0||g.moved||beyond(e,g)||stopped(e))return;
    completed={selection:g.selection,at:performance.now()};
  });
  document.addEventListener('pointercancel',clearGesture);
  document.addEventListener('wheel',clearGesture,{passive:true});
  document.addEventListener('contextmenu',clearGesture);
  window.addEventListener('blur',clearGesture);
  document.addEventListener('click',e=>{
    const g=completed;completed=null;
    if(!g||!e.isTrusted||e.button!==0||stopped(e)||performance.now()-g.at>1000||
       (String(getSelection()).length>0&&String(getSelection())!==g.selection))return;
    advance(1);
  });

  present('#output-slide',false);
  function nums(str,howMany){const raw=str.trim().replaceAll('−','-').replace(/^[（(]|[）)]$/g,'').split(/[，,、\s]+/);
    return raw.length===howMany&&raw.every(a=>/^[+-]?\d+$/.test(a)&&Number.isSafeInteger(+a)&&Math.abs(+a)<=1e9)?raw.map(Number):null;}
  $('quiz').addEventListener('input',()=>$('quizmsg').textContent='');
  $('quiz').addEventListener('submit',ev=>{ev.preventDefault();const h=nums($('ansS').value,1),u=nums($('ansU').value,3),w=nums($('ansV').value,3),eye=$('ansEye').value;
    const ok=a=>Lab.apply(a).every((x,i)=>x===[-1,2,-3][i]);
    $('quizmsg').textContent=!h||!u||!w||!eye?'请填完四项。示例输入格式：0, 0, 0（每项整数绝对值不超过十亿）。':h[0]!==-3?'先由输出的前两项算出可达高度：第三项等于第一项减第二项。':!ok(u)||!ok(w)?'高度正确。把两组输入分别乘回 A，检查每个输出分量。':u.every((x,i)=>x===w[i])?'这两个输入相同。任选另一个 u₃，再解前两行。':eye!=='no'?'两组不同输入都已验回。再想：俯视留下的是哪两个分量？':'核对通过：两组不同输入都产生 (−1, 2, −3)。输出面没有变；改变目标时，所求的输入集合可以改变。俯视丢掉高度。';});
  show();
})();
