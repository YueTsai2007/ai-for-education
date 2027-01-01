"""Build a standalone offline RLC virtual lab workbench HTML after validating lab spec."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from lab_verifier import validate_lab  # noqa: E402


def build_lab_html(spec: dict) -> str:
    res = validate_lab(spec)
    if res["errors"]:
        raise ValueError("Refusing to build invalid lab spec: " + "; ".join(res["errors"]))

    payload = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    esc = lambda x: html.escape(str(x))
    assumps = "".join(f"<li>{esc(a)}</li>" for a in spec["model_assumptions"])
    bounds = "".join(f"<li>{esc(b)}</li>" for b in spec["model_boundaries"])
    r_buttons = "".join(
        f'<button type="button" class="r-btn{" active" if float(rv)==float(spec["defaults"]["r_ohm"]) else ""}" data-r="{rv}">{rv} Ω</button>'
        for rv in spec.get("r_options", [20, 50, 100, 200])
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:" />
<title>{esc(spec['title'])}</title>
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
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 16px/1.64 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", "PingFang SC", sans-serif;
    font-variant-numeric: tabular-nums;
  }}
  main {{
    max-width: 1120px;
    margin: auto;
    padding: clamp(20px, 4vw, 40px) clamp(14px, 3.5vw, 28px) 64px;
  }}
  header {{ border-bottom: 1.5px solid var(--ink); padding-bottom: 16px; margin-bottom: 20px; }}
  .eyebrow {{ font-size: 12.5px; font-weight: 700; letter-spacing: 0.08em; color: var(--ok); }}
  h1 {{ font-size: clamp(24px, 3.3vw, 36px); line-height: 1.24; margin: 6px 0 8px; }}
  .subtitle {{ color: var(--muted); margin: 0; font-size: 15.5px; }}
  section {{ margin-top: 26px; padding-top: 20px; border-top: 1px solid var(--rule); }}
  h2 {{ font-size: clamp(18px, 2.2vw, 23px); margin: 0 0 6px; }}
  .sec-sub {{ color: var(--muted); font-size: 14px; margin: 0 0 12px; }}
  code {{
    font-family: ui-monospace, "JetBrains Mono", Menlo, monospace;
    font-size: 0.88em;
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 4px;
    overflow-wrap: anywhere;
  }}
  table code {{ white-space: nowrap; overflow-wrap: normal; }}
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
  button:hover:not(:disabled) {{ background: var(--paper); border-color: var(--blue); }}
  button.active {{ background: var(--blue); border-color: var(--blue); color: #fff; font-weight: 600; }}
  button.primary {{ background: var(--ok); border-color: var(--ok); color: #fff; font-weight: 600; }}
  button.primary:hover:not(:disabled) {{ background: #066347; border-color: #066347; color: #fff; }}
  button:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  button:focus-visible, input:focus-visible {{ outline: 3px solid var(--warm); outline-offset: 2px; }}
  .prelab-box {{
    border: 1px solid var(--rule);
    border-left: 4px solid var(--blue);
    background: var(--surface);
    padding: 14px 16px;
    border-radius: 6px;
  }}
  .prelab-opts {{ display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }}
  .prelab-opts button {{ text-align: left; }}
  .prelab-fb {{
    margin-top: 10px;
    padding: 9px 12px;
    border-radius: 6px;
    font-size: 14px;
    background: #ecfdf5;
    border-left: 3px solid var(--ok);
    color: #065f46;
  }}
  .prelab-fb.warn {{ background: #fff7ed; border-left-color: var(--warm); color: #9a3412; }}
  .bench-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr));
    gap: 16px;
  }}
  .panel {{
    border: 1px solid var(--rule);
    border-radius: 8px;
    padding: 12px 14px;
    background: #fff;
  }}
  .panel-title {{ font-size: 14px; font-weight: 700; margin: 0 0 8px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; }}
  .panel svg {{ width: 100%; height: auto; display: block; }}
  .probe-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .ctrl-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
    gap: 12px 18px;
    margin-top: 14px;
    padding: 12px 14px;
    border: 1px solid var(--rule);
    border-radius: 8px;
    background: var(--surface);
  }}
  .ctrl label {{ display: flex; justify-content: space-between; font-size: 13.5px; font-weight: 600; margin-bottom: 4px; }}
  .ctrl input[type="range"] {{ width: 100%; accent-color: var(--blue); min-height: 26px; }}
  .r-group {{ display: flex; flex-wrap: wrap; gap: 5px; }}
  .r-btn {{ padding: 4px 8px; font-size: 13px; min-height: 34px; }}
  .meter-bar {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(125px, 1fr));
    gap: 8px;
    margin-top: 12px;
  }}
  .meter {{
    border: 1px solid var(--rule);
    border-top: 3px solid var(--blue);
    border-radius: 6px;
    padding: 8px 10px;
    background: #fff;
  }}
  .meter.warn {{ border-top-color: var(--warm); background: #fffbf7; }}
  .meter .m-val {{ font-size: 19px; font-weight: 700; line-height: 1.2; }}
  .meter .m-lbl {{ font-size: 12px; color: var(--muted); }}
  .action-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 12px; }}
  .chk-inline {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13.5px; cursor: pointer; }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; margin-top: 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; min-width: 600px; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--rule); text-align: left; white-space: nowrap; }}
  th {{ background: var(--surface); color: var(--muted); font-size: 12.5px; font-weight: 600; }}
  tr:last-child td {{ border-bottom: none; }}
  .tag-auto {{ font-size: 11px; background: #fff7ed; color: var(--warm); border: 1px solid #fed7aa; padding: 1px 5px; border-radius: 4px; }}
  .tag-manual {{ font-size: 11px; background: #ecfdf5; color: var(--ok); border: 1px solid #a7f3d0; padding: 1px 5px; border-radius: 4px; }}
  .audit-box {{
    margin-top: 14px;
    padding: 12px 14px;
    border-radius: 8px;
    border-left: 4px solid var(--muted);
    background: var(--surface);
    font-size: 14px;
  }}
  .audit-box.pass {{ border-left-color: var(--ok); background: #ecfdf5; color: #065f46; }}
  .audit-box.confounded {{ border-left-color: var(--bad); background: #fef3f2; color: var(--bad); }}
  .audit-box.incomplete_coverage {{ border-left-color: var(--warm); background: #fff7ed; color: #9a3412; }}
  .csv-box {{ width: 100%; min-height: 76px; font: 12.5px/1.5 ui-monospace, Menlo, monospace; margin-top: 10px; padding: 8px; border: 1px solid var(--rule); border-radius: 6px; }}
  .bounds-box {{
    background: #fff7ed;
    border-left: 3px solid var(--warm);
    padding: 10px 14px;
    border-radius: 0 6px 6px 0;
    font-size: 14px;
    color: #9a3412;
  }}
  ul.clean {{ margin: 6px 0 0; padding-left: 18px; font-size: 14px; color: var(--muted); }}
  .bounds-box ul.clean {{ color: #9a3412; }}
  footer {{ margin-top: 36px; padding-top: 14px; border-top: 1px solid var(--rule); font-size: 13px; color: var(--muted); }}
</style>
<main>
  <header>
    <div class="eyebrow">AI for Education · 虚拟仿真实验台（Virtual Laboratory）</div>
    <h1>{esc(spec['title'])}</h1>
    <p class="subtitle">{esc(spec['subtitle'])}</p>
  </header>

  <section id="prelab" style="border-top:none; padding-top:0; margin-top:0;">
    <h2>0. 实验前预测（Pre-lab）</h2>
    <div class="prelab-box">
      <div id="prelab-prompt"><strong>思考：</strong>{esc(spec['prelab_prediction']['prompt'])}</div>
      <div class="prelab-opts" id="prelab-opts"></div>
      <div class="prelab-fb" id="prelab-fb" hidden></div>
    </div>
  </section>

  <section id="workbench">
    <h2>1. 原理图探针与双踪示波器</h2>
    <p class="sec-sub">点击下方探针按钮切换虚拟电压表表笔接法；切换信号源频率观察电流与电源电压的相位差 φ 变化。</p>
    <div class="bench-grid">
      <div class="panel">
        <div class="panel-title"><span>RLC 串联原理图与探针位置</span><span id="probe-label" style="color:var(--warm); font-size:12.5px;"></span></div>
        <svg id="svg-schem" viewBox="0 0 420 220" role="img" aria-label="RLC 串联电路原理图与表笔探针"></svg>
        <div class="probe-row" id="probe-row" role="group" aria-label="切换测量探针">
          <button type="button" data-probe="vr">测 V_R</button>
          <button type="button" data-probe="vl" class="active">测 V_L</button>
          <button type="button" data-probe="vc">测 V_C</button>
          <button type="button" data-probe="vlc">测 V_LC</button>
          <button type="button" data-probe="i">测电流 I</button>
        </div>
      </div>
      <div class="panel">
        <div class="panel-title"><span>双踪稳态示波器（CH1 蓝：电源 Vs，CH2 橙：当前探针）</span><span id="phase-tag" style="font-size:12.5px; color:var(--muted);"></span></div>
        <svg id="svg-scope" viewBox="0 0 420 220" role="img" aria-label="双踪稳态正弦波形示波器"></svg>
        <p class="sec-sub" style="margin:6px 0 0; font-size:12.5px;" id="scope-note"></p>
      </div>
    </div>

    <div class="ctrl-grid">
      <div class="ctrl">
        <label for="sl-f"><span>信号源频率 f（自变量）</span><span id="val-f">1200 Hz</span></label>
        <input id="sl-f" type="range" min="200" max="3000" step="10" value="1200" />
      </div>
      <div class="ctrl">
        <label><span>电阻 R（控制变量）</span><span id="val-r">50 Ω</span></label>
        <div class="r-group" id="r-group">{r_buttons}</div>
      </div>
      <div class="ctrl">
        <label for="sl-l"><span>电感 L（控制变量）</span><span id="val-l">20 mH</span></label>
        <input id="sl-l" type="range" min="5" max="40" step="1" value="20" />
      </div>
      <div class="ctrl">
        <label for="sl-c"><span>电容 C（控制变量）</span><span id="val-c">0.50 μF</span></label>
        <input id="sl-c" type="range" min="0.1" max="2.0" step="0.05" value="0.5" />
      </div>
    </div>

    <div class="meter-bar" id="meter-bar"></div>

    <div class="action-bar">
      <button type="button" class="primary" id="btn-log">记录本次读数</button>
      <button type="button" id="btn-autosweep">自动 9 点扫频参考（标注为 auto）</button>
      <button type="button" id="btn-clear">清空记录本</button>
      <label class="chk-inline"><input type="checkbox" id="chk-noise" /> 模拟 1.5% 示值噪声</label>
      <label class="chk-inline"><input type="checkbox" id="chk-theory" disabled /> 叠加理论曲线（需 ≥ 3 组实测点）</label>
    </div>
  </section>

  <section id="notebook">
    <h2>2. 实验记录本与先散点后理论分析</h2>
    <p class="sec-sub">{esc(spec['tasks'][0]['description'])}</p>
    <div class="bench-grid">
      <div class="panel">
        <div class="panel-title"><span>幅频响应：电流 I(f) (mA)</span><span style="font-size:12px; color:var(--muted);">实心点 = 记录值</span></div>
        <svg id="svg-if" viewBox="0 0 420 220" role="img" aria-label="电流随频率变化散点与理论曲线"></svg>
      </div>
      <div class="panel">
        <div class="panel-title"><span>相频响应：阻抗相角 φ(f) (°)</span><span style="font-size:12px; color:var(--muted);">φ=0 为谐振点</span></div>
        <svg id="svg-phif" viewBox="0 0 420 220" role="img" aria-label="相角随频率变化散点与理论曲线"></svg>
      </div>
    </div>

    <div class="audit-box" id="audit-box" role="status" aria-live="polite"></div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>#</th><th>来源</th><th>f (Hz)</th><th>R (Ω)</th><th>L (mH)</th><th>C (μF)</th><th>I (mA)</th><th>φ (°)</th><th>VL (V)</th><th>VC (V)</th><th>操作</th></tr>
        </thead>
        <tbody id="nb-body"></tbody>
      </table>
    </div>
    <textarea class="csv-box" id="csv-out" readonly aria-label="CSV 实验数据导出"></textarea>
  </section>

  <section id="boundaries">
    <h2>3. 物理模型假设与仪器边界</h2>
    <ul class="clean">{assumps}</ul>
    <div class="bounds-box" style="margin-top:12px;">
      <strong>明确忽略的现实因素（切勿把理想仿真当作实测结果）：</strong>
      <ul class="clean">{bounds}</ul>
    </div>
  </section>

  <footer>
    本实验台为严格离线自包含 HTML（零外部资源请求）。电路读数采用理想正弦稳态相量公式实时计算，参数校验与审计逻辑见 <code>lab_verifier.py</code>。
  </footer>
</main>
<script>
(() => {{
  const SPEC = {payload};
  const NS = "http://www.w3.org/2000/svg";
  const VS = SPEC.defaults.v_source;

  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  function solveRLC(f, r, lMh, cUf) {{
    const L = lMh * 1e-3, C = cUf * 1e-6;
    const w = 2 * Math.PI * f;
    const xl = w * L, xc = 1 / (w * C);
    const xNet = xl - xc;
    const z = Math.hypot(r, xNet);
    const phiRad = Math.atan2(xNet, r);
    const iA = VS / z;
    return {{
      f_hz: f, r_ohm: r, l_mh: lMh, c_uf: cUf,
      xl_ohm: xl, xc_ohm: xc, z_ohm: z,
      phi_rad: phiRad, phi_deg: phiRad * 180 / Math.PI,
      i_ma: iA * 1000, v_r: iA * r, v_l: iA * xl, v_c: iA * xc, v_lc: iA * Math.abs(xNet),
      f0_hz: 1 / (2 * Math.PI * Math.sqrt(L * C)),
      q_factor: (1 / r) * Math.sqrt(L / C),
      bw_hz: r / (2 * Math.PI * L),
    }};
  }}

  // Deterministic pseudo-noise from trial index and frequency
  function noiseFactor(seed) {{
    const s = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
    return 1 + (((s - Math.floor(s)) * 2 - 1) * 0.015);
  }}

  let state = {{ ...SPEC.defaults, probe: "vl", noise: false, showTheory: false }};
  let trials = [];
  let seq = 1;

  // Pre-lab prediction
  const pred = SPEC.prelab_prediction;
  const pOpts = document.getElementById("prelab-opts");
  const pFb = document.getElementById("prelab-fb");
  pred.options.forEach((txt, idx) => {{
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = txt;
    b.addEventListener("click", () => {{
      pOpts.querySelectorAll("button").forEach((x, xi) => x.classList.toggle("active", xi === idx));
      const ok = idx === pred.answer_index;
      pFb.hidden = false;
      pFb.className = "prelab-fb" + (ok ? "" : " warn");
      pFb.textContent = (ok ? "预测合理。" : "再想一步：") + pred.explanation;
    }});
    pOpts.appendChild(b);
  }});

  function drawSchem() {{
    const svg = document.getElementById("svg-schem");
    svg.innerHTML = "";
    // Outer loop rectangle
    svg.appendChild(el("path", {{ d: "M82,70 H122 M182,70 H218 M298,70 H332 M372,70 H384 V165 H82 V142 M82,98 V70", fill: "none", stroke: "#1e293b", "stroke-width": 2.4 }}));
    // AC Source
    svg.appendChild(el("circle", {{ cx: 82, cy: 120, r: 22, fill: "#eff5ff", stroke: "#175cd3", "stroke-width": 2.2 }}));
    svg.appendChild(el("path", {{ d: "M70,120 Q76,108 82,120 T94,120", fill: "none", stroke: "#175cd3", "stroke-width": 2 }}));
    svg.appendChild(el("text", {{ x: 52, y: 124, "font-size": 11.5, fill: "#175cd3", "text-anchor": "end", "font-weight": 600 }}, `Vs=${{VS}}V`));
    // Resistor R
    svg.appendChild(el("rect", {{ x: 122, y: 58, width: 60, height: 24, rx: 3, fill: "#fff", stroke: state.probe === "vr" ? "#c2410c" : "#1e293b", "stroke-width": state.probe === "vr" ? 2.8 : 2 }}));
    svg.appendChild(el("text", {{ x: 152, y: 49, "font-size": 11.5, fill: "#1e293b", "text-anchor": "middle", "font-weight": 600 }}, `R=${{state.r_ohm}}Ω`));
    // Inductor L
    svg.appendChild(el("path", {{ d: "M218,70 Q228,48 238,70 Q248,48 258,70 Q268,48 278,70 Q288,48 298,70", fill: "none", stroke: state.probe === "vl" || state.probe === "vlc" ? "#c2410c" : "#1e293b", "stroke-width": state.probe === "vl" || state.probe === "vlc" ? 2.8 : 2.2 }}));
    svg.appendChild(el("text", {{ x: 258, y: 49, "font-size": 11.5, fill: "#1e293b", "text-anchor": "middle", "font-weight": 600 }}, `L=${{state.l_mh}}mH`));
    // Capacitor C
    svg.appendChild(el("line", {{ x1: 332, x2: 332, y1: 52, y2: 88, stroke: state.probe === "vc" || state.probe === "vlc" ? "#c2410c" : "#1e293b", "stroke-width": 3 }}));
    svg.appendChild(el("line", {{ x1: 344, x2: 344, y1: 52, y2: 88, stroke: state.probe === "vc" || state.probe === "vlc" ? "#c2410c" : "#1e293b", "stroke-width": 3 }}));
    svg.appendChild(el("line", {{ x1: 344, x2: 372, y1: 70, y2: 70, stroke: "#1e293b", "stroke-width": 2.4 }}));
    svg.appendChild(el("text", {{ x: 338, y: 44, "font-size": 11.5, fill: "#1e293b", "text-anchor": "middle", "font-weight": 600 }}, `C=${{state.c_uf.toFixed(2)}}μF`));

    // Probe leads visual indicator
    const spans = {{
      vr: [116, 188, "跨接电阻 R"],
      vl: [212, 304, "跨接电感 L"],
      vc: [322, 356, "跨接电容 C"],
      vlc: [212, 356, "跨接 L+C 串联段"],
      i: [190, 208, "串联电流采样"],
    }};
    const [x1, x2, lbl] = spans[state.probe];
    document.getElementById("probe-label").textContent = "探针：" + lbl;
    if (state.probe !== "i") {{
      svg.appendChild(el("path", {{ d: `M${{x1}},70 V118 H${{(x1+x2)/2 - 14}} M${{x2}},70 V118 H${{(x1+x2)/2 + 14}}`, fill: "none", stroke: "#c2410c", "stroke-width": 1.8, "stroke-dasharray": "4,3" }}));
      svg.appendChild(el("circle", {{ cx: (x1 + x2) / 2, cy: 118, r: 14, fill: "#fff7ed", stroke: "#c2410c", "stroke-width": 2 }}));
      svg.appendChild(el("text", {{ x: (x1 + x2) / 2, y: 122, "font-size": 12, fill: "#c2410c", "font-weight": 700, "text-anchor": "middle" }}, "V"));
      svg.appendChild(el("circle", {{ cx: x1, cy: 70, r: 4, fill: "#c2410c" }}));
      svg.appendChild(el("circle", {{ cx: x2, cy: 70, r: 4, fill: "#c2410c" }}));
    }} else {{
      svg.appendChild(el("circle", {{ cx: 190, cy: 165, r: 14, fill: "#fff7ed", stroke: "#c2410c", "stroke-width": 2 }}));
      svg.appendChild(el("text", {{ x: 190, y: 169, "font-size": 12, fill: "#c2410c", "font-weight": 700, "text-anchor": "middle" }}, "A"));
      svg.appendChild(el("path", {{ d: "M150,165 h20 l-5,-4 m5,4 l-5,4", fill: "none", stroke: "#c2410c", "stroke-width": 2 }}));
    }}
    svg.appendChild(el("text", {{ x: 210, y: 204, "font-size": 11, fill: "#525866", "text-anchor": "middle" }}, "理想串联 RLC（忽略电感 ESR 与寄生参数）"));
  }}

  function drawScope(sol) {{
    const svg = document.getElementById("svg-scope");
    svg.innerHTML = "";
    const m = {{ l: 38, r: 12, t: 16, b: 26 }};
    const w = 420 - m.l - m.r, h = 220 - m.t - m.b;
    const midY = m.t + h / 2;
    svg.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));
    for (let i = 1; i < 4; i++) {{
      const x = m.l + (w * i) / 4;
      svg.appendChild(el("line", {{ x1: x, x2: x, y1: m.t, y2: m.t + h, stroke: "#e5eaf1" }}));
    }}
    svg.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: midY, y2: midY, stroke: "#94a3b8", "stroke-dasharray": "3,3" }}));

    let ch2Amp = sol.v_l, ch2Phase = -sol.phi_rad + Math.PI / 2, ch2Name = "VL(t)", unit = "V";
    if (state.probe === "vr") {{ ch2Amp = sol.v_r; ch2Phase = -sol.phi_rad; ch2Name = "VR(t)"; }}
    else if (state.probe === "vc") {{ ch2Amp = sol.v_c; ch2Phase = -sol.phi_rad - Math.PI / 2; ch2Name = "VC(t)"; }}
    else if (state.probe === "vlc") {{ ch2Amp = sol.v_lc; ch2Phase = -sol.phi_rad + (sol.xl_ohm >= sol.xc_ohm ? Math.PI / 2 : -Math.PI / 2); ch2Name = "VLC(t)"; }}
    else if (state.probe === "i") {{ ch2Amp = sol.i_ma; ch2Phase = -sol.phi_rad; ch2Name = "i(t)"; unit = "mA"; }}

    const scaleNorm = state.probe === "i" ? Math.max(120, ch2Amp * 1.1) : Math.max(8, VS * 1.2, ch2Amp * 1.12);
    const vsScale = Math.max(8, VS * 1.2, state.probe === "i" ? VS * 1.2 : ch2Amp * 1.12);
    const pts1 = [], pts2 = [];
    for (let s = 0; s <= 120; s++) {{
      const th = (s / 120) * Math.PI * 4; // 2 cycles
      const x = m.l + (s / 120) * w;
      const y1 = midY - (VS * Math.sin(th) / vsScale) * (h * 0.44);
      const y2 = midY - (ch2Amp * Math.sin(th + ch2Phase) / scaleNorm) * (h * 0.44);
      pts1.push(`${{x.toFixed(1)}},${{y1.toFixed(1)}}`);
      pts2.push(`${{x.toFixed(1)}},${{y2.toFixed(1)}}`);
    }}
    svg.appendChild(el("polyline", {{ points: pts1.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 2 }}));
    svg.appendChild(el("polyline", {{ points: pts2.join(" "), fill: "none", stroke: "#c2410c", "stroke-width": 2.1 }}));
    svg.appendChild(el("text", {{ x: m.l + w / 2, y: 210, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }}, "显示 2 个稳态周期（纵轴自动缩放以便读相位）"));
    svg.appendChild(el("text", {{ x: m.l - 5, y: m.t + 10, "font-size": 10, fill: "#525866", "text-anchor": "end" }}, "+"));
    svg.appendChild(el("text", {{ x: m.l - 5, y: m.t + h, "font-size": 10, fill: "#525866", "text-anchor": "end" }}, "−"));
    document.getElementById("phase-tag").textContent = `φ = ${{sol.phi_deg >= 0 ? "+" : ""}}${{sol.phi_deg.toFixed(1)}}°`;
    document.getElementById("scope-note").textContent = `CH2（${{ch2Name}}）有效值 = ${{ch2Amp.toFixed(2)}} ${{unit}}；${{sol.phi_deg > 1 ? "感性（电流滞后）" : sol.phi_deg < -1 ? "容性（电流超前）" : "接近谐振（同相）"}}`;
  }}

  function drawResponsePlots() {{
    const svgI = document.getElementById("svg-if");
    const svgP = document.getElementById("svg-phif");
    svgI.innerHTML = ""; svgP.innerHTML = "";
    const m = {{ l: 42, r: 14, t: 14, b: 30 }};
    const w = 420 - m.l - m.r, h = 220 - m.t - m.b;
    const fMin = 200, fMax = 3000;
    const maxI = Math.max(120, (VS / state.r_ohm) * 1000 * 1.15, ...trials.map((t) => t.i_ma * 1.1));
    const sx = (f) => m.l + ((f - fMin) / (fMax - fMin)) * w;
    const syI = (i) => m.t + (1 - Math.min(1, i / maxI)) * h;
    const syP = (ph) => m.t + ((95 - Math.max(-95, Math.min(95, ph))) / 190) * h;

    [svgI, svgP].forEach((s) => s.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }})));
    [500, 1000, 1500, 2000, 2500, 3000].forEach((fv) => {{
      [svgI, svgP].forEach((s) => {{
        s.appendChild(el("line", {{ x1: sx(fv), x2: sx(fv), y1: m.t, y2: m.t + h, stroke: "#eef2f7" }}));
        s.appendChild(el("text", {{ x: sx(fv), y: m.t + h + 16, "font-size": 10, fill: "#525866", "text-anchor": "middle" }}, String(fv)));
      }});
    }});
    svgP.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: syP(0), y2: syP(0), stroke: "#94a3b8", "stroke-dasharray": "4,3" }}));
    [-90, 0, 90].forEach((pv) => svgP.appendChild(el("text", {{ x: m.l - 6, y: syP(pv) + 4, "font-size": 10, fill: "#525866", "text-anchor": "end" }}, `${{pv}}°`)));
    [0, Math.round(maxI / 2), Math.round(maxI)].forEach((iv) => svgI.appendChild(el("text", {{ x: m.l - 6, y: syI(iv) + 4, "font-size": 10, fill: "#525866", "text-anchor": "end" }}, String(iv))));

    if (state.showTheory && trials.length >= 3) {{
      const pI = [], pP = [];
      for (let f = fMin; f <= fMax; f += 25) {{
        const s = solveRLC(f, state.r_ohm, state.l_mh, state.c_uf);
        pI.push(`${{sx(f).toFixed(1)}},${{syI(s.i_ma).toFixed(1)}}`);
        pP.push(`${{sx(f).toFixed(1)}},${{syP(s.phi_deg).toFixed(1)}}`);
      }}
      svgI.appendChild(el("polyline", {{ points: pI.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 1.8, "stroke-dasharray": "5,4" }}));
      svgP.appendChild(el("polyline", {{ points: pP.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 1.8, "stroke-dasharray": "5,4" }}));
    }}

    trials.forEach((tr) => {{
      const col = tr.source === "auto" ? "#c2410c" : "#087f5b";
      svgI.appendChild(el("circle", {{ cx: sx(tr.f_hz), cy: syI(tr.i_ma), r: 4.5, fill: col, stroke: "#fff", "stroke-width": 1.2 }}));
      svgP.appendChild(el("circle", {{ cx: sx(tr.f_hz), cy: syP(tr.phi_deg), r: 4.5, fill: col, stroke: "#fff", "stroke-width": 1.2 }}));
    }});
    if (!trials.length) {{
      svgI.appendChild(el("text", {{ x: m.l + w / 2, y: m.t + h / 2, "font-size": 12, fill: "#64748b", "text-anchor": "middle" }}, "点击「记录本次读数」添加实测点"));
      svgP.appendChild(el("text", {{ x: m.l + w / 2, y: m.t + h / 2, "font-size": 12, fill: "#64748b", "text-anchor": "middle" }}, "先记录至少 3 点后再对照理论曲线"));
    }}
  }}

  function renderAuditAndNotebook() {{
    const body = document.getElementById("nb-body");
    body.innerHTML = "";
    trials.forEach((tr, i) => {{
      const row = document.createElement("tr");
      const srcHtml = tr.source === "auto" ? `<span class="tag-auto">auto</span>` : `<span class="tag-manual">手动</span>`;
      row.innerHTML = `<td>${{i + 1}}</td><td>${{srcHtml}}</td><td>${{tr.f_hz.toFixed(0)}}</td><td>${{tr.r_ohm}}</td><td>${{tr.l_mh}}</td><td>${{tr.c_uf.toFixed(2)}}</td><td>${{tr.i_ma.toFixed(2)}}</td><td>${{tr.phi_deg.toFixed(1)}}</td><td>${{tr.v_l.toFixed(2)}}</td><td>${{tr.v_c.toFixed(2)}}</td>`;
      const tdOp = document.createElement("td");
      const del = document.createElement("button");
      del.type = "button"; del.textContent = "删"; del.style.minHeight = "28px"; del.style.padding = "2px 8px";
      del.addEventListener("click", () => {{ trials = trials.filter((x) => x.id !== tr.id); updateAll(); }});
      tdOp.appendChild(del);
      row.appendChild(tdOp);
      body.appendChild(row);
    }});

    const csvLines = ["id,source,f_hz,r_ohm,l_mh,c_uf,i_ma,phi_deg,v_l,v_c"];
    trials.forEach((t, i) => csvLines.push([i + 1, t.source, t.f_hz, t.r_ohm, t.l_mh, t.c_uf, t.i_ma.toFixed(2), t.phi_deg.toFixed(1), t.v_l.toFixed(2), t.v_c.toFixed(2)].join(",")));
    document.getElementById("csv-out").value = csvLines.join("\\n");

    const chkTheory = document.getElementById("chk-theory");
    chkTheory.disabled = trials.length < 3;
    if (trials.length < 3) {{ chkTheory.checked = false; state.showTheory = false; }}

    const audit = document.getElementById("audit-box");
    const task = SPEC.tasks[0];
    if (trials.length < task.min_trials) {{
      audit.className = "audit-box";
      audit.textContent = `控制变量审计：已记录 ${{trials.length}} / ${{task.min_trials}} 组数据。请继续在谐振点两侧采样。`;
      return;
    }}
    const conf = task.held_constants.filter((k) => new Set(trials.map((t) => Number(t[k]).toFixed(4))).size > 1);
    const ref = solveRLC(trials[0].f_hz, trials[0].r_ohm, trials[0].l_mh, trials[0].c_uf);
    const below = trials.some((t) => t.f_hz < ref.f0_hz);
    const above = trials.some((t) => t.f_hz > ref.f0_hz);
    const peak = trials.reduce((a, b) => (b.i_ma > a.i_ma ? b : a));
    const vMag = trials.some((t) => t.v_l > VS || t.v_c > VS);
    if (conf.length) {{
      audit.className = "audit-box confounded";
      audit.textContent = `控制变量警告（confounded）：扫频途中改动了应保持恒定的参数 [${{conf.join(", ")}}]，这会导致不同频点不可比！请清空或删除混杂行后重测。`;
    }} else if (!(below && above && vMag)) {{
      audit.className = "audit-box incomplete_coverage";
      audit.textContent = `采样未完备：${{!(below && above) ? `需同时包含 f < ${{ref.f0_hz.toFixed(0)}} Hz 与 f > ${{ref.f0_hz.toFixed(0)}} Hz 的样本；` : ""}}${{!vMag ? "尚未采到 VL 或 VC 高于电源 5V 的谐振过压点。" : ""}}`;
    }} else {{
      audit.className = "audit-box pass";
      audit.textContent = `审计通过：控制变量保持恒定，已跨 f₀ ≈ ${{ref.f0_hz.toFixed(1)}} Hz 两侧采样；记录中最大电流 ${{peak.i_ma.toFixed(2)}} mA（位于 f = ${{peak.f_hz}} Hz，理论 Q = ${{ref.q_factor.toFixed(2)}}，Δf = ${{ref.bw_hz.toFixed(1)}} Hz）。`;
    }}
  }}

  function renderMeters(sol) {{
    const k = state.noise ? noiseFactor(state.f_hz + state.r_ohm * 3 + seq) : 1.0;
    const bar = document.getElementById("meter-bar");
    bar.innerHTML = "";
    const items = [
      ["回路电流 I", `${{(sol.i_ma * k).toFixed(2)}} mA`, false],
      ["总阻抗 |Z|", `${{(sol.z_ohm / k).toFixed(1)}} Ω`, false],
      ["电感电压 VL", `${{(sol.v_l * k).toFixed(2)}} V`, sol.v_l > VS * 1.05],
      ["电容电压 VC", `${{(sol.v_c * k).toFixed(2)}} V`, sol.v_c > VS * 1.05],
      ["LC 合成压降", `${{(sol.v_lc * k).toFixed(2)}} V`, false],
      ["理论 f₀ / Q", `${{sol.f0_hz.toFixed(0)}} Hz / ${{sol.q_factor.toFixed(2)}}`, false],
    ];
    items.forEach(([lbl, val, warn]) => {{
      const d = document.createElement("div");
      d.className = "meter" + (warn ? " warn" : "");
      d.innerHTML = `<div class="m-val">${{val}}</div><div class="m-lbl">${{lbl}}</div>`;
      bar.appendChild(d);
    }});
  }}

  function recordCurrent(source = "manual", customF = null) {{
    const f = customF !== null ? customF : state.f_hz;
    const sol = solveRLC(f, state.r_ohm, state.l_mh, state.c_uf);
    const k = state.noise ? noiseFactor(seq * 1.7 + f * 0.13) : 1.0;
    trials.push({{
      id: seq++,
      source,
      f_hz: f,
      r_ohm: state.r_ohm,
      l_mh: state.l_mh,
      c_uf: state.c_uf,
      i_ma: sol.i_ma * k,
      phi_deg: sol.phi_deg,
      v_l: sol.v_l * k,
      v_c: sol.v_c * k,
    }});
  }}

  function updateAll() {{
    document.getElementById("val-f").textContent = `${{state.f_hz}} Hz`;
    document.getElementById("val-r").textContent = `${{state.r_ohm}} Ω`;
    document.getElementById("val-l").textContent = `${{state.l_mh}} mH`;
    document.getElementById("val-c").textContent = `${{state.c_uf.toFixed(2)}} μF`;
    const sol = solveRLC(state.f_hz, state.r_ohm, state.l_mh, state.c_uf);
    drawSchem();
    drawScope(sol);
    renderMeters(sol);
    renderAuditAndNotebook();
    drawResponsePlots();
  }}

  document.getElementById("sl-f").addEventListener("input", (e) => {{ state.f_hz = parseFloat(e.target.value); updateAll(); }});
  document.getElementById("sl-l").addEventListener("input", (e) => {{ state.l_mh = parseFloat(e.target.value); updateAll(); }});
  document.getElementById("sl-c").addEventListener("input", (e) => {{ state.c_uf = parseFloat(e.target.value); updateAll(); }});
  document.getElementById("r-group").addEventListener("click", (e) => {{
    const b = e.target.closest("button[data-r]");
    if (!b) return;
    state.r_ohm = parseFloat(b.dataset.r);
    document.querySelectorAll(".r-btn").forEach((x) => x.classList.toggle("active", x === b));
    updateAll();
  }});
  document.getElementById("probe-row").addEventListener("click", (e) => {{
    const b = e.target.closest("button[data-probe]");
    if (!b) return;
    state.probe = b.dataset.probe;
    document.querySelectorAll("#probe-row button").forEach((x) => x.classList.toggle("active", x === b));
    updateAll();
  }});
  document.getElementById("chk-noise").addEventListener("change", (e) => {{ state.noise = e.target.checked; updateAll(); }});
  document.getElementById("chk-theory").addEventListener("change", (e) => {{ state.showTheory = e.target.checked; updateAll(); }});
  document.getElementById("btn-log").addEventListener("click", () => {{ recordCurrent("manual"); updateAll(); }});
  document.getElementById("btn-autosweep").addEventListener("click", () => {{
    [400, 800, 1200, 1400, 1590, 1800, 2100, 2500, 2900].forEach((fv) => recordCurrent("auto", fv));
    updateAll();
  }});
  document.getElementById("btn-clear").addEventListener("click", () => {{ trials = []; updateAll(); }});

  updateAll();
}})();
</script>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("spec", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    out_html = build_lab_html(spec)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
