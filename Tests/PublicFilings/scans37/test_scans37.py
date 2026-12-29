"""Audit paper collection 37 offline. Add --prior dist/benchmarks for historical comparisons."""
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

GROUP = "scans37-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        for filename, expected in {
            "selection.md": "55fbcd960cbf0a7cec594e9115623a088cab4cc0ac9426aa47c7ee648d3eaf15",
            "order.txt": "19c8f9a0bb600d5db5a0f819ce3c37d16a3687fade66dafc01b29fa577988238",
            "scans-test.json": "2873b9c3bbe4865a0c9e7d981804a0aaebbb51291982dd1d289f244f131e1864",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)
        check_lock(self, self.data, self.cases)
        if self.sources:
            verify(self.sources, GROUP)

    def test_order_and_exclusions(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "scans36/order.txt").read_text().splitlines()
        self.assertEqual(order, previous[50:])
        self.assertEqual(len({entry.split()[0] for entry in order}), 90)
        excluded = {1, 2, 3, 5, 6, 9, 10, 13, 15, 17, 19, 22, 24, 26, 29, 30, 31, 32, 34, 35, 36}
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [i for i in range(37) if i + 1 not in excluded])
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
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=37)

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
            years = [str(year - j) for j in range(len(case["cells"][0]) - case["labelColumns"])]
            self.assertIn(years, [r[case["labelColumns"]:] for r in case["cells"][:case["headerRows"]]], name)
            stats.update(evaluate(case, {}))
        self.assertEqual(Counter(k for k, _ in pages), {key: 2 for key in self.data["reports"]})
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (32, 513, 21))

    def test_units_and_coverage(self):
        rows = dashes = 0
        for name, case in self.cases.items():
            headers = case["cells"][:case["headerRows"]]
            caption = " ".join(cell for row in headers for cell in row).lower()
            key = name.split("-")[0]
            self.assertEqual("thousands" in caption, key in {"636806", "633799", "633230", "638248"}, name)
            self.assertEqual("united states currency" in caption, key == "633988", name)
            for row in case["cells"][case["headerRows"]:]:
                figures = row[case["labelColumns"]:]
                if any(amount(cell) for cell in figures):
                    rows += 1
                dashes += figures.count("—")
        self.assertEqual((rows, dashes), (259, 14))

    def test_printed_totals(self):
        # Each tuple names the output row followed by its signed inputs,
        # counting only numeric rows starting at one. Empty slots count as
        # zero for these arithmetic checks and retain their printed form.
        equations = {
            (4, 1, 2, 3): ["637473-income", "631836-income", "634304-income", "634304-assets",
                           "640386-income", "633799-assets"],
            (3, 1, 2): ["637473-assets", "633988-income", "636806-income", "633799-income"],
            (3, 1, -2): ["636285-income", "633230-income", "639850-income", "638248-income"],
            (5, 1, 2, 3, 4): ["637730-assets", "636806-assets", "635975-assets", "636285-assets", "638248-assets"],
            (6, 1, 2, 3, 4, 5): ["637008-assets", "634748-assets"],
            (7, 1, 2, 3, 4, 5, 6): ["633988-changes", "640386-assets", "633230-assets"],
            (8, 1, 2, 3, 4, 5, 6, 7): ["639850-assets"],
            (9, 1, 2, 3, 4, 5, 6, 7, 8): ["631836-assets"],
            (10, 3, 4, 5, 6, 7, 8, 9): ["637473-assets"],
            (8, 5, 6, 7): ["637473-income", "631836-income", "640386-income", "638248-income"],
            (9, 4, -8): ["637473-income", "631836-income", "640386-income"],
            (8, 4, 5, 6, 7): ["633988-income", "633799-income"],
            (9, 3, -8): ["633988-income", "633799-income"],
            (9, 2, 3, 4, 5, 6, 7, 8): ["637730-income"],
            (10, 1, -9): ["637730-income"],
            (9, 4, 5, 6, 7, 8): ["636806-income"],
            (11, 5, 6, 7, 8, 9, 10): ["634304-income"],
            (12, 4, -11): ["634304-income"],
            (7, 5, 6): ["634304-assets"],
            (5, 2, 3, 4): ["637008-income"],
            (6, 1, -5): ["637008-income"],
            (10, 7, 8, 9): ["637008-income", "636670-assets"],
            (8, 2, 3, 4, 5, 6, 7): ["635975-income"],
            (9, 1, -8): ["635975-income"],
            (4, 2, 3): ["636670-income", "634748-income"],
            (5, 1, -4): ["636670-income", "634748-income"],
            (7, 5, -6): ["636670-income", "633799-assets"],
            (6, 2, 3, 4, 5): ["636670-assets"],
            (7, 4, 5, 6): ["636285-income", "633230-income"],
            (8, 3, -7): ["636285-income", "633230-income"],
            (10, 4, 7, 8, 9): ["633799-assets"],
            (11, 7, 8, 9, 10): ["634748-income"],
            (12, 6, 11): ["634748-income"],
            (9, 6, 7, 8): ["639850-income"],
            (5, 3, 4): ["638248-income"],
        }
        seen = set()
        for (result, *inputs), names in equations.items():
            for name in names:
                seen.add(name)
                case = self.cases[name]
                rows = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
                for col in zip(*(r for r in rows if any(r)), strict=True):
                    values = [0 if cell in ("", "—") else amount(cell)[0] for cell in col]
                    total = sum(values[abs(j) - 1] * (1 if j > 0 else -1) for j in inputs)
                    self.assertEqual(values[result - 1], total, (name, result))
        self.assertEqual(seen, set(self.cases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
