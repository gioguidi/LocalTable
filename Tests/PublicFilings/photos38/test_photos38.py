"""Validate the public references and their locks independently of OCR."""
from collections import Counter
from decimal import Decimal
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_group, check_overlap, read_manifests, targets
    from photo_source import digest
    from photos27.test_photos27 import numbers, original_id
    from photos28.test_photos28 import orders
    from photos30.test_photos30 import grid_hash
    from photos38.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 38)), "textbooks26", "textbooks27")
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_locked_grids(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (20, 222, 11, 9))
        for i, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual((case["key"], case["part"], case["capture"]), (f"photo38-{i:03d}", "test", "paper"))
            self.assertEqual(case["collection"], "TabRecSet" if i <= 16 else "CORD")
            body = case["cells"][case["headerRows"]:]
            numeric = [any(amount(c) is not None for c in r[case["labelColumns"]:]) for r in body]
            self.assertGreaterEqual(sum(numeric), 2)

    def test_sampling_groups(self):
        self.assertEqual(Counter(t["directory"] for t in self.cases[:16]),
                         {"chinese_all-line": 12, "english_all-line": 4})
        self.assertEqual(Counter(t["section"] for t in self.cases[16:]), {"items": 2, "totals": 2})
        for i, case in enumerate(self.cases[:12]):
            self.assertEqual(len(case["cells"][0]) == 2, i < 5)
            self.assertEqual(any(n < 0 or pct for n, pct in targets(case)), i >= 9)
        for start, end, size in ((0, 5, 20), (5, 9, 52), (9, 12, 52), (12, 16, 80), (16, 20, 18)):
            group = self.cases[start:end]
            self.assertEqual(sum(len(targets(t)) for t in group), size)
            ranks = [sha256(("localtable-38:" + Path(t["file"]).stem).encode()).digest()
                     if start < 16 else t["row"] for t in group]
            self.assertEqual(ranks, sorted(ranks))

    def test_independent_inputs(self):
        self.assertEqual(len(self.prior), 1388)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 948, field)
        seen = set(map(original_id, photos))
        for case in self.cases:
            self.assertNotIn(original_id(case), seen)
            seen.add(original_id(case))

    def test_other_locked_sources(self):
        crops = {t["png"] for t in self.cases}
        grids = {grid_hash(t["cells"]) for t in self.cases}
        for data in read_manifests(*(f"textbooks{n}" for n in range(28, 38))):
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        for data in read_manifests(*(f"filings{n}" for n in range(22, 38))):
            self.assertTrue(crops.isdisjoint(t["pngSha256"] for t in data["cases"]))
            self.assertTrue(grids.isdisjoint(t["gridSha256"] for t in data["cases"]))
        for group, start in (("scans", 22), ("banks", 34), ("history", 34)):
            for data in read_manifests(*(f"{group}{n}" for n in range(start, 38))):
                for case in data["tables"].values():
                    self.assertNotIn(case["pngSha256"], crops)
                    self.assertNotIn(grid_hash(case["cells"]), grids)

    def test_receipts(self):
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 186)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 186)
        if self.cord is None:
            return
        menus = {}
        archives = {k: v for d in self.previous + [self.data] for k, v in d.get("archives", {}).items()}
        for name, expected in archives.items():
            path = self.cord / name
            self.assertEqual(digest(path), expected)
            rows = {t["row"]: t["key"] for t in receipts if t["archive"] == name}
            menus.update(orders(path, rows))
        self.check_menus(menus)

    def check_menus(self, menus):
        self.assertEqual(len(set(menus.values())), 186)
        for case in self.cases[16:]:
            names = menus[case["key"]]
            self.assertTrue(names and all(names))
            for key, other in menus.items():
                if key != case["key"]:
                    self.assertLess(SequenceMatcher(None, names, other).ratio(), .50)
                    self.assertLess(SequenceMatcher(None, "".join(names), "".join(other)).ratio(), .84)

    def test_printed_relationships(self):
        for hours, distance in zip(*self.rows[7], strict=True):
            self.assertEqual(60 * int(hours), int(distance))
        self.assertEqual(sum(numbers(self.rows[8][1])), 15)
        self.assertEqual(numbers(self.rows[9][0]), list(range(1, 13)))
        self.assertEqual(self.rows[11][2][2], "0.6")
        self.assertEqual(self.rows[11][0][-1], "25%")
        for x, y in zip(*self.rows[12], strict=True):
            self.assertEqual(int(x)**2 - int(x) - 2, int(y))
        for col in (1, 2):
            *balances, total = numbers(row[col] for row in self.rows[14])
            self.assertEqual(sum(balances), total)
            self.assertEqual(total, 807800)
        self.assertEqual(self.rows[15][2], ["Weight max. kg", "Price(€)"])
        self.assertEqual(self.rows[15][-1], ["400+", "300.50"])
        pages = numbers(row[2] for row in self.rows[16][1:])
        self.assertEqual(pages, sorted(set(pages)))

    def test_receipt_totals(self):
        for _, count, price, line in self.rows[17]:
            self.assertEqual(int(count[:-1]) * numbers([price])[0], numbers([line])[0])
        self.assertEqual(sum(numbers(r[-1] for r in self.rows[17])), 385000)
        _, subtotal, tax, total = numbers(v for r in self.rows[18] for v in r[1:])
        self.assertEqual(subtotal + tax, total)
        tax, total, cash, change = numbers(r[-1] for r in self.rows[19])
        self.assertEqual(round((total - tax) * Decimal(".10")), tax)
        self.assertEqual(cash - total, change)
        self.assertEqual(numbers(r[-1] for r in self.rows[20]), [41000, 0])


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
