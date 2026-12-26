"""Audit paper collection 28 and its transcriptions offline without any OCR."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_28, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["scans28-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        self.assertEqual(SCAN_SETS_28, ("scans28-test",))
        for filename, expected in {
            "selection.md": "668c1774c9824d10e55b1087362df24c85e647bf7b0985915530c32682b0369d",
            "order.txt": "6cab41a4aa4baf23bfd0dad734cf1cc4fb5b912b897ae4a440edf0784ed36e3f",
            "scans-test.json": "04d9154467e0f61f53b329a8716e3823079713bd8d78ba3b7004d5d35f340551",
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
        self.assertEqual(len(ids), 209)
        self.assertEqual(len(set(ids)), 209)
        self.assertEqual(len({creator for _, creator in entries}), 209)
        # 89 older records alternate with the first 89 of 120 newer ones.
        for group in (ids[:178:2] + ids[178:], ids[1:178:2]):
            self.assertEqual(group, sorted(group, key=lambda key: sha256(key.encode()).digest()))
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            1, 3, 5, 7, 9, 13, 18, 19, 21, 23, 27, 29, 31, 34, 37, 38, 42,
            46, 56, 60, 61, 64, 70, 71, 72, 78, 80, 85, 87, 88, 95, 101, 104,
            107, 110, 112, 113, 114, 116, 119, 121, 122, 123, 124, 127, 128,
            130, 135, 143, 148, 149,
        }
        reports = self.data["reports"]
        expected = [i for i in range(152) if i + 1 not in excluded]
        self.assertEqual([report["index"] for report in reports.values()], expected)
        for key, report in reports.items():
            index = report["index"]
            identifier, creator = entries[index]
            self.assertEqual(key, identifier.split("-")[1])
            self.assertEqual(report["archiveCreator"], creator)
            self.assertIn(report["archiveYear"], range(1960, 1970) if index % 2 else range(1981, 1989))
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")

    def test_disjoint_from_earlier_paper_sets(self):
        reports = self.data["reports"]
        issuers = {report["issuer"].casefold() for report in reports.values()}
        pdfs = {report["sha256"] for report in reports.values()}
        images = {spec["pngSha256"] for spec in self.data["tables"].values()}
        self.assertEqual((len(issuers), len(pdfs), len(images)), (101, 101, 200))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_28)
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
        expected = {key: 1 if key in ("631578", "634467") else 2 for key in self.data["reports"]}
        self.assertEqual(counts, expected)
        self.assertEqual(len(pages), 200)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (200, 2049, 120))

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            # Normick Perron repeats labels in English on the right.
            values = row[case["labelColumns"]:-1 if name.startswith("634270-") else None]
            if not any(amount(text) for text in values):
                continue
            # Treat dashes and blanks as zero only in the arithmetic checks.
            result.append([0 if text in ("", "—", "-", "$—", "$-") else amount(text)[0] for text in values])
        return result

    def test_subtotals(self):
        # Numeric rows are zero-based. Each key gives the start, subtotal, and
        # coefficient for the rows in between (+1 for sums, -1 for deductions).
        subtotals = {
            (0, 2, -1): (
                "630386-income", "638771-income", "634981-assets", "640408-income",
                "634742-assets", "637530-income", "634944-income", "630221-income",
                "635815-income", "631283-income", "635572-income", "636490-income",
                "630194-income", "639060-income", "640183-income", "637845-income",
                "635254-income", "637282-income", "634339-income", "633709-income",
            ),
            (0, 2, 1): (
                "635179-income", "635179-retained", "634467-income", "631531-income",
                "631531-funds", "635884-segments", "633790-income", "633790-funds",
                "632637-income", "636626-income", "634530-income", "635148-income",
                "635077-income", "635216-income", "632898-income", "635495-assets",
                "636490-funds", "633438-income", "633438-retained", "631166-income",
                "639281-income", "636124-surplus", "639486-assets", "639486-income",
                "633506-income", "633506-retained", "632987-income", "632987-funds",
                "635254-funds", "636397-retained", "632873-funds",
            ),
            (0, 3, -1): ("636075-retained",),
            (0, 3, 1): (
                "632242-income", "636601-income", "631578-retained", "638213-income",
                "630734-income", "630734-funds", "630576-funds", "633922-income",
                "630760-income", "639876-funds", "635656-funds", "634373-funds",
                "630386-funds", "633562-funds", "632637-funds", "636626-funds",
                "634530-funds", "636723-income", "635077-funds", "637530-funds",
                "635815-funds", "639161-income", "631283-funds", "632132-funds",
                "639474-income", "638793-income", "639060-funds", "631216-reserve",
                "639574-funds", "630182-income", "630182-funds", "630324-income",
                "639543-funds", "640255-funds", "631393-income",
            ),
            (0, 4, 1): (
                "634544-assets", "633901-assets", "634008-income", "638823-assets",
                "639611-income", "634981-income", "636723-funds", "640408-retained",
                "640439-income", "640439-funds", "631300-funds", "634944-funds",
                "630221-funds", "630960-assets", "637534-income", "635495-income",
                "634948-assets", "635572-assets", "638793-funds", "640183-funds",
                "631216-income", "639574-income", "633095-funds", "637282-assets",
                "630888-assets", "638174-assets", "636343-income", "639829-liabilities",
            ),
            (0, 5, 1): (
                "633922-funds", "639720-assets", "630567-assets", "633565-assets",
                "635216-assets", "633744-assets", "637534-assets", "639349-funds",
                "632132-assets", "636785-income", "630194-funds", "639281-funds",
                "636397-assets", "630324-funds", "634339-assets", "639829-assets",
            ),
            (0, 6, 1): (
                "640380-assets", "633457-assets", "632616-funds", "633901-income",
                "630212-funds", "630567-income", "638771-funds", "640491-assets",
                "631166-funds", "636124-income", "634270-funds", "639543-income",
            ),
            (0, 7, 1): (
                "634008-assets", "632898-funds", "640065-funds", "637845-assets",
            ),
            (1, 3, 1): ("639720-income", "638823-income", "630614-income"),
            (1, 4, 1): ("631300-income", "630960-income", "634948-liabilities"),
            (1, 5, 1): (
                "636075-income", "634373-income", "639161-assets", "639349-income",
                "633095-income", "640255-income",
            ),
            (1, 6, 1): (
                "632616-income", "635828-income", "640491-income", "634270-income",
                "632873-income",
            ),
            (1, 7, 1): ("632916-income", "630888-income"),
            (2, 4, -1): (
                "635179-income", "630386-income", "635572-income", "633438-retained",
                "640183-income",
            ),
            (2, 4, 1): (
                "634376-income", "635656-income", "634981-assets", "631283-income",
                "630194-income", "635254-funds", "637282-income",
            ),
            (2, 5, 1): ("633562-income", "633438-income", "635254-income"),
            (2, 6, 1): (
                "633457-income", "633744-income", "634742-assets", "634944-income",
            ),
            (2, 7, 1): ("632987-funds",),
            (2, 8, 1): ("639876-income",),
            (3, 5, -1): ("636601-income",),
            (3, 5, 1): (
                "635884-segments", "639876-funds", "633562-funds", "635815-income",
                "630375-assets",
            ),
            (3, 6, 1): ("632637-funds", "631283-funds", "640255-funds"),
            (3, 8, 1): ("632132-funds",),
            (4, 6, -1): ("635495-income",),
            (4, 6, 1): ("635572-income", "635254-funds"),
            (4, 7, 1): ("631393-income",),
        }
        self.assertEqual(len({name for names in subtotals.values() for name in names}), 173)
        for (start, end, sign), names in subtotals.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[start] + sign * sum(column[start + 1:end]), column[end], name)

    def test_cross_column_totals(self):
        for old, delta, total in self.figures("640380-expenditures"):
            self.assertEqual(old + delta, total)
        rows = self.figures("632242-assets")
        self.assertEqual(rows[1][0] + rows[2][0], rows[2][1])
        rows = self.figures("634376-income")
        self.assertEqual(rows[0][0] + rows[1][0], rows[2][1])
        self.assertEqual(rows[0][2] + rows[1][2], rows[2][2])
        for name in ("633565-income", "630212-income"):
            rows = self.figures(name)
            for i in range(0, len(rows[0]), 2):
                self.assertEqual(sum(row[i] for row in rows[1:-1]), rows[-2][i + 1])
                self.assertEqual(rows[0][i + 1] - rows[-2][i + 1], rows[-1][i + 1])
        for name, start in (("638213-assets", 0), ("639474-assets", 1)):
            rows = self.figures(name)
            for source, target in ((0, 1), (2, 2)):
                self.assertEqual(sum(row[source] for row in rows[start:-1]), rows[-1][target])
        rows = self.figures("635828-expenditures")
        for i in (0, 5):
            self.assertEqual(sum(row[i] for row in rows[:-1]), rows[-1][i])
        self.assertEqual(rows[-1][0], rows[-1][4])
        self.assertEqual(sum(rows[-1][5:]), rows[-1][4])

    def test_signed_and_mixed_totals(self):
        for column in zip(*self.figures("633457-income"), strict=True):
            self.assertEqual(column[1] - column[6], column[7])
        for name in ("630576-income", "634742-income"):
            for column in zip(*self.figures(name), strict=True):
                self.assertEqual(sum(column[:3]) - column[3], column[4])
        # Aquitaine prints a loss without a minus sign or parentheses.
        for column in zip(*self.figures("637530-income"), strict=True):
            self.assertEqual(column[3] - column[2], column[4])
        rows = self.figures("638174-income")
        for i in (0, 2):
            self.assertEqual(sum(row[i] for row in rows[:-1]), rows[-1][i])
        self.assertEqual(round((rows[-1][0] / rows[-1][2] - 1) * 100, 1), rows[-1][1])


if __name__ == "__main__":
    unittest.main()
