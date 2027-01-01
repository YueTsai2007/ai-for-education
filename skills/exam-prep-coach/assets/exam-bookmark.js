/* Independent margin note. No write access to the gradebook or locked answers. */
function addExamBookmark(section){
  const api=globalThis.EduReceiptV1, ledger=[];
  let issued=null, pending='', selection=0;
  const panel=el('details','','noprint exam-bookmark'),summary=el('summary','带走这一处疑问');
  panel.id='exam-bookmark';
  panel.append(summary,el('p','两组向量都只有一个独立方向，就能画出同一条线吗？去找一个区分它们的向量。也可以不带书签，继续核卷。'));
  const show=el('button','预览 Q3 补学书签');show.id='exam-bookmark-preview';
  const preview=el('div',''),save=el('button','保存这一个书签'),discard=el('button','取消');
  preview.hidden=true;save.id='exam-bookmark-download';save.className='bm-primary';discard.className='bm-quiet';
  preview.append(el('p','带走：本卷 Q3、主题「同秩与同空间」、本题判定为未通过，以及用于回卷的随机关联编号。不含答案、总分、姓名或计时。'),save,discard);
  const notice=el('p','');notice.setAttribute('role','status');
  show.onclick=()=>{preview.hidden=false;show.hidden=true;save.focus();};
  discard.onclick=()=>{preview.hidden=true;show.hidden=false;show.focus();};
  const back=el('details','','');back.hidden=true;back.id='exam-bookmark-return';
  back.append(el('summary','带着辅导记录回到这道题'),el('p','先预览，再决定是否附在原卷旁。文件只是来源报告，不能核验身份、加分或证明掌握。'));
  const label=el('label','选择辅导书签（JSON） '),file=el('input',''),msg=el('p',''),confirm=el('button','只添加到卷旁'),cancel=el('button','不导入'),list=el('ul','');
  file.type='file';file.accept='.json,application/json';file.id='exam-bookmark-file';confirm.id='exam-bookmark-confirm';confirm.className='bm-primary';cancel.className='bm-quiet';cancel.id='exam-bookmark-cancel';msg.id='exam-bookmark-result';msg.setAttribute('role','status');
  confirm.hidden=cancel.hidden=true;label.append(file);back.append(label,msg,confirm,cancel,list);list.id='exam-bookmark-notes';
  function clear(){pending='';confirm.hidden=cancel.hidden=true;file.value='';}
  function describe(r){
    const task=r.task==='tutor.same'?'同题练后记录（不是异题迁移）':'检查第三个坐标是否破坏比例';
    const help={'none-reported':'该页报告本次未用提示',hint:'该页报告使用提示',solution:'该页报告看过讲解',unknown:'帮助情况未知'}[r.help];
    const verdict={accepted:'该页报告作答通过',rejected:'该页报告未通过',unscored:'该页未判分'}[r.verdict];
    return '辅导旁注：'+task+'；'+help+'；'+verdict+'。原卷不变。';
  }
  file.onchange=async()=>{
    const token=++selection,f=file.files[0];pending='';confirm.hidden=cancel.hidden=true;msg.textContent='';
    if(!f)return;
    if(f.size>api.maxBytes){clear();msg.textContent='文件过大，不导入。原卷未改。';return;}
    try{const raw=await f.text();if(token!==selection)return;const result=api.preview(raw,{target:'exam',ledger});
      if(result.status!=='ready'){clear();msg.textContent=result.message;return;}
      pending=raw;msg.textContent='待确认。'+describe(result.receipt);confirm.hidden=cancel.hidden=false;
    }catch(_){if(token===selection){clear();msg.textContent='文件未能读取，可继续核卷。';}}
  };
  cancel.onclick=()=>{++selection;clear();msg.textContent='已取消，没有添加旁注。';file.focus();};
  confirm.onclick=()=>{if(!pending)return;const result=api.apply(pending,{target:'exam',ledger});clear();if(result.status==='ready')list.append(el('li',describe(result.receipt)));msg.textContent=result.status==='ready'?'已添加一条来源旁注；首答与原分不变。':result.message;file.focus();};
  save.onclick=()=>{
    const r=issued||api.make('exam.q3',{help:'unknown',verdict:'rejected'}),blob=new Blob([api.text(r)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download='q3-study-bookmark.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    if(!issued){api.remember(ledger,r);issued=r;}
    show.hidden=false;preview.hidden=true;back.hidden=false;notice.textContent='将文件交给「复习路线」或「向量证人」。请保留本卷标签页，回来后在下方选入辅导记录；刷新不会恢复本卷。';show.focus();
  };
  panel.append(show,preview,notice,back);section.append(panel);
}
