"""Build a standalone offline adaptive diagnostic practice HTML from a validated JSON bank."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path

from diagnostic_engine import topo_sort, validate_bank


def build_html(bank: dict) -> str:
    errs = validate_bank(bank)
    if errs:
        raise ValueError("Refusing to build invalid bank: " + "; ".join(errs))
    order, _ = topo_sort(bank["concepts"])
    payload = json.dumps({"bank": bank, "order": order}, ensure_ascii=False).replace("</", "<\\/")
    title = html.escape(bank["title"])
    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:" />
<title>{title}</title>
<style>
  :root {{
    --bg: #ffffff;
    --surface: #f7f9fc;
    --ink: #111827;
    --muted: #525866;
    --blue: #175cd3;
    --warm: #c2410c;
    --ok: #087f5b;
    --bad: #b42318;
    --rule: #dde3ea;
    --paper: #eff5ff;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 16.5px/1.68 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", "PingFang SC", sans-serif;
    font-variant-numeric: tabular-nums;
  }}
  main {{
    max-width: 920px;
    margin: auto;
    padding: clamp(20px, 4vw, 44px) clamp(16px, 4vw, 32px) 64px;
  }}
  header {{ border-bottom: 1px solid var(--rule); padding-bottom: 16px; margin-bottom: 20px; }}
  .eyebrow {{ font-size: 13px; color: var(--blue); font-weight: 700; letter-spacing: 0.08em; }}
  h1 {{ font-size: clamp(24px, 3.2vw, 36px); line-height: 1.24; margin: 6px 0 8px; }}
  .sub {{ color: var(--muted); font-size: 15px; margin: 0; }}
  .concepts {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 10px;
    margin-bottom: 22px;
  }}
  .concept-chip {{
    border: 1px solid var(--rule);
    border-radius: 8px;
    padding: 10px 12px;
    background: var(--bg);
  }}
  .concept-chip b {{ display: block; font-size: 14.5px; margin-bottom: 4px; }}
  .status-pill {{
    display: inline-block;
    font-size: 12.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 99px;
    border: 1px solid var(--rule);
    color: var(--muted);
    background: var(--surface);
  }}
  .status-pill.misconception_active {{ border-color: var(--bad); color: var(--bad); background: #fef3f2; }}
  .status-pill.guided_only {{ border-color: var(--warm); color: var(--warm); background: #fff7ed; }}
  .status-pill.independent_verified {{ border-color: var(--blue); color: var(--blue); background: var(--paper); }}
  .status-pill.transfer_verified {{ border-color: var(--ok); color: var(--ok); background: #ecfdf5; }}
  .card {{
    border: 1px solid var(--rule);
    border-radius: 10px;
    padding: clamp(16px, 3vw, 26px);
    background: var(--bg);
  }}
  .meta-line {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    font-size: 13.5px;
    color: var(--muted);
    margin-bottom: 10px;
  }}
  .stage-tag {{
    color: var(--blue);
    background: var(--paper);
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
  }}
  .reason {{
    font-size: 14.5px;
    background: var(--surface);
    border-left: 3px solid var(--blue);
    padding: 8px 12px;
    border-radius: 0 6px 6px 0;
    margin: 0 0 14px;
  }}
  .prompt {{ font-size: 18px; line-height: 1.6; margin: 0 0 16px; }}
  .cond-box {{
    font-size: 14px;
    color: var(--warm);
    background: #fff7ed;
    border-left: 3px solid var(--warm);
    padding: 8px 12px;
    margin: 0 0 14px;
    border-radius: 0 6px 6px 0;
  }}
  .options {{ display: flex; flex-direction: column; gap: 10px; }}
  button {{
    font: inherit;
    cursor: pointer;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    background: white;
    color: var(--ink);
    min-height: 44px;
    padding: 8px 14px;
    text-align: left;
  }}
  button:hover {{ background: var(--paper); border-color: var(--blue); }}
  button:focus-visible, input:focus-visible {{ outline: 3px solid var(--warm); outline-offset: 2px; }}
  button.primary {{ background: var(--blue); border-color: var(--blue); color: white; font-weight: 600; text-align: center; }}
  button.primary:hover {{ background: #134bb0; color: white; }}
  .num-row {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
  input[type="number"] {{
    font: inherit;
    width: 7.5em;
    min-height: 44px;
    padding: 6px 10px;
    border: 1px solid #94a3b8;
    border-radius: 7px;
  }}
  .hints {{ margin-top: 14px; display: flex; flex-direction: column; gap: 8px; }}
  .hint-btn {{ font-size: 14px; color: var(--blue); width: fit-content; min-height: 38px; padding: 5px 12px; }}
  .hint-box {{ font-size: 14.5px; background: var(--surface); border-radius: 6px; padding: 8px 12px; color: var(--ink); }}
  .feedback {{
    margin-top: 16px;
    padding: 12px 14px;
    border-radius: 8px;
    border-left: 4px solid var(--muted);
    background: var(--surface);
    font-size: 15px;
  }}
  .feedback.ok {{ border-left-color: var(--ok); background: #ecfdf5; color: #065f46; }}
  .feedback.warn {{ border-left-color: var(--warm); background: #fff7ed; color: #9a3412; }}
  .actions {{ margin-top: 16px; display: flex; gap: 10px; flex-wrap: wrap; }}
  details {{ margin-top: 22px; border-top: 1px solid var(--rule); padding-top: 10px; font-size: 14px; color: var(--muted); }}
  summary {{ cursor: pointer; font-weight: 600; color: var(--ink); padding: 4px 0; }}
  .done-box {{ padding: 18px; border-radius: 8px; background: #ecfdf5; border: 1px solid var(--ok); }}
  @media (max-width: 460px) {{
    .prompt {{ font-size: 16.5px; }}
    .concepts {{ grid-template-columns: 1fr; }}
  }}
</style>
<body>
<main>
  <header>
    <div class="eyebrow">SOCRATIC TUTOR &amp; ADAPTIVE PRACTICE · 离线版</div>
    <h1>{title}</h1>
    <p class="sub">先做诊断暴露直觉 → 针对误区推送最小反例 → 透明记录提示使用 → 无提示改条件迁移验证。</p>
  </header>
  <section id="concept-bar" class="concepts" aria-label="各概念证据状态"></section>
  <section id="stage" class="card" aria-live="polite"></section>
  <details>
    <summary>活跃误区、证据边界与诊断交接 JSON</summary>
    <div id="diag-summary"></div>
    <p>本工具仅在当前浏览器本地（<code>localStorage</code>，若可用）保存作答记录以便刷新续练，不上传任何个人数据；重置后重做旧题仅供练习，请换新题检验迁移。提示下答对只记为 <b>guided_only（提示辅助）</b>；仅当独立通过诊断或对应纠偏后，首次无提示答对新迁移题且无活跃误区，才记为 <b>transfer_verified</b>，仍不等同于长期保持或正式考试成绩。</p>
    <textarea id="session-handoff" readonly aria-label="会话诊断摘要 JSON" style="width:100%;min-height:92px;margin-top:8px;font:12.5px/1.45 ui-monospace,Menlo,monospace;padding:8px;border:1px solid var(--rule);border-radius:6px;background:var(--surface);"></textarea>
  </details>
  <div class="actions">
    <button type="button" id="reset-btn">重置会话</button>
  </div>
</main>
<script>
"use strict";
const DATA = {payload};
const BANK = DATA.bank;
const ORDER = DATA.order;
const STAGE_LABEL = {{ diagnostic: "诊断探查", remediation: "反例纠偏", transfer: "条件迁移" }};
const LEVEL_LABEL = {{
  untested: "○ 未测试",
  misconception_active: "△ 存在活跃误区",
  guided_only: "◐ 仅提示辅助答对",
  independent_verified: "◑ 已独立通过诊断或纠偏",
  insufficient: "证据不足",
  transfer_verified: "● 已无提示迁移",
}};
const ITEMS = Object.fromEntries(BANK.items.map(it => [it.id, it]));
const CONCEPTS = Object.fromEntries(BANK.concepts.map(c => [c.id, c]));
const MISCS = Object.fromEntries(BANK.misconceptions.map(m => [m.id, m]));

const BANK_ID = BANK.id || BANK.title;
const STORAGE_KEY = "ai_edu_tutor_v2:{hashlib.sha256(payload.encode()).hexdigest()}:" + BANK_ID;
function loadAttempts() {{
  try {{
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(a => a && Object.hasOwn(ITEMS,a.item_id) &&
      Number.isInteger(a.hints) && a.hints >= 0 && Number.isFinite(a.response))
      .map(a => ({{ ...a, ...grade(ITEMS[a.item_id], a.response) }}));
  }} catch (_) {{
    return [];
  }}
}}
function saveAttempts() {{
  try {{
    localStorage.setItem(STORAGE_KEY, JSON.stringify(attempts));
  }} catch (_) {{}}
}}
let attempts = loadAttempts();
let currentHints = 0;
let lastFeedback = null;
let currentRec = null;

function grade(item, resp) {{
  if (item.kind === "choice") {{
    const opt = Number.isInteger(resp) && item.options[resp];
    if (!opt) return {{ ok: false, mid: null, fb: "请选择有效选项。" }};
    return {{ ok: Boolean(opt.correct), mid: opt.misconception || null, fb: opt.feedback }};
  }}
  const x = Number(resp);
  if (!Number.isFinite(x)) return {{ ok: false, mid: null, fb: "请输入有效数值。" }};
  const ans = Number(item.answer), tol = Number(item.tolerance || 0);
  if (Math.abs(x - ans) <= tol + Math.min(tol * 1e-9, 1e-10)) {{
    return {{ ok: true, mid: null, fb: item.correct_feedback || "回答正确，请核对单位与成立条件。" }};
  }}
  for (const r of item.rules) {{
    let hit = false;
    if (r.match === "sign_flip") hit = ans !== 0 && Math.abs(x + ans) <= Math.max(tol, 1e-6) + 1e-6;
    else if (r.match === "near") hit = Math.abs(x - Number(r.target)) <= Number(r.tolerance ?? Math.max(tol, 0.05)) + 1e-10;
    else if (r.match === "lt") hit = x < Number(r.bound ?? ans);
    else if (r.match === "gt") hit = x > Number(r.bound ?? ans);
    if (hit) return {{ ok: false, mid: r.misconception, fb: r.feedback }};
  }}
  return {{ ok: false, mid: null, fb: "数值不符，尚不能判断错因。请核对条件、计算和单位。" }};
}}

function evaluate() {{
  const map = {{}};
  for (const cid of ORDER) {{
    map[cid] = {{
      active: [], attempted: [], correct: [], unhinted: new Set(), guided: new Set(), level: "untested"
    }};
  }}
  for (const a of attempts) {{
    const it = ITEMS[a.item_id];
    const st = map[it.concept];
    if (st.attempted.includes(it.id)) continue;
    st.attempted.push(it.id);
    if (!a.ok) {{
      st.unhinted.delete("transfer");
      if (a.mid && !st.active.includes(a.mid)) st.active.push(a.mid);
      continue;
    }}
    st.correct.push(it.id);
    if (a.hints > 0) st.guided.add(it.stage);
    else if (it.stage === "diagnostic") st.unhinted.add(it.stage);
    else if (it.stage === "remediation" && st.active.includes(it.targets_misconception)) {{
      st.active = st.active.filter(m => m !== it.targets_misconception);
      st.unhinted.add(it.stage);
    }} else if (it.stage === "transfer" && !st.active.length &&
               (st.unhinted.has("diagnostic") || st.unhinted.has("remediation"))) {{
      st.unhinted.add("transfer");
    }}
  }}
  for (const cid of ORDER) {{
    const st = map[cid];
    if (!st.attempted.length) st.level = "untested";
    else if (st.active.length) st.level = "misconception_active";
    else if (st.unhinted.has("transfer")) st.level = "transfer_verified";
    else if (st.unhinted.has("diagnostic") || st.unhinted.has("remediation")) st.level = "independent_verified";
    else if (st.guided.size) st.level = "guided_only";
    else st.level = "insufficient";
  }}
  return map;
}}

function recommend(map) {{
  for (const cid of ORDER) {{
    const st = map[cid];
    if (st.level === "transfer_verified") continue;
    if ((CONCEPTS[cid].prerequisites || []).some(p =>
        !["independent_verified", "transfer_verified"].includes(map[p].level))) continue;
    const unused = BANK.items.filter(i => i.concept === cid && !st.attempted.includes(i.id));
    let p, action, reason;
    if (st.active.length) {{
      p = unused.find(i => i.stage === "remediation" && st.active.includes(i.targets_misconception));
      action = "remediate";
      reason = "用新情境核对上次判断。";
    }} else if (st.level === "independent_verified") {{
      p = unused.find(i => i.stage === "transfer");
      action = "transfer";
      reason = "请独立完成变式题。";
    }} else {{
      p = unused.find(i => i.stage === "diagnostic");
      action = st.attempted.length ? "retry_independent" : "diagnose";
      reason = "先独立判断。";
    }}
    if (p) return {{action, item_id:p.id, concept:cid, reason}};
  }}
  const done = ORDER.every(cid => map[cid].level === "transfer_verified");
  return {{action:done ? "complete" : "needs_new_items", item_id:null, concept:null,
          reason:done ? "当前题库迁移验证完成。" : "独立证据不足，请补充未见过的针对性新题。"}};
}}

function esc(s) {{
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}}

function renderConcepts(map) {{
  const bar = document.getElementById("concept-bar");
  bar.innerHTML = ORDER.map(cid => {{
    const st = map[cid];
    return `<div class="concept-chip"><b>${{esc(CONCEPTS[cid].title)}}</b><span class="status-pill ${{st.level}}">${{LEVEL_LABEL[st.level]}}</span></div>`;
  }}).join("");
  const sum = document.getElementById("diag-summary");
  const actives = ORDER.flatMap(cid => map[cid].active.map(mid => `${{CONCEPTS[cid].title}}：${{MISCS[mid].label}}`));
  sum.innerHTML = actives.length
    ? `<p><b>当前活跃误区：</b>${{actives.map(esc).join("；")}}</p>`
    : "<p>当前无活跃误区。</p>";
  const handoff = document.getElementById("session-handoff");
  if (handoff) {{
    const conceptsSummary = {{}};
    for (const cid of ORDER) {{
      conceptsSummary[cid] = {{
        evidence_level: map[cid].level,
        active_misconceptions: map[cid].active,
      }};
    }}
    handoff.value = JSON.stringify({{
      bank_id: BANK_ID,
      attempt_count: attempts.length,
      concepts: conceptsSummary,
      active_misconceptions: actives,
    }}, null, 2);
  }}
}}

function render() {{
  const map = evaluate();
  renderConcepts(map);
  if (!currentRec) currentRec = recommend(map);
  const stage = document.getElementById("stage");
  if (currentRec.action === "needs_new_items") {{
    stage.textContent = currentRec.reason;
    return;
  }}
  if (currentRec.action === "complete") {{
    stage.innerHTML = `<div class="done-box"><h2 style="margin:0 0 8px;color:var(--ok)">已完成当前题库全部迁移验证</h2><p style="margin:0">${{esc(currentRec.reason)}}</p><p style="margin:8px 0 0;font-size:14px;color:var(--muted)">边界提醒：这仅代表本会话内这几道题的无提示通过，建议隔日再换新材料复测。</p></div>`;
    return;
  }}
  const it = ITEMS[currentRec.item_id];
  const hintKey = STORAGE_KEY + ":hint:" + it.id;
  try {{ currentHints = Math.max(currentHints, Math.min(it.hints.length, Number(localStorage.getItem(hintKey)) || 0)); }} catch (_) {{}}
  const meta = `<div class="meta-line"><span class="stage-tag">${{STAGE_LABEL[it.stage]}}</span><span>${{esc(CONCEPTS[it.concept].title)}}</span><span>已用提示：${{currentHints}}</span></div>`;
  const reason = `<p class="reason">${{esc(currentRec.reason)}}</p>`;
  const cond = lastFeedback && it.stage === "transfer" ? `<p class="cond-box"><b>条件变化：</b>${{esc(it.changed_condition)}}（${{esc(it.why_transfer)}}）</p>` : "";
  const prompt = `<p class="prompt">${{esc(it.prompt)}}</p>`;
  let body = "";
  if (it.kind === "choice") {{
    body = `<div class="options">` + it.options.map((o, idx) =>
      `<button type="button" data-opt="${{idx}}">${{String.fromCharCode(65 + idx)}}　${{esc(o.text)}}</button>`
    ).join("") + `</div>`;
  }} else {{
    body = `<form id="num-form" class="num-row"><input id="num-in" type="number" step="any" required aria-label="数值答案" placeholder="输入数值" /><button type="submit" class="primary">提交核对</button></form>`;
  }}
  let hintsHtml = `<div class="hints">`;
  for (let i = 0; i < currentHints; i++) {{
    hintsHtml += `<div class="hint-box"><b>提示 ${{i + 1}}：</b>${{esc(it.hints[i])}}</div>`;
  }}
  if (!lastFeedback && it.stage !== "transfer" && currentHints < it.hints.length) {{
    hintsHtml += `<button type="button" id="hint-btn" class="hint-btn">展开提示 ${{currentHints + 1}} / ${{it.hints.length}}（将记为提示辅助）</button>`;
  }}
  hintsHtml += `</div>`;
  let fbHtml = "";
  if (lastFeedback) {{
    const cls = lastFeedback.ok ? "ok" : "warn";
    const tag = lastFeedback.ok
      ? (lastFeedback.hints > 0 ? "答对（提示辅助，未计为独立通过）" : "答对（无提示独立完成）")
      : (lastFeedback.mid ? `可能误区 · ${{MISCS[lastFeedback.mid].label}}` : "未答对");
    fbHtml = `<div class="feedback ${{cls}}" role="status"><b>${{esc(tag)}}：</b>${{esc(lastFeedback.fb)}}</div>` +
      `<div class="actions"><button type="button" id="next-btn" class="primary">按诊断结果继续 →</button></div>`;
  }}
  stage.innerHTML = meta + reason + cond + prompt + body + hintsHtml + fbHtml;

  if (lastFeedback) stage.querySelectorAll("[data-opt], #num-form input, #num-form button").forEach(el => el.disabled = true);
  const submitAnswer = (resp) => {{
    if (lastFeedback || resp === "" || !Number.isFinite(Number(resp))) return;
    const res = grade(it, resp);
    attempts.push({{ item_id: it.id, response: Number(resp), ok: res.ok, mid: res.mid, hints: currentHints }});
    saveAttempts();
    lastFeedback = {{ ...res, hints: currentHints }};
    render();
  }};
  stage.querySelectorAll("[data-opt]").forEach(b => (b.onclick = () => submitAnswer(Number(b.dataset.opt))));
  const form = document.getElementById("num-form");
  if (form) form.onsubmit = (e) => {{ e.preventDefault(); submitAnswer(document.getElementById("num-in").value); }};
  const hbtn = document.getElementById("hint-btn");
  if (hbtn) hbtn.onclick = () => {{ currentHints += 1; try {{ localStorage.setItem(hintKey, currentHints); }} catch (_) {{}} render(); }};
  const nbtn = document.getElementById("next-btn");
  if (nbtn) nbtn.onclick = () => {{
    currentHints = 0;
    lastFeedback = null;
    currentRec = recommend(evaluate());
    render();
  }};
}}

document.getElementById("reset-btn").onclick = () => {{
  attempts = [];
  try {{ localStorage.removeItem(STORAGE_KEY); for (const it of BANK.items) localStorage.removeItem(STORAGE_KEY + ":hint:" + it.id); }} catch (_) {{}}
  currentHints = 0;
  lastFeedback = null;
  currentRec = null;
  render();
}};

render();
</script>
</body>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bank", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    bank = json.loads(args.bank.read_text(encoding="utf-8"))
    out = build_html(bank)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out, encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
