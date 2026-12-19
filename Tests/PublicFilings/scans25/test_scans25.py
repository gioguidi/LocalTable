"""Check the 2.5 paper sample, hashes, and printed arithmetic without running OCR."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_25, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = {key: json.loads(MANIFESTS[key].read_text()) for key in SCAN_SETS_25}
        cls.cases = {name: case for data in cls.groups.values() for name, case in references(data).items()}

    def test_locked_inputs(self):
        for name, expected in {
            "selection.md": "a93fd3d71436e9a4833f3be2cab9837d186615f845d7bae5f5250e8129f092f8",
            "order.txt": "dd0d4ce8b45b11e83c3e0239cc185f17f8fb656344e5341afb17a17e451e687e",
            "scans-dev.json": "5e95bf36b0dcdc5f37fe567b542690f0042a7bf3e24dfef8093cae39f4c9d178",
            "scans-test.json": "5256c6086fc245fab6b9853d84b2871a63d4627be20165b1c137a11d9d94ff2b",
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
        order = (HERE / "order.txt").read_text().splitlines()
        self.assertEqual(len(set(order)), 75)
        self.assertEqual(order, sorted(order, key=lambda name: sha256(name.encode()).digest()))
        # Exclude the illustrated history (12) and previously sampled Toronto-Dominion (17).
        eligible = [i for i in range(52) if i not in (12, 17)]
        issuers, pdfs = set(), set()
        for group, indices in zip(SCAN_SETS_25, (eligible[:15], eligible[15:]), strict=True):
            reports = self.groups[group]["reports"]
            self.assertEqual(list(reports), [order[i] for i in indices])
            for key, report in reports.items():
                self.assertEqual(order[report["index"]], key)
                self.assertEqual(report["url"], f"https://archive.org/download/{key}/{key}.pdf")
                issuers.add(report["issuer"])
                pdfs.add(report["sha256"])
        self.assertEqual((len(issuers), len(pdfs)), (50, 50))

    def test_distinct_pages_and_scoreable_cells(self):
        pages, images = set(), set()
        for group, expected in (("scans25-dev", (30, 291, 9)), ("scans25-test", (70, 687, 28))):
            data = self.groups[group]
            counts, stats = Counter(), Counter()
            for name, spec in data["tables"].items():
                report = name.split("-")[0]
                counts[report] += 1
                pages.add((report, spec["page"]))
                images.add(spec["pngSha256"])
                self.assertGreater(min(spec["page"], *spec["crop"]), 0)
                self.assertEqual(spec["dpi"], 280 if report == "Conf2654_1977" else 160)
                stats.update(evaluate(self.cases[name], {}))
                self.assertIn(len(self.figures(name)), (3, 4, 5, 6), name)
            self.assertEqual(counts, {report: 2 for report in data["reports"]})
            self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), expected)
        self.assertEqual((len(pages), len(images), len(self.cases)), (100, 100, 100))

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
        # The two indices count only rows with amounts, starting at zero. The second
        # index is the printed subtotal, after the last summand.
        subtotals = {
            (0, 2): (
                "Plac1853_1977-income", "Bank2740_1977-assets", "Conu1507_1977-funds", "Kien0455_1977-assets",
                "Cana4506_1977-income", "Amer2888_1977-income", "Bank2735_1977-assets", "Cana2028_1977-funds",
                "Enex4450_1977-funds", "Cana0510_1977-income", "Stua1382_1977-operations", "Moor0356_1977-funds",
            ),
            (0, 3): (
                "Texa1306_1977-income", "Page1628_1977-income", "Page1628_1977-funds", "West2202_1977-income",
                "Guar1784_1977-funds", "Cana1631_1977-income", "Witc0805_1977-income", "Witc0805_1977-funds",
                "Summ1366_1977-funds", "Sask2700_1977-assets", "Kien0455_1977-funds", "Tors0448_1977-income",
                "Hard0008_1977-funds", "Gulf1726_1977-income", "Ward2339_1977-funds", "Conf2654_1977-operations",
                "Fath2317_1977-funds", "Hand0015_1977-funds", "Bank2735_1977-income", "Reed2420_1977-funds",
                "Phil1439_1977-funds", "Peop1438_1977-funds",
            ),
            (0, 4): (
                "Texa1306_1977-funds", "Drum2756_1977-funds", "Fede2310_1977-funds", "Guar1784_1977-income",
                "Dove2291_1977-funds", "Gens1809_1977-funds", "Summ1366_1977-income", "Tors0448_1977-funds",
                "Gulf1726_1977-funds", "QBro1858_1977-funds", "CaeI2810_1977-funds", "Cana4506_1977-funds",
                "Some0104_1977-assets", "Tara1185_1977-assets", "Tara1185_1977-funds", "Camp2806_1977-funds",
            ),
            (0, 5): (
                "Plac1853_1977-funds", "Cana1631_1977-funds", "IACL1452_1977-funds", "Silv1155_1977-operations",
                "StLa2709_1977-funds", "Amer2888_1977-funds", "Gene1344_1977-assets",
            ),
            (1, 3): (
                "Bank2740_1977-funds", "Reed2420_1977-income", "Enex4450_1977-operations", "Moor0356_1977-income",
            ),
            (1, 4): (
                "Simc1158_1977-income", "QBro1858_1977-income", "BMRT2861_1977-income", "Gene1344_1977-income",
            ),
            (1, 5): (
                "Drum2756_1977-income", "West2202_1977-funds", "Camp2802_1977-income", "Stra1378_1977-income",
                "Ward2339_1977-income", "Fath2317_1977-income", "CaeI2810_1977-income", "Phil1439_1977-income",
                "Peop1438_1977-income",
            ),
            (2, 5): (
                "Fede2310_1977-income",
            ),
            (3, 5): (
                "Kien0455_1977-assets", "Gulf1726_1977-income",
            ),
        }
        for (first, total), names in subtotals.items():
            for name in names:
                for values in zip(*self.figures(name), strict=True):
                    self.assertEqual(sum(values[first:total]), values[total], name)

    def test_deductions(self):
        for name in ("Dove2291_1977-income", "Unit0135_1977-income", "Hand0015_1977-income"):
            for start, deduction, subtotal, cost, result in zip(*self.figures(name), strict=True):
                self.assertEqual(start - deduction, subtotal, name)
                self.assertEqual(subtotal - cost, result, name)
        for name in ("Mari2853_1977-funds", "Hard0008_1977-income", "Cana2042_1977-income"):
            for start, deduction, subtotal, *_ in zip(*self.figures(name), strict=True):
                self.assertEqual(start - deduction, subtotal, name)
        for name in ("QBro1858_1977-income", "BMRT2861_1977-income", "Gene1344_1977-income"):
            for sales, _, _, _, expenses, profit in zip(*self.figures(name), strict=True):
                self.assertEqual(sales - expenses, profit, name)
        for name in ("Reed2420_1977-income", "Enex4450_1977-operations", "Moor0356_1977-income"):
            for sales, _, _, expenses, profit in zip(*self.figures(name), strict=True):
                self.assertEqual(sales - expenses, profit, name)
        for local, distance, other, losses, total in zip(*self.figures("Mari2853_1977-income"), strict=True):
            self.assertEqual(local + distance + other - losses, total)
        for source, _, _, used, change in zip(*self.figures("Bank2740_1977-funds"), strict=True):
            self.assertEqual(used - source, change)
        for _, _, _, revenue, intercompany, net in zip(*self.figures("Tors0448_1977-income"), strict=True):
            self.assertEqual(revenue - intercompany, net)

    def test_offset_subtotals(self):
        # Printed amounts and their subtotals use adjacent columns within each year.
        *items, total = self.figures("Unit0135_1977-funds")
        _, first, second, subtotal, claims, admin = self.figures("IACL1452_1977-income")
        for col in (0, 2):
            self.assertEqual(sum(row[col] for row in items), total[col + 1])
            self.assertEqual(first[col] + second[col], subtotal[col])
            self.assertEqual(subtotal[col] + claims[col] + admin[col], admin[col + 1])

    def test_printed_discrepancies(self):
        # Preserve the two non-balancing subtotals in the Stuart House report.
        for name, differences in (("Stua1382_1977-operations", (90000, 0)), ("Stua1382_1977-funds", (0, 70))):
            rows = self.figures(name)
            applicable = rows[3:] if name.endswith("operations") else rows
            for values, delta in zip(zip(*applicable, strict=True), differences, strict=True):
                self.assertEqual(sum(values[:-1]) - values[-1], delta, name)


if __name__ == "__main__":
    unittest.main()
