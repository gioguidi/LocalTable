"""Verify the collection 48 public paper scans without running OCR."""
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
from independent import evaluate
from history43 import test_history43
from history44 import test_history44


class PaperTests(unittest.TestCase):
    prior_root = sources = None
    rows = test_history44.PaperTests.rows
    test_header_spans = test_history44.PaperTests.test_header_spans

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "eaed0802f6a95041ec08f48afa91da8b3c41cd8f06ee5c84871c713ba4dd5465",
            "history-test.json": "b508f8af682d30d4d1b7ac7135d9665f5a209950a2d24e9ba8bae21fd3219f10",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        self.assertEqual(len({case["source"] for case in self.cases.values()}), 8)
        check_distinct(self, self.data, "history48-test")
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=48)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        for line, name in zip(pages, self.cases, strict=True):
            with self.subTest(name=name):
                key, page, suffix, *bounds = line.split()
                self.assertEqual(name, key + "-" + suffix)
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
                    self.assertEqual(digest(pdf), self.data["reports"][key]["sha256"])
                    check = (test_history43.RuledScanTests if key.endswith("acc")
                             else test_history44.PaperTests)
                    check.check_source(self, pdf, page, spec)

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
            self.assertIn(case["headerRows"], (1, 2, 3, 4))
            self.assertGreaterEqual(len(case["cells"][0]) - case["labelColumns"], 2)
        expected = dict(images=8, amounts=318, negatives=23, headers=98, numericRows=78, labels=82)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_printed_changes(self):
        for new, old, change, percent, *_ in self.rows("c1968392-population"):
            # Puerto Rico figures are rounded to thousands, all others to hundreds.
            unit = 1000 if new > 1_000_000 else 100
            self.assertLessEqual(abs(new - old - change), unit)
            self.assertLessEqual(abs(100 * (new - old) / old - percent),
                                 50 * unit / old + Decimal("0.05"))

    def test_health(self):
        for total, *parts in self.rows("sr023-teeth"):
            self.assertLessEqual(abs(total - sum(parts)), Decimal("0.1"))
        for name, count in (("sr021acc-glucose", 2), ("sr026acc-region", 3)):
            self.assertEqual(sum(row.count(None) for row in self.rows(name)), count)

    def test_discharge(self):
        for name in ("wsp0567-castor", "wsp0568-brazos"):
            *months, total = self.rows(name)
            for high, low, mean, *_ in months:
                if low is not None:
                    self.assertLessEqual(low, mean)
                if high is not None:
                    self.assertLessEqual(mean, high)
            self.assertEqual(total[0], max(r[0] for r in months if r[0] is not None))
            runoff = sum(r[-1] for r in months)
            if name == "wsp0567-castor":
                self.assertEqual(total[1], min(r[1] for r in months))
                self.assertEqual(total[-1], runoff)
            else:
                self.assertIsNone(total[1])
                self.assertEqual(total[-1], round(runoff, -4))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperTests.prior_root = args.prior
    PaperTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
