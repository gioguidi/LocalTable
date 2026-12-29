"""Verify ruled USGS and BLS paper tables without OCR."""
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
from history40 import test_history40


class RuledScanTests(unittest.TestCase):
    prior_root = sources = None
    check_source = test_history40.CensusTests.check_source
    test_header_spans = test_history40.CensusTests.test_header_spans

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "442a5beb8bf2601897ef637417285061dedc72e6987797fb38ce31b3dd71b012",
            "history-test.json": "31682b5a80ce0ebc1cfdf9992758e1df1afdaed4dd20fee69d25505cad6504ad",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history42-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=42)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        self.assertEqual(len(pages), 7)
        self.assertEqual(len(self.data["reports"]), 7)
        for line, name in zip(pages, self.cases, strict=True):
            key, page, suffix, *bounds = line.split()
            self.assertEqual(name, key + "-" + suffix)
            report = self.data["reports"][key]
            if key.startswith("wsp"):
                self.assertEqual(report["issuer"], "U.S. Geological Survey")
                url = f"https://pubs.usgs.gov/wsp/{key[3:]}/report.pdf"
            else:
                self.assertTrue(key.startswith("bls"))
                self.assertEqual(report["issuer"], "U.S. Bureau of Labor Statistics")
                url = f"https://fraser.stlouisfed.org/files/docs/publications/bls/bls_{key[3:]}.pdf"
            self.assertEqual(report["url"], url)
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

    def rows(self, name):
        case = self.cases[name]
        for row in case["cells"][case["headerRows"]:]:
            left = case["labelColumns"]
            self.assertTrue(any(row[:left]))
            values = row[left:]
            if any(values):
                self.assertTrue(all(amount(v) for v in values))
                yield [amount(v)[0] for v in values]

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
        expected = dict(images=7, amounts=311, negatives=0, headers=140, numericRows=64, labels=77)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_river_flows(self):
        for name in ("wsp0170-escanaba", "wsp0085-spokane", "wsp0609-glenwood"):
            for maximum, minimum, mean, *_ in self.rows(name):
                self.assertLessEqual(minimum, mean)
                self.assertLessEqual(mean, maximum)
        *months, year = self.rows("wsp0609-glenwood")
        self.assertEqual(max(row[0] for row in months), year[0])
        self.assertEqual(min(row[1] for row in months), year[1])
        self.assertEqual(round(sum(row[3] for row in months), -4), year[3])

    def test_printed_totals(self):
        for *days, total in self.rows("wsp0334-rain"):
            self.assertEqual(sum(days), total)
        for *parts, total in zip(*self.rows("bls0567_1932-iron"), strict=True):
            self.assertEqual(sum(parts), total)
        # Keep the published 1930 acreage, even though its parts sum to less.
        *groups, total = self.rows("bls0565_1932-parks")
        residuals = [total[i] - sum(row[i] for row in groups) for i in range(3)]
        self.assertEqual(residuals, [0, 0, Decimal("5.33")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    RuledScanTests.prior_root = args.prior
    if args.sources:
        RuledScanTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
