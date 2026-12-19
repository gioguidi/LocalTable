"""Check the 2.4 manifests offline, without the source PDFs or OCR."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings24 import rebuild

# Excerpts, issuers, multi-line headers, and SHA-256 of the full manifest.
EXPECTED = {
    "financial-dev": (35, 9, 26, "6592d7923de2bcc79d8bef68fd3251ea93a17aa5fe5a857b14eb7ebe868f9374"),
    "financial-test": (50, 13, 33, "b65f1d8b309a72c929d9e18e36bce676ec759d5d0e891157d8544cc413f7f39a"),
    "financial-reserve": (15, 4, 11, "79c377a133cbbb44d350f1bc01068b246a96b52160b3f5b9940bba5c501f817f"),
}


class FilingTests(unittest.TestCase):
    def test_frozen_split(self):
        self.assertEqual(set(rebuild.annual.GROUPS), set(EXPECTED))
        self.assertEqual({p.stem for p in HERE.glob("*.json")}, set(EXPECTED))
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
            files = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
            self.assertEqual(len(files), tables)
            encoded = (json.dumps(files, indent=2) + "\n").encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_fresh_issuers_reports_and_tables(self):
        # The oldest sources use descriptive filenames in place of ticker symbols.
        issuers = set("AAPL META WMT DAL KO K AMZN MSFT".split())
        early = json.loads((HERE.parent / "independent/filings.json").read_text())["reports"]
        issuers.update(ticker.upper() for ticker in early)
        reports = list(early.values()) + list(json.loads((HERE.parent / "sources.json").read_text()).values())
        hashes = {r["sha256"] for r in reports}
        images, grids = set(), set()
        for folder in ("expansion", "filings22", "filings23", "filings24"):
            for path in (HERE.parent / folder).glob("*.json"):
                data = json.loads(path.read_bytes())
                for ticker, report in data["reports"].items():
                    self.assertNotIn(ticker.upper(), issuers)
                    self.assertNotIn(report["sha256"], hashes)
                    issuers.add(ticker.upper())
                    hashes.add(report["sha256"])
                for case in data["cases"]:
                    for field, seen in (("pngSha256", images), ("gridSha256", grids)):
                        self.assertNotIn(case[field], seen)
                        seen.add(case[field])

    def test_changed_report_leaves_no_dataset(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "LVS.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed LVS\.pdf"):
                rebuild.annual.rebuild("financial-dev", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
