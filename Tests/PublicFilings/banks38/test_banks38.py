"""Check the bank references offline, with optional audits of the original scans."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from banks34.verify_sources import BASE, check_file, check_page, fetch
from independent import amount, evaluate

GROUP = "banks38-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "21241ad36e0c6937cff23dc5b509efb8de3af8989e51d8365081cc0c1e0e9e2f",
            "order.txt": "21f989603c093ccb6f462cc96317dacbb29182496e23c961db9581df40ede615",
            "banks-test.json": "4045c993114bb731265fdb2cc805f818b5932ab885cc0b401059b7694971af7a",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        check_distinct(self, self.data, GROUP)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=38)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "banks37" / "order.txt").read_text().splitlines()
        self.assertEqual(order[:4], previous[-4:])
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [0, 2, 3, 6, 7, 9, 10])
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
        return [[amount(c)[0] if c else None for c in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_coverage(self):
        self.assertEqual(len(self.cases), 14)
        self.assertEqual(sum(evaluate(c, {})["amounts"] for c in self.cases.values()), 234)
        rows = [self.figures(name) for name in self.cases]
        self.assertTrue(all(3 <= len(table) <= 9 for table in rows))
        self.assertEqual(sum(map(len, rows)), 103)
        self.assertEqual(sum(row.count(0) for table in rows for row in table), 6)
        self.assertEqual(Counter(len(table[0]) for table in rows), {2: 10, 3: 4})
        self.assertEqual(self.cases["phi1948-assets"]["cells"][3][1:], ["1946", "1947", "1948"])
        self.assertEqual(self.cases["min1933-earnings"]["cells"][2][1:], ["1933", "1932", "1931"])

    def test_subtotals(self):
        # Each tuple specifies the start, exclusive end, and result row of a sum.
        for name, sums in {
            "phi1948-assets": [(0, 2, 2)],
            "phi1948-earnings": [(0, 2, 2), (3, 6, 6)],
            "atl1960-assets": [(0, 4, 4), (5, 7, 7)],
            "atl1960-earnings": [(1, 3, 0), (3, 6, 6), (7, 9, 6)],
            "min1933-assets": [(0, 2, 2), (2, 5, 5), (5, 7, 7)],
            "min1933-earnings": [(0, 5, 5), (6, 8, 5)],
            "ny1953-assets": [(0, 3, 3), (4, 6, 6)],
            "ny1953-earnings": [(1, 3, 0), (3, 5, 5)],
            "bos1963-earnings": [(0, 5, 5), (6, 8, 5)],
            "ric1958-assets": [(0, 2, 2)],
            "ric1958-earnings": [(0, 3, 3), (4, 7, 7), (7, 9, 3)],
            "sf1947-assets": [(0, 2, 2), (4, 6, 6)],
            "sf1947-earnings": [(0, 5, 5)],
        }.items():
            for column in zip(*self.figures(name), strict=True):
                for start, end, total in sums:
                    self.assertEqual(sum(column[start:end]), column[total], name)
        for column in zip(*self.figures("ny1953-earnings"), strict=True):
            self.assertEqual(column[2] + column[5], column[6])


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
