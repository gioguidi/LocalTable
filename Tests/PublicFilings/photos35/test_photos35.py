"""Verify the collection 35 references offline, optionally comparing complete receipt orders."""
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
    from photos35.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 35)), "textbooks26", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_locked_test_only(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (20, 298, 5, 2))
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual(t["key"], f"photo35-{i:03d}")
            self.assertEqual(t["part"], "test")
            self.assertEqual(t["capture"], "paper")
            self.assertEqual(t["collection"], "TabRecSet" if i <= 16 else "CORD")
            self.assertTrue(t["file"].endswith(".jpg" if i <= 16 else ".png"))
            body = t["cells"][t["headerRows"]:]
            self.assertGreaterEqual(sum(any(amount(cell) is not None for cell in row[t["labelColumns"]:])
                                        for row in body), 2)

    def test_sampling_groups(self):
        print_tables = self.cases[:16]
        self.assertEqual(Counter(t["directory"] for t in print_tables),
                         {"chinese_all-line": 12, "english_all-line": 4})
        for i, case in enumerate(print_tables[:12]):
            self.assertEqual(len(case["cells"][0]) == 2, i < 5)
            self.assertEqual(any(n < 0 or pct for n, pct in targets(case)), i >= 9)
        self.assertEqual(Counter(t["section"] for t in self.cases[16:]), {"items": 2, "totals": 2})
        groups = ((0, 5, 26), (5, 9, 48), (9, 12, 26), (12, 16, 177), (16, 20, 21))
        for first, last, expected in groups:
            group = self.cases[first:last]
            self.assertEqual(sum(len(targets(t)) for t in group), expected)
            if first < 16:
                ranks = [sha256(("localtable-35:" + Path(t["file"]).stem).encode()).digest() for t in group]
            else:
                ranks = [t["row"] for t in group]
            self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 17)
        self.assertEqual(sum(len(t["cells"]) == 2 for t in print_tables), 7)

    def test_no_reused_source_or_grid(self):
        self.assertEqual(len(self.prior), 1328)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 888, field)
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
        textbooks = read_manifests(*(f"textbooks{n}" for n in range(28, 35)))
        filings = read_manifests(*(f"filings{n}" for n in range(22, 35)))
        scans = read_manifests(*(f"scans{n}" for n in range(22, 35)))
        self.assertEqual(sum(len(d["tables"]) for d in textbooks), 348)
        self.assertEqual(sum(len(d["cases"]) for d in filings), 1093)
        self.assertEqual(sum(len(d["tables"]) for d in scans), 1188)
        for data in textbooks:
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        for data in filings:
            self.assertTrue(crops.isdisjoint(t["pngSha256"] for t in data["cases"]))
            self.assertTrue(grids.isdisjoint(t["gridSha256"] for t in data["cases"]))
        extra = read_manifests("banks34", "history34")
        self.assertEqual(sum(len(d["tables"]) for d in extra), 56)
        for data in scans + extra:
            for t in data["tables"].values():
                self.assertNotIn(t["pngSha256"], crops)
                self.assertNotIn(grid_hash(t["cells"]), grids)

    def test_distinct_receipts(self):
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 174)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 174)
        archive, = self.data["archives"]
        for t in self.cases[16:]:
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
            if key.startswith("photo35-"):
                for prior in seen:
                    self.assertLess(SequenceMatcher(None, names, prior).ratio(), .50, key)
                    self.assertLess(SequenceMatcher(None, "".join(names), "".join(prior)).ratio(), .84, key)
            seen.add(names)
        self.assertEqual(len(seen), 174)

    def test_measurements_and_blanks(self):
        for x, y in zip(*self.rows[6]):
            self.assertEqual(int(y), 3 * int(x) + 1)
        for row in self.rows[8]:
            mass, volume, density = numbers(row)
            self.assertEqual(mass, volume * density)
        # Merged cells span pairs of rows. The crop has two fully empty rows.
        self.assertEqual(self.rows[9][5::2], [[""] * 4] * 2)
        for x, y in zip(*self.rows[10]):
            self.assertEqual(int(y), 20 - 6 * int(x))
        self.assertEqual(self.rows[11][-1], ["50", "12", ""])
        self.assertEqual(self.rows[12][-1], ["0", "-2", "-4", "-3"])
        self.assertEqual(self.rows[16][-2][-1], "1000*")

    def test_financial_examples(self):
        for side in (1, 2):
            *entries, total = numbers(row[side] for row in self.rows[13])
            self.assertEqual(sum(entries), total)
            self.assertEqual(total, 832000)
        # Check each printed mortgage installment at the stated rate and term.
        rate = Decimal("0.095") / 12
        for row in self.rows[14][3:]:
            price, deposit, balance, *payments = numbers(row[5:11])
            self.assertEqual(deposit * 10, price)
            self.assertEqual(price - deposit, balance)
            for months, payment in zip((60, 120, 180), payments, strict=True):
                expected = balance * rate / (1 - (1 + rate) ** -months)
                self.assertEqual(payment, round(expected))

    def test_receipt_totals(self):
        subtotal, total, count, cash, change = numbers(r[-1] for r in self.rows[17])
        self.assertEqual(subtotal, total)
        self.assertEqual(total, cash - change)
        self.assertEqual(count, 1)
        # Compare line amounts with the printed subtotal or total outside the crop.
        for i, total in ((18, 194000), (19, 46000)):
            self.assertEqual(sum(numbers(r[-1] for r in self.rows[i])), total)
        subtotal, tax, rounding, total = numbers(r[-1] for r in self.rows[20])
        self.assertEqual(subtotal + tax + rounding, total)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cord":
        PhotoTests.cord = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
