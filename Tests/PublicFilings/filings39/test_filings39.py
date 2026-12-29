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

DIGEST = "63f030c86e70c324f2b44dd7986eab359eb106be1f510526c8b182715712bebf"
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
        for n in range(29, 39):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (20, 20, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_left_aligned_period_and_two_wrapped_labels(self):
        rows, headers = sample("IDT", "Year ended July 31", "(in thousands) 2024 2023 2022",
                               "Balance, beginning of period $ 1,632 $ 1,501 $ 2,743",
                               "Upward adjustment 130 — —", "Redemption for",
                               "release assessment (877) — (1,230)", "Purchase — — 100",
                               "Adjustment for", "similar investment 309 131 (103)")
        self.assertEqual((headers, len(rows)), (2, 7))
        self.assertEqual(rows[0], ["Year ended July 31", "", "", ""])
        self.assertEqual(rows[1], ["(in thousands)", "2024", "2023", "2022"])
        self.assertEqual(rows[4], ["Redemption for release assessment", "(877)", "—", "(1,230)"])
        self.assertEqual(rows[6], ["Adjustment for similar investment", "309", "131", "(103)"])

    def test_label_number_and_three_decimal_amounts(self):
        rows, headers = sample("LTC", "Year Ended December 31,", "2024 2023 2022",
                               "Return of capital 0.535 — —", "Unrecaptured Section 1250 gain — 0.744 0.502",
                               "Total $ 2.280 $ 2.280 $ 2.280")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[3], ["Unrecaptured Section 1250 gain", "—", "0.744", "0.502"])
        self.assertEqual(rows[4][1:], ["$ 2.280", "$ 2.280", "$ 2.280"])

    def test_stacked_section_headings_leave_amounts_blank(self):
        rows, headers = sample("MGM", "December 31,", "2024 2023", "ASSETS", "Current assets",
                               "Cash and cash equivalents $ 2,415,532 $ 2,927,833")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[2:4], [["ASSETS", "", ""], ["Current assets", "", ""]])
        self.assertEqual(rows[4][1:], ["$ 2,415,532", "$ 2,927,833"])

    def test_wrapped_section_header_keeps_the_next_row(self):
        rows, headers = sample("SBH", "For the Year Ended September 30,", "2024 2023",
                               "Cash paid for amounts included in the measurement of lease",
                               "liabilities:", "Operating cash flows – operating leases $ 178,950 $ 182,405")
        self.assertEqual(headers, 2)
        self.assertTrue(rows[2][0].endswith("lease liabilities:"))
        self.assertEqual(rows[2][1:], ["", ""])
        self.assertEqual(rows[3][1:], ["$ 178,950", "$ 182,405"])

    def test_printed_total_survives_rounding_difference(self):
        rows, headers = sample("BR", "Years Ended June 30,", "2024 2023 2022", "(in millions)",
                               "Current:", "U.S. Federal $ 205.8 $143.2 $ 25.4",
                               "Foreign 63.9 45.4 45.4", "U.S. State 29.4 26.5 11.7",
                               "Total current 299.0 215.1 82.4")
        self.assertEqual(headers, 3)
        self.assertEqual(rows[2], ["", "(in millions)", "", ""])
        # The displayed 2024 components sum to 299.1.
        self.assertEqual([row[1] for row in rows[4:]], ["$ 205.8", "63.9", "29.4", "299.0"])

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
