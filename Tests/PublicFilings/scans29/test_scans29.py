"""Audit paper collection 29 and its transcriptions offline without any OCR."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_29, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans29-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_29, ("scans29-test",))
        for filename, expected in {
            "selection.md": "b3fa8d15e3a0bafd0c9463e2236e53ac21d514a1a62ec0bb3a3bf5fa4c98819a",
            "order.txt": "e7ad7b19e92c455b730a07965e5356e91177d0cbbdb28d7e643f7198bf5c6a8b",
            "scans-test.json": "7a3a7d0ab821e358d1835af7a5c5ba228d8eb69cb376b8d3b965a45fea39aae3",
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
        self.assertEqual(len(ids), 192)
        self.assertEqual(len(set(ids)), 192)
        self.assertEqual(len({creator for _, creator in entries}), 192)
        # Interleaved groups each follow the frozen hash order.
        for offset in range(4):
            group = ids[offset::4]
            self.assertEqual(group, sorted(group, key=lambda key: sha256(key.encode()).digest()))
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 4, 6, 9, 13, 14, 15, 17, 19, 25, 28, 33, 35, 37, 42,
            44, 45, 51, 53, 54, 57, 61, 63, 64, 65, 66, 68, 72, 75, 78,
        }
        windows = (range(1950, 1960), range(1989, 1999), range(1970, 1981), range(1981, 1989))
        reports = self.data["reports"]
        expected = [i for i in range(80) if i + 1 not in excluded]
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
        self.assertEqual((len(issuers), len(pdfs), len(images)), (50, 50, 100))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_29)
        for collection in ("scans27", "scans28"):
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
        self.assertEqual(len(pages), 100)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (100, 1513, 102))
        columns = Counter(len(case["cells"][0]) - case["labelColumns"] for case in self.cases.values())
        self.assertEqual(columns, {2: 74, 3: 12, 4: 3, 5: 9, 6: 1, 10: 1})
        self.assertEqual(sum(case["headerRows"] > 1 for case in self.cases.values()), 68)

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            # Dashes and blanks act as zero only in the arithmetic checks.
            # The credit in the Crown Assets schedule remains text in scoring.
            values = []
            for text in row[case["labelColumns"]:]:
                if text in ("", "—", "–", "-"):
                    values.append(0)
                elif text == "(Cr) $7,003":
                    self.assertEqual(name, "636180-sales")
                    values.append(-7003)
                else:
                    self.assertIsNotNone(amount(text), (name, text))
                    values.append(amount(text)[0])
            if any(values):
                result.append(values)
        return result

    def test_subtotals(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): (
                "637189-income", "635880-income", "635181-income", "630699-income",
                "636180-proceeds", "635660-income", "634552-income", "635119-income",
                "638158-income",
            ),
            (0, 2, 1): (
                "631394-exports", "630106-premiums", "631599-income", "632160-income",
                "632839-income", "632839-funds", "631342-retained", "638109-income",
                "635660-retained", "637025-income", "631943-revenue", "630503-retained",
                "637223-gain",
            ),
            (0, 3, 1): (
                "630918-income", "630918-liabilities", "637218-income", "640378-income",
                "639627-income", "632160-assets", "631815-income", "630203-funds",
                "632842-history", "637543-income", "637543-retained", "634624-income",
                "632688-segments", "637310-income", "635119-funds", "631526-segments",
            ),
            (0, 4, -1): ("631394-income",),
            (0, 4, 1): (
                "637218-assets", "630106-income", "635880-funds", "631975-history",
                "635181-funds", "639501-funds", "634624-funds", "631347-assets",
                "630699-assets", "639227-funds", "634552-funds", "632688-income",
                "637310-assets", "634379-assets", "631526-assets",
            ),
            (0, 5, 1): (
                "639078-history", "636733-funds", "631599-funds", "631815-funds",
                "637596-funds", "635686-assets",
            ),
            (0, 6, 1): (
                "638882-funds", "637225-funds", "637025-funds", "631993-funds",
                "630503-assets", "637223-assets",
            ),
            (0, 7, 1): ("640378-funds", "632023-funds", "638158-funds",),
            (0, 8, 1): ("636733-income",),
            (1, 3, 1): ("639585-income", "636402-assets", "635686-income",),
            (1, 4, 1): (
                "639078-income", "631342-income", "639501-income", "637596-income",
                "639227-income",
            ),
            (1, 5, 1): ("630203-income", "632842-income", "639373-income", "638882-income",),
            (1, 6, 1): ("631347-income", "632023-income",),
            (1, 7, 1): (
                "638514-income", "631975-income", "638109-retained", "636402-income",
                "631993-income",
            ),
            (1, 8, 1): ("637225-income", "634379-income",),
            (2, 4, -1): ("637189-income", "636180-proceeds", "635660-retained", "637223-gain",),
            (2, 4, 1): ("631394-exports", "630106-premiums",),
            (2, 5, -1): ("635880-income",),
            (2, 5, 1): ("630699-income",),
            (3, 5, -1): ("637310-income",),
            (3, 5, 1): ("632160-income", "630203-funds", "635119-income",),
            (3, 6, 1): (
                "631342-retained", "635181-income", "635660-income", "635119-funds",
                "630503-retained",
            ),
            (3, 7, 1): ("637025-income", "638158-income",),
            (3, 8, 1): ("638109-income",),
            (4, 6, 1): ("639585-income", "636180-proceeds", "634552-funds",),
            (4, 7, 1): ("635880-funds", "639501-funds", "631526-segments",),
            (5, 7, -1): ("637596-income", "637310-income",),
            (5, 7, 1): ("631599-funds",),
            (5, 8, 1): ("631342-income",),
        }
        self.assertEqual(len({name for names in subtotals.values() for name in names}), 91)
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_net_amounts(self):
        for (gross, cost, net), names in {
            (0, 3, 4): ("639585-income",),
            (0, 4, 5): ("639078-income", "631342-income", "639501-income", "637596-income"),
            (0, 5, 6): ("630203-income", "632842-income", "639373-income", "638882-income"),
            (0, 6, 7): ("631347-income", "632023-income"),
            (0, 7, 8): ("636402-income",),
            (2, 5, 6): ("632160-income", "635119-income"),
            (2, 6, 7): ("631342-retained", "630503-retained"),
            (2, 7, 8): ("637025-income",),
            # La Vérendrye prints a loss without a minus sign or parentheses.
            (4, 0, 5): ("639227-income",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("639585-history"), strict=True):
            self.assertEqual(column[1] - column[2] + column[3], column[4])

    def test_segments_and_credits(self):
        for name in ("636180-proceeds", "632688-segments"):
            for left, right, total in self.figures(name):
                self.assertEqual(left + right, total)
        for row in self.figures("631526-segments"):
            for i in (0, 1):
                self.assertEqual(row[i] + row[i + 2], row[i + 4])
        rows = self.figures("636180-sales")
        for sales, charges, net, income in rows:
            self.assertEqual(sales - charges, net)
        for column in zip(*rows, strict=True):
            self.assertEqual(sum(column[:-1]), column[-1])

    def test_offset_columns(self):
        rows = self.figures("631943-liabilities")
        for i in (0, 2, 4):
            self.assertEqual(rows[i][0] - rows[i + 1][0], rows[i + 1][1])
        for i in (1, 2):
            self.assertEqual(sum(row[i] for row in rows[:-1]), rows[-1][i])
        rows = self.figures("637570-income")
        self.assertEqual(rows[3][0] - rows[4][0], rows[5][1])
        for i in (1, 2):
            self.assertEqual(sum(row[i] for row in rows[:-1]), rows[-1][i])
        rows = self.figures("637570-assets")
        for items, subtotal, grand_total in ((0, 1, 2), (3, 3, 3)):
            self.assertEqual(rows[4][items] + rows[5][items], rows[6][subtotal])
            self.assertEqual(sum(row[subtotal] for row in rows[:4]) + rows[6][subtotal], rows[-1][grand_total])

    def test_percentage_change(self):
        for name in ("639627-highlights", "637189-analysis"):
            for current, previous, growth in self.figures(name):
                self.assertEqual(round((current / previous - 1) * 100), growth, name)
        for column in list(zip(*self.figures("637189-analysis"), strict=True))[:2]:
            self.assertEqual(sum(column[:3]), column[3])
            self.assertEqual(column[3] - column[4], column[5])
            self.assertEqual(column[5] + column[6], column[7])


if __name__ == "__main__":
    unittest.main()
