"""Offline checks for collection 36. No PDFs or OCR required."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid
from filings29.test_filings29 import identities, prior_identities
from filings36 import rebuild

DIGEST = "2e5b8576310bdfee3c014f7e714c7a05822fe3f1e47c0201760c18770774c688"
MANIFEST = HERE / "financial-test.json"


def sample(issuer, lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    case = next(c for c in cases if c["issuer"] == issuer)
    start = int("before" in case)
    return grid([s.split() for s in lines], dict(case, start=start, lineCount=len(lines) - start))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual(set(HERE.glob("*.json")), {MANIFEST})
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # through collection 28
        seen.add(("ticker", "BNY"))  # Bank of New York Mellon appeared previously as BK.
        for collection in range(29, 36):
            for family in ("filings", "scans"):
                folder = HERE.parent / f"{family}{collection}"
                for path in folder.glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (20, 20, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertEqual(sum("before" in c for c in cases), 11)
        self.assertEqual(sum("unit" in c for c in cases), 3)
        self.assertEqual(sum(len(c["joins"]) for c in cases), 2)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_annual_dates_and_printed_losses(self):
        rows, headers = sample("AMC", [
            "Year Ended",
            "(In millions) December 31, 2024 December 31, 2023 December 31, 2022",
            "Domestic $ (192.4) $ (216.7) $ (685.8)",
        ])
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [
            ["", "Year Ended", "", ""],
            ["(In millions)", "December 31, 2024", "December 31, 2023", "December 31, 2022"],
            ["Domestic", "$ (192.4)", "$ (216.7)", "$ (685.8)"],
        ])

    def test_shared_units_and_leading_section(self):
        rows, headers = sample("W", [
            "December 31,", "2024 2023", "(in millions)",
            "Prepaid expenses and other current assets:", "Deferred costs in transit $ 32 $ 79",
        ])
        self.assertEqual(headers, 3)
        self.assertEqual(rows[2:], [
            ["", "(in millions)", ""],
            ["Prepaid expenses and other current assets:", "", ""],
            ["Deferred costs in transit", "$ 32", "$ 79"],
        ])

    def test_separate_dates_and_wrapped_total(self):
        rows, headers = sample("DAR", [
            "December 28, December 30,", "2024 2023",
            "Cash and cash equivalents $ 75,973 $ 126,502", "Restricted cash 37,579 292",
            "Restricted cash included in other long-term assets 103,755 137,656",
            "Total cash, cash equivalents and restricted cash shown in the statement",
            "of cash flows $ 217,307 $ 264,450",
        ])
        self.assertEqual((headers, len(rows)), (2, 6))
        self.assertEqual(rows[0], ["", "December 28,", "December 30,"])
        self.assertTrue(rows[-1][0].endswith("statement of cash flows"))
        self.assertEqual(rows[-1][1:], ["$ 217,307", "$ 264,450"])

    def test_printed_percentages(self):
        rows, headers = sample("WMS", ["2024 2023 2022", "Dividend yield 0.58% 0.48% 0.3%"])
        self.assertEqual(headers, 1)
        self.assertEqual(rows[1], ["Dividend yield", "0.58%", "0.48%", "0.3%"])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "WMS.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed WMS\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
