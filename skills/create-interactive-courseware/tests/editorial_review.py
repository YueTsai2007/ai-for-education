"""Protocol fixtures only; no benchmark lesson or evidence of student learning.

python tests/editorial_review.py          # standard library, synthetic images
python tests/editorial_review.py --browser # additionally capture a tiny local diagram twice
"""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]; TOOL=ROOT/"scripts/editorial_review.py"
BROWSER="--browser" in sys.argv
if BROWSER: sys.argv.remove("--browser")


def store(path, value):
    path.write_text(json.dumps(value),encoding="utf-8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fake_png(path, width=64, height=32, value=100):
    # Intentionally plain protocol fixture: not a model output or a demonstration lesson.
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,0,0,0,0))+
                     chunk(b"IDAT",zlib.compress((b"\0"+bytes([value])*width)*height))+chunk(b"IEND",b""))


class EditorialProtocol(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.plan=self.root/"states.json"; self.src=self.root/"synthetic.html"
        store(self.plan,{"version":1,"states":[{"name":"first","page":"fixture","steps":[
            {"op":"visible","selector":"#mark"}]}]})
        self.name="first-64x32.png"
        self.before=self.run_fixture("v1",100)
        self.after=self.run_fixture("v2",200)
        self.notes=self.root/"notes.json"

    def cli(self,*args,ok=True,match=None):
        p=subprocess.run([sys.executable,str(TOOL),*map(str,args)],text=True,capture_output=True)
        self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
        if match: self.assertIn(match,p.stdout+p.stderr)
        return p

    def run_fixture(self,revision,shade):
        run=self.root/revision; run.mkdir()
        self.src.write_text(f"Synthetic protocol fixture: {revision}",encoding="utf-8")
        fake_png(run/self.name,value=shade)
        store(run/"report.json",{"schema":1,"source":self.src.name,"sha256":sha(self.src),"planSha256":sha(self.plan),
            "runnerSha256":"1"*64,"errors":[],"status":"passed","states":[
            {"state":"first","active":"fixture","viewport":[64,32],"png":self.name,
            "environment":{"browser":"synthetic fixture"},"errors":[]}]})
        self.cli("pack",run,"--source",self.src,"--plan",self.plan,"--revision",revision)
        return run

    def note(self):
        a,b=(read(d/"editorial-packet.json") for d in (self.before,self.after))
        def keys(packet):
            return {"sourceSha256":packet["sourceSha256"],"manifestSha256":packet["manifestSha256"]}
        return {"format":"editorial-notes/1","reviewer":"fixture","inspections":[{"image":self.name,
            "imageSha256":a["images"][self.name]["sha256"],"learnerTask":"Fixture: locate the mark",
            "region":"upper left","regionPx":[0,0,15,10],"observed":"Fixture scenario: two symbols overlap",
            "possibleConsequence":"The symbols may look like one", "proposedRepair":"Separate labels",
            "disposition":"closed","findingId":"legend-1","closure":{**keys(b),"image":self.name,
            "imageSha256":b["images"][self.name]["sha256"],"changed":"Moved second label",
            "observedAfter":"Second label has space","reviewer":"fixture verifier"}}],**keys(a)}

    def test_closure_and_optional_context(self):
        n=self.note(); store(self.notes,n)
        self.cli("check",self.before,self.notes,"--after",self.after,match="1 human-labelled closure")
        self.cli("check",self.before,self.notes,ok=False,match="needs --after")
        n["inspections"][0].update(disposition="intentional",rationale="Margin separates the two subtasks")
        store(self.notes,n);self.cli("check",self.before,self.notes,match="0 human-labelled closure")
        self.assertIn(self.name,(self.before/"editorial-index.html").read_text())

    def test_missing_captured_bytes(self):
        (self.after/self.name).unlink()
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan,ok=False,match="missing or nonlocal PNG")
        store(self.notes,self.note())
        self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="missing or nonlocal PNG")

    def test_wrong_source_or_stale_notes(self):
        self.cli("pack",self.before,"--source",self.src,"--plan",self.plan,ok=False,match="wrong source")
        for key in ("sourceSha256","manifestSha256"):
            n=self.note();n[key]="bogus";store(self.notes,n)
            self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="mismatch")

    def test_alignment_and_region(self):
        n=self.note();n["inspections"][0]["regionPx"]=[50,0,64,32];store(self.notes,n)
        self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="outside screenshot")
        n=self.note();n["inspections"][0]["closure"]["image"]="other-128x32.png";store(self.notes,n)
        self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="incomparable")
        r=read(self.after/"report.json");r["states"][0]["environment"]["browser"]="another engine"
        store(self.after/"report.json",r)
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan)
        store(self.notes,self.note());self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="incomparable")

    def test_closed_requires_new_visible_evidence(self):
        r=read(self.after/"report.json");r["states"][0]["errors"]=["state assertion failed"]
        r["status"]="failed";store(self.after/"report.json",r)
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan)
        store(self.notes,self.note());self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="capture errors")
        r["states"][0]["errors"]=[];r["status"]="passed";store(self.after/"report.json",r)
        fake_png(self.after/self.name,value=100)
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan)
        store(self.notes,self.note());self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="new matching PNG")

    def test_damage_and_empty_run(self):
        (self.after/self.name).write_bytes(b"\x89PNG\r\n\x1a\n")
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan,ok=False,match="incomplete PNG")
        r=read(self.after/"report.json");r["states"]=[];r["status"]="blocked-before-capture"
        store(self.after/"report.json",r)
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan,ok=False,match="no v2.5 capture")

    def test_metadata_only_is_not_closure(self):
        f=self.after/self.name
        f.write_bytes((self.before/self.name).read_bytes())
        img=f.read_bytes(); tagdata=b"tEXtAuthor\0After"
        extra=struct.pack(">I",len(tagdata)-4)+tagdata+struct.pack(">I",zlib.crc32(tagdata))
        f.write_bytes(img[:-12]+extra+img[-12:])
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan)
        store(self.notes,self.note())
        self.cli("check",self.before,self.notes,"--after",self.after,ok=False,match="identical decoded pixels")

    def test_derived_manifest_flags_and_plan_are_not_independent_authority(self):
        r=read(self.after/"report.json");r["status"]="failed";r["states"][0]["errors"]=["baseline mismatch"]
        store(self.after/"report.json",r)
        self.cli("pack",self.after,"--source",self.src,"--plan",self.plan)
        packet=self.after/"editorial-packet.json";orig=read(packet)
        for key in ("status","row-errors","motion","entry","new-image"):
            p=read(packet)
            if key=="status": p["auditStatus"]="passed"
            elif key=="new-image": p["images"]["extra.png"]=p["images"][self.name]
            elif key=="row-errors": p["images"][self.name]["errors"]=[]
            else: p["images"][self.name][key]="bogus"
            store(packet,p);store(self.notes,self.note())
            self.cli("check",self.before,self.notes,"--after",self.after,ok=False)
            store(packet,orig)

    @unittest.skipUnless(BROWSER,"pass --browser for real Chromium capture")
    def test_real_v25_named_state_to_verified_closure(self):
        # A no-network one-page diagram fixture, deliberately not a canonical teaching layout.
        self.name="first-390x844.png"
        self.before,self.after=(self.root/v for v in ["real-before","real-after"])
        for d,pos in [(self.before,100),(self.after,48)]:
            self.src.write_text(f'<!doctype html><meta charset="utf-8"><meta name="viewport" '
                'content="width=device-width,initial-scale=1"><div class="slides">'
                '<section class="active" id="fixture"><h1>Synthetic visual review fixture</h1>'
                '<svg width="200" height="80"><text id="mark" x="20" y="24">A</text>'
                f'<text x="{pos}" y="24">42</text><text x="180" y="24">B</text></svg></section></div>',encoding="utf-8")
            trace=subprocess.run([sys.executable,str(ROOT/"scripts/audit.py"),str(self.src),"--state-plan",
                str(self.plan),"--viewport","390x844","--evidence",str(d)],capture_output=True,text=True)
            self.assertEqual(trace.returncode,0,trace.stdout+trace.stderr)
            self.cli("pack",d,"--source",self.src,"--plan",self.plan)
        n=self.note();r=n["inspections"][0]
        r.update(region="labels A and B",regionPx=[10,70,210,60],observed="42 sits between A and B",
                 possibleConsequence="It may be assigned to either symbol",proposedRepair="Move 42 beside A")
        r["closure"].update(changed="42 is now at x=48 instead of x=100",observedAfter="42 is adjacent to A")
        store(self.notes,n)
        self.cli("check",self.before,self.notes,"--after",self.after,match="1 human-labelled closure")


if __name__=="__main__":
    unittest.main()
