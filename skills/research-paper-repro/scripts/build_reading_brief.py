"""Build a standalone offline interactive research-paper reading brief HTML after running verify_repro."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from verify_repro import validate_study  # noqa: E402


def _fmt_num(val: object) -> str:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return str(val)
    if val == 0:
        return "0"
    if abs(val) >= 1e5 or abs(val) < 1e-3:
        return f"{val:.4e}"
    return f"{val:.6g}"


def _build_check_rows(entries: list[dict], runs: dict[str, dict], is_cx: bool) -> list[dict]:
    rows = []
    for entry in entries:
        eid = entry["id"]
        run = runs.get(eid, {})
        metrics = run.get("output", {}).get("metrics", {})
        for chk in entry.get("checks", []):
            metric = chk["metric"]
            kind = chk["kind"]
            actual = metrics.get(metric)
            if kind == "match":
                exp_txt = f"{_fmt_num(chk['expected'])} ± {_fmt_num(chk.get('tolerance', 1e-6))}"
            elif kind == "bound_lt":
                exp_txt = f"< {_fmt_num(chk['threshold'])}"
            else:
                exp_txt = f"> {_fmt_num(chk['threshold'])}"
            rows.append(
                {
                    "entry_id": eid,
                    "entry_title": entry.get("title", eid),
                    "kind_tag": "反例" if is_cx else "主实验",
                    "metric": metric,
                    "expected": exp_txt,
                    "actual": _fmt_num(actual),
                    "note": chk.get("note", ""),
                    "sha_short": run.get("sha256", "")[:12],
                    "script": run.get("script", ""),
                }
            )
    return rows


def build_brief_html(study_path: Path) -> str:
    study = json.loads(study_path.read_text(encoding="utf-8"))
    res = validate_study(study, study_path.parent, run_code=True)
    if res["errors"]:
        raise ValueError("Refusing to build unverified study: " + "; ".join(res["errors"]))

    runs = res["runs"]
    if (study.get("interactive_lab") or {}).get("layout") == "evidence-first":
        from evidence_spread import render
        return render(study, study_path, runs)
    check_rows = _build_check_rows(study["experiments"], runs, is_cx=False) + _build_check_rows(
        study["counterexamples"], runs, is_cx=True
    )

    repro_count = sum(1 for c in study["claims"] if c["status"] == "reproduced")
    gap_count = sum(1 for c in study["claims"] if c["status"] == "gap")
    claimed_only_count = sum(1 for c in study["claims"] if c["status"] == "claimed_only")

    first_run = next(iter(runs.values()))
    sha_summary = [
        {"script": info["script"], "sha256": info["sha256"]}
        for _, info in sorted({v["script"]: v for v in runs.values()}.items())
    ]

    scope_labels = study.get("scope_labels", {}) if isinstance(study.get("scope_labels"), dict) else {}
    scopes_seen: list[str] = []
    for sym in study["symbols"]:
        sc = str(sym.get("scope", "general"))
        if sc not in scopes_seen:
            scopes_seen.append(sc)
    sym_chips_html = '<button type="button" data-scope="all" class="active">全部</button>' + "".join(
        f'<button type="button" data-scope="{html.escape(sc)}">{html.escape(str(scope_labels.get(sc, sc)))}</button>'
        for sc in scopes_seen
    )

    lab_cfg = study.get("interactive_lab") if isinstance(study.get("interactive_lab"), dict) else {}
    widget_js = ""
    if lab_cfg.get("widget_script"):
        wpath = (study_path.parent.resolve() / Path(str(lab_cfg["widget_script"]))).resolve()
        widget_js = wpath.read_text(encoding="utf-8").replace("</script", "<\\/script")
    lab_title = str(lab_cfg.get("title", "实验轨迹与输出对比"))
    lab_subtitle = str(lab_cfg.get("subtitle", "由构建阶段运行复现脚本产出的真实轨迹数据直接绘制，支持图例显示切换。"))
    has_traces = bool(first_run["output"].get("traces"))

    payload_obj = {
        "study_id": study.get("id", "study"),
        "symbols": study["symbols"],
        "comprehension_checks": study["comprehension_checks"],
        "traces": first_run["output"].get("traces", {}),
        "metrics": first_run["output"].get("metrics", {}),
        "sha_summary": sha_summary,
        "has_custom_lab": bool(widget_js),
    }
    payload_json = json.dumps(payload_obj, ensure_ascii=False).replace("</", "<\\/")

    paper = study["paper"]
    title = html.escape(study["title"])

    def esc(s: object) -> str:
        return html.escape(str(s))

    lab_section_html = ""
    if widget_js or has_traces:
        lab_section_html = f"""  <section id="lab">
    <h2>5. {esc(lab_title)}</h2>
    <p class="sec-sub">{esc(lab_subtitle)}</p>
    <div class="lab-shell" id="lab-root"></div>
  </section>"""

    claim_cards_html = []
    status_labels = {
        "reproduced": "已运行复现",
        "gap": "未复现缺口 (gap)",
        "claimed_only": "仅论文声明",
    }
    for cl in study["claims"]:
        st = cl["status"]
        assumps = "".join(f"<li>{esc(a)}</li>" for a in cl.get("assumptions", []))
        extra = ""
        if st == "reproduced":
            refs = ", ".join(f"<code>{esc(r)}</code>" for r in cl.get("experiments", []))
            label = "反例实测" if cl.get("evidence_kind") == "counterexample" else "关联实测"
            extra = f'<p class="claim-meta">{label}：{refs}</p>'
        elif st == "gap":
            extra = f'<p class="gap-reason"><strong>缺口说明：</strong>{esc(cl.get("gap_reason", ""))}</p>'
        claim_cards_html.append(
            f"""<article class="claim-card status-{st}">
  <div class="claim-head">
    <span class="badge {st}">{status_labels[st]}</span>
    <span class="locator">{esc(cl['paper_locator'])}</span>
  </div>
  <p class="claim-stmt">{esc(cl['statement'])}</p>
  <ul class="assump-list">{assumps}</ul>
  {extra}
</article>"""
        )

    eq_html = []
    for eq in study.get("equations", []):
        eq_html.append(
            f"""<div class="eq-item">
  <div class="eq-head">
    <strong>{esc(eq['label'])}</strong>
    <span class="locator">{esc(eq['paper_locator'])}</span>
  </div>
  <div class="eq">{eq['mathml']}</div>
  <p class="eq-note">{esc(eq.get('note', ''))}</p>
</div>"""
        )

    check_rows_html = []
    for r in check_rows:
        tag_cls = "cx" if r["kind_tag"] == "反例" else "exp"
        check_rows_html.append(
            f"""<tr>
  <td><span class="kind-tag {tag_cls}">{esc(r['kind_tag'])}</span> <code>{esc(r['metric'])}</code></td>
  <td class="num">{esc(r['expected'])}</td>
  <td class="num"><strong>{esc(r['actual'])}</strong></td>
  <td><span class="pass-dot">通过</span></td>
  <td class="note-cell">{esc(r['note'])}</td>
</tr>"""
        )

    cx_html = []
    for cx in study["counterexamples"]:
        cx_html.append(
            f"""<div class="cx-card">
  <div class="claim-head">
    <span class="badge cx">超界反例</span>
    <code>{esc(cx['id'])}</code>
  </div>
  <h3>{esc(cx['title'])}</h3>
  <p><strong>打破的假设：</strong>{esc(cx['violated_assumption'])}</p>
  <p><strong>实测启示：</strong>{esc(cx.get('takeaway', ''))}</p>
</div>"""
        )

    sha_lines = " · ".join(
        f"<code>{esc(s['script'])}</code> SHA-256 <code>{esc(s['sha256'][:12])}…</code>"
        for s in sha_summary
    )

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
    font: 16px/1.68 system-ui, "Source Han Sans SC", "Noto Sans CJK SC", "PingFang SC", sans-serif;
    font-variant-numeric: tabular-nums;
  }}
  main {{
    max-width: 1080px;
    margin: auto;
    padding: clamp(20px, 4vw, 44px) clamp(14px, 3.5vw, 32px) 64px;
  }}
  header {{
    border-bottom: 1.5px solid var(--ink);
    padding-bottom: 18px;
    margin-bottom: 22px;
  }}
  .eyebrow {{
    font-size: 12.5px;
    font-weight: 700;
    letter-spacing: 0.09em;
    color: var(--blue);
    text-transform: uppercase;
  }}
  h1 {{
    font-size: clamp(24px, 3.4vw, 38px);
    line-height: 1.22;
    margin: 8px 0 8px;
    letter-spacing: -0.01em;
  }}
  .subtitle {{
    color: var(--muted);
    font-size: 16px;
    margin: 0 0 12px;
  }}
  .paper-meta {{
    background: var(--surface);
    border-left: 3px solid var(--blue);
    padding: 10px 14px;
    font-size: 14px;
    color: var(--ink);
    line-height: 1.6;
  }}
  .paper-meta div + div {{ margin-top: 3px; }}
  .scope-note {{
    margin-top: 10px;
    font-size: 13.5px;
    color: var(--muted);
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px;
    margin: 18px 0 28px;
  }}
  .kpi {{
    border: 1px solid var(--rule);
    border-top: 3px solid var(--blue);
    padding: 10px 12px;
    background: var(--bg);
  }}
  .kpi.gap {{ border-top-color: var(--warm); }}
  .kpi.ok {{ border-top-color: var(--ok); }}
  .kpi .val {{ font-size: 24px; font-weight: 700; line-height: 1.2; }}
  .kpi .lbl {{ font-size: 12.5px; color: var(--muted); margin-top: 2px; }}
  section {{
    margin-top: 34px;
    padding-top: 22px;
    border-top: 1px solid var(--rule);
  }}
  h2 {{
    font-size: clamp(19px, 2.2vw, 24px);
    margin: 0 0 6px;
    line-height: 1.3;
  }}
  .sec-sub {{
    font-size: 14.5px;
    color: var(--muted);
    margin: 0 0 16px;
  }}
  h3 {{ font-size: 17px; margin: 6px 0 8px; }}
  code {{
    font-family: ui-monospace, "JetBrains Mono", Menlo, Consolas, monospace;
    font-size: 0.9em;
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 4px;
    overflow-wrap: anywhere;
  }}
  table code {{
    white-space: nowrap;
    overflow-wrap: normal;
  }}
  .claim-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
    gap: 14px;
  }}
  .claim-card {{
    border: 1px solid var(--rule);
    border-left: 4px solid var(--ok);
    padding: 14px 16px;
    background: var(--bg);
  }}
  .claim-card.status-gap {{ border-left-color: var(--warm); background: #fffbf7; }}
  .claim-card.status-claimed_only {{ border-left-color: var(--muted); }}
  .claim-head {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
  }}
  .badge {{
    display: inline-block;
    font-size: 12px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 99px;
    border: 1px solid currentColor;
  }}
  .badge.reproduced {{ color: var(--ok); background: #ecfdf5; }}
  .badge.gap {{ color: var(--warm); background: #fff7ed; }}
  .badge.claimed_only {{ color: var(--muted); background: var(--surface); }}
  .badge.cx {{ color: var(--bad); background: #fef3f2; }}
  .locator {{ font-size: 12.5px; color: var(--muted); }}
  .claim-stmt {{ margin: 0 0 8px; font-weight: 500; }}
  .assump-list {{ margin: 0 0 8px; padding-left: 18px; font-size: 14px; color: var(--muted); }}
  .claim-meta, .gap-reason {{ margin: 0; font-size: 13.5px; }}
  .gap-reason {{ color: #9a3412; }}
  .filter-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
    align-items: center;
  }}
  .filter-bar input[type="search"] {{
    font: inherit;
    font-size: 14.5px;
    padding: 7px 10px;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    min-height: 40px;
    flex: 1 1 200px;
    max-width: 320px;
  }}
  .chip-group {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  button {{
    font: inherit;
    font-size: 13.5px;
    cursor: pointer;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background: var(--bg);
    color: var(--ink);
    min-height: 38px;
    padding: 5px 11px;
  }}
  button:hover {{ background: var(--paper); border-color: var(--blue); }}
  button.active {{ background: var(--blue); border-color: var(--blue); color: #fff; font-weight: 600; }}
  button:focus-visible, input:focus-visible {{ outline: 3px solid var(--warm); outline-offset: 2px; }}
  .table-wrap {{
    overflow-x: auto;
    border: 1px solid var(--rule);
    border-radius: 6px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 14.5px;
    min-width: 560px;
  }}
  th, td {{
    padding: 9px 12px;
    border-bottom: 1px solid var(--rule);
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: var(--surface);
    font-weight: 600;
    font-size: 13px;
    color: var(--muted);
    white-space: nowrap;
  }}
  tr:last-child td {{ border-bottom: none; }}
  td.num {{ font-family: ui-monospace, "JetBrains Mono", Menlo, monospace; white-space: nowrap; font-size: 13.5px; }}
  .kind-tag {{
    display: inline-block;
    font-size: 11.5px;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 4px;
    margin-right: 4px;
  }}
  .kind-tag.exp {{ background: var(--paper); color: var(--blue); }}
  .kind-tag.cx {{ background: #fef3f2; color: var(--bad); }}
  .pass-dot {{ color: var(--ok); font-weight: 700; white-space: nowrap; }}
  .note-cell {{ color: var(--muted); font-size: 13.5px; }}
  .eq-list {{ display: flex; flex-direction: column; gap: 12px; }}
  .eq-item {{
    border: 1px solid var(--rule);
    border-radius: 6px;
    padding: 12px 16px;
    background: var(--bg);
  }}
  .eq-head {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 6px;
    font-size: 14px;
    margin-bottom: 6px;
  }}
  .eq {{
    overflow-x: auto;
    padding: 8px 4px;
    text-align: center;
    background: var(--surface);
    border-radius: 4px;
  }}
  .eq math {{
    width: fit-content;
    margin: 0 auto;
    font-size: 1.08em;
    font-family: "STIX Two Math", "Latin Modern Math", "Cambria Math", "DejaVu Math TeX Gyre", serif;
  }}
  .eq-note {{ margin: 8px 0 0; font-size: 14px; color: var(--muted); }}
  .sha-foot {{ margin-top: 10px; font-size: 13px; color: var(--muted); overflow-wrap: anywhere; }}
  .lab-shell {{
    border: 1px solid var(--rule);
    border-radius: 8px;
    padding: clamp(14px, 2.5vw, 22px);
    background: var(--bg);
  }}
  .preset-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }}
  .slider-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
    gap: 14px;
    margin-bottom: 12px;
  }}
  .ctrl label {{
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 4px;
  }}
  .ctrl input[type="range"] {{ width: 100%; accent-color: var(--blue); min-height: 28px; }}
  .stability-banner {{
    padding: 9px 12px;
    border-radius: 6px;
    font-size: 14px;
    margin-bottom: 14px;
    border-left: 4px solid var(--ok);
    background: #ecfdf5;
    color: #065f46;
  }}
  .stability-banner.divergent {{
    border-left-color: var(--bad);
    background: #fef3f2;
    color: var(--bad);
    font-weight: 600;
  }}
  .plot-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
    gap: 16px;
    align-items: start;
  }}
  .plot-box {{
    border: 1px solid var(--rule);
    border-radius: 6px;
    padding: 10px 10px 8px;
    background: var(--bg);
  }}
  .plot-title {{
    font-size: 13.5px;
    font-weight: 600;
    margin: 0 0 6px;
    color: var(--ink);
  }}
  .plot-box svg {{ width: 100%; height: auto; display: block; }}
  .legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    font-size: 12.5px;
    color: var(--muted);
    margin-top: 6px;
  }}
  .leg-item {{ display: inline-flex; align-items: center; gap: 5px; }}
  .leg-swatch {{ width: 16px; height: 0; border-top: 2.5px solid var(--ink); display: inline-block; }}
  .leg-swatch.gd {{ border-top-color: var(--blue); border-top-style: dashed; }}
  .leg-swatch.hb {{ border-top-color: var(--warm); border-top-style: dashed; }}
  .leg-swatch.cur-bad {{ border-top-color: var(--bad); }}
  .readout-bar {{
    margin-top: 12px;
    padding: 8px 12px;
    background: var(--surface);
    border-radius: 6px;
    font-size: 13.5px;
    display: flex;
    flex-wrap: wrap;
    gap: 10px 18px;
    color: var(--ink);
  }}
  .cx-card {{
    border: 1px solid #fecaca;
    border-left: 4px solid var(--bad);
    background: #fef8f8;
    padding: 14px 16px;
    border-radius: 6px;
  }}
  .cx-card p {{ margin: 6px 0 0; font-size: 14.5px; }}
  .quiz-list {{ display: flex; flex-direction: column; gap: 16px; }}
  .quiz-item {{
    border: 1px solid var(--rule);
    border-radius: 8px;
    padding: 14px 16px;
    background: var(--bg);
  }}
  .quiz-q {{ margin: 0 0 10px; font-weight: 600; }}
  .quiz-opts {{ display: flex; flex-direction: column; gap: 8px; }}
  .quiz-opts button {{ text-align: left; padding: 8px 12px; min-height: 42px; }}
  .quiz-opts button.correct {{ border-color: var(--ok); background: #ecfdf5; color: #065f46; font-weight: 600; }}
  .quiz-opts button.wrong {{ border-color: var(--bad); background: #fef3f2; color: var(--bad); }}
  .quiz-fb {{
    margin-top: 10px;
    padding: 9px 12px;
    border-radius: 6px;
    font-size: 14px;
    background: var(--surface);
    border-left: 3px solid var(--muted);
  }}
  .quiz-fb.ok {{ border-left-color: var(--ok); background: #ecfdf5; color: #065f46; }}
  .quiz-fb.bad {{ border-left-color: var(--bad); background: #fef3f2; color: var(--bad); }}
  footer {{
    margin-top: 40px;
    padding-top: 16px;
    border-top: 1px solid var(--rule);
    font-size: 13px;
    color: var(--muted);
  }}
  @media (max-width: 480px) {{
    body {{ font-size: 15.5px; }}
    .eq math {{ font-size: 0.9em; }}
    table {{ min-width: 480px; font-size: 13.5px; }}
  }}
</style>
<main>
  <header>
    <div class="eyebrow">AI for Education · 科研论文精读与复现简报</div>
    <h1>{title}</h1>
    <p class="subtitle">{esc(study.get('subtitle', ''))}</p>
    <div class="paper-meta">
      <div><strong>原论文：</strong>{esc(paper['title'])} — {esc(paper['authors'])}（{esc(paper['venue_year'])}）</div>
      {f"<div><strong>直观参考：</strong>{esc(paper['companion_reference'])}</div>" if paper.get('companion_reference') else ''}
      <div><strong>测试设定：</strong>{esc(paper.get('problem_setting', ''))}</div>
    </div>
    <p class="scope-note"><strong>适用范围与诚实边界：</strong>{esc(study.get('scope_note', ''))}</p>
  </header>

  <div class="kpi-strip">
    <div class="kpi ok"><div class="val">{repro_count}</div><div class="lbl">已运行复现主张</div></div>
    <div class="kpi gap"><div class="val">{gap_count}</div><div class="lbl">诚实标记缺口 (gap)</div></div>
    <div class="kpi"><div class="val">{claimed_only_count}</div><div class="lbl">仅声明未验证</div></div>
    <div class="kpi ok"><div class="val">{len(check_rows)}/{len(check_rows)}</div><div class="lbl">数值断言通过</div></div>
  </div>

  <section id="claims">
    <h2>1. 核心主张、假设与未复现缺口</h2>
    <p class="sec-sub">区分哪些结论已被本地脚本实际核验，哪些因超出模型范围而诚实标为 <code>gap</code>。</p>
    <div class="claim-grid">
      {''.join(claim_cards_html)}
    </div>
  </section>

  <section id="equations">
    <h2>2. 关键公式与论文定位</h2>
    <p class="sec-sub">使用原生 MathML 离线排印，每条公式均标注对应论文位置与几何意义。</p>
    <div class="eq-list">
      {''.join(eq_html)}
    </div>
  </section>

  <section id="symbols">
    <h2>3. 符号词典</h2>
    <p class="sec-sub">支持按符号名、含义或类别快速检索，避免阅读推导时混淆曲率、步长与谱半径。</p>
    <div class="filter-bar">
      <input type="search" id="sym-search" placeholder="筛选符号或含义（如 α、曲率、稳定）" aria-label="筛选符号或含义" />
      <div class="chip-group" id="sym-chips" role="group" aria-label="符号类别">
        {sym_chips_html}
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>符号</th><th>物理/数学含义</th><th>单位</th><th>本案例取值</th></tr>
        </thead>
        <tbody id="sym-tbody"></tbody>
      </table>
    </div>
  </section>

  <section id="verification">
    <h2>4. 实测数值对拍（预期 vs 实际输出）</h2>
    <p class="sec-sub">构建本页面前已由 <code>verify_repro.py</code> 真实运行本地复现脚本并校验全部断言。</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>指标</th><th>预期 / 阈值</th><th>实测输出</th><th>状态</th><th>说明</th></tr>
        </thead>
        <tbody>
          {''.join(check_rows_html)}
        </tbody>
      </table>
    </div>
    <p class="sha-foot">运行脚本指纹：{sha_lines}</p>
  </section>

{lab_section_html}

  <section id="counterexamples">
    <h2>6. 关键反例剖析</h2>
    <p class="sec-sub">任何复现研究都至少应展示一个打破假设即失效的反例，以明确结论边界。</p>
    {''.join(cx_html)}
  </section>

  <section id="checks">
    <h2>7. 批判性精读自测</h2>
    <p class="sec-sub">注：答对自测题仅说明读懂了本简报中的结论与边界，不等同于已具备独立科研复现能力。</p>
    <div class="quiz-list" id="quiz-list"></div>
  </section>

  <footer>
    本页面为严格离线自包含 HTML（零外部字体、脚本或网络请求）。所有「实测数值对拍」与轨迹数据均来自构建时执行的本地 Python 复现脚本输出。
  </footer>
</main>
{f'<script>{widget_js}</script>' if widget_js else ''}
<script>
(() => {{
  const DATA = {payload_json};
  const NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs = {{}}, text = "") {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }}

  // 1. Symbol dictionary filter
  let symScope = "all";
  const symSearch = document.getElementById("sym-search");
  const symBody = document.getElementById("sym-tbody");
  function renderSymbols() {{
    const q = symSearch.value.trim().toLowerCase();
    const rows = DATA.symbols.filter((s) => {{
      if (symScope !== "all" && s.scope !== symScope) return false;
      if (!q) return true;
      return [s.symbol, s.meaning, s.unit, s.value_in_case].join(" ").toLowerCase().includes(q);
    }});
    symBody.innerHTML = "";
    if (!rows.length) {{
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 4;
      td.style.color = "#525866";
      td.textContent = "未找到匹配的符号。";
      tr.appendChild(td);
      symBody.appendChild(tr);
      return;
    }}
    for (const s of rows) {{
      const tr = document.createElement("tr");
      [s.symbol, s.meaning, s.unit, s.value_in_case].forEach((val, idx) => {{
        const td = document.createElement("td");
        if (idx === 0) {{
          const c = document.createElement("code");
          c.textContent = val;
          td.appendChild(c);
        }} else {{
          td.textContent = val;
        }}
        tr.appendChild(td);
      }});
      symBody.appendChild(tr);
    }}
  }}
  symSearch.addEventListener("input", renderSymbols);
  document.getElementById("sym-chips").addEventListener("click", (e) => {{
    const b = e.target.closest("button[data-scope]");
    if (!b) return;
    symScope = b.dataset.scope;
    document.querySelectorAll("#sym-chips button").forEach((x) => x.classList.toggle("active", x === b));
    renderSymbols();
  }});
  renderSymbols();

  // 2. Interactive lab plugin OR built-in generic multi-series trace plot
  const labRoot = document.getElementById("lab-root");
  if (labRoot) {{
    if (DATA.has_custom_lab && typeof window.PAPER_LAB_MOUNT === "function") {{
      window.PAPER_LAB_MOUNT(labRoot, DATA);
    }} else if (DATA.traces && Object.keys(DATA.traces).length) {{
      const PALETTE = ["#175cd3", "#087f5b", "#c2410c", "#b42318", "#334155"];
      const entries = Object.entries(DATA.traces).map(([name, rawArr], idx) => {{
        const pts = (Array.isArray(rawArr) ? rawArr : []).map((pt, i) => {{
          if (typeof pt === "number") return {{ x: i, y: pt }};
          const x = typeof pt.x === "number" ? pt.x : (typeof pt.step === "number" ? pt.step : i);
          const y = typeof pt.y === "number" ? pt.y : (typeof pt.rel === "number" ? pt.rel : (typeof pt.norm === "number" ? pt.norm : 0));
          return {{ x, y }};
        }});
        return {{ name, pts, color: PALETTE[idx % PALETTE.length], active: true }};
      }}).filter((s) => s.pts.length > 0);

      const chipBar = document.createElement("div");
      chipBar.className = "preset-row";
      const box = document.createElement("div");
      box.className = "plot-box";
      const svg = el("svg", {{ id: "svg-trace-generic", viewBox: "0 0 760 272", role: "img", "aria-label": "复现输出轨迹对比图" }});
      box.appendChild(svg);
      const ro = document.createElement("div");
      ro.className = "readout-bar";
      labRoot.appendChild(chipBar);
      labRoot.appendChild(box);
      labRoot.appendChild(ro);

      function drawGeneric() {{
        svg.innerHTML = "";
        const vis = entries.filter((s) => s.active);
        const allPts = vis.flatMap((s) => s.pts);
        const m = {{ l: 54, r: 18, t: 16, b: 36 }};
        const w = 760 - m.l - m.r, h = 272 - m.t - m.b;
        svg.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));
        if (!allPts.length) {{
          svg.appendChild(el("text", {{ x: m.l + w / 2, y: m.t + h / 2, "font-size": 12.5, fill: "#64748b", "text-anchor": "middle" }}, "请至少启用一条曲线"));
          return;
        }}
        let xMin = Math.min(...allPts.map((p) => p.x)), xMax = Math.max(...allPts.map((p) => p.x));
        let yMin = Math.min(...allPts.map((p) => p.y)), yMax = Math.max(...allPts.map((p) => p.y));
        if (xMax === xMin) xMax = xMin + 1;
        const yPad = (yMax - yMin || 1) * 0.08;
        yMin -= yPad; yMax += yPad;
        const sx = (x) => m.l + ((x - xMin) / (xMax - xMin)) * w;
        const sy = (y) => m.t + ((yMax - y) / (yMax - yMin)) * h;
        for (let i = 0; i <= 4; i++) {{
          const yv = yMin + ((yMax - yMin) * i) / 4;
          const y = sy(yv);
          svg.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: y, y2: y, stroke: "#e5eaf1" }}));
          svg.appendChild(el("text", {{ x: m.l - 7, y: y + 4, "font-size": 10.5, fill: "#525866", "text-anchor": "end" }}, yv.toFixed(2)));
        }}
        for (let i = 0; i <= 5; i++) {{
          const xv = xMin + ((xMax - xMin) * i) / 5;
          svg.appendChild(el("text", {{ x: sx(xv), y: m.t + h + 18, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }}, xv.toFixed(2).replace(/\\.00$/, "")));
        }}
        vis.forEach((s, idx) => {{
          const ptsStr = s.pts.map((p) => `${{sx(p.x).toFixed(1)}},${{sy(p.y).toFixed(1)}}`).join(" ");
          svg.appendChild(el("polyline", {{ points: ptsStr, fill: "none", stroke: s.color, "stroke-width": idx === 0 ? 2.2 : 1.9, "stroke-dasharray": idx % 2 === 1 ? "6,4" : "" }}));
        }});
        ro.innerHTML = "";
        vis.forEach((s) => {{
          const last = s.pts[s.pts.length - 1];
          const sp = document.createElement("span");
          sp.textContent = `${{s.name}}：${{s.pts.length}} 点（末值 ${{last.y.toFixed(4)}}）`;
          sp.style.color = s.color;
          ro.appendChild(sp);
        }});
      }}

      entries.forEach((s) => {{
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "active";
        btn.textContent = s.name;
        btn.style.borderColor = s.color;
        btn.addEventListener("click", () => {{
          s.active = !s.active;
          btn.classList.toggle("active", s.active);
          drawGeneric();
        }});
        chipBar.appendChild(btn);
      }});
      drawGeneric();
    }}
  }}

  // 3. Comprehension self-checks
  const quizList = document.getElementById("quiz-list");
  DATA.comprehension_checks.forEach((q, qi) => {{
    const box = document.createElement("div");
    box.className = "quiz-item";
    const pq = document.createElement("p");
    pq.className = "quiz-q";
    pq.textContent = `Q${{qi + 1}}. ${{q.prompt}}`;
    box.appendChild(pq);
    const opts = document.createElement("div");
    opts.className = "quiz-opts";
    const fb = document.createElement("div");
    fb.className = "quiz-fb";
    fb.hidden = true;
    q.options.forEach((txt, oi) => {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = txt;
      btn.addEventListener("click", () => {{
        opts.querySelectorAll("button").forEach((b, bi) => {{
          b.classList.remove("correct", "wrong");
          if (bi === oi) b.classList.add(oi === q.answer_index ? "correct" : "wrong");
        }});
        const ok = oi === q.answer_index;
        fb.hidden = false;
        fb.className = "quiz-fb " + (ok ? "ok" : "bad");
        fb.textContent = (ok ? "回答正确。" : "判断有偏差。") + q.explanation;
      }});
      opts.appendChild(btn);
    }});
    box.appendChild(opts);
    box.appendChild(fb);
    quizList.appendChild(box);
  }});
}})();
</script>
</html>
"""


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    out_html = build_brief_html(args.study)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out_html, encoding="utf-8")
    print(f"Wrote {args.output} ({len(out_html.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
