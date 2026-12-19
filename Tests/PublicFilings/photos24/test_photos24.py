"""Check the six locked datasets without source downloads, images, or OCR."""
from itertools import combinations
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photos24.rebuild import LOCKS, manifest, plan, prepare
finally:
    sys.path.pop(0)


def numbers(case):
    return tuple(n for row in case["cells"][case["headerRows"]:]
                 for cell in row[case["labelColumns"]:] if (n := amount(cell)) is not None)


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.photos = manifest("photos")["tables"]
        cls.books = manifest("textbook")
        cls.tables = cls.photos + cls.books["tables"]
        cls.grids = {case["key"]: case["cells"] for case in cls.tables}

    def test_locked_plan_and_target_counts(self):
        # Per split: table count, numeric targets, and negative targets.
        expected = {
            "photos-dev": (20, 447, 0), "photos-test": (30, 657, 17), "photos-reserve": (10, 112, 0),
            "textbook-dev": (19, 253, 7), "textbook-test": (30, 496, 0), "textbook-reserve": (11, 120, 0),
        }
        self.assertEqual(LOCKS.keys(), expected.keys())
        for group in LOCKS:
            jobs, metadata = plan(group)  # Also checks the SHA-256 of the generated lock.
            targets = [value for _, case in jobs for value, _ in numbers(case)]
            self.assertEqual((len(jobs), len(targets), sum(v < 0 for v in targets)), expected[group], group)
            self.assertEqual(len(metadata["LOCK.sha256"].splitlines()), len(jobs) + 2)
            self.assertEqual(set(json.loads(metadata["references.json"])), {t["key"] for _, t in jobs})

    def test_splits_and_crops(self):
        for i, case in enumerate(self.photos):
            self.assertEqual(case["part"], ("dev", "dev", "test", "test", "test", "reserve")[i % 6])
        books = self.books["tables"]
        for case in books:
            self.assertEqual(case["book"], {"dev": "alg", "test": "hs", "reserve": "biz"}[case["part"]])
            self.assertEqual(case["dpi"], 144)
            self.assertGreater(case["page"], 0)
        for a, b in combinations(books, 2):
            if (a["book"], a["page"]) != (b["book"], b["page"]):
                continue
            x, y, w, h = a["crop"]
            u, v, s, t = b["crop"]
            self.assertTrue(x + w <= u or u + s <= x or y + h <= v or v + t <= y, (a["key"], b["key"]))
        for case in self.tables:
            x, y, w, h = case["crop"]
            cells = case["cells"]
            self.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
            self.assertTrue(0 <= case["headerRows"] < len(cells))
            self.assertTrue(0 <= case["labelColumns"] < len(cells[0]))
            self.assertTrue(all(len(row) == len(cells[0]) for row in cells))
            self.assertTrue(all(isinstance(s, str) and "###" not in s for row in cells for s in row))
            self.assertGreaterEqual(len(numbers(case)), 4)

    def test_no_repeated_tables_or_sources(self):
        older = [json.loads(path.read_bytes()) for version in ("photos22", "photos23")
                 for path in (HERE.parent / version).glob("*.json")]
        tables = self.tables + [t for data in older for t in data["tables"]]
        self.assertEqual(len(tables), 370)
        for key in ("key", "png"):
            self.assertEqual(len({t[key] for t in tables}), len(tables))
        self.assertEqual(len(set(map(numbers, tables))), len(tables))
        photos = [t for t in tables if "file" in t]
        self.assertEqual(len(photos), 180)
        for key in ("sha256", "file"):
            self.assertEqual(len({t[key] for t in photos}), len(photos))
        books = [book for data in older + [self.books] for book in data.get("books", {}).values()]
        self.assertEqual(len({book["sha256"] for book in books}), 8)

        # A new image of an old table can have different headers or a partial crop.
        known = []
        for case in reversed(tables):
            rows = [tuple(n for cell in row if (n := amount(cell)) is not None) for row in case["cells"]]
            fingerprint = {r for r in rows if len(r) >= 2}
            if case["key"] in self.grids:
                for key, previous in known:
                    overlap = len(fingerprint & previous)
                    self.assertLess(overlap, max(2, .65 * min(len(fingerprint), len(previous))),
                                    (key, case["key"]))
            known.append((case["key"], fingerprint))

    def test_financial_reconciliations(self):
        for column in list(zip(*self.grids["photo24-02"]))[1:3]:
            v = {i: n[0] for i, s in enumerate(column) if (n := amount(s)) is not None}
            self.assertEqual(sum(v[i] for i in range(3, 7)), v[7])
            self.assertEqual(v[7] + v[9], v[11])
            self.assertEqual(v[13] + v[14], v[15])
            self.assertEqual(v[15] + v[17], v[19])
            self.assertEqual(v[11], v[19])
        for row in self.grids["photo24-17"][1:]:
            before, after, change = row[-3:]
            self.assertEqual(int(after) - int(before), amount(change)[0] if change else 0)
        for key in ("photo24-23", "photo24-53", "photo24-60", "textbook24-26",
                    "textbook24-39", "textbook24-42"):
            case = next(t for t in self.tables if t["key"] == key)
            columns = list(zip(*case["cells"][case["headerRows"]:]))
            first = -1 if key == "photo24-60" else case["labelColumns"]
            for column in columns[first:]:
                self.assertEqual(sum(amount(s)[0] for s in column[:-1]), amount(column[-1])[0], key)

    def test_preserve_printed_discrepancies(self):
        # Rounded county averages, a mismatched row total, and a misprinted column total.
        daily = [int(row[4].replace(",", "")) for row in self.grids["photo24-08"][3:]]
        self.assertEqual((sum(daily[:-1]), daily[-1]), (1291, 1289))
        year = self.grids["textbook24-41"][1]
        self.assertEqual(year, ["2010", "3,413", "7,164", "10,557"])
        drinks = [int(row[2]) for row in self.grids["textbook24-49"][1:]]
        self.assertEqual((sum(drinks[:-1]), drinks[-1]), (30, 330))

    def test_reject_wrong_edition_and_existing_output(self):
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            work = src / "out"
            for group in LOCKS:
                jobs, _ = plan(group)
                (src / jobs[0][0]["file"]).write_bytes(b"wrong edition")
                with self.assertRaisesRegex(ValueError, "Source changed"):
                    prepare(group, src, work)
                self.assertFalse(work.exists())
            work.mkdir()
            with self.assertRaisesRegex(ValueError, "new output directory"):
                prepare("photos-dev", src, work)


if __name__ == "__main__":
    unittest.main()
