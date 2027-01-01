"""Build the two offline tables of contents. No dependencies or network required."""
import argparse
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "examples"
# Order is editorial, not a prerequisite chain.
STUDIES = [
    ("column-space-3d-view", "从侧面分开两个重合的影子", "Separate two points with the same shadow", "三视图课件", "Illustrated lesson"),
    ("evidence-exam-30", "找出答卷里缺失的得分步骤", "Find the missing step in an exam solution", "限时自测", "Timed practice"),
    ("vector-witness-dialogue", "用一个向量证明两个空间不同", "Use one vector to tell two spaces apart", "引导式对话", "Guided dialogue"),
    ("linalg-review-routes", "只剩半小时，先复习哪一道题？", "With half an hour left, which problem comes first?", "复习规划", "Review plan"),
    ("quadratic-frame-essay", "坐标轴转了，那个点动了吗？", "Turn the axes. Did the point move?", "图解长文", "Illustrated essay"),
    ("pendulum-boundary-notebook", "摆角多大时，小角近似不再够准？", "When is the small-angle approximation no longer good enough?", "实验记录", "Lab notebook"),
    ("nyquist-evidence", "区分采样过慢与观察时间太短", "Distinguish slow sampling from a short observation", "研究证据", "Research brief"),
    ("sensor-failure-receipt", "根据一次失败修改滤波方案，再测一次", "Revise a filter after a failed test, then test again", "工程项目", "Design project"),
]

CSS = """
*{box-sizing:border-box}html{background:#faf8f1;color:#262924;font:100%/1.65 Georgia,"Songti SC","Noto Serif CJK SC",serif}
body{max-width:45rem;margin:auto;padding:0 clamp(1.15rem,5vw,3rem) 4rem}
header,footer{display:flex;justify-content:space-between;align-items:baseline;gap:1rem;font-size:.9rem}
header{border-bottom:1px solid #aaa99d;padding:1.2rem 0 .75rem}
h1,h2,p,figure{margin:0} h1{font-size:clamp(2rem,5vw,3.4rem);line-height:1.17;letter-spacing:-.025em;text-wrap:balance;max-width:18ch;margin:.5rem 0 1.15rem}
h2{font-size:1.4rem;line-height:1.35;margin:0 0 .5rem}
p{max-width:60ch}a{color:#245646;text-decoration:underline;text-underline-offset:.18em;text-decoration-thickness:1px}
a:hover{text-decoration-thickness:2px}a:focus-visible,summary:focus-visible{outline:2px solid #245646;outline-offset:3px}
.lead{padding:clamp(2.2rem,6vw,4rem) 0 1.85rem}
.kicker,figcaption,.genre,footer{color:#51564c;font-size:.88rem}
figure{display:grid;grid-template-columns:minmax(0,15rem) 1fr;align-items:center;gap:1rem;margin:1.1rem 0 1rem}
svg{display:block;width:100%;height:auto}figcaption{max-width:28ch}
.cta{font-size:1.12rem;font-weight:bold}
section+section,footer{border-top:1px solid #aaa99d;padding-top:1.4rem;margin-top:1.4rem}
ol{padding-left:2rem}li{padding:.48rem 0 .48rem .28rem}li::marker{color:#656858;font-variant-numeric:tabular-nums}
.genre{display:block}details{margin-top:.8rem}summary{cursor:pointer;color:#245646}details p{margin:.55rem 0}
code{font-size:.86em;overflow-wrap:anywhere}footer{flex-wrap:wrap}
@media(max-width:29rem){figure{display:block}svg{max-width:14rem}figcaption{max-width:none;margin-top:.2rem}}
"""


def page(en):
    def t(zh, eng):
        return eng if en else zh
    lang = t("zh-CN", "en")
    other = t("index.en.html", "index.html")
    title = t("一本实验读本", "A fieldbook for learning")
    fig = t("图 1　侧面看，一颗在上，一颗在下；从正上方看，两颗叠成一个点。", "Fig. 1. From the side, one bead sits above the other. From directly above, they appear as one dot.")
    rows = "".join(f'<li><a href="{slug}.html">{escape(t(zh, eng))}</a><span class="genre">{t(kind, ekind)}</span></li>' for slug, zh, eng, kind, ekind in STUDIES)
    return f"""<!doctype html>
<html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{title} · AI for Education</title><style>{CSS}</style>
<header><span>AI for Education</span><a href="{other}" lang="{t('en','zh-CN')}" hreflang="{t('en','zh-CN')}">{t('English','中文')}</a></header>
<main><section class="lead"><p class="kicker">{t('实验读本 · 开卷','A fieldbook · Opening question')}</p>
<h1>{t('影子重合，点也重合吗？','One shadow. Must it mean one point?')}</h1>
<p>{t('把两颗珠子穿在一根竖直的细线上。从正上方看，你能分辨它们相隔多远吗？','Thread two beads onto a vertical wire. Looking straight down, can you tell how far apart they are?')}</p>
<figure><svg aria-hidden="true" viewBox="0 0 236 110" xmlns="http://www.w3.org/2000/svg"><g stroke="#687065" fill="none"><path d="M49 9v85 M15 94h68 M148 75h53"/><circle cx="49" cy="29" r="6" fill="#245646"/><circle cx="49" cy="68" r="6" fill="#faf8f1" stroke-width="2"/><circle cx="175" cy="55" r="6" fill="#245646"/></g><g font-family="sans-serif" font-size="11" fill="#444c42" text-anchor="middle"><text x="49" y="108">{t('侧视','Side view')}</text><text x="175" y="92">{t('俯视','Top view')}</text></g></svg><figcaption>{fig}</figcaption></figure>
<a class="cta" href="column-space-3d-view.html">{t('翻开第一篇：换个角度看','Open the first study (in Chinese): change the view')} →</a></section>
<section><h2>{t('目录','Contents')}</h2><p>{t('线性代数期末复习占前五篇；后三篇转向测量、采样和设计。按手头的问题选读，不必从头学起。','The first five studies revisit linear algebra; the last three explore measurement, sampling and design. Start with any question. The studies themselves are in Chinese.')}</p>
<ol>{rows}</ol></section>
<section><h2>{t('怎样使用这本读本','Using the fieldbook')}</h2>
<p>{t('想把几篇串起来读？看','For a short sequence rather than a single study, see the ')}<a href="learning-path{t('','.en')}.html">{t('三篇连读路线','three-study reading path')}</a>{t('。','.')}</p>
<details><summary>{t('离线阅读，或找不到某一篇？','Offline reading or a missing chapter?')}</summary><p>{t('下载并完整解压仓库，在 examples 文件夹中双击 index.html。不要只保存目录页。若 GitHub 显示源代码，请打开解压后的本地文件；阅读不需要安装 Python。','Download and fully extract the repository, then open examples/index.en.html. The contents page alone does not include the studies. If GitHub shows source code, open the extracted file instead. No Python installation is needed for reading.')}</p></details>
<details><summary>{t('作者：制作自己的教材','For authors: make your own lesson')}</summary><p>{t('先选学习任务。要做互动课件，把解压仓库中的整个 skills/create-interactive-courseware 文件夹复制到个人 Codex 的 ~/.agents/skills/ 下。如果已经有同名目录，先停下核对版本，不要覆盖。','Choose a learning task first. For interactive courseware, copy the entire skills/create-interactive-courseware directory from the extract into ~/.agents/skills/ for personal Codex use. Stop if that directory already exists; do not overwrite it.')}</p>
<p>{t('在 Codex 中提出一个具体的错觉：“做一页电路课件。学生以为开关断开后电容电压会立刻归零。先让他们预测，再对照两个回路。”','Give Codex a specific misconception: “Make a circuit lesson. Students expect capacitor voltage to vanish the instant a switch opens. Ask for a prediction, then compare two circuits.”')}</p>
<a href="../docs/v4.5-installation{t('','.en')}.md">{t('八种技能的安装与示例命令（纯文本）','Installation and example commands for all eight skills (plain text)')}</a></details></section></main>
<footer><span>{title}</span><span>AI for Education</span></footer></html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, en in [("index.html", False), ("index.en.html", True)]:
        dest = OUT / filename
        data = page(en).encode()
        if args.check:
            if not dest.is_file() or dest.read_bytes() != data:
                raise SystemExit(f"Rebuild {dest.name}: python scripts/build_v45_shelf.py")
        else:
            dest.write_bytes(data)
