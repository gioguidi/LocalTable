"""Audit the replication and, with --work, the reconstructed textbook references."""
import argparse
from collections import Counter
from decimal import Decimal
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
    from textbooks33.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 33)),
                                      *(f"textbooks{i}" for i in range(26, 33)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 33)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         dict(valn=3, farm=2, tex=4, forestry=1, quant=2, indiv=1, bus=3))
        books = self.data["books"].values()
        self.assertEqual(sum(len(b["candidatePages"]) for b in books), 133)
        self.assertEqual(sum(len(b["skipped"]) for b in books), 5)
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
                self.assertTrue(all(t["headerRows"] <= s < len(grid) for s in t["sections"]))
                filled += sum(bool(c) for r in grid for c in r)
                blank += sum(not c for r in grid for c in r)
        self.assertEqual((filled, blank), (445, 27))
        self.assertEqual(sum(len(t["words"]) - len(t["continuations"]) for t in self.cases), 134)
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 1)
        self.assertEqual(sum(bool(t["continuations"]) for t in self.cases), 5)
        self.assertEqual(sum(t["headerRows"] > 1 for t in self.cases), 0)
        self.assertEqual(sum(bool(t["sections"]) for t in self.cases), 1)

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1564)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 68, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1580, field)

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
            self.assertEqual(len(grids), 1272)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-310/datasets"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (4410, 3899))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (241, 2, 11))
        values = [c for t in cases for row in t["cells"][t["headerRows"]:]
                  for c in row[t["labelColumns"]:] if amount(c) is not None]
        self.assertEqual(sum(bool(re.search(r"\d,\d{3}", c)) for c in values), 102)
        self.assertEqual(sum("$" in c for c in values), 123)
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
        # Retain the one-cent mismatch in the printed amortization total.
        rows = refs["textbook33-001"]["cells"]
        charges = sum(amount(r[4])[0] for r in rows[1:-1])
        self.assertEqual(amount(rows[-1][4])[0] - charges, Decimal("0.01"))
        # Two displayed cash flows differ by one from subtracting rounded inputs.
        rows = refs["textbook33-002"]["cells"]
        differences = []
        for row in rows[2:-1]:
            income, reinvested, flow = (amount(row[i])[0] for i in (1, 3, 4))
            differences.append(flow - (income - reinvested))
        self.assertEqual(differences, [1, 0, 0, 0, 1])
        self.assertEqual(sum(amount(r[5])[0] for r in rows[2:-1]), amount(rows[-1][5])[0])
        # Each of the four farm columns balances despite blank and dashed entries.
        for key in ("textbook33-004", "textbook33-005"):
            for column in list(zip(*refs[key]["cells"]))[1:]:
                total = sum(v[0] for c in column[1:-1] if (v := amount(c)) is not None)
                self.assertEqual(total, amount(column[-1])[0])
        # Counts in the teacher guide differ from the second heading. Keep the print.
        rows = refs["textbook33-009"]["cells"]
        for col, difference in ((1, 0), (2, 7900)):
            reported = amount(rows[0][col].split("=")[-1].strip())[0]
            self.assertEqual(sum(amount(r[col])[0] for r in rows[1:]) - reported, difference)
        # Mortgage factors are per thousand dollars of principal.
        for row in refs["textbook33-013"]["cells"][1:]:
            self.assertEqual(amount(row[2])[0] * 200, amount(row[3])[0])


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
