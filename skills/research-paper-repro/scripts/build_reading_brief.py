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

    payload_obj = {
        "study_id": study.get("id", "study"),
        "symbols": study["symbols"],
        "comprehension_checks": study["comprehension_checks"],
        "traces": first_run["output"].get("traces", {}),
        "metrics": first_run["output"].get("metrics", {}),
        "sha_summary": sha_summary,
    }
    payload_json = json.dumps(payload_obj, ensure_ascii=False).replace("</", "<\\/")

    paper = study["paper"]
    title = html.escape(study["title"])

    def esc(s: object) -> str:
        return html.escape(str(s))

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
            extra = f'<p class="claim-meta">关联实测：{refs}</p>'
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
        <button type="button" data-scope="all" class="active">全部</button>
        <button type="button" data-scope="problem">问题参数</button>
        <button type="button" data-scope="gd">梯度下降</button>
        <button type="button" data-scope="momentum">动量</button>
        <button type="button" data-scope="bound">收敛/稳定界</button>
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

  <section id="lab">
    <h2>5. 交互式二次函数收敛与超界发散实验</h2>
    <p class="sec-sub">在浏览器端实时递推同一二维二次目标 f(x, y) = 0.5(x² + 25y²)，亲手拖动步长越过稳定边界 α_max(β)。</p>
    <div class="lab-shell">
      <div class="preset-row">
        <button type="button" id="preset-gd">最优 GD (α=1/13, β=0)</button>
        <button type="button" id="preset-hb" class="active">最优重球 (α=1/9, β=4/9)</button>
        <button type="button" id="preset-div">超界发散反例 (α=0.14, β=4/9)</button>
        <button type="button" id="preset-reset">重置为最优重球</button>
      </div>
      <div class="slider-grid">
        <div class="ctrl">
          <label for="alpha-slider"><span>步长 α</span><span id="alpha-val">0.1111</span></label>
          <input id="alpha-slider" type="range" min="0.02" max="0.16" step="0.001" value="0.111" />
        </div>
        <div class="ctrl">
          <label for="beta-slider"><span>动量 β</span><span id="beta-val">0.4444</span></label>
          <input id="beta-slider" type="range" min="0" max="0.85" step="0.01" value="0.444" />
        </div>
      </div>
      <div id="stability-banner" class="stability-banner" role="status" aria-live="polite"></div>
      <div class="plot-grid">
        <div class="plot-box">
          <p class="plot-title">相对误差对数衰减 log₁₀(‖xₖ‖ / ‖x₀‖)，k = 0…25</p>
          <svg id="svg-err" viewBox="0 0 420 260" role="img" aria-label="相对误差对数曲线"></svg>
          <div class="legend">
            <span class="leg-item"><i class="leg-swatch gd"></i>最优 GD</span>
            <span class="leg-item"><i class="leg-swatch hb"></i>最优重球</span>
            <span class="leg-item"><i class="leg-swatch" id="leg-cur"></i>当前参数</span>
          </div>
        </div>
        <div class="plot-box">
          <p class="plot-title">二维等高线与前 25 步轨迹（x₀=1, y₀=1 → 最优点 0,0）</p>
          <svg id="svg-traj" viewBox="0 0 420 260" role="img" aria-label="二维等高线优化轨迹"></svg>
          <div class="legend">
            <span class="leg-item">细灰椭圆：目标等高线 f(x,y)</span>
            <span class="leg-item">● 起点 (1,1) · × 最优点 (0,0)</span>
          </div>
        </div>
      </div>
      <div class="readout-bar" id="readout-bar"></div>
    </div>
  </section>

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
    本页面为严格离线自包含 HTML（零外部字体、脚本或网络请求）。所有「实测数值对拍」均来自构建时执行的本地 Python 脚本输出，交互实验在浏览器端用完全相同的二维二次公式实时计算。
  </footer>
</main>
<script>
(() => {{
  const DATA = {payload_json};
  const MU = 1.0, L = 25.0;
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

  // 2. Interactive quadratic lab
  const STEPS = 25;
  function simHB(alpha, beta, steps = STEPS) {{
    let x = 1.0, y = 1.0, px = 1.0, py = 1.0;
    const norm0 = Math.hypot(x, y);
    const out = [{{ step: 0, x, y, norm: norm0, rel: 1.0 }}];
    for (let k = 1; k <= steps; k++) {{
      const gx = MU * x, gy = L * y;
      const nx = x - alpha * gx + beta * (x - px);
      const ny = y - alpha * gy + beta * (y - py);
      px = x; py = y; x = nx; y = ny;
      const n = Math.hypot(x, y);
      out.push({{ step: k, x, y, norm: n, rel: n / norm0 }});
    }}
    return out;
  }}

  const alphaGDOpt = 2 / (L + MU);
  const alphaHBOpt = 4 / Math.pow(Math.sqrt(L) + Math.sqrt(MU), 2);
  const betaHBOpt = Math.pow((Math.sqrt(L) - Math.sqrt(MU)) / (Math.sqrt(L) + Math.sqrt(MU)), 2);

  const baseGD = simHB(alphaGDOpt, 0);
  const baseHB = simHB(alphaHBOpt, betaHBOpt);

  const alphaSlider = document.getElementById("alpha-slider");
  const betaSlider = document.getElementById("beta-slider");
  const alphaVal = document.getElementById("alpha-val");
  const betaVal = document.getElementById("beta-val");
  const banner = document.getElementById("stability-banner");
  const readout = document.getElementById("readout-bar");
  const svgErr = document.getElementById("svg-err");
  const svgTraj = document.getElementById("svg-traj");
  const legCur = document.getElementById("leg-cur");

  let curAlpha = alphaHBOpt;
  let curBeta = betaHBOpt;

  function renderErrorPlot(cur, unstable) {{
    svgErr.innerHTML = "";
    const m = {{ l: 48, r: 16, t: 14, b: 34 }};
    const w = 420 - m.l - m.r, h = 260 - m.t - m.b;
    const minLog = -3.2;
    const maxLog = unstable ? 4.5 : 1.0;
    const sx = (k) => m.l + (k / STEPS) * w;
    const sy = (lv) => {{
      const clamped = Math.max(minLog, Math.min(maxLog, lv));
      return m.t + ((maxLog - clamped) / (maxLog - minLog)) * h;
    }};

    svgErr.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));
    const yTicks = unstable ? [-3, -1, 0, 1, 3, 4] : [-3, -2, -1, 0, 1];
    for (const t of yTicks) {{
      const y = sy(t);
      svgErr.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: y, y2: y, stroke: t === 0 ? "#94a3b8" : "#e5eaf1", "stroke-dasharray": t === 0 ? "3,3" : "" }}));
      svgErr.appendChild(el("text", {{ x: m.l - 7, y: y + 4, "font-size": 11, fill: "#525866", "text-anchor": "end" }}, t === 0 ? "0" : String(t)));
    }}
    for (const k of [0, 5, 10, 15, 20, 25]) {{
      const x = sx(k);
      svgErr.appendChild(el("line", {{ x1: x, x2: x, y1: m.t + h, y2: m.t + h + 4, stroke: "#64748b" }}));
      svgErr.appendChild(el("text", {{ x, y: m.t + h + 18, "font-size": 11, fill: "#525866", "text-anchor": "middle" }}, String(k)));
    }}
    svgErr.appendChild(el("text", {{ x: m.l + w / 2, y: 254, "font-size": 11.5, fill: "#334155", "text-anchor": "middle" }}, "迭代步数 k"));
    svgErr.appendChild(el("text", {{ x: 13, y: m.t + h / 2, "font-size": 11.5, fill: "#334155", "text-anchor": "middle", transform: `rotate(-90 13 ${{m.t + h / 2}})` }}, "log₁₀(相对误差)"));

    function linePts(arr) {{
      return arr.map((p) => `${{sx(p.step).toFixed(1)}},${{sy(Math.log10(Math.max(1e-12, p.rel))).toFixed(1)}}`).join(" ");
    }}
    svgErr.appendChild(el("polyline", {{ points: linePts(baseGD), fill: "none", stroke: "#175cd3", "stroke-width": 1.8, "stroke-dasharray": "5,4" }}));
    svgErr.appendChild(el("polyline", {{ points: linePts(baseHB), fill: "none", stroke: "#c2410c", "stroke-width": 1.8, "stroke-dasharray": "5,4" }}));
    svgErr.appendChild(el("polyline", {{ points: linePts(cur), fill: "none", stroke: unstable ? "#b42318" : "#111827", "stroke-width": 2.4 }}));

    if (unstable && cur.some((p) => Math.log10(Math.max(1e-12, p.rel)) > maxLog)) {{
      svgErr.appendChild(el("text", {{ x: m.l + w - 6, y: m.t + 16, "font-size": 11, fill: "#b42318", "font-weight": 700, "text-anchor": "end" }}, "↑ 超出纵轴上限（指数发散）"));
    }}
  }}

  function renderTrajPlot(cur, unstable) {{
    svgTraj.innerHTML = "";
    const m = {{ l: 38, r: 16, t: 14, b: 34 }};
    const w = 420 - m.l - m.r, h = 260 - m.t - m.b;
    const xMin = -0.35, xMax = 1.25;
    const yMin = -2.25, yMax = 2.25;
    const sx = (x) => m.l + ((x - xMin) / (xMax - xMin)) * w;
    const sy = (y) => m.t + ((yMax - y) / (yMax - yMin)) * h;
    const clipId = "traj-clip";
    const defs = el("defs");
    const cp = el("clipPath", {{ id: clipId }});
    cp.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h }}));
    defs.appendChild(cp);
    svgTraj.appendChild(defs);

    svgTraj.appendChild(el("rect", {{ x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }}));
    const gClip = el("g", {{ "clip-path": `url(#${{clipId}})` }});
    // Contours f(x,y) = 0.5*(x^2 + 25 y^2) = c
    [0.2, 0.8, 3.0, 12.0, 32.0].forEach((c) => {{
      const rx = Math.sqrt(2 * c) * (w / (xMax - xMin));
      const ry = Math.sqrt((2 * c) / 25) * (h / (yMax - yMin));
      gClip.appendChild(el("ellipse", {{ cx: sx(0), cy: sy(0), rx: rx.toFixed(1), ry: ry.toFixed(1), fill: "none", stroke: "#cbd5e1", "stroke-width": 1 }}));
    }});
    // Axes through origin
    gClip.appendChild(el("line", {{ x1: m.l, x2: m.l + w, y1: sy(0), y2: sy(0), stroke: "#e2e8f0" }}));
    gClip.appendChild(el("line", {{ x1: sx(0), x2: sx(0), y1: m.t, y2: m.t + h, stroke: "#e2e8f0" }}));

    const pts = cur.map((p) => `${{sx(p.x).toFixed(1)}},${{sy(p.y).toFixed(1)}}`).join(" ");
    gClip.appendChild(el("polyline", {{ points: pts, fill: "none", stroke: unstable ? "#b42318" : "#111827", "stroke-width": 2 }}));
    for (const p of cur) {{
      if (p.x >= xMin - 0.5 && p.x <= xMax + 0.5 && p.y >= yMin - 1 && p.y <= yMax + 1) {{
        gClip.appendChild(el("circle", {{ cx: sx(p.x).toFixed(1), cy: sy(p.y).toFixed(1), r: p.step === 0 ? 4.2 : 2.3, fill: p.step === 0 ? "#175cd3" : (unstable ? "#b42318" : "#111827") }}));
      }}
    }}
    // Optimum marker (0,0)
    const ox = sx(0), oy = sy(0);
    gClip.appendChild(el("line", {{ x1: ox - 4.5, x2: ox + 4.5, y1: oy - 4.5, y2: oy + 4.5, stroke: "#087f5b", "stroke-width": 2 }}));
    gClip.appendChild(el("line", {{ x1: ox - 4.5, x2: ox + 4.5, y1: oy + 4.5, y2: oy - 4.5, stroke: "#087f5b", "stroke-width": 2 }}));
    svgTraj.appendChild(gClip);

    svgTraj.appendChild(el("text", {{ x: m.l + w / 2, y: 254, "font-size": 11.5, fill: "#334155", "text-anchor": "middle" }}, "x（低曲率 μ=1）"));
    svgTraj.appendChild(el("text", {{ x: 13, y: m.t + h / 2, "font-size": 11.5, fill: "#334155", "text-anchor": "middle", transform: `rotate(-90 13 ${{m.t + h / 2}})` }}, "y（高曲率 L=25）"));
    [0, 0.5, 1.0].forEach((xv) => {{
      svgTraj.appendChild(el("text", {{ x: sx(xv), y: m.t + h + 16, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }}, String(xv)));
    }});
    [-2, 0, 2].forEach((yv) => {{
      svgTraj.appendChild(el("text", {{ x: m.l - 6, y: sy(yv) + 4, "font-size": 10.5, fill: "#525866", "text-anchor": "end" }}, String(yv)));
    }});

    const escaped = cur.some((p) => p.y > yMax || p.y < yMin || p.x > xMax || p.x < xMin);
    if (escaped) {{
      svgTraj.appendChild(el("text", {{ x: m.l + w - 6, y: m.t + 16, "font-size": 11, fill: "#b42318", "font-weight": 700, "text-anchor": "end" }}, "轨迹已冲出视窗（被裁切）"));
    }}
  }}

  function setPresetActive(id) {{
    ["preset-gd", "preset-hb", "preset-div"].forEach((k) => {{
      document.getElementById(k).classList.toggle("active", k === id);
    }});
  }}

  function updateLab() {{
    const alphaMax = (2 * (1 + curBeta)) / L;
    const unstable = curAlpha >= alphaMax;
    const cur = simHB(curAlpha, curBeta);
    alphaVal.textContent = curAlpha.toFixed(4);
    betaVal.textContent = curBeta.toFixed(4);
    banner.classList.toggle("divergent", unstable);
    if (unstable) {{
      banner.textContent = `发散警告：当前 α = ${{curAlpha.toFixed(4)}} ≥ 稳定上界 α_max(β) = ${{alphaMax.toFixed(4)}}，高曲率方向违反稳定性假设！`;
    }} else {{
      banner.textContent = `稳定收敛：当前 α = ${{curAlpha.toFixed(4)}} < 稳定上界 α_max(β) = ${{alphaMax.toFixed(4)}}（余量 ${{((alphaMax - curAlpha) * 1000).toFixed(2)}}×10⁻³）。`;
    }}
    legCur.classList.toggle("cur-bad", unstable);
    renderErrorPlot(cur, unstable);
    renderTrajPlot(cur, unstable);

    const p20 = cur[20], p25 = cur[25];
    const fmt = (v) => (!Number.isFinite(v) ? "∞" : (v >= 1e4 || (v > 0 && v < 1e-3) ? v.toExponential(2) : v.toFixed(4)));
    readout.innerHTML = "";
    [
      `第 20 步相对误差：${{fmt(p20.rel)}}`,
      `第 25 步范数 ‖x₂₅‖：${{fmt(p25.norm)}}`,
      `当前 α_max(β)：${{alphaMax.toFixed(4)}}`,
      `状态：${{unstable ? "指数发散" : "收敛"}}`,
    ].forEach((t) => {{
      const span = document.createElement("span");
      span.textContent = t;
      readout.appendChild(span);
    }});
  }}

  alphaSlider.addEventListener("input", () => {{
    curAlpha = parseFloat(alphaSlider.value);
    setPresetActive("");
    updateLab();
  }});
  betaSlider.addEventListener("input", () => {{
    curBeta = parseFloat(betaSlider.value);
    setPresetActive("");
    updateLab();
  }});
  document.getElementById("preset-gd").addEventListener("click", () => {{
    curAlpha = alphaGDOpt; curBeta = 0;
    alphaSlider.value = String(curAlpha); betaSlider.value = "0";
    setPresetActive("preset-gd"); updateLab();
  }});
  document.getElementById("preset-hb").addEventListener("click", () => {{
    curAlpha = alphaHBOpt; curBeta = betaHBOpt;
    alphaSlider.value = String(curAlpha); betaSlider.value = String(curBeta);
    setPresetActive("preset-hb"); updateLab();
  }});
  document.getElementById("preset-reset").addEventListener("click", () => {{
    curAlpha = alphaHBOpt; curBeta = betaHBOpt;
    alphaSlider.value = String(curAlpha); betaSlider.value = String(curBeta);
    setPresetActive("preset-hb"); updateLab();
  }});
  document.getElementById("preset-div").addEventListener("click", () => {{
    curAlpha = 0.14; curBeta = betaHBOpt;
    alphaSlider.value = "0.14"; betaSlider.value = String(curBeta);
    setPresetActive("preset-div"); updateLab();
  }});
  updateLab();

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
