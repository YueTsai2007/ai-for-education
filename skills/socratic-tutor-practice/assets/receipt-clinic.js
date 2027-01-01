(() => {
'use strict';
const api=globalThis.EduReceiptV1, q=id=>document.getElementById(id), page=q('tutor-page'),file=q('tutor-receipt-file'),live=q('tutor-incoming'), review=q('tutor-review');
const records=[],opts={target:'tutor',ledger:records};
let raw='',parent=null,seq=0,hinted=false,same=null,fresh=null,corrected=false;
const make=(tag,text,id)=>{const a=document.createElement(tag);if(text!==undefined)a.textContent=text;if(id)a.id=id;return a;};
const append=(tag,text)=>page.appendChild(make(tag,text));
const btn=(text,id,fn)=>{const b=make('button',text,id);b.type='button';b.onclick=fn;page.append(b);return b;};
function head(title){page.replaceChildren();const h=append('h2',title);h.tabIndex=-1;h.focus({preventScroll:true});}
function input(label,id){const l=make('label',label+' '),i=make('input',undefined,id);i.type='text';i.maxLength=65;i.autocomplete='off';i.style.width='7em';l.append(i);page.append(l,make('br'));return i;}
function num(s){s=s.trim().replace(/−/g,'-');if(!/^[+-]?\d{1,30}(?:\/[+-]?\d{1,30})?$/.test(s))return null;const [n,d='1']=s.split('/');return BigInt(d)!==0n?[BigInt(n),BigInt(d)]:null;}
const eq=(r,n)=>r[0]===BigInt(n)*r[1];
const feedback=()=>{const p=append('p','');p.setAttribute('role','status');return p;};
function record(task,help,verdict){const r=api.make(task,{parent,help,verdict});if(api.remember(records,r).status!=='ready')throw Error('本页记录未保存');return r;}
function offer(r){const d=make('details');d.append(make('summary','预览并带回这次记录'));const brief=make('p',(r.task==='tutor.same'?'同一命题补证':'三维变式首次作答')+' · '+(r.verdict==='accepted'?'关系核对成立':'关系尚未成立')+' · '+(r.help==='none-reported'?'本页该题未用提示':'本题使用过提示或经过订正')+'。文件仅含来源、任务、帮助状态与判定，不带你的答案或个人信息。');d.append(brief);
const b=make('button','保存这张书签','tutor-download');b.type='button';b.onclick=()=>{const url=URL.createObjectURL(new Blob([api.text(r)],{type:'application/json'})),a=make('a');a.href=url;a.download='tutor-bookmark.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);};d.append(b);page.append(d);}
function initial(){head('同样只有一个方向，就一定是同一条线吗？');append('p','给原卷 Q3 补一个反例。取 z=0 的平面，甲只能沿横轴，乙只能沿纵轴。写一个甲能生成、乙不能生成的向量 (x,y,0)。');
const x=input('横坐标 x','tutor-wx'),y=input('纵坐标 y','tutor-wy'),msg=feedback();
btn('核对这个见证','tutor-witness',()=>{const a=num(x.value),b=num(y.value);if(!a||!b){msg.textContent='两项均请填整数或分数，分母不能为零。';return;}
if(eq(a,0)||!eq(b,0)){corrected=true;msg.textContent=eq(a,0)&&eq(b,0)?'零向量两边都能生成，不能区分两条线。试一个只属于甲的点。':'核对两件事：它在横轴上吗？它也在纵轴上吗？';return;}
noteExposure(exposure.takeRecords());exposure.disconnect();
same=record('tutor.same',hinted||corrected?'hint':'none-reported','accepted');head('这个向量区分了两条线');append('p','纵坐标为零，所以它在横轴上；横坐标不为零，所以它不在纵轴上。两条线同为一维，却不是同一条线。这是给原命题补证，不是新题。');btn('换到三维，不看图再试一次','tutor-new',novel);offer(same);});
const hint=make('details');hint.append(make('summary','“能生成”是什么意思？'),make('p','图上看：两条轴线只在原点相交。换成算式：横轴上的点形如 a(1,0,0)，纵轴上的点形如 b(0,1,0)。要区分它们，就不要停在交点。'));// A fixed, local diagram of the same point used in the coefficient explanation.
const fig=make('figure'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
svg.setAttribute('viewBox','0 0 240 130');svg.setAttribute('aria-hidden','true');svg.style.cssText='display:block;width:100%;max-width:20em;height:auto';
for(const [tag,attrs,txt] of [['path',{d:'M12 85H222',stroke:'#244968','stroke-width':'2'},''],['path',{d:'M65 9V120',stroke:'#7d492e','stroke-width':'2','stroke-dasharray':'5 3'},''],['circle',{cx:155,cy:85,r:5,fill:'#173f63'},''],['text',{x:145,y:72},'P'],['text',{x:207,y:106},'甲'],['text',{x:73,y:24},'乙'],['text',{x:48,y:105},'0']]){const n=document.createElementNS(svg.namespaceURI,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));n.textContent=txt;svg.append(n);}
fig.append(svg,make('figcaption','黑点 P = (2,0,0) 在实线甲上、不在虚线乙上；换成系数，P = 2(1,0,0)，却不是 (0,1,0) 的倍数。'));hint.append(fig);
// Native toggle notifications can be coalesced. A real absent -> present
// change of the boolean open attribute records exposure; canceled clicks do not.
const noteExposure=changes=>{if(changes.some(m=>m.oldValue===null))hinted=true;};
const exposure=new MutationObserver(noteExposure);
exposure.observe(hint,{attributes:true,attributeFilter:['open'],attributeOldValue:true});
hint.ontoggle=()=>{if(hint.open)hinted=true;};page.append(hint);}
function novel(){head('换一个空间：前两项对得上，就够了吗？');append('p','u = (1, −2, 3)，v = (−2, 4, 6)。两向量都非零。若两条线相同，必须有同一个非零的 k，使 v = ku。');
const k=input('先看前两项，需要 k =','tutor-k'),z=input('按这个 k 算，ku 的第三项 =','tutor-z'),l=make('label','我的判断 '),sel=make('select',undefined,'tutor-choice');for(const [value,t] of [['','请选择'],['same','同一条线'],['different','不同的线']]){const o=make('option',t);o.value=value;sel.append(o);}l.append(sel);page.append(l);const msg=feedback();
btn('交出这次独立判断','tutor-submit',()=>{const a=num(k.value),b=num(z.value);if(!a||!b||!sel.value){msg.textContent='先填两项计算，再选判断；尚未记录作答。';return;}
const ok=eq(a,-2)&&eq(b,-6)&&sel.value==='different';fresh=record('tutor.different','none-reported',ok?'accepted':'rejected');head(ok?'三项都核对了':'回到第三项核对');append('p','前两项共同要求 k = −2，而 −2 × 3 = −6，不等于 v 的第三项 6。因此不存在同一个倍数，结论是两条线不同。');append('p','首次判断已经保留。这里只报告本页这道新题的结果，不改变原卷，也不能说明长期掌握。');offer(fresh);});}
file.onchange=async()=>{const ticket=++seq;raw='';review.hidden=true;live.textContent='';const f=file.files[0];if(!f||parent)return;if(f.size>api.maxBytes){live.textContent='文件太大，未读取。';return;}try{const s=await f.text();if(ticket!==seq)return;const p=api.preview(s,opts);live.textContent=p.message;if(p.status==='ready'){raw=s;review.hidden=false;live.textContent+=' 确认后进入「区分两个方向」；本页不接收原答或姓名。';}}catch{live.textContent='文件未读取，可继续原练习。';}};
q('tutor-cancel').onclick=()=>{seq++;raw='';file.value='';review.hidden=true;live.textContent='已取消，未改变记录。';};
q('tutor-import').onclick=()=>{if(!raw||parent)return;const p=api.apply(raw,opts);raw='';review.hidden=true;live.textContent=p.message;if(p.status!=='ready')return;parent=p.receipt;file.disabled=true;q('tutor-station').hidden=false;initial();};
})();
