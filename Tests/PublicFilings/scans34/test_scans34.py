"""Audit paper collection 34 and its transcriptions offline without any OCR."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import MANIFESTS, SCAN_SETS_34, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans34-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_34, ("scans34-test",))
        for filename, expected in {
            "selection.md": "0bda2e91aaadd0d3987adaae70ce9db8d678c7c9f591abdb5531fe89cebbd338",
            "order.txt": "168efc351508ceaf4e2bd1ee16eb1b17ebb16df3dfeca7118cae6da7a88ce22d",
            "scans-test.json": "0137b87681c138acae07b47fa1bd5b4ece008c7259e0d5eea2012a77b34c6e8b",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        check_lock(self, self.data, self.cases)

    def test_sampling_order_and_exclusions(self):
        entries = [line.split(" ", 1) for line in (HERE / "order.txt").read_text().splitlines()]
        ids = [key for key, _ in entries]
        previous = []
        for n, start in ((33, 48), (31, 98), (29, 122), (28, 153), (27, 111)):
            order = (HERE.parent / f"scans{n}" / "order.txt").read_text().splitlines()
            previous.extend(order[start - 1:])
        self.assertEqual(entries, [row.split(" ", 1) for row in previous])
        self.assertEqual(len(ids), 255)
        self.assertEqual(len(set(ids)), 255)
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 2, 3, 4, 6, 10, 14, 15, 19, 20, 22, 24, 25, 26, 27, 28, 29, 33,
            36, 37, 38, 40, 43, 46, 47, 48, 51, 52, 53, 55, 56, 58, 59, 65, 66,
        }
        reports = self.data["reports"]
        expected = [i for i in range(67) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], range(1972, 1990))
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_distinct_inputs_and_grids(self):
        issuers = {report["issuer"].casefold() for report in self.data["reports"].values()}
        self.assertEqual(len(issuers), 32)
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 64)
        check_distinct(self, self.data, "scans34-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root)

    def test_distinct_pages_and_scoreable_cells(self):
        pages, counts, stats = set(), Counter(), Counter()
        for name, spec in self.data["tables"].items():
            report = name.split("-")[0]
            counts[report] += 1
            pages.add((report, spec["page"]))
            self.assertGreater(min(spec["page"], *spec["crop"]), 0)
            width, height, xppi, yppi = spec["scan"]
            self.assertEqual((xppi, yppi, spec["dpi"]), (200, 200, 160))
            left, top, w, h = spec["crop"]
            self.assertLessEqual((left + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((top + h) * yppi, height * spec["dpi"])
            stats.update(evaluate(self.cases[name], {}))
            # Keep the whole mine schedule because its 1980 amounts begin near the end.
            lengths = (13,) if name == "640577-development" else range(3, 10)
            self.assertIn(len(self.figures(name)), lengths, name)
        self.assertEqual(counts, {key: 2 for key in self.data["reports"]})
        self.assertEqual(len(pages), 64)
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 452)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (64, 862, 26))
        negatives = sum(evaluate(case, {})["negatives"] > 0 for case in self.cases.values())
        self.assertEqual(negatives, 11)
        labels = Counter(case["labelColumns"] for case in self.cases.values())
        self.assertEqual(labels, {1: 61, 2: 3})
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 64})
        headers = Counter(case["headerRows"] for case in self.cases.values())
        self.assertEqual(headers, {1: 10, 2: 15, 3: 11, 4: 13, 5: 9, 6: 3, 7: 3})

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            # Dashes and blanks act as zero only in the arithmetic checks.
            cells = row[case["labelColumns"]:]
            amounts = [0 if cell in ("", "—", "-") else amount(cell)[0] for cell in cells]
            if any(amounts):
                result.append(amounts)
        return result

    def test_subtotals_and_net_amounts(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): (
                "632020-income", "631293-income", "639525-assets", "638766-income",
            ),
            (0, 2, 1): (
                "632967-income", "632967-assets", "631594-income", "632955-income",
                "635277-income", "636498-income", "630741-income", "631422-funds",
            ),
            (0, 3, 1): (
                "639525-income", "634132-income", "640256-assets", "630442-income",
                "630442-assets", "632419-income", "630741-assets", "637083-income",
            ),
            (0, 4, 1): (
                "632493-assets", "634132-assets", "632955-funds", "636503-assets",
                "635838-funds", "636498-assets", "632419-assets", "632544-assets",
                "634835-income",
            ),
            (0, 5, 1): (
                "636270-income", "636270-funds", "635990-assets", "631209-funds",
                "633065-assets", "630590-funds", "630590-assets", "633796-income",
                "633615-assets", "640214-assets", "637083-assets", "640577-assets",
                "631422-income",
            ),
            (0, 6, 1): (
                "631293-assets", "638766-assets", "636884-assets", "632209-assets",
            ),
            (0, 7, 1): ("632020-assets", "635838-income", "634835-assets"),
            (0, 8, 1): ("631594-funds",),
            (1, 3, 1): (
                "632493-income", "635277-assets", "633796-assets", "632544-income",
            ),
            (1, 4, 1): ("636884-income",),
            (1, 5, 1): (
                "635990-income", "633065-income", "636503-income", "632209-income",
                "640214-income",
            ),
            (1, 7, 1): ("640256-income",),
            (1, 8, 1): ("631209-income", "640577-development"),
            (2, 4, -1): ("631594-income",),
            (2, 5, 1): ("632967-assets", "630741-income"),
            (2, 6, 1): ("633615-income",),
            (2, 7, 1): ("631422-funds",),
            (3, 5, 1): ("639525-assets",),
            (3, 6, 1): ("632020-income",),
            (3, 7, 1): ("631293-income", "632967-income", "630741-assets"),
            (3, 8, 1): ("638766-income", "630442-assets", "636498-income"),
            (4, 6, -1): ("632493-income", "631594-income", "632544-income"),
            (4, 6, 1): ("635277-income",),
            (4, 7, 1): ("633796-assets",),
            (4, 8, 1): ("637083-income",),
            (5, 7, -1): ("632493-assets",),
            (5, 7, 1): ("636498-assets",),
            (5, 8, 1): ("636270-income", "634132-assets"),
            (6, 8, -1): ("633065-income", "636503-income"),
            (6, 8, 1): ("636884-income", "637083-assets", "640577-assets"),
            (10, 12, 1): ("640577-development",),
        }
        self.assertEqual({name for names in subtotals.values() for name in names}, set(self.cases))
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)
        for (gross, cost, net), names in {
            (0, 3, 4): ("632493-income", "632544-income"),
            (0, 4, 5): ("636884-income",),
            (0, 5, 6): ("635990-income", "633065-income", "636503-income",
                        "632209-income", "640214-income"),
            (0, 7, 8): ("640256-income",),
            (1, 6, 7): ("633615-income",),
            (2, 6, 7): ("632020-income",),
            (2, 7, 8): ("631293-income",),
            (3, 6, 7): ("635277-income",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("635277-assets"), strict=True):
            self.assertEqual(column[0] + sum(column[3:6]), column[6])
        for column in zip(*self.figures("640577-development"), strict=True):
            self.assertEqual(column[0] + column[8] + column[9], column[10])

    def test_checked_against_enlarged_pages(self):
        # The two pairs of draft transcription errors also balanced arithmetically.
        assets = self.figures("636884-assets")
        self.assertEqual((assets[4][0], assets[6][0]), (750_610, 39_356_650))
        # Compare with the other assets and total on the same page beyond the crop.
        self.assertEqual(assets[6][0] + 21_016_079 + 193_844 + 489_492, 61_056_065)
        funds = self.figures("630590-funds")
        self.assertEqual((funds[4][1], funds[5][1]), (129_815, -90_657))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
