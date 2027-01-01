"""Publish the three v2.7 teaching excerpts from their existing test builders.

python scripts/build_figure_demos.py --rebuild
python scripts/build_figure_demos.py --check

Python 3.10+ and Node (for the divider's actual topology compiler) suffice.
No browser, npm packages, or network access are required to build these files.
"""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "examples"
TESTS = ROOT / "skills/create-interactive-courseware/tests"
sys.path.insert(0, str(TESTS))

# The downloadable examples and the actual browser regression use the same
# builders, rather than separate copies of their interactive teaching state.
import plot_fixture
import engineering_figure
import annotation_browser


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link":
            path = attrs.get("href")
        elif tag in {"script", "img", "iframe", "audio", "video", "source"}:
            path = attrs.get("src")
        else:
            path = None
        if path and not path.startswith(("#", "data:")):
            self.external.append((tag, path))
        if attrs.get("srcset"):
            self.external.append((tag, "srcset"))


DEMO_BUILDERS = {
    "scientific-plot-demo.html": plot_fixture.build,
    "engineering-divider-demo.html": engineering_figure.build,
    "annotation-graph-demo.html": annotation_browser.build,
}


def render():
    outputs = {}
    for name, build in DEMO_BUILDERS.items():
        text = build()
        if not text.lstrip().lower().startswith("<!doctype html>") or "</html>" not in text.lower():
            raise ValueError(f"{name}: not a standalone HTML document")
        for marker in ("<!--PLOT-RUNTIME-->", "<!--DIVIDER-METAL-->", "<!--DIVIDER-SCRIPTS-->", "<!--ANNOTATION-RUNTIME-->"):
            if marker in text:
                raise ValueError(f"{name}: unresolved template marker {marker}")
        parser = Resources()
        parser.feed(text)
        if parser.external:
            raise ValueError(f"{name}: resources must be embedded: {parser.external}")
        outputs[name] = text.encode("utf-8")
    return outputs


def sync(rebuild):
    outputs = render()
    if rebuild:
        for name, data in outputs.items():
            (PUBLIC / name).write_bytes(data)

    mismatches = [
        name for name, data in outputs.items()
        if not (PUBLIC / name).is_file() or (PUBLIC / name).read_bytes() != data
    ]
    if mismatches:
        raise SystemExit(
            "Missing or stale demos: " + ", ".join(mismatches) +
            "; run python scripts/build_figure_demos.py --rebuild"
        )
    for name, data in outputs.items():
        print(f"Verified {name}: {len(data)} bytes, SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rebuild", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = cli.parse_args()
    sync(args.rebuild)
