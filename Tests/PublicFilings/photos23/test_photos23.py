"""Validate source separation and published figures without images or OCR."""
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rebuild import manifest, prepare
sys.path.insert(0, str(HERE.parent))
from independent import amount


def numbers(case):
    return tuple(n for row in case["cells"][case["headerRows"]:]
                 for cell in row[case["labelColumns"]:] if (n := amount(cell)) is not None)


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.photos = manifest("photos")["tables"]
        cls.books = manifest("textbook")
        cls.tables = cls.photos + cls.books["tables"]
        cls.cases = {t["key"]: t for t in cls.tables}

    def test_plan(self):
        self.assertEqual(Counter(t["part"] for t in self.photos), {"dev": 20, "test": 30})
        self.assertEqual(Counter(t["part"] for t in self.books["tables"]), {"dev": 20, "test": 40})
        for index, photo in enumerate(self.photos):
            self.assertEqual(photo["part"], "dev" if index % 5 < 2 else "test")
        for t in self.books["tables"]:
            self.assertEqual(t["book"], {"dev": "econ", "test": "stat"}[t["part"]])
            self.assertEqual(t["dpi"], 144)
            self.assertGreater(t["page"], 0)

    def test_no_repeated_tables_or_sources(self):
        old = HERE.parent / "photos22"
        earlier = [json.loads((old / (stem + ".json")).read_bytes())
                   for stem in ("camera", "camera-final", "education", "education-final")]
        all_tables = self.tables + [t for group in earlier for t in group["tables"]]
        self.assertEqual(len(all_tables), 250)
        for attr in ("key", "png"):
            self.assertEqual(len({t[attr] for t in all_tables}), len(all_tables))
        self.assertEqual(len({numbers(t) for t in all_tables}), len(all_tables))
        photos = [t for t in all_tables if "file" in t]
        for attr in ("file", "sha256"):
            self.assertEqual(len({t[attr] for t in photos}), 120)
        books = [b for group in earlier + [self.books] for b in group.get("books", {}).values()]
        self.assertEqual(len({b["sha256"] for b in books}), 5)

    def test_grids_and_signed_counts(self):
        amounts, negatives = Counter(), Counter()
        for case in self.tables:
            x, y, w, h = case["crop"]
            self.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
            rows = case["cells"]
            self.assertTrue(0 <= case["headerRows"] < len(rows))
            self.assertTrue(0 <= case["labelColumns"] < len(rows[0]))
            self.assertTrue(all(len(row) == len(rows[0]) for row in rows))
            self.assertTrue(all(isinstance(s, str) for row in rows for s in row))
            targets = numbers(case)
            self.assertGreaterEqual(len(targets), 4, case["key"])
            group = case.get("book", "photos") + "-" + case["part"]
            amounts[group] += len(targets)
            negatives[group] += sum(n < 0 for n, _ in targets)
        self.assertEqual(amounts, {"photos-dev": 224, "photos-test": 316, "econ-dev": 494, "stat-test": 729})
        self.assertEqual(negatives, {"photos-dev": 5, "photos-test": 12, "econ-dev": 14, "stat-test": 8})

    def test_reconcile_printed_totals(self):
        for key in ("photo23-28", "photo23-29", "photo23-34", "photo23-50", "textbook23-17",
                    "textbook23-18", "textbook23-38", "textbook23-39", "textbook23-40",
                    "textbook23-41", "textbook23-44"):
            t = self.cases[key]
            rows = t["cells"][t["headerRows"]:]
            for column in list(zip(*rows))[t["labelColumns"]:]:
                self.assertEqual(sum(amount(s)[0] for s in column[:-1]), amount(column[-1])[0], key)
        for row in self.cases["textbook23-04"]["cells"][1:]:
            cost, revenue, profit = (amount(row[i])[0] for i in (1, 3, 5))
            self.assertEqual(revenue - cost, profit)
        for row in self.cases["textbook23-59"]["cells"][1:]:
            after, before, change = (amount(s)[0] for s in row)
            self.assertEqual(after - before, change)

    def test_early_source_failure_leaves_no_partial_directory(self):
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            work = src / "out"
            for group, file in (("photos-dev", self.photos[0]["file"]), ("textbook-test", "stat.pdf")):
                (src / file).write_bytes(b"wrong edition")
                with self.assertRaisesRegex(ValueError, "Source changed"):
                    prepare(group, src, work)
                self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
