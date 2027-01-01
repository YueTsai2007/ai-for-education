import csv
import re
import sys

ROSTER = "code,form1,form2,delay".split(",")
ANS = "code,form,version,stage,item,concept,transfer,hint,missing".split(",")
STAGES = ("pre", "post", "day7")
MISSING = {"declined", "skipped", "technical", "withdrawn_stage", "out_of_window", "pending"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, fields):
    with open(path, encoding="utf-8-sig", newline="") as fp:
        rows = csv.DictReader(fp)
        require(rows.fieldnames == fields, "unexpected fields")
        for row in rows:
            require(None not in row and None not in row.values(), "malformed row")
            yield row


def validate(roster, responses):
    people, scheduled, seen, versions = {}, set(), {}, {}
    for r in read(roster, ROSTER):
        c, a, b, d = (r[k] for k in ROSTER)
        require(re.fullmatch("[0-9A-F]{8}", c) and c not in people, "invalid or duplicate code")
        require(a in list("12345678") and b in list("12345678") and int(b) == int(a) % 8 + 1, "invalid form pair")
        require(d in ("yes", "no"), "invalid delay consent")
        people[c] = d
        scheduled.update((c, f, s) for f in (a, b) for s in STAGES)
    for r in read(responses, ANS):
        c, f, v, s, i, x, y, h, m = (r[k] for k in ANS)
        key = (c, f, s)
        require(key in scheduled and key not in seen, "unscheduled or duplicate observation")
        require(re.fullmatch(r"[A-Za-z0-9._-]{1,32}", v) and versions.setdefault((c, f), v) == v, "invalid or mixed version")
        require(i in (("C",) if s == "day7" else ("A", "B")), "wrong item")
        require(not (s == "day7" and people[c] == "no") or m == "declined", "delay consent conflict")
        require(m != "out_of_window" or s == "day7", "only day7 has a timing window")
        if m:
            require(m in MISSING and (x, y, h) == ("", "", ""), "invalid missingness or invented score")
        else:
            require(x in ("0", "1", "2") and y in ("0", "1", "2") and h in ("yes", "no"), "invalid score/hint")
        seen[key] = i
    require(scheduled == seen.keys(), "missing scheduled rows; state reason")
    require(all(seen[c, f, "pre"] != seen[c, f, "post"] for c, f in versions), "items reused")
    return len(people), len(seen)


if __name__ == "__main__":
    try:
        print("roster=%d rows=%d" % validate(*sys.argv[1:]))
    except (ValueError, OSError, TypeError) as error:
        sys.exit(str(error))
