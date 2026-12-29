"""Audit paper collection 39 offline. Add --prior dist/benchmarks for historical comparisons."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate
from scans27.verify_sources import verify

GROUP = "scans39-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        for filename, expected in {
            "selection.md": "c78ca54f7e3e6f74b848c429bfe212c615fc316857314fafb4b829f251233875",
            "order.txt": "70c48657dfb855daf68cfdaeaaa1d22c2dd5fcb7b44d9ce2ac0c659ce24aa91a",
            "reserve.md": "c7ff3d5cc0e574099162284c566eb02b01acb63c0092d73dafeac760c4d89de0",
            "reserve.txt": "26640c461214eee6f561ada5883cb3e717d349dcbb49998b7d7ca4916c09e8ed",
            "alternates.md": "c0472b5947cf2f41179ba281af90028d9f3fa7a0a27478de433919eebe9047aa",
            "alternates.txt": "4683c6f6c88ea975691cabde3eb1a656cd5a2e283f134f582879effb3114f7f8",
            "scans-test.json": "39bf5c22b95311b973d1b9c8d8301a47f620b2dae71f8553d6a3edf89d44bcff",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)
        check_lock(self, self.data, self.cases)
        if self.sources:
            verify(self.sources, GROUP)

    def test_order_and_exclusions(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "scans38/order.txt").read_text().splitlines()
        self.assertEqual(order[:8], previous[154:])
        self.assertEqual(len(order), 191)
        order.extend((HERE / "reserve.txt").read_text().splitlines())
        self.assertEqual(len(order), 312)
        order.extend((HERE / "alternates.txt").read_text().splitlines())
        self.assertEqual(len({entry.split()[0] for entry in order}), 324)
        selected = [1, 20, 22, 62, 99, 107, 166, 202, 213, 276, 316]
        reports = self.data["reports"]
        self.assertEqual([r["index"] + 1 for r in reports.values()], selected)
        for key, report in reports.items():
            identifier, creator = order[report["index"]].split(" ", 1)
            self.assertEqual(identifier.split("-")[1], key)
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_independence(self):
        self.assertEqual(len({r["issuer"].casefold() for r in self.data["reports"].values()}), 11)
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 32)
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=39)

    def test_pages_periods_and_targets(self):
        pages, stats = set(), Counter()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            width, height, xppi, yppi = spec["scan"]
            self.assertEqual((xppi, yppi, spec["dpi"]), (200, 200, 160))
            x, y, w, h = spec["crop"]
            self.assertGreater(min(x, y, w, h, spec["page"]), 0)
            self.assertLessEqual((x + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((y + h) * yppi, height * spec["dpi"])
            case = self.cases[name]
            year = self.data["reports"][key]["archiveYear"]
            columns = case["labelColumns"]
            headers = [r[columns:] for r in case["cells"][:case["headerRows"]]]
            years = [str(year - j) for j in range(len(headers[0]))]
            if key == "639934":  # L.K. Resources' printed fiscal year differs from the catalogue.
                years = ["1984", "1983"]
            elif key == "631081":
                years = ["1980", "1981"]
            elif key == "635248":
                ending = "Dec. 31, 1956"
                if name == "635248-income":
                    ending = "10 months 1956"
                    self.assertIn("DECEMBER 31, 1957", case["cells"][1][0])
                years = [""] * (len(years) - 1) + ["Comparative figures " + ending]
            elif name == "632965-income":
                years = ["1987", "1986", "1985", "", ""]
                self.assertEqual(headers[-1][2:], [
                    "Continuing Operations", "Net Gain on Sale of Discontinued Operations", "Total",
                ])
            self.assertIn(years, headers, name)
            stats.update(evaluate(case, {}))
        expected = {key: 3 for key in self.data["reports"]}
        expected["632965"] = 2
        self.assertEqual(Counter(k for k, _ in pages), expected)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (32, 490, 11))

    def test_units_and_coverage(self):
        thousands = {"639200", "638879", "633833", "638472", "632965"}
        rows = dashes = 0
        for name, case in self.cases.items():
            headers = case["cells"][:case["headerRows"]]
            caption = " ".join(cell for row in headers for cell in row).lower()
            key = name.split("-")[0]
            named = key in thousands and name != "639200-liabilities"
            self.assertEqual("thousands" in caption, named, name)
            abbreviated = key in {"636265", "635303"} and name != "635303-liabilities"
            self.assertEqual("$000’s" in caption, abbreviated, name)
            for row in case["cells"][case["headerRows"]:]:
                figures = row[case["labelColumns"]:]
                if any(amount(cell) for cell in figures):
                    rows += 1
                dashes += figures.count("—")
        self.assertEqual((rows, dashes), (235, 19))

    def test_printed_totals(self):
        # Each tuple names the output row followed by its signed inputs,
        # counting period rows from one. Empty slots and dashes count as
        # zero for these arithmetic checks and retain their printed form.
        equations = {
            (7, 2, 3, 4, 5, 6): ["639200-income"],
            (8, 1, -7): ["639200-income"],
            (4, 1, 2, 3): ["639200-assets", "639934-assets", "635248-liabilities",
                           "631081-securities", "635303-retained"],
            (9, 4, 5, 6, 7, 8): ["639200-assets", "639934-income"],
            (3, 1, 2): ["639934-income", "639934-funds", "635248-income", "631081-assets",
                        "638879-retained", "635303-liabilities", "632965-income"],
            (9, 3, 4, 5, 6, 7, 8): ["639934-funds"],
            (3, 1, -2): ["638879-income", "636265-income"],
            (9, 5, 6, 7, 8): ["638879-income", "632965-assets"],
            (10, 3, -4, -9): ["638879-income"],
            (6, 1, 2, 3, 4, 5): ["638879-assets", "633833-assets", "638472-funds", "631081-other",
                                 "638472-assets"],
            (8, 6, 7): ["638879-assets", "631850-income", "636265-assets"],
            (8, 5, 6, 7): ["636265-income", "631081-assets"],
            (9, 4, 8): ["636265-income"],
            (10, 3, -9): ["636265-income"],
            (5, 1, 2, 3, 4): ["636265-funds", "633833-income", "635248-assets", "639200-liabilities",
                              "636265-assets", "633833-funds", "631850-liabilities", "632965-assets"],
            (10, 5, 6, 7, 8, 9): ["636265-funds"],
            (9, 6, 7, 8): ["633833-assets", "638472-assets", "632965-income"],
            (5, 2, 3, 4): ["631850-income", "635303-income"],
            (6, 1, -5): ["631850-income", "635303-income"],
            (8, 1, 2, 3, 4, 5, 6, 7): ["631850-assets"],
            (6, 4, 5): ["635248-income"],
            (7, 3, -6): ["635248-income"],
            (9, 2, 3, 4, 5, 6, 7, 8): ["638472-income"],
            (6, 4, -5): ["635303-retained"],
            (7, 4, 5, 6): ["635303-liabilities"],
            (5, 3, -4): ["632965-income"],
            (10, 5, -9): ["632965-income"],
            (12, 10, 11): ["632965-income"],
        }
        by_period = {name: self.period_rows(name) for name in self.cases}
        checked = set()
        for (result, *inputs), names in equations.items():
            for name in names:
                checked.add(name)
                for values in zip(*by_period[name], strict=True):
                    total = sum(values[abs(j) - 1] * (1 if j > 0 else -1) for j in inputs)
                    self.assertEqual(values[result - 1], total, (name, result))
        self.assertEqual(checked, set(self.cases))

    def period_rows(self, name):
        case = self.cases[name]
        rows = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
        amounts = [[0 if c in ("", "—") else amount(c)[0] for c in r] for r in rows if any(r)]
        if name.startswith("635248-"):
            # Gunnar staggers current amounts across adjacent columns. Check the
            # debenture detail first, then use its net balance in current liabilities.
            if name == "635248-liabilities":
                self.assertEqual(amounts[2][0] - amounts[3][0], amounts[3][1])
            return [[r[-3] + r[-2], r[-1]] for r in amounts if any(r[-3:])]
        if name == "632965-income":
            for row in amounts:
                self.assertEqual(row[2] + row[3], row[4])
        return amounts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
