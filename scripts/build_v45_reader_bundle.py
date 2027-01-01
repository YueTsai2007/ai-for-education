"""Build an offline, deterministic zip. The contents page never reads student data."""
import argparse
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
WORKS = ("evidence-exam-30.html", "linalg-review-routes.html", "vector-witness-dialogue.html")
STYLE = """
:root{color-scheme:light;background:#faf8f3;color:#272923;font:18px/1.75 Georgia,"Noto Serif CJK SC",serif}
*{box-sizing:border-box}body{max-width:40rem;margin:auto;padding:2rem clamp(1rem,5vw,3rem) 4rem}
header{border-bottom:1px solid #a8a49a;padding-bottom:.65rem}header a{float:right}
h1{font-size:clamp(1.75rem,5vw,2.55rem);line-height:1.2;margin:1.5rem 0 1rem}h2{font-size:1.25rem}
ol{padding-left:1.65rem}li{padding:.65rem 0}li p{margin:.25rem 0}
a{color:#305c54;text-underline-offset:.2em}a:focus-visible,summary:focus-visible{outline:3px solid #694723;outline-offset:3px}
aside,details{border-top:1px solid #bdb9af;padding-top:.8rem;margin-top:1.2rem}summary{cursor:pointer}
.skip{position:absolute;left:-9999px}.skip:focus{position:static}
"""
TEXT = {
    "zh-CN": ("跳至正文","线性代数 · 三章学习路径","两个坐标对上，就够了吗？",
        "把这页当书签，保留打开。每章在新标签页打开；读完回到这里，再翻下一章。无需下载或传递任何学习记录。",
        ("做一道判断题","选一个值得复习的问题","为判断找一个证人"),
        ("打开证据卷，作答 Q3 并交卷。保留这张原卷；不要靠重开文件恢复分数。",
         "在复习路线中找“秩”和“空间”：两个向量组的秩一样，就一定张成同一个平面吗？",
         "打开向量练习，试着给出能验证或推翻判断的证据。再回到原卷标签，重新解释自己的第一反应。"),
        "新标签页","如果一章打不开","请完整解压并保持文件在同一个文件夹，然后重开本目录。也可以现在用纸笔继续：向量 (1, 0, 1) 和 (1, 0, 0) 的前两个坐标相同。它们相等吗？哪一个坐标是证据？",
        "可选：把学习札记带回原卷","只有你主动导出文件、在下一页选择该文件并确认，札记才会传过去。回执只说明来源页报告了什么，不证明独立完成，也不改原分数。原卷若已关闭，请独立练习或另开新卷。"),
    "en": ("Skip to text","Linear algebra · A three-chapter route","Are two matching coordinates enough?",
        "Keep this contents page as a bookmark. Each chapter opens in a new tab; return here for the next one. Reading requires no downloads or transfer of learning records. The works themselves retain their original language options.",
        ("Make a judgment","Choose the question worth revisiting","Find a witness"),
        ("Open the evidence exam, attempt Q3 and submit. Keep that original exam open; reopening the file will not restore its score.",
         "Look for rank and span in the review route. If two sets of vectors have the same rank, must they span the same plane?",
         "In the vector exercise, find evidence that supports or overturns a judgment. Switch back to your original exam tab and explain your first response."),
        "new tab","If a chapter will not open","Extract all files into the same folder and reopen the contents. Or keep working on paper: (1, 0, 1) and (1, 0, 0) match in their first two coordinates. Are they equal? Which coordinate settles it?",
        "Optional: take a study note back","A note moves only if you export it, select the file on the receiving page and confirm. A receipt reports a source page’s claim, not proof of unaided work, and does not alter the original score. If the original exam was closed, continue independently or start a new exam.")
}

def page(lang):
    skip,book,title,intro,labels,descs,new,missing,fallback,note,transfer = TEXT[lang]
    other, link = ("English","learning-path.en.html") if lang=="zh-CN" else ("中文","learning-path.html")
    rows = "".join(f'<li><a href="{file}" target="_blank" rel="noopener">{label} <small>({new})</small></a><p>{desc}</p></li>' for file,label,desc in zip(WORKS,labels,descs))
    return (f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{STYLE}</style>'
            f'<body><a class="skip" href="#text">{skip}</a><header>{book} <a href="{link}">{other}</a></header><main id="text" tabindex="-1"><h1>{title}</h1><p>{intro}</p><nav aria-label="{book}"><ol>{rows}</ol></nav>'
            f'<aside><h2>{missing}</h2><p>{fallback}</p></aside><details><summary>{note}</summary><p>{transfer}</p></details></main></body></html>\n').encode()

def pages():
    return {"learning-path.html":page("zh-CN"),"learning-path.en.html":page("en")}

def build(dest, shelf=False):
    def asset(name):
        path = EX/name
        if path.is_symlink(): raise ValueError(f'Symlink not permitted: {name}')
        return path.read_bytes()
    files = pages()
    for name in WORKS:
        files[name] = asset(name)
    if shelf:
        # The eight-work shelf owns its list; bundle its local dependencies, not the full repository.
        from html.parser import HTMLParser
        from urllib.parse import urlsplit, unquote
        class Links(HTMLParser):
            def handle_starttag(self, tag, attrs):
                for key, value in attrs:
                    if key not in ('href','src') or not value: continue
                    u = urlsplit(value)
                    if u.scheme or u.netloc or not u.path: continue
                    name = unquote(u.path).removeprefix('./')
                    allowed = {*WORKS, 'index.html', 'index.en.html', 'learning-path.html', 'learning-path.en.html',
                               'column-space-3d-view.html', 'nyquist-evidence.html', 'pendulum-boundary-notebook.html',
                               'quadratic-frame-essay.html', 'sensor-failure-receipt.html'}
                    if name not in allowed or (EX/name).is_symlink():
                        raise ValueError(f'Unapproved shelf target: {name}')
                    if name not in files:
                        files[name] = asset(name)
        for entry in ('index.html','index.en.html'):
            # Reader ZIP has a different directory layout, and no skill sources.
            source = asset(entry).decode('utf-8')
            if entry == 'index.en.html':
                offline = '<details><summary>Offline reading or a missing chapter?</summary><p>Fully extract this reading ZIP and open index.en.html in its root folder. Keep all files together; no Python installation is needed.</p></details>'
                author = '<details><summary>For authors: make your own lesson</summary><p>This reading package does not contain the skills. To install the skills or build your own learning materials, use the installation guide in the complete source repository.</p></details>'
                offline_summary, author_summary = 'Offline reading or a missing chapter?', 'For authors: make your own lesson'
            else:
                offline = '<details><summary>离线阅读，或找不到某一篇？</summary><p>完整解压阅读包，在根目录中双击 index.html。请把所有文件保留在同一文件夹；阅读不需要安装 Python。</p></details>'
                author = '<details><summary>作者：制作自己的教材</summary><p>本阅读包不包含技能。若需安装技能或生成自己的教材，请使用完整源码仓库中的安装指南。</p></details>'
                offline_summary, author_summary = '离线阅读，或找不到某一篇？', '作者：制作自己的教材'
            for summary, replacement in ((offline_summary, offline), (author_summary, author)):
                source, replaced = re.subn(r'<details><summary>' + re.escape(summary) +
                                           r'</summary>.*?</details>', lambda _: replacement,
                                           source, flags=re.DOTALL)
                if replaced != 1:
                    raise ValueError(f'Expected exactly one section for {summary!r} in {entry}')
            files[entry] = source.encode('utf-8')
            Links().feed(files[entry].decode())
    else:
        files['index.html'] = files['learning-path.html']
    dest.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(dest,'w') as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,(1980,1,1,0,0,0)); info.create_system=3; info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path); p.add_argument('--shelf',action='store_true')
    p.add_argument('--refresh-pages',action='store_true')
    a=p.parse_args()
    if not (a.output or a.refresh_pages): p.error('use --output FILE or --refresh-pages')
    if a.refresh_pages:
        for n,b in pages().items(): (EX/n).write_bytes(b)
    if a.output: build(a.output,a.shelf)
