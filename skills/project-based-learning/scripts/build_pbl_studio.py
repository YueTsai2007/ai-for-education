"""Build a standalone offline PBL workbench HTML after running validate_project."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from validate_project import validate_project  # noqa: E402


def build_pbl_html(project_path: Path) -> str:
    spec = json.loads(project_path.read_text(encoding="utf-8"))
    res = validate_project(spec, project_path.parent, run_code=True)
    if res["errors"]:
        raise ValueError("Refusing to build invalid project: " + "; ".join(res["errors"]))

    run = res["run"]
    st = run["starter"]
    rf = run["reference"]
    esc = lambda x: html.escape(str(x))
    payload = json.dumps({"signal": run["signal"], "starter": st, "reference": rf}, ensure_ascii=False).replace("</", "<\\/")

    constraints_html = "".join(f"<li>{esc(c)}</li>" for c in spec["constraints"])
    st_map = {c["id"]: c for c in st["checks"]}
    rf_map = {c["id"]: c for c in rf["checks"]}

    check_rows = []
    for rc in rf["checks"]:
        sc = st_map[rc["id"]]
        check_rows.append(
            f"""<tr>
  <td><code>{esc(rc['milestone'])}</code> <code>{esc(rc['id'])}</code></td>
  <td>{esc(rc['label'])}</td>
  <td class="num">{esc(rc['threshold'])}</td>
  <td class="num">{esc(sc['value'])} <span class="pill {'ok' if sc['passed'] else 'bad'}">{'通过' if sc['passed'] else '未过'}</span></td>
  <td class="num">{esc(rc['value'])} <span class="pill {'ok' if rc['passed'] else 'bad'}">{'通过' if rc['passed'] else '未过'}</span></td>
</tr>"""
        )

    ms_html = "".join(
        f"""<div class="ms-card">
  <div class="ms-head"><strong>{esc(m['title'])}</strong><span class="muted">先修：{'、'.join(m['prerequisites']) if m['prerequisites'] else '无'}</span></div>
  <p>{esc(m['deliverable'])}</p>
  <div class="ms-refs">{' '.join(f'<code>{esc(c)}</code>' for c in m['acceptance_checks']) if m['acceptance_checks'] else '<span class="muted">人工/报告评审项</span>'}</div>
</div>"""
        for m in spec["milestones"]
    )

    adr_html = []
    for adr in spec["design_decisions"]:
        opts = "".join(
            f"""<div class="adr-opt">
  <strong>{esc(o['name'])}</strong>
  <div class="adr-pros">优点：{esc(o['pros'])}</div>
  <div class="adr-cons">代价：{esc(o['cons'])}</div>
</div>"""
            for o in adr["options"]
        )
        adr_html.append(
            f"""<article class="adr-card">
  <h3>{esc(adr['title'])}</h3>
  <p class="adr-ctx">{esc(adr['context'])} · <strong>当前选用：</strong>{esc(adr['chosen'])}</p>
  <div class="adr-opts">{opts}</div>
</article>"""
        )

    auto_max = sum(r["weight"] for r in spec["rubric"] if r["evidence_source"] == "automated")
    manual_max = sum(r["weight"] for r in spec["rubric"] if r["evidence_source"] == "self_reported")

    rubric_rows = []
    for r in spec["rubric"]:
        if r["evidence_source"] == "automated":
            ok = all(rf_map[cid]["passed"] for cid in r["check_ids"])
            ev_badge = f'<span class="pill ok">自动测试</span>'
            status_cell = f'<span class="pill {"ok" if ok else "bad"}">Ref {"+"+str(r["weight"]) if ok else "0"}</span>'
            note = ", ".join(f"<code>{esc(cid)}</code>" for cid in r["check_ids"])
        else:
            ev_badge = '<span class="pill warn">文档自评</span>'
            status_cell = f'<label class="self-chk"><input type="checkbox" class="rub-self" data-w="{r["weight"]}" /> 自评完成</label>'
            note = esc(r.get("note", ""))
        rubric_rows.append(
            f"""<tr>
  <td>{esc(r['label'])}</td>
  <td class="num">{r['weight']}</td>
  <td>{ev_badge}</td>
  <td>{status_cell}</td>
  <td class="muted">{note}</td>
</tr>"""
        )

    sha_str = " · ".join(f"<code>{esc(k)}</code> <code>{esc(v[:10])}…</code>" for k, v in run["sha256"].items())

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
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 16px/1.66 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", sans-serif;
    font-variant-numeric: tabular-nums;
  }}
  main {{ max-width: 1120px; margin: auto; padding: clamp(20px, 4vw, 40px) clamp(14px, 3.5vw, 28px) 64px; }}
  header {{ border-bottom: 1.5px solid var(--ink); padding-bottom: 16px; margin-bottom: 20px; }}
  .eyebrow {{ font-size: 12.5px; font-weight: 700; letter-spacing: 0.08em; color: #334155; }}
  h1 {{ font-size: clamp(23px, 3.2vw, 35px); line-height: 1.24; margin: 6px 0 8px; }}
  .subtitle {{ color: var(--muted); margin: 0 0 12px; font-size: 15.5px; }}
  .brief-box {{ background: var(--surface); border-left: 3.5px solid var(--blue); padding: 12px 15px; font-size: 14.5px; }}
  .brief-box ul {{ margin: 8px 0 0; padding-left: 18px; color: var(--muted); font-size: 14px; }}
  .scope {{ margin: 10px 0 0; font-size: 13.5px; color: var(--muted); }}
  section {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid var(--rule); }}
  h2 {{ font-size: clamp(18px, 2.2vw, 23px); margin: 0 0 6px; }}
  h3 {{ font-size: 16px; margin: 0 0 6px; }}
  .sec-sub {{ color: var(--muted); font-size: 14px; margin: 0 0 12px; }}
  code {{ font-family: ui-monospace, "JetBrains Mono", Menlo, monospace; font-size: 0.88em; background: #f1f5f9; padding: 1px 5px; border-radius: 4px; overflow-wrap: anywhere; }}
  table code {{ white-space: nowrap; overflow-wrap: normal; }}
  .kpi-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 16px 0; }}
  .kpi {{ border: 1px solid var(--rule); border-top: 3px solid var(--blue); padding: 10px 12px; }}
  .kpi.ok {{ border-top-color: var(--ok); }}
  .kpi.warn {{ border-top-color: var(--warm); }}
  .kpi .val {{ font-size: 22px; font-weight: 700; line-height: 1.2; }}
  .kpi .lbl {{ font-size: 12.5px; color: var(--muted); }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; min-width: 580px; }}
  th, td {{ padding: 9px 11px; border-bottom: 1px solid var(--rule); text-align: left; vertical-align: middle; }}
  th {{ background: var(--surface); color: var(--muted); font-size: 12.5px; font-weight: 600; white-space: nowrap; }}
  tr:last-child td {{ border-bottom: none; }}
  td.num {{ white-space: nowrap; font-family: ui-monospace, Menlo, monospace; font-size: 13px; }}
  .pill {{ display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 99px; white-space: nowrap; }}
  .pill.ok {{ background: #ecfdf5; color: var(--ok); border: 1px solid #a7f3d0; }}
  .pill.bad {{ background: #fef3f2; color: var(--bad); border: 1px solid #fecaca; }}
  .pill.warn {{ background: #fff7ed; color: var(--warm); border: 1px solid #fed7aa; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  .ms-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 12px; }}
  .ms-card {{ border: 1px solid var(--rule); border-top: 3px solid #334155; border-radius: 6px; padding: 12px 14px; }}
  .ms-head {{ display: flex; flex-direction: column; gap: 2px; font-size: 14.5px; }}
  .ms-card p {{ margin: 6px 0 8px; font-size: 14px; color: var(--muted); }}
  .sandbox {{ border: 1px solid var(--rule); border-radius: 8px; padding: 14px; background: #fff; }}
  .sandbox svg {{ width: 100%; height: auto; display: block; }}
  .ctrl-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); gap: 10px 18px; margin-bottom: 12px; }}
  .ctrl label {{ display: flex; justify-content: space-between; font-size: 13.5px; font-weight: 600; margin-bottom: 4px; }}
  .ctrl input[type="range"] {{ width: 100%; accent-color: var(--blue); }}
  .readout {{ display: flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 10px; padding: 8px 12px; background: var(--surface); border-radius: 6px; font-size: 13.5px; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 12px; font-size: 12.5px; color: var(--muted); margin-top: 6px; }}
  .sw {{ display: inline-block; width: 16px; border-top: 2.5px solid #94a3b8; vertical-align: middle; margin-right: 4px; }}
  .adr-list {{ display: flex; flex-direction: column; gap: 12px; }}
  .adr-card {{ border: 1px solid var(--rule); border-left: 4px solid #334155; border-radius: 6px; padding: 12px 15px; }}
  .adr-ctx {{ margin: 0 0 10px; font-size: 14px; color: var(--muted); }}
  .adr-opts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 10px; }}
  .adr-opt {{ background: var(--surface); padding: 9px 11px; border-radius: 6px; font-size: 13.5px; }}
  .adr-pros {{ color: var(--ok); margin-top: 4px; }}
  .adr-cons {{ color: var(--warm); margin-top: 2px; }}
  .score-summary {{ margin-top: 10px; padding: 10px 14px; background: var(--surface); border-radius: 6px; font-size: 14px; display: flex; flex-wrap: wrap; gap: 8px 24px; }}
  .self-chk {{ display: inline-flex; align-items: center; gap: 5px; font-size: 13px; white-space: nowrap; cursor: pointer; }}
  .sha-foot {{ font-size: 12.5px; color: var(--muted); margin-top: 8px; overflow-wrap: anywhere; }}
  footer {{ margin-top: 38px; padding-top: 14px; border-top: 1px solid var(--rule); font-size: 13px; color: var(--muted); }}
</style>
<main>
  <header>
    <div class="eyebrow">AI for Education · 项目驱动学习工作台（Project-based Learning）</div>
    <h1>{esc(spec['title'])}</h1>
    <p class="subtitle">{esc(spec['subtitle'])}</p>
    <div class="brief-box">
      <div><strong>工程任务：</strong>{esc(spec['brief'])}</div>
      <ul>{constraints_html}</ul>
    </div>
    <p class="scope"><strong>边界说明：</strong>{esc(spec['scope_note'])}</p>
  </header>

  <div class="kpi-strip">
    <div class="kpi"><div class="val">{sum(c['passed'] for c in st['checks'])}/{len(st['checks'])}</div><div class="lbl">Starter 基线通过（非平凡）</div></div>
    <div class="kpi ok"><div class="val">{sum(c['passed'] for c in rf['checks'])}/{len(rf['checks'])}</div><div class="lbl">Reference 验收通过</div></div>
    <div class="kpi ok"><div class="val">{auto_max} 分</div><div class="lbl">自动测试权重上限</div></div>
    <div class="kpi warn"><div class="val">{manual_max} 分</div><div class="lbl">文档自评权重上限</div></div>
  </div>

  <section id="milestones">
    <h2>1. 里程碑依赖与交付清单</h2>
    <div class="ms-grid">{ms_html}</div>
  </section>

  <section id="acceptance">
    <h2>2. Starter vs Reference 实测验收对拍</h2>
    <p class="sec-sub">构建前已由 <code>validate_project.py</code> 真实运行 <code>acceptance.py</code>，确保起点代码存在核心缺口而参考解全过。</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th>里程碑 / ID</th><th>验收指标</th><th>目标阈值</th><th>Starter（MA）</th><th>Reference（Median+EMA）</th></tr></thead>
        <tbody>{''.join(check_rows)}</tbody>
      </table>
    </div>
    <p class="sha-foot">源码指纹：{sha_str}</p>
  </section>

  <section id="sandbox">
    <h2>3. 信号权衡交互沙盒（浏览器实时对比）</h2>
    <p class="sec-sub">调节 EMA 平滑系数 α 与 MAD 门控倍数 k，亲眼查看平稳段噪声抑制与阶跃响应延迟之间的工程权衡。</p>
    <div class="sandbox">
      <div class="ctrl-grid">
        <div class="ctrl">
          <label for="sl-alpha"><span>EMA 系数 α（越大响应越快）</span><span id="val-alpha">0.62</span></label>
          <input id="sl-alpha" type="range" min="0.15" max="0.95" step="0.01" value="0.62" />
        </div>
        <div class="ctrl">
          <label for="sl-k"><span>MAD 尖峰门控阈值 kσ</span><span id="val-k">3.5</span></label>
          <input id="sl-k" type="range" min="1.5" max="12.0" step="0.1" value="3.5" />
        </div>
      </div>
      <svg id="svg-sig" viewBox="0 0 760 292" role="img" aria-label="原始传感信号、Starter 与当前参数滤波输出对比"></svg>
      <div class="legend">
        <span><i class="sw" style="border-top-color:#94a3b8"></i>原始含噪信号（含 ±12 尖峰）</span>
        <span><i class="sw" style="border-top-color:#c2410c; border-top-style:dashed"></i>Starter 移动平均（W=7）</span>
        <span><i class="sw" style="border-top-color:#175cd3"></i>当前 Median+EMA 参数</span>
        <span><i class="sw" style="border-top-color:#087f5b; border-top-style:dotted"></i>真实无噪信号</span>
      </div>
      <div class="readout" id="sig-readout" aria-live="polite"></div>
    </div>
  </section>

  <section id="adrs">
    <h2>4. 架构权衡决策（ADR）</h2>
    <div class="adr-list">{''.join(adr_html)}</div>
  </section>

  <section id="rubric">
    <h2>5. 评分量规（自动核验 vs 文档自评严格分离）</h2>
    <p class="sec-sub">总权重 100 分。勾选右侧文档自评项不会改动左侧自动测试核验分。</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th>评分项</th><th>权重</th><th>证据来源</th><th>核验状态</th><th>关联检查 / 备注</th></tr></thead>
        <tbody>{''.join(rubric_rows)}</tbody>
      </table>
    </div>
    <div class="score-summary" id="score-summary"></div>
  </section>

  <footer>
    本工作台为严格离线自包含 HTML（零外部资源请求）。自动核验分来自构建时执行的 <code>acceptance.py</code>，不代表真实工业部署可靠性。
  </footer>
</main>
<script>
(() => {{
  const DATA = {payload};
  const RAW = DATA.signal.raw;
  const CLEAN = DATA.signal.clean;
  const SPIKES = DATA.signal.spike_indices;
  const STEP_IDX = DATA.signal.step_index;
  const ST_TRACE = DATA.starter.trace;
  const NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  function med(arr) {{
    const s = [...arr].sort((a, b) => a - b);
    const mid = Math.floor(s.length / 2);
    return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
  }}

  function runRobust(alpha, kSigma) {{
    const hist = [];
    const out = [];
    let ema = null;
    let flagged = 0;
    for (const x of RAW) {{
      hist.push(x);
      if (hist.length > 5) hist.shift();
      let cleaned = x;
      if (hist.length >= 3) {{
        const m = med(hist);
        const mad = med(hist.map((v) => Math.abs(v - m)));
        const sigma = Math.max(1.4826 * mad, 0.35);
        if (Math.abs(x - m) > kSigma * sigma) {{
          cleaned = m;
          flagged++;
        }}
      }}
      ema = ema === null ? cleaned : alpha * cleaned + (1 - alpha) * ema;
      out.push(ema);
    }}
    return {{ out, flagged }};
  }}

  function renderSignal() {{
    const alpha = parseFloat(document.getElementById("sl-alpha").value);
    const kSigma = parseFloat(document.getElementById("sl-k").value);
    document.getElementById("val-alpha").textContent = alpha.toFixed(2);
    document.getElementById("val-k").textContent = kSigma.toFixed(1);

    const {{ out, flagged }} = runRobust(alpha, kSigma);
    const svg = document.getElementById("svg-sig");
    svg.innerHTML = "";
    const m = {{ l: 42, r: 16, t: 16, b: 48 }};
    const w = 760 - m.l - m.r, h = 292 - m.t - m.b;
    const yMin = -13.5, yMax = 14.5;
    const sx = (i) => m.l + (i / (RAW.length - 1)) * w;
    const sy = (v) => m.t + ((yMax - Math.max(yMin, Math.min(yMax, v))) / (yMax - yMin)) * h;

    svg.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));
    [-10, 0, 5, 10].forEach((yv) => {{
      svg.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: sy(yv), y2: sy(yv), stroke: "#e5eaf1" }}));
      svg.appendChild(el("text", {{ x: m.l - 6, y: sy(yv) + 4, "font-size": 10.5, fill: "#525866", "text-anchor": "end" }}, String(yv)));
    }});
    [0, 20, 40, 60, 80, 99].forEach((iv) => {{
      svg.appendChild(el("text", {{ x: sx(iv), y: m.t + h + 17, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }}, String(iv)));
    }});
    const pts = (arr) => arr.map((v, i) => `${{sx(i).toFixed(1)}},${{sy(v).toFixed(1)}}`).join(" ");
    svg.appendChild(el("polyline", {{ points: pts(CLEAN), fill: "none", stroke: "#087f5b", "stroke-width": 1.6, "stroke-dasharray": "2,3" }}));
    svg.appendChild(el("polyline", {{ points: pts(RAW), fill: "none", stroke: "#94a3b8", "stroke-width": 1.2 }}));
    svg.appendChild(el("polyline", {{ points: pts(ST_TRACE), fill: "none", stroke: "#c2410c", "stroke-width": 1.7, "stroke-dasharray": "5,3" }}));
    svg.appendChild(el("polyline", {{ points: pts(out), fill: "none", stroke: "#175cd3", "stroke-width": 2.3 }}));
    svg.appendChild(el("text", {{ x: m.l + w / 2, y: 282, "font-size": 11, fill: "#334155", "text-anchor": "middle" }}, "采样点 t（尖峰位于 t = 20, 42, 82；真实阶跃位于 t = 60）"));

    // Metrics
    const spikeSet = new Set(SPIKES);
    let sq = 0, cnt = 0;
    for (let i = 10; i <= 55; i++) {{
      if (spikeSet.has(i)) continue;
      sq += Math.pow(out[i] - CLEAN[i], 2);
      cnt++;
    }}
    const rmse = Math.sqrt(sq / cnt);
    const spRes = Math.max(...SPIKES.map((i) => Math.abs(out[i] - CLEAN[i])));
    let rise = 99;
    for (let k = STEP_IDX; k < CLEAN.length; k++) {{
      if (out[k] >= 9.0) {{ rise = k - STEP_IDX + 1; break; }}
    }}
    const ro = document.getElementById("sig-readout");
    ro.innerHTML = "";
    [
      `当前平稳 RMSE：${{rmse.toFixed(3)}}（阈值 < 0.35）`,
      `尖峰最大残差：${{spRes.toFixed(3)}}（阈值 < 0.90）`,
      `阶跃 90% 延迟：${{rise}} 点（阈值 ≤ 5）`,
      `拦截异常点数：${{flagged}}`,
    ].forEach((txt) => {{
      const sp = document.createElement("span");
      sp.textContent = txt;
      ro.appendChild(sp);
    }});
  }}

  document.getElementById("sl-alpha").addEventListener("input", renderSignal);
  document.getElementById("sl-k").addEventListener("input", renderSignal);
  renderSignal();

  function updateScore() {{
    let selfPts = 0;
    document.querySelectorAll(".rub-self:checked").forEach((el) => {{ selfPts += parseInt(el.dataset.w, 10); }});
    document.getElementById("score-summary").innerHTML = `<span><strong>Reference 自动测试核验分：</strong>{auto_max} / {auto_max}</span><span><strong>文档自评分（独立统计）：</strong>${{selfPts}} / {manual_max}</span>`;
  }}
  document.querySelectorAll(".rub-self").forEach((el) => el.addEventListener("change", updateScore));
  updateScore();
}})();
</script>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    out_html = build_pbl_html(args.project)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
