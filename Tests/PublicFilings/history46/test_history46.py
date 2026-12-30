"""Verify the collection 46 public paper scans without running OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import combinations, pairwise
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "archival"), str(HERE.parent)]
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import digest, references
from independent import evaluate
from history44 import test_history44


class PaperTests(unittest.TestCase):
    prior_root = sources = None
    rows = test_history44.PaperTests.rows
    test_header_spans = test_history44.PaperTests.test_header_spans
    check_source = test_history44.PaperTests.check_source

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "52525958ee0dea65ce811bf5ee3c5ffdf85320cc8d2e4f073050b6dd2d46a9c1",
            "history-test.json": "62b142e3718fb78a4214efa95ae1bf757cecfae172209b370ced78a1840fc3c8",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        self.assertEqual(len({case["source"] for case in self.cases.values()}), 8)
        check_distinct(self, self.data, "history46-test")
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=46)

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
                    self.check_source(pdf, page, spec)

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
            self.assertGreaterEqual(case["headerRows"], 2)
            self.assertGreaterEqual(len(case["cells"][0]) - case["labelColumns"], 2)
        expected = dict(images=8, amounts=275, negatives=4, headers=91, numericRows=65, labels=69)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_census(self):
        for previous, current in pairwise(self.rows("c1968394-households")):
            self.assertEqual([current[i] - previous[i] for i in range(2)], current[2:])
        _, total, *parts = self.rows("c1975548-states")
        self.assertEqual(total, list(map(sum, zip(*parts, strict=True))))
        for row in [total, *parts]:
            self.assertEqual(row[0], sum(row[1:]))

    def test_health(self):
        for shares in zip(*self.rows("sr038-parity"), strict=True):
            self.assertLessEqual(abs(sum(shares) - 100), Decimal("0.1"))
        rows = list(self.rows("sr033-hypertension"))
        for _, observed, expected, difference, *_ in rows:
            self.assertEqual(observed - expected, difference)
        # The published count is inconsistent. Reproduce the print as scanned.
        self.assertEqual([rows[i][0] for i in (0, 3, 6)], [499, 225, 244])

    def test_discharge(self):
        for name, area in (("wsp0562-deep", 33), ("wsp0563-clarksburg", 384)):
            for high, low, mean, density, _ in self.rows(name):
                self.assertLessEqual(low, mean)
                self.assertLessEqual(mean, high)
                precision = Decimal(1).scaleb(density.as_tuple().exponent)
                self.assertLessEqual(abs(mean / area - density), precision / 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperTests.prior_root = args.prior
    PaperTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
