"""Verify the frozen public textbook references without PDFs, images, or OCR."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_group, check_overlap, read_manifests
    from textbooks26.rebuild import manifest, plan
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = manifest("textbook")
        cls.books = data["books"]
        cls.cases = data["tables"]
        cls.grids = {t["key"]: t["cells"] for t in cls.cases}

    def test_locked_groups(self):
        check_group(self, self.cases, plan, "textbook-dev", (35, 500, 44, 0))
        check_group(self, self.cases, plan, "textbook-test", (65, 1101, 41, 220))
        self.assertEqual(Counter((t["book"], t["part"]) for t in self.cases),
                         {("lane", "dev"): 35, ("425", "test"): 43, ("827", "test"): 22})

    def test_crop_and_reference_geometry(self):
        self.assertEqual(len({(t["book"], t["page"]) for t in self.cases}), len(self.cases))
        for t in self.cases:
            with self.subTest(case=t["key"]):
                self.assertTrue(t["dpi"] == 144 and t["page"] > 0)
                check_grid(self, t)

    def test_no_reused_source_or_grid(self):
        previous = read_manifests("photos22", "photos23", "photos24", "photos25")
        prior = [t for data in previous for t in data["tables"]]
        self.assertEqual(len(prior), 550)
        sources = [b["sha256"] for data in previous for b in data.get("books", {}).values()]
        sources.extend(b["sha256"] for b in self.books.values())
        self.assertEqual(len(set(sources)), 15)
        check_overlap(self, prior, self.cases)

    def test_totals_and_printed_rounding(self):
        for number in (36, 47, 49, 52, 54, 55, 57, 58, 69, 78, 81, 93):
            key = f"textbook26-{number:03d}"
            for column in list(zip(*self.grids[key][1:]))[1:]:
                values = [amount(cell)[0] for cell in column]
                self.assertEqual(sum(values[:-1]), values[-1], key)
        # Keep the printed 61.3% although its displayed components add to 61.4%.
        col = [amount(row[-1])[0] for row in self.grids["textbook26-037"][1:]]
        self.assertEqual((sum(col[:-1]), col[-1]), (Decimal(".614"), Decimal(".613")))
        self.assertEqual(self.grids["textbook26-040"][3][-1], "—")


if __name__ == "__main__":
    unittest.main()
