"""Use real files and three isolated browser contexts; no synthesized positive receipts."""
import json
import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PAGES = ("evidence-exam-30.html", "linalg-review-routes.html", "vector-witness-dialogue.html")


def click(page, selector):
    item = page.locator(selector)
    # File.text() and native disclosure events may finish after selection.
    # Keyboard must act on the actual ready, visible control, not a hidden target.
    expect(item).to_be_visible()
    expect(item).to_be_enabled()
    item.focus()
    expect(item).to_be_focused()
    item.press("Enter")


def download(page, selector, path):
    with page.expect_download() as event:
        click(page, selector)
    event.value.save_as(path)
    return json.loads(path.read_text(encoding="utf-8"))


def run(browser, directory, width):
    network, errors, contexts, pages = [], [], [], []
    for filename in PAGES:
        ctx = browser.new_context(viewport={"width": width, "height": 820}, offline=True, accept_downloads=True)
        contexts.append(ctx)
        if width == 320:
            ctx.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('disabled')}})")
        ctx.route("http://**/*", lambda route: (network.append(route.request.url), route.abort()))
        ctx.route("https://**/*", lambda route: (network.append(route.request.url), route.abort()))
        page = ctx.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((ROOT / "examples" / filename).as_uri())
        pages.append(page)
    exam, plan, tutor = pages
    request, route, same, new = (directory / (str(width) + n + ".json") for n in ("req","route","same","new"))
    exam.locator('[name=q3][value="0"]').check()
    click(exam, "#hand2")
    def original():
        return (exam.input_value("#log"),exam.inner_text("#auto"),exam.inner_text("#self"),exam.inner_text("#clock"),
                exam.locator('[name=q3][value="0"]').is_checked(),exam.locator('[name=q3][value="0"]').is_disabled())
    before = original()
    assert before[-2:] == (True,True)
    click(exam, "#exam-bookmark>summary")
    click(exam, "#exam-bookmark-preview")
    q = download(exam,"#exam-bookmark-download",request)
    assert (q["task"],q["verdict"]) == ("exam.q3","rejected")

    click(plan,"#rank-bookmark summary")
    plan.locator("#rank-file").set_input_files(request)
    click(plan,"#rank-cancel")
    expect(plan.locator("#rank-station")).to_be_hidden()
    click(plan,"#rank-bookmark summary")
    plan.locator("#rank-file").set_input_files(request)
    click(plan,"#rank-confirm")
    expect(plan.locator("#rank-download")).to_be_hidden()
    click(plan,"#rank-choose")
    r = download(plan,"#rank-download",route)
    assert (r["task"],r["kind"],r["parent"],r["origin"],r["verdict"]) == ("plan.rank","observation",q["event"],q["event"],"unscored")
    click(tutor,"#tutor-bookmark>summary")
    tutor.locator("#tutor-receipt-file").set_input_files(route)
    click(tutor,"#tutor-cancel")
    expect(tutor.locator("#tutor-station")).to_be_hidden()
    tutor.locator("#tutor-receipt-file").set_input_files(route)
    click(tutor,"#tutor-import")
    tutor.locator("#tutor-wx").fill("0")
    tutor.locator("#tutor-wy").fill("0")
    click(tutor,"#tutor-witness")
    expect(tutor.locator("#tutor-page")).to_contain_text("两边都")
    click(tutor,"#tutor-page summary")
    tutor.locator("#tutor-wx").fill("-1/3")
    click(tutor,"#tutor-witness")
    click(tutor,"#tutor-page summary")
    assisted = download(tutor,"#tutor-download",same)
    assert (assisted["task"],assisted["help"],assisted["verdict"]) == ("tutor.same","hint","accepted")
    click(tutor,"#tutor-new")
    tutor.locator("#tutor-k").fill("-2")
    tutor.locator("#tutor-z").fill("-6")
    tutor.locator("#tutor-choice").select_option("different")
    click(tutor,"#tutor-submit")
    click(tutor,"#tutor-page summary")
    fresh = download(tutor,"#tutor-download",new)
    assert (fresh["task"],fresh["help"],fresh["verdict"],fresh["parent"],fresh["origin"]) == ("tutor.different","none-reported","accepted",r["event"],q["event"])
    assert set(q)==set(r)==set(assisted)==set(fresh)==set("schema event attempt source task revision concept kind help verdict basis origin parent via".split())

    click(exam,"#exam-bookmark-return summary")
    inp=exam.locator("#exam-bookmark-file")
    notes=exam.locator("#exam-bookmark-notes li")
    inp.set_input_files(new)
    click(exam,"#exam-bookmark-cancel")
    expect(notes).to_have_count(0)
    for n, f in enumerate((new,same),1):
        inp.set_input_files(f)
        click(exam,"#exam-bookmark-confirm")
        expect(notes).to_have_count(n)
    assert "提示" in notes.last.inner_text() and notes.first.inner_text() != notes.last.inner_text()
    mutations = [
        (new.read_text(), "已记录"),
        (json.dumps(dict(fresh, verdict="rejected")), "不同内容"),
        (json.dumps(dict(fresh, raw="forbidden")), "无法读取"),
        ('{"schema":"edu-receipt/1",'+new.read_text().lstrip()[1:], "无法读取"),
        ("{", "无法读取"),
        (json.dumps(dict(fresh, event=q["attempt"], attempt=r["attempt"], origin=r["attempt"])), "没有对应原卷"),
    ]
    for i,(bad, explanation) in enumerate(mutations):
        path=directory / f"reject-{width}-{i}.json";path.write_text(bad)
        inp.set_input_files(path)
        expect(exam.locator("#exam-bookmark-result")).to_contain_text(explanation)
        expect(exam.locator("#exam-bookmark-confirm")).to_be_hidden()
        expect(notes).to_have_count(2)
    assert original()==before and not errors and not network, (errors,network)
    for page in pages:
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if os.getenv("ROUNDTRIP_SCREENS"):
        output=Path(os.environ["ROUNDTRIP_SCREENS"]);output.mkdir(parents=True,exist_ok=True)
        for label,page,anchor in zip(("exam","plan","tutor"),pages,("#exam-bookmark-notes","#rank-station","#tutor-page")):
            page.locator(anchor).scroll_into_view_if_needed()
            page.screenshot(path=output/f"{label}-{width}.png")
    for ctx in contexts:
        ctx.close()
    print(f"PASS {width}px: three fresh offline contexts, real three-work file journey, separate assisted/new responses, unchanged original, cancellation/replay/refusal.")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
        for width in (320,390,1366):
            run(browser,Path(td),width)
        browser.close()
