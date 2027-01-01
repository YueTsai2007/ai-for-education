"""Synthetic integrity fixtures: no course has been certified by these tests."""
import copy
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
# This test file shares a basename with the script; import path is intentionally first.
from release_gate import CHECKS, REGRESSION_CASES, validate  # noqa: E402


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        html = b"<html><body>synthetic fixture, not course</body></html>"
        evidence = b"synthetic review record, not a real review"
        (self.base / "course.html").write_bytes(html)
        (self.base / "evidence.txt").write_bytes(evidence)
        artifact = {"path": "course.html", "sha256": sha(html)}
        self.ref = {"path": "evidence.txt", "sha256": sha(evidence)}
        self.good = {
            "schema": 1, "review_mode": "separate-pass", "artifact": artifact, "limitations": [],
            "checks": [{"id": key, "status": "pass", "reviewer": "synthetic reviewer",
                        "method": "fixture", "coverage": "fixture", "observation": "fixture",
                        "artifact_sha256": artifact["sha256"], "evidence": [self.ref]}
                       for key in CHECKS],
            "regression_cases": [{"id": key, "status": "pass", "observation": "synthetic fixture",
                                  "artifact_sha256": artifact["sha256"], "evidence": [self.ref]}
                                 for key in REGRESSION_CASES],
            "issues": [{"id": "A", "location": "fixture", "finding": "fixture", "severity": "P1",
                        "status": "closed", "verified_on": artifact["sha256"], "verification": "fixture",
                        "evidence": [self.ref]}]
        }

    def test_complete(self):
        self.assertEqual(validate(self.good, self.base), [])

    def test_na_only_optional(self):
        row = self.good["checks"][3]
        row.update(status="na", reason="No assessment is in requested scope")
        row.pop("evidence")
        self.assertEqual(validate(self.good, self.base), [])
        self.good["checks"][0].update(status="na", reason="not checked")
        self.assertTrue(validate(self.good, self.base))

    def test_applicable_regression(self):
        self.good["regression_cases"][2].update(status="na", reason="No mathematical model is used in the requested lesson.")
        self.assertEqual(validate(self.good, self.base), [])

    def test_negative_cases(self):
        def variants():
            yield lambda r: r["checks"].pop()
            yield lambda r: r["checks"].append(r["checks"][0])
            yield lambda r: r["checks"][0].update(status="blocked")
            yield lambda r: r["checks"][0].update(status="fail")
            yield lambda r: r["checks"][0].update(artifact_sha256="0"*64)
            yield lambda r: r["checks"][0].update(evidence=[])
            yield lambda r: r["checks"][0].update(evidence=[r["artifact"]])
            yield lambda r: r["checks"][0]["evidence"][0].update(sha256="0"*64)
            yield lambda r: r["checks"][0]["evidence"][0].update(path="../outside.txt")
            yield lambda r: r["checks"][0]["evidence"][0].update(path="missing.txt")
            yield lambda r: r["checks"][3].update(status="na")
            yield lambda r: r["checks"][0].update(coverage=" ")
            yield lambda r: r["issues"][0].update(status="open", reason="not fixed")
            yield lambda r: r["issues"][0].update(verified_on="0"*64)
            yield lambda r: r["issues"][0].update(evidence=[])
            yield lambda r: r["issues"].append(r["issues"][0])
            yield lambda r: r.update(review_mode="unknown")
            yield lambda r: r["regression_cases"].pop()
            yield lambda r: r["regression_cases"].append(r["regression_cases"][0])
            yield lambda r: r["regression_cases"][0].update(status="na", reason="not reviewed")
            yield lambda r: r["regression_cases"][2].update(status="na")
            yield lambda r: r["regression_cases"][0].update(status="blocked")
            yield lambda r: r["regression_cases"][0].update(status="fail")
            yield lambda r: r["regression_cases"][0].update(artifact_sha256="0"*64)
            yield lambda r: r["regression_cases"][0].update(evidence=[])
            yield lambda r: r["regression_cases"][0].update(observation="  ")
        for i, mutate in enumerate(variants()):
            with self.subTest(i=i):
                r = copy.deepcopy(self.good)
                mutate(r)
                self.assertTrue(validate(r, self.base))

    def test_tampered_course(self):
        (self.base / "course.html").write_bytes(b"later revision")
        self.assertTrue(validate(self.good, self.base))

    def test_tampered_evidence(self):
        (self.base / "evidence.txt").write_bytes(b"later revision")
        self.assertTrue(validate(self.good, self.base))


if __name__ == "__main__":
    unittest.main()
