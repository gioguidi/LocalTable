"""Audit the pilot metadata and optionally the public source files without OCR."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, numeric_rows, read_manifests, targets
    from photo_source import digest
    from textbooks28.rebuild import recover
    from textbooks28.test_textbooks28 import single_amount_rows
    from textbooks35.test_textbooks35 import relative_amounts
    from textbooks39.test_textbooks39 import candidate_pages
    from textbooks44 import test_textbooks44 as previous_checks
    from textbooks45.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.books = cls.data["books"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 45)),
                                      *(f"textbooks{i}" for i in range(26, 45)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_selection(self):
        self.assertEqual(len(self.cases), 16)
        self.assertEqual(len(self.books), 10)
        self.assertEqual(set(self.books), {t["book"] for t in self.cases})
        self.assertEqual(sum(len(b["candidatePages"]) for b in self.books.values()), 278)
        for book in self.books.values():
            pages = book["candidatePages"]
            self.assertEqual(sorted(set(pages)), pages)
            if self.sources:
                pdf = self.sources / book["file"]
                self.assertEqual(digest(pdf), book["sha256"])
                self.assertEqual(candidate_pages(pdf), pages)
        for t in self.cases:
            self.assertIn(t["page"], self.books[t["book"]]["candidatePages"])
        pages = {(t["book"], t["page"]) for t in self.cases}
        self.assertEqual(len(pages), 16)
        widths = Counter(len(t["words"][0]) - t["labelColumns"] for t in self.cases)
        self.assertEqual(widths, {1: 1, 2: 8, 3: 5, 4: 1, 6: 1})
        self.assertEqual(sum("span" in t for t in self.cases), 10)

    def test_new_documents(self):
        self.assertEqual(len(self.prior), 2070)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 220)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 2086)

    test_locators = previous_checks.TextbookTests.test_locators
    check_crop = previous_checks.TextbookTests.check_crop

    def test_inputs(self):
        hashes = {t["key"] + ".png": t["png"] for t in self.cases}
        images = (json.dumps(hashes, indent=2) + "\n").encode()
        lock = f"{sha256(images).hexdigest()}  images.json\n{self.data['referencesSha256']}  references.json\n"
        lock += "".join(f"{hashes[name]}  images/{name}\n" for name in sorted(hashes))
        self.assertEqual(sha256(lock.encode()).hexdigest(), LOCKS["textbook-test"])
        if not self.work:
            return
        self.assertEqual((self.work / "LOCK.sha256").read_text(), lock)
        for line in lock.splitlines():
            expected, path = line.split("  ")
            self.assertEqual(digest(self.work / path), expected)
        refs = json.loads((self.work / "references.json").read_bytes())
        self.assertEqual(set(refs), {t["key"] for t in self.cases})
        cases = [dict(t, **refs[t["key"]]) for t in self.cases]
        for t in cases:
            check_grid(self, t)
            self.assertEqual([i for i, row in enumerate(t["cells"])
                              if i >= t["headerRows"] and not any(row[t["labelColumns"]:])],
                             sorted(t["sections"] + t.get("blankDataRows", [])))
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (303, 26, 27))
        other = [cell for t in cases for row in t["cells"][t["headerRows"]:]
                 for cell in row[t["labelColumns"]:] if cell and amount(cell) is None]
        self.assertEqual(other, ["-"] * 11)
        if self.sources:
            physical = {t["key"]: t.copy() for t in self.cases}
            for name, book in self.books.items():
                recover(self.sources / book["file"], [t for t in physical.values() if t["book"] == name])
            for t in cases:
                self.check_crop(t, physical[t["key"]]["cells"])
        self.check_print(cases)
        self.check_overlap(cases)

    def check_print(self, cases):
        def n(text):
            return amount(text)[0]

        grids = {int(t["key"][-3:]): t["cells"] for t in cases}
        self.assertEqual(grids[1][2][:2], ["1", "1991"])
        for col in list(zip(*grids[2]))[1:3]:
            self.assertEqual(sum(n(v) for v in col[2:-1]), n(col[-1]))
        self.assertEqual(sum(n(v) for v in grids[3][-1][1:3]), n(grids[3][-1][-1]))
        for col in list(zip(*grids[4]))[1:]:
            self.assertEqual(sum(n(v) for v in col[3:9]), n(col[9]))
            self.assertEqual(sum(n(v) for v in col[11:16]), n(col[16]))
            self.assertEqual(n(col[9]) + n(col[16]), n(col[17]))
        self.assertEqual(self.cases[4]["headingSpan"], [1, 2, 2])
        self.assertEqual(grids[5][1][2:], ["Unrealized", "", ""])
        for row in grids[5][4:]:
            if row[-1]:
                self.assertEqual(sum(n(v) for v in row[1:-1] if v), n(row[-1]))
        self.assertEqual(grids[6][0][1:], [str(i) for i in range(1989, 1995)])
        for col in list(zip(*grids[7]))[2:]:
            self.assertEqual(n(col[3]) - n(col[2]), n(col[4]))
        for case in (8, 9):
            start = self.cases[case - 1]["headerRows"]
            for end in self.cases[case - 1]["sections"]:
                group = grids[case][start:end]
                self.assertEqual(sum(n(row[3]) for row in group if row[3]),
                                 sum(n(row[4]) for row in group if row[4]))
                start = end + 1
        self.assertEqual(sum(n(row[1]) for row in grids[10][1:-1]), n(grids[10][-1][1]))
        self.assertEqual(grids[11][8][-1], grids[11][-1][-1])
        for col in list(zip(*grids[12]))[1:]:
            self.assertEqual(n(col[2]) + n(col[3]), n(col[4]))
        for row in grids[13][3:-1]:
            self.assertEqual(min(n(row[1]), n(row[2])), n(row[3]))
        # September's printed net and closing amounts disagree with
        # the calculation. Check the original discrepancies explicitly.
        months = list(zip(*grids[14]))[1:]
        self.assertEqual([n(c[17]) - (n(c[5]) - n(c[15])) for c in months], [0, 0, 2500])
        self.assertEqual([n(c[18]) - (n(c[16]) + n(c[17])) for c in months], [0, 0, -2000])
        for col in list(zip(*grids[15]))[1:]:
            self.assertEqual(sum(n(c) for c in col[3:-1] if c), n(col[-1]))
        self.assertEqual(grids[16][14][-1], grids[16][-1][-1])

    def check_overlap(self, cases):
        prior = [t for t in self.prior if "cells" in t]
        if self.prior_root:
            prior, images = [], []
            roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                     *(f"accuracy-2{i}/datasets" for i in range(7, 17)),
                     "accuracy-28/replication", "accuracy-210/replication", "architecture-30/datasets",
                     "body-grid/datasets", "row-layout/datasets", "selection43/datasets",
                     "anchors44/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(prior)), (5907, 5396))
            self.assertFalse(set(images).intersection(t["png"] for t in cases))
            self.assertFalse({t["source"] for t in prior}.intersection(t["source"] for t in cases))
        seen = {targets(t) for t in prior}
        scaled = {relative_amounts(seq) for seq in seen}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertFalse(seq in seen, t["key"])
            ratio = relative_amounts(seq)
            self.assertIsNotNone(ratio)
            self.assertFalse(ratio in scaled, t["key"])
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            scaled.add(ratio)
            rows.append((t["key"], many, one))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    if args.prior and not args.work:
        parser.error("--prior requires --work")
    TextbookTests.work = args.work
    TextbookTests.sources = args.sources
    TextbookTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
