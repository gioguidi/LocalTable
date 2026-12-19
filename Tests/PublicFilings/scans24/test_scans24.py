"""Verify the 2.4 scan manifests and printed arithmetic offline, without a reader."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS, SCAN_SETS_23, SCAN_SETS_24, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class PaperScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = {key: json.loads(MANIFESTS[key].read_text()) for key in SCAN_SETS_24}
        cls.cases = {name: ref for data in cls.groups.values() for name, ref in references(data).items()}

    def test_locked_inputs(self):
        for name, expected in {
            "selection.md": "c17bae6ec0a78f200a358429f789ee4ef325e4b36db120f9d57ddad615d6cfba",
            "order.txt": "7afbdb72d3e72e8a813975451a24fea1596af5e8ba4891990df1a0fa19f180b5",
            "scans-dev.json": "a153aeb4ba5f9a5b9d75d31e658a6b4836ae1175379b6f2274fa1fdd39dfe2b6",
            "scans-test.json": "12e0f115742f0c185d49acd564186183894ee87e5a014564077775787ebc6e65",
            "scans-reserve.json": "e3ff6322a2f963cabaf785c4e7d213fb0ffb10c7bd2752166a0ee54c6cca3538",
        }.items():
            self.assertEqual(digest(HERE / name), expected, name)

    def test_reconstructed_dataset_locks(self):
        # Reconstruct the checksum file even on hosts without the source PDFs or Poppler.
        for key, data in self.groups.items():
            images = {name + ".png": spec["pngSha256"] for name, spec in data["tables"].items()}
            checksums = []
            for filename, obj in (("images.json", images), ("references.json", references(data))):
                raw = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()
                checksums.append(f"{sha256(raw).hexdigest()}  {filename}\n")
            checksums.extend(f"{images[name]}  images/{name}\n" for name in sorted(images))
            self.assertEqual(sha256("".join(checksums).encode()).hexdigest(), data["lockSha256"], key)

    def test_source_separation_and_order(self):
        old = [MANIFESTS[key] for key in (*SCAN_SETS, *SCAN_SETS_23)]
        old.extend(HERE.parent / path for path in ("archival/scans.json", "archival/field.json",
                                                    "independent/scans.json"))
        previous = list(json.loads((HERE.parent / "sources.json").read_text()).values())
        for path in old:
            previous.extend(json.loads(path.read_text())["reports"].values())
        seen = {r["url"].rsplit("/", 1)[0] for r in previous}
        pdfs = {r["sha256"] for r in previous}
        order = (HERE / "order.txt").read_text().splitlines()
        for block in (order[:45], order[45:]):
            self.assertEqual(block, sorted(block, key=lambda item: sha256(item.encode()).digest()))
        # Two oversized originals, a missing PDF, and a parent of an earlier issuer.
        indices = [i for i in range(44) if i not in (5, 25, 35, 41)]
        for group, expected in zip(SCAN_SETS_24, (indices[:13], indices[13:33], indices[33:]), strict=True):
            reports = list(self.groups[group]["reports"].values())
            self.assertEqual([r["index"] for r in reports], expected)
            for report in reports:
                collection = report["url"].rsplit("/", 1)[0]
                self.assertEqual(collection, "https://archive.org/download/" + order[report["index"]])
                self.assertNotIn(collection, seen)
                self.assertNotIn(report["sha256"], pdfs)
                seen.add(collection)
                pdfs.add(report["sha256"])

    def test_distinct_pages_and_scoreable_cells(self):
        pages, images = set(), set()
        for key, expected in (("scans24-dev", (26, 273, 16)), ("scans24-test", (40, 454, 20)),
                              ("scans24-reserve", (14, 133, 5))):
            data = self.groups[key]
            counts, stats = Counter(), Counter()
            for name, spec in data["tables"].items():
                report = name.split("-")[0]
                counts[report] += 1
                pages.add((report, spec["page"]))
                images.add(spec["pngSha256"])
                self.assertGreater(min(spec["page"], *spec["crop"]), 0)
                self.assertEqual(spec["dpi"], 230 if report == "newyorker1974" else 160)
                stats.update(evaluate(self.cases[name], {}))
                rows = spec["cells"][spec["headerRows"]:]
                self.assertIn(sum(any(row[1:]) for row in rows), (3, 4, 5, 6), name)
            self.assertEqual(counts, {report: 2 for report in data["reports"]})
            self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), expected)
        self.assertEqual((len(pages), len(images), len(self.cases)), (80, 80, 80))

    def columns(self, name):
        ref = self.cases[name]
        rows = ref["cells"][ref["headerRows"]:]
        # Empty values and dashes contribute zero to these sums only.
        figures = [[0 if v in ("", "—", "—0—") else amount(v)[0] for v in row[1:]]
                   for row in rows if any(row[1:])]
        return zip(*figures, strict=True)

    def test_comparison_columns(self):
        # These schedules use type style or asterisks to mark decreases.
        # Check the magnitude separately, without changing the scored cells.
        for name in ("baltimoreandohio1943-income", "elmorestores1961-income", "delawarelackawanna1957-income"):
            ref = self.cases[name]
            for label, current, prior, difference, *percent in ref["cells"][ref["headerRows"]:]:
                if not current:
                    continue
                change = amount(current)[0] - amount(prior)[0]
                self.assertEqual(abs(change), amount(difference.rstrip("*"))[0], label)
                if name != "baltimoreandohio1943-income":
                    self.assertEqual(change < 0, difference.endswith("*"), label)
                if percent:
                    self.assertEqual(round(abs(change) * 100 / amount(prior)[0], 2), Decimal(percent[0]), label)

    def test_printed_subtotals(self):
        for name in ("kayjewelry1973-funds", "baldwinlimahamilton1964-income", "baldwinlimahamilton1964-assets",
                     "vornado1969-funds", "korvette1965-income", "sooline1960-income", "cromptonandknowles1977-income",
                     "centranbancshares1977-funds", "redowl1970-funds", "monongahelarailway1968-assets",
                     "apiinstruments1968-assets", "1977teledyneincannualreport-funds", "atlantawestpoint1977-funds",
                     "rhodeswestern1968-assets", "centralrailroadnj1966-assets", "philadelphiaelectric1976a-funds",
                     "winndixie1977-funds", "wieboldtstores1975-funds", "castleandcooke1975-income",
                     "castleandcooke1975-funds"):
            for col in self.columns(name):
                self.assertEqual(sum(col[:-1]), col[-1], name)
        for name in ("richs1973-funds", "mangelstores1971-funds", "bethlehem1975-funds",
                     "monongahelarailway1968-income", "zales1977-funds", "centralrailroadnj1966-income",
                     "philadelphiaelectric1976a-income", "acmecleveland1977-funds", "graydrug1975-income",
                     "gcmurphy1975-funds", "marshallfield1976-funds"):
            for col in self.columns(name):
                self.assertEqual(sum(col[:3]), col[3], name)
        for name in ("richs1973-income", "mangelstores1971-income", "zales1977-income"):
            for sales, cost, expenses, other, total, profit in self.columns(name):
                self.assertEqual(cost + expenses + other, total, name)
                self.assertEqual(sales - total, profit, name)
        for name in ("1989networkgeneralannualreport-income", "bethlehem1975-income", "perfectfilm1968-income",
                     "genesco1977-income", "winndixie1977-income", "paramountmotors1971-income"):
            for sales, cost, gross, *_ in self.columns(name):
                self.assertEqual(sales - cost, gross, name)


if __name__ == "__main__":
    unittest.main()
