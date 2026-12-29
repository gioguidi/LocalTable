"""Audit the scan pilot offline. Add --sources and --prior for external files."""
import argparse
from collections import Counter, defaultdict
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

GROUP = "scans43-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        self.assertEqual(digest(HERE / "selection.md"),
                         "c8f01f0ce55e8bf94a2eb5b7504bbcc697441c9fbf38b3b08663c1e9ce33ba41")
        self.assertEqual(digest(HERE / "order.txt"),
                         "20fe62e678e38ad2ffe062d76710beca5ec538beaf981e45849f961baf98ed7b")
        self.assertEqual(digest(MANIFESTS[GROUP]),
                         "5044dd3442ebc39afe66c4208638ae7de6e1575bc7e38b0d7afac12eeac0bab9")
        check_lock(self, self.data, self.cases)

    def test_independence(self):
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 20)
        order = (HERE / "order.txt").read_text().splitlines()
        for key, report in self.data["reports"].items():
            identifier, creator = order[report["index"]].split(" ", 1)
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=43)

    def test_pages_and_scans(self):
        pages = defaultdict(list)
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            page = pages[key, spec["page"]]
            width, height, xppi, yppi = spec["scan"]
            x, y, w, h = spec["crop"]
            self.assertGreater(min(x, y, w, h, spec["page"]), 0)
            self.assertLessEqual((x + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((y + h) * yppi, height * spec["dpi"])
            for x0, y0, w0, h0 in page:
                self.assertTrue(x + w <= x0 or x0 + w <= x or y + h <= y0 or y0 + h0 <= y, name)
            page.append(spec["crop"])
        self.assertEqual(Counter(k for k, _ in pages),
                         {"634176": 2, "634814": 4, "635802": 3, "634245": 4, "637701": 4})
        if self.sources:
            verify(self.sources, GROUP)

    def test_periods_and_targets(self):
        stats = Counter()
        for name, case in self.cases.items():
            key = name.split("-")[0]
            labels = case["labelColumns"]
            self.assertEqual(labels, 2 if key == "634245" or name == "634176-income" else 1)
            headers = case["cells"][:case["headerRows"]]
            three = key == "634176" or key == "637701" and name != "637701-assets"
            years = [str(self.data["reports"][key]["archiveYear"] - j)
                     for j in range(3 if three else 2)]
            self.assertIn(years, [row[labels:] for row in headers], name)
            for row in case["cells"]:
                self.assertEqual(len(row), labels + len(years), name)
            caption = " ".join(cell for row in headers for cell in row)
            self.assertEqual("millions" in caption,
                             key in {"634814", "635802"} and name != "634814-interest", name)
            self.assertEqual("thousands" in caption, key == "637701" or
                             name in {"634245-assets", "634245-funds"}, name)
            for row in case["cells"][case["headerRows"]:]:
                if any(row[labels:]):
                    stats["numberRows"] += 1
                    stats["printedDashes"] += row[labels:].count("—")
            stats.update(evaluate(case, {}))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (20, 371, 23))
        self.assertEqual((stats["numberRows"], stats["printedDashes"]), (166, 16))

    def test_printed_totals(self):
        # One-based numeric rows. Treat dashes as zero only in these equations.
        equations = {
            "634176-income": [(16, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15), (17, 1, -16)],
            "634176-assets": [(4, 1, 2, 3), (6, 4, 5)],
            "634176-surplus": [(5, 1, 2, 3, 4)],
            "634814-income": [(5, 2, 3, 4), (6, 1, -5), (10, 7, 8, 9), (11, 6, -10), (13, 11, -12), (15, 13, -14)],
            "634814-retained": [(3, 1, 2), (5, 3, 4), (7, 5, -6), (9, 7, -8)],
            "634814-assets": [(5, 1, 2, 3, 4)],
            "634814-funds": [(8, 1, 2, 3, 4, 5, 6, 7), (10, 8, 9)],
            "634814-interest": [(4, 1, 2, 3)],
            "635802-income": [(3, 1, -2), (6, 4, 5), (7, 3, -6)],
            "635802-retained": [(7, 1, 2, -3, -4, -5, -6)],
            "635802-assets": [(7, 1, 2, 3, 4, 5, 6)],
            "635802-funds": [(4, 1, 2, 3), (9, 5, 6, 7, 8)],
            "634245-assets": [(6, 1, 2, 3, 4, 5)],
            "634245-liabilities": [(6, 1, 2, 3, 4, 5)],
            "634245-income": [(3, 1, 2), (9, 4, 5, 6, 7, 8), (10, 3, -9)],
            "634245-funds": [(6, 1, 2, 3, 4, 5), (11, 6, 7, 8, 9, 10)],
            "637701-income": [(5, 2, 3, 4), (6, 1, -5)],
            "637701-assets": [(5, 1, 2, 3, 4)],
            "637701-funds": [(5, 1, 2, 3, 4), (9, 5, 6, 7, 8)],
            "637701-retained": [(3, 1, 2), (5, 3, 4), (11, 6, 7, 8, 9, 10), (12, 5, -11)],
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
        self.assertEqual(count, 97)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
