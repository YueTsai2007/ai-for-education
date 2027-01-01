"""Build this authored, instrument-specific variant without changing schema-1 demos."""
import argparse
from pathlib import Path

ART = Path(__file__).resolve().parents[1] / "examples" / "angle_boundary"


def build() -> str:
    template = (ART / "notebook.html.in").read_text(encoding="utf-8")
    token = "/*__PENDULUM_NOTEBOOK__*/"
    assert template.count(token) == 1
    script = (ART / "pendulum.js").read_text(encoding="utf-8")
    return template.replace(token, script.replace("</script", "<\\/script"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    opts = parser.parse_args()
    opts.out.parent.mkdir(parents=True, exist_ok=True)
    opts.out.write_text(build(), encoding="utf-8")
