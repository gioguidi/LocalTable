"""Audit the teaching set and, with --work, the reconstructed textbook references."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, numeric_rows, read_manifests, targets
    from photo_source import digest
    from textbooks28.test_textbooks28 import single_amount_rows
    from textbooks29.rebuild import join_lines
    from textbooks35.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


def relative_amounts(seq):
    """Catch the same exercise reprinted in different units."""
    distinct = {n for n, _ in seq if n}
    if len(distinct) >= 4:
        first_value = Fraction(next(n for n, _ in seq if n))
        return tuple((Fraction(n) / first_value, pct) for n, pct in seq)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 35)),
                                      *(f"textbooks{i}" for i in range(26, 35)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 35)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         dict(sqa=3, ga=3, purdue=1, ext=1, soas=3, worth=1,
                              za=2, nz=3, acca=2, fma=1))
        books = self.data["books"].values()
        self.assertEqual(sum(len(b["candidatePages"]) for b in books), 76)
        self.assertEqual(sum(len(b["skipped"]) for b in books), 2)
        for key, book in self.data["books"].items():
            candidates = book["candidatePages"].copy()
            self.assertEqual(candidates, sorted(set(candidates)))
            random.Random(self.data["seed"]).shuffle(candidates)
            selected = [t["page"] for t in self.cases if t["book"] == key]
            skipped = set(map(int, book["skipped"]))
            reviewed = candidates[:len(selected) + len(skipped)]
            self.assertTrue(skipped.issubset(reviewed))
            self.assertEqual([p for p in reviewed if p not in skipped], selected, key)

    def test_locators(self):
        filled = blank = 0
        for t in self.cases:
            with self.subTest(case=t["key"]):
                self.assertNotIn("cells", t)
                x, y, w, h = t["crop"]
                self.assertTrue(min(x, y) >= 0 and min(w, h) > 0 and t["page"] > 0)
                self.assertEqual(t["dpi"], 144)
                lines = t["words"]
                self.assertTrue(all(len(row) == len(lines[0]) for row in lines))
                indices = [i for row in lines for cell in row for i in cell]
                self.assertTrue(all(isinstance(i, int) and i >= 0 for i in indices))
                self.assertEqual(len(set(indices)), len(indices))
                wraps = t["continuations"]
                self.assertEqual(wraps, sorted(set(wraps)))
                self.assertTrue(all(0 < i < len(lines) for i in wraps))
                grid = join_lines([["x" if c else "" for c in r] for r in lines], wraps)
                self.assertTrue(0 <= t["headerRows"] < len(grid))
                self.assertTrue(0 <= t["labelColumns"] < len(grid[0]))
                self.assertEqual(t["sections"], sorted(set(t["sections"])))
                self.assertTrue(all(t["headerRows"] <= s < len(grid) for s in t["sections"]))
                filled += sum(bool(c) for r in grid for c in r)
                blank += sum(not c for r in grid for c in r)
        self.assertEqual((filled, blank), (630, 166))
        self.assertEqual(sum(len(t["words"]) - len(t["continuations"]) for t in self.cases), 223)
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 4)
        self.assertEqual(sum(bool(t["continuations"]) for t in self.cases), 7)
        self.assertEqual(sum(t["headerRows"] > 1 for t in self.cases), 5)
        self.assertEqual(sum(bool(t["sections"]) for t in self.cases), 9)

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1676)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 93, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1696, field)

    def test_pinned_inputs(self):
        hashes = {t["key"] + ".png": t["png"] for t in self.cases}
        images = (json.dumps(hashes, indent=2) + "\n").encode()
        lock = f"{sha256(images).hexdigest()}  images.json\n{self.data['referencesSha256']}  references.json\n"
        lock += "".join(f"{hashes[name]}  images/{name}\n" for name in sorted(hashes))
        self.assertEqual(sha256(lock.encode()).hexdigest(), LOCKS["textbook-test"])
        if self.work is not None:
            self.assertEqual((self.work / "LOCK.sha256").read_bytes(), lock.encode())
            self.assertEqual((self.work / "images.json").read_bytes(), images)
            for name, expected in hashes.items():
                self.assertEqual(digest(self.work / "images" / name), expected)
            path = self.work / "references.json"
            self.assertEqual(digest(path), self.data["referencesSha256"])
            refs = json.loads(path.read_bytes())
            self.assertEqual(set(refs), {t["key"] for t in self.cases})
            cases = [dict(t, **refs[t["key"]]) for t in self.cases]
            self.check_references(cases)
            self.check_printed_values(refs)

    def earlier_grids(self):
        if self.prior_root is None:
            grids = [t for t in self.prior if "cells" in t]
            self.assertEqual(len(grids), 1328)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication",
                 "accuracy-211/datasets"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (4730, 4219))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (333, 13, 6))
        body = [c for t in cases for row in t["cells"][t["headerRows"]:]
                for c in row[t["labelColumns"]:]]
        self.assertEqual((len(body), body.count(""), body.count("–")), (505, 146, 2))
        values = [c for c in body if amount(c) is not None]
        self.assertEqual(sum(bool(re.search(r"\d,\d{3}", c)) for c in values), 127)
        self.assertEqual(sum(bool(re.search(r"\d \d{3}", c)) for c in values), 37)
        self.assertEqual(sum("$" in c for c in values), 87)
        # Check the printed sign separately from the scorer's numeric conversion.
        self.assertEqual(Counter(c.lstrip("$")[0] for c in values if amount(c)[0] < 0),
                         {"(": 5, "-": 2, "–": 6})
        for cell, (value, _) in zip(values, numbers, strict=True):
            self.assertEqual(value < 0, cell.lstrip("$").startswith(("(", "-", "–")), cell)
        prior = self.earlier_grids()
        seen = {targets(t) for t in prior}
        scaled = {relative_amounts(seq) for seq in seen}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            check_grid(self, t)
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertNotIn(seq, seen)
            ratio = relative_amounts(seq)
            self.assertIsNotNone(ratio, t["key"])
            self.assertNotIn(ratio, scaled, t["key"])
            scaled.add(ratio)
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            rows.append((t["key"], many, one))

    def check_printed_values(self, refs):
        def grid(n):
            return refs[f"textbook35-{n:03d}"]["cells"]

        def value(cell):
            return amount(cell)[0]

        # A reported dash and an empty cell both differ from a printed zero.
        self.assertEqual(grid(1)[6][1], "–")
        self.assertEqual(grid(1)[9][2:], ["", ""])
        for side in list(zip(*grid(2)))[1:]:
            self.assertEqual(sum(value(c) for c in side[2:-1] if c), value(side[-1]))

        # The May amount in this printed cash budget disagrees with both totals.
        budget = grid(4)
        flowers = budget[5]
        self.assertEqual(value(flowers[-1]) - value(flowers[5]), 100)
        details = sum(value(r[5]) for r in budget[2:-1] if r[5])
        self.assertEqual(value(budget[-1][5]) - details, 100)
        statement = grid(5)
        self.assertEqual([r[-1] for r in budget[2:]], [r[-1] for r in statement[1:6]])
        self.assertEqual(value(statement[5][1]) - value(statement[-2][1]), value(statement[-1][1]))
        assets = grid(6)
        self.assertEqual(value(assets[-1][1]), value(assets[-2][-1]) + value(assets[-3][-1]))

        # Scenario results have whole-percent precision. The loss is rounded.
        for col in list(zip(*grid(8)))[1:]:
            sales, _, variable, margin, fixed, net, ratio = map(value, col[1:])
            self.assertEqual(sales - variable, margin)
            self.assertEqual(margin - fixed, net)
            self.assertEqual(round(net / sales, 2), ratio)
        self.assertEqual(grid(8)[-1][4], "-13%")

        # Keep the initial outflows and the printed, rounded discount factors.
        for i in (9, 10, 11):
            self.assertLess(value(grid(i)[1][1]), 0)
        totals = [sum(value(r[i]) for r in grid(11)[1:]) for i in (3, 5)]
        self.assertEqual(totals, [47447, -4441])
        self.assertEqual(refs["textbook35-012"]["labelColumns"], 0)
        for row in grid(12)[1:]:
            for rate, paid in zip(grid(12)[0][1:], row[1:], strict=True):
                self.assertEqual(value(row[0]) * value(rate), value(paid))

        # Totals are measured using the printed units. Preserve text with suffixes.
        for side in list(zip(*grid(15)))[1:]:
            self.assertEqual(value(side[-3]) + value(side[-2]), value(side[-1]))
        self.assertEqual(sum(value(r[1]) for r in grid(17)[1:-1]), value(grid(17)[-1][1]))
        for row in grid(19)[2:]:
            self.assertEqual(sum(value(v) for v in row[1:-1]), value(row[-1]))
        self.assertTrue(grid(13)[0][-1].startswith("R"))
        self.assertTrue(all(r[-1].endswith(" million") for r in grid(20)[:4]))
        for row in [grid(13)[0], *grid(20)[:4]]:
            self.assertIsNone(amount(row[-1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    if args.prior and not args.work:
        parser.error("--prior requires --work")
    TextbookTests.work = args.work
    TextbookTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
