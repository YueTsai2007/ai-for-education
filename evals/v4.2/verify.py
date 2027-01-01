"""Recheck the fixed textbook case, including wrong-key and scoring controls."""
import argparse
import copy
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("Run this verifier without -O; it uses assertions.")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills/exam-prep-coach/scripts"))
from build_exam_studio import build_exam_html
from exam_engine import validate_exam, grade_and_triage

exam = json.loads((HERE / "exam.json").read_text(encoding="utf-8"))
notes = (HERE / "review.html").read_text(encoding="utf-8")
pages = [[1,9,15,25], [38,45,55,62], [73,81,88,95,104], [116,123,129,133,138,145]]
expected = [(str(c), str(s), str(p)) for c, chapter in enumerate(pages,1)
            for s,p in enumerate(chapter,1)]
assert re.findall(r"§(\d)\.(\d)　p\.(\d+)", notes) == expected
assert notes.count("遮答案做") == notes.count("<article>") == 4


def mul(a,b):
    return [[sum(u*v for u,v in zip(row,col)) for col in zip(*b)] for row in a]


def det(a):
    if len(a) == 1:
        return a[0][0]
    return sum((-1)**j * x * det([r[:j]+r[j+1:] for r in a[1:]])
               for j,x in enumerate(a[0]))


def math_checks():
    # Row operations and right multiplication, including reversal in the review.
    assert mul([[1,2],[1,3]],[[-1,-2],[1,1]]) == [[1,0],[2,1]]
    assert mul([[3,-2],[-1,1]],[[1,2],[1,3]]) == [[1,0],[0,1]]
    assert mul([[-1,3],[-1,2]],[[2,1],[1,1]]) == [[1,2],[0,1]]
    for t in (-2,0,1,2,3):
        assert det([[1,1,1],[1,t,1],[1,1,t]]) == (t-1)**2
    assert det([[2,0,1],[1,1,0],[0,3,1]]) == det([[2,0,3],[1,1,2],[0,3,4]]) == 5
    assert mul([[1,1,1],[2,2,2],[1,-1,0]],[[0,1],[0,1],[2,-2]]) == [[2,0],[4,0],[0,0]]
    assert det([[1,1],[1,-1]]) != 0
    assert mul([[1,0,2],[0,1,-1]],[[3,-2],[1,1],[0,1]]) == [[3,0],[1,0]]
    # Use sqrt(2) times Q to keep exact integer entries.
    q = [[1,1],[1,-1]]
    assert mul(q,q) == [[2,0],[0,2]]
    assert mul(mul(q,[[3,-2],[-2,3]]),q) == [[2,0],[0,10]]
    assert mul(mul(q,[[2,1],[1,2]]),q) == [[6,0],[0,2]]
    perm = [3,1,4,2]
    w = [2-1, 0-1, 2-0]
    return {"1-1":2, "1-2":3-2, "2-1":sum(x>y for i,x in enumerate(perm) for y in perm[i+1:]),
            "2-2":-(-2)*(-2)**3, "3-1":1, "3-2":(7-1)//3, "4-1":3, "4-2":sum(x*x for x in w)}


def check():
    assert not validate_exam(exam)["errors"]
    items = exam["items"]
    assert sum(i["target_minutes"] for i in items) == exam["total_minutes"] == 30
    for t in exam["topics"]:
        group = [it for it in items if it["topic_id"] == t["id"]]
        assert len(group) == 3 and sum(it["kind"]=="rubric_steps" for it in group)==1
    answers = math_checks()
    full = dict(answers=answers, rubric_checked={f"{i}-3":[0,1,2] for i in range(1,5)})
    result = grade_and_triage(exam, full)
    assert (result["auto_earned"], result["self_earned"]) == (40,60)
    assert grade_and_triage(exam, dict(answers=answers))["self_earned"] == 0
    for item in items:
        if item["id"] not in answers:
            continue
        wrong = copy.deepcopy(exam)
        it = next(i for i in wrong["items"] if i["id"] == item["id"])
        if it["kind"] == "numeric":
            it["answer"] += 1
        else:
            it["answer_index"] = (it["answer_index"] + 1) % len(it["options"])
        result = grade_and_triage(wrong, full)
        assert result["auto_earned"] == 35
        assert result["triage_ranking"][0]["topic_id"] == it["topic_id"]
    print("19 section anchors, math controls, 40+60 points, 8 wrong keys PASS")


def check_print_pdf(pdf):
    # Inspect the printed artifact, not the source DOM or its @page rule.
    if not shutil.which("pdftotext"):
        raise RuntimeError("PDF verification needs pdftotext (Poppler).")
    xml = subprocess.run(["pdftotext", "-enc", "UTF-8", "-bbox", "-", "-"],
                         input=pdf, stdout=subprocess.PIPE, check=True).stdout
    sheets = ET.fromstring(xml).findall(".//{*}page")
    assert len(sheets) == len(pages), f"expected 4 printed sheets, got {len(sheets)}"
    titles = ("线性方程组与矩阵", "方阵的行列式", "向量空间与线性方程组解的结构", "相似矩阵及二次型")
    worked = ("例题未知矩阵在哪一侧？", "例题参数什么时候使方阵不可逆？",
              "例题从两行读出整个解集", "例题同一个二次型，两种核对方法")
    answer_ends = ("(AB)⁻¹=B⁻¹A⁻¹。", "出现0=1，无解。", "否则产生矛盾行。", "仅半正定。")
    for chapter, (sheet, title, starts, example, end) in enumerate(
            zip(sheets, titles, pages, worked, answer_ends), 1):
        w, h = (float(sheet.attrib[k]) for k in ("width", "height"))
        # CSS mm→PDF points involves fractional-pixel rounding in Chromium.
        assert abs(w - 595.28) < 1 and abs(h - 841.89) < 1, (chapter, w, h)
        words = sheet.findall(".//{*}word")
        for word in words:
            x0, y0, x1, y1 = (float(word.attrib[key])
                               for key in ("xMin", "yMin", "xMax", "yMax"))
            assert -1 <= x0 < x1 <= w + 1 and -1 <= y0 < y1 <= h + 1, (
                f"sheet {chapter}: text outside A4", word.text, x0, y0, x1, y1)
        text = "".join("".join(sheet.itertext()).split())
        anchors = re.findall(r"§(\d+)\.(\d+)p\.(\d+)", text)
        assert anchors == [(str(chapter), str(i), str(start))
                            for i, start in enumerate(starts, 1)], (chapter, anchors)
        contrast = "重根对照" if chapter == 4 else "考场易错"
        for marker in (title, example, contrast, "遮答案做", "核对", end, f"{chapter:02d}/04"):
            assert marker in text, f"sheet {chapter}: missing {marker!r}"
    print("PDF: 4 A4 sheets; chapter titles, 19 section references, worked examples, exercises, answer endings and folios PASS")


def observe_page(page):
    problems = []
    page.on("pageerror", lambda exc: problems.append(str(exc)))
    # An offline context alone would silently accept unused or broken web assets.
    page.on("request", lambda req: problems.append(f"external resource: {req.url}")
            if req.url.startswith(("http:", "https:")) else None)
    page.on("requestfailed", lambda req: problems.append(f"failed: {req.url}: {req.failure}"))
    return problems


def browser_check(print_pdf=None):
    from playwright.sync_api import expect, sync_playwright
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        exam_file = Path(tmp) / "mock.html"
        exam_file.write_text(build_exam_html(exam), encoding="utf-8")
        b = pw.chromium.launch(executable_path=shutil.which("chromium"))
        review = b.new_page(offline=True)
        review_errors = observe_page(review)
        review.goto((HERE / "review.html").as_uri())
        review.emulate_media(media="print")
        review.evaluate("document.fonts.ready")
        pdf = review.pdf(prefer_css_page_size=True, print_background=True,
                         display_header_footer=False)
        if print_pdf:
            print_pdf.write_bytes(pdf)
        check_print_pdf(pdf)
        assert not review_errors, review_errors
        review.close()
        for width in (1366,390,320):
            p = b.new_page(offline=True,viewport={"width":width,"height":800})
            errors = observe_page(p)
            p.goto((HERE / "review.html").as_uri())
            p.evaluate("document.fonts.ready")
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), width
            p.goto(exam_file.as_uri())
            p.evaluate("document.fonts.ready")
            assert p.locator(".step-box:visible, #cheat-panel:visible").count() == 0
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), width
            p.click("#btn-timer-toggle")
            expect(p.locator("#timer-display")).not_to_have_text("30:00", timeout=4000)
            assert p.inner_text("#timer-display").startswith("29:")
            p.click("#btn-timer-toggle")
            for k,v in math_checks().items():
                if p.locator("#ans-"+k).count():
                    p.fill("#ans-"+k,str(v))
                else:
                    p.check(f'input[name="ans-{k}"][value="{v}"]')
            if width == 390:
                p.click("#mode-study")
                p.click("#mode-mock")
                assert p.locator("#study-used").is_visible()
                assert p.locator("#cheat-panel").is_hidden()
            p.click("#btn-submit")
            assert p.locator("#ans-1-2").is_disabled()
            assert p.locator('input[name="ans-1-1"]').first.is_disabled()
            def score():
                return json.loads(p.input_value("#handoff-json"))
            assert score()["study_opened_before_submit"] == (width == 390)
            assert score()["auto_earned"] == 40 and score()["self_earned"] == 0
            for box in p.locator(".step-chk").all():
                box.check()
            assert score()["self_earned"] == 60 and score()["auto_earned"] == 40
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), width
            assert p.locator("math").count() == 3
            assert not errors, errors
            print(width, "offline PASS")
            p.close()
        b.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser",action="store_true")
    parser.add_argument("--print-pdf", type=Path, metavar="PATH",
                        help="keep the actual review PDF generated by --browser")
    args = parser.parse_args()
    if args.print_pdf and not args.browser:
        parser.error("--print-pdf requires --browser")
    check()
    if args.browser:
        browser_check(args.print_pdf)
