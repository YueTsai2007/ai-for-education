"""Regression controls for the evidence spread. Run with Python, no pytest needed."""
import copy
import csv
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
CASE = SKILL / "examples" / "nyquist_evidence"
sys.path.insert(0, str(SKILL / "scripts"))
from verify_repro import validate_study, _compare_publication
from build_reading_brief import build_brief_html


def check_rows(csv_text, results, summary):
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert len(rows) == 606
    assert len(summary) == 6 and {(r[0],r[1]) for r in summary} == {(f,k) for f in (16,7) for k in (40,80,160)}
    for hz in (7, 16):
        for k in (40, 80, 160):
            group = [r for r in rows if (int(r["fs_Hz"]), int(r["half_span_samples"])) == (hz, k)]
            assert [int(r["index"]) for r in group] == list(range(101))
            rss, alt_rss = [], []
            for i, r in enumerate(group):
                t, y, x, alt, res = (float(r[key]) for key in (
                    "time_s", "reconstruction", "input_5Hz", "alternative_2Hz", "residual_reconstruction_minus_input"))
                assert math.isclose(t, i / 100, abs_tol=1e-15)
                assert max(abs(x-math.cos(10*math.pi*t)), abs(alt-math.cos(4*math.pi*t))) < 1e-14
                assert res == y - x, "Residual is inconsistent with unrounded inputs"
                # Independent direct sum in normalized coordinates; take the same
                # center as the specified physical-time implementation.
                center = round(t/(1/hz))
                def term(n):
                    u = t * hz - n
                    s = 1. if u == 0 else math.sin(math.pi*u)/(math.pi*u)
                    return math.cos(10*math.pi*n/hz) * s
                assert abs(y - math.fsum(term(n) for n in range(center-k, center+k+1))) < 4e-13
                assert abs(res) < (.014 if hz == 16 else 2.1), "zoom would clip data"
                rss.append(res * res)
                alt_rss.append((y-alt)**2)
            case_summary = next(r for r in summary if r[:2] == [hz,k])
            for squares, field, value in [(rss,"rmse",case_summary[2]), (alt_rss,"alt_rmse",case_summary[3])]:
                independent = math.sqrt(math.fsum(squares) / len(group))
                assert math.isclose(independent, results[f"{field}_{hz}_{k}"], rel_tol=1e-13)
                assert math.isclose(independent, value, rel_tol=1e-13), "Summary differs from raw rows"


def test_numeric():
    study = json.loads((CASE / "study.json").read_text())
    res = validate_study(study, CASE)
    assert not res["errors"], res["errors"]
    run = res["runs"]["safe"]["output"]
    m, ev = run["metrics"], run["evidence"]
    csv_bytes = subprocess.check_output([sys.executable, str(CASE / "repro.py"), "--csv"])
    assert csv_bytes.decode() == ev["csv"]
    assert hashlib.sha256(csv_bytes).hexdigest() == ev["manifest"]["sha256_csv_utf8_lf"]
    assert ev["manifest"]["original_author_code_run"] is False
    seal = res["runs"]["safe"]["publication"]
    assert _compare_publication(run, seal)[0] is None
    frozen = seal["output"]
    check_rows(frozen["evidence"]["csv"], frozen["metrics"], frozen["evidence"]["summary"])
    assert hashlib.sha256((CASE/"published_output.json").read_bytes()).hexdigest()==study_hash("output_sha256")
    within=copy.deepcopy(run); within["evidence"]["samples"][1][1] += 2e-14
    message, parity = _compare_publication(within,seal)
    assert message is None and not parity["exact_numeric_replay"] and parity["changed_floats"]>0
    assert "exact replay" in _compare_publication(within,seal,True)[0]
    forged = copy.deepcopy(run); forged["evidence"]["manifest"]["interpreter"] = "forged"
    assert "interpreter" in _compare_publication(forged, seal)[0]
    forged = copy.deepcopy(run); forged["evidence"]["samples"][1][1] += .000001
    assert "output differs" in _compare_publication(forged, seal)[0]
    forged = copy.deepcopy(run); forged["evidence"]["manifest"]["dependencies"] = "unknown"
    assert "manifest differs" in _compare_publication(forged, seal)[0]
    # A forged captured label is detected by the pinned raw seal and full-output
    # fingerprints at load time, or by the exact digest comparison.
    forged_seal = copy.deepcopy(seal); forged_seal["output"]["evidence"]["manifest"]["interpreter"] = "forged"
    assert "exact replay" in _compare_publication(run, forged_seal,True)[0]
    check_rows(ev["csv"], m, ev["summary"])
    assert m["rmse_7_80"] < m["rmse_7_160"] < m["rmse_7_40"]  # no monotonicity claim
    # Not only eight plotted points. Wrong frequency 3 Hz clearly fails this evidence.
    def collision(f):
        return max(abs(math.cos(2*math.pi*5*n/7)-math.cos(2*math.pi*f*n/7)) for n in range(-100,101))
    assert collision(2) < 2e-13 and collision(3) > 1
    # Corrupt one plot value to its 4-decimal rendering; row checks must reject it.
    r = list(csv.reader(io.StringIO(ev["csv"])))
    r[14][6] = format(float(r[14][6]), ".4f")
    st = io.StringIO(); csv.writer(st).writerows(r)
    try: check_rows(st.getvalue(), m, ev["summary"])
    except AssertionError as exc: assert "Residual" in str(exc)
    else: raise AssertionError("Rounded inputs silently accepted")
    swapped = copy.deepcopy(ev["summary"]); swapped[-1][-1] = swapped[-1][-2]
    try: check_rows(ev["csv"], m, swapped)
    except AssertionError as exc: assert "Summary" in str(exc)
    else: raise AssertionError("Swapped RMSE references silently accepted")
    bad = copy.deepcopy(study); bad["claims"][1]["experiments"] = ["alias"]
    assert any("expected experiment evidence" in msg for msg in validate_study(bad, CASE)["errors"])
    with tempfile.TemporaryDirectory() as td:
        target = Path(td)
        for name in ("bench.js","study.json","repro.py","published_run.json","published_output.json"):
            shutil.copy(CASE / name, target / name)
        source = (target/"repro.py").read_text()
        for wrong, message in [
            (source.replace('"sha256_csv_utf8_lf": sha(data_csv.encode())', '"sha256_csv_utf8_lf": "fake"'), "fingerprint"),
            (source.replace("summary.append([fs, k, err, alt_err])","summary.append([fs, k, alt_err, err])"), "summary value"),
            (source.replace("tone(2, n / 7)", "tone(3, n / 7)"), "sample_difference_7"),
            (source.replace("manifest = {", "records[12][-1] *= -1\n    manifest = {"), "plot row 13"),
            (source.replace('"csv_data_rows": len(records)', '"csv_data_rows": 101'), "row count")]:
            (target / "repro.py").write_text(wrong)
            try: build_brief_html(target / "study.json")
            except ValueError as exc: assert message in str(exc), str(exc)
            else: raise AssertionError("Unverified build passed")
        (target / "repro.py").write_text(source)
        capture = target / "published_run.json"
        original_capture = capture.read_bytes()
        capture.write_text(capture.read_text().replace('"csv_data_rows": 606', '"csv_data_rows": 605'))
        try: build_brief_html(target / "study.json")
        except ValueError as exc: assert "publication fingerprint" in str(exc)
        else: raise AssertionError("Tampered publication manifest accepted")
        capture.write_bytes(original_capture)
        raw = target / "published_output.json"
        raw.write_bytes(raw.read_bytes() + b" ")
        try: build_brief_html(target / "study.json")
        except ValueError as exc: assert "full output fingerprint" in str(exc)
        else: raise AssertionError("Altered full publication bytes accepted")
    print("PASS: 606 independent finite sums / residuals, 12 RMSE comparisons; wrong ghost, link, precision, summary, row/probe parity, row count and stale hashes rejected")


def study_hash(field="sha256"):
    return json.loads((CASE/"study.json").read_text())["interactive_lab"]["publication"][field]


def test_browser():
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        artifact = os.environ.get("EVIDENCE_ARTIFACT")
        path = Path(artifact).resolve() if artifact else Path(td) / "evidence.html"
        if not artifact: path.write_text(build_brief_html(CASE / "study.json"))
        exe = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = pw.chromium.launch(executable_path=exe)
        for width,height in ((1366,768),(390,844),(320,640)):
            page = browser.new_page(offline=True, viewport={"width":width, "height":height})
            errors=[]; external=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("console",lambda c:errors.append(c.text) if c.type=="error" else None)
            page.on("request",lambda r:external.append(r.url) if not r.url.startswith(("file:", "blob:")) else None)
            page.goto(path.as_uri()); page.locator('#witness circle').first.wait_for()
            assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
            circles = page.locator('#witness circle').evaluate_all("(xs)=>xs.map(x=>[x.getAttribute('cx'),x.getAttribute('cy')])")
            assert len(circles) == 8
            shots = os.environ.get("EVIDENCE_SCREENSHOTS")
            if shots:
                d = Path(shots); d.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(d / f"opening-{width}.png"))
            assert '仅显示实线' in page.locator('#witness-key').inner_text()
            page.locator('[data-tone="2"]').focus();page.keyboard.press('Enter')
            assert page.locator('[data-tone="2"]').get_attribute("aria-pressed")=="true"
            assert '仅显示虚线' in page.locator('#witness-key').inner_text()
            page.click('[data-tone=both]')
            assert '叠加实线' in page.locator('#witness-key').inner_text()
            assert page.locator('#witness polyline').count()==2
            assert page.locator('#witness').evaluate("""s => [...s.querySelectorAll('circle')].every(c =>
                [...s.querySelectorAll('polyline')].every(p => [...p.points].some(q =>
                    Math.abs(q.x-Number(c.getAttribute('cx')))<.01 && Math.abs(q.y-Number(c.getAttribute('cy')))<.01)))""")
            assert circles==page.locator('#witness circle').evaluate_all("(xs)=>xs.map(x=>[x.getAttribute('cx'),x.getAttribute('cy')])")
            page.locator('details.prediction summary').click()
            page.locator('[data-bet=both]').click()
            assert "7 Hz" in page.locator('#bet-note').inner_text()
            page.locator('#rate-wrap summary').click()
            page.select_option('#fixed-fs','7')
            assert page.locator('.metric b').all_text_contents()==["0.997509","0.996111"]
            page.select_option('#new-k','80')
            expect(page.locator('.metric b').nth(1)).to_have_text("0.995009")
            page.click('[data-mode=rate]'); assert page.locator('#fixed-k').is_visible()
            assert page.locator('.metric b').all_text_contents()==["0.001481","0.996111"]
            points=page.locator('.panel').first.locator('svg').last.locator('polyline')
            initial=points.get_attribute('points')
            before=page.locator('#probe-rows').inner_text()
            page.check('#zoom')
            assert points.get_attribute('points') != initial
            assert '未放大' in page.locator('.panel').nth(1).locator('figcaption').last.inner_text()
            assert '共同纵轴' not in page.locator('#pair').inner_text()
            assert before==page.locator('#probe-rows').inner_text()
            page.locator('#time').focus();page.keyboard.press('ArrowRight')
            assert page.locator('#time-value').inner_text()=="0.14 s" and before!=page.locator('#probe-rows').inner_text()
            if shots:
                page.locator('#pair').scroll_into_view_if_needed()
                page.screenshot(path=str(d / f"residual-{width}.png"))
            # The live view is a selection, not another run. Each panel points to its own frozen row.
            for j,expected in enumerate((["16","160","0.001481229"],["7","160","0.9961115"])):
                link=page.locator('.panel .metric a').nth(j);link.focus();page.keyboard.press('Enter')
                target=page.locator(':target');assert target.locator('td').all_text_contents()[:3]==expected,(target.inner_text(),expected)
                assert target.evaluate("e=>document.activeElement===e") and target.is_visible()
            source=page.locator('#claim-theorem a')
            assert source.get_attribute('href')==json.loads((CASE/'study.json').read_text())['paper']['url']
            assert page.locator('#claim-indistinguishable a[href^=http]').count()==0
            for k,val in ((80,'0.000028'),(160,'0.001224')):
                link=page.get_by_role('link',name=f'K={k}：{val}')
                link.focus();page.keyboard.press('Enter')
                cells=page.locator(':target td').all_text_contents()
                assert cells[:2]==['7',str(k)] and f'{float(cells[3]):.6f}'==val
            assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
            page.locator('a[href="#case-alias"]').click()
            assert page.locator('#case-alias').is_visible() and page.locator('#ledger details').get_attribute("open") is not None
            for label in ("逐点 CSV","运行清单","独立脚本","验收配置","发布封存","发布原始输出"):
                with page.expect_download() as dl: page.get_by_role('link',name=label).click()
                down=dl.value; assert down.failure() is None
                if down.suggested_filename=="rows.csv":
                    contents=down.path().read_bytes()
                    assert len(contents.splitlines())==607
                    assert hashlib.sha256(contents).hexdigest()==page.evaluate("e.manifest.sha256_csv_utf8_lf")
                if down.suggested_filename=="published_run.json":
                    assert hashlib.sha256(down.path().read_bytes()).hexdigest()==study_hash()
                    assert down.path().read_bytes()==(CASE/'published_run.json').read_bytes()
                if down.suggested_filename=="published_output.json":
                    assert hashlib.sha256(down.path().read_bytes()).hexdigest()==study_hash("output_sha256")
                    assert down.path().read_bytes()==(CASE/'published_output.json').read_bytes()
                if down.suggested_filename=="manifest.json": assert json.loads(down.path().read_bytes())==page.evaluate("e.manifest")
                if down.suggested_filename=="study.json": assert json.loads(down.path().read_bytes())==json.loads((CASE/"study.json").read_bytes())
                if down.suggested_filename=="repro.py": assert down.path().read_bytes()==(CASE/'repro.py').read_bytes()
            page.locator('.quiz').first.locator('button').first.click()
            assert "再看条件" in page.locator('.quiz output').first.inner_text()
            page.locator('.quiz').first.locator('button').nth(1).click()
            assert "正确" in page.locator('.quiz output').first.inner_text()
            page.locator('.quiz').nth(2).locator('button').nth(1).click()
            assert "不是额外实跑" in page.locator('.quiz output').nth(2).inner_text()
            assert not errors and not external,(errors,external)
            page.close(); print(f"PASS: offline {width}, no overflow, same points; A/B controls, zoom, keyboard, six downloads")
        p=browser.new_page(java_script_enabled=False)
        p.goto(path.as_uri())
        assert p.locator('#ledger tbody').first.locator('tr').count()==6 and p.locator('#claims article').count()==4
        browser.close()

if __name__=="__main__":
    test_numeric()
    test_browser()
