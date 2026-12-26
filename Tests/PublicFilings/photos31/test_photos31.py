"""Verify the collection 31 references offline, optionally comparing complete receipt orders."""
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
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
    from photos30.test_photos30 import grid_hash
    from photos31.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 31)), "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (40, 416, 1, 0))
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual(t["key"], f"photo31-{i:03d}")
            self.assertEqual(t["part"], "test")
            self.assertEqual(t["capture"], "paper")
            self.assertEqual(t["collection"], "TabRecSet" if i <= 30 else "CORD")
            self.assertTrue(t["file"].endswith(".jpg" if i <= 30 else ".png"))
            self.assertGreaterEqual(len(t["cells"]) - t["headerRows"], 2)

    def test_sampling_groups(self):
        print_tables = self.cases[:30]
        self.assertEqual(Counter(t["directory"] for t in print_tables),
                         {"chinese_all-line": 22, "english_all-line": 8})
        for i, case in enumerate(print_tables[:22]):
            self.assertEqual(len(case["cells"][0]) == 2, i < 10)
        self.assertEqual(Counter(t["section"] for t in self.cases[30:]), {"items": 5, "totals": 5})
        for first, last, expected in ((0, 10, 58), (10, 22, 115), (22, 30, 186), (30, 40, 57)):
            group = self.cases[first:last]
            self.assertEqual(sum(len(targets(t)) for t in group), expected)
            if first < 30:
                ranks = [sha256(("localtable-31:" + Path(t["file"]).stem).encode()).digest() for t in group]
            else:
                ranks = [t["row"] for t in group]
            self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 32)

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 1200)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 780, field)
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
                        self.assertLess(sum(a == b for a, b in zip(seq, other)), .90 * len(seq), t["key"])
            previous.append(seq)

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

    def test_distinct_receipts(self):
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 150)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 150)
        archive, = self.data["archives"]
        for t in self.cases[30:]:
            self.assertEqual(t["archive"], archive)
            self.assertTrue(t["source"].endswith("/" + archive))
        if self.cord is None:
            return

        seen = set()
        for data in self.previous + [self.data]:
            for name, expected in data.get("archives", {}).items():
                path = self.cord / name
                self.assertEqual(digest(path), expected)
                rows = {t["row"]: t["key"] for t in data["tables"] if t.get("archive") == name}
                for key, names in orders(path, rows):
                    self.assertTrue(names and all(names), key)
                    self.assertNotIn(names, seen, key)
                    if data is self.data:
                        for prior in seen:
                            self.assertLess(SequenceMatcher(None, names, prior).ratio(), .50, key)
                            self.assertLess(SequenceMatcher(None, "".join(names), "".join(prior)).ratio(), .84, key)
                    seen.add(names)
        self.assertEqual(len(seen), 150)

    def test_printed_examples(self):
        for col in zip(*self.rows[7]):
            *groups, total = numbers(col)
            self.assertEqual(sum(groups), total)
        for mass, length in zip(*self.rows[11]):
            self.assertEqual(int(length), 10 + 2 * int(mass))
        for row in self.rows[17]:
            edge, area, volume = numbers(row)
            self.assertEqual((6 * edge ** 2, edge ** 3), (area, volume))
        # The printed exercise gives gains of 200 and 1,300 for the first two intervals.
        a, b = map(numbers, self.rows[19])
        portfolio = [1000 * x + 1500 * y for x, y in zip(a, b)]
        self.assertEqual([portfolio[i + 1] - portfolio[i] for i in range(2)], [200, 1300])

    def test_receipt_totals(self):
        for i in (32, 33, 34, 35):
            *charges, total, cash, change = numbers(r[-1] for r in self.rows[i])
            self.assertEqual(sum(charges), total)
            self.assertEqual(cash - change, total)
        subtotal, fee, tax, discount, total = numbers(r[-1] for r in self.rows[36])
        self.assertEqual(subtotal + fee + tax - discount, total)
        for row in self.rows[39]:
            qty, unit, total = numbers(row[1:])
            self.assertEqual(qty * unit, total)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
