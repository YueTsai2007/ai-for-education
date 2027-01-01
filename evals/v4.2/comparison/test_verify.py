"""All fabricated examples below live only in a temporary directory; they are not study results."""
import contextlib
import importlib.util
import io
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("comparison_verifier", HERE / "verify.py")
v = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v)


class TestCohort(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.root = self.work / "cohort"
        self.root.mkdir()
        for n in v.INPUTS | {"cohort.json", "arm-map.json"}:
            (self.root / n).write_bytes((HERE / n).read_bytes())
        self.out = self.work / "blinded"

    def add(self, slot, session=None, end="2026-01-01T00:01:00Z", body=None):
        f = self.work / "synthetic.html"
        f.write_text(body or f"<html><p>synthetic {slot}</p></html>", encoding="utf-8")
        v.register(self.root, slot, f, session or "fixture-" + slot, "2026-01-01T00:00:00Z",
                   end, "gpt-6.2-astra", "synthetic observer interval", "medium")

    def complete(self):
        for slot in v.SLOTS:
            self.add(slot)

    def prepare_review(self):
        self.complete()
        v.export(self.root, self.out)
        self.review_path = self.out / "review-template.json"
        r = v.load(self.review_path)
        r.update(reviewer_type="ai_proxy", reviewer_id="fixture only", blind_attestation=True)
        for sheet in r["sheets"].values():
            sheet["blindness_note"] = "synthetic test fixture"
            for item in sheet["ratings"].values():
                item.update(score=2, evidence="synthetic, not an actual rating")
        return r

    def grade(self, r):
        v.dump(self.review_path, r)
        with contextlib.redirect_stdout(io.StringIO()):
            return v.report(self.root, self.review_path)

    def test_empty_and_partial_cannot_claim_or_export_results(self):
        self.assertEqual(len(v.audit(self.root, True)[2]), 0)
        self.add("C1")
        self.assertEqual(len(v.audit(self.root, True)[2]), 1)
        for fn in (lambda: v.audit(self.root), lambda: v.export(self.root, self.out),
                   lambda: v.report(self.root, self.work / "anything.json")):
            with self.assertRaisesRegex(ValueError, "incomplete cohort"):
                fn()
        self.assertFalse(self.out.exists())

    def test_changed_input_and_invalid_arms(self):
        c = v.load(self.root / "cohort.json")
        (self.root / "source.md").write_text("different")
        with self.assertRaisesRegex(ValueError, "frozen input"):
            v.audit(self.root, True)
        c["slots"][-1] = "C4"
        v.dump(self.root / "cohort.json", c)
        with self.assertRaisesRegex(ValueError, "six fixed"):
            v.audit(self.root, True)

    def test_anonymity_and_no_traversal_in_map(self):
        path = self.root / "arm-map.json"
        m = v.load(path)
        for bad in (m["C1"], "../private", "control-1"):
            m["T3"] = bad
            v.dump(path, m)
            with self.assertRaisesRegex(ValueError, "blind IDs"):
                v.audit(self.root, True)

    def test_duplicate_session_reversed_time_and_no_overwrite(self):
        self.add("C1")
        for fn in (lambda: self.add("C2", session="fixture-C1"),
                   lambda: self.add("C2", end="2025-12-30T23:59:59Z"),
                   lambda: self.add("C1"), lambda: self.add("T4"),
                   lambda: self.add("C2", end="2026-01-01T00:01:00")):
            with self.assertRaises(ValueError):
                fn()
        self.assertEqual(set(v.audit(self.root, True)[2]), {"C1"})

    def test_mutated_draft_or_receipt_is_not_pending(self):
        self.add("C1")
        d = self.root / "runs/C1/draft.html"
        original = d.read_bytes()
        d.write_bytes(original + b" ")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            v.audit(self.root, True)
        d.write_bytes(original)
        r = self.root / "runs/C1/receipt.json"
        obj = v.load(r)
        obj["model"] = "different"
        v.dump(r, obj)
        with self.assertRaisesRegex(ValueError, "model/effort"):
            v.audit(self.root, True)
        r.unlink()
        with self.assertRaisesRegex(ValueError, "incomplete run"):
            v.audit(self.root, True)

    def test_cannot_reassign_blind_codes_after_registration(self):
        self.add("C1")
        f = self.root / "arm-map.json"
        m = v.load(f)
        m["C1"], m["T1"] = m["T1"], m["C1"]
        v.dump(f, m)
        with self.assertRaisesRegex(ValueError, "blind assignment"):
            v.audit(self.root, True)

    def test_invalid_json_keys_and_nonregular_run(self):
        path = self.root / "arm-map.json"
        original = path.read_bytes()
        path.write_text('{"x": 1, "x": 2}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            v.audit(self.root, True)
        path.write_bytes(original)
        (self.root / "runs").symlink_to(self.work, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "runs directory"):
            v.audit(self.root, True)

    def test_full_anonymous_packet_exact_bytes_no_metadata(self):
        self.complete()
        _, m, rows = v.audit(self.root)
        self.assertEqual(len(rows), 6)
        v.export(self.root, self.out)
        self.assertEqual({f.name for f in self.out.iterdir()}, {"source.md", "task.md", "rubric.md",
                         "review-template.json"} | {x + ".html" for x in m.values()})
        for s, a in m.items():
            self.assertEqual(v.read(self.out / (a + ".html")), v.read(self.root / "runs" / s / "draft.html"))
        self.assertNotIn("fixture-C1", (self.out / "review-template.json").read_text())
        with self.assertRaisesRegex(ValueError, "must not exist"):
            v.export(self.root, self.out)

    def test_explicit_attribution_blocks_blind_packet_without_rewriting(self):
        self.add("T1", body="<html><p>made with exam-prep-coach</p></html>")
        for s in v.SLOTS:
            if s != "T1":
                self.add(s)
        with self.assertRaisesRegex(ValueError, "explicit attribution"):
            v.export(self.root, self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(len(v.audit(self.root)[2]), 6)

    def test_failed_output_and_repeated_bytes_retained_but_not_scored(self):
        for slot in v.SLOTS:
            self.add(slot, body="interrupted" if slot == "T1" else "<html>same first draft</html>")
        _, _, rows = v.audit(self.root)
        n, repeated = v.readiness(self.root, rows)
        self.assertEqual(n, 5)
        self.assertEqual(len(repeated[0]), 5)
        with self.assertRaisesRegex(ValueError, "complete HTML envelope"):
            v.export(self.root, self.out)
        for f in (self.root / "runs/T1").iterdir():
            f.unlink()
        (self.root / "runs/T1").rmdir()
        self.add("T1", body="<html>different fixture</html>")
        with self.assertRaisesRegex(ValueError, "repeated exact draft"):
            v.report(self.root, self.work / "nonexistent-review")

    def test_complete_ungraded_sheet_is_not_teacher_evidence(self):
        self.complete()
        v.export(self.root, self.out)
        with self.assertRaisesRegex(ValueError, "attestation"):
            v.report(self.root, self.out / "review-template.json")

    def test_role_limits_and_fatal_override(self):
        r = self.prepare_review()
        self.assertIn("Descriptive totals", self.grade(r))
        s = next(iter(r["sheets"].values()))
        s["critical_errors"] = ["fixture wrong key: predicted x, recomputed y"]
        with self.assertRaisesRegex(ValueError, "math=0"):
            self.grade(r)
        s["ratings"]["math"]["score"] = 0
        s["ratings"]["delivery"]["score"] = None
        self.assertIn("no combined scores", self.grade(r))
        r["reviewer_type"] = "learner"
        with self.assertRaisesRegex(ValueError, "reviewer attestation"):
            self.grade(r)

    def test_missing_sheet_hash_bool_or_unsupported_score(self):
        r = self.prepare_review()
        s = next(iter(r["sheets"].values()))
        for val in (True, -1, 3, 2.0):
            s["ratings"]["scope"]["score"] = val
            with self.assertRaisesRegex(ValueError, "anchored score"):
                self.grade(r)
        s["draft_sha256"] = "x"
        with self.assertRaisesRegex(ValueError, "wrong draft"):
            self.grade(r)
        r["sheets"].pop(next(iter(r["sheets"])))
        with self.assertRaisesRegex(ValueError, "review sheets"):
            self.grade(r)

    def test_document_envelope_is_not_a_lexical_suffix_match(self):
        for original in (b"\xef\xbb\xbf <!DOCTYPE html><HTML lang='zh'><body>X</body></HTML>",
                         b"<html><script>const t='</html>';</script></html>"):
            with self.subTest(original=original):
                self.assertTrue(v.html_envelope(original))
        for failed in (b"", b"generation failed", b"```html\n<html></html>\n```",
                       b"<!doctype html>generation failed</html>",
                       b"<html><script>interrupted at '</html>",
                       b"<html><!--unterminated comment </html>", b"<html/></html>"):
            with self.subTest(failed=failed):
                self.assertFalse(v.html_envelope(failed))

    def test_registration_metadata_and_busy_lock_do_not_create_run(self):
        original = dict(slot="T1", draft=self.work / "synthetic.html", session_id="alias",
                        started_at="2026-01-01T00:00:00Z", ended_at="2026-01-01T00:01:00Z",
                        model="gpt-6.2-astra", timing_source="observer interval", reasoning_effort="medium")
        original["draft"].write_bytes(b"<html>distinct</html>")
        for field, invalid in (("timing_source", "  "), ("session_id", None),
                               ("session_id", " padded"), ("reasoning_effort", None), ("reasoning_effort", "low"), ("started_at", "2026-02-30T00:00:00Z"),
                               ("ended_at", "2026-01-01T00:00:00+08:00"), ("model", None)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                v.register(self.root, **{**original, field: invalid})
        with v.registration_lock(self.root), self.assertRaisesRegex(ValueError, "in progress"):
            v.register(self.root, **original)
        self.assertEqual(v.audit(self.root, True)[2], {})
        v.register(self.root, **original)
        self.assertEqual(v.audit(self.root, True)[2].keys(), {"T1"})

    def test_frozen_input_edits_cannot_self_authorize_by_rehashing(self):
        source = self.root / "source.md"
        source.write_bytes(b"replacement")
        path = self.root / "cohort.json"
        c = v.load(path)
        c["sha256"][source.name] = v.digest(v.read(source))
        v.dump(path, c)
        with self.assertRaisesRegex(ValueError, "changed frozen cohort"):
            v.audit(self.root, True)

    def test_pinned_payload_catches_extra_missing_symlink_and_wrong_bytes(self):
        c, _ = v.frozen(self.root)
        repo = HERE.parents[2]
        skill = self.work / "delivery"
        for name in v.SKILL:
            dest = skill / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            obj = c["base_commit"] + ":" + c["skill_path"] + "/" + name
            # Read the exact immutable object instead of the active source tree.
            dest.write_bytes(subprocess.check_output(["git", "show", obj], cwd=repo))
        v.check_skill(self.root, skill)
        extra = skill / "old-answers.json"
        extra.write_text("private fixture")
        with self.assertRaisesRegex(ValueError, "extra"):
            v.check_skill(self.root, skill)
        extra.unlink()
        item = skill / "SKILL.md"
        item.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            v.check_skill(self.root, skill)
        item.symlink_to(self.root / "task.md")
        with self.assertRaisesRegex(ValueError, "symlink"):
            v.check_skill(self.root, skill)
        item.unlink()
        item.write_bytes(b"revision")
        with self.assertRaisesRegex(ValueError, "changed Skill"):
            v.check_skill(self.root, skill)

    def test_explicit_slot_or_session_context_blocks_direct_review(self):
        originals = {'C1': '<html>C1 is just a coefficient, not an arm label.</html>',
                     'C2': '<html><!-- {"arm":"T1"} --></html>',
                     'T1': '<html>session_id=fixture-T1</html>'}
        for slot in v.SLOTS:
            self.add(slot, body=originals.get(slot))
        for fn in (lambda: v.export(self.root, self.out),
                   lambda: v.report(self.root, self.work / "no-review-file")):
            with self.assertRaisesRegex(ValueError, "explicit attribution in C2"):
                fn()
        self.assertFalse(self.out.exists())

    def test_report_totals_fatal_flags_identity_and_untested(self):
        r = self.prepare_review()
        _, m, _ = v.audit(self.root)
        for index, slot in enumerate(v.SLOTS):
            for item in r["sheets"][m[slot]]["ratings"].values():
                item["score"] = [2, 0, 1, 2, 2, 0][index]
        fatal = r["sheets"][m["C1"]]
        fatal["ratings"]["math"]["score"] = 0
        fatal["critical_errors"] = ["Q2: key says 4; recomputed determinant -4; correct response marked wrong."]
        v.dump(self.review_path, r)
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            summary = v.report(self.root, self.review_path)
        self.assertIn("C=[14, 0, 8]; T=[16, 16, 0]", summary)
        self.assertIn("CRITICAL FAIL", buf.getvalue())
        self.assertIn(fatal["critical_errors"][0], buf.getvalue())
        self.assertIn("not a human teacher", buf.getvalue())
        self.assertIn(v.digest(self.review_path.read_bytes()), buf.getvalue())
        r["reviewer_id"] = "fixture-C1"
        with self.assertRaisesRegex(ValueError, "matches a generation session"):
            self.grade(r)
        r.update(reviewer_type="teacher", reviewer_id="separate synthetic declaration")
        r["sheets"][m["T3"]]["ratings"]["delivery"]["score"] = None
        self.assertNotIn("T=[", self.grade(r))

    def test_closed_receipt_pin_rejects_otherwise_valid_replacement(self):
        self.complete()
        self.assertEqual(len(v.audit(self.root)[2]), 6)
        with self.assertRaisesRegex(ValueError, "sealed six-receipt digest differs"):
            v.verify_seal(self.root)
        # Only read the closed cohort; never put artificial data into actual runs.
        self.assertEqual(len(v.verify_seal(HERE)), 64)

    def test_cli_partial_and_metadata_action_separation(self):
        # Exercise actual argv/exit behavior only in a synthetic empty checkout.
        cli = self.root / "verify.py"
        cli.write_bytes((HERE / "verify.py").read_bytes())
        def run(*args):
            return subprocess.run([sys.executable, str(cli), *args], capture_output=True, text=True)
        self.assertNotEqual(run().returncode, 0)
        pending = run("--allow-incomplete")
        self.assertEqual(pending.returncode, 0)
        self.assertIn("0/6 receipts", pending.stdout)
        illformed = run("--allow-incomplete", "--session-id", "looks-like-register")
        self.assertNotEqual(illformed.returncode, 0)
        self.assertIn("requires --register", illformed.stderr)
        for action in ("--blind-out", "--review"):
            denied = run(action, str(self.out), "--allow-incomplete")
            self.assertNotEqual(denied.returncode, 0)
            self.assertIn("incomplete cohort", denied.stderr)
        self.complete()
        denied = run("--blind-out", str(self.out))
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("sealed six-receipt digest differs", denied.stderr)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
