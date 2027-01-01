"""Rebuild the public anthology and capture five named preview states in offline Chromium.

From the repository root:
    python scripts/refresh_examples.py --rebuild
    python scripts/refresh_examples.py --check
    python scripts/refresh_examples.py --capture /tmp/courseware-public-previews

Capture requires Playwright Chromium, Pillow and a CJK font (CI uses Noto CJK).
The pre-redesign layout-before.jpg is historical evidence, never regenerated.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "examples"
SOURCE = ROOT / "skills/create-interactive-courseware/examples"
ALL = PUBLIC / "all.html"


@dataclass(frozen=True)
class Shot:
    file: str
    state: str
    anchor: str
    width: int
    height: int
    source: Path = ALL


SHOTS = (
    Shot("layout-preview.jpg", "fourier-sampling-desktop", "fourier-start", 1366, 768),
    Shot("mobile-preview.jpg", "fourier-sampling-phone", "fourier-start", 390, 844),
    Shot("lab-preview.jpg", "rc-charging-one-time-constant", "rc-lab", 1366, 768),
    Shot("eigen-preview.jpg", "eigen-diagonal-input", "eigen-start", 1366, 768),
    Shot("rc-preview.jpg", "rc-open-switch-charge-retained", "switch", 1366, 1226, SOURCE / "rc-studio.html"),
)
PAGE_IDS = [f"{slug}-{phase}" for slug in ("rc", "bjt", "eigen", "fourier", "fiber", "tdlas")
            for phase in ("start", "proof", "lab", "test")]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_course(path):
    from html.parser import HTMLParser

    class Pages(HTMLParser):
        def __init__(self):
            super().__init__()
            self.sections, self.destinations = [], []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "section":
                self.sections.append(attrs.get("id"))
            if tag == "a":
                self.destinations.append(attrs.get("href"))

    pages = Pages()
    pages.feed(path.read_text(encoding="utf-8"))
    require(pages.sections == PAGE_IDS, "Public example changed its six-chapter / 24-page sequence")
    require(all("#" + p in pages.destinations for p in PAGE_IDS), "Missing public navigation destination")


def sync_html(rebuild=False):
    with tempfile.TemporaryDirectory(prefix="courseware-public-build-") as tmp:
        subprocess.run([sys.executable, str(SOURCE / "course.py"), tmp], check=True)
        generated = Path(tmp) / "all.html"
        verify_course(generated)
        if rebuild:
            shutil.copyfile(generated, ALL)
        expected = generated.read_bytes()
        require(ALL.read_bytes() == expected, "Public examples/all.html is stale; run --rebuild")
        print(f"Verified: 6 chapters / 24 pages; anthology SHA-256 {digest(expected)}")


def observe(page, shot):
    """Check visible captions/values, not merely a URL or an idle DOM."""
    if shot.anchor == "switch":
        # Trigger the real slider input handler at 140/1000 of its 5τ scale.
        # Playwright fill() does not accept input[type=range].
        page.locator("#time").evaluate("""el => {
            el.valueAsNumber = 140;
            el.dispatchEvent(new Event('input', {bubbles:true}));
        }""")
        page.locator("#toggle").click()
        page.locator('[data-case="keep"]').click()
        page.locator("#forkResult").wait_for(state="visible")
        require("1.570 V" in page.locator("#forkExplain").inner_text(), "Wrong fork outcome")
        twin = page.locator("#twin").text_content()
        require("4.087 V" in twin and "2.517 V" in twin, "Wrong open/closed voltages")
        require("0.70 s" in page.locator("#clock").inner_text(), "Wrong switch opening time")
        return {"t_s": .70, "R_kohm": 10, "C_uF": 100, "switch": "open", "answer": "keep",
                "V_held_V": 2.517, "V_continued_V": 4.087}
    slide = page.locator(f"section.active#{shot.anchor}")
    slide.wait_for(state="visible")
    count = page.locator("#count").inner_text()
    require(count == f"{PAGE_IDS.index(shot.anchor)+1} / 24", f"Unexpected page: {count}")
    if shot.anchor == "fourier-start":
        status = slide.locator("output").inner_text()
        values = slide.locator(".trace-row b").all_text_contents()
        require("200 ms" in status and "乘积为正" in status, f"Wrong sample: {status}")
        require(values == ["−0.588", "−0.951", "0.559"], f"Unexpected samples: {values}")
        return {"frequencies_Hz": [3, 4], "sample_ms": 200, "values": values, "page": count}
    if shot.anchor == "eigen-start":
        choice = slide.get_by_role("button", name="斜向", exact=True)
        choice.click()
        require(choice.get_attribute("aria-pressed") == "true", "Wrong vector")
        labels = slide.locator("[data-vectors] text").all_text_contents()
        require(labels == ["x", "Ax"], f"Missing vector labels: {labels}")
        return {"matrix": [[2, 0], [0, 1]], "input_direction": "diagonal", "page": count}
    status = slide.locator("output").inner_text()
    require("3.161 V" in status and "1.839 mA" in status, f"Unexpected RC readout: {status}")
    return {"t_ms": 1, "R_kohm": 1, "C_uF": 1, "readout": status, "page": count}


def capture(out):
    from PIL import Image
    from playwright.sync_api import sync_playwright

    require(out.resolve() != PUBLIC.resolve(), "Capture into a separate artifact directory, not examples/")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"schema": 1, "screenshots": []}
    with tempfile.TemporaryDirectory(dir=out, prefix=".pending-") as tmp, sync_playwright() as pw:
        stage = Path(tmp)
        # CI places its pinned Chromium binary on PATH (same executable as the QA suite).
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        try:
            manifest["browser"] = {"name": "Chromium", "version": browser.version}
            for shot in SHOTS:
                ctx = browser.new_context(viewport={"width": shot.width, "height": shot.height},
                                          device_scale_factor=1, offline=True, reduced_motion="reduce",
                                          locale="zh-CN", has_touch=shot.width == 390)
                errors, network = [], []
                try:
                    page = ctx.new_page()
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    page.on("request", lambda req: network.append(req.url) if req.url.startswith(("http:", "https:")) else None)
                    page.goto(shot.source.as_uri() + "#" + shot.anchor)
                    page.evaluate("document.fonts.ready")
                    observed = observe(page, shot)
                    page.mouse.move(0, 0)
                    page.evaluate("window.scrollTo(0, 0)")
                    page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                    data = page.screenshot(type="jpeg", quality=90, animations="disabled")
                    with Image.open(BytesIO(data)) as im:
                        require(im.format == "JPEG" and im.size == (shot.width, shot.height),
                                f"Incorrect raster for {shot.state}: {im.size}")
                    require(not (errors or network), f"{shot.state}: JS errors={errors}, external requests={network}")
                    (stage / shot.file).write_bytes(data)
                    manifest["screenshots"].append({"file": shot.file, "state": shot.state,
                        "source": str(shot.source.relative_to(ROOT)), "source_sha256": digest(shot.source.read_bytes()),
                        "anchor": shot.anchor, "viewport": [shot.width, shot.height], "device_scale": 1,
                        "observed": observed, "jpeg_sha256": digest(data)})
                finally:
                    ctx.close()
        finally:
            browser.close()
        (stage / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for artifact in stage.iterdir():
            artifact.replace(out / artifact.name)
    print(f"Five observed public preview states captured in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rebuild", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--capture", type=Path, metavar="ARTIFACT_DIRECTORY")
    args = parser.parse_args()
    sync_html(args.rebuild)
    if args.capture:
        capture(args.capture)
