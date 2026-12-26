"""Verify printed references offline. With --cord, compare whole receipt orders too."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_group, check_overlap, read_manifests, targets
    from photo_source import digest
    from photos27.test_photos27 import numbers, original_id
    from photos28.rebuild import datasets
finally:
    sys.path.pop(0)


def orders(path, rows):
    """Compare full item lists even if only a different part of each receipt was cropped."""
    import pyarrow.parquet as parquet

    with parquet.ParquetFile(path) as source:
        batches = source.iter_batches(batch_size=1, columns=["ground_truth"], use_threads=False)
        for index, batch in enumerate(batches):
            if index in rows:
                menu = json.loads(batch.column(0)[0].as_py())["gt_parse"]["menu"]
                if isinstance(menu, dict):
                    menu = [menu]
                names = tuple(sorted(re.sub("[^A-Z0-9]", "", str(item["nm"]).upper()) for item in menu))
                yield rows[index], names


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {int(t["key"][-3:]): t["cells"] for t in cls.cases}
        cls.previous = read_manifests("photos22", "photos23", "photos24", "photos25",
                                      "photos26", "photos27", "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (150, 1854, 48, 66))
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        for index, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual(case["key"], f"photo28-{index:03d}")
            self.assertEqual(case["capture"], "paper")
            self.assertEqual(case["collection"], "TabRecSet" if index <= 100 else "CORD")
        for group, expected in [(self.cases[:100], (1454, 43, 64)), (self.cases[100:], (400, 5, 2))]:
            nums = [n for c in group for n in targets(c)]
            self.assertEqual((len(nums), sum(n < 0 for n, _ in nums), sum(p for _, p in nums)), expected)

    def test_source_mix(self):
        tables = self.cases[:100]
        self.assertEqual(Counter(t["directory"] for t in tables),
                         {"chinese_all-line": 70, "english_all-line": 30})
        receipts = self.cases[100:]
        self.assertEqual(Counter(t["section"] for t in receipts), {"items": 30, "totals": 20})
        archives = self.data["archives"]
        self.assertEqual(Counter(t["archive"] for t in receipts), {name: 25 for name in archives})
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 50)
        self.assertTrue(set(archives).isdisjoint(t.get("archive") for t in self.prior))
        for t in receipts:
            self.assertTrue(t["source"].endswith("/" + t["archive"]))

    def test_receipt_amounts(self):
        # Also compare the rightmost amounts alone in case item counts were transcribed differently.
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        amounts = {tuple(value for row in t["cells"] if (value := amount(row[-1]))) for t in receipts}
        self.assertEqual(len(amounts), 120)
        if self.cord is not None:
            self.check_full_orders()

    def check_full_orders(self):
        seen = {}
        for data in self.previous + [self.data]:
            for name, expected in data.get("archives", {}).items():
                path = self.cord / name
                self.assertEqual(digest(path), expected)
                rows = {t["row"]: t["key"] for t in data["tables"] if t.get("archive") == name}
                for key, names in orders(path, rows):
                    self.assertTrue(names and all(names), key)
                    self.assertNotIn(names, seen, (key, seen.get(names)))
                    seen[names] = key
        self.assertEqual(len(seen), 120)

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 970)
        check_overlap(self, self.prior, self.cases)
        books = read_manifests("textbooks28")[0]["tables"]
        self.assertTrue({c["png"] for c in books}.isdisjoint(t["png"] for t in self.cases))
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 660, field)
        seen = set(map(original_id, photos))
        for t in self.cases:
            self.assertNotIn(original_id(t), seen, t["key"])
            seen.add(original_id(t))

    def test_distinct_from_public_scans_and_filings(self):
        groups = [f"{kind}{version}" for version in range(22, 29) for kind in ("scans", "filings")]
        cases = []
        for data in read_manifests(*groups):
            cases.extend(data.get("cases", []))
            cases.extend(data.get("tables", {}).values())
        self.assertTrue({c["pngSha256"] for c in cases}.isdisjoint(t["png"] for t in self.cases))
        grids = {c.get("gridSha256") for c in cases}
        for t in self.cases:
            raw = json.dumps(t["cells"], ensure_ascii=False, separators=(",", ":")).encode()
            self.assertNotIn(sha256(raw).hexdigest(), grids)

    def test_printed_totals_and_products(self):
        for case, columns in [(33, [2]), (36, [2, 4]), (38, [0, 1]), (43, [2, 3]),
                              (57, [1]), (66, [2]), (83, [1, 2, 3]), (98, [1, 2])]:
            start = self.cases[case - 1]["headerRows"]
            for col in columns:
                values = numbers(r[col] for r in self.rows[case][start:])
                self.assertEqual(sum(values[:-1]), values[-1], (case, col))
        for row in self.rows[33][:-1] + self.rows[53][2:]:
            quantity, rate, total = numbers(row[-3:])
            self.assertEqual(quantity * rate, total)
        for column in list(zip(*self.rows[81][1:]))[1:]:
            income, expenses, balance = numbers(column)
            self.assertEqual(income - expenses, balance)

    def test_rounding_and_accounting_signs(self):
        self.assertEqual(numbers(self.rows[50][-1]), [1500000, -5000])
        self.assertEqual(sum(numbers(r[1] for r in self.rows[36])), Decimal("0.9999"))
        unit, quantity, line = numbers(self.rows[104][1][1:])
        self.assertEqual((unit * quantity, line), (40910, 40909))
        net, tax, total, cash, change = numbers(r[-1] for r in self.rows[117])
        self.assertEqual((net + tax, total, cash - change), (11501, 11500, 11500))
        net, service, tax, adjustment, total, cash, change = numbers(r[-1] for r in self.rows[140])
        self.assertEqual((adjustment, net + service + tax + adjustment, cash - change), (-25, total, total))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
