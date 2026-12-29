"""Validate the public references and their locks independently of OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from difflib import SequenceMatcher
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
    from photo_source import digest
    from photos27.test_photos27 import numbers, original_id
    from photos28.test_photos28 import orders
    from photos30.test_photos30 import grid_hash
    from photos43.test_photos43 import relative_values
    from photos44.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    prior_root = cord = None

    @classmethod
    def setUpClass(cls):
        cls.data = datasets.manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {i: t["cells"] for i, t in enumerate(cls.cases, 1)}
        cls.previous = read_manifests(*(f"photos{n}" for n in range(22, 44)), "textbooks26", "textbooks27")
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_locked_grids(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (40, 550, 15, 3))
        for i, case in enumerate(self.cases, 1):
            check_grid(self, case)
            self.assertEqual((case["key"], case["part"], case["capture"]), (f"photo44-{i:03d}", "test", "paper"))
            self.assertEqual(case["collection"], "TabRecSet" if i <= 35 else "CORD")
            body = case["cells"][case["headerRows"]:]
            numeric = [any(amount(c) is not None for c in r[case["labelColumns"]:]) for r in body]
            self.assertGreaterEqual(sum(numeric), 2)

    def test_sampling_groups(self):
        tables = self.cases[:35]
        self.assertEqual(Counter(t["directory"] for t in tables),
                         {"chinese_all-line": 33, "english_all-line": 2})
        for i, t in enumerate(tables, 1):
            self.assertEqual(any(n < 0 or pct for n, pct in targets(t)), 27 <= i <= 33)
        for start, end, size in ((0, 26, 409), (26, 33, 85), (33, 35, 36)):
            group = tables[start:end]
            self.assertEqual(sum(len(targets(t)) for t in group), size)
            ranks = [sha256(("localtable-44:" + Path(t["file"]).stem).encode()).digest() for t in group]
            self.assertEqual(ranks, sorted(ranks))
        receipts = self.cases[35:]
        self.assertEqual([t["row"] for t in receipts], [8, 47, 61, 87, 92])
        self.assertEqual(Counter(t["section"] for t in receipts), {"items": 1, "totals": 4})
        self.assertEqual(sum(any(n < 0 for n, _ in targets(t)) for t in tables), 5)
        self.assertEqual(sum(any(p for _, p in targets(t)) for t in tables), 2)
        self.assertEqual(sum(len(t["cells"]) - t["headerRows"] == 2 for t in self.cases), 22)

    def test_independent_inputs(self):
        self.assertEqual(len(self.prior), 1448)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 1028, field)
        seen = set(map(original_id, photos))
        for case in self.cases:
            self.assertNotIn(original_id(case), seen)
            seen.add(original_id(case))

    def test_other_locked_sources(self):
        crops = {t["png"] for t in self.cases}
        grids = {grid_hash(t["cells"]) for t in self.cases}
        for data in read_manifests(*(f"textbooks{n}" for n in range(28, 44))):
            self.assertTrue(crops.isdisjoint(t["png"] for t in data["tables"]))
        for data in read_manifests(*(f"filings{n}" for n in range(22, 44))):
            self.assertTrue(crops.isdisjoint(t["pngSha256"] for t in data["cases"]))
            self.assertTrue(grids.isdisjoint(t["gridSha256"] for t in data["cases"]))
        for group, start in (("scans", 22), ("banks", 34), ("history", 34)):
            for data in read_manifests(*(f"{group}{n}" for n in range(start, 44))):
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
                     "body-grid/datasets", "row-layout/datasets", "selection43/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(set(images)), len(prior)), (5607, 5607, 5096))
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

    def test_receipts(self):
        receipts = [t for t in self.prior + self.cases if t.get("collection") == "CORD"]
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), 195)
        self.assertEqual(len({tuple(numbers(r[-1] for r in t["cells"])) for t in receipts}), 195)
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
        self.assertEqual(len(set(menus.values())), 195)
        for case in self.cases[35:]:
            names = menus[case["key"]]
            self.assertTrue(names and all(names))
            for key, other in menus.items():
                if key != case["key"]:
                    self.assertLess(SequenceMatcher(None, names, other).ratio(), .50)
                    self.assertLess(SequenceMatcher(None, "".join(names), "".join(other)).ratio(), .84)

    def test_printed_relationships(self):
        rows = self.rows
        for sides, diagonals, added in zip(*rows[1], strict=True):
            n = int(sides)
            self.assertEqual(int(diagonals), n * (n - 3) // 2)
            self.assertEqual(int(added), 0 if n == 3 else n - 2)
        for i in (5, 24):
            self.assertEqual([row[0] for row in rows[i]], ["1", "2", "3", "4"])
        for row in rows[9]:
            _, length, below, above, *_ = numbers(row)
            self.assertEqual(below + above, length)
        for faces, vertices, edges in rows[14]:
            self.assertEqual(int(faces) + int(vertices) - int(edges), 2)
        self.assertEqual(rows[20][0][0], "62")  # Superscript footnote
        for row in rows[23] + rows[25]:
            games, wins, losses, points = numbers(row)
            self.assertEqual(games, wins + losses)
            self.assertEqual(2 * wins + losses, points)
        for row in rows[26]:
            self.assertEqual(sum(numbers(row[:-1])), int(row[-1]))
        self.assertEqual(sum(numbers(rows[28][1])), 20)
        self.assertEqual(sum(numbers(rows[29][0])), 10)
        for row in rows[30]:
            base, rate, monthly, annual = numbers(row)
            self.assertEqual(base / 5, monthly)
            self.assertEqual(monthly * 12, annual)
            self.assertEqual(Decimal(5145) * rate, base)
        for x, y in zip(*map(numbers, rows[31]), strict=True):
            self.assertEqual(x * x + 12 * x - 15, y)
        for months, distance in zip(*rows[35], strict=True):
            self.assertEqual(int(months) * 5, int(distance) * 4)

    def test_receipt_values(self):
        values = {i: numbers(r[-1] for r in self.rows[i]) for i in range(36, 41)}
        subtotal, total, cash, change = values[36]
        self.assertEqual(subtotal, total)
        self.assertEqual(cash - change, total)
        self.assertEqual(values[37], [42000, 0])
        subtotal, tax, total, _ = values[38]
        self.assertEqual(subtotal / 10, tax)
        self.assertEqual(subtotal + tax, total)
        tax, subtotal, total, _ = values[39]
        self.assertEqual(subtotal + tax, total)
        tax, total, cash, change = values[40]
        self.assertEqual(tax + 20909, total)  # Subtotal above an obscured line, outside the crop.
        self.assertEqual(cash - change, total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--prior-root", type=Path)
    parser.add_argument("--cord", type=Path)
    args, remaining = parser.parse_known_args()
    PhotoTests.prior_root, PhotoTests.cord = args.prior_root, args.cord
    unittest.main(argv=[sys.argv[0], *remaining])
