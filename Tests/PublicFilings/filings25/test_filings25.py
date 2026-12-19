"""Check the development and blind filing sets offline without PDFs or OCR."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid
from filings25 import rebuild

# Excerpts, issuers, multi-line headers, and SHA-256 of the complete manifest.
EXPECTED = {
    "financial-dev": (40, 11, 25, "a78704bdb201f2ec15d127f87188331b1a3a420354d925d9a0a7929e9a7c226e"),
    "financial-test": (80, 20, 57, "96a220ae3744b4a0fe3808dab709cc76ed4ff476ca2dfd777399e7134081d0bc"),
}


class FilingTests(unittest.TestCase):
    def test_separate_companies_and_unique_excerpts(self):
        self.assertEqual({p.stem for p in HERE.glob("*.json")}, set(EXPECTED))
        self.assertEqual(set(rebuild.GROUPS), set(EXPECTED))
        issuers, urls, reports, images, grids = set(), set(), set(), set(), set()
        for group, (tables, firms, multiline, digest) in EXPECTED.items():
            raw = (HERE / (group + ".json")).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, group)
            data = json.loads(raw)
            cases = data["cases"]
            counts = Counter(c["issuer"] for c in cases)
            self.assertEqual((len(cases), len(counts), data["dpi"]), (tables, firms, 110))
            self.assertEqual(set(counts), set(data["reports"]))
            self.assertLessEqual(max(counts.values()), 4)
            self.assertEqual(sum("before" in c or "unit" in c for c in cases), multiline)
            for ticker, source in data["reports"].items():
                self.assertTrue(source["url"].startswith("https://"))
                for value, seen in ((ticker, issuers), (source["url"], urls), (source["sha256"], reports)):
                    self.assertNotIn(value, seen)
                    seen.add(value)
            files = {}
            for case in cases:
                name = f"{case['issuer'].lower()}-p{case['page']:03}.png"
                self.assertNotIn(name, files)
                files[name] = case["pngSha256"]
                for key, seen in (("pngSha256", images), ("gridSha256", grids)):
                    self.assertNotIn(case[key], seen)
                    seen.add(case[key])
            encoded = (json.dumps(files, indent=2) + "\n").encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_footnotes_follow_their_years(self):
        lines = [["In", "millions", "2024", "(1)", "2023", "(2)", "2022"],
                 ["Revenue", "8", "7", "6"]]
        spec = dict(start=0, lineCount=2, joins=[], years=[2, 2, 2, 1])
        cells, headers = grid(lines, spec)
        self.assertEqual(headers, 1)
        self.assertEqual(cells[0], ["In millions", "2024 (1)", "2023 (2)", "2022"])
        self.assertEqual(cells[1], lines[1])
        with self.assertRaisesRegex(ValueError, "Period heading"):
            grid(lines, dict(spec, years=[2, 2, 2, 2]))

    def test_changed_pdf_leaves_no_dataset(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "BAX.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed BAX\.pdf"):
                rebuild.rebuild("financial-dev", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
