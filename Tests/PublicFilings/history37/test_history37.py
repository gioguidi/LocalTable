"""Check the historic Census paper scans without running OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import combinations
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "archival"), str(HERE.parent)]
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import digest, references
from independent import amount, evaluate
from history36 import test_history36


class CensusTests(unittest.TestCase):
    prior_root = sources = None
    check_source = test_history36.CensusTests.check_source

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "2e6040ccf1c00f0b911b6353f7a05cc37c8aa5488045d2424f768ff9fa5b9bb3",
            "history-test.json": "d2c46754b872554397d1457654474a1518c58c8a5dcdc48eaaba192eaa2ca196",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history37-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            # Two annual benefit distributions each have four 100% totals.
            self.assertFalse((rows & other_rows) - {(100,) * 4})
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=37)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        self.assertEqual(len(pages), 14)
        self.assertEqual(len(self.data["reports"]), 14)
        for line, name in zip(pages, self.cases, strict=True):
            issue, page, suffix, *bounds = line.split()
            key = "census" + issue
            self.assertEqual(name, key + "-" + suffix)
            report = self.data["reports"][key]
            self.assertEqual(report["url"], f"https://www2.census.gov/prod2/popscan/p60-{issue}.pdf")
            spec = self.data["tables"][name]
            self.assertEqual((spec["page"], spec["dpi"]), (int(page), 192))
            x, y, right, bottom = (int(s) * 3 for s in bounds)
            self.assertEqual(spec["crop"], [x, y, right - x, bottom - y])
            self.assertGreater(min(spec["crop"]), 0)
            w, h, dx, dy = spec["scan"]
            self.assertLessEqual(right * dx, w * 192)
            self.assertLessEqual(bottom * dy, h * 192)
            if self.sources:
                pdf = self.sources / (key + ".pdf")
                self.assertEqual(digest(pdf), report["sha256"])
                self.check_source(pdf, page, spec["scan"])

    def test_targets(self):
        totals, marks = Counter(), Counter()
        for case in self.cases.values():
            totals.update(evaluate(case, {}))
            self.assertEqual(case["labelColumns"], 1)
            for label, *values in case["cells"][case["headerRows"]:]:
                self.assertTrue(label)
                marks.update(v for v in values if not amount(v))
                totals["data"] += int(any(values))
                totals["currency"] += sum("$" in v for v in values)
        self.assertEqual(marks, {"": 91, "(X)": 3, "(B)": 5, "(Z)": 1, "-": 1})
        expected = dict(images=14, amounts=666, negatives=53, currency=14, headers=480, data=167, labels=185)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def rows(self, name):
        case = self.cases["census" + name]
        return [[a[0] if (a := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_signed_changes(self):
        for name in ("103-d", "116-c", "149-d"):
            for new, old, *diff, percent in self.rows(name):
                if diff:
                    self.assertEqual(diff, [new - old])
                self.assertEqual(round(100 * (new - old) / old, 1), percent or 0)

    def test_poverty_rates(self):
        rows = self.rows("120-c")
        differences = [(rate, round(100 * count / total, 1)) for total, count, rate, *_ in rows
                       if rate != round(100 * count / total, 1)]
        # Keep the printed rate, including these discrepancies in the source.
        self.assertEqual(differences, [(Decimal("32.6"), Decimal("30.6")), (Decimal("13.9"), Decimal("14.0"))])

    def test_support_and_parent_counts(self):
        for *_, support, income, share in self.rows("173-c"):
            if share is not None:
                self.assertEqual(round(100 * support / income, 1), share)
        for total, _, mothers, _, fathers, _ in self.rows("187-a")[2:]:
            self.assertLessEqual(abs(total - mothers - fathers), 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
