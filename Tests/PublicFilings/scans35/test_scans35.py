"""Audit paper collection 35 and its transcriptions offline without any OCR."""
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
        cls.data = json.loads(MANIFESTS["scans35-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        for filename, expected in {
            "selection.md": "06b242454714dade78392ba5ae00073c7a6564cf2f8e364314fbb975c02650b4",
            "order.txt": "7dca642049cac5a8a5b07007880b1e62ffeffb477c297ed16594639f8e5007c9",
            "scans-test.json": "51beb93dc5309166cd941cce2ce38f5f4522b49c2b274d34060e8a987bd38dbf",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        check_lock(self, self.data, self.cases)

    def test_sampling_order_and_exclusions(self):
        entries = [line.split(" ", 1) for line in (HERE / "order.txt").read_text().splitlines()]
        ids = [key for key, _ in entries]
        previous = (HERE.parent / "scans34" / "order.txt").read_text().splitlines()
        self.assertEqual(entries, [row.split(" ", 1) for row in previous[67:]])
        self.assertEqual(len(ids), 188)
        self.assertEqual(len(set(ids)), 188)
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 20, 21, 22, 23, 24,
            28, 29, 31, 34, 38, 39, 42, 43, 44, 45, 46, 47,
        }
        reports = self.data["reports"]
        expected = [i for i in range(48) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], range(1954, 1995))
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_distinct_inputs_and_grids(self):
        issuers = {report["issuer"].casefold() for report in self.data["reports"].values()}
        self.assertEqual(len(issuers), 16)
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 32)
        check_distinct(self, self.data, "scans35-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=35)

    def test_distinct_pages_and_scoreable_cells(self):
        pages, counts, stats = set(), Counter(), Counter()
        # Keep complete groups through their printed subtotal or net result.
        longer = {"638900-changes": 10, "640091-assets": 13, "637841-income": 11, "639259-income": 10}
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
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 237)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (32, 534, 22))
        dashes = sum(cell in ("-", "—") for case in self.cases.values()
                     for row in case["cells"][case["headerRows"]:] for cell in row[case["labelColumns"]:])
        self.assertEqual(dashes, 30)
        negatives = sum(evaluate(case, {})["negatives"] > 0 for case in self.cases.values())
        self.assertEqual(negatives, 6)
        labels = Counter(case["labelColumns"] for case in self.cases.values())
        self.assertEqual(labels, {1: 26, 2: 4, 3: 2})
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 29, 3: 1, 9: 2})
        headers = Counter(case["headerRows"] for case in self.cases.values())
        self.assertEqual(headers, {2: 2, 3: 10, 4: 9, 5: 8, 7: 1, 8: 2})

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
            (0, 2, -1): ("639456-income", "631332-income", "639259-income"),
            (0, 2, 1): (
                "639729-income", "632280-income", "632915-income", "638900-income",
                "631992-income", "630818-income",
            ),
            (0, 3, 1): (
                "631654-income", "632022-assets", "639597-income", "637186-income",
            ),
            (0, 4, 1): (
                "632280-assets", "631654-assets", "638900-changes", "631992-liabilities",
                "631332-assets", "637841-income", "632022-income", "639259-changes",
            ),
            (0, 5, 1): (
                "639456-assets", "639729-assets", "632915-assets", "637186-assets",
            ),
            (0, 6, 1): ("640091-income",),
            (0, 7, 1): ("630818-assets",),
            (0, 8, 1): ("637841-assets",),
            (0, 12, 1): ("640091-assets",),
            (1, 3, 1): ("639597-reserve",),
            (1, 4, 1): ("631782-changes",),
            (2, 4, -1): ("631992-income",),
            (2, 5, 1): ("631782-income", "632915-income"),
            (3, 5, -1): ("639456-income",),
            (3, 5, 1): ("638900-income",),
            (3, 6, 1): ("639259-income",),
            (3, 7, 1): ("630818-income",),
            (3, 8, 1): ("631332-income", "632022-assets"),
            (4, 6, -1): ("631992-income",),
            (4, 6, 1): ("639597-reserve",),
            (4, 7, 1): ("639259-changes",),
            (4, 8, 1): ("632280-assets",),
            (4, 9, 1): ("638900-changes",),
            (5, 7, -1): ("631654-assets",),
            (5, 10, 1): ("637841-income",),
            (6, 8, -1): (
                "639729-assets", "632915-assets", "638900-income", "631992-income",
            ),
            (6, 8, 1): ("639456-income",),
            (7, 9, -1): ("639259-income",),
        }
        self.assertEqual({name for names in subtotals.values() for name in names}, set(self.cases))
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_nonadjacent_totals(self):
        for name, gross, cost, net in (
            ("631782-income", 1, 5, 6),
            ("639456-income", 2, 5, 6),
            ("630818-income", 2, 7, 8),
            ("639259-income", 2, 6, 7),
        ):
            for column in zip(*self.figures(name), strict=True):
                self.assertEqual(column[gross] - column[cost], column[net], name)
        for name, first, second, total in (("631654-assets", 4, 7, 8), ("638900-income", 2, 5, 6)):
            for column in zip(*self.figures(name), strict=True):
                self.assertEqual(column[first] + column[second], column[total], name)
        for column in zip(*self.figures("639597-reserve"), strict=True):
            self.assertEqual(column[0] + column[3] - column[6], column[7])
        self.assertEqual(self.figures("639259-income")[-1], self.figures("639259-changes")[0])

    def test_sector_totals(self):
        # The seven sectors add to 1994. The last column is the prior year.
        for name in ("631782-income", "631782-changes"):
            for row in self.figures(name):
                self.assertEqual(sum(row[:7]), row[7], name)
        income = self.figures("631782-income")
        self.assertEqual(income[0], income[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
