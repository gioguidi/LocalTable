"""Offline checks for bank collection 45. Only --download requests PDFs."""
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

GROUP = "banks45-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "b61c5db803564fe67d23d70cb4f574a04ecc5f81e3f6cff1e0c0687b4682ada2",
            "order.txt": "0c9061f626caa627d348c061f8b05c96a5ebbda4bc618267772a824570dcdc61",
            "banks-test.json": "53c71cd9935b92a67ce5a06807eeea50e4ec9261babbfe9ecdf9fa25c09e1afc",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=45)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_repeated_comparatives(self):
        # Treat both pages from one report as a single unit.
        def figures(case):
            return {v[0] for row in case["cells"][case["headerRows"]:]
                    for cell in row[1:] if (v := amount(cell)) and v[0]}

        used = set()
        previous = {}
        for collection in range(34, 45):
            prior = json.loads(MANIFESTS[f"banks{collection}-test"].read_text())
            for name, spec in prior["tables"].items():
                report = name.split("-")[0]
                previous[name] = figures(spec)
                header = str(spec["cells"][:spec["headerRows"]])
                years = re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", header)
                used.update((report[:-4], year) for year in years or [report[-4:]])
        for report in self.data["reports"]:
            spec = self.data["tables"][report + "-assets"]
            columns = spec["cells"][spec["yearRow"]][1:]
            current = {(report[:-4], column[-4:]) for column in columns}
            self.assertFalse(used & current, report)
            used.update(current)
            for block in ("assets", "earnings"):
                case = report + "-" + block
                values = figures(self.cases[case])
                for name, old in previous.items():
                    if name.split("-")[0][:-4] == report[:-4]:
                        self.assertLess(len(values & old), 3, (case, name))
                previous[case] = values

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()],
                         [0, 1, 2, 3, 4, 5, 7, 8])
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 6)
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
                if key == "kc1946":
                    # Kansas City leaves a margin to the right of its scan on a letter page.
                    # It has no search text. A second reader checked both pages.
                    page = str(spec["page"])
                    output = subprocess.check_output(
                        ["pdfimages", "-list", "-f", page, "-l", page, pdf], text=True, timeout=60,
                    )
                    image, = output.splitlines()[2:]
                    fields = image.split()
                    self.assertEqual(fields[:3], [page, "0", "image"])
                    self.assertEqual(list(map(int, fields[3:5])), spec["native"])
                    self.assertEqual(list(map(int, fields[12:14])), spec["ppi"])
                else:
                    check_page(pdf, spec)
                    self.check_search_text(case, spec, pdf)

    def check_search_text(self, name, spec, pdf):
        # Preserve the printed figures when archive text disagrees.
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if amount(c) and re.sub(r"[^0-9]", "", c) not in digits]
        expected = {
            "atl1964-assets": ["$729,636,633", "25,447,968", "$5,430,000"],
            "atl1966-assets": ["$661,489,930", "$852,095,367", "$15,719,000"],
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
        self.assertEqual((counts["images"], counts["amounts"], counts["negatives"]), (16, 226, 0))
        reports = list(self.data["reports"])
        exceptions = {"ny1962-earnings": True, "ny1964-earnings": True}
        other = Counter()
        zeros = 0
        for name, spec in self.data["tables"].items():
            key, block = name.split("-")
            rows, stop = spec["cells"], spec["headerRows"]
            sections = [i for i in range(stop, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections, name)
            self.assertIn(len(rows) - stop - len(sections), range(5, 10))
            title = block == ("assets" if reports.index(key) % 2 == 0 else "earnings")
            self.assertEqual(spec["titleIncluded"], exceptions.get(name, title), name)
            self.assertEqual(spec["yearRow"], stop - 1)
            self.assertTrue(all(len(row) == 3 for row in rows))
            for row in rows[stop:]:
                if any(row[1:]):
                    zeros += row[1:].count("0")
                    other.update(cell for cell in row[1:] if not amount(cell))
            year = self.data["reports"][key]["archiveYear"]
            years = [str(year), str(year - 1)]
            self.assertEqual([h[-4:] for h in rows[spec["yearRow"]][1:]], years, name)
            if key.startswith("ny"):
                r, c = spec["unitCell"]
                self.assertIn("(In thousands of dollars)", rows[r][c], name)
            else:
                self.assertIsNone(spec["unitCell"])
            if block == "earnings" and key.startswith("ny"):
                r, c = spec["periodCell"]
                self.assertEqual(re.findall(r"[0-9]{4}", rows[r][c]), years, name)
            else:
                self.assertIsNone(spec["periodCell"])
            self.assertEqual(spec["headerSpans"], [f"A{i}:C{i}" for i in range(1, stop)])
            for row in rows[:stop - 1]:
                self.assertTrue(row[0])
                self.assertEqual(row[1:], ["", ""])
        self.assertEqual(zeros, 2)
        self.assertEqual(other, {"—": 1, "": 1, "$": 2})

    def test_subtotals(self):
        # Each tuple gives the result row followed by the rows to add.
        # Count only rows with figures, starting at zero. Negative indices subtract.
        ny = ([(4, 0, 1, 2, 3), (8, 5, 6, 7)], [(2, 0, -1), (5, 3, 4), (7, 5, -6), (8, 2, 7)])
        atl = ([(4, 0, 1, 2, 3), (7, 5, 6)], [(2, 0, -1), (5, 3, 4)])
        earnings = [(5, 0, 1, 2, 3, 4)]
        layouts = {
            "ny": ny,
            "atl": atl,
            "ric": ([(3, 0, 1, 2), (6, 4, 5)], earnings),
            "kc": ([(3, 0, 1, 2), (7, 4, 5, 6)], earnings),
            "dal": ([(2, 0, 1)], [(4, 0, 1, 2, 3)]),
            "sf": ([(2, 0, 1), (6, 4, 5)], earnings),
        }
        subtotals = {f"{key}-{block}": checks for key in self.data["reports"]
                     for block, checks in zip(("assets", "earnings"), layouts[key[:-4]], strict=True)}
        self.assertEqual(subtotals.keys(), self.cases.keys())
        self.assertEqual(2 * sum(map(len, subtotals.values())), 62)
        for name, checks in subtotals.items():
            case = self.cases[name]
            values = [row[1:] for row in case["cells"][case["headerRows"]:] if any(row[1:])]
            for col, column in enumerate(zip(*values, strict=True)):
                # Treat a blank, a dash, and bare currency symbols as zero only in these checks.
                numbers = [value[0] if (value := amount(cell)) else 0 for cell in column]
                for result, *terms in checks:
                    with self.subTest(case=name, row=result, column=col):
                        total = sum(numbers[i] if i >= 0 else -numbers[-i] for i in terms)
                        self.assertEqual(total, numbers[result])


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
