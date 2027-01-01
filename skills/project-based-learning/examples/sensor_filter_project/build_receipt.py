"""Build a standalone field notebook with two separately distributable deterministic ZIPs."""
import argparse
import base64
import io
import json
import math
import zipfile
from html import escape
from pathlib import Path
from acceptance import HERE, evaluate_impl, fixture

NAMES = ["starter", "short_window", "reference_solution", "second_design"]
LABELS = ["A · 七点均值", "B · 三点均值", "教师设计 Ⅰ", "教师设计 Ⅱ"]
FOCI = ["baseline", "impulse", "step"]
FNAME = ["01　平稳窗", "02　孤立脉冲", "03　真实阶跃"]


def bundle(role):
    files = ["STUDENT.md","decision.md","starter.py","acceptance.py","fixtures/public.json"]
    m = json.loads((HERE/"fixtures/manifest.json").read_text())
    if role=="reviewer":
        files += ["REVIEWER.md","reference_solution.py","second_design.py","short_window.py","fixtures/holdout.json"]
    else:
        m.pop("design")  # commit the held-out digest, never its distribution details or data
    items = {f:(HERE/f).read_bytes() for f in files}
    items["fixtures/manifest.json"] = (json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(items.items()):
            info=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
    return base64.b64encode(out.getvalue()).decode()


def chart(sig, report, focus, mobile):
    # Full y extent of EVERY visible trace in the selected time window + padding; never saturate peaks.
    raw,truth,y=sig["raw"],sig["clean"],report["trace"]
    w,h=(345,236) if mobile else (800,279)
    l,r,t,b=(32,13,31,35) if mobile else (42,20,35,35)
    start,end=(54,74) if focus=="step" else (0,len(raw)-1)
    arrays=[s[start:end+1] for s in (raw,truth,y)]
    low=min(min(a) for a in arrays); high=max(max(a) for a in arrays)
    unit=2 if focus=="step" else 5
    lo=unit*math.floor((low-.4)/unit); hi=unit*math.ceil((high+.4)/unit)
    sx=lambda i:l+(w-l-r)*(i-start)/(end-start)
    sy=lambda v:t+(h-t-b)*(hi-v)/(hi-lo)
    def path(s): return " ".join(("M" if j==0 else "L")+f"{sx(i):.2f} {sy(s[i]):.2f}" for j,i in enumerate(range(start,end+1)))
    ch={c["id"]:c["witness"] for c in report["checks"]}
    witness=(ch["chk-baseline-rmse"]["largest_contributor"] if focus=="baseline" else
             ch["chk-spike-reject"]["index"] if focus=="impulse" else ch["chk-step-rise"]["crossing"])
    esc=escape
    def line(x1,y1,x2,y2,cl="grid",extra=""):return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" class="{cl}" {extra}/>'
    def txt(x,y,s,cl="tick",anchor="start"):return f'<text x="{x:.2f}" y="{y:.2f}" class="{cl}" text-anchor="{anchor}">{esc(str(s))}</text>'
    out=[f'<svg class="scope-svg {"compact" if mobile else "wide"}" viewBox="0 0 {w} {h}" role="img" aria-label="{FNAME[FOCI.index(focus)]}，时刻 {start} 至 {end}，纵轴 {lo} 至 {hi} u，见证 t={witness}">']
    if focus=="baseline":
        out.append(f'<rect x="{sx(10)}" width="{sx(55)-sx(10)}" y="{t}" height="{h-t-b}" fill="#e8edda"/>')
    out.append(txt(l,15,"读数 / u","axis"))
    stride=unit*(2 if mobile and hi-lo>20 else 1)
    for v in sorted({lo,hi,*range(stride*math.ceil(lo/stride),hi+1,stride)}):
        out += [line(l,sy(v),w-r,sy(v),"zero" if v==0 else "grid"),txt(l-5,sy(v)+3,v,anchor="end")]
    for i in ([54,60,65,70,74] if focus=="step" else [0,20,40,60,80,99]):
        out += [line(sx(i),t,sx(i),h-b),txt(sx(i),h-b+17,i,anchor="middle")]
    out.append(txt(w-r,h-1,"采样点 t","axis","end"))
    for arr,cl in [(truth,"truth"),(raw,"raw"),(y,"output")]:
        out.append(f'<path class="{cl}" d="{path(arr)}"/>')
    if focus=="step":
        out += [line(sx(60),t,sx(60),h-b,"event"),line(sx(60),sy(9),w-r,sy(9),"event"),txt(sx(60)-3,t+11,"阶跃","annot","end"),txt(w-r,sy(9)+14,"90% = 9 u","annot","end")]
    else:
        peak=max(range(len(raw)),key=raw.__getitem__)
        out += [f'<circle cx="{sx(peak)}" cy="{sy(raw[peak])}" r="3" class="peak"/>',
                txt(sx(peak)-5,sy(raw[peak])-6,f"峰 {raw[peak]:.2f}","annot","end")]
    out += [line(sx(witness),sy(y[witness]),sx(witness),h-b,"event"),
            f'<circle cx="{sx(witness)}" cy="{sy(y[witness])}" r="4.5" class="dot"/>',
            txt(sx(witness)+5,sy(y[witness])+17,f"t={witness}","annot"),"</svg>"]
    return "".join(out)


def view(sig,report,key,idx):
    cid=["chk-baseline-rmse","chk-spike-reject","chk-step-rise"][idx]
    row=next(c for c in report["checks"] if c["id"]==cid); v=row["value"]; wit=row["witness"]
    if idx==0:
        n=wit["largest_contributor"];ey="RECEIPT 01  /  窗口统计"; title="平稳段没有变稳。"
        detail=f'窗口 t=10–55，去掉脉冲当点 20、42，留下 {wit["count"]} 点。t={n} 的平方误差贡献最大：真值 0，输出 {wit["output"]:.3f} u。它不是“第一个错点”。'
        headline="平稳段 RMSE"; unit="u"; budget="必须 < 0.35 u";status="未过"
    elif idx==1:
        n=wit["index"];ey="RECEIPT 02  /  事件残差";title="尖峰经过之后，留下多少？"
        detail=f'只比对 t=20、42、82 三个已标脉冲。最大残差在 t={n}：输入 {wit["raw"]:.3f}、真值 {wit["truth"]:.1f}、输出 {wit["output"]:.3f} u。峰被压低不等于已识别全部异常。'
        headline="最大脉冲残差";unit="u";budget="必须 < 0.90 u";status="未过"
    else:
        ey="RECEIPT 03  /  首次越线";title="真阶跃不能当作噪声。"
        detail=f't=60 起真值从 0 升至 10 u；阶跃当点计第 1 点。输出首次达到 9 u 是 t={wit["crossing"]}，共 {v} 点。首次越线不表示之后一直稳定。这里放大横轴 54–74。'
        headline="首次到达 90%";unit="点";budget="必须 ≤ 5 点";status="通过" if row["passed"] else "未过"
    return f'''<article class="observation" data-state="{key}-{idx}" {"" if key=="A" and idx==0 else "hidden"}>
<div class="instrument"><div class="insthead"><strong>信号记录</strong><span>公开输入 · {key} / {"七点均值" if key=="A" else "三点均值"}</span></div>
{chart(sig,report,FOCI[idx],False)}{chart(sig,report,FOCI[idx],True)}
<div class="legend"><span><i class="lraw"></i>输入</span><span><i class="lout"></i>滤后输出</span><span><i class="ltrue"></i>无噪真值</span></div></div>
<div class="ticket"><p class="case-caption"><b>图 1</b>　公开波形 · {key} / {["平稳统计","尖峰事件","阶跃响应"][idx]}。横轴为采样点，纵轴为读数 u；曲线来自同一份冻结输入。</p><div class="ey">{ey}</div><h3>{title}</h3><p class="metricname">{headline}</p><div class="big">{v:.4f}<small>{unit}</small></div><div class="verdict">{status}　/　{budget}</div><p class="witness">{detail}</p></div></article>'''.replace(f"{v:.4f}<small>",f"{v}<small>" if idx==2 else f"{v:.4f}<small>")


def held_fig(rs, compact=False):
    sig,_=fixture("holdout")
    streams=[sig["raw"],rs[2]["trace"],rs[3]["trace"]]
    lo=5*math.floor((min(map(min,streams))-1)/5)
    hi=5*math.ceil((max(map(max,streams))+1)/5)
    w,h=(294,172) if compact else (720,185)
    left,right=30,w-14
    x=lambda i:left+(right-left)*i/(len(streams[0])-1)
    y=lambda v:15+(h-48)*(hi-v)/(hi-lo)
    out=[f'<svg class="held-{"compact" if compact else "wide"}" viewBox="0 0 {w} {h}" role="img" aria-label="冻结 112 点波形；纵轴 {lo} 至 {hi} u，阶跃在 t=56">']
    for v in range(lo,hi+1,5):
        out.append(f'<line x1="{left}" x2="{right}" y1="{y(v)}" y2="{y(v)}" class="grid"/><text class="tick" x="{left-5}" y="{y(v)+4}" text-anchor="end">{v}</text>')
    for values,cl in zip(streams,("raw","output","truth")):
        pts=" ".join(("M" if i==0 else "L")+f"{x(i):.2f} {y(v):.2f}" for i,v in enumerate(values))
        out.append(f'<path class="{cl}" d="{pts}" fill="none"/>')
    for i in (0,17,38,56,87,111):
        out.append(f'<text class="tick" x="{x(i)}" y="{h-12}" text-anchor="middle">{i}</text>')
    out.append(f'<line x1="{x(56)}" x2="{x(56)}" y1="14" y2="{h-33}" class="event"/><text x="{x(56)+5}" y="27" class="annot">工况下降</text></svg>')
    return "".join(out)


def sample_readout(rs):
    i=58  # Third sample of the downward step, counted from t=56.
    a,b=(r["trace"][i] for r in rs[2:])
    return (f'<p class="held-readout"><b>t={i} · 下降后的第 3 个采样点</b><br>'
            f'设计 Ⅰ：{a:.2f} u；设计 Ⅱ：{b:.2f} u。'
            f'两者相差 {abs(a-b):.2f} u。单点只说明此刻输出不同，不代表整体优劣。</p>')


def build(output):
    runs={f:[evaluate_impl(HERE/(n+".py"),f) for n in NAMES] for f in ("public","holdout")}
    sig,m=fixture("public")
    views="".join(view(sig,r,key,i) for r,key in zip(runs["public"],"AB") for i in range(3))
    rows=""
    for f,rs in runs.items():
        for label,rr in zip(LABELS,rs):
            mt=rr["metrics"]
            rows+=f'<tr><th>{label}</th><td>{"公开" if f=="public" else "冻结复核"}</td><td>{mt["rmse_base"]:.4f}</td><td>{mt["spike_max_residual"]:.4f}</td><td>{mt["step_rise_samples"]}</td><td>{sum(c["passed"] for c in rr["checks"])}/6</td></tr>'
    fromtpl=(HERE/"receipt.html.in").read_text()
    parts={"HELD_SAMPLE":sample_readout(runs["holdout"]),"HELD_FIG":held_fig(runs["holdout"])+held_fig(runs["holdout"],True),"VIEWS":views,"ROWS":rows,"STUDENT":bundle("student"),"REVIEWER":bundle("reviewer"),
           "HASHES":json.dumps([runs["public"][i]["impl_sha256"] for i in range(2)]),
           "PUBHASH":m["sha256"]["public"],"HOLDHASH":m["sha256"]["holdout"],
           "RUNS":base64.b64encode((json.dumps(runs,ensure_ascii=False,indent=2)+"\n").encode()).decode()}
    for field,tag,fmt in [("step_rise_samples","RISE","d"),("rmse_base","RMSE",".4f"),("spike_max_residual","SPIKE",".4f")]:
        parts[tag]=" → ".join(format(r["metrics"][field],fmt) for r in runs["public"][:2])
    for key,value in parts.items():fromtpl=fromtpl.replace("@@"+key+"@@",value)
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);output.write_text(fromtpl,encoding="utf-8")
    return output

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("output",type=Path)
    print(build(cli.parse_args().output))
