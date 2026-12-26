"""Check the frozen textbook references without PDFs, images, or OCR."""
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
    from textbooks27.rebuild import manifest, plan
finally:
    sys.path.pop(0)


def values(cells):
    return [amount(cell)[0] for cell in cells]


class TextbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = manifest("textbook")
        cls.books = data["books"]
        cls.cases = data["tables"]
        cls.by_key = {case["key"]: case for case in cls.cases}

    def test_locked_groups(self):
        check_group(self, self.cases, plan, "textbook-dev", (20, 303, 13, 30))
        check_group(self, self.cases, plan, "textbook-test", (60, 778, 65, 55))
        self.assertEqual(Counter((t["book"], t["part"]) for t in self.cases), {
            ("mgr", "dev"): 20, ("pfm", "test"): 20, ("ung", "test"): 12,
            ("ungm", "test"): 23, ("gov", "test"): 5,
        })

    def test_crop_and_reference_geometry(self):
        self.assertEqual(len({(t["book"], t["page"]) for t in self.cases}), len(self.cases))
        for t in self.cases:
            with self.subTest(case=t["key"]):
                self.assertTrue(t["dpi"] == 144 and t["page"] > 0)
                check_grid(self, t)

    def test_no_reused_source_or_grid(self):
        previous = read_manifests("photos22", "photos23", "photos24", "photos25", "photos26", "textbooks26")
        prior = [t for data in previous for t in data["tables"]]
        self.assertEqual(len(prior), 750)
        sources = [b for data in previous for b in data.get("books", {}).values()]
        sources.extend(self.books.values())
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in sources}), 20, field)
        check_overlap(self, prior, self.cases)

    def test_printed_costs_and_balances(self):
        for row in self.by_key["textbook27-005"]["cells"][1:]:
            quantity, cost, total = values(row[1:])
            self.assertEqual(quantity * cost, total)
        for row in self.by_key["textbook27-009"]["cells"][1:]:
            products = values(row[1:])
            self.assertEqual(sum(products[:-1]), products[-1])
        for number in (62, 63, 68, 78, 80):
            case = self.by_key[f"textbook27-{number:03d}"]
            for column in list(zip(*case["cells"][case["headerRows"]:]))[case["labelColumns"]:]:
                entries = values(column)
                self.assertEqual(sum(entries[:-1]), entries[-1], number)

    def test_preserve_printed_discrepancies(self):
        # Do not silently change a printed number to make arithmetic agree.
        margins = [row[-1] for row in self.by_key["textbook27-019"]["cells"][1:-1]]
        shares = values(margins)
        self.assertEqual((sum(shares[:-1]), shares[-1]), (Decimal(".7730"), Decimal(".7729")))
        for column in list(zip(*self.by_key["textbook27-020"]["cells"][1:]))[1:]:
            investment, inflows, printed = values(column)
            self.assertEqual((inflows - investment, printed), (-5000, 5000))
        expenses = values(row[1] for row in self.by_key["textbook27-047"]["cells"][1:])
        self.assertEqual((sum(expenses[:-1]), expenses[-1]), (350000, 348000))


if __name__ == "__main__":
    unittest.main()
