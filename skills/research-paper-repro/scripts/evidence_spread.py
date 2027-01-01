"""Optional evidence-first layout. The verified numeric case supplies its own graphic."""
import html
import json
from pathlib import Path


def esc(x):
    return html.escape(str(x))


def json_data(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def render(study, study_path, runs):
    paper = study["paper"]
    run = next(iter(runs.values()))
    # The verifier retained the actual execution separately. Render the captured
    # publication only after the live rerun passes full-field comparison.
    published = run.get("publication")
    publication = published["seal"] if published else None
    publication_file = study["interactive_lab"].get("publication", {}).get("file") if publication else None
    output_file = study["interactive_lab"]["publication"]["output_file"] if publication else None
    output_text = (study_path.parent / output_file).read_bytes().decode("utf-8") if output_file else None
    publication_text = ((study_path.parent / publication_file).read_bytes().decode("utf-8")
                        if publication_file else None)
    evidence = run["output"]["evidence"]
    if publication:
        # Never render the live values under a historic environment label.
        evidence = published["output"]["evidence"]
    metrics = published["output"]["metrics"] if published else run["output"]["metrics"]
    script = (study_path.parent / run["script"]).read_bytes()
    widget = (study_path.parent / study["interactive_lab"]["widget_script"]).read_text(encoding="utf-8")
    widget = widget.replace("</script", "<\\/script")
    manifest = evidence["manifest"]
    labels = {"claimed_only": "原文定理", "reproduced": "本例独立计算", "gap": "未验证"}
    exp_titles = {c["id"]: c["title"] if "title" in c else c["id"]
                  for c in study["experiments"] + study["counterexamples"]}
    def check_links(claim):
        if claim["status"] == "claimed_only" and paper.get("url"):
            return f'<a href="{esc(paper["url"])}">阅读原文所列位置 ↗</a>'
        return " ".join(f'<a href="#case-{esc(key)}">核查：{esc(exp_titles[key])}</a>'
                        for key in claim.get("experiments", []) if key in exp_titles)
    claims = "".join(f'<article id="claim-{esc(c["id"])}"><small>{labels[c["status"]]}</small><h3>{esc(c["statement"])}</h3>'
                     f'<p>{esc(c["paper_locator"])}。{esc(" ".join(c["assumptions"]))} '
                     f'{esc(c.get("gap_reason", ""))}</p>{check_links(c)}</article>' for c in study["claims"])
    equations = "".join(f'<h3>{esc(eq["label"])}</h3><div class="formula">{eq["mathml"]}</div>'
                        f'<p>{esc(eq["note"])}<br><small>{esc(eq["paper_locator"])}</small></p>'
                        for eq in study.get("equations", []))
    symbols = "".join('<p><b>'+esc(s["symbol"])+'</b> · '+esc(s["meaning"])+'（'+esc(s["unit"])+'）</p>'
                      for s in study["symbols"])
    header = "".join(f'<th scope="col">{esc(h)}</th>' for h in evidence["summary_labels"])
    rows = "".join(f'<tr id="summary-{i}" tabindex="-1">'+''.join('<td>'+esc(format(x,'.7g') if isinstance(x,float) else x)+'</td>'
                       for x in row)+'</tr>' for i,row in enumerate(evidence["summary"]))
    sample_rows = "".join(f'<tr><th scope="row">{i}/7</th><td>{a:.6f}</td><td>{b:.6f}</td></tr>'
                          for i, (_, a, b) in enumerate(evidence["samples"]))
    bounds = []
    for case in study["experiments"] + study["counterexamples"]:
        vals = metrics if publication else runs[case["id"]]["output"]["metrics"]
        for i, ck in enumerate(case["checks"]):
            k=ck["metric"]
            rule = (f'{ck["expected"]} ± {ck.get("tolerance", 1e-6)}' if ck["kind"]=="match"
                    else ("< " if ck["kind"]=="bound_lt" else "> ")+str(ck["threshold"]))
            anchor = f' id="case-{esc(case["id"])}"' if i == 0 else ""
            bounds.append(f'<tr{anchor}><td>{esc(case["id"])}</td><td>{esc(k)}</td><td>{esc(rule)}</td>'
                          f'<td>{esc(format(vals[k],".7g"))}</td></tr>')
    data={"evidence": evidence, "metrics": metrics, "source":script.decode(),
          "checks":study["comprehension_checks"], "study":study,
          "publication": publication, "publication_file": publication_file, "publication_text": publication_text, "output_file":output_file, "output_text":output_text}
    template = (Path(__file__).parent.parent / "assets" / "evidence_spread.html").read_text(encoding="utf-8")
    from string import Template
    return Template(template).substitute(title=esc(study["title"]), subtitle=esc(study.get("subtitle","")),
        edition=esc(study["interactive_lab"].get("edition","01")), paper=esc(paper["title"]),
        author=esc(paper["authors"]), venue=esc(paper["venue_year"]), scope=esc(study.get("scope_note","")),
        setup=esc(paper.get("problem_setting","")), source_link=esc(paper.get("url","#claims")),
        claims=claims, equations=equations, symbols=symbols, header=header, sample_rows=sample_rows, rows=rows, bounds="".join(bounds),
        interpreter=esc(manifest.get("interpreter","")),
        run_label=("已发布的实际原精度快照；重建页面时实跑验证每个字段。不同数学库的末位差异允许至 5e-13；精确重放另行检查。"
                   if publication else "构建时实跑。"),
        sha=esc(run["sha256"]), data=json_data(data), widget=widget)
