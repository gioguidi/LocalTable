"""Audit the teaching set and, with --work, the reconstructed textbook references."""
import argparse
from collections import Counter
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
    from textbooks34.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 34)),
                                      *(f"textbooks{i}" for i in range(26, 34)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 34)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         dict(mit=2, sqa=4, high=4, nzr=1, ill=2, profit=5, csun=1, za=5,
                              workbook=5, biz=1, nza=1, purs=3, cap=2, ncert=2, cost=2))
        books = self.data["books"].values()
        self.assertEqual(sum(len(b["candidatePages"]) for b in books), 152)
        self.assertEqual(sum(len(b["skipped"]) for b in books), 11)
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
        self.assertEqual((filled, blank), (1339, 403))
        self.assertEqual(sum(len(t["words"]) - len(t["continuations"]) for t in self.cases), 437)
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 5)
        self.assertEqual(sum(bool(t["continuations"]) for t in self.cases), 13)
        self.assertEqual(sum(t["headerRows"] > 1 for t in self.cases), 8)
        self.assertEqual(sum(bool(t["sections"]) for t in self.cases), 13)

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1596)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 83, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1636, field)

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
            self.assertEqual(len(grids), 1288)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (4490, 3979))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (701, 33, 2))
        values = [c for t in cases for row in t["cells"][t["headerRows"]:]
                  for c in row[t["labelColumns"]:] if amount(c) is not None]
        self.assertEqual(sum(bool(re.search(r"\d,\d{3}", c)) for c in values), 278)
        self.assertEqual(sum(bool(re.search(r"\d \d{3}", c)) for c in values), 105)
        self.assertEqual(sum("$" in c for c in values), 128)
        # Check the printed sign separately from the scorer's numeric conversion.
        self.assertEqual(Counter(c.lstrip("$")[0] for c in values if amount(c)[0] < 0),
                         {"(": 27, "-": 3, "‐": 3})
        for cell, (value, _) in zip(values, numbers, strict=True):
            self.assertEqual(value < 0, cell.lstrip("$").startswith(("(", "-", "‐")), cell)
        prior = self.earlier_grids()
        seen = {targets(t) for t in prior}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            check_grid(self, t)
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertNotIn(seq, seen)
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            rows.append((t["key"], many, one))

    def check_printed_values(self, refs):
        def grid(n):
            return refs[f"textbook34-{n:03d}"]["cells"]

        def value(cell):
            return amount(cell)[0]

        # Operating profit is carried into a separate depreciation and tax schedule.
        self.assertEqual(grid(1)[-1][1:], grid(2)[1][1:])
        for col in list(zip(*grid(1)))[1:]:
            self.assertEqual(value(col[4]) + value(col[8]), value(col[9]))
        for col in list(zip(*grid(2)))[1:]:
            profit, depreciation, ebit, tax, net = map(value, col[1:])
            self.assertEqual(profit + depreciation, ebit)
            self.assertEqual(ebit + tax, net)

        # Both sides of the sparse trial balance and three T-accounts must balance.
        for n, pair in ((10, (1, 2)), (25, (2, 5)), (28, (2, 5)), (29, (2, 5))):
            rows = grid(n)[refs[f"textbook34-{n:03d}"]["headerRows"]:]
            self.assertEqual(rows[-1][pair[0]], rows[-1][pair[1]])
            for i in pair:
                total = sum(v[0] for r in rows[:-1] if (v := amount(r[i])) is not None)
                self.assertEqual(total, value(rows[-1][i]))

        # Parentheses and explicit negatives must carry through to each cash balance.
        for col in list(zip(*grid(13)))[1:]:
            self.assertEqual(value(col[1]) + value(col[5]) - value(col[-2]), value(col[-1]))
        self.assertEqual(value(grid(13)[-1][-1]), -1000)
        for debt, project in zip(grid(32)[2:], grid(34)[1:], strict=True):
            self.assertEqual(value(debt[1]), value(project[-1]))
            self.assertEqual(value(debt[1]) - value(debt[-2]), value(debt[-1]))
        for row in grid(35)[1:]:
            self.assertEqual(value(row[1]), -10000)
            self.assertGreater(value(row[2]), 0)
        self.assertEqual(grid(35)[1][-1], "")

        # Keep the one-unit discrepancy between printed expenses and their total.
        rows = grid(18)
        cost = sum(value(r[-1]) for r in rows[1:-1] if r[-1])
        self.assertEqual(cost - value(rows[-1][-1]), 1)
        self.assertEqual(grid(37)[10][1:], grid(37)[-1][1:])
        self.assertEqual(grid(38)[11][1:], ["3,00,000", "2,00,000"])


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
