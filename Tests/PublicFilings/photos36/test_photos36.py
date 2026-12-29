"""Check the frozen photos without reading any LocalTable predictions."""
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
    from photos36.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 36)), "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (20, 184, 7, 1))
        for i, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual(case["key"], f"photo36-{i:03d}")
            self.assertEqual(case["part"], "test")
            self.assertEqual(case["capture"], "paper")
            self.assertEqual(case["collection"], "TabRecSet" if i <= 16 else "CORD")
            body = case["cells"][case["headerRows"]:]
            self.assertGreaterEqual(sum(any(amount(cell) is not None for cell in row[case["labelColumns"]:])
                                        for row in body), 2)

    def test_sampling_groups(self):
        paper = self.cases[:16]
        self.assertEqual(Counter(t["directory"] for t in paper),
                         {"chinese_all-line": 12, "english_all-line": 4})
        for i, case in enumerate(paper[:12]):
            self.assertEqual(len(case["cells"][0]) == 2, i < 5)
            self.assertEqual(any(n < 0 or pct for n, pct in targets(case)), i >= 9)
        self.assertEqual(Counter(t["section"] for t in self.cases[16:]), {"items": 2, "totals": 2})
        for first, last, expected in ((0, 5, 20), (5, 9, 43), (9, 12, 35), (12, 16, 70), (16, 20, 16)):
            group = self.cases[first:last]
            self.assertEqual(sum(len(targets(t)) for t in group), expected)
            if first < 16:
                ranks = [sha256(("localtable-36:" + Path(t["file"]).stem).encode()).digest() for t in group]
            else:
                ranks = [t["row"] for t in group]
            self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(sum(len(t["cells"]) == 2 for t in self.cases), 11)

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 1348)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 908, field)
        seen = set(map(original_id, photos))
        previous = [targets(t) for t in self.prior]
        for case in self.cases:
            self.assertNotIn(original_id(case), seen, case["key"])
            seen.add(original_id(case))
            seq = targets(case)
            if len(seq) >= 10:
                for other in previous:
                    if len(other) == len(seq):
                        self.assertLess(sum(a == b for a, b in zip(seq, other)), .80 * len(seq), case["key"])
            previous.append(seq)

    def test_other_locked_sources(self):
        crops = {t["png"] for t in self.cases}
        grids = {grid_hash(t["cells"]) for t in self.cases}
        textbooks = read_manifests(*(f"textbooks{n}" for n in range(28, 36)))
        filings = read_manifests(*(f"filings{n}" for n in range(22, 36)))
        scans = read_manifests(*(f"scans{n}" for n in range(22, 36)),
                               "banks34", "history34", "banks35", "history35")
        self.assertEqual(sum(len(d["tables"]) for d in textbooks), 368)
        self.assertEqual(sum(len(d["cases"]) for d in filings), 1113)
        self.assertEqual(sum(len(d["tables"]) for d in scans), 1304)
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
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 178)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 178)
        archive, = self.data["archives"]
        for t in self.cases[16:]:
            self.assertEqual(t["archive"], archive)
            self.assertTrue(t["source"].endswith("/" + archive))
        if self.cord is None:
            return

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
            if key.startswith("photo36-"):
                for prior in seen:
                    self.assertLess(SequenceMatcher(None, names, prior).ratio(), .50, key)
                    self.assertLess(SequenceMatcher(None, "".join(names), "".join(prior)).ratio(), .84, key)
            seen.add(names)
        self.assertEqual(len(seen), 178)

    def test_printed_relationships(self):
        for played, won, lost, points in self.rows[6]:
            self.assertEqual(int(played), int(won) + int(lost))
            self.assertEqual(int(points), 3 * int(won) + int(lost))
        self.assertEqual([r[-1] for r in self.rows[10]], ["62.5%", "", "", ""])
        for x, y in zip(*self.rows[12], strict=True):
            self.assertEqual(int(x), 2 * int(y) + 2)
        *sections, total = numbers(row[2] for row in self.rows[13][1:])
        self.assertEqual(sections.count(2), 21)
        self.assertEqual(sum(sections), total)
        pages = numbers(row[2] for row in self.rows[16][1:])
        self.assertEqual(pages, sorted(set(pages)))
        for side in (1, 2):
            *entries, total = numbers(row[side] for row in self.rows[14])
            self.assertEqual(sum(entries), total)
            self.assertEqual(total, 677000)

    def test_receipt_totals(self):
        for i, total in ((17, 160000), (18, 40000)):
            self.assertEqual(sum(numbers(r[-1] for r in self.rows[i])), total)
        subtotal, service, tax, total = numbers(r[-1] for r in self.rows[19])
        # A two-item order has one free item. Service and tax use the full price.
        self.assertEqual(service, subtotal * 2 * Decimal(".06"))
        self.assertEqual(tax, (subtotal * 2 + service) * Decimal(".10"))
        self.assertEqual(subtotal + service + tax, total)
        tax, subtotal, total, cash = numbers(r[-1] for r in self.rows[20])
        self.assertEqual(tax + subtotal, total)
        self.assertEqual(cash - total, 75000)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
