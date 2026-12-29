"""Check the bank references offline, with optional audits of the original scans."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from banks34.verify_sources import BASE, check_file, check_page, fetch
from independent import amount, evaluate

GROUP = "banks39-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "ff7e8470d8248eccd2edc0e91a6252843fe30d1b35b11b839d505ee215ca1262",
            "order.txt": "b10221d6e663776b0c6249e28cbaef42e0be9191a08df00aa87b8b86457b3ef3",
            "banks-test.json": "4e91db198d35fc852d7ba77b2d81f19ee764449ad729c9c1cbb3884abc782e75",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        check_distinct(self, self.data, GROUP)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=39)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "banks38" / "order.txt").read_text().splitlines()
        self.assertEqual(order[:5], previous[-5:])
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [2, 4, 5, 6, 7, 9, 10])
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 7)
        for key, report in reports.items():
            name, city, path = order[report["index"]].split()
            self.assertEqual((key, report["url"], report["archiveYear"]), (name, BASE + path, int(key[-4:])))
            self.assertEqual(report["issuer"], "Federal Reserve Bank of " + city.replace("_", " "))
            if self.sources:
                pdf = self.sources / f"{key}.pdf"
                if self.download and not pdf.exists():
                    fetch(pdf, report)
                check_file(pdf, report)
                for name, spec in self.data["tables"].items():
                    if name.startswith(key + "-"):
                        check_page(pdf, spec)
                        # Coarse cross-check against the PDF's existing search layer.
                        # Positions and punctuation still require both visual reads.
                        page = str(spec["page"])
                        text = subprocess.check_output(
                            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"],
                            text=True, timeout=60,
                        )
                        digits = re.sub(r"[^0-9]", "", text)
                        for row in spec["cells"][spec["headerRows"]:]:
                            for cell in row[1:]:
                                if amount(cell):
                                    self.assertIn(re.sub(r"[^0-9]", "", cell), digits, name)

    def test_pages(self):
        pages = set()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            x, y, w, h = spec["crop"]
            self.assertGreaterEqual(min(x, y), 0)
            self.assertGreater(min(w, h, spec["page"]), 0)
            self.assertLessEqual(x + w, spec["native"][0])
            self.assertLessEqual(y + h, spec["native"][1])
            self.assertNotIn("dpi", spec)
        self.assertEqual(Counter(key for key, _ in pages), {key: 2 for key in self.data["reports"]})

    def figures(self, name):
        case = self.cases[name]
        return [[None if c in ("—", "$—") else amount(c)[0] for c in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_coverage(self):
        self.assertEqual(len(self.cases), 14)
        self.assertEqual(sum(evaluate(c, {})["amounts"] for c in self.cases.values()), 211)
        rows = [self.figures(name) for name in self.cases]
        self.assertTrue(all(3 <= len(table) <= 9 for table in rows))
        self.assertEqual(sum(map(len, rows)), 99)
        self.assertEqual(sum(row.count(0) for table in rows for row in table), 3)
        self.assertEqual(sum(row.count(None) for table in rows for row in table), 3)
        self.assertEqual(Counter(len(table[0]) for table in rows), {2: 12, 3: 2})
        self.assertEqual(self.cases["phi1952-assets"]["cells"][3][1:], ["1952", "1951", "1950"])
        self.assertEqual(self.cases["kc1933-earnings"]["cells"][1][1:], ["1932", "1933"])

    def test_subtotals(self):
        # Each tuple specifies the start, exclusive end, and result row of a sum.
        for name, sums in {
            "kc1933-assets": [(0, 5, 5)],
            "kc1933-earnings": [(0, 6, 6)],
            "atl1947-assets": [(0, 2, 2)],
            "atl1947-earnings": [(0, 6, 6)],
            "ric1950-assets": [(0, 2, 2)],
            "ric1950-earnings": [(0, 5, 5)],
            "ny1946-assets": [(0, 2, 2)],
            "ny1946-earnings": [(1, 3, 0), (3, 5, 5), (6, 8, 8)],
            "bos1960-assets": [(0, 8, 8)],
            "bos1960-earnings": [(0, 5, 5), (6, 8, 5)],
            "sf1940-assets": [(0, 3, 3), (4, 6, 6)],
            "sf1940-earnings": [(0, 6, 6)],
            "phi1952-assets": [(0, 2, 2), (4, 7, 7)],
            "phi1952-earnings": [(0, 2, 2), (3, 6, 6), (6, 8, 2)],
        }.items():
            for column in zip(*self.figures(name), strict=True):
                for start, end, total in sums:
                    values = (v for v in column[start:end] if v is not None)
                    self.assertEqual(sum(values), column[total], name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    parser.add_argument("--download", action="store_true")
    args, remainder = parser.parse_known_args()
    if args.download:
        if not args.sources:
            parser.error("--download requires --sources")
        args.sources.mkdir(parents=True, exist_ok=True)
    BankScanTests.prior = args.prior
    BankScanTests.sources = args.sources
    BankScanTests.download = args.download
    unittest.main(argv=[sys.argv[0], *remainder])
