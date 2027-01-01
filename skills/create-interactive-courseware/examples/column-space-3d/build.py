"""Build one offline HTML. Python stdlib + Node (renders two static frames)."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[3] / "examples" / "column-space-3d-view.html"

def build():
    read = lambda name: (HERE / name).read_text(encoding="utf-8")
    script = read("model.js") + "\n" + read("ui.js")
    frames = json.loads(subprocess.check_output(
        ["node", "-e", "const L=require('./model.js');console.log(JSON.stringify(['top','side','section'].map(v=>L.draw(v,2))));"],
        cwd=HERE, encoding="utf-8"))
    replacements = {"HASH": base64.b64encode(hashlib.sha256(script.encode()).digest()).decode(),
                    "STYLE": read("style.css"), "JS": script, "TOP": frames[0], "SIDE": frames[1], "SECTION": frames[2]}
    doc = read("page.html.in")
    for key,val in replacements.items():
        doc = doc.replace("@@" + key + "@@", val)
    return doc

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(build().encode("utf-8"))
