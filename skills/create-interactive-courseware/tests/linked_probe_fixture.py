"""Inline this optional mechanism and its private test model. No CDN, third-party deps or generated assets shipped."""
import argparse
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def build():
    html = (ROOT / "tests/fixtures/linked-probe.html").read_text(encoding="utf-8")
    for marker, path in (("RUNTIME", "assets/runtime/linked-probe.js"), ("MODEL", "tests/fixtures/slice-model.js")):
        script = (ROOT / path).read_text(encoding="utf-8")
        assert "</script" not in script.lower()
        html = html.replace(f"<!--PROBE-{marker}-->", f"<script>\n{script}\n</script>")
    return html
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.parse_args().output.write_text(build(), encoding="utf-8")
