"""Build a standalone offline virtual laboratory HTML workbench from a declarative spec and bench JS plugin."""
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


def _fmt_num(x: float | int) -> str:
    fx = float(x)
    if fx.is_integer():
        return str(int(fx))
    return f"{fx:g}"


def build_lab_html(spec_or_path: dict | Path, base: Path | None = None) -> str:
    if isinstance(spec_or_path, Path):
        resolved = spec_or_path.resolve()
        spec = json.loads(resolved.read_text(encoding="utf-8"))
        base_dir = resolved.parent if base is None else base.resolve()
    else:
        spec = spec_or_path
        base_dir = base.resolve() if base is not None else None

    res = validate_lab(spec, base=base_dir)
    if res["errors"]:
        raise ValueError("Refusing to build invalid lab spec: " + "; ".join(res["errors"]))
    if base_dir is None:
        raise ValueError("base directory is required to load bench_script")

    bench_path = (base_dir / spec["bench_script"]).resolve()
    bench_js = bench_path.read_text(encoding="utf-8").replace("</script", "<\\/script")

    payload = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    esc = lambda x: html.escape(str(x))

    assumps = "".join(f"<li>{esc(a)}</li>" for a in spec["model_assumptions"])
    bounds = "".join(f"<li>{esc(b)}</li>" for b in spec["model_boundaries"])

    # Controls rendered dynamically from variable definitions
    ctrl_parts: list[str] = []
    for v in spec["variables"]:
        ctrl = v.get("control")
        if not ctrl:
            continue
        vid = v["id"]
        role_tag = "自变量" if v["role"] == "independent" else "控制变量"
        lbl = esc(v["label"])
        dv = spec["defaults"][vid]
        if ctrl["kind"] == "range":
            ctrl_parts.append(
                f'<div class="ctrl">'
                f'<label for="ctrl-{esc(vid)}"><span>{lbl}（{role_tag}）</span><span id="val-{esc(vid)}"></span></label>'
                f'<input id="ctrl-{esc(vid)}" data-var="{esc(vid)}" type="range" '
                f'min="{_fmt_num(ctrl["min"])}" max="{_fmt_num(ctrl["max"])}" '
                f'step="{_fmt_num(ctrl["step"])}" value="{_fmt_num(dv)}" />'
                f'</div>'
            )
        elif ctrl["kind"] == "options":
            opt_labels = ctrl.get("labels", {})
            unit = ctrl.get("button_unit", "")
            btns = []
            for ov in ctrl["values"]:
                key = _fmt_num(ov)
                active = " active" if abs(float(ov) - float(dv)) < 1e-9 else ""
                btxt = opt_labels.get(key, f"{key}{(' ' + unit) if unit else ''}")
                btns.append(
                    f'<button type="button" class="opt-btn{active}" data-var="{esc(vid)}" data-val="{key}">{esc(btxt)}</button>'
                )
            ctrl_parts.append(
                f'<div class="ctrl">'
                f'<label><span>{lbl}（{role_tag}）</span><span id="val-{esc(vid)}"></span></label>'
                f'<div class="opt-group" data-group="{esc(vid)}">{"".join(btns)}</div>'
                f'</div>'
            )
    controls_html = "".join(ctrl_parts)

    plot_cards = []
    for pl in spec["plots"]:
        hint = esc(pl.get("hint", "实心点 = 记录值"))
        plot_cards.append(
            f'<div class="panel">'
            f'<div class="panel-title"><span>{esc(pl["title"])}</span>'
            f'<span style="font-size:12px; color:var(--muted);">{hint}</span></div>'
            f'<svg id="plot-{esc(pl["id"])}" viewBox="0 0 420 232" role="img" aria-label="{esc(pl["title"])}"></svg>'
            f'</div>'
        )
    plots_html = "".join(plot_cards)

    th_cols = "".join(f'<th>{esc(c["label"])}</th>' for c in spec["notebook_columns"])
    sweep_vals = spec.get("autosweep_values") or []
    sweep_label = esc(spec.get("autosweep_label", f"自动 {len(sweep_vals)} 点参考扫描（标注为 auto）"))
    sweep_btn = (
        f'<button type="button" id="btn-autosweep">{sweep_label}</button>'
        if sweep_vals
        else ""
    )
    noise_pct = spec.get("noise_pct", 1.5)
    eyebrow = esc(spec.get("eyebrow_label", "AI for Education · 虚拟仿真实验台（Virtual Laboratory）"))
    wb_title = esc(spec.get("workbench_title", "1. 实验装置与实时观测"))
    wb_sub = esc(spec.get("workbench_subtitle", "先调整自变量并手动记录多组读数，保持控制变量不变；必要时可开启确定性噪声体验测量误差。"))
    footer_note = esc(
        spec.get(
            "footer_note",
            "本实验台为严格离线自包含 HTML（零外部资源请求）。物理模型脚本与控制变量审计逻辑见 lab_verifier.py。",
        )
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
  [hidden] {{ display: none !important; }}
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
  .ctrl label {{ display: flex; justify-content: space-between; gap: 8px; font-size: 13.5px; font-weight: 600; margin-bottom: 4px; flex-wrap: wrap; }}
  .ctrl input[type="range"] {{ width: 100%; accent-color: var(--blue); min-height: 26px; }}
  .opt-group {{ display: flex; flex-wrap: wrap; gap: 5px; }}
  .opt-btn {{ padding: 4px 8px; font-size: 13px; min-height: 34px; }}
  .meter-bar {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(128px, 1fr));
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
  .meter .m-val {{ font-size: 18.5px; font-weight: 700; line-height: 1.25; }}
  .meter .m-lbl {{ font-size: 12px; color: var(--muted); }}
  .action-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 12px; }}
  .chk-inline {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13.5px; cursor: pointer; }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; margin-top: 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; min-width: 580px; }}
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
    <div class="eyebrow">{eyebrow}</div>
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
    <h2>{wb_title}</h2>
    <p class="sec-sub">{wb_sub}</p>
    <div id="apparatus-mount"></div>
    <div class="ctrl-grid" id="ctrl-grid">{controls_html}</div>
    <div class="meter-bar" id="meter-bar"></div>
    <div class="action-bar">
      <button type="button" class="primary" id="btn-log">记录本次读数</button>
      {sweep_btn}
      <button type="button" id="btn-clear">清空记录本</button>
      <label class="chk-inline"><input type="checkbox" id="chk-noise" /> 模拟 {_fmt_num(noise_pct)}% 示值噪声</label>
      <label class="chk-inline"><input type="checkbox" id="chk-theory" disabled /> 叠加理论曲线（需 ≥ 3 个不同且可比的模拟设置）</label>
    </div>
  </section>

  <section id="notebook">
    <h2>2. 实验记录本与先散点后理论分析</h2>
    <p class="sec-sub">{esc(spec['tasks'][0]['description'])}</p>
    <div class="bench-grid">{plots_html}</div>
    <div class="audit-box" id="audit-box" role="status" aria-live="polite"></div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>#</th><th>来源</th>{th_cols}<th>操作</th></tr>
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

  <footer>{footer_note}</footer>
</main>
<script>
{bench_js}
</script>
<script>
(() => {{
  const SPEC = {payload};
  const BENCH = window.VIRTUAL_LAB_BENCH;
  if (!BENCH || typeof BENCH.solve !== "function") {{
    throw new Error("Missing window.VIRTUAL_LAB_BENCH.solve");
  }}
  const NS = "http://www.w3.org/2000/svg";
  const noiseAmp = Number(SPEC.noise_pct || 1.5) / 100.0;
  const noiseKeys = new Set(SPEC.noise_keys || []);
  const varMeta = Object.fromEntries(SPEC.variables.map((v) => [v.id, v]));

  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  function noiseFactor(seed) {{
    const s = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
    return 1 + (((s - Math.floor(s)) * 2 - 1) * noiseAmp);
  }}

  let state = {{ ...SPEC.defaults, noise: false, showTheory: false }};
  let trials = [];
  let seq = 1;
  let currentSol = BENCH.solve(state);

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

  const api = {{
    el,
    getState: () => state,
    getSpec: () => SPEC,
    getCurrentSol: () => currentSol,
    setState(patch) {{
      Object.assign(state, patch);
      updateAll();
    }},
  }};

  const apparatus = typeof BENCH.mountApparatus === "function"
    ? BENCH.mountApparatus(document.getElementById("apparatus-mount"), api)
    : null;

  function fmtVal(val, dec = 2) {{
    if (val === undefined || val === null || Number.isNaN(Number(val))) return "—";
    return Number(val).toFixed(dec);
  }}

  function fmtCtrlLabel(vid, val) {{
    const vm = varMeta[vid];
    const dec = vm && vm.control && typeof vm.control.decimals === "number" ? vm.control.decimals : (Number.isInteger(Number(val)) ? 0 : 2);
    const unit = vm && vm.unit ? " " + vm.unit : "";
    return `${{Number(val).toFixed(dec)}}${{unit}}`;
  }}

  function renderMeters(sol) {{
    const k = state.noise ? noiseFactor(seq * 1.9 + Object.values(state).filter((x) => typeof x === "number").reduce((a, b) => a + b, 0)) : 1.0;
    const bar = document.getElementById("meter-bar");
    bar.innerHTML = "";
    SPEC.meters.forEach((mt) => {{
      let raw = Number(sol[mt.key]);
      if (state.noise && noiseKeys.has(mt.key) && Number.isFinite(raw)) {{
        raw = mt.invert_noise ? raw / k : raw * k;
      }}
      const uStr = mt.unit ? (mt.unit === "%" ? "%" : " " + mt.unit) : "";
      let text = `${{fmtVal(raw, mt.decimals !== undefined ? mt.decimals : 2)}}${{uStr}}`;
      if (mt.secondary_key && sol[mt.secondary_key] !== undefined) {{
        const sdec = mt.secondary_decimals !== undefined ? mt.secondary_decimals : 2;
        text = `${{fmtVal(raw, mt.decimals !== undefined ? mt.decimals : 0)}}${{uStr}} / ${{fmtVal(sol[mt.secondary_key], sdec)}}`;
      }}
      let warn = false;
      if (mt.warn_gt_key && sol[mt.warn_gt_key] !== undefined) {{
        warn = raw > Number(sol[mt.warn_gt_key]) * Number(mt.warn_mult || 1.05);
      }} else if (mt.warn_gt_val !== undefined) {{
        warn = raw > Number(mt.warn_gt_val);
      }}
      const d = document.createElement("div");
      d.className = "meter" + (warn ? " warn" : "");
      d.innerHTML = `<div class="m-val">${{text}}</div><div class="m-lbl">${{mt.label}}</div>`;
      bar.appendChild(d);
    }});
  }}

  function drawPlots() {{
    const m = {{ l: 46, r: 16, t: 16, b: 38 }};
    const w = 420 - m.l - m.r, h = 232 - m.t - m.b;

    SPEC.plots.forEach((pl) => {{
      const svg = document.getElementById("plot-" + pl.id);
      if (!svg) return;
      svg.innerHTML = "";
      const xMin = Number(pl.x_range[0]), xMax = Number(pl.x_range[1]);

      const theoryPts = [];
      const cmpPts = [];
      if (state.showTheory && trials.length >= 3) {{
        const steps = 80;
        for (let i = 0; i <= steps; i++) {{
          const xv = xMin + (i / steps) * (xMax - xMin);
          const s = BENCH.solve({{ ...state, [pl.x_key]: xv }});
          theoryPts.push([xv, Number(s[pl.y_key])]);
          if (pl.compare_key && s[pl.compare_key] !== undefined) cmpPts.push([xv, Number(s[pl.compare_key])]);
        }}
      }}

      let yMin, yMax;
      if (pl.y_range === "auto") {{
        const ys = trials.map((t) => Number(t[pl.y_key])).filter(Number.isFinite);
        theoryPts.forEach((p) => ys.push(p[1]));
        cmpPts.forEach((p) => ys.push(p[1]));
        const rawMin = ys.length ? Math.min(...ys) : 0;
        const rawMax = ys.length ? Math.max(...ys) : 1;
        yMin = pl.y_floor !== undefined ? Math.min(Number(pl.y_floor), rawMin) : rawMin;
        yMax = Math.max(pl.y_min_max !== undefined ? Number(pl.y_min_max) : yMin + 1, rawMax * 1.15);
      }} else {{
        yMin = Number(pl.y_range[0]);
        yMax = Number(pl.y_range[1]);
      }}

      const sx = (x) => m.l + ((x - xMin) / (xMax - xMin)) * w;
      const sy = (y) => m.t + (1 - (Math.max(yMin, Math.min(yMax, y)) - yMin) / (yMax - yMin)) * h;

      svg.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));

      const xTicks = pl.x_ticks || [xMin, (xMin + xMax) / 2, xMax];
      xTicks.forEach((xv) => {{
        svg.appendChild(el("line", {{ x1: sx(xv), x2: sx(xv), y1: m.t, y2: m.t + h, stroke: "#eef2f7" }}));
        svg.appendChild(el("text", {{ x: sx(xv), y: m.t + h + 16, "font-size": 10, fill: "#525866", "text-anchor": "middle" }}, Number.isInteger(xv) ? String(xv) : xv.toFixed(1)));
      }});
      const yTicks = pl.y_ticks || [yMin, (yMin + yMax) / 2, yMax];
      yTicks.forEach((yv) => {{
        const lbl = Number.isInteger(yv) ? String(yv) : yv.toFixed(1);
        svg.appendChild(el("text", {{ x: m.l - 6, y: sy(yv) + 4, "font-size": 10, fill: "#525866", "text-anchor": "end" }}, lbl));
      }});
      if (pl.zero_line && yMin < 0 && yMax > 0) {{
        svg.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: sy(0), y2: sy(0), stroke: "#94a3b8", "stroke-dasharray": "4,3" }}));
      }}
      if (pl.x_label) {{
        svg.appendChild(el("text", {{ x: m.l + w / 2, y: 224, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }}, pl.x_label));
      }}

      if (cmpPts.length) {{
        svg.appendChild(el("polyline", {{
          points: cmpPts.map(([xv, yv]) => `${{sx(xv).toFixed(1)}},${{sy(yv).toFixed(1)}}`).join(" "),
          fill: "none", stroke: "#94a3b8", "stroke-width": 1.6, "stroke-dasharray": "2,3",
        }}));
      }}
      if (theoryPts.length) {{
        svg.appendChild(el("polyline", {{
          points: theoryPts.map(([xv, yv]) => `${{sx(xv).toFixed(1)}},${{sy(yv).toFixed(1)}}`).join(" "),
          fill: "none", stroke: "#175cd3", "stroke-width": 1.9, "stroke-dasharray": "5,4",
        }}));
      }}

      trials.forEach((tr) => {{
        const col = tr.source === "auto" ? "#c2410c" : "#087f5b";
        svg.appendChild(el("circle", {{ cx: sx(Number(tr[pl.x_key])), cy: sy(Number(tr[pl.y_key])), r: 4.5, fill: col, stroke: "#fff", "stroke-width": 1.2 }}));
      }});
      if (!trials.length) {{
        svg.appendChild(el("text", {{ x: m.l + w / 2, y: m.t + h / 2, "font-size": 12, fill: "#64748b", "text-anchor": "middle" }}, pl.empty_hint || "先记录至少 3 点后再对照理论曲线"));
      }}
    }});
  }}

  function resolveRef(ck, refSol) {{
    if (typeof ck.threshold === "number") return ck.threshold;
    if (ck.ref_key && refSol[ck.ref_key] !== undefined) return Number(refSol[ck.ref_key]);
    if (ck.ref_key && SPEC.defaults[ck.ref_key] !== undefined) return Number(SPEC.defaults[ck.ref_key]);
    return null;
  }}

  function renderAuditAndNotebook() {{
    const body = document.getElementById("nb-body");
    body.innerHTML = "";
    const cols = SPEC.notebook_columns;

    trials.forEach((tr, i) => {{
      const row = document.createElement("tr");
      const srcHtml = tr.source === "auto" ? `<span class="tag-auto">auto</span>` : `<span class="tag-manual">手动</span>`;
      const cells = cols.map((c) => `<td>${{fmtVal(tr[c.key], c.decimals !== undefined ? c.decimals : 2)}}</td>`).join("");
      row.innerHTML = `<td>${{i + 1}}</td><td>${{srcHtml}}</td>${{cells}}`;
      const tdOp = document.createElement("td");
      const del = document.createElement("button");
      del.type = "button"; del.textContent = "删"; del.style.minHeight = "28px"; del.style.padding = "2px 8px";
      del.addEventListener("click", () => {{ trials = trials.filter((x) => x.id !== tr.id); updateAll(); }});
      tdOp.appendChild(del);
      row.appendChild(tdOp);
      body.appendChild(row);
    }});

    const header = ["id", "source", ...cols.map((c) => c.key)].join(",");
    const csvLines = [header];
    trials.forEach((t, i) => {{
      csvLines.push([i + 1, t.source, ...cols.map((c) => fmtVal(t[c.key], c.decimals !== undefined ? c.decimals : 2))].join(","));
    }});
    document.getElementById("csv-out").value = csvLines.join("\\n");

    const chkTheory = document.getElementById("chk-theory");
    const audit = document.getElementById("audit-box");
    const task = SPEC.tasks[0];
    const varied = task.varied_variable;
    const missing = trials.some(t => [varied, ...task.held_constants].some(k => !Number.isFinite(t[k])));
    const distinct = new Set(trials.map(t => t[varied])).size;
    const conf = task.held_constants.filter(k => new Set(trials.map(t => t[k])).size > 1);
    chkTheory.disabled = missing || distinct < 3 || conf.length > 0;
    if (chkTheory.disabled) {{ chkTheory.checked = false; state.showTheory = false; }}
    if (missing || distinct < task.min_trials) {{
      audit.className = "audit-box";
      audit.textContent = missing ? "缺少自变量或控制变量读数。" : `控制变量审计：${{distinct}} / ${{task.min_trials}} 个不同设置。重复测量不增加覆盖范围。`;
      return;
    }}

    const refSol = BENCH.solve({{ ...SPEC.defaults, ...trials[0] }});
    const failed = [];
    (task.coverage_checks || []).forEach((ck) => {{
      const lbl = ck.label || ck.kind;
      if (ck.kind === "straddle_value") {{
        const rv = resolveRef(ck, refSol);
        const vals = trials.map((t) => Number(t[ck.var]));
        if (!(rv !== null && vals.some((v) => v < rv) && vals.some((v) => v > rv))) failed.push(`${{lbl}}（需跨 ${{rv !== null ? rv.toFixed(2) : "?"}} 两侧）`);
      }} else if (ck.kind === "span_at_least") {{
        const vals = trials.map((t) => Number(t[ck.var]));
        const span = Math.max(...vals) - Math.min(...vals);
        if (span + 1e-9 < Number(ck.min_span)) failed.push(`${{lbl}}（当前跨度 ${{span.toFixed(2)}} < ${{ck.min_span}}）`);
      }} else if (ck.kind === "any_gt") {{
        const rv = resolveRef(ck, refSol);
        const vs = Array.isArray(ck.vars) ? ck.vars : [ck.var];
        if (!(rv !== null && trials.some((t) => vs.some((k) => Number(t[k]) > rv)))) failed.push(`${{lbl}}`);
      }}
    }});

    if (conf.length) {{
      audit.className = "audit-box confounded";
      audit.textContent = `控制变量警告（confounded）：扫频/测量途中改动了应保持恒定的参数 [${{conf.join(", ")}}]，这会导致数据不可比！请清空或删除混杂行后重测。`;
    }} else if (failed.length) {{
      audit.className = "audit-box incomplete_coverage";
      audit.textContent = `采样未完备：${{failed.join("；")}}。`;
    }} else {{
      audit.className = "audit-box pass";
      const msg = typeof BENCH.formatSummary === "function"
        ? BENCH.formatSummary(trials, refSol, task)
        : "控制变量保持恒定，且已满足全部采样覆盖要求。";
      audit.textContent = `采样审计通过（${{trials.some(t => t.source === "auto") ? "含自动示范，不计为独立操作" : "手动模拟"}}）：${{msg}}`;
    }}
  }}

  function recordCurrent(source = "manual", override = null) {{
    const params = {{ ...state, ...(override || {{}}) }};
    const sol = BENCH.solve(params);
    const k = state.noise ? noiseFactor(seq * 1.7 + Object.values(params).filter((x) => typeof x === "number").reduce((a, b) => a + b, 0) * 0.13) : 1.0;
    const row = {{ ...sol, id: seq++, source }};
    noiseKeys.forEach((nk) => {{
      if (row[nk] !== undefined && Number.isFinite(Number(row[nk]))) {{
        row[nk] = Number(row[nk]) * k;
      }}
    }});
    trials.push(row);
  }}

  function updateAll() {{
    SPEC.variables.forEach((v) => {{
      if (!v.control) return;
      const span = document.getElementById("val-" + v.id);
      if (span) span.textContent = fmtCtrlLabel(v.id, state[v.id]);
    }});
    currentSol = BENCH.solve(state);
    if (apparatus && typeof apparatus.update === "function") apparatus.update(currentSol, state);
    renderMeters(currentSol);
    renderAuditAndNotebook();
    drawPlots();
  }}

  document.getElementById("ctrl-grid").addEventListener("input", (e) => {{
    const inp = e.target.closest('input[type="range"][data-var]');
    if (!inp) return;
    state[inp.dataset.var] = parseFloat(inp.value);
    updateAll();
  }});
  document.getElementById("ctrl-grid").addEventListener("click", (e) => {{
    const btn = e.target.closest("button.opt-btn[data-var]");
    if (!btn) return;
    const vid = btn.dataset.var;
    state[vid] = parseFloat(btn.dataset.val);
    document.querySelectorAll(`button.opt-btn[data-var="${{vid}}"]`).forEach((x) => x.classList.toggle("active", x === btn));
    updateAll();
  }});
  document.getElementById("chk-noise").addEventListener("change", (e) => {{ state.noise = e.target.checked; updateAll(); }});
  document.getElementById("chk-theory").addEventListener("change", (e) => {{ state.showTheory = e.target.checked; updateAll(); }});
  document.getElementById("btn-log").addEventListener("click", () => {{ recordCurrent("manual"); updateAll(); }});
  const sweepBtn = document.getElementById("btn-autosweep");
  if (sweepBtn) {{
    sweepBtn.addEventListener("click", () => {{
      const indVar = SPEC.tasks[0].varied_variable;
      (SPEC.autosweep_values || []).forEach((val) => recordCurrent("auto", {{ [indVar]: Number(val) }}));
      updateAll();
    }});
  }}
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
    out_html = build_lab_html(args.spec)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
