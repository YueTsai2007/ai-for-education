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
    starter_label = str(spec.get("starter_label", "Starter"))
    reference_label = str(spec.get("reference_label", "Reference"))
    sb_cfg = spec.get("sandbox") if isinstance(spec.get("sandbox"), dict) else {}
    widget_js = ""
    if sb_cfg.get("widget_script"):
        wpath = (project_path.parent.resolve() / Path(str(sb_cfg["widget_script"]))).resolve()
        widget_js = wpath.read_text(encoding="utf-8").replace("</script", "<\\/script")
    sb_title = str(sb_cfg.get("title", "验收对比视图（Starter vs Reference）"))
    sb_subtitle = str(sb_cfg.get("subtitle", "由构建阶段执行 acceptance.py 得到的各项检查通过情况与关键指标对比。"))
    payload = json.dumps(
        {
            "signal": run["signal"],
            "starter": st,
            "reference": rf,
            "starter_label": starter_label,
            "reference_label": reference_label,
            "has_custom_sandbox": bool(widget_js),
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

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
    <h2>2. {esc(starter_label)} vs {esc(reference_label)} 实测验收对拍</h2>
    <p class="sec-sub">构建前已由 <code>validate_project.py</code> 真实运行 <code>acceptance.py</code>，确保起点代码存在核心缺口而参考解全过。</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th>里程碑 / ID</th><th>验收指标</th><th>目标阈值</th><th>{esc(starter_label)}</th><th>{esc(reference_label)}</th></tr></thead>
        <tbody>{''.join(check_rows)}</tbody>
      </table>
    </div>
    <p class="sha-foot">源码指纹：{sha_str}</p>
  </section>

  <section id="sandbox">
    <h2>3. {esc(sb_title)}</h2>
    <p class="sec-sub">{esc(sb_subtitle)}</p>
    <div class="sandbox" id="sandbox-root"></div>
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
{f'<script>{widget_js}</script>' if widget_js else ''}
<script>
(() => {{
  const DATA = {payload};
  const NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  const sbRoot = document.getElementById("sandbox-root");
  if (DATA.has_custom_sandbox && typeof window.PBL_SANDBOX_MOUNT === "function") {{
    window.PBL_SANDBOX_MOUNT(sbRoot, DATA);
  }} else {{
    const stChecks = DATA.starter.checks || [];
    const rfChecks = DATA.reference.checks || [];
    const stMap = Object.fromEntries(stChecks.map((c) => [c.id, c]));
    const rowH = 38, topPad = 40, botPad = 18;
    const svgH = topPad + rfChecks.length * rowH + botPad;
    const svg = el("svg", {{ id: "svg-pbl-generic", viewBox: `0 0 760 ${{svgH}}`, role: "img", "aria-label": "Starter 与 Reference 验收通过对比图" }});
    svg.appendChild(el("text", {{ x: 16, y: 24, "font-size": 12, fill: "#525866", "font-weight": 700 }}, "验收检查项"));
    svg.appendChild(el("text", {{ x: 430, y: 24, "font-size": 12, fill: "#c2410c", "font-weight": 700, "text-anchor": "middle" }}, DATA.starter_label));
    svg.appendChild(el("text", {{ x: 630, y: 24, "font-size": 12, fill: "#087f5b", "font-weight": 700, "text-anchor": "middle" }}, DATA.reference_label));
    rfChecks.forEach((rc, i) => {{
      const sc = stMap[rc.id] || {{ passed: false, value: "-" }};
      const y = topPad + i * rowH;
      svg.appendChild(el("rect", {{ x: 10, y, width: 740, height: rowH - 6, rx: 5, fill: "#fafcff", stroke: "#e5eaf1" }}));
      svg.appendChild(el("text", {{ x: 20, y: y + 20, "font-size": 12.2, fill: "#111827", "font-weight": 600 }}, `${{rc.milestone}} · ${{rc.label}}`));
      svg.appendChild(el("rect", {{ x: 350, y: y + 6, width: 160, height: 20, rx: 10, fill: sc.passed ? "#ecfdf5" : "#fef3f2", stroke: sc.passed ? "#a7f3d0" : "#fecaca" }}));
      svg.appendChild(el("text", {{ x: 430, y: y + 20, "font-size": 11.5, fill: sc.passed ? "#087f5b" : "#b42318", "font-weight": 700, "text-anchor": "middle" }}, `${{sc.passed ? "通过" : "未过"}} (${{sc.value}})`));
      svg.appendChild(el("rect", {{ x: 550, y: y + 6, width: 160, height: 20, rx: 10, fill: rc.passed ? "#ecfdf5" : "#fef3f2", stroke: rc.passed ? "#a7f3d0" : "#fecaca" }}));
      svg.appendChild(el("text", {{ x: 630, y: y + 20, "font-size": 11.5, fill: rc.passed ? "#087f5b" : "#b42318", "font-weight": 700, "text-anchor": "middle" }}, `${{rc.passed ? "通过" : "未过"}} (${{rc.value}})`));
    }});
    sbRoot.appendChild(svg);
    const ro = document.createElement("div");
    ro.className = "readout";
    const sPass = stChecks.filter((c) => c.passed).length;
    const rPass = rfChecks.filter((c) => c.passed).length;
    ro.textContent = `自动汇总：${{DATA.starter_label}} 通过 ${{sPass}}/${{stChecks.length}} 项，${{DATA.reference_label}} 通过 ${{rPass}}/${{rfChecks.length}} 项。`;
    sbRoot.appendChild(ro);
  }}

  function updateScore() {{
    let selfPts = 0;
    document.querySelectorAll(".rub-self:checked").forEach((el) => {{ selfPts += parseInt(el.dataset.w, 10); }});
    document.getElementById("score-summary").innerHTML = `<span><strong>Reference 自动测试核验分（仅参考实现，不计入学生成绩）：</strong>{auto_max} / {auto_max}</span><span><strong>文档自评分（独立统计）：</strong>${{selfPts}} / {manual_max}</span>`;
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
