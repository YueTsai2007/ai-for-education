import csv
import tempfile
import unittest
from pathlib import Path
from validate import ANS, ROSTER, validate


class Checks(unittest.TestCase):
    def check(self, edit=None, valid=False):
        # In-memory synthetic fixture only; never a pilot observation.
        roster = [["AB12EF34", "1", "2", "yes"]]
        rows = [["AB12EF34", f, "pilot1", s, i, "1", "2", "no", ""]
                for f in ["1", "2"] for s, i in zip(["pre", "post", "day7"], "ABC")]
        if edit:
            edit(roster, rows)
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for n, content in enumerate([[ROSTER, *roster], [ANS, *rows]]):
                p = Path(tmp) / str(n)
                with p.open("w", newline="") as fp:
                    csv.writer(fp).writerows(content)
                paths.append(p)
            if valid:
                validate(*paths)
            else:
                with self.assertRaises(ValueError):
                    validate(*paths)

    def test_fixtures(self):
        self.check(valid=True)
        for edit in [lambda r,a: a.pop(), lambda r,a: a.append(a[0]),
                     lambda r,a: r.clear(), lambda r,a: a[0].__setitem__(5,"3"),
                     lambda r,a: a[0].__setitem__(8,"skipped"),
                     lambda r,a: r[0].__setitem__(3,"no"),
                     lambda r,a: a[1].__setitem__(4,"A")]:
            with self.subTest(edit=edit):
                self.check(edit)
        self.check(lambda r,a: a[0].__setitem__(slice(5,9), ["","","","skipped"]), valid=True)

    def test_schedule_and_missingness(self):
        self.check(lambda r,a: r.append(r[0].copy()))
        self.check(lambda r,a: r[0].__setitem__(2, "5"))
        self.check(lambda r,a: a[0].__setitem__(slice(5,9), ["","","","out_of_window"]))
        self.check(lambda r,a: a[2].__setitem__(slice(5,9), ["","","","out_of_window"]), valid=True)
        self.check(lambda r,a: a[1].__setitem__(2,"other"))
