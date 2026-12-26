"""Check the 2.7 financial samples offline without PDFs or OCR."""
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
from filings27 import rebuild

# Excerpts, issuers, multiple header rows, and full manifest checksums.
EXPECTED = {
    "financial-dev": (30, 11, 24, "3adf9adbbdaf4f37b954aa7f82f6c936049d414e5e5a2b3d50cf31b71bebfcff"),
    "financial-test": (90, 33, 68, "106727f4c1cc95d19cebdb05423cb5978ff97c73362e6cca0491180313928afa"),
}


def earlier_sets():
    sources = json.loads((HERE.parent / "sources.json").read_bytes())
    yield {"reports": sources}
    for folder in ("independent", "expansion", "filings22", "filings23", "filings24", "filings25", "filings26"):
        for path in (HERE.parent / folder).glob("*.json"):
            yield json.loads(path.read_bytes())


def identities(data):
    for ticker, source in data["reports"].items():
        yield "ticker", ticker.upper()
        yield "source", source["url"]
        yield "report", source["sha256"]
    for case in data.get("cases", []):
        yield "grid", case["gridSha256"]
        yield "image", case["pngSha256"]


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_unique_grids(self):
        # The earliest sources used filenames instead of ticker symbols.
        seen = {("ticker", t) for t in "AAPL META WMT DAL KO K AMZN MSFT".split()}
        for data in earlier_sets():
            seen.update(identities(data))
        self.assertEqual(set(rebuild.GROUPS), set(EXPECTED))
        self.assertEqual({p.stem for p in HERE.glob("*.json")}, set(EXPECTED))
        for group, (size, issuers, multiple, digest) in EXPECTED.items():
            raw = (HERE / (group + ".json")).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, group)
            data = json.loads(raw)
            for identity in identities(data):
                self.assertNotIn(identity, seen)
                seen.add(identity)
            entries = data["cases"]
            counts = Counter(c["issuer"] for c in entries)
            self.assertEqual((len(entries), len(counts), data["dpi"]), (size, issuers, 110))
            self.assertEqual(set(counts), set(data["reports"]))
            self.assertLessEqual(max(counts.values()), 3)
            self.assertEqual(sum("before" in c or "unit" in c for c in entries), multiple)
            files = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in entries}
            self.assertEqual(len(files), size)
            encoded = (json.dumps(files, indent=2) + "\n").encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_repeated_dates_stay_above_their_years(self):
        lines = [["December", "31,", "December", "31,"], ["2024", "2023"], ["Sales", "19", "23"]]
        spec = dict(start=1, lineCount=2, joins=[], before=[0, 2, 2])
        rows, headers = grid(lines, spec)
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [["", "December 31,", "December 31,"], ["", "2024", "2023"], lines[-1]])

    def test_altered_report_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "TYL.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed TYL\.pdf"):
                rebuild.rebuild("financial-dev", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
