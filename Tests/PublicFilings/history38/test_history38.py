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
            "selection.txt": "726d3af10d8b5821b80babac80f0fef32c7f0fd13965054ba2776e105379d4f6",
            "history-test.json": "eb2292cb697109ec18882191565f1cb4ff86ce2c8148b66cf65d02d285d83f48",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history38-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=38)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        self.assertEqual(len(pages), 14)
        self.assertEqual(len(self.data["reports"]), 14)
        for line, name in zip(pages, self.cases, strict=True):
            issue, page, suffix, *bounds = line.split()
            key = "census" + issue
            self.assertEqual(name, key + "-" + suffix)
            report = self.data["reports"][key]
            self.assertEqual(report["issuer"], "U.S. Census Bureau")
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
                totals["numericRows"] += int(any(amount(v) for v in values))
                totals["currency"] += sum("$" in v for v in values)
        self.assertEqual(marks, {"": 61, "(NA)": 4, "(B)": 3, "-": 1})
        expected = dict(images=14, amounts=603, negatives=14, currency=43, headers=214, numericRows=169, labels=190)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def rows(self, name):
        case = self.cases["census" + name]
        return [[a[0] if (a := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_count_totals(self):
        for total, *parts in zip(*self.rows("047-a"), strict=True):
            self.assertEqual(total, sum(parts))
        for total, _, families, _, individuals, _ in self.rows("125-b"):
            self.assertLessEqual(abs(total - families - individuals), 1)
        for total, count, share, _ in self.rows("064-d"):
            self.assertEqual(round(100 * count / total), share)

    def test_rounded_shares(self):
        for total, *parts in zip(*self.rows("006-occupation"), strict=True):
            self.assertEqual(sum(parts) - total, Decimal("0.1"))
        totals, *bands = self.rows("125-b")
        for band in bands:
            for i in (0, 2, 4):
                self.assertEqual(round(100 * band[i] / totals[i], 1), band[i + 1])

    def test_income_changes(self):
        for name in ("035-e", "041-f"):
            for new, old, increase in self.rows(name):
                self.assertEqual(round(100 * (new - old) / old), increase)
        for new, constant, _, rate in self.rows("127-a"):
            self.assertEqual(round(100 * (new - constant) / constant, 1), rate)

    def test_median_income(self):
        rows = self.rows("060-b")
        # Table 1, PDF page 22, confirms both faint entries in Table B.
        self.assertEqual([row[0] for row in rows[4:6]], [3346, 3518])
        # Five printed rates differ from the change calculated using displayed dollars.
        differences = {new: rate - round(100 * (new - old) / old, 1)
                       for new, old, rate in rows if rate is not None}
        tenth = Decimal("0.1")
        self.assertEqual({key: value for key, value in differences.items() if value},
                         {3447: -tenth, 3346: tenth, 4253: tenth, 4380: tenth, 3336: -tenth})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
