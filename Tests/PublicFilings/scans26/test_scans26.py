"""Check the 2.6 paper sample, hashes, and printed arithmetic without running OCR."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_26, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = {key: json.loads(MANIFESTS[key].read_text()) for key in SCAN_SETS_26}
        cls.cases = {name: case for data in cls.groups.values() for name, case in references(data).items()}

    def test_locked_inputs(self):
        for name, expected in {
            "selection.md": "fa8bac7fdbe5227e2c780b7386e493cfb7339abb243b5969b89e4eb732c0a54d",
            "order.txt": "a66a263ada9f0d7aa55b67d5077c08a9480dc3cbcf428f4aba7ac5455856b966",
            "scans-dev.json": "5bcf4b527c9ca0d2026d2c7b1d1a8d9611fd5a95b1ca4ec4195c6ee1a05caa7b",
            "scans-test.json": "97bce6873053cbe049e93970efc8e0b7cc782757e37ffeba9d2d5455ecbb0393",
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
        order = [key for key, _ in entries]
        self.assertEqual(len(set(order)), 110)
        self.assertEqual(order, sorted(order, key=lambda key: sha256(key.encode()).digest()))
        # One-based candidate positions, with reasons in README.md.
        excluded = {2, 6, 7, 11, 12, 16, 26, 30, 39, 40, 42, 48, 51, 53, 60}
        eligible = [i for i in range(65) if i + 1 not in excluded]
        issuers, pdfs, prefixes = set(), set(), set()
        for group, indices in zip(SCAN_SETS_26, (eligible[:15], eligible[15:]), strict=True):
            reports = self.groups[group]["reports"]
            self.assertEqual(list(reports), [order[i] for i in indices])
            for key, report in reports.items():
                self.assertEqual(entries[report["index"]], [key, report["issuer"]])
                self.assertEqual(report["url"], f"https://archive.org/download/{key}/{key}.pdf")
                issuers.add(report["issuer"])
                pdfs.add(report["sha256"])
                prefixes.add(key.split("_")[0])
        self.assertEqual((len(issuers), len(pdfs), len(prefixes)), (50, 50, 50))
        archive = HERE.parent / "archival"
        prior = [archive / "scans.json", archive / "field.json"]
        prior.extend(path for group, path in MANIFESTS.items() if group not in SCAN_SETS_26)
        for path in prior:
            for key, report in json.loads(path.read_text())["reports"].items():
                self.assertNotIn(key.split("_")[0], prefixes)
                self.assertNotIn(report["sha256"], pdfs)

    def test_distinct_pages_and_scoreable_cells(self):
        pages, images = set(), set()
        for group, expected in (("scans26-dev", (30, 288, 17)), ("scans26-test", (70, 710, 62))):
            data = self.groups[group]
            counts, stats = Counter(), Counter()
            for name, spec in data["tables"].items():
                report = name.split("-")[0]
                counts[report] += 1
                pages.add((report, spec["page"]))
                images.add(spec["pngSha256"])
                self.assertGreater(min(spec["page"], *spec["crop"]), 0)
                self.assertEqual(spec["dpi"], 160)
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
        # Zero-based numeric rows. Sum from the first row up to the subtotal.
        sums = {
            (0, 2): (
                "GHIM1825_1980-income", "Merc2314_1982-assets", "Tomb1259_1981-income", "Tran0446_1983-income",
                "Tran0446_1983-funds", "BASF2741_1981-income", "Graf2152_1980-income", "Mols0529_1981-income",
                "Imas1454_1987-funds", "Knee0266_1987-operations", "Petr3352_1988-funds",
                "Tels3245_1983-income", "Dyle2771_1980-income", "Sava3306_1985-income", "Czar2454_1980-funds",
                "Unit0118_1981-operations", "Bato0110_1981-funds", "Scin2696_1980-retained",
                "NOVA0928_1986-funds", "Unic1788_1980-funds", "Cana1498_1981-assets", "Dono2281_1980-income",
                "Dono2281_1980-funds",
            ),
            (0, 3): (
                "Pere0310_1983-loss", "Trap0296_1986-loss", "Tomb1259_1981-funds", "Chur2277_1980-income",
                "Onta1577_1980-income", "Onta1577_1980-funds", "Phoe1432_1980-funds", "Bene1647_1986-income",
                "Petr3352_1988-income", "Eldo4477_1981-funds", "Fede0248_1985-income", "Fede0248_1985-funds",
                "Edmo0243_1984-loss", "Unic1788_1980-income", "Cana1498_1981-income", "Nort0278_1987-funds",
                "Scur2710_1980-income",
            ),
            (0, 4): (
                "GHIM1825_1980-assets", "GMRe2158_1980-operations", "GMRe2158_1980-funds",
                "Trap0296_1986-funds", "Merc2314_1982-income", "Cana2045_1982-funds", "Chur2277_1980-assets",
                "Skla1149_1980-assets", "Popu1431_1980-funds", "Dofa2048_1980-funds", "Knee0266_1987-funds",
                "Edmo0240_1984-funds", "Gold2137_1981-assets", "Czar2454_1980-income", "Hali0019_1980-funds",
                "Gold3954_1984-income", "Gold3954_1984-funds", "Bato0110_1981-income", "Scur2710_1980-funds",
            ),
            (0, 5): (
                "Brit1186_1986-funds", "Stan1077_1982-operations", "DowC2760_1980-funds",
                "Bras1519_1984-income", "Scin2696_1980-assets", "Nort0278_1987-income",
            ),
            (1, 3): (
                "Bene1647_1986-assets", "Mass2860_1983-income", "Sava3306_1985-funds",
            ),
            (1, 4): (
                "Popu1431_1980-income", "Exte4498_1981-income",
            ),
            (1, 5): (
                "Skla1149_1980-income", "Dofa2048_1980-income", "Cana2817_1983-operations",
                "DowC2760_1980-income",
            ),
            (2, 4): (
                "Dyle2771_1980-income",
            ),
            (2, 5): (
                "BASF2741_1981-assets",
            ),
            (3, 5): (
                "Merc2314_1982-assets", "Phoe1432_1980-funds", "Sava3306_1985-income", "Nort0278_1987-funds",
            ),
        }
        for (start, end), names in sums.items():
            for name in names:
                for values in zip(*self.figures(name), strict=True):
                    self.assertEqual(sum(values[start:end]), values[end], name)

    def test_printed_deductions(self):
        for start, names in (
            (0, ("Cana2045_1982-income", "Brit1186_1986-income", "Phoe1432_1980-income",
                 "Imas1454_1987-income", "Sobe1131_1980-income", "Hali0019_1980-income")),
            (2, ("BASF2741_1981-income", "Phoe1432_1980-income", "Imas1454_1987-income",
                 "Hali0019_1980-income", "Scin2696_1980-retained")),
        ):
            for name in names:
                for values in zip(*self.figures(name), strict=True):
                    self.assertEqual(values[start] - values[start + 1], values[start + 2], name)
        # Net loss appears as an unsigned deduction in both years.
        for loss, *charges, result in zip(*self.figures("Tels3245_1983-funds"), strict=True):
            self.assertEqual(sum(charges) - loss, result)

    def test_printed_discrepancies(self):
        # Keep the two one-dollar differences in the 1983 column on PDF page 26.
        for i, row in enumerate(self.figures("Edmo0240_1984-income")):
            revenue, prior_revenue, cost, prior_cost, income, prior_income = row
            self.assertEqual(revenue - cost, income)
            self.assertEqual(prior_income - (prior_revenue - prior_cost), (0, 0, 1, 0, -1)[i])


if __name__ == "__main__":
    unittest.main()
