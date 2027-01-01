"""Build a standalone offline interactive learning roadmap HTML from a validated curriculum JSON."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from validate_curriculum import validate_curriculum  # noqa: E402

FORM_META = {
    "courseware": {"label": "交互课件", "color": "#175cd3", "bg": "#eff5ff", "skill": "create-interactive-courseware"},
    "explorable-article": {"label": "交互长文", "color": "#0284c7", "bg": "#f0f9ff", "skill": "explorable-articles"},
    "tutor-practice": {"label": "诊断辅导", "color": "#087f5b", "bg": "#ecfdf5", "skill": "socratic-tutor-practice"},
    "virtual-lab": {"label": "虚拟实验", "color": "#0f766e", "bg": "#f0fdfa", "skill": "virtual-lab-workbench"},
    "paper-repro": {"label": "论文复现", "color": "#c2410c", "bg": "#fff7ed", "skill": "research-paper-repro"},
    "project": {"label": "综合项目", "color": "#334155", "bg": "#f1f5f9", "skill": "project-based-learning"},
    "exam-prep": {"label": "应试复习", "color": "#b42318", "bg": "#fef3f2", "skill": "exam-prep-coach"},
}


def build_roadmap_html(data: dict) -> str:
    res = validate_curriculum(data)
    if res["errors"]:
        raise ValueError("Refusing to build invalid curriculum: " + "; ".join(res["errors"]))

    s = res["summary"]
    payload = json.dumps(
        {"curriculum": data, "summary": s, "form_meta": FORM_META},
        ensure_ascii=False,
    ).replace("</", "<\\/")

    def esc(x: object) -> str:
        return html.escape(str(x))

    constraints_html = "".join(f"<li>{esc(c)}</li>" for c in data.get("constraints", []))
    outcomes_html = "".join(
        f"""<tr>
  <td><code>{esc(o['id'])}</code></td>
  <td>{esc(o['statement'])}</td>
  <td class="muted">{esc(o.get('assessment_type', ''))}</td>
</tr>"""
        for o in data["outcomes"]
    )
    ms_html = "".join(
        f"""<div class="ms-card">
  <div class="ms-head">
    <span class="ms-wk">第 {esc(ms.get('week', '-'))} 周</span>
    <span class="ms-type">{esc(ms['evidence_type'])}</span>
  </div>
  <h3>{esc(ms['title'])}</h3>
  <p>{esc(ms['criteria'])}</p>
  <div class="ms-mods">关联模块：{' '.join(f'<code>{esc(mid)}</code>' for mid in ms['module_ids'])}</div>
</div>"""
        for ms in data["milestones"]
    )

    week_cap = float(data["max_hours_per_week"])
    week_bars = []
    for wk_str, hrs in s["week_hours"].items():
        pct = min(100.0, (hrs / week_cap) * 100.0)
        week_bars.append(
            f"""<div class="wk-row">
  <span class="wk-lbl">第 {esc(wk_str)} 周</span>
  <div class="wk-track"><div class="wk-fill" style="width:{pct:.1f}%"></div></div>
  <span class="wk-hrs">{hrs:g} / {week_cap:g} h</span>
</div>"""
        )

    present_forms = [f for f in FORM_META if any(m["form"] == f for m in data["modules"])]
    filter_btns_html = '<button type="button" data-form="all" class="active">全部形式</button>' + "".join(
        f'<button type="button" data-form="{f}">{esc(FORM_META[f]["label"])}</button>' for f in present_forms
    )
    legend_html = "".join(
        f'<span><i class="leg-dot" style="background:{FORM_META[f]["color"]}"></i>{esc(FORM_META[f]["label"])} ({esc(FORM_META[f]["skill"])})</span>'
        for f in present_forms
    )
    title = esc(data["title"])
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
    --ok: #087f5b;
    --warm: #c2410c;
    --slate: #334155;
    --rule: #dde3ea;
    --paper: #eff5ff;
  }}
  * {{ box-sizing: border-box; }}
  [hidden] {{ display: none !important; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 16px/1.66 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", "PingFang SC", sans-serif;
    font-variant-numeric: tabular-nums;
  }}
  main {{
    max-width: 1120px;
    margin: auto;
    padding: clamp(20px, 4vw, 42px) clamp(14px, 3.5vw, 32px) 64px;
  }}
  header {{
    border-bottom: 1.5px solid var(--ink);
    padding-bottom: 18px;
    margin-bottom: 20px;
  }}
  .eyebrow {{ font-size: 12.5px; font-weight: 700; letter-spacing: 0.08em; color: var(--blue); }}
  h1 {{ font-size: clamp(24px, 3.3vw, 36px); line-height: 1.24; margin: 6px 0 8px; }}
  .subtitle {{ color: var(--muted); margin: 0 0 12px; font-size: 15.5px; }}
  .meta-box {{
    background: var(--surface);
    border-left: 3px solid var(--blue);
    padding: 10px 14px;
    font-size: 14px;
  }}
  .meta-box ul {{ margin: 6px 0 0; padding-left: 18px; color: var(--muted); }}
  .scope {{ margin: 10px 0 0; font-size: 13.5px; color: var(--muted); }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 10px;
    margin: 18px 0 26px;
  }}
  .kpi {{
    border: 1px solid var(--rule);
    border-top: 3px solid var(--blue);
    padding: 10px 12px;
  }}
  .kpi .val {{ font-size: 22px; font-weight: 700; line-height: 1.2; }}
  .kpi .lbl {{ font-size: 12.5px; color: var(--muted); margin-top: 2px; }}
  section {{
    margin-top: 32px;
    padding-top: 20px;
    border-top: 1px solid var(--rule);
  }}
  h2 {{ font-size: clamp(19px, 2.2vw, 24px); margin: 0 0 6px; }}
  h3 {{ font-size: 16.5px; margin: 6px 0; }}
  .sec-sub {{ color: var(--muted); font-size: 14.5px; margin: 0 0 14px; }}
  code {{
    font-family: ui-monospace, "JetBrains Mono", Menlo, Consolas, monospace;
    font-size: 0.88em;
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 4px;
    overflow-wrap: anywhere;
  }}
  table code {{
    white-space: nowrap;
    overflow-wrap: normal;
  }}
  .dag-hint {{
    display: none;
    font-size: 12px;
    color: var(--muted);
    margin: 0 0 6px;
  }}
  @media (max-width: 780px) {{
    .dag-hint {{ display: block; }}
  }}
  .filter-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
    align-items: center;
  }}
  button {{
    font: inherit;
    font-size: 13.5px;
    cursor: pointer;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background: #fff;
    color: var(--ink);
    min-height: 36px;
    padding: 4px 11px;
  }}
  button:hover {{ background: var(--paper); border-color: var(--blue); }}
  button.active {{ background: var(--blue); border-color: var(--blue); color: #fff; font-weight: 600; }}
  button:focus-visible {{ outline: 3px solid var(--warm); outline-offset: 2px; }}
  .legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    font-size: 12.5px;
    color: var(--muted);
    margin-bottom: 10px;
  }}
  .leg-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 4px; vertical-align: -1px; }}
  .dag-shell {{
    border: 1px solid var(--rule);
    border-radius: 8px;
    background: #fafcff;
    padding: 10px;
  }}
  .dag-scroll {{ overflow-x: auto; }}
  .dag-scroll svg {{ display: block; width: 100%; min-width: 760px; height: auto; }}
  .dag-node {{ cursor: pointer; }}
  .dag-node:focus {{ outline: none; }}
  .dag-node:focus-visible rect.node-bg {{ stroke: #c2410c; stroke-width: 3; }}
  .inspector {{
    margin-top: 14px;
    border: 1px solid var(--rule);
    border-left: 4px solid var(--blue);
    border-radius: 6px;
    padding: 14px 16px;
    background: var(--bg);
  }}
  .ins-head {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    margin-bottom: 6px;
  }}
  .form-badge {{
    display: inline-block;
    font-size: 12px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 99px;
  }}
  .ins-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
    gap: 10px 18px;
    font-size: 14px;
    margin-top: 8px;
  }}
  .ins-grid ul {{ margin: 4px 0 0; padding-left: 18px; color: var(--ink); }}
  .ins-label {{ font-size: 12.5px; color: var(--muted); font-weight: 600; }}
  .wk-list {{ display: flex; flex-direction: column; gap: 9px; margin-bottom: 14px; }}
  .wk-row {{
    display: grid;
    grid-template-columns: 68px 1fr 86px;
    gap: 10px;
    align-items: center;
    font-size: 14px;
  }}
  .wk-track {{ height: 10px; background: #e5eaf1; border-radius: 99px; overflow: hidden; }}
  .wk-fill {{ height: 100%; background: var(--blue); border-radius: 99px; }}
  .wk-hrs {{ text-align: right; color: var(--muted); font-size: 13px; white-space: nowrap; }}
  .mod-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
    gap: 12px;
  }}
  .mod-card {{
    border: 1px solid var(--rule);
    border-left: 4px solid var(--blue);
    border-radius: 6px;
    padding: 12px 14px;
    cursor: pointer;
    background: var(--bg);
    text-align: left;
    min-height: auto;
  }}
  .mod-card.selected {{ box-shadow: 0 0 0 2px var(--blue); background: #f8fbff; }}
  .mod-card.completed {{ background: #f0fdf7; }}
  .mod-card.unlocked {{ border-style: dashed; border-top-color: var(--ok); border-right-color: var(--ok); border-bottom-color: var(--ok); }}
  .mod-card.dimmed {{ opacity: 0.35; }}
  .status-pill {{ display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 99px; margin-left: 6px; }}
  .status-pill.done {{ background: #ecfdf5; color: var(--ok); border: 1px solid #a7f3d0; }}
  .status-pill.open {{ background: #eff5ff; color: var(--blue); border: 1px dashed var(--ok); }}
  .status-pill.locked {{ background: var(--surface); color: var(--muted); border: 1px solid var(--rule); }}
  .progress-pill {{ font-size: 13px; font-weight: 600; color: var(--ok); background: #ecfdf5; border: 1px solid #a7f3d0; padding: 4px 10px; border-radius: 99px; }}
  button.done-btn {{ background: #ecfdf5; border-color: var(--ok); color: var(--ok); font-weight: 600; }}
  button.done-btn.is-done {{ background: var(--ok); color: #fff; }}
  .mod-meta {{ font-size: 12.5px; color: var(--muted); margin-bottom: 4px; display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; }}
  .mod-title {{ font-weight: 600; font-size: 15px; margin-bottom: 4px; }}
  .mod-skill {{ font-size: 12.5px; color: var(--muted); }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14.5px; min-width: 480px; }}
  th, td {{ padding: 9px 12px; border-bottom: 1px solid var(--rule); text-align: left; vertical-align: top; }}
  th {{ background: var(--surface); color: var(--muted); font-size: 13px; font-weight: 600; }}
  tr:last-child td {{ border-bottom: none; }}
  .muted {{ color: var(--muted); }}
  .ms-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr));
    gap: 12px;
  }}
  .ms-card {{
    border: 1px solid var(--rule);
    border-top: 3px solid var(--ok);
    border-radius: 6px;
    padding: 12px 14px;
  }}
  .ms-head {{ display: flex; justify-content: space-between; font-size: 12.5px; color: var(--muted); }}
  .ms-type {{ background: #ecfdf5; color: var(--ok); padding: 1px 7px; border-radius: 99px; font-weight: 600; }}
  .ms-card p {{ margin: 6px 0; font-size: 14px; }}
  .ms-mods {{ font-size: 12.5px; color: var(--muted); }}
  footer {{
    margin-top: 38px;
    padding-top: 16px;
    border-top: 1px solid var(--rule);
    font-size: 13px;
    color: var(--muted);
  }}
</style>
<main>
  <header>
    <div class="eyebrow">AI for Education · 课程体系与学习路线图</div>
    <h1>{title}</h1>
    <p class="subtitle">{esc(data.get('subtitle', ''))}</p>
    <div class="meta-box">
      <div><strong>目标学习者：</strong>{esc(data['target_learner'])}</div>
      {f"<ul>{constraints_html}</ul>" if constraints_html else ''}
    </div>
    <p class="scope"><strong>规划边界声明：</strong>{esc(data['scope_note'])}</p>
  </header>

  <div class="kpi-strip">
    <div class="kpi"><div class="val">{s['module_count']}</div><div class="lbl">学习模块</div></div>
    <div class="kpi"><div class="val">{len(s['week_hours'])} 周</div><div class="lbl">排期周期</div></div>
    <div class="kpi"><div class="val">{s['total_hours']:g} / {float(data['total_hours_budget']):g} h</div><div class="lbl">估算学时 / 预算</div></div>
    <div class="kpi"><div class="val">{s['outcome_count']}</div><div class="lbl">覆盖学习成果</div></div>
    <div class="kpi"><div class="val">{s['milestone_count']}</div><div class="lbl">验收里程碑</div></div>
  </div>

  <section id="dag">
    <h2>1. 先修依赖拓扑图（DAG）与教学形式路由</h2>
    <p class="sec-sub">点击任意模块节点查看其先修依赖（蓝线）、解锁后续（橙线）以及推荐使用的教学形式 Skill。</p>
    <div class="filter-bar" id="form-filters" role="group" aria-label="按教学形式筛选">
      {filter_btns_html}
      <span class="progress-pill" id="progress-summary"></span>
      <button type="button" id="btn-reset-progress" hidden>重置进度</button>
    </div>
    <div class="legend">
      {legend_html}
    </div>
    <div class="dag-shell">
      <p class="dag-hint">← 左右滑动查看完整拓扑图，或直接点击下方周次模块卡片 →</p>
      <div class="dag-scroll">
        <svg id="dag-svg" role="img" aria-label="课程先修依赖拓扑图"></svg>
      </div>
    </div>
    <div class="inspector" id="inspector" aria-live="polite"></div>
  </section>

  <section id="pacing">
    <h2>2. 每周负荷分布与模块卡片</h2>
    <p class="sec-sub">每周学时均已通过上限校验（≤ {float(data['max_hours_per_week']):g} h/周）；手机端可直接点击下方卡片切换详情。</p>
    <div class="wk-list">
      {''.join(week_bars)}
    </div>
    <div class="mod-grid" id="mod-grid"></div>
  </section>

  <section id="outcomes">
    <h2>3. 可验收学习成果（Outcomes）</h2>
    <p class="sec-sub">每个学习成果均已验证至少被一个模块覆盖。</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>成果描述</th><th>评估证据</th></tr></thead>
        <tbody>{outcomes_html}</tbody>
      </table>
    </div>
  </section>

  <section id="milestones">
    <h2>4. 验收里程碑（Milestones）</h2>
    <p class="sec-sub">仅展示规划中的验收标准，实际掌握情况须以真实无提示作答、脚本对拍或项目产出为准。</p>
    <div class="ms-grid">{ms_html}</div>
  </section>

  <footer>
    本页面为严格离线自包含 HTML（零外部资源请求）。结构约束由 <code>validate_curriculum.py</code> 自动校验，但学时估算与排期节奏不构成实证学习成效保证。
  </footer>
</main>
<script>
(() => {{
  const DATA = {payload};
  const CUR = DATA.curriculum;
  const SUM = DATA.summary;
  const FMETA = DATA.form_meta;
  const NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  const modById = Object.fromEntries(CUR.modules.map((m) => [m.id, m]));
  const childrenMap = Object.fromEntries(CUR.modules.map((m) => [m.id, []]));
  CUR.modules.forEach((m) => m.prerequisites.forEach((p) => childrenMap[p].push(m.id)));

  // Group by topological layer
  const layersMap = {{}};
  let maxLayer = 0;
  CUR.modules.forEach((m) => {{
    const l = SUM.layers[m.id] || 0;
    if (l > maxLayer) maxLayer = l;
    (layersMap[l] = layersMap[l] || []).push(m);
  }});
  let maxRows = 1;
  for (let l = 0; l <= maxLayer; l++) {{
    const arr = layersMap[l] || [];
    arr.sort((a, b) => a.week - b.week || a.id.localeCompare(b.id));
    if (arr.length > maxRows) maxRows = arr.length;
  }}

  const nodeW = 168, nodeH = 72, colGap = 48, rowGap = 24, padX = 20, padY = 26;
  const svgW = padX * 2 + (maxLayer + 1) * nodeW + maxLayer * colGap;
  const svgH = Math.max(220, padY * 2 + maxRows * nodeH + (maxRows - 1) * rowGap);
  const pos = {{}};
  for (let l = 0; l <= maxLayer; l++) {{
    const arr = layersMap[l] || [];
    const colH = arr.length * nodeH + (arr.length - 1) * rowGap;
    const startY = (svgH - colH) / 2;
    const x = padX + l * (nodeW + colGap);
    arr.forEach((m, idx) => {{
      pos[m.id] = {{ x, y: startY + idx * (nodeH + rowGap) }};
    }});
  }}

  let selectedId = SUM.topo_order[0];
  let filterForm = "all";
  const STORAGE_KEY = "ai_edu_roadmap_v1:" + CUR.id;
  function loadCompleted() {{
    try {{
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return new Set();
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? new Set(arr.filter((id) => Boolean(modById[id]))) : new Set();
    }} catch (_) {{
      return new Set();
    }}
  }}
  function saveCompleted() {{
    try {{
      localStorage.setItem(STORAGE_KEY, JSON.stringify([...completedSet]));
    }} catch (_) {{}}
  }}
  const completedSet = loadCompleted();
  function enforcePrerequisites() {{
    for (const id of SUM.topo_order) {{
      if (!modById[id].prerequisites.every(p => completedSet.has(p))) completedSet.delete(id);
    }}
  }}
  enforcePrerequisites();
  function isUnlocked(m) {{
    return !completedSet.has(m.id) && m.prerequisites.every((p) => completedSet.has(p));
  }}

  const svg = document.getElementById("dag-svg");
  const inspector = document.getElementById("inspector");
  const modGrid = document.getElementById("mod-grid");
  const progressSummary = document.getElementById("progress-summary");
  const resetProgressBtn = document.getElementById("btn-reset-progress");

  function charWidth(ch) {{
    return ch.charCodeAt(0) > 127 ? 2 : 1;
  }}

  function wrapTitle(str, maxUnits = 22) {{
    const tokens = str.match(/[A-Za-z0-9().,:+-]+|\\s+|./g) || [str];
    const lines = [""];
    let width = 0;
    for (const tok of tokens) {{
      if (/^\\s+$/.test(tok)) {{
        if (lines[lines.length - 1] && width + 1 <= maxUnits) {{
          lines[lines.length - 1] += " ";
          width += 1;
        }}
        continue;
      }}
      const tw = [...tok].reduce((acc, ch) => acc + charWidth(ch), 0);
      if (width > 0 && width + tw > maxUnits) {{
        if (lines.length === 2) {{
          const last = lines[1].replace(/\\s+$/, "");
          lines[1] = last.slice(0, Math.max(1, last.length - 1)) + "…";
          break;
        }}
        lines.push(tok);
        width = tw;
      }} else {{
        lines[lines.length - 1] += tok;
        width += tw;
      }}
    }}
    return lines.map((s) => s.trim()).filter(Boolean);
  }}

  function renderDag() {{
    svg.setAttribute("viewBox", `0 0 ${{svgW}} ${{svgH}}`);
    svg.innerHTML = "";
    const defs = el("defs");
    [["arr-gray", "#94a3b8"], ["arr-blue", "#175cd3"], ["arr-warm", "#c2410c"]].forEach(([id, col]) => {{
      const mk = el("marker", {{ id, markerWidth: 7, markerHeight: 7, refX: 6.2, refY: 3.5, orient: "auto" }});
      mk.appendChild(el("path", {{ d: "M0,0 L7,3.5 L0,7 z", fill: col }}));
      defs.appendChild(mk);
    }});
    svg.appendChild(defs);

    const sel = modById[selectedId];
    const upSet = new Set(sel ? sel.prerequisites : []);
    const downSet = new Set(sel ? childrenMap[selectedId] : []);

    // Edges
    CUR.modules.forEach((m) => {{
      m.prerequisites.forEach((pre) => {{
        const a = pos[pre], b = pos[m.id];
        const x1 = a.x + nodeW, y1 = a.y + nodeH / 2;
        const x2 = b.x, y2 = b.y + nodeH / 2;
        const cx = (x1 + x2) / 2;
        const isUp = m.id === selectedId;
        const isDown = pre === selectedId;
        const stroke = isUp ? "#175cd3" : (isDown ? "#c2410c" : "#cbd5e1");
        const marker = isUp ? "url(#arr-blue)" : (isDown ? "url(#arr-warm)" : "url(#arr-gray)");
        svg.appendChild(el("path", {{
          d: `M${{x1}},${{y1}} C${{cx}},${{y1}} ${{cx}},${{y2}} ${{x2 - 2}},${{y2}}`,
          fill: "none",
          stroke,
          "stroke-width": isUp || isDown ? 2.4 : 1.4,
          "marker-end": marker,
        }}));
      }});
    }});

    // Nodes
    CUR.modules.forEach((m) => {{
      const p = pos[m.id];
      const fm = FMETA[m.form];
      const isSel = m.id === selectedId;
      const isUp = upSet.has(m.id);
      const isDown = downSet.has(m.id);
      const isDone = completedSet.has(m.id);
      const isOpen = isUnlocked(m);
      const dim = filterForm !== "all" && m.form !== filterForm && !isSel;

      const g = el("g", {{
        class: "dag-node",
        tabindex: 0,
        role: "button",
        "aria-label": `${{m.title}}（第${{m.week}}周，${{fm.label}}${{isDone ? "，已完成" : (isOpen ? "，当前可学" : "")}}）`,
        opacity: dim ? 0.3 : 1,
        "data-id": m.id,
      }});
      const strokeCol = isDone ? "#087f5b" : (isSel ? fm.color : (isOpen ? "#087f5b" : (isUp ? "#175cd3" : (isDown ? "#c2410c" : "#cbd5e1"))));
      const bgFill = isDone ? "#ecfdf5" : (isSel ? fm.bg : "#ffffff");
      const bgAttrs = {{
        class: "node-bg",
        x: p.x, y: p.y, width: nodeW, height: nodeH, rx: 7,
        fill: bgFill,
        stroke: strokeCol,
        "stroke-width": isSel ? 2.4 : (isDone || isOpen || isUp || isDown ? 1.8 : 1.2),
      }};
      if (isOpen && !isSel && !isDone) bgAttrs["stroke-dasharray"] = "5,3";
      g.appendChild(el("rect", bgAttrs));
      g.appendChild(el("rect", {{
        x: p.x, y: p.y, width: 5, height: nodeH, rx: 2, fill: isDone ? "#087f5b" : fm.color,
      }}));
      const prefix = isDone ? "✓ " : (isOpen ? "● " : "");
      g.appendChild(el("text", {{
        x: p.x + 12, y: p.y + 18, "font-size": 10.5, fill: isDone ? "#087f5b" : "#525866", "font-weight": 600,
      }}, `${{prefix}}W${{m.week}} · ${{m.estimated_hours}}h · ${{fm.label}}`));
      const lines = wrapTitle(m.title, 22);
      lines.forEach((ln, idx) => {{
        g.appendChild(el("text", {{
          x: p.x + 12, y: p.y + 38 + idx * 16, "font-size": 12.2, fill: "#111827", "font-weight": 600,
        }}, ln));
      }});
      const activate = () => {{ selectedId = m.id; renderAll(); }};
      g.addEventListener("click", activate);
      g.addEventListener("keydown", (e) => {{
        if (e.key === "Enter" || e.key === " ") {{ e.preventDefault(); activate(); }}
      }});
      svg.appendChild(g);
    }});
  }}

  function renderInspector() {{
    const m = modById[selectedId];
    if (!m) return;
    const fm = FMETA[m.form];
    const isDone = completedSet.has(m.id);
    const isOpen = isUnlocked(m);
    inspector.innerHTML = "";
    inspector.style.borderLeftColor = isDone ? "#087f5b" : fm.color;

    const head = document.createElement("div");
    head.className = "ins-head";
    const badge = document.createElement("span");
    badge.className = "form-badge";
    badge.style.color = fm.color;
    badge.style.background = fm.bg;
    badge.textContent = fm.label;
    head.appendChild(badge);
    const stPill = document.createElement("span");
    stPill.className = "status-pill " + (isDone ? "done" : (isOpen ? "open" : "locked"));
    stPill.textContent = isDone ? "✓ 已完成" : (isOpen ? "当前可学" : "待完成先修");
    head.appendChild(stPill);
    const meta = document.createElement("span");
    meta.style.fontSize = "13.5px";
    meta.style.color = "#525866";
    meta.textContent = `第 ${{m.week}} 周 · 估算 ${{m.estimated_hours}}h · 推荐 Skill：${{m.recommended_skill}}`;
    head.appendChild(meta);

    const toggleBtn = document.createElement("button");
    toggleBtn.type = "button";
    toggleBtn.id = "btn-toggle-complete";
    toggleBtn.className = "done-btn" + (isDone ? " is-done" : "");
    toggleBtn.style.marginLeft = "auto";
    toggleBtn.textContent = isDone ? "✓ 已完成（点击取消）" : "标记已完成";
    toggleBtn.disabled = !isDone && !isOpen;
    if (toggleBtn.disabled) toggleBtn.textContent = "请先完成先修模块";
    if (isDone) toggleBtn.textContent = "取消完成（同时撤销依赖模块的完成标记）";
    toggleBtn.addEventListener("click", () => {{
      if (completedSet.has(m.id)) completedSet.delete(m.id);
      else if (isUnlocked(m)) completedSet.add(m.id);
      enforcePrerequisites();
      saveCompleted();
      renderAll();
    }});
    head.appendChild(toggleBtn);
    inspector.appendChild(head);

    const h3 = document.createElement("h3");
    h3.textContent = m.title;
    inspector.appendChild(h3);

    const grid = document.createElement("div");
    grid.className = "ins-grid";

    const col1 = document.createElement("div");
    col1.innerHTML = `<div class="ins-label">学习目标</div>`;
    const ul = document.createElement("ul");
    m.objectives.forEach((o) => {{
      const li = document.createElement("li");
      li.textContent = o;
      ul.appendChild(li);
    }});
    col1.appendChild(ul);
    grid.appendChild(col1);

    const col2 = document.createElement("div");
    const preNames = m.prerequisites.length ? m.prerequisites.map((id) => modById[id].title).join("、") : "无（入口模块）";
    const nextNames = childrenMap[m.id].length ? childrenMap[m.id].map((id) => modById[id].title).join("、") : "无（终点模块）";
    [
      ["先修模块（蓝线）", preNames],
      ["解锁后续（橙线）", nextNames],
      ["预期交付物", m.deliverable],
      ["覆盖成果 ID", m.outcomes.join(", ")],
    ].forEach(([lbl, val]) => {{
      const wrap = document.createElement("div");
      wrap.style.marginBottom = "6px";
      const lb = document.createElement("div");
      lb.className = "ins-label";
      lb.textContent = lbl;
      const vl = document.createElement("div");
      vl.textContent = val;
      wrap.appendChild(lb);
      wrap.appendChild(vl);
      col2.appendChild(wrap);
    }});
    grid.appendChild(col2);
    inspector.appendChild(grid);
  }}

  function renderCards() {{
    modGrid.innerHTML = "";
    const sorted = [...CUR.modules].sort((a, b) => a.week - b.week || a.id.localeCompare(b.id));
    sorted.forEach((m) => {{
      const fm = FMETA[m.form];
      const isDone = completedSet.has(m.id);
      const isOpen = isUnlocked(m);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "mod-card" + (m.id === selectedId ? " selected" : "") + (isDone ? " completed" : "") + (isOpen ? " unlocked" : "") + (filterForm !== "all" && m.form !== filterForm ? " dimmed" : "");
      btn.style.borderLeftColor = isDone ? "#087f5b" : fm.color;
      btn.dataset.id = m.id;
      const top = document.createElement("div");
      top.className = "mod-meta";
      const left = document.createElement("span");
      left.textContent = `第 ${{m.week}} 周 · ${{m.estimated_hours}}h · ${{fm.label}}`;
      top.appendChild(left);
      if (isDone || isOpen) {{
        const sp = document.createElement("span");
        sp.className = "status-pill " + (isDone ? "done" : "open");
        sp.textContent = isDone ? "✓ 已完成" : "当前可学";
        top.appendChild(sp);
      }}
      const tt = document.createElement("div");
      tt.className = "mod-title";
      tt.textContent = m.title;
      const sk = document.createElement("div");
      sk.className = "mod-skill";
      sk.textContent = `Skill: ${{m.recommended_skill}}`;
      btn.appendChild(top);
      btn.appendChild(tt);
      btn.appendChild(sk);
      btn.addEventListener("click", () => {{ selectedId = m.id; renderAll(); }});
      modGrid.appendChild(btn);
    }});
  }}

  function renderAll() {{
    progressSummary.textContent = `自报完成 ${{completedSet.size}} / ${{CUR.modules.length}} 个模块`;
    resetProgressBtn.hidden = completedSet.size === 0;
    renderDag();
    renderInspector();
    renderCards();
  }}

  resetProgressBtn.addEventListener("click", () => {{
    completedSet.clear();
    try {{ localStorage.removeItem(STORAGE_KEY); }} catch (_) {{}}
    renderAll();
  }});

  document.getElementById("form-filters").addEventListener("click", (e) => {{
    const b = e.target.closest("button[data-form]");
    if (!b) return;
    filterForm = b.dataset.form;
    document.querySelectorAll("#form-filters button[data-form]").forEach((x) => x.classList.toggle("active", x === b));
    renderAll();
  }});

  renderAll();
}})();
</script>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("curriculum", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    data = json.loads(args.curriculum.read_text(encoding="utf-8"))
    out_html = build_roadmap_html(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
