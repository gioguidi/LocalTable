"""Verify the collection 33 references offline, optionally comparing complete receipt orders."""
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
    from photos33.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 33)), "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (16, 120, 4, 11))
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual(t["key"], f"photo33-{i:03d}")
            self.assertEqual(t["part"], "test")
            self.assertEqual(t["capture"], "paper")
            self.assertEqual(t["collection"], "TabRecSet" if i <= 12 else "CORD")
            self.assertTrue(t["file"].endswith(".jpg" if i <= 12 else ".png"))
            self.assertGreaterEqual(len(t["cells"]) - t["headerRows"], 2)

    def test_sampling_groups(self):
        print_tables = self.cases[:12]
        self.assertEqual(Counter(t["directory"] for t in print_tables),
                         {"chinese_all-line": 9, "english_all-line": 3})
        for i, case in enumerate(print_tables[:9]):
            self.assertEqual(len(case["cells"][0]) == 2, i < 4)
            self.assertEqual(any(n < 0 or pct for n, pct in targets(case)), i >= 7)
        self.assertEqual(Counter(t["section"] for t in self.cases[12:]), {"items": 2, "totals": 2})
        groups = ((0, 4, 26), (4, 7, 30), (7, 9, 20), (9, 12, 21), (12, 16, 23))
        for first, last, expected in groups:
            group = self.cases[first:last]
            self.assertEqual(sum(len(targets(t)) for t in group), expected)
            if first < 12:
                ranks = [sha256(("localtable-33:" + Path(t["file"]).stem).encode()).digest() for t in group]
            else:
                ranks = [t["row"] for t in group]
            self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 13)

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 1272)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 828, field)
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
        textbooks = read_manifests(*(f"textbooks{n}" for n in range(28, 33)))
        filings = read_manifests(*(f"filings{n}" for n in range(22, 33)))
        scans = read_manifests(*(f"scans{n}" for n in range(22, 33)))
        self.assertEqual(sum(len(d["tables"]) for d in textbooks), 292)
        self.assertEqual(sum(len(d["cases"]) for d in filings), 1037)
        self.assertEqual(sum(len(d["tables"]) for d in scans), 1092)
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
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 162)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 162)
        archive, = self.data["archives"]
        for t in self.cases[12:]:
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
        self.assertEqual(len(seen), 162)

    def test_printed_examples(self):
        for column in zip(*self.rows[1]):
            *groups, total = numbers(column)
            self.assertEqual(sum(groups), total)
        for column in zip(*self.rows[6]):
            speed, distance = numbers(column)
            self.assertEqual(100 * distance, speed ** 2 + 10 * speed)
        self.assertEqual(self.rows[7][-1], ["9", "", "", ""])
        for column in zip(*self.rows[8]):
            x, y = numbers(column)
            self.assertEqual(y, (x - 3) ** 2 - 1)
        *weights, total = numbers(row[-1] for row in self.rows[12][1:])
        self.assertEqual(sum(weights), total)
        self.assertEqual(total, 1)

    def test_receipt_totals(self):
        subtotal, total, cash, change = numbers(r[-1] for r in self.rows[13])
        self.assertEqual(subtotal, total)
        self.assertEqual(total, cash - change)
        total, discount, cash, change = numbers(r[-1] for r in self.rows[14])
        self.assertEqual(total - discount, cash - change)
        for row in self.rows[15]:
            qty, unit, total = numbers(row[1:])
            self.assertEqual(qty * unit, total)
        # Compare item lists to the printed subtotals outside the crops.
        for i, total in ((15, 63636), (16, 156364)):
            self.assertEqual(sum(numbers(r[-1] for r in self.rows[i])), total)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
