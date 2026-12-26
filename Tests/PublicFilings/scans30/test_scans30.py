"""Audit paper collection 30 and its transcriptions offline without any OCR."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_30, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans30-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_30, ("scans30-test",))
        for filename, expected in {
            "selection.md": "d2b87eeb38a80c22d86b2027f1d92749bdc2844699116886f92d952695a60204",
            "../scans29/order.txt": "e7ad7b19e92c455b730a07965e5356e91177d0cbbdb28d7e643f7198bf5c6a8b",
            "scans-test.json": "777d857be288c85baf5a0980146787dac8382b74188fe0f19f9b9758a0a6d976",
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
        entries = [line.split(" ", 1) for line in (HERE.parent / "scans29" / "order.txt").read_text().splitlines()]
        # One-based positions in the previous list. See README.md for the reasons.
        excluded = {
            84, 85, 86, 88, 91, 92, 93, 94, 97, 98, 100, 101,
            102, 103, 106, 108, 110, 111, 112, 113, 114, 115, 117, 118,
        }
        windows = (range(1950, 1960), range(1989, 1999), range(1970, 1981), range(1981, 1989))
        reports = self.data["reports"]
        expected = [i for i in range(82, 121) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], windows[index % 4])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_disjoint_from_earlier_paper_sets(self):
        reports = self.data["reports"]
        issuers = {report["issuer"].casefold() for report in reports.values()}
        pdfs = {report["sha256"] for report in reports.values()}
        images = {spec["pngSha256"] for spec in self.data["tables"].values()}
        self.assertEqual((len(issuers), len(pdfs), len(images)), (15, 15, 30))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_30)
        for collection in ("scans27", "scans28"):
            old = (HERE.parent / collection / "order.txt").read_text().splitlines()
            self.assertTrue(reports.keys().isdisjoint(line.split("-")[1] for line in old))
        earlier = (HERE.parent / "scans29" / "order.txt").read_text().splitlines()[:82]
        self.assertTrue(reports.keys().isdisjoint(line.split("-")[1] for line in earlier))
        for path in prior:
            data = json.loads(path.read_text())
            for key, report in data["reports"].items():
                self.assertNotIn(key, reports)
                self.assertNotIn(report["sha256"], pdfs)
                self.assertNotIn(report.get("issuer", "").casefold(), issuers)
            for spec in data["tables"].values():
                self.assertNotIn(spec["pngSha256"], images)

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
        self.assertEqual(len(pages), 30)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (30, 436, 27))
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 23, 3: 2, 4: 3, 5: 2})

    def test_annual_headings(self):
        headers, year_counts = Counter(), Counter()
        for name, case in self.cases.items():
            n = case["headerRows"]
            headers[n] += 1
            years = [int(year) for row in case["cells"][:n] for cell in row[case["labelColumns"]:]
                     for year in re.findall(r"\b19[0-9]{2}\b", cell)]
            self.assertGreaterEqual(len(years), 2, name)
            self.assertEqual(len(years), len(set(years)), name)
            self.assertEqual(max(years), self.data["reports"][name.split("-")[0]]["archiveYear"], name)
            year_counts[len(years)] += 1
        self.assertEqual(headers, {2: 6, 3: 13, 4: 11})
        self.assertEqual(year_counts, {2: 25, 3: 2, 4: 1, 5: 2})

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            # Dashes and blanks act as zero only in the arithmetic checks.
            cells = row[case["labelColumns"]:]
            amounts = [0 if cell in ("", "—") else amount(cell)[0] for cell in cells]
            if any(amounts):
                result.append(amounts)
        return result

    def test_subtotals(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): ("634534-income",),
            (0, 2, 1): (
                "636886-income", "631789-income", "634534-stocks", "631041-income",
                "630709-history",
            ),
            (0, 3, 1): ("638567-income", "631041-surplus", "637102-income"),
            (0, 4, 1): ("639437-funds", "638828-funds", "630709-assets"),
            (0, 5, 1): (
                "631789-funds", "638567-assets", "637263-assets", "634949-funds",
                "633841-assets",
            ),
            (0, 6, 1): ("640090-income", "640090-funds"),
            (1, 3, 1): ("639437-income", "630690-income", "635424-history"),
            (1, 4, 1): ("636886-assets",),
            (1, 5, 1): ("630690-funds",),
            (1, 7, 1): ("635424-income", "634949-income"),
            (1, 8, 1): ("637263-income",),
            (2, 4, -1): ("631789-income",),
            (2, 4, 1): ("634534-stocks",),
            (2, 5, 1): ("634534-income",),
            (3, 5, -1): ("639437-income", "631041-surplus"),
            (3, 6, 1): ("636886-income", "631041-income"),
            (4, 6, 1): ("638828-funds",),
            (4, 7, 1): ("638567-income",),
            (5, 7, -1): ("639437-income", "633841-income"),
            (5, 8, 1): ("631789-funds",),
        }
        self.assertEqual(len({name for names in subtotals.values() for name in names}), 28)
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_net_amounts(self):
        for (gross, cost, net), names in {
            (0, 3, 4): ("630690-income",),
            (0, 7, 8): ("635424-income", "634949-income"),
            (3, 7, 8): ("638567-income",),
            (2, 6, 7): ("631041-income",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("630690-funds"), strict=True):
            self.assertEqual(column[0] + column[5], column[6])
        for column in zip(*self.figures("636886-assets"), strict=True):
            self.assertEqual(column[0] + sum(column[4:8]), column[8])

    def test_across_columns_and_pages(self):
        for opening, spent, written_off, closing in self.figures("638828-movements"):
            self.assertEqual(opening + spent - written_off, closing)
        income = self.figures("637102-income")
        history = self.figures("637102-history")
        for year, source in enumerate((0, 2)):
            total = source + 1
            self.assertEqual(sum(row[source] for row in income[4:]), income[-1][total])
            self.assertEqual(income[3][total] - income[-1][total], history[0][year])
        self.assertEqual(self.figures("635424-income")[0], self.figures("635424-history")[0][:2])

    def test_printed_subtotal_discrepancy(self):
        # Eaton Bay prints 2,281,450 for 1984, despite the components and
        # subsequent earnings both implying 2,821,450. Preserve the ink.
        current, previous = zip(*self.figures("633841-income"), strict=True)
        self.assertEqual(sum(current[:3]), current[3])
        self.assertEqual(current[3] - current[4], current[5])
        self.assertEqual(previous[3], 2281450)
        self.assertEqual(sum(previous[:3]), 2821450)
        self.assertEqual(previous[5] + previous[4], 2821450)


if __name__ == "__main__":
    unittest.main()
