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


def build_article_html(data_or_path: dict | Path, base: Path | None = None) -> str:
    if isinstance(data_or_path, Path):
        base = data_or_path.parent if base is None else base
        data = json.loads(data_or_path.read_text(encoding="utf-8"))
    else:
        data = data_or_path
    res = validate_article(data, base=base, run_oracle=True)
    if res["errors"]:
        raise ValueError("Refusing to build invalid article: " + "; ".join(res["errors"]))

    runtime_js = ""
    if data.get("figure_runtime") and base is not None:
        rpath = (base.resolve() / Path(str(data["figure_runtime"]))).resolve()
        runtime_js = rpath.read_text(encoding="utf-8").replace("</script", "<\\/script")

    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    esc = lambda x: html.escape(str(x))
    meta_summary = str(data.get("meta_summary", f"{len(data['sections'])} 幅可交互内联联动图解"))
    boundaries_intro = str(data.get("boundaries_intro", "本文图形与读数均由内联解析模型实时计算："))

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
    <div class="meta-note">预计阅读 {esc(data['reading_minutes'])} 分钟 · {esc(meta_summary)}</div>
  </header>

  {''.join(sections_html)}

  <section class="bounds-sec" id="boundaries">
    <h2>模型假设与诚实边界</h2>
    <p>{esc(boundaries_intro)}</p>
    <ul>{assumps}</ul>
    <div class="bound-box">
      <strong>明确忽略的物理效应（不要过度外推）：</strong>
      <ul>{bounds}</ul>
    </div>
  </section>

  <footer>
    本长文为严格离线自包含 HTML（零外部字体、脚本或网络请求）。所有预设数值与结构均在构建阶段经 <code>validate_article.py</code> 校验。
  </footer>
</main>
<script>
window.EXPLORABLE_STAGES = window.EXPLORABLE_STAGES || {{}};
window.EXPLORABLE_KIT = (() => {{
  const NS = "http://www.w3.org/2000/svg";
  const W = 760, H = 280;
  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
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
      onMove(active, ((e.clientX - r.left) / r.width) * W, ((e.clientY - r.top) / r.height) * H);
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
    const spL = document.createElement("span"); spL.textContent = label;
    const spR = document.createElement("span"); spR.textContent = fmt(val);
    lab.appendChild(spL); lab.appendChild(spR);
    const inp = document.createElement("input");
    inp.type = "range"; inp.min = String(min); inp.max = String(max); inp.step = String(step); inp.value = String(val);
    inp.addEventListener("input", () => {{
      const nv = parseFloat(inp.value);
      spR.textContent = fmt(nv);
      onInput(nv);
    }});
    wrap.appendChild(lab); wrap.appendChild(inp); container.appendChild(wrap);
    return {{ sync(nv) {{ inp.value = String(nv); spR.textContent = fmt(nv); }} }};
  }}
  function markActivePreset(fid, pid) {{
    document.querySelectorAll(`.preset-btn[data-fig="${{fid}}"]`).forEach((b) => {{
      b.classList.toggle("active", b.dataset.preset === pid);
    }});
  }}
  // Built-in declarative curve-series stage (zero plugin JS required)
  window.EXPLORABLE_STAGES["curve-series"] = function (ctx) {{
    const {{ fid, svg, kit }} = ctx;
    return function render() {{
      const st = ctx.getState();
      const series = Array.isArray(st.series) ? st.series : [];
      svg.innerHTML = "";
      const m = {{ l: 48, r: 20, t: 18, b: 36 }}, w = W - m.l - m.r, h = H - m.t - m.b;
      svg.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));
      const all = series.flatMap((s) => s.points || []);
      if (all.length) {{
        const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
        const x0 = Math.min(...xs), x1 = Math.max(...xs) || x0 + 1;
        const y0 = Math.min(...ys), y1 = Math.max(...ys) || y0 + 1;
        const sx = (x) => m.l + ((x - x0) / (x1 - x0 || 1)) * w;
        const sy = (y) => m.t + ((y1 - y) / (y1 - y0 || 1)) * h;
        series.forEach((s) => {{
          svg.appendChild(el("polyline", {{ points: (s.points || []).map(([x, y]) => `${{sx(x).toFixed(1)}},${{sy(y).toFixed(1)}}`).join(" "), fill: "none", stroke: s.color || "#175cd3", "stroke-width": 2.2 }}));
        }});
      }}
      kit.setReadout(fid, Array.isArray(st.readouts) ? st.readouts : []);
    }};
  }};
  return {{ W, H, el, attachDrag, setReadout, makeSlider, markActivePreset }};
}})();
</script>
{f'<script>{runtime_js}</script>' if runtime_js else ''}
<script>
(() => {{
  const DATA = {payload};
  const kit = window.EXPLORABLE_KIT;
  const pFill = document.getElementById("progress-fill");
  function updateProgress() {{
    const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    pFill.style.width = `${{Math.min(100, Math.max(0, (window.scrollY / max) * 100)).toFixed(1)}}%`;
  }}
  window.addEventListener("scroll", updateProgress, {{ passive: true }});
  updateProgress();

  const figMeta = {{}}, figState = {{}}, figRender = {{}};
  DATA.sections.forEach((sec) => {{
    const fig = sec.figure, fid = fig.id;
    figMeta[fid] = fig;
    figState[fid] = {{ ...fig.presets[0].params }};
    const svg = document.getElementById("svg-" + fid);
    const ctrls = document.getElementById("ctrls-" + fid);
    kit.markActivePreset(fid, fig.presets[0].id);
    const factory = window.EXPLORABLE_STAGES[fig.stage_kind];
    if (typeof factory === "function") {{
      const fn = factory({{
        fig, fid, state: figState[fid],
        getState: () => figState[fid],
        svg, ctrls, kit,
        markActivePreset: kit.markActivePreset,
      }});
      figRender[fid] = fn;
      fn();
    }} else {{
      kit.setReadout(fid, [["提示", `未注册交互舞台: ${{fig.stage_kind}}`]]);
    }}
  }});

  function applyPreset(fid, pid, scroll) {{
    const fig = figMeta[fid];
    if (!fig) return;
    const pr = fig.presets.find((x) => x.id === pid);
    if (!pr) return;
    figState[fid] = {{ ...pr.params }};
    kit.markActivePreset(fid, pid);
    if (figRender[fid]) figRender[fid]();
    if (scroll) {{
      const wrap = document.getElementById("figwrap-" + fid);
      if (wrap) wrap.scrollIntoView({{ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" }});
    }}
  }}

  document.addEventListener("click", (e) => {{
    const trig = e.target.closest(".inline-trigger");
    if (trig) {{ applyPreset(trig.dataset.fig, trig.dataset.preset, true); return; }}
    const pb = e.target.closest(".preset-btn[data-fig][data-preset]");
    if (pb) applyPreset(pb.dataset.fig, pb.dataset.preset, false);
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
    out_html = build_article_html(args.article)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
