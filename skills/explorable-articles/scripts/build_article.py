"""Build a standalone offline Bartosz-style explorable article HTML after running validate_article."""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from validate_article import TRIGGER_RE, validate_article  # noqa: E402


def _render_paragraph(text: str) -> str:
    parts: list[str] = []
    pos = 0
    for m in TRIGGER_RE.finditer(text):
        parts.append(html.escape(text[pos : m.start()]))
        label = html.escape(m.group(1))
        fid = html.escape(m.group(2))
        pid = html.escape(m.group(3))
        parts.append(
            f'<button type="button" class="inline-trigger" data-fig="{fid}" data-preset="{pid}">{label}</button>'
        )
        pos = m.end()
    parts.append(html.escape(text[pos:]))
    return f"<p>{''.join(parts)}</p>"


def build_article_html(data: dict) -> str:
    res = validate_article(data)
    if res["errors"]:
        raise ValueError("Refusing to build invalid article: " + "; ".join(res["errors"]))

    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    esc = lambda x: html.escape(str(x))

    sections_html: list[str] = []
    for sec in data["sections"]:
        paras = "\n".join(_render_paragraph(p) for p in sec["paragraphs"])
        eq_block = ""
        if sec.get("equation"):
            eq = sec["equation"]
            eq_block = f"""<div class="eq-block">
  <div class="eq-label">{esc(eq.get('label', ''))}</div>
  <div class="eq">{eq['mathml']}</div>
</div>"""
        fig = sec["figure"]
        fid = esc(fig["id"])
        presets_btns = "".join(
            f'<button type="button" class="preset-btn" data-fig="{fid}" data-preset="{esc(pr["id"])}">{esc(pr["label"])}</button>'
            for pr in fig["presets"]
        )
        sections_html.append(
            f"""<section id="{esc(sec['id'])}" class="essay-sec">
  <div class="prose-col">
    <h2>{esc(sec['heading'])}</h2>
    {paras}
    {eq_block}
  </div>
  <figure class="interactive-fig" id="figwrap-{fid}" data-fig-id="{fid}" data-stage="{esc(fig['stage_kind'])}">
    <div class="fig-top">
      <strong class="fig-title">{esc(fig.get('title', ''))}</strong>
      <div class="preset-row" role="group" aria-label="快捷状态预设">{presets_btns}</div>
    </div>
    <div class="svg-stage">
      <svg id="svg-{fid}" viewBox="0 0 760 280" role="img" aria-label="{esc(fig.get('title', ''))}"></svg>
    </div>
    <div class="controls-bar" id="ctrls-{fid}"></div>
    <div class="readout-strip" id="readout-{fid}" aria-live="polite"></div>
    <figcaption>
      <span>{esc(fig['caption'])}</span>
      <span class="notice"><strong>观察要点：</strong>{esc(fig['what_to_notice'])}</span>
    </figcaption>
  </figure>
</section>"""
        )

    assumps = "".join(f"<li>{esc(a)}</li>" for a in data["model_assumptions"])
    bounds = "".join(f"<li>{esc(b)}</li>" for b in data["model_boundaries"])

    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:" />
<title>{esc(data['title'])}</title>
<style>
  :root {{
    --bg: #ffffff;
    --surface: #f8fafc;
    --ink: #16181d;
    --muted: #525866;
    --blue: #175cd3;
    --warm: #c2410c;
    --ok: #087f5b;
    --rule: #e2e8f0;
    --paper: #eff5ff;
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; }}
  @media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 17.5px/1.82 "Source Han Serif SC", "Noto Serif CJK SC", "Songti SC", Georgia, serif;
    font-variant-numeric: tabular-nums;
  }}
  .progress-bar {{
    position: fixed;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: transparent;
    z-index: 40;
    pointer-events: none;
  }}
  .progress-fill {{
    height: 100%;
    width: 0%;
    background: var(--blue);
    transition: width 80ms linear;
  }}
  @media (prefers-reduced-motion: reduce) {{ .progress-fill {{ transition: none; }} }}
  main {{
    padding: clamp(32px, 6vw, 68px) clamp(14px, 4vw, 24px) 84px;
  }}
  .prose-col {{
    max-width: 680px;
    margin: 0 auto;
  }}
  header.essay-head {{
    max-width: 680px;
    margin: 0 auto 42px;
    padding-bottom: 24px;
    border-bottom: 1px solid var(--rule);
  }}
  .eyebrow {{
    font: 700 12.5px/1.4 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    letter-spacing: 0.1em;
    color: var(--blue);
  }}
  h1 {{
    font: 700 clamp(28px, 4.4vw, 44px)/1.2 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    margin: 10px 0 12px;
    letter-spacing: -0.015em;
  }}
  .subtitle {{
    margin: 0 0 12px;
    font-size: 18px;
    line-height: 1.68;
    color: var(--muted);
  }}
  .meta-note {{
    font: 13.5px/1.5 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    color: var(--muted);
  }}
  .essay-sec {{
    margin: 48px auto;
  }}
  h2 {{
    font: 700 clamp(21px, 2.8vw, 27px)/1.3 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    margin: 0 0 14px;
    color: var(--ink);
  }}
  .prose-col p {{
    margin: 0 0 16px;
  }}
  .inline-trigger {{
    font: inherit;
    color: var(--blue);
    background: #eff5ff;
    border: none;
    border-bottom: 2px dashed var(--blue);
    border-radius: 3px 3px 0 0;
    padding: 0 4px;
    margin: 0 2px;
    cursor: pointer;
    line-height: 1.4;
  }}
  .inline-trigger:hover {{
    background: #dbeafe;
  }}
  .inline-trigger:focus-visible, .preset-btn:focus-visible, input:focus-visible {{
    outline: 3px solid var(--warm);
    outline-offset: 2px;
  }}
  .eq-block {{
    margin: 18px 0 22px;
    padding: 12px 16px;
    background: var(--surface);
    border-left: 3px solid var(--blue);
    border-radius: 0 6px 6px 0;
  }}
  .eq-label {{
    font: 600 12.5px/1.4 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    color: var(--muted);
    margin-bottom: 6px;
  }}
  .eq {{
    overflow-x: auto;
    text-align: center;
  }}
  .eq math {{
    width: fit-content;
    margin: 0 auto;
    font-size: 1.12em;
    font-family: "STIX Two Math", "Latin Modern Math", "Cambria Math", "DejaVu Math TeX Gyre", serif;
  }}
  figure.interactive-fig {{
    max-width: 860px;
    margin: 24px auto 34px;
    padding: clamp(12px, 2.2vw, 20px);
    border-top: 1.5px solid var(--ink);
    border-bottom: 1px solid var(--rule);
    background: var(--bg);
    font-family: system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
  }}
  .fig-top {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px 14px;
    margin-bottom: 10px;
  }}
  .fig-title {{ font-size: 15px; color: var(--ink); }}
  .preset-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .preset-btn {{
    font: 12.5px/1.3 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    padding: 5px 10px;
    min-height: 32px;
    border-radius: 99px;
    border: 1px solid #cbd5e1;
    background: #fff;
    color: var(--ink);
    cursor: pointer;
  }}
  .preset-btn:hover {{ border-color: var(--blue); background: var(--paper); }}
  .preset-btn.active {{ background: var(--blue); border-color: var(--blue); color: #fff; font-weight: 600; }}
  .svg-stage {{
    background: #fafcff;
    border: 1px solid var(--rule);
    border-radius: 6px;
    overflow: hidden;
    touch-action: none;
  }}
  .svg-stage svg {{
    display: block;
    width: 100%;
    height: auto;
    user-select: none;
  }}
  .drag-handle {{ cursor: ew-resize; }}
  .drag-handle-y {{ cursor: ns-resize; }}
  .controls-bar {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
    gap: 10px 18px;
    margin-top: 12px;
  }}
  .ctrl label {{
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    font-weight: 600;
    color: var(--ink);
    margin-bottom: 3px;
  }}
  .ctrl input[type="range"] {{ width: 100%; accent-color: var(--blue); min-height: 24px; }}
  .readout-strip {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px 18px;
    margin-top: 10px;
    padding: 8px 12px;
    background: var(--surface);
    border-radius: 6px;
    font-size: 13px;
    color: var(--ink);
  }}
  .readout-strip b {{ color: var(--blue); }}
  figcaption {{
    margin-top: 10px;
    font-size: 13.5px;
    line-height: 1.6;
    color: var(--muted);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}
  figcaption .notice {{ color: var(--ink); }}
  .bounds-sec {{
    max-width: 680px;
    margin: 56px auto 0;
    padding-top: 22px;
    border-top: 1.5px solid var(--ink);
    font-family: system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    font-size: 14.5px;
    line-height: 1.7;
  }}
  .bounds-sec h2 {{ font-size: 18px; margin-bottom: 10px; }}
  .bounds-sec ul {{ margin: 6px 0 16px; padding-left: 20px; color: var(--muted); }}
  .bounds-sec .bound-box {{
    background: #fff7ed;
    border-left: 3px solid var(--warm);
    padding: 10px 14px;
    border-radius: 0 6px 6px 0;
  }}
  .bounds-sec .bound-box ul {{ color: #9a3412; margin-bottom: 0; }}
  footer {{
    max-width: 680px;
    margin: 34px auto 0;
    font: 12.5px/1.6 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    color: var(--muted);
  }}
  code {{
    font-family: ui-monospace, "JetBrains Mono", Menlo, monospace;
    font-size: 0.9em;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 4px;
  }}
  table code {{ white-space: nowrap; overflow-wrap: normal; }}
  @media (max-width: 480px) {{
    body {{ font-size: 16px; line-height: 1.74; }}
    .eq math {{ font-size: 0.94em; }}
  }}
</style>
<div class="progress-bar" aria-hidden="true"><div class="progress-fill" id="progress-fill"></div></div>
<main>
  <header class="essay-head">
    <div class="eyebrow">AI for Education · 交互式科学长文（Explorable Article）</div>
    <h1>{esc(data['title'])}</h1>
    <p class="subtitle">{esc(data['subtitle'])}</p>
    <div class="meta-note">预计阅读 {esc(data['reading_minutes'])} 分钟 · 4 幅可直接拖拽与内联联动的几何光学示意图</div>
  </header>

  {''.join(sections_html)}

  <section class="bounds-sec" id="boundaries">
    <h2>模型假设与诚实边界</h2>
    <p>本文所有光路和读数均由浏览器内联的解析几何光学公式实时计算：</p>
    <ul>{assumps}</ul>
    <div class="bound-box">
      <strong>明确忽略的物理效应（不要过度外推）：</strong>
      <ul>{bounds}</ul>
    </div>
  </section>

  <footer>
    本长文为严格离线自包含 HTML（零外部字体、脚本或网络请求）。所有预设数值在构建阶段均经过 <code>validate_article.py</code> 解析公式对拍。
  </footer>
</main>
<script>
(() => {{
  const DATA = {payload};
  const NS = "http://www.w3.org/2000/svg";
  const W = 760, H = 280, AXIS_Y = 140, BARRIER_X = 430;
  const PX_PER_MM_X = 1.55;
  const PX_PER_MM_Y = 2.6;

  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  // Reading progress bar
  const pFill = document.getElementById("progress-fill");
  function updateProgress() {{
    const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    pFill.style.width = `${{Math.min(100, Math.max(0, (window.scrollY / max) * 100)).toFixed(1)}}%`;
  }}
  window.addEventListener("scroll", updateProgress, {{ passive: true }});
  updateProgress();

  // State store per figure
  const figMeta = {{}};
  const figState = {{}};
  const figRender = {{}};

  function drawCommonAxis(svg) {{
    svg.appendChild(el("line", {{ x1: 20, x2: W - 20, y1: AXIS_Y, y2: AXIS_Y, stroke: "#cbd5e1", "stroke-dasharray": "5,5", "stroke-width": 1 }}));
    svg.appendChild(el("text", {{ x: W - 24, y: AXIS_Y - 8, "font-size": 10.5, fill: "#64748b", "text-anchor": "end" }}, "光轴"));
  }}

  function drawSensor(svg, sx, label, blurRanges = []) {{
    svg.appendChild(el("rect", {{ x: sx - 3, y: AXIS_Y - 96, width: 6, height: 192, rx: 2, fill: "#1e293b" }}));
    blurRanges.forEach(([y1, y2, col]) => {{
      const ya = Math.max(AXIS_Y - 95, Math.min(y1, y2));
      const yb = Math.min(AXIS_Y + 95, Math.max(y1, y2));
      svg.appendChild(el("line", {{ x1: sx - 6, x2: sx - 6, y1: ya, y2: Math.max(ya + 2, yb), stroke: col, "stroke-width": 5, "stroke-linecap": "round", opacity: 0.78 }}));
    }});
    svg.appendChild(el("text", {{ x: sx, y: AXIS_Y + 114, "font-size": 11.5, fill: "#1e293b", "font-weight": 600, "text-anchor": "middle" }}, label));
    const handle = el("circle", {{ cx: sx, cy: AXIS_Y - 102, r: 7, fill: "#eff5ff", stroke: "#175cd3", "stroke-width": 2, class: "drag-handle" }});
    handle.setAttribute("data-handle", "sensor");
    svg.appendChild(handle);
    return handle;
  }}

  function attachDrag(svg, onMove) {{
    let active = null;
    svg.addEventListener("pointerdown", (e) => {{
      const h = e.target.closest("[data-handle]");
      if (!h) return;
      active = h.dataset.handle;
      svg.setPointerCapture(e.pointerId);
      e.preventDefault();
    }});
    svg.addEventListener("pointermove", (e) => {{
      if (!active) return;
      const r = svg.getBoundingClientRect();
      const vx = ((e.clientX - r.left) / r.width) * W;
      const vy = ((e.clientY - r.top) / r.height) * H;
      onMove(active, vx, vy);
    }});
    const end = () => {{ active = null; }};
    svg.addEventListener("pointerup", end);
    svg.addEventListener("pointercancel", end);
  }}

  function setReadout(fid, pairs) {{
    const box = document.getElementById("readout-" + fid);
    box.innerHTML = "";
    pairs.forEach(([k, v]) => {{
      const span = document.createElement("span");
      span.textContent = k + "：";
      const b = document.createElement("b");
      b.textContent = v;
      span.appendChild(b);
      box.appendChild(span);
    }});
  }}

  function makeSlider(container, label, min, max, step, val, fmt, onInput) {{
    const wrap = document.createElement("div");
    wrap.className = "ctrl";
    const lab = document.createElement("label");
    const spL = document.createElement("span");
    spL.textContent = label;
    const spR = document.createElement("span");
    spR.textContent = fmt(val);
    lab.appendChild(spL);
    lab.appendChild(spR);
    const inp = document.createElement("input");
    inp.type = "range";
    inp.min = String(min);
    inp.max = String(max);
    inp.step = String(step);
    inp.value = String(val);
    inp.addEventListener("input", () => {{
      const nv = parseFloat(inp.value);
      spR.textContent = fmt(nv);
      onInput(nv);
    }});
    wrap.appendChild(lab);
    wrap.appendChild(inp);
    container.appendChild(wrap);
    return {{
      sync(nv) {{
        inp.value = String(nv);
        spR.textContent = fmt(nv);
      }},
    }};
  }}

  function markActivePreset(fid, pid) {{
    document.querySelectorAll(`.preset-btn[data-fig="${{fid}}"]`).forEach((b) => {{
      b.classList.toggle("active", b.dataset.preset === pid);
    }});
  }}

  DATA.sections.forEach((sec) => {{
    const fig = sec.figure;
    const fid = fig.id;
    figMeta[fid] = fig;
    figState[fid] = {{ ...fig.presets[0].params }};
    const svg = document.getElementById("svg-" + fid);
    const ctrls = document.getElementById("ctrls-" + fid);
    markActivePreset(fid, fig.presets[0].id);

    if (fig.stage_kind === "bare-sensor") {{
      const sSi = makeSlider(ctrls, "传感器距离 s_i", 30, 120, 1, figState[fid].si_mm, (v) => `${{v.toFixed(0)}} mm`, (v) => {{
        figState[fid].si_mm = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      const toggleRow = document.createElement("div");
      toggleRow.className = "ctrl";
      toggleRow.style.display = "flex";
      toggleRow.style.gap = "8px";
      toggleRow.style.alignItems = "flex-end";
      const bTop = document.createElement("button");
      bTop.type = "button"; bTop.className = "preset-btn";
      const bBot = document.createElement("button");
      bBot.type = "button"; bBot.className = "preset-btn";
      bTop.addEventListener("click", () => {{ figState[fid].top_on = figState[fid].top_on ? 0 : 1; markActivePreset(fid, ""); figRender[fid](); }});
      bBot.addEventListener("click", () => {{ figState[fid].bottom_on = figState[fid].bottom_on ? 0 : 1; markActivePreset(fid, ""); figRender[fid](); }});
      toggleRow.appendChild(bTop); toggleRow.appendChild(bBot);
      ctrls.appendChild(toggleRow);

      figRender[fid] = () => {{
        const st = figState[fid];
        sSi.sync(st.si_mm);
        bTop.classList.toggle("active", !!st.top_on);
        bTop.textContent = st.top_on ? "顶部物点：开" : "顶部物点：关";
        bBot.classList.toggle("active", !!st.bottom_on);
        bBot.textContent = st.bottom_on ? "底部物点：开" : "底部物点：关";
        svg.innerHTML = "";
        drawCommonAxis(svg);
        const ox = BARRIER_X - st.so_mm * PX_PER_MM_X;
        const sx = BARRIER_X + st.si_mm * PX_PER_MM_X;
        const yTop = AXIS_Y - 16 * PX_PER_MM_Y;
        const yBot = AXIS_Y + 16 * PX_PER_MM_Y;
        const targets = [-78, -39, 0, 39, 78];
        if (st.top_on) {{
          targets.forEach((dy) => svg.appendChild(el("line", {{ x1: ox, y1: yTop, x2: sx - 3, y2: AXIS_Y + dy, stroke: "#175cd3", "stroke-width": 1.3, opacity: 0.45 }})));
          svg.appendChild(el("circle", {{ cx: ox, cy: yTop, r: 6, fill: "#175cd3" }}));
        }}
        if (st.bottom_on) {{
          targets.forEach((dy) => svg.appendChild(el("line", {{ x1: ox, y1: yBot, x2: sx - 3, y2: AXIS_Y + dy, stroke: "#c2410c", "stroke-width": 1.3, opacity: 0.45 }})));
          svg.appendChild(el("circle", {{ cx: ox, cy: yBot, r: 6, fill: "#c2410c" }}));
        }}
        svg.appendChild(el("text", {{ x: ox, y: AXIS_Y + 112, "font-size": 11.5, fill: "#334155", "text-anchor": "middle" }}, "物体 (无挡板)"));
        const bands = [];
        if (st.top_on) bands.push([AXIS_Y - 82, AXIS_Y + 82, "#175cd3"]);
        if (st.bottom_on) bands.push([AXIS_Y - 80, AXIS_Y + 80, "#c2410c"]);
        drawSensor(svg, sx, `传感器 (s_i=${{st.si_mm.toFixed(0)}}mm)`, bands);
        setReadout(fid, [
          ["空间分辨", st.top_on && st.bottom_on ? "完全混叠（0%）" : "单点铺满全屏"],
          ["相对进光量", "100%（无遮挡）"],
          ["提示", "点击蓝色/橙色开关或拖动传感器圆柄"],
        ]);
      }};
      attachDrag(svg, (h, vx) => {{
        if (h === "sensor") {{
          figState[fid].si_mm = Math.round(Math.max(30, Math.min(120, (vx - BARRIER_X) / PX_PER_MM_X)));
          markActivePreset(fid, ""); figRender[fid]();
        }}
      }});
    }} else if (fig.stage_kind === "pinhole") {{
      const sD = makeSlider(ctrls, "针孔直径 d", 2, 24, 0.5, figState[fid].d_mm, (v) => `${{v.toFixed(1)}} mm`, (v) => {{
        figState[fid].d_mm = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      const sSi = makeSlider(ctrls, "像距 s_i", 30, 120, 1, figState[fid].si_mm, (v) => `${{v.toFixed(0)}} mm`, (v) => {{
        figState[fid].si_mm = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      figRender[fid] = () => {{
        const st = figState[fid];
        sD.sync(st.d_mm); sSi.sync(st.si_mm);
        svg.innerHTML = "";
        drawCommonAxis(svg);
        const ox = BARRIER_X - st.so_mm * PX_PER_MM_X;
        const sx = BARRIER_X + st.si_mm * PX_PER_MM_X;
        const yTop = AXIS_Y - 16 * PX_PER_MM_Y;
        const yBot = AXIS_Y + 16 * PX_PER_MM_Y;
        const halfHolePx = (st.d_mm / 2) * PX_PER_MM_Y;

        // Rays from top & bottom points through aperture edges
        function rayEndY(y0, yHole) {{
          return y0 + ((yHole - y0) * (sx - ox)) / (BARRIER_X - ox);
        }}
        const ty1 = rayEndY(yTop, AXIS_Y - halfHolePx);
        const ty2 = rayEndY(yTop, AXIS_Y + halfHolePx);
        const by1 = rayEndY(yBot, AXIS_Y - halfHolePx);
        const by2 = rayEndY(yBot, AXIS_Y + halfHolePx);

        svg.appendChild(el("polygon", {{ points: `${{ox}},${{yTop}} ${{BARRIER_X}},${{AXIS_Y - halfHolePx}} ${{sx - 3}},${{ty1}} ${{sx - 3}},${{ty2}} ${{BARRIER_X}},${{AXIS_Y + halfHolePx}}`, fill: "#175cd3", opacity: 0.22 }}));
        svg.appendChild(el("polygon", {{ points: `${{ox}},${{yBot}} ${{BARRIER_X}},${{AXIS_Y - halfHolePx}} ${{sx - 3}},${{by1}} ${{sx - 3}},${{by2}} ${{BARRIER_X}},${{AXIS_Y + halfHolePx}}`, fill: "#c2410c", opacity: 0.2 }}));

        // Baffle plates
        svg.appendChild(el("rect", {{ x: BARRIER_X - 4, y: 26, width: 8, height: Math.max(4, AXIS_Y - halfHolePx - 26), fill: "#334155" }}));
        svg.appendChild(el("rect", {{ x: BARRIER_X - 4, y: AXIS_Y + halfHolePx, width: 8, height: Math.max(4, H - 26 - (AXIS_Y + halfHolePx)), fill: "#334155" }}));
        const dh = el("circle", {{ cx: BARRIER_X, cy: AXIS_Y - halfHolePx, r: 6.5, fill: "#fff7ed", stroke: "#c2410c", "stroke-width": 2, class: "drag-handle-y" }});
        dh.setAttribute("data-handle", "hole");
        svg.appendChild(dh);
        svg.appendChild(el("text", {{ x: BARRIER_X, y: 18, "font-size": 11, fill: "#334155", "text-anchor": "middle" }}, `挡板 d=${{st.d_mm.toFixed(1)}}mm`));

        svg.appendChild(el("circle", {{ cx: ox, cy: yTop, r: 5.5, fill: "#175cd3" }}));
        svg.appendChild(el("circle", {{ cx: ox, cy: yBot, r: 5.5, fill: "#c2410c" }}));
        svg.appendChild(el("text", {{ x: ox, y: AXIS_Y + 112, "font-size": 11, fill: "#334155", "text-anchor": "middle" }}, `物距 s_o=${{st.so_mm}}mm`));

        drawSensor(svg, sx, `传感器 (s_i=${{st.si_mm.toFixed(0)}}mm)`, [[ty1, ty2, "#175cd3"], [by1, by2, "#c2410c"]]);
        const blur = st.d_mm * (st.so_mm + st.si_mm) / st.so_mm;
        const flux = Math.pow(st.d_mm / 24.0, 2) * 100;
        setReadout(fid, [
          ["孔径 d", `${{st.d_mm.toFixed(1)}} mm`],
          ["单点模糊斑 b", `${{blur.toFixed(2)}} mm`],
          ["相对集光通量", `${{flux.toFixed(1)}}%`],
          ["交互", "可上下拖橙色孔缘圆点"],
        ]);
      }};
      attachDrag(svg, (h, vx, vy) => {{
        if (h === "hole") {{
          figState[fid].d_mm = Math.round(Math.max(2, Math.min(24, (Math.abs(AXIS_Y - vy) / PX_PER_MM_Y) * 2)) * 2) / 2;
          markActivePreset(fid, ""); figRender[fid]();
        }} else if (h === "sensor") {{
          figState[fid].si_mm = Math.round(Math.max(30, Math.min(120, (vx - BARRIER_X) / PX_PER_MM_X)));
          markActivePreset(fid, ""); figRender[fid]();
        }}
      }});
    }} else if (fig.stage_kind === "thin-lens") {{
      const sSo = makeSlider(ctrls, "物距 s_o", 75, 250, 1, figState[fid].so_mm, (v) => `${{v.toFixed(0)}} mm`, (v) => {{
        figState[fid].so_mm = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      const sSen = makeSlider(ctrls, "传感器位置 s_sensor", 55, 160, 0.5, figState[fid].sensor_mm, (v) => `${{v.toFixed(1)}} mm`, (v) => {{
        figState[fid].sensor_mm = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      figRender[fid] = () => {{
        const st = figState[fid];
        sSo.sync(st.so_mm); sSen.sync(st.sensor_mm);
        const f = st.f_mm, D = f / st.f_number;
        const si = (f * st.so_mm) / (st.so_mm - f);
        const mag = -si / st.so_mm;
        const coc = D * Math.abs(st.sensor_mm - si) / si;

        svg.innerHTML = "";
        drawCommonAxis(svg);
        const lx = BARRIER_X;
        const ox = lx - st.so_mm * PX_PER_MM_X;
        const ix = Math.min(W - 22, lx + si * PX_PER_MM_X);
        const sx = Math.min(W - 22, lx + st.sensor_mm * PX_PER_MM_X);
        const objH = 18 * PX_PER_MM_Y;
        const oy = AXIS_Y - objH;
        const iy = AXIS_Y - objH * mag;
        const halfLens = (D / 2) * 2.1;

        // Focal points
        [lx - f * PX_PER_MM_X, lx + f * PX_PER_MM_X].forEach((fx, idx) => {{
          svg.appendChild(el("circle", {{ cx: fx, cy: AXIS_Y, r: 3.5, fill: "#087f5b" }}));
          svg.appendChild(el("text", {{ x: fx, y: AXIS_Y + 18, "font-size": 10.5, fill: "#087f5b", "text-anchor": "middle" }}, idx === 0 ? "F" : "F'"));
        }});

        // Rays from object tip through lens top/center/bottom to image point
        function yAtSensor(yLens) {{
          return yLens + ((iy - yLens) * (sx - lx)) / Math.max(1, ix - lx);
        }}
        const syTop = yAtSensor(AXIS_Y - halfLens);
        const syBot = yAtSensor(AXIS_Y + halfLens);
        svg.appendChild(el("polygon", {{ points: `${{ox}},${{oy}} ${{lx}},${{AXIS_Y - halfLens}} ${{sx}},${{syTop}} ${{sx}},${{syBot}} ${{lx}},${{AXIS_Y + halfLens}}`, fill: "#175cd3", opacity: 0.16 }}));
        [AXIS_Y - halfLens, AXIS_Y, AXIS_Y + halfLens].forEach((yl) => {{
          svg.appendChild(el("line", {{ x1: ox, y1: oy, x2: lx, y2: yl, stroke: "#175cd3", "stroke-width": 1.35 }}));
          svg.appendChild(el("line", {{ x1: lx, y1: yl, x2: Math.max(ix, sx), y2: yl + ((iy - yl) * (Math.max(ix, sx) - lx)) / Math.max(1, ix - lx), stroke: coc < 0.25 ? "#087f5b" : "#c2410c", "stroke-width": 1.35 }}));
        }});

        // Thin lens glass shape
        svg.appendChild(el("path", {{ d: `M${{lx}},${{AXIS_Y - halfLens - 8}} Q${{lx + 16}},${{AXIS_Y}} ${{lx}},${{AXIS_Y + halfLens + 8}} Q${{lx - 16}},${{AXIS_Y}} ${{lx}},${{AXIS_Y - halfLens - 8}}Z`, fill: "#e0f2fe", stroke: "#0284c7", "stroke-width": 2 }}));
        svg.appendChild(el("text", {{ x: lx, y: AXIS_Y - halfLens - 16, "font-size": 11, fill: "#0369a1", "text-anchor": "middle" }}, `薄透镜 f=${{f}}mm`));

        // Theoretical image plane dashed line
        svg.appendChild(el("line", {{ x1: ix, x2: ix, y1: 30, y2: H - 30, stroke: "#087f5b", "stroke-dasharray": "4,4", "stroke-width": 1.6 }}));
        svg.appendChild(el("text", {{ x: ix, y: 22, "font-size": 10.5, fill: "#087f5b", "text-anchor": "middle" }}, `像面 s_i=${{si.toFixed(1)}}`));

        // Object arrow + draggable handle
        svg.appendChild(el("line", {{ x1: ox, x2: ox, y1: AXIS_Y, y2: oy, stroke: "#175cd3", "stroke-width": 3 }}));
        const oh = el("circle", {{ cx: ox, cy: oy, r: 7, fill: "#175cd3", stroke: "#fff", "stroke-width": 2, class: "drag-handle" }});
        oh.setAttribute("data-handle", "obj");
        svg.appendChild(oh);
        svg.appendChild(el("text", {{ x: ox, y: AXIS_Y + 112, "font-size": 11, fill: "#175cd3", "text-anchor": "middle" }}, `s_o=${{st.so_mm.toFixed(0)}}mm`));

        drawSensor(svg, sx, `传感器 (${{st.sensor_mm.toFixed(1)}}mm)`, [[syTop, syBot, coc < 0.25 ? "#087f5b" : "#c2410c"]]);
        setReadout(fid, [
          ["理论像距 s_i", `${{si.toFixed(2)}} mm`],
          ["放大率 m", `${{mag.toFixed(2)}}`],
          ["弥散圆 c", `${{coc.toFixed(2)}} mm`],
          ["合焦状态", coc < 0.25 ? "清晰合焦" : "失焦弥散"],
        ]);
      }};
      attachDrag(svg, (h, vx) => {{
        if (h === "obj") {{
          figState[fid].so_mm = Math.round(Math.max(75, Math.min(250, (BARRIER_X - vx) / PX_PER_MM_X)));
          markActivePreset(fid, ""); figRender[fid]();
        }} else if (h === "sensor") {{
          figState[fid].sensor_mm = Math.round(Math.max(55, Math.min(160, (vx - BARRIER_X) / PX_PER_MM_X)) * 2) / 2;
          markActivePreset(fid, ""); figRender[fid]();
        }}
      }});
    }} else if (fig.stage_kind === "aperture-dof") {{
      const sN = makeSlider(ctrls, "光圈值 N (f/N)", 1.4, 16, 0.2, figState[fid].f_number, (v) => `f/${{v.toFixed(1)}}`, (v) => {{
        figState[fid].f_number = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      const sObj = makeSlider(ctrls, "背景物点距离 s_o", 75, 260, 1, figState[fid].test_so_mm, (v) => `${{v.toFixed(0)}} mm`, (v) => {{
        figState[fid].test_so_mm = v; markActivePreset(fid, ""); figRender[fid]();
      }});
      figRender[fid] = () => {{
        const st = figState[fid];
        sN.sync(st.f_number); sObj.sync(st.test_so_mm);
        const f = st.f_mm;
        const senMm = (f * st.focus_so_mm) / (st.focus_so_mm - f);
        const si = (f * st.test_so_mm) / (st.test_so_mm - f);
        const D = f / st.f_number;
        const coc = D * Math.abs(senMm - si) / si;
        const flux = Math.pow(1.4 / st.f_number, 2) * 100;

        svg.innerHTML = "";
        drawCommonAxis(svg);
        const lx = BARRIER_X;
        const maxLensPx = 76;
        const openHalfPx = Math.max(5, Math.min(maxLensPx, (D / (f / 1.4)) * maxLensPx));
        const ox = lx - st.test_so_mm * PX_PER_MM_X;
        const fxObj = lx - st.focus_so_mm * PX_PER_MM_X;
        const ix = Math.min(W - 22, lx + si * PX_PER_MM_X);
        const sx = Math.min(W - 22, lx + senMm * PX_PER_MM_X);
        const yLensTop = AXIS_Y - openHalfPx, yLensBot = AXIS_Y + openHalfPx;
        const syTop = yLensTop + ((AXIS_Y - yLensTop) * (sx - lx)) / Math.max(1, ix - lx);
        const syBot = yLensBot + ((AXIS_Y - yLensBot) * (sx - lx)) / Math.max(1, ix - lx);

        // Background cone
        svg.appendChild(el("polygon", {{ points: `${{ox}},${{AXIS_Y}} ${{lx}},${{yLensTop}} ${{sx}},${{syTop}} ${{sx}},${{syBot}} ${{lx}},${{yLensBot}}`, fill: "#c2410c", opacity: 0.2 }}));
        svg.appendChild(el("line", {{ x1: ox, y1: AXIS_Y, x2: lx, y2: yLensTop, stroke: "#c2410c", "stroke-width": 1.3 }}));
        svg.appendChild(el("line", {{ x1: ox, y1: AXIS_Y, x2: lx, y2: yLensBot, stroke: "#c2410c", "stroke-width": 1.3 }}));
        svg.appendChild(el("line", {{ x1: lx, y1: yLensTop, x2: sx, y2: syTop, stroke: "#c2410c", "stroke-width": 1.3 }}));
        svg.appendChild(el("line", {{ x1: lx, y1: yLensBot, x2: sx, y2: syBot, stroke: "#c2410c", "stroke-width": 1.3 }}));

        // Lens + iris blades
        svg.appendChild(el("path", {{ d: `M${{lx}},${{AXIS_Y - maxLensPx}} Q${{lx + 15}},${{AXIS_Y}} ${{lx}},${{AXIS_Y + maxLensPx}} Q${{lx - 15}},${{AXIS_Y}} ${{lx}},${{AXIS_Y - maxLensPx}}Z`, fill: "#e0f2fe", stroke: "#0284c7", "stroke-width": 1.8 }}));
        svg.appendChild(el("rect", {{ x: lx - 10, y: AXIS_Y - maxLensPx - 6, width: 20, height: Math.max(0, maxLensPx - openHalfPx + 6), fill: "#1e293b", rx: 2 }}));
        svg.appendChild(el("rect", {{ x: lx - 10, y: AXIS_Y + openHalfPx, width: 20, height: Math.max(0, maxLensPx - openHalfPx + 6), fill: "#1e293b", rx: 2 }}));
        svg.appendChild(el("text", {{ x: lx, y: 24, "font-size": 11, fill: "#1e293b", "text-anchor": "middle" }}, `光圈 f/${{st.f_number.toFixed(1)}} (D=${{D.toFixed(1)}}mm)`));

        // Focus reference point
        svg.appendChild(el("circle", {{ cx: fxObj, cy: AXIS_Y, r: 4.5, fill: "#087f5b" }}));
        svg.appendChild(el("text", {{ x: fxObj, y: AXIS_Y + 20, "font-size": 10.5, fill: "#087f5b", "text-anchor": "middle" }}, "对焦点(120mm)"));

        // Theoretical image plane of test object
        svg.appendChild(el("line", {{ x1: ix, x2: ix, y1: 42, y2: H - 36, stroke: "#c2410c", "stroke-dasharray": "4,4", "stroke-width": 1.4 }}));
        svg.appendChild(el("text", {{ x: ix, y: 36, "font-size": 10, fill: "#c2410c", "text-anchor": "middle" }}, `s_i=${{si.toFixed(1)}}`));

        // Draggable test object
        const oh = el("circle", {{ cx: ox, cy: AXIS_Y, r: 7, fill: "#c2410c", stroke: "#fff", "stroke-width": 2, class: "drag-handle" }});
        oh.setAttribute("data-handle", "testobj");
        svg.appendChild(oh);
        svg.appendChild(el("text", {{ x: ox, y: AXIS_Y - 14, "font-size": 11, fill: "#c2410c", "text-anchor": "middle" }}, `背景点 ${{st.test_so_mm}}mm`));

        // Fixed sensor (no drag needed here)
        svg.appendChild(el("rect", {{ x: sx - 3, y: AXIS_Y - 90, width: 6, height: 180, rx: 2, fill: "#1e293b" }}));
        svg.appendChild(el("line", {{ x1: sx - 6, x2: sx - 6, y1: Math.min(syTop, syBot), y2: Math.max(Math.min(syTop, syBot) + 2, Math.max(syTop, syBot)), stroke: "#c2410c", "stroke-width": 5, "stroke-linecap": "round" }}));
        svg.appendChild(el("text", {{ x: sx, y: AXIS_Y + 110, "font-size": 11, fill: "#1e293b", "font-weight": 600, "text-anchor": "middle" }}, `锁定传感器 (${{senMm.toFixed(1)}}mm)`));

        setReadout(fid, [
          ["光圈 f/N", `f/${{st.f_number.toFixed(1)}}`],
          ["通光直径 D", `${{D.toFixed(2)}} mm`],
          ["背景弥散圆 c", `${{coc.toFixed(2)}} mm`],
          ["相对进光量", `${{flux.toFixed(1)}}%`],
        ]);
      }};
      attachDrag(svg, (h, vx) => {{
        if (h === "testobj") {{
          figState[fid].test_so_mm = Math.round(Math.max(75, Math.min(260, (BARRIER_X - vx) / PX_PER_MM_X)));
          markActivePreset(fid, ""); figRender[fid]();
        }}
      }});
    }}

    figRender[fid]();
  }});

  function applyPreset(fid, pid, scroll) {{
    const fig = figMeta[fid];
    if (!fig) return;
    const pr = fig.presets.find((x) => x.id === pid);
    if (!pr) return;
    figState[fid] = {{ ...pr.params }};
    markActivePreset(fid, pid);
    figRender[fid]();
    if (scroll) {{
      const wrap = document.getElementById("figwrap-" + fid);
      if (wrap) wrap.scrollIntoView({{ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" }});
    }}
  }}

  document.addEventListener("click", (e) => {{
    const trig = e.target.closest(".inline-trigger");
    if (trig) {{
      applyPreset(trig.dataset.fig, trig.dataset.preset, true);
      return;
    }}
    const pb = e.target.closest(".preset-btn[data-fig][data-preset]");
    if (pb) {{
      applyPreset(pb.dataset.fig, pb.dataset.preset, false);
    }}
  }});
}})();
</script>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("article", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    data = json.loads(args.article.read_text(encoding="utf-8"))
    out_html = build_article_html(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
