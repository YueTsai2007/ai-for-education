"""Independently audit the *published* attachment bytes; uses only the standard library."""
from base64 import b64decode
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from math import fsum, sqrt
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

REPO = Path(__file__).resolve().parents[3]
SHIPPED = REPO / "examples" / "sensor-failure-receipt.html"
STUDENT = {"acceptance.py", "starter.py", "fixtures/public.json", "fixtures/manifest.json",
           "STUDENT.md", "decision.md"}
TEACHER = STUDENT | {"fixtures/holdout.json", "short_window.py", "second_design.py",
                     "reference_solution.py", "REVIEWER.md"}
NAMES = ["starter", "short_window", "reference_solution", "second_design"]


class Attachments(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and "download" in a:
            self.files[a["download"]] = b64decode(a["href"].split(",", 1)[1], validate=True)


def cli(folder, *args):
    return json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", "acceptance.py", *args], cwd=folder))


def test_shipped_receipts():
    parser = Attachments()
    parser.feed(SHIPPED.read_text(encoding="utf-8"))
    published = json.loads(parser.files["sensor-build-receipts.json"])
    with TemporaryDirectory() as tmp:
        sdir, rdir = (Path(tmp) / r for r in ("student", "reviewer"))
        for role, dst, whitelist in (("student", sdir, STUDENT), ("reviewer", rdir, TEACHER)):
            with ZipFile(BytesIO(parser.files[f"sensor-{role}.zip"])) as z:
                assert set(z.namelist()) == whitelist and len(z.namelist()) == len(whitelist)
                z.extractall(dst)
        sm, rm = (json.loads((d / "fixtures/manifest.json").read_text()) for d in (sdir, rdir))
        assert sm == {k: v for k, v in rm.items() if k != "design"}
        for f in STUDENT - {"fixtures/manifest.json"}:
            assert (sdir/f).read_bytes() == (rdir/f).read_bytes()
        assert cli(sdir) == published["public"][0]
        for name in ("public", "holdout"):
            blob = (rdir / f"fixtures/{name}.json").read_bytes()
            assert sha256(blob).hexdigest() == rm["sha256"][name]
            sig = json.loads(blob); xs = sig["raw"]; truth = sig["clean"]
            start, end = sig["base_window"]; peaks = sig["spike_indices"]; step = sig["step_index"]
            selected = sorted(set(range(start, end + 1)) - set(peaks))
            assert len(selected) == (44 if name == "public" else 40)
            for pos, impl in enumerate(NAMES):
                file = impl + ".py"
                actual = cli(rdir, "--impl", file, "--fixture", name,
                             "--expect-sha", published["public"][pos]["impl_sha256"])
                assert actual == published[name][pos]
                fn = runpy.run_path(str(rdir/file))["filter_stream"]
                base = fn(xs.copy()); y = base["smoothed"]
                assert y == actual["trace"]
                # Fresh alternate suffix, not the evaluator's descending ramp.
                for stop in range(1, len(xs)):
                    prefix = xs[:stop]
                    for seq in (prefix, prefix + [-101.5, 113.25] * 3):
                        probe = fn(seq)
                        for field in ("smoothed", "spikes"):
                            assert probe[field][:stop] == base[field][:stop]
                err = [abs(a - b) for a, b in zip(y, truth)]
                rms = sqrt(fsum(err[j] * err[j] for j in selected) / len(selected))
                peak = max(peaks, key=err.__getitem__)
                # Normalize progress 0→1 for *both* step directions.
                cross = next((j for j in range(step,len(xs))
                             if (y[j]-truth[step-1])/(truth[step]-truth[step-1]) >= .9), None)
                ns = cross-step+1 if cross is not None else None
                flat = fn([5.] * 12 + [50.] + [5.] * 12)["smoothed"]
                flags = base["spikes"]
                m = actual["metrics"]; rows = actual["checks"]
                assert (m["rmse_base"], m["spike_max_residual"], m["step_rise_samples"],
                        m["detected_spikes"], m["labelled_impulses_flagged"]) == (
                            round(rms,4), round(err[peak],4), ns, sum(flags), sum(flags[j] for j in peaks))
                passed = [True, True, rms < .35, err[peak] < .90, ns is not None and ns <= 5,
                          max(abs(v - 5.) for v in flat) < 1.]
                assert [r["passed"] for r in rows] == passed
                assert rows[2]["witness"]["largest_contributor"] == max(selected,key=err.__getitem__)
                assert rows[3]["witness"]["index"] == peak and rows[4]["witness"]["crossing"] == cross
                assert actual["first_failure"] == next((r for r in rows if not r["passed"]),None)
                print(name, impl, f"{rms:.4f}", f"{err[peak]:.4f}", ns,
                      f"{sum(passed)}/6", "peak", peak, "cross", cross,
                      "flags/hits", sum(flags), sum(flags[j] for j in peaks))
    print("PASS: published ZIPs and 8 JSON records match independent signal arithmetic and isolated CLI.")


if __name__ == "__main__":
    test_shipped_receipts()
