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

DIGEST = "a57738ae4c12b0a541a4b9d4f8440bee8838a3f48b547477c70c33d8744dd0a3"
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
        for n in range(29, 43):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (30, 30, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(len(images), len(cases))
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_income_header_precedes_units_and_wrapped_label(self):
        rows, headers = sample("OC", "Twelve Months Ended December 31,",
                               "(In millions, except per share amounts) 2024 2023 2022",
                               "Net earnings $ 647 $ 1,196 $ 1,241", "Shares 86.9 90.1 96.6",
                               "Restricted shares 0.9 0.9 1.1", "Weighted-average number of shares",
                               "used for diluted earnings per share 87.8 91.0 97.7")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[1], ["(In millions, except per share amounts)", "2024", "2023", "2022"])
        self.assertEqual(rows[5], ["Weighted-average number of shares used for diluted earnings per share",
                                  "87.8", "91.0", "97.7"])

    def test_label_footnote_and_printed_dash(self):
        rows, headers = sample("KNX", "December 31,", "2024 2023", "(In thousands)",
                               "Less: outstanding borrowings 1 (459,200) (527,000)",
                               "Less: outstanding letters of credit (27,167) —")
        self.assertEqual(headers, 3)
        self.assertEqual(rows[2], ["", "(In thousands)", ""])
        self.assertEqual(rows[3], ["Less: outstanding borrowings 1", "(459,200)", "(527,000)"])
        self.assertEqual(rows[4][1:], ["(27,167)", "—"])

    def test_zero_and_parentheses_survive(self):
        rows, headers = sample("MSTR", "2024 2023 2022",
                               "Decrease related to settlement with tax authorities 0 0 (40)")
        self.assertEqual(headers, 1)
        self.assertEqual(rows[1][1:], ["0", "0", "(40)"])

    def test_amount_rows_exclude_units_sections_and_continuations(self):
        count = 0
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=case["issuer"]):
                first = case["yearRow"] + 1 + int("unit" in case)
                end = case["yearRow"] + case["lineCount"] - len(case["joins"])
                sections = case["sectionRows"]
                self.assertEqual(sections, sorted(set(sections)))
                self.assertTrue(all(first <= i < end for i in sections))
                populated = end - first - len(sections)
                self.assertTrue(3 <= populated <= 10)
                count += populated
        self.assertEqual(count, 181)

    def test_shared_heading_annotations(self):
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=case["issuer"]):
                self.assertEqual(case["yearRow"], int("before" in case))
                if case["periodCell"]:
                    self.assertLessEqual(case["periodCell"][0], case["yearRow"])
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
