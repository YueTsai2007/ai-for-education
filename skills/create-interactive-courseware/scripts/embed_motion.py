"""Refresh the inline navigation module in the standalone RC scene."""

from pathlib import Path

root = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    file = root / "examples/rc-studio.html"
    text = file.read_text(encoding="utf-8")
    tag = '<script id="shared-motion">'
    start = text.index(tag) + len(tag)
    end = text.index("</script>", start)
    js = (root / "assets/runtime/motion.js").read_text(encoding="utf-8")
    file.write_text(text[:start] + "\n" + js + text[end:], encoding="utf-8")
