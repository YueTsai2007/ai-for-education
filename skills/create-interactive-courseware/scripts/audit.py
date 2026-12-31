"""Offline regression checks for trusted pages built with this skill."""

import argparse, json, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from audit_states import ANCHOR_CHECK


def audit(browser, path, width, height, shots=None):
    errors = []
    page = browser.new_page(viewport=dict(width=width, height=height), offline=True)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
        ),
    )
    page.on(
        "console", lambda m: errors.append(m.text[:180]) if m.type == "error" else None
    )
    page.set_default_timeout(2500)
    try:
        page.goto(path.resolve().as_uri())
        page.wait_for_function("() => !window.Reveal || deck.isReady()")
        page.evaluate("document.fonts.ready")
        errors.extend(page.evaluate("""()=>{
          let ids=Array.from(document.querySelectorAll('[id]'),e=>e.id),bad=[];
          if(new Set(ids).size!==ids.length)bad.push('duplicate ID');
          for(let e of document.querySelectorAll('img'))if(!e.naturalWidth)bad.push('image missing');
          if(document.querySelector('.katex-error,merror,mjx-merror'))bad.push('math error');
          return bad
        }"""))
        errors.extend(page.evaluate(ANCHOR_CHECK))
        n = page.locator(".slides>section").count()
        assert n > 0, "missing pages"
        for i in range(n):
            section = page.locator(".slides>section").nth(i)
            assert (
                section.is_visible()
                and section.get_attribute("class")
                and "active" in section.get_attribute("class")
            ), f"nav {i}"
            for el in section.locator("details").all():
                el.evaluate("(e)=>e.open=true")
            issues = section.evaluate("""s=>{
              const errors=[];
              for(const e of [s,...s.querySelectorAll('article,div,form,details,h1,p,output')]){
                if(e.scrollWidth>e.clientWidth+2 && e.clientWidth)errors.push('width '+e.tagName);
                if(e.scrollHeight>e.clientHeight+2 && getComputedStyle(e).overflowY==='hidden')errors.push('clipped')
              }
              for(const svg of s.querySelectorAll('svg')){
                if(/NaN|Infinity/.test(svg.outerHTML))errors.push('invalid SVG');
                let r=svg.getBoundingClientRect();
                if(r.width<=10||r.height<=10)errors.push('SVG collapsed');
                const boxes=[];
                for(let t of svg.querySelectorAll('text')){
                  let b=t.getBoundingClientRect();
                  if(b.width<=0||b.height<=0||parseFloat(getComputedStyle(t).opacity||'1')<=0)continue;
                  if(b.left<r.left-1||b.right>r.right+1||b.bottom>r.bottom+1||b.top<r.top-1)errors.push('SVG text bounds');
                  boxes.push(b);
                }
                for(let a=0;a<boxes.length;a++){
                  for(let b=a+1;b<boxes.length;b++){
                    const x=Math.min(boxes[a].right,boxes[b].right)-Math.max(boxes[a].left,boxes[b].left);
                    const y=Math.min(boxes[a].bottom,boxes[b].bottom)-Math.max(boxes[a].top,boxes[b].top);
                    if(x>2&&y>2)errors.push('SVG text overlap');
                  }
                }
              }
              return errors.map(x=>s.id+' '+x)
            }""")
            errors.extend(issues)
            if shots:
                shots.mkdir(exist_ok=True, parents=True)
                section.screenshot(path=str(shots / f"{path.stem}-{width}-{i+1}.png"))
            for button in section.locator("[data-feedback]").all():
                button.click()
                assert button.locator("..").locator(
                    "[role=status]"
                ).inner_text() == button.get_attribute("data-feedback"), "feedback"
            for lab in section.locator("[data-lab]").all():
                original = lab.get_attribute("data-values")
                lab.locator(".save").click()
                assert lab.locator(".saved").inner_text(), "comparison"
                for slider in lab.locator("input[type=range]").all():
                    for end in ("min", "max"):
                        slider.evaluate(
                            "(s,k)=>{s.value=s[k];s.dispatchEvent(new Event('input'))}",
                            end,
                        )
                        assert all(
                            isinstance(v, (float, int))
                            for v in json.loads(lab.get_attribute("data-values"))
                        ), "numeric"
                        assert (
                            "NaN" not in lab.inner_text()
                            and "NaN" not in lab.locator("svg").inner_html()
                        ), "NaN"
                lab.locator(".reset").click()
                assert original == lab.get_attribute("data-values"), "reset"
                lab.locator(".step").click()
                lab.locator(".back").click()
                lab.locator(".play").click()
                page.wait_for_timeout(240)
                assert original != lab.get_attribute("data-values"), "play"
                lab.locator(".play").click()
                lab.locator(".reset").click()
            for f in section.locator("form[data-answer]").all():
                for value, ok in [
                    ("9999999", False),
                    (f.get_attribute("data-answer"), True),
                ]:
                    f.locator("input").fill(value)
                    f.locator("button").click()
                    result = f.locator("[role=status]").inner_text()
                    assert result and result.startswith("正确") == ok, "grading"
            if i + 1 < n:
                page.locator("#next").click()
        print_ok = page.evaluate("""()=>{
          const ds=Array.from(document.querySelectorAll('details'));
          if(!ds.length)return true;
          ds.forEach(d=>d.open=false);
          window.dispatchEvent(new Event('beforeprint'));
          const allOpen=ds.every(d=>d.open);
          window.dispatchEvent(new Event('afterprint'));
          const allClosed=ds.every(d=>!d.open);
          return allOpen && allClosed;
        }""")
        if not print_ok:
            errors.append("print details expand")
        page.locator("#menu").click()
        page.locator("#toc a").first.click()
        page.wait_for_function(
            "() => document.querySelector('.active')===document.querySelector('.slides>section')"
        )
        page.locator("#mode").click()
        assert page.locator(".slides>section:visible").count() == n, "reading"
        page.locator("#mode").click()
        if n > 1:
            page.locator("#next").click()
            page.reload()
            page.wait_for_function(
                "() => document.querySelectorAll('.slides>section')[1].classList.contains('active')"
            )
            page.locator("#prev").click()
    except Exception as exc:
        errors.append(str(exc)[:700])
    finally:
        page.close()
    return errors


def launch(p):
    exe = shutil.which("chromium") or shutil.which("google-chrome")
    return p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", nargs="+", type=Path)
    cli.add_argument("--shots", type=Path)
    cli.add_argument("--state-plan", type=Path, help="run declared independent states instead of the legacy sweep")
    cli.add_argument("--evidence", type=Path, help="named-state reports, screen PNGs and print PDFs")
    cli.add_argument("--baseline", type=Path, help="compare to a known-good same-environment evidence directory")
    cli.add_argument("--max-pixel-diff", type=float, default=0.0, help="allowed changed-pixel fraction, 0–1")
    cli.add_argument("--viewport", action="append", metavar="WIDTHxHEIGHT", help="repeat for named states")
    args = cli.parse_args()
    if args.state_plan and (len(args.files)!=1 or not (args.evidence or args.shots)):
        cli.error("--state-plan needs one course and --evidence DIR")
    if not args.state_plan and (args.evidence or args.baseline or args.viewport):
        cli.error("--evidence, --baseline and --viewport require --state-plan")
    if args.state_plan:
        from audit_states import run, read_plan, viewports, record_unavailable
        read_plan(args.state_plan)
        views=viewports(args.viewport)
        destination=args.evidence or args.shots
        if args.baseline and destination.resolve()==args.baseline.resolve():
            cli.error("--evidence must not overwrite its --baseline")
    failed = False
    with sync_playwright() as p:
        try:
            b = launch(p)
        except Exception as exc:
            if not args.state_plan:
                raise
            record_unavailable(args.files[0], args.state_plan, destination, exc)
            raise SystemExit("Browser unavailable; no screenshots captured. See "+str(destination/"report.json"))
        if args.state_plan:
            try:
                result=run(b,args.files[0],args.state_plan,args.evidence or args.shots,views,args.baseline,args.max_pixel_diff)
            finally:
                b.close()
            raise SystemExit(result)
        for f in args.files:
            for w, h in [(1366, 768), (390, 844), (320, 640), (844, 390)]:
                problems = audit(b, f, w, h, args.shots)
                print(f, w, problems[:5] or "PASS", flush=True)
                failed |= bool(problems)
        b.close()
    raise SystemExit(int(failed))
