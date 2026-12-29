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
    from textbooks37.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 37)),
                                      *(f"textbooks{i}" for i in range(26, 37)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 37)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        books = self.data["books"]
        self.assertEqual((len(books), len(self.cases)), (14, 20))
        self.assertEqual(sum(len(b["candidatePages"]) for b in books.values()), 56)
        self.assertEqual(sum(len(b["skipped"]) for b in books.values()), 5)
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
        self.assertEqual(Counter(t["headerRows"] for t in self.cases), {1: 13, 2: 7})
        cells = [c for r in grids for c in r]
        self.assertEqual((len(grids), len(cells), cells.count("")), (231, 784, 156))

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1756)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 119, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1776, field)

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
            self.assertEqual(len(grids), 1368)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication",
                 "accuracy-211/datasets", "accuracy-212/datasets", "accuracy-213/datasets"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (4970, 4459))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (309, 21, 6))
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
            return refs[f"textbook37-{n:03d}"]["cells"]

        def value(cell):
            return amount(cell)[0]

        self.assertEqual(grid(1)[0][1:], ["$000", "$000"])
        income = grid(1)
        for start, finish in ((2, 5), (7, 15)):
            self.assertEqual(sum(value(r[1]) for r in income[start:finish + 1]), value(income[finish][2]))
        self.assertEqual(value(income[5][2]) - value(income[15][2]), value(income[16][2]))
        self.assertEqual(value(income[16][2]) - value(income[17][2]), value(income[18][2]))
        self.assertEqual(grid(2)[1][1:], ["$000", "$000"])
        for year, start in ((2024, 2), (2025, 6)):
            self.assertEqual(grid(2)[start][0], f"As at 31 March {year}")
            for col in list(zip(*grid(2)))[1:]:
                self.assertEqual(value(col[start + 1]) + value(col[start + 2]), value(col[start + 3]))
        for n in (3, 4):
            self.assertEqual(grid(n)[:2], [["", "2024", "", "2025", ""], ["", "$", "$", "$", "$"]])
        for c in (1, 3):
            self.assertEqual(sum(value(r[c]) for r in grid(3)[6:8]), value(grid(3)[7][c + 1]))
            self.assertEqual(sum(value(r[c]) for r in grid(4)[4:8]), value(grid(4)[7][c + 1]))
        for col in list(zip(*grid(6)))[1:]:
            self.assertEqual(value(col[5]) - value(col[12]), value(col[13]))
        self.assertEqual([grid(7)[i][0] for i in (3, 10)], ["Bank statement (extract)", "EFTPOS receipts issued"])
        self.assertEqual(grid(8)[0][1], "£")
        self.assertEqual(grid(9)[0][1:], ["Dec. 2021", "Jan. 2022"])
        self.assertEqual(grid(10)[0][1:], ["28 Feb. 2021", "29 Feb. 2020"])
        self.assertEqual(grid(11)[0][1:], ["30 June 2021", "30 June 2020"])
        self.assertEqual(grid(12)[0][1:], ["2023", "2022"])
        for n, unit in ((10, "R"), (11, "(R)"), (12, "R")):
            self.assertEqual(grid(n)[1][1:], [unit, unit])
        self.assertEqual(grid(12)[4][1:], ["27 800 (Cr)", "42 500 (Dr)"])
        for col in list(zip(*grid(13)))[1:]:
            self.assertEqual(value(col[1]) * value(col[2]), value(col[3]))
        for col in list(zip(*grid(14)))[1:]:
            self.assertEqual(sum(map(value, col[3:8])), value(col[8]))
        for col in list(zip(*grid(15)))[1:]:
            self.assertEqual(value(col[2]) - value(col[3]), value(col[4]))
            self.assertEqual(round(value(col[4]) / value(col[3]), 4), value(col[5]))
        for row in grid(16)[1:]:
            self.assertEqual(value(row[1]) + value(row[2]), value(row[3]))
        # Keep the printed custom-hire quantity even though the extension disagrees.
        self.assertEqual(grid(17)[5][1:], ["acre", "350.00", "10", "350.00"])
        self.assertEqual(grid(17)[9][3], "550.00*")
        self.assertEqual(grid(18)[0], ["Item", "Unit", "Quantity", "Price", "Total"])
        self.assertEqual(grid(18)[0], grid(19)[0])
        self.assertEqual(sum(value(r[-1]) for r in grid(18)[2:-1]), value(grid(18)[-1][-1]))
        for row in grid(18)[2:-1] + grid(19)[2:]:
            if row[2]:
                self.assertEqual(round(value(row[2]) * value(row[3]), 2), value(row[4]))
        self.assertEqual(sum(value(r[1]) for r in grid(20)[1:-1]), value(grid(20)[-1][1]))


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
