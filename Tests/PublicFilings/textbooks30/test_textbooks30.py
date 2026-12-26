"""Verify the frozen replication set, optionally with its local reconstructed references."""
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
    from photo_checks import check_grid, check_overlap, read_manifests, targets
    from photo_source import digest
    from textbooks28.test_textbooks28 import single_amount_rows
    from textbooks29.rebuild import join_lines
    from textbooks30.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests("photos22", "photos23", "photos24", "photos25",
                                      "photos26", "textbooks26", "photos27", "textbooks27",
                                      "photos28", "photos29", "textbooks28", "textbooks29")
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_replication_sample(self):
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         dict(ops=10, sale=4, funda=3, pro=1, empower=9, fdic=2, rural=1))
        self.assertEqual(len({(t["book"], t["page"]) for t in self.cases}), 30)
        self.assertEqual(sum(bool(t["continuations"]) for t in self.cases), 9)
        self.assertEqual(sum(t["headerRows"] > 1 for t in self.cases), 1)
        self.assertEqual(sum(bool(t["sections"]) for t in self.cases), 3)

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
        self.assertEqual((filled, blank), (811, 86))

    def test_disjoint_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1360)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 40, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1390, field)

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

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (498, 74, 25))
        for mark, expected in [(",", (309, 27)), ("$", (174, 17))]:
            counts = [sum(mark in c for r in t["cells"][t["headerRows"]:]
                          for c in r[t["labelColumns"]:] if amount(c) is not None) for t in cases]
            self.assertEqual((sum(counts), sum(map(bool, counts))), expected)
        prior = [t for t in self.prior if "cells" in t]
        self.assertEqual(len(prior), 1170)
        if self.prior_root is not None:
            for n in (28, 29):
                data, = read_manifests(f"textbooks{n}")
                path = self.prior_root / f"accuracy-{n-1}" / "datasets/textbook-test/references.json"
                self.assertEqual(digest(path), data["referencesSha256"])
                grids = json.loads(path.read_bytes())
                prior.extend(dict(t, **grids[t["key"]]) for t in data["tables"])
            self.assertEqual(len(prior), 1360)
        check_overlap(self, prior, cases)
        seen = {t["key"]: single_amount_rows(t) for t in prior}
        for t in cases:
            check_grid(self, t)
            rows = single_amount_rows(t)
            for key, old in seen.items():
                self.assertLess(len(rows & old), 2, (key, t["key"]))
            seen[t["key"]] = rows

    def check_printed_values(self, refs):
        # Keep the second machine's printed discrepancy. Never repair the source.
        for column, difference in zip(list(zip(*refs["textbook30-002"]["cells"]))[1:],
                                      (0, 23000), strict=True):
            initial, usage, total = (amount(c)[0] for c in column[1:])
            self.assertEqual(total - initial - usage, difference)
        # Reconcile the six cash balances with their signed operating flows.
        for column in list(zip(*refs["textbook30-029"]["cells"]))[1:]:
            start, inflow, outflow, end = (amount(c)[0] for c in column[1:])
            self.assertLess(outflow, 0)
            self.assertEqual(start + inflow + outflow, end)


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
