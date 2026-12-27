"""Offline checks for collection 34. No PDFs or OCR required."""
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
from filings34 import rebuild

DIGEST = "7797ce18efef6637fd367057cd2a06db4a18d6a262d6e6c0734d868c274d5647"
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
        for collection in range(29, 34):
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
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (40, 40, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertEqual(sum("before" in c for c in cases), 26)
        self.assertEqual(sum("unit" in c for c in cases), 5)
        self.assertEqual(sum(len(c["joins"]) for c in cases), 8)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_signs_follow_the_printed_cells(self):
        rows, headers = sample("PHM", [
            "Years Ended December 31,", "2024 2023 2022", "SG&A:",
            "Northeast $ (94,925) $ (85,666) $ (86,559)",
        ])
        self.assertEqual(headers, 2)
        self.assertEqual(rows[2:], [
            ["SG&A:", "", "", ""],
            ["Northeast", "$ (94,925)", "$ (85,666)", "$ (86,559)"],
        ])
        losses, headers = sample("UFCS", ["2024 2023 2022", "Gross realized losses 9,401 707 1,857"])
        self.assertEqual(headers, 1)
        self.assertEqual(losses[1], ["Gross realized losses", "9,401", "707", "1,857"])

    def test_individual_dates_and_printed_dashes(self):
        rows, headers = sample("BOOT", [
            "March 30, April 1, March 26,", "(in thousands) 2024 2023 2022", "Foreign — — —",
        ])
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [
            ["", "March 30,", "April 1,", "March 26,"],
            ["(in thousands)", "2024", "2023", "2022"],
            ["Foreign", "—", "—", "—"],
        ])

    def test_wrapped_section_and_two_wrapped_labels(self):
        rows, headers = sample("NRG", [
            "For the Year Ended December 31,", "(In millions) 2024 2023 2022",
            "Cash paid for amounts included in the measurement of", "lease liabilities:",
            "Operating cash flows from operating leases $ 190 $ 195 $ 183",
            "Financing cash flows from finance leases 8 7 5",
            "Right-of-use assets obtained in exchange for new finance", "lease liabilities 13 17 3",
            "Right-of-use assets obtained in exchange for new", "operating lease liabilities 69 52 28",
        ])
        self.assertEqual((headers, len(rows)), (2, 7))
        self.assertTrue(rows[2][0].endswith("of lease liabilities:"))
        self.assertEqual(rows[2][1:], ["", "", ""])
        self.assertTrue(rows[5][0].endswith("finance lease liabilities"))
        self.assertEqual(rows[5][1:], ["13", "17", "3"])
        self.assertTrue(rows[6][0].endswith("new operating lease liabilities"))
        self.assertEqual(rows[6][1:], ["69", "52", "28"])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "NWL.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed NWL\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
