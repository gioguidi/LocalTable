"""Audit paper collection 36 and its transcriptions offline without any OCR."""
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


class PaperScanTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans36-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        for filename, expected in {
            "selection.md": "76a1b4f4ec2c4d7540de21520e07ffb2f4bfd0bd0a28aecaecab0cb7d5b8729c",
            "order.txt": "cfe73b32ea0f600d03315e2f7d05d099821e6f1c08506a03915918fd9279fabb",
            "scans-test.json": "0886aacc3d7a965beb5dc31ae915aa38b80f9ba1dd1913829890ce0e9ac3a784",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        check_lock(self, self.data, self.cases)

    def test_sampling_order_and_exclusions(self):
        entries = [line.split(" ", 1) for line in (HERE / "order.txt").read_text().splitlines()]
        ids = [key for key, _ in entries]
        previous = (HERE.parent / "scans35" / "order.txt").read_text().splitlines()
        self.assertEqual(entries, [row.split(" ", 1) for row in previous[48:]])
        self.assertEqual(len(ids), 140)
        self.assertEqual(len(set(ids)), 140)
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 2, 3, 4, 5, 6, 7, 9, 11, 14, 16, 17, 19, 20, 21, 22, 24,
            26, 27, 28, 29, 30, 31, 33, 34, 36, 37, 39, 42, 44, 45, 46, 47, 49,
        }
        reports = self.data["reports"]
        expected = [i for i in range(50) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], range(1953, 1992))
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_distinct_inputs_and_grids(self):
        issuers = {report["issuer"].casefold() for report in self.data["reports"].values()}
        self.assertEqual(len(issuers), 16)
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 32)
        check_distinct(self, self.data, "scans36-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=36)

    def test_distinct_pages_and_scoreable_cells(self):
        pages, counts, stats = set(), Counter(), Counter()
        # Keep complete groups through their printed subtotal or net result.
        longer = {"636187-income": 10}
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
            if name in longer:
                self.assertEqual(len(self.figures(name)), longer[name], name)
            else:
                self.assertIn(len(self.figures(name)), range(3, 10), name)
        self.assertEqual(counts, {key: 2 for key in self.data["reports"]})
        self.assertEqual(len(pages), 32)
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 224)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (32, 453, 11))
        dashes = sum(cell in ("-", "—") for case in self.cases.values()
                     for row in case["cells"][case["headerRows"]:] for cell in row[case["labelColumns"]:])
        self.assertEqual(dashes, 11)
        negatives = sum(evaluate(case, {})["negatives"] > 0 for case in self.cases.values())
        self.assertEqual(negatives, 4)
        labels = Counter(case["labelColumns"] for case in self.cases.values())
        self.assertEqual(labels, {1: 30, 2: 2})
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 28, 3: 2, 4: 2})
        headers = Counter(case["headerRows"] for case in self.cases.values())
        self.assertEqual(headers, {1: 4, 2: 4, 3: 6, 4: 12, 5: 4, 6: 1, 7: 1})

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
            (0, 2, -1): ("637289-income", "630589-income", "635584-income", "638833-income"),
            (0, 2, 1): (
                "632932-income", "636187-assets", "635087-assets",
                "635584-changes", "632488-income", "636439-income",
            ),
            (0, 3, 1): ("638222-liabilities",),
            (0, 4, 1): (
                "632932-surplus", "636156-assets", "638833-assets",
                "639617-assets", "636439-assets",
            ),
            (0, 5, 1): ("637289-assets", "639617-income", "632488-assets"),
            (0, 6, 1): ("630103-assets", "631262-income", "638222-assets"),
            (0, 7, 1): ("637416-assets", "630589-assets"),
            (0, 8, 1): ("631262-assets",),
            (1, 3, 1): ("630103-income",),
            (1, 4, 1): ("637416-income",),
            (1, 5, 1): ("636187-income", "636156-income"),
            (1, 6, 1): ("635087-income",),
            (2, 4, -1): ("637289-income",),
            (2, 4, 1): ("636187-assets",),
            (2, 5, 1): ("635584-changes",),
            (2, 6, 1): ("630589-income", "638833-income"),
            (3, 5, 1): ("636439-income",),
            (3, 7, 1): ("635087-assets", "635584-income"),
            (3, 8, 1): ("632488-income",),
            (4, 6, -1): ("630103-income",),
            (4, 6, 1): ("638222-liabilities",),
            (4, 7, 1): ("636439-assets",),
            (5, 7, -1): ("637416-income",),
            (5, 7, 1): ("637289-income",),
            (6, 8, 1): ("630103-income", "638222-liabilities", "636439-income"),
            (7, 9, 1): ("636187-income",),
        }
        split = {"633170-income", "633170-retained"}
        self.assertEqual({name for names in subtotals.values() for name in names} | split, set(self.cases))
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_nonadjacent_totals(self):
        for name, gross, cost, net in (
            ("637289-income", 4, 7, 8),
            ("637416-income", 0, 4, 5),
            ("630103-income", 0, 3, 4),
            ("636187-income", 0, 5, 6),
            ("635087-income", 0, 6, 7),
            ("636156-income", 0, 5, 6),
            ("636439-income", 2, 5, 6),
        ):
            for column in zip(*self.figures(name), strict=True):
                self.assertEqual(column[gross] - column[cost], column[net], name)

    def test_lowney_detail_and_total_columns(self):
        income = self.figures("633170-income")
        retained = self.figures("633170-retained")
        for detail, total in ((0, 1), (2, 3)):
            self.assertEqual(income[1][detail] + income[2][detail], income[2][total])
            self.assertEqual(income[0][total] + income[2][total], income[3][total])
            self.assertEqual(retained[0][total] + retained[1][total], retained[2][total])
            self.assertEqual(retained[3][detail] + retained[4][detail], retained[4][total])
            self.assertEqual(retained[2][total] - retained[4][total], retained[5][total])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
