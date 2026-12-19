"""Check the public 2.5 references offline without loading images or invoking OCR."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_source import PinnedSets
    from photos25.rebuild import LOCKS, MANIFESTS, manifest, plan, prepare
finally:
    sys.path.pop(0)


def targets(case):
    return tuple(n for row in case["cells"][case["headerRows"]:]
                 for cell in row[case["labelColumns"]:] if (n := amount(cell)) is not None)


def numeric_rows(case):
    rows = (tuple(n for cell in row if (n := amount(cell)) is not None) for row in case["cells"])
    return {r for r in rows if len(r) >= 2}


def value(cell):
    return amount(cell)[0] if cell else 0


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.photos = manifest("photos")["tables"]
        cls.books = manifest("textbook")
        cls.cases = cls.photos + cls.books["tables"]
        cls.grids = {t["key"]: t["cells"] for t in cls.cases}

    def test_locks_and_counts(self):
        # Images, body amounts, negative amounts, percentages.
        expected = {
            "photos-dev": (30, 555, 17, 0), "photos-test": (60, 756, 30, 4),
            "textbook-dev": (30, 637, 11, 63), "textbook-test": (60, 1016, 89, 109),
        }
        self.assertEqual(LOCKS.keys(), expected.keys())
        for group in LOCKS:
            jobs, metadata = plan(group)
            numbers = [pair for _, t in jobs for pair in targets(t)]
            self.assertEqual((len(jobs), len(numbers), sum(v < 0 for v, _ in numbers),
                              sum(percent for _, percent in numbers)), expected[group], group)
            self.assertEqual(hashlib.sha256(metadata["LOCK.sha256"]).hexdigest(), LOCKS[group])
            self.assertEqual({t["key"] for _, t in jobs}, set(json.loads(metadata["references.json"])))

    def test_source_split(self):
        ranks = []
        for i, case in enumerate(self.photos):
            stem = Path(case["file"]).stem
            ranks.append(hashlib.sha256(("localtable-25:" + stem).encode()).digest())
            self.assertEqual(case["part"], "test" if i % 3 else "dev")
            self.assertEqual(case["capture"], "paper")
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(Counter(t["directory"] for t in self.photos),
                         {"english_all-line": 56, "chinese_all-line": 34})
        books = self.books["tables"]
        self.assertEqual(Counter((t["book"], t["part"]) for t in books),
                         {("oc371", "dev"): 15, ("oc522", "dev"): 15,
                          ("la1", "test"): 30, ("la2", "test"): 30})
        self.assertEqual(len({(t["book"], t["page"]) for t in books}), len(books))
        self.assertTrue(all(t["dpi"] == 144 and t["page"] > 0 for t in books))

    def test_grids(self):
        for case in self.cases:
            x, y, w, h = case["crop"]
            cells = case["cells"]
            self.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
            self.assertTrue(0 <= case["headerRows"] < len(cells))
            self.assertTrue(0 <= case["labelColumns"] < len(cells[0]))
            self.assertTrue(all(len(row) == len(cells[0]) for row in cells))
            self.assertTrue(all(isinstance(s, str) and "###" not in s for row in cells for s in row))
            self.assertGreaterEqual(len(targets(case)), 4)

    def test_no_source_or_reference_reuse(self):
        earlier = [json.loads(path.read_bytes()) for version in ("photos22", "photos23", "photos24")
                   for path in (HERE.parent / version).glob("*.json")]
        prior = [case for data in earlier for case in data["tables"]]
        cases = prior + self.cases
        self.assertEqual(len(cases), 550)
        for key in ("key", "png"):
            self.assertEqual(len({t[key] for t in cases}), len(cases))
        self.assertEqual(len(set(map(targets, cases))), len(cases))
        for key in ("file", "sha256"):
            self.assertEqual(len({t[key] for t in cases if "file" in t}), 270)
        books = [b for data in earlier + [self.books] for b in data.get("books", {}).values()]
        self.assertEqual(len({book["sha256"] for book in books}), 12)
        # Also catch a second photo or crop that retains most of a previous grid.
        seen = [(t["key"], numeric_rows(t)) for t in prior]
        for case in self.cases:
            rows = numeric_rows(case)
            if rows:
                for key, old in seen:
                    self.assertLess(len(rows & old), max(2, .65 * min(len(rows), len(old))),
                                    (key, case["key"]))
            seen.append((case["key"], rows))

    def test_totals_and_balances(self):
        for key in ("photo25-41", "photo25-43", "photo25-56", "photo25-59",
                    "textbook25-07", "textbook25-30", "textbook25-41", "textbook25-54"):
            data = [row for row in self.grids[key] if any(row)]
            for col in list(zip(*data))[1:]:
                amounts = [v[0] for cell in col if (v := amount(cell)) is not None]
                self.assertEqual(sum(amounts[:-1]), amounts[-1], key)
        balance = 0
        for row in self.grids["photo25-38"][2:9]:
            balance += value(row[3]) - value(row[4])
            self.assertEqual(balance, value(row[5]))
        for row in self.grids["photo25-07"][7:]:
            if any(row):
                spent, annual, weekly = map(value, row)
                self.assertEqual(spent * Decimal("0.005"), annual)
                self.assertEqual(round(annual / 52, 2), weekly)
        items = self.grids["photo25-67"]
        self.assertEqual(sum(value(row[-1]) for row in items[4:19]), value(items[19][-1]))

    def test_printed_discrepancies(self):
        for key, column, actual, printed in (
            ("textbook25-20", -1, "287.63", "593.68"),
            ("textbook25-27", 1, "280000", "279000"),
            ("textbook25-28", -1, "306930", "306910"),
        ):
            values = [value(row[column]) for row in self.grids[key][1:]]
            self.assertEqual((sum(values[:-1]), values[-1]), (Decimal(actual), Decimal(printed)), key)
        self.assertEqual(self.grids["textbook25-53"][5][3], "8.192")
        self.assertEqual(self.grids["textbook25-53"][10][3], "8,422*")

    def test_fail_closed(self):
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            out = src / "out"
            (src / "photos.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "manifest changed"):
                PinnedSets(src, MANIFESTS, LOCKS).plan("photos-dev")
            for group in LOCKS:
                jobs, _ = plan(group)
                item = jobs[0][0]
                source = src / item.get("directory", "") / item["file"]
                source.parent.mkdir(exist_ok=True)
                source.write_bytes(b"wrong edition")
                with self.assertRaisesRegex(ValueError, "Source changed"):
                    prepare(group, src, out)
                self.assertFalse(out.exists())
            out.mkdir()
            with self.assertRaisesRegex(ValueError, "new output directory"):
                prepare("photos-dev", src, out)


if __name__ == "__main__":
    unittest.main()
