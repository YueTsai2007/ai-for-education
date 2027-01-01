#!/usr/bin/env python3
"""Validate first-draft custody; never infer a score from a file's existence."""
import argparse
import hashlib
import json
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLOTS = ("C1", "C2", "C3", "T1", "T2", "T3")
INPUTS = {"task.md", "source.md", "treatment.md", "rubric.md"}
SKILL = {"SKILL.md", "assets/icon.svg", "references/exam-triage-protocol.md",
         "references/scoring-and-boundaries.md", "scripts/build_exam_studio.py", "scripts/exam_engine.py"}
DIMS = ("scope", "math", "transfer", "blueprint", "interaction", "delivery", "visual", "creativity")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keys(obj, names, context):
    require(isinstance(obj, dict) and set(obj) == set(names), f"{context}: wrong/missing keys")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    require(path.is_file() and not path.is_symlink(), f"not a regular file: {path.name}")
    return path.read_bytes()


def load(path):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            require(k not in d, f"duplicate JSON key: {k}")
            d[k] = v
        return d
    return json.loads(read(path).decode("utf-8"), object_pairs_hook=unique)


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def utc(value):
    require(isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)", value), "expected UTC ISO timestamp")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def frozen(root):
    c = load(root / "cohort.json")
    keys(c, {"schema_version", "slots", "base_commit", "skill_path", "sha256", "skill_sha256",
             "model", "reasoning_effort"}, "cohort")
    require(type(c["schema_version"]) is int and c["schema_version"] == 1 and
            c["slots"] == list(SLOTS), "expected six fixed control/treatment slots")
    require(c["base_commit"] == "7457c7150bbfe5ef9bdded9c1fc7d2d13c717b36" and
            c["skill_path"] == "skills/exam-prep-coach" and c["model"] == "gpt-6.2-astra"
            and c["reasoning_effort"] == "medium", "unexpected study configuration")
    keys(c["sha256"], INPUTS, "input manifest")
    for name in INPUTS:
        require(digest(read(root / name)) == c["sha256"][name], f"frozen input differs: {name}")
    keys(c["skill_sha256"], SKILL, "skill manifest")
    require(all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v)
                for v in c["skill_sha256"].values()), "invalid Skill file digest")
    mapping = load(root / "arm-map.json")
    keys(mapping, SLOTS, "arm map")
    require(all(isinstance(x, str) and re.fullmatch(r"sheet-[0-9a-f]{8}", x) for x in mapping.values())
            and len(set(mapping.values())) == 6, "blind IDs must be unique anonymous tokens")
    # These pre-existing contract bytes are independent of operator-edited receipts.
    # This is a regression guard, not a cryptographic signature or proof of custody.
    require(digest(read(root / "cohort.json")) == "936c232cc45e099f69b11126eadf94126ada97ea46585b2c8e2fd547c7a56d74",
            "changed frozen cohort")
    require(digest(read(root / "arm-map.json")) == "1abf11eb510bc365c0717e95d240b0716be553d846300fee960ceba34836ee47",
            "changed frozen blind assignment")
    return c, mapping


def check_skill(root, payload):
    """Check the actual delivery directory, not a subset of a whole checkout."""
    c, _ = frozen(root)
    require(payload.is_dir() and not payload.is_symlink(), "expected a regular Skill directory")
    entries = list(payload.rglob("*"))
    require(not any(p.is_symlink() for p in entries), "symlink in Skill delivery")
    files = {p.relative_to(payload).as_posix() for p in entries if not p.is_dir()}
    require(files == SKILL, f"incorrect Skill payload: extra={sorted(files - SKILL)}, missing={sorted(SKILL - files)}")
    for name, expected in c["skill_sha256"].items():
        require(digest(read(payload / name)) == expected, "changed Skill file: " + name)


def check_record(root, slot, data, receipt, used_sessions, cohort):
    keys(receipt, {"slot", "session_id", "model", "reasoning_effort", "started_at", "ended_at",
                   "timing_source", "cohort_sha256", "draft_sha256", "arm_map_sha256"}, "receipt")
    require(data.strip() and receipt["slot"] == slot, "empty draft or wrong receipt slot")
    require(receipt["model"] == cohort["model"] and receipt["reasoning_effort"] == cohort["reasoning_effort"],
            "mixed model/effort")
    require(nonempty(receipt["timing_source"]) and nonempty(receipt["session_id"]), "missing provenance")
    session = receipt["session_id"].strip()
    require(session == receipt["session_id"] and session not in used_sessions, "duplicate or padded session ID")
    require(utc(receipt["ended_at"]) >= utc(receipt["started_at"]), "reversed time interval")
    require(digest(data) == receipt["draft_sha256"], "first-draft digest mismatch")
    require(digest(read(root / "cohort.json")) == receipt["cohort_sha256"] and
            digest(read(root / "arm-map.json")) == receipt["arm_map_sha256"], "changed cohort or blind assignment")
    used_sessions.add(session)


def audit(root, incomplete=False):
    c, mapping = frozen(root)
    rd = root / "runs"
    rows, seen = {}, set()
    if rd.exists() or rd.is_symlink():
        require(rd.is_dir() and not rd.is_symlink(), "invalid runs directory")
        for sub in sorted(rd.iterdir()):
            slot = sub.name
            require(slot in SLOTS and sub.is_dir() and not sub.is_symlink(), f"unexpected run: {slot}")
            require({x.name for x in sub.iterdir()} == {"draft.html", "receipt.json"}, f"incomplete run: {slot}")
            r, data = load(sub / "receipt.json"), read(sub / "draft.html")
            check_record(root, slot, data, r, seen, c)
            rows[slot] = r
    require(incomplete or len(rows) == 6, f"incomplete cohort: {len(rows)}/6; no export or scores")
    return c, mapping, rows


def verify_seal(root):
    """Pin the six closed receipts; audit() binds the HTML and frozen inputs to each receipt."""
    audit(root)
    aggregate = digest(b"".join(hashlib.sha256(read(root / "runs" / s / "receipt.json")).digest() for s in SLOTS))
    require(aggregate == "c879c4ffec29e0ef79c13f9c1337e55648210de160e2a55aefbb7723d7f9ea71",
            "sealed six-receipt digest differs")
    return aggregate


@contextmanager
def registration_lock(root):
    # Separate slots can still conflict on a session alias. Serialise the
    # entire validation + rename, without touching a sealed run on failure.
    lock = root / ".registration-in-progress"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("registration in progress; retry after the current registration finishes") from None
    try:
        yield
    finally:
        lock.rmdir()


def register(root, slot, draft, session_id, started_at, ended_at, model, timing_source, reasoning_effort):
    with registration_lock(root):
        c, _, rows = audit(root, True)
        require(slot in SLOTS and slot not in rows, f"unknown/already registered slot: {slot}")
        data = read(draft)
        r = dict(slot=slot, session_id=session_id, started_at=started_at, ended_at=ended_at,
                 model=model, reasoning_effort=reasoning_effort, timing_source=timing_source,
                 cohort_sha256=digest(read(root / "cohort.json")), arm_map_sha256=digest(read(root / "arm-map.json")),
                 draft_sha256=digest(data))
        check_record(root, slot, data, r, {v["session_id"] for v in rows.values()}, c)
        target = root / "runs" / slot
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp) / "record"
            stage.mkdir()
            (stage / "draft.html").write_bytes(data)
            dump(stage / "receipt.json", r)
            stage.rename(target)


class Envelope(HTMLParser):
    """Look only for the document wrapper. Do not execute or rate its contents."""
    def __init__(self):
        super().__init__()
        self.opens = self.closes = 0
        self.valid = True

    def handle_starttag(self, tag, attrs):
        if tag == "html":
            self.opens += 1
        if self.opens != 1 or self.closes:
            self.valid = False

    def handle_endtag(self, tag):
        if tag == "html":
            self.closes += 1
            if self.opens != 1 or self.closes != 1:
                self.valid = False

    def handle_startendtag(self, tag, attrs):
        if tag == "html":
            self.valid = False
        super().handle_startendtag(tag, attrs)

    def handle_data(self, value):
        if value.strip() and (self.opens != 1 or self.closes):
            self.valid = False


def html_envelope(data):
    data = data.strip().removeprefix(b"\xef\xbb\xbf").lstrip()
    if not (re.match(rb"(?:<!doctype\s+html\b|<html(?:\s|>))", data, re.I)
            and re.search(rb"</html\s*>\s*$", data, re.I)):
        return False
    parser = Envelope()
    try:
        parser.feed(data.decode("latin-1"))  # HTML tag names are ASCII; don't change the draft's bytes.
        parser.close()
    except (ValueError, AssertionError):
        return False
    return parser.valid and parser.opens == parser.closes == 1


def readiness(root, rows):
    """Conservative document-envelope screen, not a browser/quality test."""
    digests, documents = {}, 0
    for slot, r in rows.items():
        documents += html_envelope(read(root / "runs" / slot / "draft.html"))
        digests.setdefault(r["draft_sha256"], []).append(slot)
    repeated = [slots for slots in digests.values() if len(slots) > 1]
    return documents, repeated


def ready_for_review(root):
    c, mapping, rows = audit(root)
    documents, repeated = readiness(root, rows)
    require(documents == 6, f"{documents}/6 have a complete HTML envelope; retain failures, no comparison")
    require(not repeated, f"repeated exact draft bytes: {repeated}; check custody, no comparison")
    # Never reject bare "C1" (a legitimate math label) or "control" (a UI term).
    alias = "|".join(re.escape(r["session_id"]) for r in rows.values())
    explicit = (r"exam-prep-coach|(?:gpt-6\.2-)?astra\b|no[-_ ]?skill\b|"
                r"\b(?:control|treatment)[ -](?:arm|group)\b|"
                r"(?:arm|slot|cohort|generator|session(?:_id)?|组别|生成槽位)[\x22\x27]?\s*[:=：]\s*[\x22\x27]?"
                rf"(?:[CT][123]\b|control\b|treatment\b|对照组|实验组|处理组|(?:{alias})(?![\w-]))")
    for slot in SLOTS:
        data = unescape(read(root / "runs" / slot / "draft.html").decode("utf-8", errors="replace"))
        require(not re.search(explicit, data, re.I),
                f"explicit attribution in {slot}; do not edit first draft or call this blinded")
    return c, mapping, rows


def export(root, out):
    _, mapping, _ = ready_for_review(root)
    require(not out.exists() and not out.is_symlink(), "blind destination must not exist")
    require(root.resolve() not in out.resolve().parents, "export outside the comparison directory")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "packet"
        stage.mkdir()
        template = {}
        for slot, anon in sorted(mapping.items(), key=lambda p: p[1]):
            data = read(root / "runs" / slot / "draft.html")
            (stage / (anon + ".html")).write_bytes(data)
            template[anon] = dict(draft_sha256=digest(data),
                                  ratings={k: {"score": None, "evidence": ""} for k in DIMS},
                                  critical_errors=[], blindness_note="")
        for name in ("source.md", "rubric.md", "task.md"):
            (stage / name).write_bytes(read(root / name))
        dump(stage / "review-template.json", dict(reviewer_type=None, reviewer_id="", blind_attestation=False,
                                                 sheets=template))
        stage.rename(out)


def report(root, path):
    _, mapping, rows = ready_for_review(root)  # always requires 3+3, even with --allow-incomplete
    review = load(path)
    keys(review, ("reviewer_type", "reviewer_id", "blind_attestation", "sheets"), "review")
    require(review["reviewer_type"] in ("teacher", "ai_proxy") and nonempty(review["reviewer_id"])
            and review["blind_attestation"] is True, "missing independent reviewer attestation")
    reviewer_id = review["reviewer_id"].strip()
    require(reviewer_id.casefold() not in {r["session_id"].casefold() for r in rows.values()},
            "reviewer alias matches a generation session; independence not established")
    keys(review["sheets"], mapping.values(), "review sheets")
    per_slot, untested = {}, False
    for slot, anon in mapping.items():
        s = review["sheets"][anon]
        keys(s, ("draft_sha256", "ratings", "critical_errors", "blindness_note"), "sheet")
        require(s["draft_sha256"] == rows[slot]["draft_sha256"] and nonempty(s["blindness_note"]),
                "wrong draft or missing blinding disclosure")
        errors = s["critical_errors"]
        require(isinstance(errors, list) and all(nonempty(e) for e in errors), "invalid critical findings")
        keys(s["ratings"], DIMS, "ratings")
        values = {}
        for dim in DIMS:
            item = s["ratings"][dim]
            keys(item, ("score", "evidence"), "rating")
            v = item["score"]
            require((v is None or (type(v) is int and 0 <= v <= 2)) and nonempty(item["evidence"]),
                    f"{anon}.{dim}: need anchored score or null plus observation/untested reason")
            values[dim] = v
        require(not errors or values["math"] == 0, "critical factual error requires math=0")
        untested |= any(v is None for v in values.values())
        per_slot[slot] = (values, errors)
    role = review["reviewer_type"]
    print(f"Reviewer: {role} ({reviewer_id}; self-declared, not credential verification).")
    print("Submitted review SHA-256:", digest(read(path)))
    if role == "ai_proxy":
        print("Independent AI proxy review, not a human teacher assessment or learner outcome.")
    for slot in SLOTS:
        vals, errors = per_slot[slot]
        print(slot, mapping[slot], " ".join(f"{k}={v if v is not None else 'untested'}" for k,v in vals.items()),
              "critical_errors=" + str(len(errors)), "CRITICAL FAIL" if errors else "")
        for error in errors:
            print("  Critical finding:", error)
    if untested:
        return "Missing observations: no combined scores or arm comparison."
    return "Descriptive totals /16 only: " + "; ".join(
        f"{arm}={[sum(per_slot[s][0].values()) for s in SLOTS if s.startswith(arm)]}" for arm in "CT"
    ) + ". Not evidence of learning gains or a stable treatment effect."


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group()
    action.add_argument("--register", nargs=2, metavar=("SLOT", "DRAFT"))
    action.add_argument("--sealed", action="store_true", help="verify the actual closed 3+3 receipt set; no grading")
    action.add_argument("--blind-out", type=Path)
    action.add_argument("--review", type=Path, help="unblind ONE locked independent review; never pool roles")
    action.add_argument("--check-skill", type=Path, help="verify treatment's allowed payload against its pin")
    p.add_argument("--allow-incomplete", action="store_true", help="audit pending slots, not scores")
    for option in ("session-id", "started-at", "ended-at", "model", "timing-source", "reasoning-effort"):
        p.add_argument("--" + option)
    args = p.parse_args()
    if not args.register and any(getattr(args, k) is not None for k in
                                 ("session_id", "started_at", "ended_at", "model", "timing_source", "reasoning_effort")):
        p.error("registration metadata requires --register SLOT DRAFT")
    try:
        if args.blind_out or args.review:
            verify_seal(ROOT)  # Never distribute or score a self-consistent replacement cohort.
        if args.register:
            slot, file = args.register
            register(ROOT, slot, Path(file), args.session_id, args.started_at, args.ended_at, args.model, args.timing_source, args.reasoning_effort)
            print(f"Sealed {slot}; never replace it with a revision.")
        elif args.sealed:
            print(f"Verified the sealed 6/6 receipt set: {verify_seal(ROOT)}. No grading performed.")
        elif args.blind_out:
            export(ROOT, args.blind_out)
            print("Wrote anonymous files only. Share the packet, not this checkout.")
        elif args.review:
            print(report(ROOT, args.review))
        elif args.check_skill:
            check_skill(ROOT, args.check_skill)
            print("Only the six allowed pinned Skill files are present and their digests match.")
        else:
            _, _, rows = audit(ROOT, args.allow_incomplete)
            print(f"Validated inputs and {len(rows)}/6 receipts; pending: {', '.join(s for s in SLOTS if s not in rows) or 'none'}.")
            documents, repeated = readiness(ROOT, rows)
            print(f"Complete HTML envelopes (not runtime tests): {documents}/6; repeated SHA-256 groups: {repeated or 'none'}.")
            print("No grading performed; no teacher or learner outcome inferred.")
    except (ValueError, OSError) as e:
        p.exit(1, f"ERROR: {e}\n")


if __name__ == "__main__":
    main()
