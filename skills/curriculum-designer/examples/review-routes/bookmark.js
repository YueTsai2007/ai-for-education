(()=>{
 const id=s=>document.getElementById('rank-'+s), core=globalThis.EduReceiptV1;
 const ledger=[], opts={target:'plan',ledger}, choices=new Map();
 let serial=0,pending=null,parent=null,chosen=null;
 function say(s){id('status').textContent=s}
 function reset(){++serial;pending=parent=chosen=null;id('file').value='';id('preview').hidden=true;id('export').hidden=true;
  id('station').hidden=true;id('picker').hidden=false;id('choose').hidden=false;document.body.classList.remove('rank-route');say('');}
 id('file').onchange=async()=>{
   const file=id('file').files[0],token=++serial;id('file').value='';pending=null;id('preview').hidden=true;say('');
   if(!file)return;
   if(file.size>core.maxBytes){say('书签过大；未导入。');return}
   try{const raw=await file.text();if(token!==serial)return;const p=core.preview(raw,opts);say(p.message);
    if(p.status==='ready'||p.status==='duplicate'){pending=raw;id('preview').hidden=false;}
   }catch(_){if(token===serial)say('无法读取文件，原路线未改变。')}
 };
 id('confirm').onclick=()=>{
  if(pending===null)return;
  let r=core.apply(pending,opts);
  if(r.status==='duplicate'){const seen=ledger.find(x=>core.text(x)===pending.trim());
   // JSON formatting does not affect event identity. The core has already checked the entire input.
   const prev=seen||ledger.find(x=>x.event===JSON.parse(pending).event);
   if(prev)r={status:'ready',receipt:prev};}
  pending=null;id('preview').hidden=true;if(r.status!=='ready'){say(r.message);return}
  parent=r.receipt;chosen=choices.get(parent.event)||null;id('picker').hidden=true;id('station').hidden=false;
  document.body.classList.add('rank-route');id('choose').hidden=!!chosen;id('export').hidden=!chosen;
  say('已接入 Q3 的补学请求。原路线、首答和勾选均未改变。');(chosen?id('download'):id('choose')).focus();
 };
 id('choose').onclick=()=>{if(!parent||chosen)return;const r=core.make('plan.rank',{parent});
  if(core.remember(ledger,r).status!=='ready')return;chosen=r;choices.set(parent.event,r);id('choose').hidden=true;
  id('export').hidden=false;say('你选了见证站。这是意向，不是学习成绩。');id('download').focus();};
 id('download').onclick=()=>{if(!chosen)return;const url=URL.createObjectURL(new Blob([core.text(chosen)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='plan-rank-bookmark.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 function leave(){reset();id('bookmark').open=false;id('bookmark').querySelector('summary').focus();}
 id('cancel').onclick=id('leave').onclick=leave;
 id('bookmark').addEventListener('toggle',()=>{if(!id('bookmark').open)reset()});
})();
