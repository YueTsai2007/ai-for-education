/* Offline education bookmarks, edition 1. No storage, DOM, transport or network. */
(function (scope) {
  "use strict";
  const catalog = {"revision":"1","concept":"equal-rank-vs-equal-span","works":{"exam":["exam-prep-coach","锁定原卷后生成补学请求；回来的只是旁注"],"plan":["curriculum-designer","选择一个支援站，不计已完成或掌握"],"tutor":["socratic-tutor-practice","在新条件下交见证，回报不替代原题"],"course":["create-interactive-courseware","预测、观察与迁移须分别保存；本版未接入"],"article":["explorable-articles","可重现图版状态，不是答题成绩；本版未接入"],"lab":["virtual-lab-workbench","个人模拟读数不等于示范或现场实测；本版未接入"],"repro":["research-paper-repro","封存结果不等于本次重算；本版未接入"],"project":["project-based-learning","收据须绑定实现和夹具；本版未接入"]},"tasks":{"exam.q3":{"work":"exam","kind":"request","parents":[],"targets":["plan","tutor"],"label":"原卷 Q3：同秩与同空间"},"plan.rank":{"work":"plan","kind":"observation","parents":["exam.q3"],"targets":["tutor"],"label":"选择反例见证站"},"tutor.same":{"work":"tutor","kind":"response","parents":["exam.q3","plan.rank"],"targets":["exam"],"label":"原题：同一见证的练习或订正"},"tutor.different":{"work":"tutor","kind":"response","parents":["exam.q3","plan.rank"],"targets":["exam"],"label":"新条件：三维向量比例见证"}}}, schema = "edu-receipt/1", maxBytes = 8192;
  const dict = v => v !== null && typeof v === "object" && !Array.isArray(v);
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const exact = (v, ks) => dict(v) && Object.keys(v).length === ks.length && ks.every(k=>own(v,k));
  const fail = () => { throw Error("不符合本版书签格式"); };
  const keys = ["schema","event","attempt","source","task","revision","concept","kind","help","verdict","basis","origin","parent","via"];
  const uid = v=>typeof v === "string" && /^[0-9a-f]{32}$/.test(v);
  const gen = () => Array.from(scope.crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,"0")).join("");
  // Read each object key before native JSON.parse: duplicate escaped keys must not silently win.
  function read(s) {
    if(typeof s!=="string" || s.length>maxBytes || new TextEncoder().encode(s).length>maxBytes) fail();
    let i=0;
    const ws=()=>{while(i<s.length && /[ \t\r\n]/.test(s[i])) i++;};
    function str() {
      const start=i;if(s[i++]!=='"')fail();
      while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(start,i));if(c==='\\')i++;}
      fail();
    }
    function val(depth) {
      if(depth>8)fail();ws();
      if(s[i]==='"'){str();return;}
      const obj=s[i]==='{', arr=s[i]==='[';
      if(obj||arr){
        const end=obj?'}':']', seen=new Set();i++;ws();if(s[i]===end){i++;return;}
        for(;;){ws();if(obj){const k=str();if(seen.has(k)||["__proto__","constructor","prototype"].includes(k))fail();seen.add(k);ws();if(s[i++]!==':')fail();}
          val(depth+1);ws();if(s[i]===end){i++;return;}if(s[i++]!==',')fail();}
      }
      const m=/^(?:null|true|false|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)/.exec(s.slice(i));
      if(!m)fail();i+=m[0].length;
    }
    val(0);ws();if(i!==s.length)fail();return JSON.parse(s);
  }
  function validate(r) {
    if(!exact(r,keys)||r.schema!==schema||!uid(r.event)||!uid(r.attempt)||r.event===r.attempt||
       !uid(r.origin)||typeof r.task!=="string"||!own(catalog.tasks,r.task))fail();
    const t=catalog.tasks[r.task];
    if(r.source!==t.work||r.kind!==t.kind||r.revision!==catalog.revision||r.concept!==catalog.concept)fail();
    if(t.kind==='request'){
      if(r.event!==r.origin||r.parent!==null||r.via!==null||r.help!=="unknown"||
         !["accepted","rejected","unscored"].includes(r.verdict)||r.basis!==(r.verdict==="unscored"?"unscored":"producer-rule"))fail();
    }else{
      if(!uid(r.parent)||r.parent===r.event||r.origin===r.event||!t.parents.includes(r.via)||
        (r.via==="exam.q3")!==(r.parent===r.origin))fail();
      if(t.kind==="observation"){
        if(r.verdict!=="unscored"||r.basis!=="unscored"||r.help!=="unknown")fail();
      }else if(!["accepted","rejected","unscored"].includes(r.verdict)||!["none-reported","hint","solution","unknown"].includes(r.help)||
               r.basis!==(r.verdict==="unscored"?"unscored":"producer-rule"))fail();
    }
    return Object.freeze(Object.fromEntries(keys.map(k=>[k,r[k]])));
  }
  function make(task,o={}) {
    if(!own(catalog.tasks,task)||!dict(o)||Object.keys(o).some(k=>!["parent","attempt","help","verdict"].includes(k)))fail();
    const t=catalog.tasks[task], p=o.parent==null?null:validate(o.parent),event=gen(),verdict=o.verdict===undefined?"unscored":o.verdict;
    return validate({schema,event,attempt:o.attempt===undefined?gen():o.attempt,source:t.work,task,revision:catalog.revision,concept:catalog.concept,kind:t.kind,
      help:o.help===undefined?"unknown":o.help,verdict,basis:verdict==="unscored"?"unscored":"producer-rule",origin:p?p.origin:event,parent:p?p.event:null,via:p?p.task:null});
  }
  const text=r=>JSON.stringify(validate(r),null,2);
  const answer=(status,message,receipt)=>Object.freeze(receipt?{status,message,receipt}:{status,message});
  function collision(r,ledger){
    for(const old of ledger){
      if(old.event===r.event) return text(old)===text(r)?answer("duplicate","已记录，不重复添加。"):answer("conflict","相同事件编号有不同内容，原记录未改。");
      if(old.attempt===r.attempt)return answer("conflict","尝试编号已使用，不覆盖记录。");
      if(old.parent===r.event && (old.origin!==r.origin||old.via!==r.task))return answer("conflict","已有关系与来件矛盾。");
    }
    return null;
  }
  function legacy(r){
    return (exact(r,["bank_id","attempt_count","concepts","active_misconceptions"])&&typeof r.bank_id==="string"&&Number.isSafeInteger(r.attempt_count)&&r.attempt_count>=0&&dict(r.concepts)&&Array.isArray(r.active_misconceptions))||
      (exact(r,["exam_id","study_opened_before_submit","auto_earned","auto_total","self_earned","self_total","elapsed_sec","triage_ranking"])&&typeof r.exam_id==="string"&&typeof r.study_opened_before_submit==="boolean"&&["auto_earned","auto_total","self_earned","self_total","elapsed_sec"].every(k=>typeof r[k]==="number"&&Number.isFinite(r[k])&&r[k]>=0)&&Array.isArray(r.triage_ranking));
  }
  function preview(raw,{target,ledger}={}) {
    try{
      if(!Array.isArray(ledger)||!["exam","plan","tutor"].includes(target))fail();
      const v=read(raw);if(legacy(v))return answer("legacy","旧版汇总不含题级首答。未导入，可从本页独立开始。");
      const r=validate(v),t=catalog.tasks[r.task];
      if(!t.targets.includes(target))return answer("rejected","这份书签不适用于此作品。");
      const c=collision(r,ledger);if(c)return c;
      const parent=ledger.find(x=>x.event===r.parent), root=ledger.find(x=>x.event===r.origin);
      if((parent&&(parent.task!==r.via||parent.origin!==r.origin))||(root&&root.task!=="exam.q3"))return answer("conflict","书签关系与已有出处不符。");
      // A planner referral can orient a fresh tutor but asserts no knowledge or verified ancestry.
      // An external outcome can only annotate the exact original local exam, never a blank/new exam.
      if(r.kind==="response" && !root)return answer("unlinked","没有对应原卷书签；先回到原卷，可不导入继续。");
      const label=r.kind==="response"?(r.task==="tutor.same"?"来源报告的同题练习／订正，不是新题，不改变原分。":"来源报告的异题作答，不改变原分。"):r.kind==="observation"?"来源建议一个练习站，不代表已学会。":"来源报告的 Q3 补学请求。";
      return answer("ready",label,r);
    }catch(_){return answer("rejected","无法读取此版本或格式；未改变记录，可继续本页。");}
  }
  function apply(raw,opts){const p=preview(raw,opts);if(p.status==="ready")opts.ledger.push(p.receipt);return p;}
  function remember(ledger,r){r=validate(r);if(!Array.isArray(ledger))fail();const c=collision(r,ledger);if(c)return c;
    if(r.parent!==null&&!ledger.some(x=>x.event===r.parent&&x.task===r.via&&x.origin===r.origin))return answer("unlinked","本地缺少所选父事件。");
    ledger.push(r);return answer("ready","已记本页事件。",r);}
  const api=Object.freeze({make,text,preview,apply,remember,maxBytes});scope.EduReceiptV1=api;
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
})(globalThis);
