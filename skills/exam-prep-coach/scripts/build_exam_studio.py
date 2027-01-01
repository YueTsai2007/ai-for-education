"""Build a standalone offline exam-prep mock & triage studio HTML after validating blueprint."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from exam_engine import validate_exam  # noqa: E402


def build_exam_html(exam: dict) -> str:
    res = validate_exam(exam)
    if res["errors"]:
        raise ValueError("Refusing to build invalid exam: " + "; ".join(res["errors"]))

    s = res["summary"]
    payload = json.dumps(exam, ensure_ascii=False).replace("</", "<\\/")
    esc = lambda x: html.escape(str(x))

    cheat_rows = []
    for it in exam["items"]:
        traps = "；".join(esc(t) for t in it["common_traps"])
        cheat_rows.append(
            f"""<tr>
  <td><code>{esc(it['id'])}</code></td>
  <td>{esc(it['method_cue'])}</td>
  <td class="warn-txt">{traps}</td>
</tr>"""
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:" />
<title>{esc(exam['title'])}</title>
<style>
  :root {{
    --bg: #ffffff;
    --surface: #f7f9fc;
    --ink: #111827;
    --muted: #525866;
    --blue: #175cd3;
    --ok: #087f5b;
    --warm: #c2410c;
    --bad: #b42318;
    --rule: #dde3ea;
    --paper: #eff5ff;
  }}
  * {{ box-sizing: border-box; }}
  [hidden] {{ display: none !important; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 16px/1.66 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    font-variant-numeric: tabular-nums;
  }}
  main {{ max-width: 1020px; margin: auto; padding: clamp(20px, 4vw, 40px) clamp(14px, 3.5vw, 28px) 68px; }}
  header {{ border-bottom: 1.5px solid var(--ink); padding-bottom: 16px; margin-bottom: 18px; }}
  .eyebrow {{ font-size: 12.5px; font-weight: 700; letter-spacing: 0.08em; color: var(--warm); }}
  h1 {{ font-size: clamp(24px, 3.3vw, 36px); line-height: 1.24; margin: 6px 0 8px; }}
  .subtitle {{ color: var(--muted); margin: 0 0 8px; font-size: 15.5px; }}
  .scope {{ font-size: 13.5px; color: var(--muted); margin: 0; }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding: 12px 14px;
    border: 1px solid var(--rule);
    border-radius: 8px;
    background: var(--surface);
    margin-bottom: 20px;
  }}
  .mode-group, .timer-group {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  .timer-readout {{
    font-family: ui-monospace, "JetBrains Mono", Menlo, "DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono", monospace;
    font-size: 18px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 6px;
    background: #fff;
    border: 1px solid var(--rule);
  }}
  button {{
    font: inherit;
    font-size: 13.5px;
    cursor: pointer;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background: #fff;
    color: var(--ink);
    min-height: 38px;
    padding: 5px 12px;
  }}
  button:hover {{ background: var(--paper); border-color: var(--blue); }}
  button.active {{ background: var(--blue); border-color: var(--blue); color: #fff; font-weight: 600; }}
  button.primary {{ background: var(--warm); border-color: var(--warm); color: #fff; font-weight: 600; }}
  button.primary:hover {{ background: #9a3412; border-color: #9a3412; color: #fff; }}
  button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible {{ outline: 3px solid var(--warm); outline-offset: 2px; }}
  .kpi-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 10px; margin-bottom: 20px; }}
  .kpi {{ border: 1px solid var(--rule); border-top: 3px solid var(--blue); padding: 9px 12px; }}
  .kpi.warm {{ border-top-color: var(--warm); }}
  .kpi .val {{ font-size: 20px; font-weight: 700; }}
  .kpi .lbl {{ font-size: 12px; color: var(--muted); }}
  .cheat-panel {{
    margin-bottom: 20px;
    border: 1px solid #fed7aa;
    border-left: 4px solid var(--warm);
    border-radius: 6px;
    padding: 12px 14px;
    background: #fffbf7;
  }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; background: #fff; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; min-width: 520px; }}
  th, td {{ padding: 8px 11px; border-bottom: 1px solid var(--rule); text-align: left; vertical-align: top; }}
  th {{ background: var(--surface); color: var(--muted); font-size: 12.5px; font-weight: 600; white-space: nowrap; }}
  tr:last-child td {{ border-bottom: none; }}
  code {{ font-family: ui-monospace, Menlo, "DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono", monospace; font-size: 0.88em; background: #f1f5f9; padding: 1px 4px; border-radius: 4px; overflow-wrap: anywhere; }}
  table code {{ white-space: nowrap; overflow-wrap: normal; }}
  .warn-txt {{ color: #9a3412; }}
  .item-card {{
    overflow-wrap: anywhere;
    border: 1px solid var(--rule);
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 14px;
    background: #fff;
  }}
  .item-head {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 6px;
    font-size: 13px;
    color: var(--muted);
    margin-bottom: 8px;
  }}
  .tag {{ display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 99px; background: var(--paper); color: var(--blue); margin-right: 4px; }}
  .tag.self {{ background: #fff7ed; color: var(--warm); }}
  .item-prompt {{ margin: 0 0 10px; font-weight: 500; }}
  .eq {{ overflow-x: auto; padding: 8px; background: var(--surface); border-radius: 6px; margin-bottom: 10px; text-align: center; }}
  .eq math {{ width: fit-content; margin: 0 auto; font-size: 1.08em; font-family: "STIX Two Math", "Latin Modern Math", "Cambria Math", "DejaVu Math TeX Gyre", serif; }}
  .opts {{ display: flex; flex-direction: column; gap: 7px; }}
  .opt-label {{ display: flex; gap: 8px; align-items: flex-start; padding: 7px 10px; border: 1px solid var(--rule); border-radius: 6px; cursor: pointer; font-size: 14.5px; }}
  .opt-label:hover {{ background: var(--paper); }}
  input[type="number"] {{ font: inherit; width: 8em; min-height: 40px; padding: 6px 10px; border: 1px solid #94a3b8; border-radius: 6px; }}
  textarea.scratch {{ width: 100%; min-height: 68px; font: inherit; font-size: 14px; padding: 8px 10px; border: 1px solid #cbd5e1; border-radius: 6px; margin-bottom: 8px; }}
  .step-box {{ display: flex; flex-direction: column; gap: 6px; margin-top: 8px; padding: 10px 12px; background: var(--surface); border-radius: 6px; font-size: 14px; }}
  .step-box label {{ display: flex; gap: 8px; align-items: flex-start; cursor: pointer; }}
  .item-meta-foot {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 10px; font-size: 13px; color: var(--muted); }}
  select {{ font: inherit; font-size: 13px; padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 5px; background: #fff; }}
  .review-box {{ margin-top: 10px; padding: 9px 12px; border-radius: 6px; background: var(--surface); border-left: 3px solid var(--blue); font-size: 13.5px; }}
  .review-box.ok {{ border-left-color: var(--ok); background: #ecfdf5; color: #065f46; }}
  .review-box.bad {{ border-left-color: var(--bad); background: #fef3f2; color: var(--bad); }}
  .triage-sec {{ margin-top: 24px; border: 1px solid var(--rule); border-top: 3px solid var(--warm); border-radius: 8px; padding: 14px 16px; background: #fff; }}
  .score-row {{ display: flex; flex-wrap: wrap; gap: 12px 28px; font-size: 15px; margin-bottom: 12px; }}
  .pill {{ display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 99px; }}
  .pill.high {{ background: #fef3f2; color: var(--bad); border: 1px solid #fecaca; }}
  .pill.low {{ background: #ecfdf5; color: var(--ok); border: 1px solid #a7f3d0; }}
  .item-card.active-focus {{ border-color: var(--blue); box-shadow: 0 0 0 1px rgba(23, 92, 211, 0.2); }}
  .item-elapsed {{ font-family: ui-monospace, Menlo, "DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono", monospace; font-size: 12.5px; color: var(--muted); background: var(--surface); padding: 2px 7px; border-radius: 4px; border: 1px solid var(--rule); }}
  .item-elapsed.over {{ color: var(--bad); background: #fef3f2; border-color: #fecaca; font-weight: 600; }}
  .handoff-box {{ width: 100%; min-height: 110px; margin-top: 8px; font: 12.5px/1.45 ui-monospace, Menlo, "DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono", monospace; padding: 8px; border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); }}
  footer {{ margin-top: 34px; padding-top: 14px; border-top: 1px solid var(--rule); font-size: 13px; color: var(--muted); }}
</style>
<main>
  <header>
    <div class="eyebrow">AI for Education · 期末与专题应试复习（Exam Preparation）</div>
    <h1>{esc(exam['title'])}</h1>
    <p class="subtitle">{esc(exam['subtitle'])}</p>
    <p class="scope"><strong>边界声明：</strong>{esc(exam['scope_note'])}</p>
  </header>

  <div class="kpi-strip">
    <div class="kpi"><div class="val">{s['total_points']} 分</div><div class="lbl">蓝图校验总分</div></div>
    <div class="kpi"><div class="val">{s['auto_points']} 分</div><div class="lbl">客观自动判分</div></div>
    <div class="kpi warm"><div class="val">{s['self_rubric_points']} 分</div><div class="lbl">解答按步自评</div></div>
    <div class="kpi"><div class="val">{exam['total_minutes']} min</div><div class="lbl">建议总限时</div></div>
  </div>

  <div class="toolbar">
    <div class="mode-group" role="group" aria-label="切换学习模式">
      <button type="button" id="mode-mock" class="active">计时模拟考（隐藏题眼）</button>
      <button type="button" id="mode-study">专题排雷与题眼速查</button>
    </div>
    <div class="timer-group">
      <span class="timer-readout" id="timer-display">{exam['total_minutes']:02d}:00</span>
      <button type="button" id="btn-timer-toggle">开始计时</button>
      <button type="button" id="btn-timer-reset">重置计时</button>
      <button type="button" class="primary" id="btn-submit">交卷并生成分诊报告</button>
    </div>
  </div>

  <p id="study-used" hidden role="status">本页交卷前已打开题眼与采分步骤。本次成绩仅供辅助练习，切回模拟模式也会保留此记录。</p>
  <section class="cheat-panel" id="cheat-panel" hidden>
    <h2 style="font-size:17px; margin:0 0 8px;">专题排雷与题眼速查表（模拟考模式下自动隐藏）</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>题号</th><th>识别题眼 → 第一步动作</th><th>高频失分陷阱</th></tr></thead>
        <tbody>{''.join(cheat_rows)}</tbody>
      </table>
    </div>
  </section>

  <section id="items-container" aria-label="试卷题目列表"></section>

  <section class="triage-sec" id="triage-panel" hidden aria-live="polite">
    <h2 style="font-size:19px; margin:0 0 8px;">交卷复盘与考前复习优先级分诊</h2>
    <div class="score-row" id="score-row"></div>
    <p style="font-size:13px; color:var(--muted); margin:0 0 10px;">
      注：<code>客观题自动得分</code> 与 <code>解答题按步自评分</code> 严格分开显示，不混算为已验证总分；排序公式 <code>priority = 失分 + 2 × 超时标记数</code>。
    </p>
    <div class="table-wrap">
      <table style="min-width:680px;">
        <thead><tr><th>优先级</th><th>专题</th><th>自动分</th><th>按步自评</th><th>失分</th><th>超时</th><th>建议补救 Skill</th><th>复盘动作</th></tr></thead>
        <tbody id="triage-body"></tbody>
      </table>
    </div>
    <details id="handoff-details" style="margin-top:12px;">
      <summary style="cursor:pointer; font-weight:600; font-size:14px;">导出复盘交接 JSON（供导师 / 路线图联动）</summary>
      <textarea class="handoff-box" id="handoff-json" readonly aria-label="交接复盘 JSON"></textarea>
    </details>
  </section>

  <footer>
    本模拟卷为严格离线自包含 HTML（零外部资源请求）。蓝图分值约束由 <code>exam_engine.py</code> 在构建阶段强制校验。
  </footer>
</main>
<script>
(() => {{
  const EXAM = {payload};
  const topicMap = Object.fromEntries(EXAM.topics.map((t) => [t.id, t]));
  const ERROR_TAG_PRIORITY = ["concept", "condition", "sign", "time"];
  const DEFAULT_ACTION_ADVICE = "重做本题并对照解析核对题眼与关键步骤";
  const ERROR_TAG_ADVICE = {{
    concept: "先回到概念辨析与反例纠偏（切勿直接背答案），再独立重做变式题",
    condition: "专门练习圈出题干前提与边界条件（如实对称、可对角化、适用范围）",
    sign: "保留草稿分步验算正负号与系数，交卷前用 trace/特殊值反代核对",
    time: "压缩第一步识别耗时，针对该专题做 3–5 分钟限时快写训练",
  }};
  let mode = "mock";
  let submitted = false;
  let studyUsed = false;
  let remainSec = EXAM.total_minutes * 60;
  let timerId = null;
  let activeItemId = null;
  const elapsedSec = Object.fromEntries(EXAM.items.map((it) => [it.id, 0]));
  const autoOverrunDone = new Set();

  function fmtTime(sec) {{
    const s = Math.max(0, sec);
    return `${{String(Math.floor(s / 60)).padStart(2, "0")}}:${{String(s % 60).padStart(2, "0")}}`;
  }}

  function setActiveItem(iid) {{
    activeItemId = iid;
    document.querySelectorAll(".item-card").forEach((c) => c.classList.toggle("active-focus", c.dataset.id === iid));
  }}

  function updateElapsedBadge(it) {{
    const el = document.querySelector(`.item-elapsed[data-item="${{it.id}}"]`);
    if (!el) return;
    const sec = elapsedSec[it.id] || 0;
    const over = sec > Number(it.target_minutes) * 60;
    el.textContent = `用时 ${{fmtTime(sec)}}`;
    el.classList.toggle("over", over);
  }}

  function renderTimer() {{
    document.getElementById("timer-display").textContent = fmtTime(remainSec);
  }}
  document.getElementById("btn-timer-toggle").addEventListener("click", (e) => {{
    if (timerId) {{
      clearInterval(timerId); timerId = null; e.target.textContent = "继续计时";
    }} else {{
      timerId = setInterval(() => {{
        remainSec = Math.max(0, remainSec - 1);
        renderTimer();
        if (activeItemId) {{
          elapsedSec[activeItemId] = (elapsedSec[activeItemId] || 0) + 1;
          const curIt = EXAM.items.find((x) => x.id === activeItemId);
          if (curIt) {{
            updateElapsedBadge(curIt);
            if (elapsedSec[activeItemId] > Number(curIt.target_minutes) * 60 && !autoOverrunDone.has(curIt.id)) {{
              autoOverrunDone.add(curIt.id);
              const chk = document.querySelector(`.overrun-chk[data-item="${{curIt.id}}"]`);
              if (chk) chk.checked = true;
            }}
          }}
        }}
      }}, 1000);
      e.target.textContent = "暂停计时";
    }}
  }});
  document.getElementById("btn-timer-reset").addEventListener("click", () => {{
    if (timerId) {{ clearInterval(timerId); timerId = null; }}
    remainSec = EXAM.total_minutes * 60;
    activeItemId = null;
    autoOverrunDone.clear();
    EXAM.items.forEach((it) => {{
      elapsedSec[it.id] = 0;
      updateElapsedBadge(it);
    }});
    document.querySelectorAll(".item-card").forEach((c) => c.classList.remove("active-focus"));
    document.getElementById("btn-timer-toggle").textContent = "开始计时";
    renderTimer();
  }});

  const container = document.getElementById("items-container");
  EXAM.items.forEach((it, idx) => {{
    const card = document.createElement("article");
    card.className = "item-card";
    card.dataset.id = it.id;
    card.addEventListener("focusin", () => setActiveItem(it.id));
    card.addEventListener("click", () => setActiveItem(it.id));
    const isRubric = it.kind === "rubric_steps";
    const head = document.createElement("div");
    head.className = "item-head";
    head.innerHTML = `<span><span class="tag${{isRubric ? " self" : ""}}">${{isRubric ? "解答自评" : (it.kind === "mcq" ? "客观单选" : "数值计算")}}</span><strong>Q${{idx + 1}}</strong> · ${{topicMap[it.topic_id].title}}</span><span>${{it.points}} 分 · 建议 ${{it.target_minutes}} min</span>`;
    card.appendChild(head);

    const p = document.createElement("p");
    p.className = "item-prompt";
    p.textContent = it.prompt;
    card.appendChild(p);

    if (it.mathml) {{
      const eq = document.createElement("div");
      eq.className = "eq";
      eq.innerHTML = it.mathml;
      card.appendChild(eq);
    }}

    if (it.kind === "mcq") {{
      const opts = document.createElement("div");
      opts.className = "opts";
      it.options.forEach((optTxt, oi) => {{
        const lbl = document.createElement("label");
        lbl.className = "opt-label";
        lbl.innerHTML = `<input type="radio" name="ans-${{it.id}}" value="${{oi}}" /> <span>${{optTxt}}</span>`;
        opts.appendChild(lbl);
      }});
      card.appendChild(opts);
    }} else if (it.kind === "numeric") {{
      const inp = document.createElement("input");
      inp.type = "number";
      inp.step = "any";
      inp.placeholder = "输入数值";
      inp.id = `ans-${{it.id}}`;
      inp.setAttribute("aria-label", `Q${{idx + 1}} 数值答案`);
      card.appendChild(inp);
    }} else {{
      const ta = document.createElement("textarea");
      ta.className = "scratch";
      ta.placeholder = "在此简要写下推导步骤与结论（交卷后或切换到排雷模式展开采分点自评）";
      card.appendChild(ta);

      const sbox = document.createElement("div");
      sbox.className = "step-box";
      sbox.id = `steps-${{it.id}}`;
      sbox.hidden = true;
      const sh = document.createElement("strong");
      sh.textContent = "按步采分自评（仅作自检，不计入客观自动分）：";
      sbox.appendChild(sh);
      it.rubric_steps.forEach((st, si) => {{
        const lbl = document.createElement("label");
        lbl.innerHTML = `<input type="checkbox" class="step-chk" data-item="${{it.id}}" data-pts="${{st.points}}" data-idx="${{si}}" /> <span>[+${{st.points}}分] ${{st.label}}</span>`;
        lbl.querySelector("input").addEventListener("change", () => {{ if (submitted) runTriage(); }});
        sbox.appendChild(lbl);
      }});
      card.appendChild(sbox);
    }}

    const foot = document.createElement("div");
    foot.className = "item-meta-foot";
    foot.innerHTML = `<span class="item-elapsed" data-item="${{it.id}}">用时 00:00</span>
      <label><input type="checkbox" class="overrun-chk" data-item="${{it.id}}" /> 本题超时</label>
      <label>错因标签：<select class="err-tag" data-item="${{it.id}}"><option value="">无 / 未作答</option><option value="concept">概念混淆</option><option value="sign">符号粗心</option><option value="condition">漏看条件</option><option value="time">时间不足</option></select></label>`;
    foot.querySelector(".overrun-chk").addEventListener("change", () => {{ if (submitted) runTriage(); }});
    foot.querySelector(".err-tag").addEventListener("change", () => {{ if (submitted) runTriage(); }});
    card.appendChild(foot);

    const rev = document.createElement("div");
    rev.className = "review-box";
    rev.id = `rev-${{it.id}}`;
    rev.hidden = true;
    card.appendChild(rev);

    container.appendChild(card);
  }});

  function syncVisibility() {{
    if (!submitted && mode === "study") studyUsed = true;
    document.getElementById("study-used").hidden = !studyUsed;
    const showHints = mode === "study" || submitted;
    document.getElementById("cheat-panel").hidden = !showHints;
    document.getElementById("mode-mock").classList.toggle("active", mode === "mock");
    document.getElementById("mode-study").classList.toggle("active", mode === "study");
    EXAM.items.forEach((it) => {{
      const sbox = document.getElementById(`steps-${{it.id}}`);
      if (sbox) sbox.hidden = !showHints;
      const rev = document.getElementById(`rev-${{it.id}}`);
      if (!submitted) {{
        if (mode === "study") {{
          rev.hidden = false;
          rev.className = "review-box";
          rev.innerHTML = `<strong>题眼提示：</strong>${{it.method_cue}}`;
        }} else {{
          rev.hidden = true;
        }}
      }}
    }});
  }}

  function runTriage() {{
    submitted = true;
    document.querySelectorAll('input[name^="ans-"], input[id^="ans-"], #btn-timer-toggle, #btn-timer-reset')
      .forEach(el => el.disabled = true);
    if (timerId) {{ clearInterval(timerId); timerId = null; }}
    document.getElementById("btn-timer-toggle").textContent = "已交卷";
    const stats = Object.fromEntries(EXAM.topics.map((t) => [t.id, {{
      topic_id: t.id, title: t.title, skill: t.remediation_skill,
      auto_earned: 0, auto_max: 0, self_earned: 0, self_max: 0, lost: 0, overrun: 0,
      error_tag_counts: {{}},
    }}]));
    let autoE = 0, autoM = 0, selfE = 0, selfM = 0;

    EXAM.items.forEach((it) => {{
      const st = stats[it.topic_id];
      const ov = document.querySelector(`.overrun-chk[data-item="${{it.id}}"]`).checked;
      if (ov) st.overrun += 1;
      const tag = document.querySelector(`.err-tag[data-item="${{it.id}}"]`).value;
      if (tag && ERROR_TAG_ADVICE[tag]) {{
        st.error_tag_counts[tag] = (st.error_tag_counts[tag] || 0) + 1;
      }}
      const rev = document.getElementById(`rev-${{it.id}}`);
      rev.hidden = false;
      if (it.kind === "mcq") {{
        autoM += it.points; st.auto_max += it.points;
        const checked = document.querySelector(`input[name="ans-${{it.id}}"]:checked`);
        const ok = checked && parseInt(checked.value, 10) === it.answer_index;
        const earned = ok ? it.points : 0;
        autoE += earned; st.auto_earned += earned; st.lost += it.points - earned;
        rev.className = "review-box " + (ok ? "ok" : "bad");
        rev.textContent = (ok ? "客观判分：正确。 " : "客观判分：未得分。 ") + it.explanation + " 常见坑：" + it.common_traps.join("；");
      }} else if (it.kind === "numeric") {{
        autoM += it.points; st.auto_max += it.points;
        const raw = document.getElementById(`ans-${{it.id}}`).value.trim();
        const val = parseFloat(raw);
        const ok = raw !== "" && Number.isFinite(val) && Math.abs(val - it.answer) <= (it.tolerance || 0.01);
        const earned = ok ? it.points : 0;
        autoE += earned; st.auto_earned += earned; st.lost += it.points - earned;
        rev.className = "review-box " + (ok ? "ok" : "bad");
        rev.textContent = (ok ? "客观判分：正确。 " : `客观判分：未得分（参考值 ${{it.answer}}）。 `) + it.explanation;
      }} else {{
        selfM += it.points; st.self_max += it.points;
        let earned = 0;
        document.querySelectorAll(`.step-chk[data-item="${{it.id}}"]:checked`).forEach((c) => {{ earned += parseInt(c.dataset.pts, 10); }});
        selfE += earned; st.self_earned += earned; st.lost += it.points - earned;
        rev.className = "review-box";
        rev.textContent = `按步自评：${{earned}} / ${{it.points}} 分。解析：${{it.explanation}}`;
      }}
    }});

    document.getElementById("score-row").innerHTML = `<span><strong>客观题自动得分：</strong>${{autoE}} / ${{autoM}}</span><span><strong>解答题按步自评分（独立统计）：</strong>${{selfE}} / ${{selfM}}</span>`;
    const ranked = Object.values(stats).map((x) => {{
      const keys = Object.keys(x.error_tag_counts);
      let dominant = null;
      if (keys.length) {{
        keys.sort((a, b) => (x.error_tag_counts[b] - x.error_tag_counts[a]) || (ERROR_TAG_PRIORITY.indexOf(a) - ERROR_TAG_PRIORITY.indexOf(b)));
        dominant = keys[0];
      }}
      const action_advice = dominant ? ERROR_TAG_ADVICE[dominant] : (x.overrun > 0 ? ERROR_TAG_ADVICE.time : DEFAULT_ACTION_ADVICE);
      return {{ ...x, prio: x.lost + 2 * x.overrun, dominant_error_tag: dominant, action_advice }};
    }}).sort((a, b) => b.prio - a.prio || b.lost - a.lost);

    const tb = document.getElementById("triage-body");
    tb.innerHTML = "";
    ranked.forEach((r, i) => {{
      const tr = document.createElement("tr");
      const badge = r.prio > 0 ? `<span class="pill high">P${{i + 1}} (${{r.prio}})</span>` : `<span class="pill low">稳定 (0)</span>`;
      tr.innerHTML = `<td>${{badge}}</td><td>${{r.title}}</td><td>${{r.auto_max ? r.auto_earned + "/" + r.auto_max : "—"}}</td><td>${{r.self_max ? r.self_earned + "/" + r.self_max : "—"}}</td><td>${{r.lost}}</td><td>${{r.overrun}}</td><td><code>${{r.skill}}</code></td><td style="min-width:190px;font-size:13px;">${{r.action_advice}}</td>`;
      tb.appendChild(tr);
    }});
    document.getElementById("handoff-json").value = JSON.stringify({{
      exam_id: EXAM.id,
      study_opened_before_submit: studyUsed,
      auto_earned: autoE,
      auto_total: autoM,
      self_earned: selfE,
      self_total: selfM,
      elapsed_sec: elapsedSec,
      triage_ranking: ranked.map((r) => ({{
        topic_id: r.topic_id,
        title: r.title,
        lost_points: r.lost,
        overrun_count: r.overrun,
        priority_score: r.prio,
        dominant_error_tag: r.dominant_error_tag,
        recommended_skill: r.skill,
        action_advice: r.action_advice,
      }})),
    }}, null, 2);
    document.getElementById("triage-panel").hidden = false;
    syncVisibility();
  }}

  document.getElementById("mode-mock").addEventListener("click", () => {{ mode = "mock"; syncVisibility(); }});
  document.getElementById("mode-study").addEventListener("click", () => {{ mode = "study"; syncVisibility(); }});
  document.getElementById("btn-submit").addEventListener("click", runTriage);
  syncVisibility();
}})();
</script>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("exam", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    exam = json.loads(args.exam.read_text(encoding="utf-8"))
    out_html = build_exam_html(exam)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
