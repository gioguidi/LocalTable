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

GROUP = "banks37-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "3f26d4b0dfcbc84cd4050c5510eea259e3deb614e2700f59a63c2f54e4550777",
            "order.txt": "2184eab3274985db307a4d6290374da5d3db3ace2b90a0b954f8431602753112",
            "banks-test.json": "bb7fe83eea4708645d0d58f409f19531f3e254088e4c0b946ddf32462b415e8e",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        check_distinct(self, self.data, GROUP)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=37)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "banks36" / "order.txt").read_text().splitlines()
        self.assertEqual(order[:2], previous[-2:])
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [1, 2, 4, 5, 7, 8, 9])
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
        self.assertEqual(sum(evaluate(c, {})["amounts"] for c in self.cases.values()), 190)
        rows = [self.figures(name) for name in self.cases]
        self.assertTrue(all(3 <= len(table) <= 9 for table in rows))
        self.assertEqual(sum(map(len, rows)), 99)
        self.assertEqual(sum(row.count(0) for table in rows for row in table), 10)
        self.assertIsNone(self.figures("ric1946-assets")[-1][0])
        for name in ("bos1949-assets", "bos1949-earnings"):
            self.assertEqual(self.cases[name]["cells"][2][1:], ["December 31, 1948", "December 31, 1947"])

    def test_subtotals(self):
        for name, sums in {
            "stl1961-assets": [(0, 7, 7)],
            "stl1961-volume": [(1, 5, 0)],
            "atl1935-income": [(1, 6, 6), (1, 6, 0)],
            "ny1942-assets": [(0, 3, 3), (4, 6, 6)],
            "ny1942-earnings": [(1, 3, 0), (3, 5, 5)],
            "sf1951-assets": [(0, 2, 2), (4, 6, 6)],
            "sf1951-earnings": [(0, 5, 5)],
            "ric1946-assets": [(0, 2, 2)],
            "ric1946-earnings": [(0, 5, 5)],
            "bos1949-assets": [(0, 3, 3), (3, 5, 5), (6, 8, 8)],
            "bos1949-earnings": [(0, 7, 7)],
            "chi1949-assets": [(0, 3, 3), (4, 5, 5), (5, 7, 7)],
            "chi1949-earnings": [(1, 4, 4), (4, 6, 0)],
        }.items():
            for column in zip(*self.figures(name), strict=True):
                for start, end, total in sums:
                    self.assertEqual(sum(column[start:end]), column[total], name)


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
