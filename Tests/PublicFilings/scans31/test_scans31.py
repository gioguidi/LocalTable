"""Audit paper collection 31 and its transcriptions offline without any OCR."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_31, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans31-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_31, ("scans31-test",))
        for filename, expected in {
            "selection.md": "98293f24ee0b6f9d23aefca8d7353c422f41ed9b682a8c46b275e8e53057acdb",
            "order.txt": "549469f30cb015c72d6a2a638ece3228682df650f93fa9854a1957163c0a5488",
            "scans-test.json": "5fcae36b63479a61c82f8765e44dc80ee5410a1d989183d4ae698cc315ff15c5",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        images = {name + ".png": spec["pngSha256"] for name, spec in self.data["tables"].items()}
        checksums = []
        for filename, obj in (("images.json", images), ("references.json", self.cases)):
            raw = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()
            checksums.append(f"{sha256(raw).hexdigest()}  {filename}\n")
        checksums.extend(f"{images[name]}  images/{name}\n" for name in sorted(images))
        self.assertEqual(sha256("".join(checksums).encode()).hexdigest(), self.data["lockSha256"])

    def test_sampling_order_and_exclusions(self):
        entries = [line.split(" ", 1) for line in (HERE / "order.txt").read_text().splitlines()]
        ids = [key for key, _ in entries]
        self.assertEqual(len(ids), 126)
        self.assertEqual(len(set(ids)), 126)
        self.assertEqual(len({creator for _, creator in entries}), 126)
        # Interleaved groups each follow the frozen hash order.
        windows = (range(1960, 1970), range(1989, 1999), range(1970, 1981),
                   range(1950, 1960), range(1981, 1989))
        counts = (5, 21, 48, 21, 31)
        groups = [i for step in range(max(counts)) for i, limit in enumerate(counts) if step < limit]
        for offset in range(len(counts)):
            group = [key for key, source in zip(ids, groups, strict=True) if source == offset]
            self.assertEqual(group, sorted(group, key=lambda key: sha256(key.encode()).digest()))
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 2, 3, 5, 7, 8, 13, 14, 16, 17, 18, 19, 20, 21, 22, 24, 26, 27, 29, 30,
            32, 33, 36, 37, 38, 40, 41, 43, 45, 46, 48, 51, 52, 54, 55, 58, 59, 60, 61,
            64, 68, 70, 72, 76, 80, 81, 82, 83, 84, 85, 86, 88, 89, 91, 93, 94, 95,
        }
        reports = self.data["reports"]
        expected = [i for i in range(97) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], windows[groups[index]])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_disjoint_from_earlier_paper_sets(self):
        reports = self.data["reports"]
        issuers = {report["issuer"].casefold() for report in reports.values()}
        pdfs = {report["sha256"] for report in reports.values()}
        images = {spec["pngSha256"] for spec in self.data["tables"].values()}
        self.assertEqual((len(issuers), len(pdfs), len(images)), (40, 40, 80))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_31)
        for collection in ("scans27", "scans28", "scans29"):
            old = (HERE.parent / collection / "order.txt").read_text().splitlines()
            self.assertTrue(reports.keys().isdisjoint(line.split("-")[1] for line in old))
        for path in prior:
            data = json.loads(path.read_text())
            for key, report in data["reports"].items():
                self.assertNotIn(key, reports)
                self.assertNotIn(report["sha256"], pdfs)
                self.assertNotIn(report.get("issuer", "").casefold(), issuers)
            for spec in data["tables"].values():
                self.assertNotIn(spec["pngSha256"], images)

        if self.prior_root:
            self.check_historical_inputs(images)

    def check_historical_inputs(self, images):
        # Only the input manifests and references are needed.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication"]
        hashes, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                hashes.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend((k, v) for k, v in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in v)
        self.assertEqual((len(hashes), len(set(hashes)), len(prior)), (4050, 4050, 3539))
        self.assertTrue(images.isdisjoint(hashes))
        sources = {case["source"] for case in self.cases.values()}
        self.assertTrue(sources.isdisjoint(case["source"] for _, case in prior))

        def signature(case):
            rows = []
            for row in case["cells"][case["headerRows"]:]:
                values = [amount(text) for text in row[case["labelColumns"]:]]
                rows.append(tuple(value[0] for value in values if value and value[0]))
            sequence = tuple(n for row in rows for n in row)
            magnitudes = {tuple(map(abs, row)) for row in rows if len(row) >= 2}
            return sequence, magnitudes

        earlier = [(key, *signature(case)) for key, case in prior]
        for name, case in self.cases.items():
            seq, rows = signature(case)
            for key, old_seq, old_rows in earlier:
                self.assertLess(len(rows & old_rows), 2, (name, key))
                if len(seq) == len(old_seq):
                    matches = sum(x == y for x, y in zip(seq, old_seq, strict=True))
                    self.assertLessEqual(matches * 5, len(seq) * 4, (name, key))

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
            self.assertIn(len(self.figures(name)), range(3, 10), name)
        self.assertEqual(counts, {key: 2 for key in self.data["reports"]})
        self.assertEqual(len(pages), 80)
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 538)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (80, 1225, 78))
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 60, 3: 11, 4: 4, 5: 4, 10: 1})
        headers = Counter(case["headerRows"] for case in self.cases.values())
        self.assertEqual(headers, {0: 4, 1: 19, 2: 31, 3: 18, 4: 6, 5: 2})

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            # Dashes and blanks act as zero only in the arithmetic checks.
            cells = row[case["labelColumns"]:]
            amounts = [0 if cell in ("", "—", "$—") else amount(cell)[0] for cell in cells]
            if any(amounts):
                result.append(amounts)
        return result

    def test_subtotals(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): (
                "637199-income", "634579-income", "639135-income", "635236-income",
                "639408-income", "630200-income",
            ),
            (0, 2, 1): (
                "630141-assets", "638829-income", "640076-income", "639495-income",
                "630410-income", "637627-income", "638003-income", "631289-deficit",
                "632194-income", "638509-income", "634366-income", "633614-income",
                "634975-income", "631777-history", "630687-taxes", "634839-highlights",
                "632846-assets", "630671-income", "639030-income",
            ),
            (0, 3, 1): (
                "636628-other", "631421-assets", "632846-income", "634450-assets",
                "630205-income",
            ),
            (0, 4, 1): (
                "639093-income", "631870-funds", "631421-income", "635360-income",
                "634791-funds", "634975-history", "635236-assets", "634956-funds",
                "639030-assets",
            ),
            (0, 5, 1): (
                "637199-funds", "637627-funds", "638895-equity", "638895-liabilities",
                "634366-sectors", "633614-funds", "630205-funds", "630671-funds",
                "631842-funds",
            ),
            (0, 6, 1): (
                "639093-assets", "639218-funds", "638003-assets", "639135-funds",
                "630262-assets", "630200-assets", "634956-assets",
            ),
            (0, 7, 1): (
                "640076-funds", "639495-funds", "634579-sectors", "639218-liabilities",
                "630687-assets", "634450-funds",
            ),
            (1, 3, -1): ("630262-income",),
            (1, 3, 1): ("636628-income", "631777-income"),
            (1, 4, 1): ("631289-income", "634791-income", "639531-funds"),
            (1, 5, 1): ("639531-income", "631842-income"),
            (1, 6, 1): ("631870-income", "639408-summary"),
            (2, 4, -1): ("630141-assets", "638829-income", "637199-income"),
            (2, 4, 1): ("631289-deficit", "639135-income", "630200-income"),
            (2, 5, -1): ("639408-income", "639030-income"),
            (2, 6, 1): ("634975-income",),
            (3, 5, -1): ("630262-income", "634839-highlights", "632846-income"),
            (3, 5, 1): ("634579-income", "634366-income", "630687-taxes", "630205-income"),
            (3, 6, 1): ("632194-income", "632846-assets", "634450-assets"),
            (3, 7, 1): ("638509-income", "633614-income"),
            (3, 8, 1): ("640076-income", "630410-income"),
            (4, 7, 1): ("634791-funds", "631777-income"),
            (5, 7, -1): ("634839-highlights", "632846-income"),
            (5, 7, 1): ("634791-income", "639135-income", "639408-income"),
            (5, 8, -1): ("634839-history",),
            (5, 8, 1): ("635360-income", "637627-funds", "630200-income", "631842-funds"),
            (6, 8, 1): ("639135-funds", "630687-taxes"),
        }
        self.assertEqual(len({name for names in subtotals.values() for name in names}), 72)
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_net_amounts(self):
        for (gross, cost, net), names in {
            (0, 3, 4): ("636628-income", "631777-income"),
            (0, 4, 5): ("631289-income", "634791-income"),
            (0, 5, 6): ("639531-income", "631842-income"),
            (0, 6, 7): ("631870-income",),
            (2, 5, 6): ("634579-income", "634366-income"),
            (2, 6, 7): ("632194-income",),
            (2, 7, 8): ("638509-income", "633614-income"),
            (4, 7, 8): ("639135-income",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("630410-funds"), strict=True):
            # The first line is a loss (income), with the opposite sign in the sum.
            self.assertEqual(sum(column[1:5]) - column[0], column[5])
        for column in zip(*self.figures("634839-history"), strict=True):
            self.assertEqual(column[1] - column[3] + column[4], column[5])

    def test_across_columns(self):
        for federal, state_and_foreign, total in self.figures("630687-taxes"):
            self.assertEqual(federal + state_and_foreign, total)
        income = self.figures("630141-income")
        self.assertEqual(sum(row[0] for row in income[1:-1]), income[-1][1])
        self.assertEqual(sum(row[2] for row in income[1:-1]), income[-1][2])
        fixed = self.figures("630141-assets")
        self.assertEqual(fixed[4][0] + fixed[5][0], fixed[-1][1])
        assets = self.figures("631302-assets")
        income = self.figures("631302-income")
        for column in (0, 2):
            total = column + 1
            self.assertEqual(sum(row[column] for row in assets), assets[-1][total])
            self.assertEqual(sum(row[column] for row in income), income[-2][total])
            self.assertEqual(income[0][total] - income[-2][total], income[-1][total])

    def test_across_pages(self):
        income = self.figures("638829-income")
        highlights = self.figures("638829-highlights")
        self.assertEqual(highlights[0], income[0])
        self.assertEqual(highlights[1], income[3])
        self.assertEqual([sum(c[1:]) for c in zip(*highlights, strict=True)], income[2])
        self.assertEqual(self.figures("632194-highlights")[0], self.figures("632194-income")[0])
        self.assertEqual(self.figures("632194-highlights")[1], self.figures("632194-income")[-1])
        self.assertEqual(self.figures("638509-highlights")[0], self.figures("638509-income")[2])
        self.assertEqual(self.figures("638509-highlights")[2][1], self.figures("638509-income")[-1][1])
        self.assertEqual(self.figures("636628-income")[-1], self.figures("636628-other")[-1])
        self.assertEqual(self.figures("634579-income")[0], self.figures("634579-sectors")[-1][:2])
        self.assertEqual(self.figures("634366-income")[0], self.figures("634366-sectors")[-1][::2])
        self.assertEqual(self.figures("634791-income")[-1], self.figures("634791-funds")[0])
        self.assertEqual(self.figures("634839-highlights")[2],
                         [1000 * n for n in self.figures("634839-history")[0][:2]])
        self.assertEqual(self.figures("630205-income")[4], [-n for n in self.figures("630205-funds")[3]])

    def test_printed_net_income_discrepancies(self):
        history = self.figures("635360-history")
        self.assertEqual(history[0][:2], self.figures("635360-income")[4])
        # Preserve Trimac's printed differences between net income and pretax less tax.
        self.assertEqual([c[3] - (c[1] - c[2]) for c in zip(*history, strict=True)], [0, 0, 50, -3, 20])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
