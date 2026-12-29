"""Validate the public references and their locks independently of OCR."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_group, check_overlap, numeric_rows, read_manifests, targets
    from photos27.test_photos27 import numbers, original_id
    from photos30.test_photos30 import grid_hash
    from photos43.rebuild import datasets
finally:
    sys.path.pop(0)


def relative_values(case):
    """Identify a reprint in different units, ignoring percent marks and empty cells."""
    values = [Fraction(n) for n, _ in targets(case)]
    first = next((v for v in values if v), 1)
    return tuple(v / first for v in values)


class PhotoTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 40)), "textbooks26", "textbooks27")
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_locked_grids(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (20, 239, 12, 6))
        for i, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual((case["key"], case["part"], case["capture"]), (f"photo43-{i:03d}", "test", "paper"))
            self.assertEqual(case["collection"], "TabRecSet")
            body = case["cells"][case["headerRows"]:]
            numeric = [any(amount(c) is not None for c in r[case["labelColumns"]:]) for r in body]
            self.assertGreaterEqual(sum(numeric), 2)

    def test_sampling_groups(self):
        self.assertEqual(Counter(t["directory"] for t in self.cases),
                         {"chinese_all-line": 17, "english_all-line": 3})
        for i, t in enumerate(self.cases, 1):
            self.assertEqual(any(n < 0 or pct for n, pct in targets(t)), 11 <= i <= 17)
        for start, end, size in ((0, 10, 98), (10, 17, 62), (17, 20, 79)):
            group = self.cases[start:end]
            self.assertEqual(sum(len(targets(t)) for t in group), size)
            ranks = [sha256(("localtable-43:" + Path(t["file"]).stem).encode()).digest() for t in group]
            self.assertEqual(ranks, sorted(ranks))

    def test_independent_inputs(self):
        self.assertEqual(len(self.prior), 1428)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 988, field)
        seen = set(map(original_id, photos))
        for case in self.cases:
            self.assertNotIn(original_id(case), seen)
            seen.add(original_id(case))

    def test_other_locked_sources(self):
        crops = {t["png"] for t in self.cases}
        grids = {grid_hash(t["cells"]) for t in self.cases}
        for data in read_manifests(*(f"textbooks{n}" for n in range(28, 43))):
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        for data in read_manifests(*(f"filings{n}" for n in range(22, 43))):
            self.assertTrue(crops.isdisjoint(t["pngSha256"] for t in data["cases"]))
            self.assertTrue(grids.isdisjoint(t["gridSha256"] for t in data["cases"]))
        for group, start in (("scans", 22), ("banks", 34), ("history", 34)):
            for data in read_manifests(*(f"{group}{n}" for n in range(start, 43))):
                for case in data["tables"].values():
                    self.assertNotIn(case["pngSha256"], crops)
                    self.assertNotIn(grid_hash(case["cells"]), grids)

    def test_reprints(self):
        prior = self.prior
        if self.prior_root:
            prior, images = [], []
            roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                     *(f"accuracy-2{i}/datasets" for i in range(7, 17)),
                     "accuracy-28/replication", "accuracy-210/replication", "architecture-30/datasets",
                     "body-grid/datasets", "row-layout/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(set(images)), len(prior)), (5447, 5447, 4936))
            self.assertTrue(set(images).isdisjoint(t["png"] for t in self.cases))
        seen = set(map(relative_values, prior))
        for case in self.cases:
            ratio = relative_values(case)
            self.assertNotIn(ratio, seen, case["key"])
            seen.add(ratio)
        if self.prior_root:
            rows = [(t["key"], numeric_rows(t)) for t in prior]
            for t in self.cases:
                current = numeric_rows(t)
                for key, old in rows:
                    self.assertLess(len(current & old), max(2, .65 * min(len(current), len(old))), (key, t["key"]))

    def test_printed_relationships(self):
        rows = self.rows
        for column in zip(*rows[1], strict=True):
            self.assertEqual(sum(numbers(column[:-1])), int(column[-1]))
        for row in rows[2][1:]:
            self.assertEqual(sum(numbers(row)), 10)
        self.assertEqual([r.count("") for r in rows[6]], [3, 3, 3, 5])
        self.assertEqual(rows[6][-1], ["6", "", "", "", "", ""])  # Merge spans the first three columns.
        for price, revenue in rows[7]:
            self.assertEqual(int(revenue) % int(price), 0)
        for _, score, right, wrong in rows[8]:
            self.assertEqual(int(right) + int(wrong), 50)
            self.assertEqual(5 * int(right) - int(wrong), int(score))
        for i in (11, 13, 17):
            self.assertEqual(sum(numbers(rows[i][1])), 20)
        self.assertEqual(rows[11][0][-3:], ["+5", "+10", "+15"])
        for x, y in zip(*(r[2:-1] for r in rows[15]), strict=True):
            self.assertEqual(-3 * int(x) + 2, int(y))

    def test_price_and_cost_schedules(self):
        for row in self.rows[18][1:]:
            price, units, box, margin, _ = numbers(row[2:])
            self.assertEqual(price * units, box)
            self.assertEqual(margin * 5, box)
        # Keep the distinct printed prices even when the box price and margin match.
        self.assertEqual([row[-1] for row in self.rows[18][1:4]], ["144.00", "122.40", "122.40"])
        output = [0, 300, 800, 1200, 1500, 1700, 1800, 1850, 1875]  # Adjacent original column
        for quantity, row in zip(output, self.rows[19][1:], strict=True):
            fixed, variable, total = numbers(row[:3])
            self.assertEqual(fixed + variable, total)
            if quantity:
                self.assertEqual(round(total / quantity, 2), Decimal(row[3]))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--prior-root":
        PhotoTests.prior_root = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
