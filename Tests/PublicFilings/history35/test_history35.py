"""Verify the second historical Census sample without running OCR."""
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
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, digest, references
from check_scans import check_lock, check_distinct, check_prior_inputs, signature
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class CensusTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["history35-test"].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_disjoint_inputs(self):
        for filename, expected in {
            "selection.txt": "b514d6c5b1becabbfdbf07639fd9a9f97e76e88d293c2dcb0b9625463dc751ed",
            "history-test.json": "51b382755e1d11057a5159f7ae4a9e79a36db5ee281b6672c615a33fda57417b",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)
        check_lock(self, self.data, self.cases)
        check_distinct(self, self.data, "history35-test")
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertTrue(rows.isdisjoint(other_rows))
            self.assertNotEqual(seq, other_seq)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=35)

    def test_selected_reports_and_pages(self):
        reports = self.data["reports"]
        resolutions = Counter()
        for line in (HERE / "selection.txt").read_text().splitlines():
            issue, page, suffix, *bounds = line.split()
            key = "census" + issue.zfill(3)
            report = reports[key]
            url = f"https://www2.census.gov/prod2/popscan/p60-{issue.zfill(3)}.pdf"
            self.assertEqual(report["url"], url)
            self.assertEqual(report["issuer"], "U.S. Census Bureau")
            spec = self.data["tables"][key + "-" + suffix]
            self.assertEqual((spec["page"], spec["dpi"]), (int(page), 192))
            x, y, right, bottom = (3 * int(v) for v in bounds)
            self.assertEqual(spec["crop"], [x, y, right - x, bottom - y])
            self.assertGreater(min(spec["crop"]), 0)
            width, height, xppi, yppi = spec["scan"]
            self.assertLessEqual(right * xppi, width * spec["dpi"])
            self.assertLessEqual(bottom * yppi, height * spec["dpi"])
            resolutions[xppi, yppi] += 1
            if self.sources:
                pdf = self.sources / (key + ".pdf")
                self.assertEqual(digest(pdf), report["sha256"])
                self.check_source(pdf, page, spec["scan"])
        self.assertEqual([name.split("-")[0] for name in self.cases], list(reports))
        self.assertEqual(resolutions, {(200, 200): 2, (300, 300): 12})

    def check_source(self, pdf, page, scan):
        # A searchable layer is allowed. Check for one full-page raster.
        args = ["-f", page, "-l", page, pdf]
        images = subprocess.check_output(["pdfimages", "-list", *args], text=True, timeout=60)
        rows = images.splitlines()[2:]
        self.assertEqual(len(rows), 1)
        fields = rows[0].split()
        self.assertEqual(fields[2], "image")
        self.assertEqual(fields[5:8], ["gray", "1", "1"])
        self.assertEqual([int(fields[i]) for i in (3, 4, 12, 13)], scan)
        info = subprocess.check_output(["pdfinfo", *args], text=True, timeout=60)
        size = re.search(r"size:\s+([0-9.]+) x ([0-9.]+) pts", info)
        self.assertIsNotNone(size)
        for pixels, ppi, points in zip(scan[:2], scan[2:], size.groups(), strict=True):
            self.assertAlmostEqual(pixels * 72 / ppi / float(points), 1, delta=0.01)

    def test_printed_cells(self):
        stats, widths, marks = Counter(), Counter(), Counter()
        for name, case in self.cases.items():
            counts = evaluate(case, {})
            self.assertGreaterEqual(counts["amounts"], 6)
            stats.update(counts)
            self.assertEqual(case["labelColumns"], 1)
            widths[len(case["cells"][0]) - 1] += 1
            self.assertGreaterEqual(len(self.rows(name)), 3)
            for label, *cells in case["cells"][case["headerRows"]:]:
                self.assertTrue(label)
                marks.update(v for v in cells if not amount(v))
                stats["dollars"] += sum("$" in v for v in cells)
        self.assertEqual(marks, {"": 37, "(X)": 1, "(B)": 1})
        self.assertEqual(widths, {2: 5, 3: 4, 4: 2, 5: 2, 6: 1})
        self.assertEqual(sum(len(self.rows(name)) for name in self.cases), 143)
        self.assertEqual((stats["headers"], stats["labels"], stats["dollars"]), (415, 154, 9))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (14, 446, 2))

    def rows(self, name):
        case = self.cases[name]
        return [[value[0] if (value := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_printed_totals_and_changes(self):
        for name, places in (("census073-b", 0), ("census096-a", 1)):
            for current, previous, change in self.rows(name):
                self.assertEqual(round(100 * (current - previous) / previous, places), change)
        for rows in (self.rows("census078-a"), self.rows("census085-a")[:-1]):
            for total, *parts in zip(*rows, strict=True):
                self.assertEqual(sum(parts), total)

        # Values shown in thousands can differ from their rounded breakdowns.
        for column in zip(*self.rows("census091-b"), strict=True):
            for i in range(0, 15, 3):
                self.assertAlmostEqual(column[i], column[i + 1] + column[i + 2], delta=1)
            for i in range(3):
                self.assertAlmostEqual(column[i], column[i + 3] + column[i + 12], delta=1)
                self.assertAlmostEqual(column[i + 3], column[i + 6] + column[i + 9], delta=1)

    def test_income_shares_and_rounding(self):
        for name in ("census089-c", "census100-b"):
            rows = self.rows(name)
            households, _, _, income, _ = rows[0]
            for count, share, mean, billions, income_share in rows:
                self.assertEqual(round(count * mean / 1_000_000, 1), billions)
                self.assertEqual(round(100 * count / households, 1), share)
                self.assertEqual(round(100 * billions / income, 1), income_share)

        # Both discrepancies below are present on paper. Keep the printed values.
        for name, rows, extra, points in (
            ("census079-a", self.rows("census079-a"), 1000, "0"),
            ("census084-a", self.rows("census084-a")[:-1], -1000, "-0.2"),
        ):
            (total, base), *parts = rows
            self.assertEqual(sum(n for n, _ in parts) - total, extra, name)
            self.assertEqual(sum(p for _, p in parts) - base, Decimal(points), name)
            disagreements = [(n, p, round(100 * n / total, 1)) for n, p in parts
                             if round(100 * n / total, 1) != p]
            expected = [] if name == "census079-a" else [(4_035_000, 6, Decimal("6.1"))]
            self.assertEqual(disagreements, expected, name)
        for name in ("census081-c", "census086-a"):
            (total, *_), *parts = self.rows(name)
            for count, _, share, _ in parts:
                self.assertEqual(round(100 * count / total, 1), share)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
