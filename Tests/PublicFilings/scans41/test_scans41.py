"""Audit the scan pilot offline. Add --sources and --prior for external files."""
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

GROUP = "scans41-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        self.assertEqual(digest(HERE / "selection.md"),
                         "08eb2fbfd1e329535e8921a3c53e18b277aeaa6857cda600a0b1f98624226bc2")
        self.assertEqual(digest(MANIFESTS[GROUP]),
                         "4a4efcf792394ec021675cff851ff20db1255c5c9483757a8d91c8adc9c8bfbf")
        self.assertEqual(digest(HERE / "reserve.md"),
                         "804a2f4f698f0b8de61a43171673edfea98254011ce9cb3192c77ef02d54cb09")
        check_lock(self, self.data, self.cases)

    def test_independence(self):
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 8)
        prior_list = HERE.parent / "scans39" / "order.txt"
        screened = prior_list.read_text().splitlines() + prior_list.with_name("reserve.txt").read_text().splitlines()
        for key, line in zip(self.data["reports"], [260, 266, 113], strict=True):
            identifier, creator = screened[line - 1].split(" ", 1)
            report = self.data["reports"][key]
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=41)

    def test_pages_and_scans(self):
        pages = set()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            width, height, xppi, yppi = spec["scan"]
            x, y, w, h = spec["crop"]
            self.assertGreater(min(x, y, w, h, spec["page"]), 0)
            self.assertLessEqual((x + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((y + h) * yppi, height * spec["dpi"])
        self.assertEqual(Counter(k for k, _ in pages), {"630110": 3, "636803": 3, "635331": 2})
        if self.sources:
            verify(self.sources, GROUP)

    def test_periods_and_targets(self):
        stats = Counter()
        for name, case in self.cases.items():
            first = case["labelColumns"]
            key = name.split("-")[0]
            self.assertEqual(first, 2 if key == "635331" else 1)
            headers = case["cells"][:case["headerRows"]]
            dates = [str(self.data["reports"][key]["archiveYear"] - j)
                     for j in range(len(headers[0]) - first)]
            self.assertIn(dates, [row[first:] for row in headers], name)
            caption = " ".join(cell for row in headers for cell in row)
            self.assertEqual("thousands" in caption, key == "636803", name)
            self.assertEqual("Canadian dollars" in caption, key == "630110", name)
            stats.update(evaluate(case, {}))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (8, 109, 2))

    def test_printed_totals(self):
        # One-based numeric rows. Treat dashes as zero only in these equations.
        equations = {
            "630110-assets": [(4, 1, 2, 3)],
            "630110-income": [(5, 1, 2, 3, 4)],
            "630110-funds": [(4, 1, 2, 3), (6, 4, 5)],
            "636803-assets": [(7, 1, 2, 3, 4, 5, 6)],
            "636803-liabilities": [(7, 1, 2, 3, 4, 5, 6)],
            "636803-income": [(3, 1, 2)],
            "635331-assets": [(8, 1, 2, 3, 4, 5, 6, 7)],
            "635331-income": [(5, 2, 3, 4), (6, 1, -5), (9, 7, 8), (10, 6, -9), (12, 10, -11)],
        }
        self.assertEqual(set(self.cases), set(equations))
        count = 0
        for name, case in self.cases.items():
            rows = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
            values = [[0 if c == "—" else amount(c)[0] for c in r] for r in rows if any(r)]
            for column in zip(*values, strict=True):
                for result, *inputs in equations[name]:
                    total = sum(column[abs(i) - 1] * (1 if i > 0 else -1) for i in inputs)
                    self.assertEqual(total, column[result - 1], (name, result))
                    count += 1
        self.assertEqual(count, 30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
