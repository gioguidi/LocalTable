"""Offline checks for the 2.6 filing manifests. No PDFs or OCR required."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings26 import rebuild

# Tables, issuers, multi-line headers, and SHA-256 of each complete manifest.
EXPECTED = {
    "financial-dev": (35, 10, 22, "9bfed2f73ea269f0808cb1e2839f2fa61e82b91097989b794470a254a6540824"),
    "financial-test": (75, 22, 59, "b591345281c3e2f312a3009a1c36025479a158d7e2dda399315225eca89cdb81"),
}


def earlier_sets():
    # The first fixtures used company names as keys instead of tickers.
    original = json.loads((HERE.parent / "sources.json").read_bytes())
    yield {"reports": original}
    for folder in ("independent", "expansion", "filings22", "filings23", "filings24", "filings25"):
        for path in (HERE.parent / folder).glob("*.json"):
            yield json.loads(path.read_bytes())


class FilingTests(unittest.TestCase):
    def test_new_issuers_and_distinct_tables(self):
        self.assertEqual(set(rebuild.GROUPS), set(EXPECTED))
        self.assertEqual({p.stem for p in HERE.glob("*.json")}, set(EXPECTED))
        tickers = set("AAPL META WMT DAL KO K AMZN MSFT".split())
        urls, reports, grids, images = set(), set(), set(), set()
        for prior in earlier_sets():
            for ticker, source in prior["reports"].items():
                tickers.add(ticker.upper())
                urls.add(source["url"])
                reports.add(source["sha256"])
            for case in prior.get("cases", []):
                images.add(case["pngSha256"])
                grids.add(case["gridSha256"])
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
                for value, seen in ((ticker.upper(), tickers), (source["url"], urls), (source["sha256"], reports)):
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

    def test_changed_pdf_leaves_no_dataset(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "TROW.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed TROW\.pdf"):
                rebuild.rebuild("financial-dev", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
