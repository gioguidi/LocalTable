"""Audit paper collection 32 and its transcriptions offline without any OCR."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_32, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans32-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_32, ("scans32-test",))
        for filename, expected in {
            "selection.md": "89a7f008a6b1ef235161d513963cca442f76186f3219c676264c58535b1ea377",
            "order.txt": "f7304d1e81ec39b4be56c0abe370ca60609f5e9f5ab42ba58afc143c9ef3b2aa",
            "scans-test.json": "abf6e82d9f1ee164c53399e5d2bb562acec63888459e0e35700a30afeadcf8e1",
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
        self.assertEqual(len(ids), 154)
        self.assertEqual(len(set(ids)), 154)
        self.assertEqual(len({creator for _, creator in entries}), 154)
        # Interleave three reports from the later window with one from the earlier
        # window until all 34 candidates from the 1940s are exhausted.
        windows = (range(1970, 1981), range(1940, 1950))
        groups = [0, 0, 0, 1] * 34 + [0] * 18
        for offset in range(len(windows)):
            group = [key for key, source in zip(ids, groups, strict=True) if source == offset]
            self.assertEqual(group, sorted(group, key=lambda key: sha256(key.encode()).digest()))
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 4, 5, 7, 8, 10, 12, 16, 17, 19, 20, 23, 25, 26, 27, 28, 29, 30, 32, 33,
            34, 36, 37, 38, 40, 43, 44, 46, 48, 52, 56, 57, 58, 59, 60, 62, 64, 65,
            67, 68, 71, 72, 74,
        }
        reports = self.data["reports"]
        expected = [i for i in range(75) if i + 1 not in excluded]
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
        self.assertEqual((len(issuers), len(pdfs), len(images)), (32, 32, 64))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_32)
        for collection in ("scans27", "scans28", "scans29", "scans31"):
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
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets"]
        hashes, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                hashes.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend((k, v) for k, v in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in v)
        self.assertEqual((len(hashes), len(set(hashes)), len(prior)), (4250, 4250, 3739))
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
        self.assertEqual(len(pages), 64)
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 417)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (64, 872, 33))
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 58, 3: 4, 4: 1, 10: 1})
        headers = Counter(case["headerRows"] for case in self.cases.values())
        self.assertEqual(headers, {0: 1, 1: 16, 2: 24, 3: 13, 4: 9, 5: 1})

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

    def test_subtotals(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): ("635288-income", "633217-income"),
            (0, 2, 1): (
                "639840-income", "631901-income", "631424-deficit", "635816-funds",
                "633204-funds", "634140-assets", "638626-income",
            ),
            (0, 3, 1): (
                "635288-assets", "637851-income", "639840-funds", "636629-assets",
                "639371-funds", "637478-income", "637478-assets", "637114-loans",
                "631064-income", "631064-funds", "630592-income", "635827-income",
                "635827-assets",
            ),
            (0, 4, 1): (
                "631901-assets", "639371-assets", "633554-assets", "637126-income",
                "635816-income", "638788-assets", "638788-income", "633228-funds",
                "639484-assets",
            ),
            (0, 5, 1): (
                "637851-assets", "638296-assets", "631424-assets", "637126-assets",
                "634770-funds", "630613-assets", "632482-liabilities", "633217-assets",
                "640267-assets", "633228-assets", "637114-securities", "637422-assets",
                "633204-income", "630592-assets",
            ),
            (0, 6, 1): ("637040-assets", "639026-assets", "639026-expenses"),
            (0, 7, 1): ("633576-assets", "633576-funds", "632953-assets"),
            (0, 8, 1): ("638296-funds",),
            (1, 3, 1): ("630613-income",),
            (1, 4, 1): ("633554-income",),
            (1, 5, 1): (
                "637040-income", "632482-income", "640267-income", "632953-income",
                "639484-income",
            ),
            (1, 6, 1): ("636629-income", "634770-income", "637422-income"),
            (2, 5, 1): ("638626-history",),
            (2, 6, 1): ("633204-funds", "634140-income"),
            (2, 7, 1): ("635816-funds",),
            (3, 5, 1): ("633217-income", "634140-assets"),
            (3, 6, 1): ("635288-income", "639840-funds", "631064-funds"),
            (4, 7, 1): ("639371-funds", "637478-income", "631064-income"),
            (4, 8, 1): ("637851-income", "630613-income"),
            (5, 7, 1): ("634770-funds", "637114-securities"),
            (6, 8, -1): ("632482-income", "640267-income", "639026-expenses", "639484-income"),
            (6, 8, 1): ("632953-income",),
        }
        self.assertEqual({name for names in subtotals.values() for name in names}, set(self.cases))
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_net_amounts(self):
        for (gross, cost, net), names in {
            (0, 3, 4): ("630613-income",),
            (0, 5, 6): ("637040-income", "632482-income", "640267-income",
                        "632953-income", "639484-income"),
            (0, 6, 7): ("636629-income", "634770-income", "637422-income"),
            (1, 6, 7): ("634140-income",),
            (2, 5, 6): ("633217-income",),
            (2, 6, 7): ("635288-income",),
            (3, 7, 8): ("639371-funds", "637478-income", "631064-income"),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("634140-assets"), strict=True):
            self.assertEqual(column[2] + column[5] + column[6], column[7])

    def test_across_columns_and_pages(self):
        deficit = self.figures("631424-deficit")
        self.assertEqual(deficit[0][0], deficit[-1][1])
        self.assertEqual(self.figures("638626-income")[-1], self.figures("638626-history")[0][:2])
        income = self.figures("631064-income")
        funds = self.figures("631064-funds")
        self.assertEqual(income[4], funds[1])
        self.assertEqual(income[-1], [x + y for x, y in zip(funds[0], funds[2], strict=True)])
        omega = self.figures("634770-income")
        self.assertEqual(omega[4:6], self.figures("634770-funds")[1:3])
        self.assertEqual(self.figures("639371-assets")[1], self.figures("639371-funds")[4])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
