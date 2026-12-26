"""Verify the collection 30 ruled-paper follow-up without source images or OCR."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_checks import check_grid, check_group, check_overlap, read_manifests, targets
    from photos27.test_photos27 import numbers, original_id
    from photos30.rebuild import datasets
finally:
    sys.path.pop(0)


def grid_hash(cells):
    return sha256(json.dumps(cells, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


class PhotoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = datasets.manifest("photos")["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (30, 475, 4, 21))
        self.assertEqual(Counter(t["directory"] for t in self.cases),
                         {"chinese_all-line": 27, "english_all-line": 3})
        self.assertEqual(Counter(t["headerRows"] for t in self.cases), {0: 22, 1: 8})
        for i, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual(case["key"], f"photo30-{i:03d}")
            self.assertEqual(case["part"], "test")
            self.assertEqual(case["capture"], "paper")
            self.assertEqual(case["collection"], "TabRecSet")
            self.assertTrue(case["file"].endswith(".jpg"))
            body = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
            self.assertGreaterEqual(sum(bool(numbers(row)) for row in body), 3)
            self.assertGreaterEqual(sum(len(numbers(col)) >= 2 for col in zip(*body)), 2)
            self.assertGreaterEqual(len(targets(case)), 6)

    def test_no_reused_source_or_grid(self):
        previous = read_manifests(*(f"photos{n}" for n in range(22, 30)), "textbooks26", "textbooks27")
        prior = [t for data in previous for t in data["tables"]]
        self.assertEqual(len(prior), 1170)
        check_overlap(self, prior, self.cases)
        photos = [t for t in prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 740, field)
        seen = set(map(original_id, photos))
        for t in self.cases:
            self.assertNotIn(original_id(t), seen, t["key"])
            seen.add(original_id(t))

    def test_other_locked_sources(self):
        crops = {t["png"] for t in self.cases}
        grids = {grid_hash(t["cells"]) for t in self.cases}
        for data in read_manifests("textbooks28", "textbooks29", "textbooks30"):
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        for n in range(22, 31):
            for data in read_manifests(f"filings{n}"):
                self.assertTrue(crops.isdisjoint(t["pngSha256"] for t in data["cases"]))
                self.assertTrue(grids.isdisjoint(t["gridSha256"] for t in data["cases"]))
            for data in read_manifests(f"scans{n}"):
                for t in data["tables"].values():
                    self.assertNotIn(t["pngSha256"], crops)
                    self.assertNotIn(grid_hash(t["cells"]), grids)

    def test_totals_and_subtotals(self):
        for case, col in [(10, 1), (21, 1), (21, 2), (29, 2)]:
            start = self.cases[case - 1]["headerRows"]
            amounts = numbers(r[col] for r in self.rows[case][start:])
            self.assertEqual(sum(amounts[:-1]), amounts[-1], (case, col))
        for row in self.rows[9][1:]:
            amounts = numbers(row[1:])
            self.assertEqual(sum(amounts[:-1]), amounts[-1])
        for row in self.rows[5]:
            games, wins, losses, points = numbers(row)
            self.assertEqual((games, points), (wins + losses, 2 * wins + losses))
        sales = numbers(r[0] for r in self.rows[8])
        self.assertEqual(sales[0], sales[2] + sales[3])
        self.assertEqual(sales[0], sales[4] + sales[6])
        self.assertEqual(sales[1], sales[5] + sales[7])

    def test_rates_and_rounding(self):
        for row in self.rows[1]:
            rate, units, published = numbers(row)
            self.assertEqual((rate * units).quantize(Decimal("0.01")), published)
        for row in self.rows[2]:
            self.assertEqual(sum(numbers(row[1:4])), 100)
        for col in (2, 5, 6):
            count, total, rate = numbers(row[col] for row in self.rows[18])
            self.assertEqual((count / total).quantize(Decimal("0.0001")), rate)
        for col in range(2):
            self.assertEqual(sum(numbers(r[col] for r in self.rows[17][1:])), 100)
            self.assertEqual(sum(numbers(r[col] for r in self.rows[23])), 1)


if __name__ == "__main__":
    unittest.main()
