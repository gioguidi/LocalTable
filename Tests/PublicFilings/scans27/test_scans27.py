"""Check the 2.7 paper sample, hashes, and printed arithmetic without running OCR."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_27, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = {key: json.loads(MANIFESTS[key].read_text()) for key in SCAN_SETS_27}
        cls.cases = {name: case for data in cls.groups.values() for name, case in references(data).items()}

    def test_locked_inputs(self):
        for name, expected in {
            "selection.md": "bd1fe840735a9da4a80d465e215e8ee0d399df1924c3dcc34ec240c38df290e8",
            "order.txt": "cc16b5378c4db96c1210bf5e6bd25bfec6406a9765f49064950ca27a8403f30d",
            "scans-dev.json": "7368d74796389624ce3e643ea8252a5dbcfc263002d5223b6e16e97b71fb77dc",
            "scans-test.json": "2677f4a64c67770964ee215efdfa4dd3e6c775cd496188522c98730c8a148d2b",
        }.items():
            self.assertEqual(digest(HERE / name), expected, name)

    def test_reconstructed_dataset_locks(self):
        for key, data in self.groups.items():
            images = {name + ".png": spec["pngSha256"] for name, spec in data["tables"].items()}
            checksums = []
            for filename, obj in (("images.json", images), ("references.json", references(data))):
                raw = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()
                checksums.append(f"{sha256(raw).hexdigest()}  {filename}\n")
            checksums.extend(f"{images[name]}  images/{name}\n" for name in sorted(images))
            self.assertEqual(sha256("".join(checksums).encode()).hexdigest(), data["lockSha256"], key)

    def test_distinct_reports_and_order(self):
        entries = [line.split(" ", 1) for line in (HERE / "order.txt").read_text().splitlines()]
        ids = [key for key, _ in entries]
        self.assertEqual(len(entries), 176)
        self.assertEqual(len(set(ids)), 176)
        self.assertEqual(len({creator for _, creator in entries}), 176)
        for group in (ids[::2], ids[1::2]):
            self.assertEqual(group, sorted(group, key=lambda key: sha256(key.encode()).digest()))
        # One-based positions in order.txt. See README.md for the reasons.
        excluded = {
            3, 14, 16, 18, 24, 25, 29, 31, 35, 37, 41, 46, 51, 55, 60,
            62, 66, 67, 69, 72, 75, 83, 86, 87, 88, 93, 96, 97, 102, 106,
        }
        eligible = [i for i in range(110) if i + 1 not in excluded]
        issuers, pdfs, keys = set(), set(), set()
        for group, indices in zip(SCAN_SETS_27, (eligible[:20], eligible[20:]), strict=True):
            reports = self.groups[group]["reports"]
            self.assertEqual([report["index"] for report in reports.values()], indices)
            for key, report in reports.items():
                index = report["index"]
                identifier, creator = entries[index]
                self.assertEqual(key, identifier.split("-")[1])
                self.assertEqual(report["archiveCreator"], creator)
                self.assertIn(report["archiveYear"], range(1970, 1981) if index % 2 else range(1989, 1999))
                self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")
                issuers.add(report["issuer"].casefold())
                keys.add(key)
                pdfs.add(report["sha256"])
        self.assertEqual((len(issuers), len(pdfs), len(keys)), (80, 80, 80))
        prior = [HERE.parent / "archival" / filename for filename in ("scans.json", "field.json")]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_27)
        images = {spec["pngSha256"] for data in self.groups.values() for spec in data["tables"].values()}
        for path in prior:
            data = json.loads(path.read_text())
            for key, report in data["reports"].items():
                self.assertNotIn(key, keys)
                self.assertNotIn(report["sha256"], pdfs)
                self.assertNotIn(report.get("issuer", "").casefold(), issuers)
            for spec in data["tables"].values():
                self.assertNotIn(spec["pngSha256"], images)

    def test_distinct_pages_and_scoreable_cells(self):
        pages, images = set(), set()
        for group, expected in (("scans27-dev", (40, 482, 46)), ("scans27-test", (120, 1248, 124))):
            data = self.groups[group]
            counts, stats = Counter(), Counter()
            for name, spec in data["tables"].items():
                report = name.split("-")[0]
                counts[report] += 1
                pages.add((report, spec["page"]))
                images.add(spec["pngSha256"])
                self.assertGreater(min(spec["page"], *spec["crop"]), 0)
                self.assertEqual(spec["dpi"], 160)
                width, height, xppi, yppi = spec["scan"]
                self.assertEqual((xppi, yppi), (200, 200))
                left, top, w, h = spec["crop"]
                self.assertLessEqual((left + w) * xppi, width * spec["dpi"])
                self.assertLessEqual((top + h) * yppi, height * spec["dpi"])
                stats.update(evaluate(self.cases[name], {}))
                self.assertIn(len(self.figures(name)), range(3, 10), name)
            self.assertEqual(counts, {report: 2 for report in data["reports"]})
            self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), expected)
        self.assertEqual((len(pages), len(images), len(self.cases)), (160, 160, 160))

    def figures(self, name):
        case = self.cases[name]
        result = []
        for row in case["cells"][case["headerRows"]:]:
            values = row[case["labelColumns"]:]
            if not any(amount(text) for text in values):
                continue
            # Dashes and blanks contribute zero only when checking a printed sum.
            result.append([0 if text in ("", "—", "-", "$—", "$-") else amount(text)[0] for text in values])
        return result

    def test_printed_subtotals(self):
        # Zero-based numeric rows. Sum from the first row up to the subtotal.
        sums = {
            (0, 2): (
                "634091-funds", "640477-income", "636029-income", "634112-operations",
                "640235-income", "640235-funds", "633675-income", "637327-retained",
                "629960-income", "637744-funds", "637209-income", "637131-operations",
                "637131-funds", "636109-retained", "637833-income", "633663-operations",
                "631113-income", "638905-funds", "635192-operations", "638465-funds",
                "637357-funds", "632865-income", "636295-funds", "640423-funds", "639787-income",
                "630658-income", "636357-appropriations", "634203-income", "634203-funds",
                "633103-income", "639178-funds", "630466-funds", "635984-income", "638071-income",
            ),
            (0, 3): (
                "634091-income", "638260-funds", "635640-funds", "631734-income",
                "640568-expenditures", "637270-funds", "638559-funds", "632592-funds",
                "633675-funds", "632042-funds", "637744-income", "635458-operations",
                "636136-operations", "634293-funds", "635327-funds", "634823-income",
                "632865-assets", "631059-funds", "632205-funds", "630658-funds", "639047-funds",
                "636357-revenue", "636205-funds", "635435-funds", "635984-funds",
            ),
            (0, 4): (
                "635640-income", "636744-funds", "640157-funds", "630995-funds",
                "632592-operations", "637327-assets", "629960-funds", "639328-income",
                "632292-funds", "636136-funds", "637833-funds", "637228-funds", "633141-funds",
                "631113-funds", "635192-funds", "631059-income", "633431-funds", "634664-income",
                "640405-income", "633225-funds", "639178-income",
            ),
            (0, 5): (
                "639908-funds", "633072-funds", "630424-funds", "630995-income", "632475-funds",
                "635379-income", "633663-funds", "636584-income", "635327-assets", "634823-funds",
                "639787-funds", "633973-funds", "633406-revenue", "633103-funds", "631425-funds",
                "632620-assets", "638071-assets",
            ),
            (0, 6): ("636584-funds", "631344-funds",),
            (0, 7): ("640405-funds",),
            (0, 8): ("633406-assets",),
            (1, 3): ("639908-income", "632918-funds",),
            (1, 4): (
                "631734-funds", "632292-income", "632918-operations", "633973-income",
                "633225-income",
            ),
            (1, 5): ("638905-income", "638465-income", "632205-income",),
            (1, 6): ("630466-income",),
            (1, 7): ("637357-income", "631344-income",),
            (2, 4): (
                "638260-income", "637270-income", "632475-operations", "632042-operations",
                "636109-retained", "637228-income", "638905-funds", "640423-funds", "630466-funds",
            ),
            (2, 6): ("633431-income",),
            (3, 5): (
                "636029-income", "640235-income", "637327-retained", "635327-funds",
                "632865-assets", "632205-funds", "639047-funds", "631425-income", "638071-income",
            ),
        }
        for (start, end), names in sums.items():
            for name in names:
                for values in zip(*self.figures(name), strict=True):
                    self.assertEqual(sum(values[start:end]), values[end], name)

    def test_printed_deductions(self):
        deductions = {
            (0, 2): (
                "638559-loss", "631502-operations", "632475-operations", "632042-operations",
                "632812-income", "634293-income", "637228-income", "635200-income", "631425-income",
                "635435-income",
            ),
            (0, 3): ("633072-operations",),
            (0, 5): ("639779-income", "639047-income",),
            (2, 4): ("638559-loss", "635435-income",),
            (3, 5): ("633675-income",),
        }
        for (start, end), names in deductions.items():
            for name in names:
                for values in zip(*self.figures(name), strict=True):
                    self.assertEqual(values[start] - sum(values[start + 1:end]), values[end], name)

        for name in ("639908-income", "633973-income", "633225-income"):
            for sales, *_, costs, income in zip(*self.figures(name), strict=True):
                self.assertEqual(sales - costs, income, name)
        for _, before, *_, expenses, income in zip(*self.figures("633431-income"), strict=True):
            self.assertEqual(before - expenses, income)
        # Both companies print unsigned losses.
        for income, *_, expenses, loss in zip(*self.figures("632918-operations"), strict=True):
            self.assertEqual(expenses - income, loss)
        for revenue, cost, loss, oil, interest, admin, total in zip(*self.figures("636205-income"), strict=True):
            self.assertEqual(cost - revenue, loss)
            self.assertEqual(loss - oil - interest + admin, total)

    def test_printed_column_relationships(self):
        for row in self.figures("632592-operations"):
            for offset in (0, 3):
                domestic, export, total = row[offset:offset + 3]
                self.assertEqual(domestic + export, total)
        for west, east, seaway, bridge, total, _ in self.figures("635458-operations"):
            self.assertEqual(west + east, seaway)
            self.assertEqual(seaway + bridge, total)
        for seaway, bridge, total, _ in self.figures("635458-funds"):
            self.assertEqual(seaway + bridge, total)
        # Midcon places each year's costs and net subtotal in adjacent columns.
        gross, royalties, net, *_ = self.figures("637270-income")
        for i in (0, 2):
            self.assertEqual(gross[i] - royalties[i], net[i + 1])


if __name__ == "__main__":
    unittest.main()
