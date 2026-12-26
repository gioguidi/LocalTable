"""Check the frozen camera references offline, optionally comparing complete CORD orders."""
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_checks import check_grid, check_group, check_overlap, read_manifests, targets
    from photo_source import digest
    from photos27.test_photos27 import numbers, original_id
    from photos28.test_photos28 import orders
    from photos29.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 29)), "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (50, 585, 17, 32))
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        for i, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual(case["key"], f"photo29-{i:03d}")
            self.assertEqual(case["capture"], "paper")
            self.assertEqual(case["collection"], "TabRecSet" if i <= 30 else "CORD")
            self.assertTrue(case["file"].endswith(".jpg" if i <= 30 else ".png"))
        for group, expected in [(self.cases[:30], (444, 14, 32)), (self.cases[30:], (141, 3, 0))]:
            nums = [n for c in group for n in targets(c)]
            self.assertEqual((len(nums), sum(n < 0 for n, _ in nums), sum(p for _, p in nums)), expected)

    def test_source_mix(self):
        self.assertEqual(Counter(t["directory"] for t in self.cases[:30]),
                         {"chinese_all-line": 19, "english_all-line": 11})
        receipts = self.cases[30:]
        self.assertEqual(Counter(t["section"] for t in receipts), {"items": 10, "totals": 10})
        self.assertEqual(len({t["row"] for t in receipts}), 20)
        archive, = self.data["archives"]
        self.assertNotIn(archive, {t.get("archive") for t in self.prior})
        for case in receipts:
            self.assertEqual(case["archive"], archive)
            self.assertTrue(case["source"].endswith("/" + archive))

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 1120)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 710, field)
        seen = set(map(original_id, photos))
        for t in self.cases:
            self.assertNotIn(original_id(t), seen, t["key"])
            seen.add(original_id(t))

    def test_other_locked_sources(self):
        # The newer textbook manifests contain locators only, without the textbook text.
        crops = {t["png"] for t in self.cases}
        for data in read_manifests("textbooks28", "textbooks29"):
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        groups = [f"{kind}{n}" for n in range(22, 29) for kind in ("scans", "filings")]
        grids = set()
        for data in read_manifests(*groups, "filings29"):
            records = data["cases"] if "cases" in data else data["tables"].values()
            self.assertTrue(crops.isdisjoint(c["pngSha256"] for c in records))
            grids.update(c.get("gridSha256") for c in records)
        for t in self.cases:
            raw = json.dumps(t["cells"], ensure_ascii=False, separators=(",", ":")).encode()
            self.assertNotIn(sha256(raw).hexdigest(), grids)

    def test_distinct_receipts(self):
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 140)
        if self.cord is not None:
            seen = set()
            for data in self.previous + [self.data]:
                for name, expected in data.get("archives", {}).items():
                    path = self.cord / name
                    self.assertEqual(digest(path), expected)
                    rows = {t["row"]: t["key"] for t in data["tables"] if t.get("archive") == name}
                    self.check_orders(seen, orders(path, rows), data is self.data)
            self.assertEqual(len(seen), 140)

    def check_orders(self, seen, menus, new):
        for key, names in menus:
            self.assertTrue(names and all(names), key)
            self.assertNotIn(names, seen, key)
            if new:
                for prior in seen:
                    self.assertLess(SequenceMatcher(None, names, prior).ratio(), .8, key)
                    self.assertLess(SequenceMatcher(None, "".join(names), "".join(prior)).ratio(), .84, key)
            seen.add(names)

    def test_printed_totals_and_products(self):
        for case, columns in [(5, [1, 2]), (10, [2]), (13, [2, 3, 6]), (15, [2]),
                              (20, range(5)), (21, [2]), (23, [0, 1]), (28, [0, 1])]:
            start = self.cases[case - 1]["headerRows"]
            end = 16 if case == 21 else None  # Only the recurrent expenditure section has a total.
            for col in columns:
                values = numbers(r[col] for r in self.rows[case][start:end])
                self.assertEqual(sum(values[:-1]), values[-1], (case, col))
        for row in self.rows[7] + self.rows[15][:-1]:
            quantity, rate, total = numbers(row)
            self.assertEqual(quantity * rate, total)
        for row in self.rows[17]:
            self.assertEqual(sum(numbers(row[1:])), 1)
        for row in self.rows[11]:
            for month, year in (row[:2], row[2:]):
                if month != "--":
                    self.assertEqual(int(month) * 12, int(year))

    def test_keep_source_discrepancies_and_signs(self):
        for i, column in enumerate(list(zip(*self.rows[3][1:]))[1:]):
            shares, directors, physical, published = numbers(column)
            self.assertEqual(published - (shares - directors - physical), 1000 if i == 0 else 0)
        totals = numbers(r[-1] for r in self.rows[26][1:])
        self.assertEqual((sum(totals[:-1]), totals[-1]), (44295, 44395))
        net, tax, gross, adjustment, total, paid = numbers(r[-1] for r in self.rows[31])
        self.assertEqual((net + tax, adjustment, gross + adjustment, paid), (gross, -2, total, total))
        net, tax, total, paid, change, _, _ = numbers(r[-1] for r in self.rows[46])
        self.assertEqual((net + tax, total, paid + change), (83496, 83497, 83497))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
