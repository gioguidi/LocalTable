"""Verify the frozen report identities and tricky headings without OCR or PDFs."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid, rebuild
from filings29.test_filings29 import identities, prior_identities

DIGEST = "dc4a72ca5e259ebcbff14ae13fb5a5d26d7ae694139b746f477681aceaaf9a9f"
MANIFEST = HERE / "financial-test.json"


def sample(ticker, *lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    spec = next(c for c in cases if c["issuer"] == ticker)
    start = int("before" in spec)
    return grid([line.split() for line in lines],
                dict(spec, start=start, lineCount=len(lines) - start))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # Through collection 28.
        seen.add(("ticker", "BNY"))  # Previously reported as BK.
        for n in range(29, 41):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (8, 8, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_scale_below_full_dates(self):
        rows, headers = sample("PRU", "December 31, 2024 December 31, 2023",
                               "(in millions)", "Allowance for credit losses (468) (372)")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[0], ["", "December 31, 2024", "December 31, 2023"])
        self.assertEqual(rows[1], ["", "(in millions)", ""])
        self.assertEqual(rows[2][1:], ["(468)", "(372)"])

    def test_repeated_labels_keep_their_own_sections(self):
        rows, headers = sample("OSK", "Year Ended December 31,", "2024 2023 2022",
                               "Depreciation and amortization:", "Access $ 66.3 $ 55.1 $ 37.4",
                               "Vocational 83.1 52.2 25.3", "Defense (a) 25.6 29.5 22.3",
                               "Corporate and Other (a) 25.1 23.1 22.6", "Consolidated $ 200.1 $ 159.9 $ 107.6",
                               "Capital expenditures (b) :", "Access $ 117.0 $ 112.3 $ 65.7")
        case = next(c for c in json.loads(MANIFEST.read_bytes())["cases"] if c["issuer"] == "OSK")
        self.assertEqual(headers, 2)
        self.assertEqual(case["sectionRows"], [i for i in range(headers, len(rows)) if not any(rows[i][1:])])
        self.assertEqual(rows[3], ["Access", "$ 66.3", "$ 55.1", "$ 37.4"])
        self.assertEqual(rows[9], ["Access", "$ 117.0", "$ 112.3", "$ 65.7"])

    def test_printed_dashes_and_negatives(self):
        rows, headers = sample("SLGN", "2024 2023 2022", "(Dollars in thousands)",
                               "Less:", "Other pension (income) expense (4,110) 3,614 (47,494)",
                               "Equity in earnings of affiliates, net of tax 685 — —")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[2], ["Less:", "", "", ""])
        self.assertEqual(rows[3][1:], ["(4,110)", "3,614", "(47,494)"])
        self.assertEqual(rows[4][1:], ["685", "—", "—"])

    def test_shared_heading_annotations(self):
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=case["issuer"]):
                self.assertEqual(case["yearRow"], int("before" in case))
                self.assertEqual(case["periodCell"], [0, 1] if "before" in case else None)
                if "unit" in case:
                    self.assertEqual(case["unitCell"], [case["yearRow"] + 1, case["unit"]])
                elif case["unitCell"]:
                    self.assertEqual(case["unitCell"][1], 0)
                    self.assertLessEqual(case["unitCell"][0], case["yearRow"])

    def test_changed_source_leaves_no_output(self):
        ticker = next(iter(json.loads(MANIFEST.read_bytes())["reports"]))
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / (ticker + ".pdf")).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Missing or changed " + ticker):
                rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
