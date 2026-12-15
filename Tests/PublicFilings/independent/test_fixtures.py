"""Check the pinned manifests without downloading reports, invoking OCR, or opening Excel."""
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import independent
import prepare


class ManifestTests(unittest.TestCase):
    def test_source_coverage_and_reference_counts(self):
        for group, sources, images, amounts, blanks, dashes in (
                ("filings", 4, 12, 248, 64, 8), ("scans", 3, 6, 96, 18, 0)):
            with self.subTest(group=group):
                data = json.loads((HERE / f"{group}.json").read_text())
                self.assertEqual(len(data["reports"]), sources)
                self.assertEqual(len(data["tables"]), images)
                self.assertRegex(data["referenceSha256"], r"^[a-f0-9]{64}$")
                for source in data["reports"].values():
                    self.assertTrue(source["url"].startswith("https://"))
                    self.assertRegex(source["sha256"], r"^[a-f0-9]{64}$")
                totals = Counter()
                hashes = set()
                for name, spec in data["tables"].items():
                    self.assertIn(name.split("-")[0], data["reports"])
                    self.assertGreater(spec["page"], 0)
                    self.assertRegex(spec["pngSha256"], r"^[a-f0-9]{64}$")
                    hashes.add(spec["pngSha256"])
                    x, y, w, h = spec["crop"]
                    self.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
                    if group == "scans":
                        self.assertLessEqual(x+w, spec["native"][0])
                        self.assertLessEqual(y+h, spec["native"][1])
                    else:
                        self.assertEqual(spec["dpi"], 110)
                        self.assertEqual(len(spec["cells"]), 11)
                    offset = 0
                    for r, row in enumerate(spec["cells"]):
                        self.assertEqual(len(row), len(spec["cells"][0]))
                        if group == "filings":
                            first, last = row[0]
                            self.assertTrue(offset <= first < last)
                            offset = last
                        else:
                            self.assertIsInstance(row[0], str)
                        if r >= spec["headerRows"]:
                            for text in row[1:]:
                                if independent.amount(text) is not None:
                                    totals["amounts"] += 1
                                else:
                                    self.assertIn(text, ("", "—"))
                                    totals[text] += 1
                self.assertEqual(len(hashes), images)
                self.assertEqual((totals["amounts"], totals[""], totals["—"]), (amounts, blanks, dashes))

    def test_changed_pdf_stops_before_rendering(self):
        with TemporaryDirectory() as folder, patch.object(prepare, "crop") as render:
            sources = Path(folder)
            work = sources / "out"
            (sources / "hd.pdf").write_bytes(b"Different release")
            with self.assertRaisesRegex(ValueError, "hd.pdf"):
                prepare.prepare("filings", sources, work)
            render.assert_not_called()
            self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
