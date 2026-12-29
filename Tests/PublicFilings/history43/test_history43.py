"""Verify NCHS and Treasury paper tables without OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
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
    test_header_spans = test_history40.CensusTests.test_header_spans

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "512e4912a24a849746b2ef499ed8890f30f2f393d103a99a18b52ad4f893f1f1",
            "history-test.json": "cb8847b9b43d9c9b5e2521f4cb6ccde038d26b31b2d555a69ddb79d62d7e3ca6",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history43-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=43)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        self.assertEqual(len(pages), 20)
        self.assertEqual(len(self.data["reports"]), 20)
        for line, name in zip(pages, self.cases, strict=True):
            key, page, suffix, *bounds = line.split()
            self.assertEqual(name, key + "-" + suffix)
            report = self.data["reports"][key]
            if key.startswith("sr"):
                self.assertEqual(report["issuer"], "U.S. National Center for Health Statistics")
                url = f"https://www.cdc.gov/nchs/data/series/sr_10/sr10_{key[2:]}.pdf"
            else:
                self.assertTrue(key.startswith("irs"))
                url = f"https://www.irs.gov/pub/irs-soi/{key[3:]}.pdf"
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
                self.check_source(pdf, page, spec)

    def check_source(self, pdf, page, spec):
        # Several NCHS PDFs store the page in horizontal strips.
        args = ["-f", page, "-l", page, pdf]
        images = subprocess.check_output(["pdfimages", "-list", *args], text=True, timeout=60)
        rows = [line.split() for line in images.splitlines()[2:]]
        self.assertEqual(len(rows), spec["scanStrips"])
        width, height, dx, dy = spec["scan"]
        self.assertEqual(sum(int(row[4]) for row in rows), height)
        for row in rows:
            self.assertEqual(row[2], "image")
            self.assertEqual(row[5:8], ["gray", "1", "1"])
            self.assertEqual([int(row[i]) for i in (3, 12, 13)], [width, dx, dy])
        info = subprocess.check_output(["pdfinfo", *args], text=True, timeout=60)
        size = re.search(r"size:\s+([0-9.]+) x ([0-9.]+) pts", info)
        self.assertIsNotNone(size)
        # 1954 tax returns have an additional white side margin.
        tolerance = 0.07 if pdf.stem == "irs54inar" else 0.01
        self.assertAlmostEqual(width * 72 / dx / float(size[1]), 1, delta=tolerance)
        self.assertAlmostEqual(height * 72 / dy / float(size[2]), 1, delta=0.01)

    def rows(self, name):
        case = self.cases[name]
        for label, *values in case["cells"][case["headerRows"]:]:
            self.assertTrue(label)
            if any(values):
                self.assertTrue(all(amount(v) or v in ("...", "*") for v in values))
                yield [a[0] if (a := amount(v)) else None for v in values]

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
        expected = dict(images=20, amounts=602, negatives=16, headers=289, numericRows=155, labels=176)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_changes(self):
        for current, prior, difference, rate in self.rows("irs54inar-comparison"):
            self.assertEqual(current - prior, difference)
            self.assertEqual(round(100 * difference / prior, 1), rate)
        for current, prior, rate in self.rows("sr044acc-change"):
            self.assertEqual(round(100 * (current - prior) / prior, 1), rate)

    def test_tax_totals(self):
        for *parts, total in zip(*self.rows("irs34soireppt1ar-relationship"), strict=True):
            self.assertEqual(sum(parts), total)
        values = [row[0] for row in self.rows("irs35soireppt1ar-exemptions")]
        income, *credits, subtotal, excess, exempt, taxable = values
        # Components are reported in thousands. Their sum exceeds the printed subtotal by one.
        self.assertEqual(sum(credits) - subtotal, 1)
        self.assertEqual(subtotal - excess, exempt)
        self.assertEqual(exempt + taxable, income)
        amounts = [row[0] for row in self.rows("irs37soireppt1ar-sources")]
        self.assertEqual(sum(amounts[:10]), amounts[10])
        self.assertEqual(sum(amounts[11:18]), amounts[18])
        self.assertEqual(amounts[10] - amounts[18], amounts[19])

    def test_rounded_health_totals(self):
        for total, *parts in self.rows("sr039acc-costs"):
            self.assertLessEqual(abs(sum(parts) - total), Decimal("0.1"))
        for total, male, female, *_ in self.rows("sr037-school"):
            self.assertLessEqual(abs(total - male - female), 1)
        # Family expense components sum to $452, the printed total is $453.
        total, *parts = self.rows("sr041acc-spending")
        differences = [a - sum(col) for a, col in zip(total, zip(*parts, strict=True), strict=True)]
        self.assertEqual(differences, [1, 0, 0, 1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    RuledScanTests.prior_root = args.prior
    if args.sources:
        RuledScanTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
