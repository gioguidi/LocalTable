"""Audit paper collection 38 offline. Add --prior dist/benchmarks for historical comparisons."""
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

GROUP = "scans38-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        for filename, expected in {
            "selection.md": "77d1c5e102cda36c3a18fa2895e234d481367da6b7b295d7f59e9d7c24a62e56",
            "order.txt": "520f976fb996191eaaa770e5c84bcd67d8a83f1adf5df883f7633d6e47cf91d6",
            "scans-test.json": "557560136a0e0919bd644d7811d6a6f9892296754ba59098ebbda4e8186ccccd",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)
        check_lock(self, self.data, self.cases)
        if self.sources:
            verify(self.sources, GROUP)

    def test_order_and_exclusions(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "scans37/order.txt").read_text().splitlines()
        self.assertEqual(order[:53], previous[37:])
        self.assertEqual(len({entry.split()[0] for entry in order}), 162)
        selected = [9, 14, 17, 21, 22, 24, 27, 38, 44, 55, 70, 99, 139, 145, 150, 154]
        reports = self.data["reports"]
        self.assertEqual([r["index"] + 1 for r in reports.values()], selected)
        for key, report in reports.items():
            identifier, creator = order[report["index"]].split(" ", 1)
            self.assertEqual(identifier.split("-")[1], key)
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_independence(self):
        self.assertEqual(len({r["issuer"].casefold() for r in self.data["reports"].values()}), 16)
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 32)
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=38)

    def test_pages_periods_and_targets(self):
        pages, stats = set(), Counter()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            width, height, xppi, yppi = spec["scan"]
            self.assertEqual((xppi, yppi, spec["dpi"]), (200, 200, 160))
            if key == "630624":  # Chrysler pages render upright with the PDF's 90-degree rotation.
                width, height = height, width
            x, y, w, h = spec["crop"]
            self.assertGreater(min(x, y, w, h, spec["page"]), 0)
            self.assertLessEqual((x + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((y + h) * yppi, height * spec["dpi"])
            case = self.cases[name]
            year = self.data["reports"][key]["archiveYear"]
            columns = case["labelColumns"]
            headers = [r[columns:] for r in case["cells"][:case["headerRows"]]]
            years = [str(year - j) for j in range(len(headers[0]))]
            if name == "633754-assets":
                self.assertEqual([r[0] for r in headers[1:]], ["Pro-forma", "1985", "(Note 1(h))", "(unaudited)"])
                years = ["(Note 1(h))", "1985", "1984"]
            self.assertIn(years, headers, name)
            stats.update(evaluate(case, {}))
        self.assertEqual(Counter(k for k, _ in pages), {key: 2 for key in self.data["reports"]})
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (32, 532, 8))

    def test_units_and_coverage(self):
        thousands = {"639250", "631381", "639271", "635725", "633212", "638705", "638221", "640250"}
        rows = dashes = 0
        for name, case in self.cases.items():
            headers = case["cells"][:case["headerRows"]]
            caption = " ".join(cell for row in headers for cell in row).lower()
            key = name.split("-")[0]
            self.assertEqual("thousands" in caption, key in thousands, name)
            self.assertEqual("millions" in caption, key == "630624", name)
            self.assertEqual("$’000" in caption, key == "634758", name)
            self.assertEqual("$000’s" in caption, key == "633754", name)
            for row in case["cells"][case["headerRows"]:]:
                figures = row[case["labelColumns"]:]
                if any(amount(cell) for cell in figures):
                    rows += 1
                dashes += figures.count("—")
        self.assertEqual((rows, dashes), (263, 6))
        # Intermetco prints losses in square brackets. The scorer expects parentheses.
        values = [value for row in self.cases["635725-income"]["cells"][3:] for value in row[1:]]
        self.assertEqual([v for v in values if "(" in v], ["(554)", "(3,936)", "(1,573)", "$(2,363)"])

    def test_printed_totals(self):
        # Each tuple names the output row followed by its signed inputs,
        # counting only numeric rows starting at one. Empty slots count as
        # zero for these arithmetic checks and retain their printed form.
        equations = {
            (3, 1, -2): ["638012-income", "631381-assets", "639271-income", "633212-income",
                         "634758-assets", "638221-income"],
            (5, 3, -4): ["638012-income"],
            (5, 1, 2, 3, 4): ["638012-assets", "635725-assets", "630349-income", "633754-assets", "638705-income"],
            (8, 6, 7): ["638012-assets", "639250-income"],
            (5, 2, 3, 4): ["639250-income"],
            (6, 1, -5): ["639250-income"],
            (9, 1, 2, 3, 4, 5, 6, 7, 8): ["639250-assets", "630624-assets"],
            (3, 1, 2): ["630401-income", "631381-income", "637230-income", "630349-retained"],
            (9, 4, 5, 6, 7, 8): ["630401-income", "631381-income", "638221-assets"],
            (10, 3, -9): ["630401-income", "631381-income"],
            (7, 1, 2, 3, 4, 5, 6): ["630401-assets"],
            (6, 4, 5): ["631381-assets", "639271-income", "637230-income", "633212-income",
                        "634758-income", "630349-retained", "638221-income"],
            (8, 2, 3, 4, 5, 6, 7): ["630624-income"],
            (9, 1, -8): ["630624-income"],
            (11, 9, -10): ["630624-income", "633212-income"],
            (7, 3, -6): ["639271-income", "637230-income", "633212-income", "630349-retained"],
            (8, 1, 2, 3, 4, 5, 6, 7): ["639271-assets", "637230-assets"],
            (4, 2, 3): ["635725-income", "633450-income"],
            (10, 4, -5, -6, -7, -8, -9): ["635725-income"],
            (12, 10, -11): ["635725-income"],
            (8, 5, 6, 7): ["635725-assets", "638705-assets"],
            (9, 7, -8): ["633212-income", "633212-assets", "633450-income"],
            (6, 1, 2, 3, 4, 5): ["633212-assets", "640250-assets"],
            (4, 1, 2, 3): ["634758-income", "638705-assets", "638221-assets"],
            (8, 6, -7): ["634758-income", "638221-income"],
            (5, 3, 4): ["634758-assets"],
            (10, 6, 7, 8, 9): ["634758-assets", "640250-assets"],
            (7, 4, 5, 6): ["633754-income"],
            (8, 3, -7): ["633754-income"],
            (9, 6, 7, 8): ["638705-income"],
            (5, 1, -4): ["633450-income"],
            (7, 5, -6): ["633450-income"],
            (6, 2, 3, 4, 5): ["633450-assets", "640250-income"],
            (9, 3, -8): ["638221-income"],
            (7, 1, -6): ["640250-income"],
        }
        seen, discrepancies = set(), {}
        for (result, *inputs), names in equations.items():
            for name in names:
                seen.add(name)
                case = self.cases[name]
                rows = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
                for i, col in enumerate(zip(*(r for r in rows if any(r)), strict=True)):
                    values = [0 if cell in ("", "—") else amount(cell)[0] for cell in col]
                    total = sum(values[abs(j) - 1] * (1 if j > 0 else -1) for j in inputs)
                    if values[result - 1] != total:
                        discrepancies[name, result, i] = (values[result - 1], total)
        self.assertEqual(seen, set(self.cases))
        # Preserve these two verified printed values, even where addition disagrees.
        self.assertEqual(discrepancies, {
            ("639250-income", 5, 0): (24606, 24626),
            ("630349-retained", 7, 0): (593178, 583178),
        })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
