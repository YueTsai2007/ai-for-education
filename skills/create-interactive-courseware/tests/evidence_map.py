#!/usr/bin/env python3
"""Original, synthetic test records only; no local coursebooks or student records."""
import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_evidence_map import check

FIX = ROOT / "tests/fixtures/evidence-map.json"
CLI = ROOT / "scripts/check_evidence_map.py"


class EvidenceMapTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIX.read_text())
        self.s = self.data["sources"][0]
        self.c = self.data["claims"][0]
        self.t = self.data["tasks"][0]

    def result(self):
        return tuple(map("\n".join, check(self.data)))

    def test_fixture_anchor_and_independent_calculation(self):
        self.assertEqual(self.result(), ("", ""))
        path, anchor = self.s["locator"].split("#")
        self.assertIn('id="' + anchor + '"', (ROOT / path).read_text())
        # Solve the first-order charging ODE by numerical integration, independent of 5-3/e.
        # Normalized time tau=1; midpoint method over exactly one time constant.
        for start, expected in [(0., 3.16), (2., 3.90)]:
            u, h = start, .001
            for _ in range(1000):
                u += h * (5. - (u + h / 2. * (5. - u)))
            self.assertAlmostEqual(u, 5 - (5 - start) / math.e, places=6)
            self.assertEqual(round(u, 2), expected)

    def test_missing_is_not_verification(self):
        self.s.update(status="missing", gap="未见原件")
        self.s.pop("locator")
        e, g = self.result()
        self.assertFalse(e)
        self.assertIn("未核原文", g)
        self.assertIn("没有已核的内容来源", g)

    def test_missing_needs_which_gap(self):
        self.s.update(status="missing")
        self.assertIn("缺少 gap", self.result()[0])

    def test_claim_requires_condition_and_exact_locator_field(self):
        self.c["conditions"] = " "
        self.s["locator"] = None
        self.assertIn("conditions", self.result()[0])
        self.assertIn("locator", self.result()[0])

    def test_unconfirmed_is_a_gap(self):
        self.c["scope"] = "not_established"
        self.assertIn("本次考试范围未核实", self.result()[1])

    def test_original_task_is_not_a_teacher_question(self):
        self.t.update(origin="teacher_original", sources=["note"])
        self.assertIn("类别不符", self.result()[0])
        self.s["kind"] = "teacher_practice"  # synthetic unit test, not a real paper
        self.assertEqual(self.result(), ("", ""))
        self.s["status"] = "missing"
        self.assertIn("未核", self.result()[0])

    def test_book_question_requires_book(self):
        self.t.update(origin="textbook_original", sources=["note"])
        self.assertIn("类别不符", self.result()[0])
        self.s["kind"] = "textbook"
        self.assertEqual(self.result(), ("", ""))

    def test_adapted_requires_provenance(self):
        self.t["origin"] = "adapted"
        self.assertIn("sources", self.result()[0])

    def test_practice_source_cannot_prove_exam(self):
        self.s["kind"] = "teacher_practice"
        self.c.update(scope="practice_seen", scope_sources=["note"])
        self.assertEqual(self.result(), ("", ""))
        self.c["scope"] = "exam_confirmed"
        self.assertIn("样题或教材不能代替", self.result()[0])
        self.data["sources"].append(dict(id="scope", title="虚构范围测试", locator="内部合成测试 §1",
                                         kind="exam_scope", status="checked"))
        self.c["scope_sources"] = ["scope"]
        self.assertEqual(self.result(), ("", ""))
        self.c["sources"] = ["scope"]
        self.assertIn("范围说明不等于", self.result()[1])

    def test_dangling_and_duplicate(self):
        self.c["sources"] = ["absent"]
        self.t["claims"] = ["not-defined"]
        self.data["sources"].append(copy.deepcopy(self.s))
        e, _ = self.result()
        for msg in ("重复 id", "absent", "not-defined"):
            self.assertIn(msg, e)

    def test_prerequisite_types(self):
        self.c["prerequisites"] = [{"taught": "new"}]
        self.assertIn("未定义", self.result()[0])
        self.data["claims"].append(dict(self.c, id="new", prerequisites=[]))
        self.t["claims"].append("new")
        self.assertEqual(self.result(), ("", ""))
        self.c["prerequisites"] = [{"taught": self.c["id"]}]
        self.assertIn("自指", self.result()[0])

    def test_claim_without_task_and_empty_tasks_are_gaps(self):
        self.data["claims"].append(dict(self.c, id="new"))
        e, g = self.result()
        self.assertFalse(e)
        self.assertIn("主张 new: 没有任务直接关联", g)
        self.assertNotIn("没有学习任务记录", g)
        self.data["tasks"] = []
        e, g = self.result()
        self.assertFalse(e)
        self.assertIn("没有学习任务记录", g)
        self.assertIn("主张 rc-gap: 没有任务直接关联", g)

    def test_taught_prerequisite_cycle_and_cross_references(self):
        self.data["claims"].extend([
            dict(self.c, id="new-b", prerequisites=[{"taught": "new-c"}]),
            dict(self.c, id="new-c", prerequisites=[{"taught": "new-b"}]),
        ])
        self.c["prerequisites"] = [{"taught": "new-b"}]
        self.t["claims"].extend(["new-b", "new-c"])
        self.assertIn("taught 先修依赖成环: new-b → new-c → new-b", self.result()[0])
        # A task may simultaneously assess pre- and post-requisites. Cross-references
        # for revision need not create prerequisite dependencies.
        self.data["claims"][2]["prerequisites"] = [{"assumed": "从更早的课程学过"}]
        self.data["claims"][2]["related"] = ["new-b"]
        self.data["claims"][1]["related"] = ["new-c"]
        self.assertEqual(self.result(), ("", ""))

    def test_long_dependency_chain(self):
        self.data["claims"] = [
            dict(self.c, id=str(i), prerequisites=[{"taught": str(i + 1)}] if i < 1100 else [])
            for i in range(1101)
        ]
        self.t["claims"] = [str(i) for i in range(1101)]
        self.assertEqual(self.result(), ("", ""))

    def test_transfer_needs_reason_and_observation_boundary(self):
        for k in ("why", "changed", "limit", "observation"):
            self.t.pop(k)
            self.assertIn("缺少 " + k, self.result()[0])

    def test_invalid_shapes_give_diagnostics_not_exceptions(self):
        for x in (None, [], "bad", {"sources": [True], "claims": {}, "tasks": 5}):
            self.assertTrue(check(x)[0])
        self.t.update(origin=[], claims=[{}], mode={})
        self.c.update(scope=[], prerequisites="bad")
        self.assertTrue(self.result()[0])

    def test_cli_exit_codes(self):
        def run(*args):
            return subprocess.run([sys.executable, str(CLI), *map(str, args)],
                                  capture_output=True, text=True)
        self.assertEqual(run(FIX, "--strict").returncode, 0)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "map.json"
            self.c["scope"] = "not_established"
            out.write_text(json.dumps(self.data))
            self.assertEqual(run(out).returncode, 0)
            self.assertEqual(run(out, "--strict").returncode, 1)
            self.c["scope"] = "supplement"
            self.data["tasks"] = []
            out.write_text(json.dumps(self.data))
            ordinary = run(out)
            self.assertEqual(ordinary.returncode, 0)
            self.assertIn("没有学习任务记录", ordinary.stdout)
            self.assertEqual(run(out, "--strict").returncode, 1)
            out.write_text("{}")
            self.assertEqual(run(out).returncode, 1)
            out.write_text("[")
            self.assertEqual(run(out).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
