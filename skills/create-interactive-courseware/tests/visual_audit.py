"""Portable tests + optional honest browser mutation test: python tests/visual_audit.py --browser."""
import json, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from audit_states import compare_png, read_plan, record_unavailable, run, viewports
F=ROOT/"tests/state_audit"
BROWSER="--browser" in sys.argv
if BROWSER: sys.argv.remove("--browser")


class QualityGates(unittest.TestCase):
    def test_states(self):
        states=read_plan(F/"probe.plan.json")
        self.assertEqual([s["name"] for s in states],
                         "initial expanded wrong-answer extreme re-entry reduced-motion print".split())
        self.assertEqual(viewports(["390x844","390x844"]),[(390,844)])
        with self.assertRaises(ValueError):viewports(["0x900"])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.json"
            for broken in [[states[0],states[0]], [{**states[0],"name":"../outside"}],
                           [{**states[0],"steps":[]}], [{**states[0],"steps":[{"op":"eval","value":"1"}]}]]:
                p.write_text(json.dumps({"version":1,"states":broken}))
                with self.assertRaises(ValueError):read_plan(p)

    def test_unavailable(self):
        with tempfile.TemporaryDirectory() as d:
            record_unavailable(F/"probe.html",F/"probe.plan.json",Path(d),"launch blocked")
            report=json.loads((Path(d)/"report.json").read_text())
            self.assertEqual(report["states"],[])
            self.assertEqual(report["status"],"blocked-before-capture")
            self.assertTrue(report["errors"])

    def test_pixels(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.png",Path(d)/"b.png"
            i=Image.new("RGB",(10,10),"white"); i.save(a);i.save(b)
            self.assertEqual(compare_png(a,b),0)
            i.putpixel((0,0),(0,0,0));i.save(b)
            self.assertAlmostEqual(compare_png(a,b),0.01)

    @unittest.skipUnless(BROWSER,"request --browser on a permitted Chromium runner")
    def test_browser_states_and_mutations(self):
        from playwright.sync_api import sync_playwright
        from audit import launch
        with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
            tmp=Path(d); b=launch(p)
            try:
                self.assertEqual(run(b,F/"probe.html",F/"probe.plan.json",tmp/"clean",[(390,844)]),0)
                # Introduce known defects, verify exact evidence, not just a nonzero return.
                plan=tmp/"hidden.json"
                plan.write_text(json.dumps({"version":1,"states":[{
                    "name":"hidden-text-not-visible","page":"entry",
                    "steps":[{"op":"visible","selector":"#mixed"},
                             {"op":"contains","selector":"#mixed","value":"Hidden answer 42"}]
                }]}))
                self.assertEqual(run(b,F/"probe.html",plan,tmp/"hidden",[(390,844)]),1)
                errors=json.loads((tmp/"hidden/report.json").read_text())["states"][0]["errors"]
                self.assertTrue(any("Hidden answer 42" in message for message in errors),errors)
                src=(F/"probe.html").read_text()
                bad=src.replace('id="veil"','style="display:block" id="veil"')
                bad=bad.replace('<div id="labels"></div>','<div style="position:relative;height:20px" id="labels"><span style="position:absolute" data-qa-label="same">A</span><span style="position:absolute" data-qa-label="same">B</span></div>')
                bad=bad.replace('id="math"></p>', 'id="math"><span class="katex-error">bad math</span><span style="display:block;height:6px;overflow:hidden" data-qa-readable>Clipped formula</span></p>')
                bad=bad.replace('<a href="#another"', '<a href="#missing"').replace('xlink:href="#%E8%8A%82%E7%82%B9"','xlink:href="#%zz"')
                path=tmp/"bad.html"; path.write_text(bad)
                plan=tmp/"initial.json"; plan.write_text(json.dumps({"version":1,"states":[read_plan(F/"probe.plan.json")[0]]}))
                self.assertEqual(run(b,path,plan,tmp/"bad",[(390,844)]),1)
                issues="\n".join(json.loads((tmp/"bad/report.json").read_text())["states"][0]["errors"])
                for marker in ("occluded","overlapping-labels","formula-error","clipped-formula/text","missing-anchor","bad-anchor"):
                    self.assertIn(marker,issues)
            finally:b.close()


if __name__=="__main__":unittest.main()
