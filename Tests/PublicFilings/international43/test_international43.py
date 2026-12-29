"""Check the frozen stress sample and its numeric conventions without PDFs or OCR."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings29.test_filings29 import identities, prior_identities
from independent import amount
from international43.rebuild import encode, normalize, projected, rebuild, score_cells

DIGEST = "5bcc93feb64facf3b5bcc608cc00dba045e548b4781ddec45644e760c3b787b9"
MANIFEST = HERE / "international-test.json"


class InternationalTests(unittest.TestCase):
    def test_isolated_sources_and_images(self):
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())
        for n in range(29, 44):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (10, 10, 144))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(hashlib.sha256(encode(images)).hexdigest(), data["files"]["images.json"])

    def test_grid_boundaries(self):
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=case["issuer"]):
                left, top, right, bottom = case["points"]
                x = [left, *case["cuts"], right]
                y = [top, *case["rowCuts"], bottom]
                self.assertEqual(x, sorted(set(x)))
                self.assertEqual(y, sorted(set(y)))
                self.assertTrue(0 < case["labelColumns"] < len(x) - 1)
                self.assertTrue(0 < case["headerRows"] < len(y) - 1)
                self.assertTrue(all(0 <= i < case["headerRows"] for i in case["titles"]))
                for row, first, last in case.get("spans", []):
                    self.assertTrue(0 <= row < case["headerRows"])
                    self.assertTrue(0 <= first < last < len(x) - 1)

    def test_conversion_and_scorer_agree(self):
        for printed, us, expected in (
                ("1.234", "1,234", "1234"), ("1,234", "1.234", "1.234"),
                ("– 1.545,6", "-1,545.6", "-1545.6"), ("− 1 056,2", "-1,056.2", "-1056.2"),
                ("+ 0,0", "+0.0", "0"), ("-3", "-3", "-3"),
                ("19,6 %", "19.6%", "0.196"), ("100,00%", "100.00%", "1"),
                ("15 001 100,20", "15,001,100.20", "15001100.2")):
            with self.subTest(printed=printed):
                self.assertEqual(normalize(printed), us)
                self.assertEqual(amount(us), (Decimal(expected), "%" in printed))
        for blank in ("", "-", "–", "—"):
            self.assertEqual(normalize(blank), blank)
            self.assertIsNone(amount(blank))

    def test_reject_ambiguous_or_malformed_body_tokens(self):
        for printed in ("1,4,5", "1.0", "2,123.00", "1.100 250,00", "+", "5,", "1O0"):
            with self.assertRaises(ValueError):
                normalize(printed)

    def test_labels_and_periods_are_not_numeric_targets(self):
        printed = [["in Mio.", "Anhang", "2024"], ["EBIT", "9.", "1.435,7"]]
        self.assertEqual(score_cells(printed, 1, 2),
                         [["in Mio.", "Anhang", "2024"], ["EBIT", "9.", "1,435.7"]])
        self.assertEqual(printed[1][2], "1.435,7")

    def test_shared_heading_and_split_sign(self):
        spec = dict(points=[0, 0, 60, 30], cuts=[20, 40], rowCuts=[10, 20],
                    titles=[0], spans=[[1, 1, 2]])
        words = [("Trade", 24, 0, 38, 6), ("in", 22, 10, 26, 15), ("%", 42, 10, 50, 15),
                 ("1,2", 28, 20, 38, 27), ("–", 21, 21, 23, 26), ("outside", 61, 20, 80, 25)]
        self.assertEqual(projected(words, spec), [["Trade", "", ""], ["", "in %", ""],
                                                 ["", "– 1,2", ""]])

    def test_changed_source_and_existing_folder(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "AUR.pdf").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Missing or changed AUR"):
                rebuild(sources, sources / "out")
            self.assertFalse((sources / "out").exists())
            with self.assertRaisesRegex(ValueError, "fresh output folder"):
                rebuild(sources, sources)


if __name__ == "__main__":
    unittest.main()
