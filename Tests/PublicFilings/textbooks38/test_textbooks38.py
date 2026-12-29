"""Audit the teaching set and, with --work, the reconstructed textbook references."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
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
    from textbooks35.test_textbooks35 import relative_amounts
    from textbooks38.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 38)),
                                      *(f"textbooks{i}" for i in range(26, 38)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 38)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        books = self.data["books"]
        self.assertEqual((len(books), len(self.cases)), (16, 20))
        self.assertEqual(sum(len(b["candidatePages"]) for b in books.values()), 84)
        self.assertEqual(sum(len(b["skipped"]) for b in books.values()), 9)
        for key, book in self.data["books"].items():
            candidates = book["candidatePages"].copy()
            self.assertEqual(candidates, sorted(set(candidates)))
            random.Random(self.data["seed"]).shuffle(candidates)
            selected = [t["page"] for t in self.cases if t["book"] == key]
            self.assertIn(len(selected), (1, 2))
            skipped = set(map(int, book["skipped"]))
            reviewed = candidates[:len(selected) + len(skipped)]
            self.assertTrue(skipped.issubset(reviewed))
            self.assertEqual([p for p in reviewed if p not in skipped], selected, key)

    def test_locators(self):
        grids = []
        for t in self.cases:
            self.assertNotIn("cells", t)
            self.assertEqual(t["dpi"], 144)
            self.assertGreater(t["page"], 0)
            self.assertTrue(all(v >= 0 for v in t["crop"]))
            lines = t["words"]
            wraps = t["continuations"]
            self.assertEqual(wraps, sorted(set(wraps)))
            self.assertTrue(all(0 < i < len(lines) for i in wraps))
            indices = [i for row in lines for cell in row for i in cell]
            self.assertEqual(len(indices), len(set(indices)))
            self.assertGreaterEqual(min(indices), 0)
            rows = join_lines([["x" if c else "" for c in r] for r in lines], wraps)
            self.assertTrue(all(len(row) == len(rows[0]) for row in rows))
            sections = [i for i, row in enumerate(rows)
                        if i >= t["headerRows"] and not any(row[t["labelColumns"]:])]
            self.assertEqual(t["sections"], sections, t["key"])
            grids.extend(rows)
        self.assertEqual(Counter(t["headerRows"] for t in self.cases), {0: 1, 1: 13, 2: 6})
        cells = [c for r in grids for c in r]
        self.assertEqual((len(grids), len(cells), cells.count("")), (298, 984, 201))

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1796)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 135, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1816, field)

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
            self.assertEqual(len(grids), 1388)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication",
                 "accuracy-211/datasets", "accuracy-212/datasets", "accuracy-213/datasets",
                 "accuracy-214/datasets"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (5090, 4579))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (386, 17, 3))
        # Keep visible financial amounts outside the scorer's grammar separate from blanks.
        text = [c for t in cases for row in t["cells"][t["headerRows"]:]
                for c in row[t["labelColumns"]:] if amount(c) is None]
        unscored = [c for c in text if any(ch.isdigit() for ch in c)]
        self.assertEqual(len(unscored), 18)
        self.assertEqual(Counter(c for c in text if c not in unscored),
                         {"": 165, "?": 25, "-": 2, "–": 1, "acre": 6, "lbs": 2})
        prior = self.earlier_grids()
        seen = {targets(t) for t in prior}
        scaled = {relative_amounts(seq) for seq in seen}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            check_grid(self, t)
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertFalse(seq in seen, t["key"])
            ratio = relative_amounts(seq)
            self.assertIsNotNone(ratio, t["key"])
            self.assertFalse(ratio in scaled, t["key"])
            scaled.add(ratio)
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            rows.append((t["key"], many, one))

    def check_printed_values(self, refs):
        def grid(n):
            return refs[f"textbook38-{n:03d}"]["cells"]

        def value(cell):
            return amount(cell)[0]

        # The debit-side total for 001 is printed outside the excerpt after blank rows.
        self.assertEqual(sum(value(r[1]) for r in grid(1)[1:]), 523550)
        self.assertEqual(grid(3)[0][1:], ["2021", "2022"])
        self.assertEqual(grid(4)[0][1:], ["2020", "2021"])
        for col in list(zip(*grid(4)))[1:]:
            self.assertEqual(sum(map(value, col[2:5])), value(col[5]))
            self.assertEqual(value(col[8]) - value(col[13]), value(col[14]))
        self.assertEqual(grid(5)[0][1:], ["October", "November"])
        for col in list(zip(*grid(5)))[1:]:
            self.assertEqual(sum(map(value, col[2:4])), value(col[4]))
            self.assertEqual(sum(map(value, col[6:12])), value(col[12]))
            self.assertEqual(value(col[4]) - value(col[12]), value(col[13]))
            self.assertEqual(value(col[13]) + value(col[14]), value(col[15]))
        statement = grid(6)
        self.assertEqual(statement[1][1:], ["£Million"] * 4)
        for c, year in ((2, 5), (4, 6)):
            self.assertEqual(statement[0][c - 1], f"As at 31 December Year {year}")
            self.assertEqual(value(statement[13][c]) + value(statement[22][c]), value(statement[23][c]))
        self.assertEqual(grid(7)[0][1], "£")
        for n, tier in ((8, 0), (9, 1), (10, 0)):
            self.assertEqual(grid(n)[tier][1:], ["£000", "£000"])
        for n in (8, 10):
            for col in list(zip(*grid(n)))[1:]:
                self.assertEqual(sum(value(c) for c in col[1:-1] if c), value(col[-1].removeprefix("£")))
        # The exercise asks about a stock shortage. Never replace the printed 148 with 188.
        self.assertEqual([r[1] for r in grid(11)[1:6]], ["128", "400", "54", "286", "148"])
        self.assertEqual(grid(11)[-1][1:], ["50%", "50%", "60%"])
        for row in grid(12)[1:5] + grid(12)[7:9]:
            self.assertEqual(value(row[2]) * value(row[3]), value(row[4]))
        self.assertEqual(grid(13)[0][1:], ["2022", "2021"])
        for n in (14, 20):
            self.assertEqual(grid(n)[0][1:], ["29 Feb. 2024", "28 Feb. 2023"])
            self.assertEqual(grid(n)[1][1:], ["R", "R"])
        self.assertEqual(grid(14)[4][1:], ["66 650 Dr", "44 675 Cr"])
        self.assertEqual(grid(14)[-1][1], "0")
        self.assertEqual(grid(15)[0][1], "R")
        for col in list(zip(*grid(16)))[1:]:
            self.assertEqual(value(col[1]) - sum(map(value, col[2:5])), value(col[5]))
        self.assertEqual(refs["textbook38-017"]["labelColumns"], 0)
        for row in grid(17)[2:]:
            self.assertEqual(value(row[0]) * 1000, value(row[1]))
            self.assertEqual(value(row[1]) * value(row[2]), value(row[3]))
            self.assertEqual(value(row[1]) * value(row[4].replace("·", ".")), value(row[5]))
            self.assertEqual(value(row[5]) + value(row[6]), value(row[7]))
            self.assertEqual(value(row[3]) - value(row[7]), value(row[8]))
        self.assertEqual(grid(18)[0][1], "$’000")
        self.assertEqual(sum(value(r[1]) for r in grid(18)[2:-1] if r[1] != "–"), value(grid(18)[-1][1]))
        self.assertEqual(grid(19)[1][1], "Pre-harvest costs")
        for row in grid(19)[2:]:
            self.assertEqual(round(value(row[2]) * value(row[4]), 2), value(row[5]))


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
