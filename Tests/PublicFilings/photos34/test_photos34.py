"""Verify the collection 34 references offline, optionally comparing complete receipt orders."""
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
    from photos34.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 34)), "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (40, 415, 9, 6))
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual(t["key"], f"photo34-{i:03d}")
            self.assertEqual(t["part"], "test")
            self.assertEqual(t["capture"], "paper")
            self.assertEqual(t["collection"], "TabRecSet" if i <= 32 else "CORD")
            self.assertTrue(t["file"].endswith(".jpg" if i <= 32 else ".png"))
            body = t["cells"][t["headerRows"]:]
            self.assertGreaterEqual(sum(any(amount(cell) is not None for cell in row[t["labelColumns"]:])
                                        for row in body), 2)

    def test_sampling_groups(self):
        print_tables = self.cases[:32]
        self.assertEqual(Counter(t["directory"] for t in print_tables),
                         {"chinese_all-line": 24, "english_all-line": 8})
        for i, case in enumerate(print_tables[:24]):
            self.assertEqual(len(case["cells"][0]) == 2, i < 10)
            self.assertEqual(any(n < 0 or pct for n, pct in targets(case)), i >= 18)
        self.assertEqual(Counter(t["section"] for t in self.cases[32:]), {"items": 3, "totals": 5})
        groups = ((0, 10, 44), (10, 18, 69), (18, 24, 63), (24, 32, 188), (32, 40, 51))
        for first, last, expected in groups:
            group = self.cases[first:last]
            self.assertEqual(sum(len(targets(t)) for t in group), expected)
            if first < 32:
                ranks = [sha256(("localtable-34:" + Path(t["file"]).stem).encode()).digest() for t in group]
            else:
                ranks = [t["row"] for t in group]
            self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 33)
        self.assertEqual(sum(len(t["cells"]) == 2 for t in print_tables), 20)

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 1288)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 868, field)
        seen = set(map(original_id, photos))
        # Catch reprinted exercises with only a few values changed.
        previous = [targets(t) for t in self.prior]
        for t in self.cases:
            self.assertNotIn(original_id(t), seen, t["key"])
            seen.add(original_id(t))
            seq = targets(t)
            if len(seq) >= 10:
                for other in previous:
                    if len(other) == len(seq):
                        self.assertLess(sum(a == b for a, b in zip(seq, other)), .80 * len(seq), t["key"])
            previous.append(seq)

    def test_other_locked_sources(self):
        crops = {t["png"] for t in self.cases}
        grids = {grid_hash(t["cells"]) for t in self.cases}
        textbooks = read_manifests(*(f"textbooks{n}" for n in range(28, 34)))
        filings = read_manifests(*(f"filings{n}" for n in range(22, 34)))
        scans = read_manifests(*(f"scans{n}" for n in range(22, 34)))
        self.assertEqual(sum(len(d["tables"]) for d in textbooks), 308)
        self.assertEqual(sum(len(d["cases"]) for d in filings), 1053)
        self.assertEqual(sum(len(d["tables"]) for d in scans), 1124)
        for data in textbooks:
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        for data in filings:
            self.assertTrue(crops.isdisjoint(t["pngSha256"] for t in data["cases"]))
            self.assertTrue(grids.isdisjoint(t["gridSha256"] for t in data["cases"]))
        for data in scans:
            for t in data["tables"].values():
                self.assertNotIn(t["pngSha256"], crops)
                self.assertNotIn(grid_hash(t["cells"]), grids)

    def test_distinct_receipts(self):
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 170)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 170)
        archive, = self.data["archives"]
        for t in self.cases[32:]:
            self.assertEqual(t["archive"], archive)
            self.assertTrue(t["source"].endswith("/" + archive))
        if self.cord is None:
            return

        # Verify each shard once, even if several earlier collections use it.
        archives = {name: expected for data in self.previous + [self.data]
                    for name, expected in data.get("archives", {}).items()}
        menus = {}
        for name, expected in archives.items():
            path = self.cord / name
            self.assertEqual(digest(path), expected)
            rows = {t["row"]: t["key"] for t in receipts if t["archive"] == name}
            menus.update(orders(path, rows))
        self.check_menus([t["key"] for t in receipts], menus)

    def check_menus(self, keys, menus):
        seen = set()
        for key in keys:
            names = menus[key]
            self.assertTrue(names and all(names), key)
            self.assertNotIn(names, seen, key)
            if key.startswith("photo34-"):
                for prior in seen:
                    self.assertLess(SequenceMatcher(None, names, prior).ratio(), .50, key)
                    self.assertLess(SequenceMatcher(None, "".join(names), "".join(prior)).ratio(), .84, key)
            seen.add(names)
        self.assertEqual(len(seen), 170)

    def test_printed_examples(self):
        for x, y in self.rows[4]:
            self.assertEqual(Decimal(x), 25 * Decimal(y))
        for column in zip(*self.rows[15]):
            self.assertEqual(sum(numbers(column)), 40)
        for column in zip(*self.rows[18]):
            x, y = numbers(column)
            self.assertEqual(y, 600 - 6 * x)
        # Keep missing answers blank and the printed efficiency rounded.
        self.assertEqual(self.rows[20][1][-2], "")
        self.assertEqual(self.rows[20][2][-1], "")
        for row in self.rows[20][:2]:
            force, length, work = numbers(row[2:5])
            self.assertEqual(round(100 * work / (force * length)), int(row[-1].rstrip("%")))
        self.assertEqual(self.rows[22][0][1:4], ["-6"] * 3)
        self.assertEqual(self.rows[22][1][-1], "-1.5")
        for column in zip(*self.rows[23]):
            x, y = numbers(column)
            self.assertEqual(y, 50 - (x + 1) ** 2)
        for side in (1, 2):
            *entries, total = numbers(row[side] for row in self.rows[25][1:])
            self.assertEqual(sum(entries), total)
            self.assertEqual(total, 56865)
        # The service quote prints its subtotal outside the crop.
        self.assertEqual(sum(numbers(r[1] for r in self.rows[29][1:])), Decimal("20943.77"))

    def test_receipt_totals(self):
        values = {i: numbers(r[-1] for r in self.rows[i]) for i in range(33, 41)}
        subtotal, total, cash, change = values[33]
        self.assertEqual(subtotal, total)
        self.assertEqual(total, cash - change)
        # Tax precedes subtotal in 035. Retain the three one-rupiah differences.
        for i in (34, 35, 36, 37):
            first, second, total, paid, *change = values[i]
            self.assertEqual(total - first - second, 0 if i == 37 else 1)
            if i != 35:
                self.assertEqual(total, paid - change[0])
        # These subtotals are visible on the originals. 039 is a partial item list.
        self.assertEqual(sum(values[38]), 82727)
        self.assertEqual(sum(values[40]), 74000)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
