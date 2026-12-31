"""Compile a trusted, local lesson into a standalone HTML file."""

import argparse, html, json, re
from pathlib import Path

from math_build import prepare

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "assets/runtime"


def read(path):
    return path.read_text(encoding="utf-8")


def inline(text, tag):
    return re.sub("</" + tag, lambda m: "<\\/" + m[0][2:], text, flags=re.I)


def build(source, output, reveal=None, katex=None):
    data = json.loads(read(source))
    pages = data["pages"]
    if not pages or not data["title"].strip():
        raise ValueError("empty title or course")
    ids = [p["id"] for p in pages]
    if len(set(ids)) != len(ids) or any(
        not re.fullmatch("[a-z][a-z0-9-]*", i) for i in ids
    ):
        raise ValueError("use distinct lowercase slug IDs")
    for p in pages:
        if not p["title"] or not p["body"]:
            raise ValueError(p["id"])
    math_css = prepare(pages, katex)
    title = html.escape(data["title"])
    nav_parts = []
    last_chapter = None
    for i, p in enumerate(pages, 1):
        chapter = p.get("chapter")
        if chapter and chapter != last_chapter:
            if last_chapter is not None:
                nav_parts.append('<div class="toc-group"></div>')
            nav_parts.append(f'<div class="toc-title">{html.escape(chapter)}</div>')
            last_chapter = chapter
        nav_parts.append(f'<a href="#{p["id"]}">{i:02d}　{html.escape(p["title"])}</a>')
    nav = "".join(nav_parts)

    def heading(p):
        phase = html.escape(p.get("phase", ""))
        label = f'<div class="phase">{phase}</div>' if phase else ""
        return label + "<h1>" + html.escape(p.get("heading") or p["title"]) + "</h1>"

    body = "".join(
        f'<section id="{p["id"]}"><article>{heading(p)}{p["body"]}</article></section>'
        for p in pages
    )
    engine = css = ""
    if reveal:
        license_text = read(reveal / "LICENSE").replace("*/", "* /")
        engine = "/*" + license_text + "*/\n" + read(reveal / "dist/reveal.js")
        css = read(reveal / "dist/reveal.css")
    js = "\n".join(read(LIB / file) for file in ("motion.js", "course.js", "lab.js", "math-links.js"))
    model = source.with_suffix(".js")
    if model.exists():
        js += "\n;(()=>{\n" + read(model) + "\n})();"
    page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:; media-src data: blob:">
<title>{title}</title><style>{inline(css+read(LIB/'course.css')+read(LIB/'design.css')+math_css+read(LIB/'math.css'),'style')}</style>
<body><header><button id="menu" aria-expanded="false" aria-controls="toc">目录</button><strong>{title}</strong><button id="mode">连续阅读</button></header>
<nav id="toc" hidden>{nav}</nav>
<main><div class="reveal"><div class="slides">{body}</div></div></main>
<footer><span id="tip">单击正文推进 · ← 回退</span><span id="count"></span><span id="course-page-announcement" role="status" aria-live="polite" aria-atomic="true" style="position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap"></span><button id="prev" aria-label="上一页">←</button><button id="next" aria-label="下一页">→</button></footer>
<script>{inline(engine,'script')}</script><script>{inline(js,'script')}</script></body></html>"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--reveal", type=Path, help="local reveal.js distribution root")
    cli.add_argument("--katex", type=Path, help="local KaTeX package root for optional build-time LaTeX")
    args = cli.parse_args()
    build(args.source, args.output, args.reveal, args.katex)
