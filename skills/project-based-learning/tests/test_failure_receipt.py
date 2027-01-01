"""Engineering contracts + local-file rendering. Standalone: python tests/test_failure_receipt.py."""
from __future__ import annotations
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
EX=HERE/"examples/sensor_filter_project"
sys.path.insert(0,str(EX))
import acceptance as ac
import build_receipt as br


def test_receipts():
    failed=[]
    for fx in ("public","holdout"):
        rows=[ac.evaluate_impl(EX/(n+".py"),fx) for n in br.NAMES]
        assert all([r["id"] for r in row["checks"]]==[r["id"] for r in rows[0]["checks"]] for row in rows)
        assert all([(r["id"],r["threshold"]) for r in row["checks"]]==[(r["id"],r["threshold"]) for r in rows[0]["checks"]] for row in rows)
        assert all(row["first_failure"] is None for row in rows[2:])
        a,b=rows[:2]; assert a["metrics"]["step_rise_samples"]>b["metrics"]["step_rise_samples"]
        assert a["metrics"]["rmse_base"]<b["metrics"]["rmse_base"]
        assert a["first_failure"]["id"]=="chk-baseline-rmse"
        wit=a["first_failure"]["witness"]; assert (wit["count"],wit["largest_contributor"])==((44,43) if fx=="public" else (40,20))
        assert a["impl_sha256"]==hashlib.sha256((EX/"starter.py").read_bytes()).hexdigest()
        failed.append(a["fixture_sha256"])
    assert len(set(failed))==2
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);p=tmp/"mine.py";p.write_text((EX/"starter.py").read_text())
        h=ac.evaluate_impl(p)["impl_sha256"];p.write_text(p.read_text()+"\n")
        try: ac.evaluate_impl(p,"holdout",h)
        except ValueError as e:assert "SHA-256" in str(e)
        else:raise AssertionError("changed submission accepted")
        # Even a previously successful design cannot lend its pass to a comment-only revision.
        p.write_bytes((EX/'reference_solution.py').read_bytes())
        prior=ac.evaluate_impl(p); assert prior['first_failure'] is None
        p.write_bytes(p.read_bytes()+b'\n# next revision\n')
        try: ac.evaluate_impl(p,'holdout',prior['impl_sha256'])
        except ValueError as e: assert "submission SHA-256 mismatch" in str(e)
        else: raise AssertionError("old success followed the changed draft")
        fresh=ac.evaluate_impl(p); assert fresh['first_failure'] is None
        assert fresh['impl_sha256']!=prior['impl_sha256'] and fresh['fixture_sha256']==prior['fixture_sha256']
        for field,bad in [("smoothed","[True]*len(xs)"),("smoothed","[float('nan')]*len(xs)"),("smoothed","[float('inf')]*len(xs)"),("spikes","[0]*len(xs)"),("spikes","[False]")]:
            default={"smoothed":"xs","spikes":"[False]*len(xs)"};default[field]=bad
            p.write_text("def filter_stream(xs): return {'smoothed':"+default["smoothed"]+",'spikes':"+default["spikes"]+"}\n")
            assert ac.evaluate_impl(p)["first_failure"]["id"]=="chk-interface"
        for candidate,key in [("y=xs[1:]+xs[-1:]","smoothed"),("flags=[bool(xs and xs[-1]>0)]*len(xs)","spikes")]:
            p.write_text("def filter_stream(xs):\n y=list(xs);flags=[False]*len(xs)\n "+candidate+"\n return {'smoothed':y,'spikes':flags}\n")
            r=ac.evaluate_impl(p);assert r["first_failure"]["id"]=="chk-causal" and r["first_failure"]["witness"]["field"]==key
        # Reused output buffers are legal; snapshot each call before the next one mutates them.
        p.write_text("S=[];F=[]\ndef filter_stream(xs):\n S[:]=xs;F[:]=[bool(xs[-1]>0)]*len(xs) if xs else []\n return {'smoothed':S,'spikes':F}\n")
        r=ac.evaluate_impl(p)
        assert r["first_failure"]["id"]=="chk-causal" and r["first_failure"]["witness"]["field"]=="spikes"
        assert r["trace"]==ac.fixture("public")[0]["raw"]
        # Fake a filter attached to public time indices; the new direction/locations break it.
        p.write_text("def filter_stream(xs): return {'smoothed':[0.0 if i<60 else 10.0 for i in range(len(xs))], 'spikes':[i in (20,42,82) for i in range(len(xs))]}\n")
        assert ac.evaluate_impl(p)["checks"][3]["passed"] and not ac.evaluate_impl(p,"holdout")["checks"][3]["passed"]
        for role in ("student","reviewer"):
            blob=base64.b64decode(br.bundle(role));z=zipfile.ZipFile(io.BytesIO(blob));to=tmp/role;z.extractall(to)
            assert ("fixtures/holdout.json" in z.namelist())==(role=="reviewer")
            assert ("reference_solution.py" in z.namelist())==(role=="reviewer")
            assert ("second_design.py" in z.namelist())==(role=="reviewer")
            out=json.loads(subprocess.check_output([sys.executable,str(to/"acceptance.py"),"--impl",str(to/"starter.py")]))
            assert out["first_failure"]["witness"]["count"]==44
            if role=="reviewer":
                rr=json.loads(subprocess.check_output([sys.executable,str(to/"acceptance.py"),"--fixture","holdout","--impl",str(to/"starter.py"),"--expect-sha",out["impl_sha256"]]))
                assert rr["first_failure"]["witness"]["count"]==40
            trial=to/"fixtures/public.json";trial.write_bytes(trial.read_bytes()+b' ')
            broken=subprocess.run([sys.executable,str(to/"acceptance.py"),"--impl",str(to/"starter.py")],capture_output=True,text=True)
            assert broken.returncode and "fixture SHA-256" in broken.stderr
    print("PASS: 2 frozen fixtures × 4 builds; 2 independent feasible designs; typed, causal, hash and pack negatives.")


def test_interaction():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
        temp=Path(d);page_path=br.build(temp/"field.html");assert page_path.read_bytes()==br.build(temp/"again.html").read_bytes()
        exe=os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or shutil.which("chromium")
        browser=pw.chromium.launch(executable_path=exe)
        for w,h in [(1366,860),(390,844),(320,640)]:
            ctx=browser.new_context(viewport={"width":w,"height":h},offline=True);p=ctx.new_page()
            errors=[];requests=[]
            p.on("pageerror",lambda e:errors.append(str(e)));p.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
            p.on("request",lambda r:requests.append(r.url) if r.url.startswith(("http:","https:")) else None)
            p.goto(page_path.as_uri());assert p.locator("h1").inner_text()=="滤掉尖峰之后，误差去了哪里？"
            assert "0.8836" in p.locator('.observation:visible .big').inner_text()
            assert p.evaluate("document.documentElement.scrollWidth-innerWidth")==0
            svg=p.locator(".observation:visible .scope-svg:visible")
            assert "21.17" in svg.text_content()
            coords=svg.evaluate("""s=>{const peak=s.querySelector('circle.peak'), ys=[...s.querySelectorAll('line.grid')].flatMap(l=>[+l.getAttribute('y1'),+l.getAttribute('y2')]);return [+peak.getAttribute('cy'),Math.min(...ys),Math.max(...ys)]}""")
            assert coords[1]<coords[0]<coords[2]
            # Verify all line vertices, not just the one annotated peak. Grid extents
            # define the plotting area, including the trimmed time domain in step views.
            bound_check="""svg=>{
              const grid=[...svg.querySelectorAll('line.grid')].filter(e=>e.y1.baseVal.value===e.y2.baseVal.value);
              const lo=Math.min(...grid.map(e=>+e.getAttribute('y1'))),hi=Math.max(...grid.map(e=>+e.getAttribute('y2')));
              const left=grid[0].x1.baseVal.value,right=grid[0].x2.baseVal.value;
              return [...svg.querySelectorAll('path')].every(p=>[...p.getAttribute('d').matchAll(/[ML]([-0-9.]+) ([-0-9.]+)/g)].every(([,x,y])=>+y>=lo-.01 && +y<=hi+.01 && +x>=left-.01 && +x<=right+.01));}"""
            assert all(el.evaluate(bound_check) for el in p.locator('.scope-svg').all())
            if os.getenv("PBL_CAPTURE") and w in (1366,390):
                p.screenshot(path=str(EX/"proofs"/("desktop.png" if w==1366 else "mobile.png")))
            assert not p.locator('.controls').is_visible()
            p.locator('.switch-drawer summary').focus();p.keyboard.press('Enter')
            for button in ('[data-key=B]','[data-focus="2"]'):
                p.locator(button).focus();p.keyboard.press("Space")
            assert "3" in p.locator(".observation:visible .big").inner_text()
            assert "通过" in p.locator(".observation:visible .verdict").inner_text()
            p.get_by_text("写一张设计便签（不上传）",exact=True).focus();p.keyboard.press("Enter")
            p.locator("#save").click()
            assert p.locator("#status").inner_text()=="先写下你的决定。" and p.locator("#note").evaluate("n=>document.activeElement===n")
            assert "通过" in p.locator("#announce").inner_text()
            p.locator("#note").fill("保留首次越线约定；下一版先减小尖峰尾差。")
            source=p.inner_text('#draft-source')
            assert 'B · 真实阶跃' in source and ac.fixture('public')[1]['sha256']['public'][:8] in source
            # Change BOTH the selected implementation and witness after writing. The draft is still about B.
            for button in ('[data-key=A]','[data-focus="1"]'):
                p.locator(button).focus();p.keyboard.press("Space")
            assert source==p.inner_text('#draft-source')
            p.locator("#save").focus()
            with p.expect_download() as dw:p.keyboard.press("Enter")
            note=json.loads(Path(dw.value.path()).read_text());assert note["snapshot"]=="B" and note["check"]=="step" and note["type"]=="design-note-not-assessment"
            assert note['snapshot_origin']=='author-build' and note['snapshot_fixture']=='public'
            assert note['snapshot_impl_sha256']==hashlib.sha256((EX/'short_window.py').read_bytes()).hexdigest()
            assert note['snapshot_input_sha256']==ac.fixture('public')[1]['sha256']['public']
            assert p.inner_text('#status')=='已导出这版便签，未验收。'
            p.locator('#note').fill('修改解释但不换依据')
            assert p.inner_text('#status')=='草稿未导出，未验收。' and p.inner_text('#draft-source')==source
            p.locator('#note').fill('');p.locator('#note').fill('新便签，比较另一个峰')
            assert 'A · 孤立脉冲' in p.inner_text('#draft-source')
            with p.expect_download() as dw:p.get_by_text("↓ 学生包 ZIP",exact=True).click()
            assert "reference_solution.py" not in zipfile.ZipFile(dw.value.path()).namelist()
            p.get_by_text("复核台 · 教师结果与完整冻结包",exact=True).click()
            held=p.locator(".holdout svg:visible")
            assert held.count()==1 and held.evaluate(bound_check)
            sample=p.locator(".held-readout")
            assert sample.is_visible()
            assert all(v in sample.inner_text() for v in ("t=58", "Ⅰ：-2.76 u", "Ⅱ：-5.34 u", "相差 2.58 u", "不代表整体优劣"))
            assert held.locator(".tick").first.bounding_box()["height"]>=10
            assert p.evaluate("document.documentElement.scrollWidth-innerWidth")==0
            assert not requests and not errors,(requests,errors)
            ctx.close()
        ctx=browser.new_context(java_script_enabled=False,offline=True);p=ctx.new_page();p.goto(page_path.as_uri())
        assert "0.8836" in p.locator(".observation:visible").inner_text()
        assert not p.locator(".controls").is_visible() and not p.locator(".note-editor").is_visible()
        assert p.get_by_text("↓ 学生包 ZIP",exact=True).is_visible();ctx.close();browser.close()
    print("PASS: offline desktop/390/320; unclipped peak, keyboard states, real note + ZIP downloads; JS-disabled fallback retained.")


if __name__=="__main__":
    test_receipts();test_interaction()
