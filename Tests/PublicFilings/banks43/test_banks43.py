"""Offline checks for bank collection 43. Only --download requests PDFs."""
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

GROUP = "banks43-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "ffac33e8dc189682ca5d8598bafc3623b2b5418951a2d987e84f3000532e8cac",
            "order.txt": "1aaec718c68427918a020503fd300f63f49ec0dde12a622954f4975bd89c1581",
            "banks-test.json": "a37b6bb06954d54f1a55076de42256caaa85ea7bcbf49f9bdc635978ae73c60b",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=43)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [2, 3, 5, 6, 12, 15, 17, 18, 20, 21])
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 7)
        for key, report in reports.items():
            name, city, path = order[report["index"]].split()
            self.assertEqual((key, report["url"], report["archiveYear"]), (name, BASE + path, int(key[-4:])))
            self.assertEqual(report["issuer"], "Federal Reserve Bank of " + city.replace("_", " "))
            if not self.sources:
                continue
            pdf = self.sources / f"{key}.pdf"
            if self.download and not pdf.exists():
                fetch(pdf, report)
            check_file(pdf, report)
            for block in ("assets", "earnings"):
                case = f"{key}-{block}"
                spec = self.data["tables"][case]
                check_page(pdf, spec)
                self.check_search_text(case, spec, pdf)

    def check_search_text(self, name, spec, pdf):
        # The archive's search text contains errors. Record disagreements
        # rather than changing the manually verified figures to match.
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if c and re.sub(r"[^0-9]", "", c) not in digits]
        expected = {
            "kc1931-earnings": ["$1,555,083.78"],
            "min1951-assets": ["$366,114,498"],
            "atl1957-assets": ["56,404,000"],
        }
        self.assertEqual(absent, expected.get(name, []), name)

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

    def test_coverage_and_context(self):
        counts = sum((evaluate(case, {}) for case in self.cases.values()), Counter())
        self.assertEqual((counts["images"], counts["amounts"], counts["negatives"]), (20, 221, 0))
        reports = list(self.data["reports"])
        # First visit each district, then fill the remaining slots in candidate order.
        first = {}
        for key in reports:
            first.setdefault(self.data["reports"][key]["issuer"], key)
        order = list(first.values()) + [key for key in reports if key not in first.values()]
        for name, spec in self.data["tables"].items():
            key, block = name.split("-")
            rows, stop = spec["cells"], spec["headerRows"]
            sections = [i for i in range(stop, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections, name)
            self.assertIn(len(rows) - stop - len(sections), range(3, 10))
            title = block == ("assets" if order.index(key) % 2 == 0 else "earnings")
            self.assertEqual(spec["titleIncluded"], title and name != "ny1939-assets", name)
            self.assertEqual(spec["yearRow"], stop - 1)
            self.assertTrue(all(len(row) == 3 for row in rows))
            for row in rows[stop:]:
                if any(row[1:]):
                    for cell in row[1:]:
                        if cell == "None":
                            self.assertEqual((name, row[0]), ("atl1949-earnings", "Industrial loans"))
                        else:
                            self.assertTrue(amount(cell) and not amount(cell)[1], name)
            year = self.data["reports"][key]["archiveYear"]
            years = [str(year), str(year - 1)]
            if key == "kc1931":
                years.reverse()
            self.assertEqual([h[-4:] for h in rows[spec["yearRow"]][1:]], years, name)
            if key.startswith("ny") or key == "atl1957":
                r, c = spec["unitCell"]
                unit = "(In dollars)" if key == "atl1957" else "(In thousands of dollars)"
                self.assertEqual(rows[r][c], unit, name)
            else:
                self.assertIsNone(spec["unitCell"])
            if key.startswith("ny") and block == "earnings":
                r, c = spec["periodCell"]
                self.assertEqual(re.findall(r"[0-9]{4}", rows[r][c]), years, name)
            else:
                self.assertIsNone(spec["periodCell"])
            self.assertEqual(spec["headerSpans"], [f"A{i}:C{i}" for i in range(1, stop)])
            for row in rows[:stop - 1]:
                self.assertTrue(row[0])
                self.assertEqual(row[1:], ["", ""])

    def test_subtotals(self):
        # Half-open ranges refer to the rows containing amounts, ignoring headings.
        subtotals = {
            "ny1951-assets": [(0, 2, 2)],
            "ny1951-earnings": [(1, 3, 0)],
            "bos1955-assets": [(0, 8, 8)],
            "bos1955-earnings": [(0, 4, 4), (5, 7, 4)],
            "atl1949-assets": [(0, 2, 2)],
            "atl1949-earnings": [(0, 5, 5)],
            "kc1931-assets": [(0, 5, 5)],
            "kc1931-earnings": [(0, 6, 6)],
            "dal1959-assets": [(0, 2, 2)],
            "dal1959-earnings": [(0, 3, 3)],
            "min1951-assets": [(0, 2, 2)],
            "min1951-earnings": [(0, 4, 4)],
            "sf1932-assets": [(0, 5, 5)],
            "sf1932-earnings": [(0, 4, 4)],
            "kc1941-assets": [(0, 3, 3)],
            "kc1941-earnings": [(0, 5, 5)],
            "ny1939-assets": [(0, 3, 3)],
            "ny1939-earnings": [(1, 3, 0), (3, 5, 5)],
            "atl1957-assets": [(0, 4, 4), (5, 7, 7)],
            "atl1957-earnings": [(1, 3, 0)],
        }
        self.assertEqual(subtotals.keys(), self.cases.keys())
        zeros = []
        for name, checks in subtotals.items():
            case = self.cases[name]
            values = [row[1:] for row in case["cells"][case["headerRows"]:] if any(row[1:])]
            zeros.extend(name for row in values for cell in row if cell == "0")
            for column in zip(*values, strict=True):
                # Atlanta prints the word None. Omit it from the sum only.
                numbers = [0 if cell == "None" else amount(cell)[0] for cell in column]
                for start, end, result in checks:
                    with self.subTest(case=name, row=result):
                        self.assertEqual(sum(numbers[start:end]), numbers[result])
        self.assertCountEqual(zeros, ["min1951-assets", "min1951-assets"])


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
