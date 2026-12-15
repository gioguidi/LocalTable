"""Check frozen manifests and synthetic word boxes without PDFs, OCR, or network access."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from expansion import rebuild


class ExpansionTests(unittest.TestCase):
    def test_fixed_sets_have_unique_issuers_pages_grids_and_pixels(self):
        issuers, documents, pages, grids, pixels = set(), set(), set(), set(), set()
        for split, reports, images, labels in (("main", 12, 120, 823), ("sealed", 3, 30, 203)):
            data = json.loads((HERE / f"{split}.json").read_text())
            self.assertEqual((data["dpi"], len(data["reports"]), len(data["cases"])),
                             (110, reports, images))
            for key, item in data["reports"].items():
                self.assertNotIn(key, issuers)
                self.assertNotIn(item["sha256"], documents)
                self.assertRegex(item["url"], r"^https://[^?#@]+$")
                self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")
                issuers.add(key)
                documents.add(item["sha256"])
            counts, hashes = Counter(), {}
            positions = 0
            for case in data["cases"]:
                key, page = case["issuer"], case["page"]
                self.assertIn(key, data["reports"])
                self.assertNotIn((key, page), pages)
                self.assertGreater(page, 0)
                self.assertGreaterEqual(case["start"], 0)
                pages.add((key, page))
                counts[key] += 1
                x, y, width, height = case["crop"]
                self.assertTrue(x >= 0 and y >= 0 and 0 < width <= 1600 and 40 <= height <= 860)
                self.assertEqual(case["joins"], sorted(set(case["joins"])))
                self.assertTrue(all(2 <= i < case["lineCount"] for i in case["joins"]))
                positions += case["lineCount"] - 1 - len(case["joins"])
                for field, seen in (("gridSha256", grids), ("pngSha256", pixels)):
                    self.assertRegex(case[field], r"^[0-9a-f]{64}$")
                    self.assertNotIn(case[field], seen)
                    seen.add(case[field])
                hashes[f"{key.lower()}-p{page:03}.png"] = case["pngSha256"]
            self.assertEqual(set(counts), set(data["reports"]))
            self.assertLessEqual(max(counts.values()), 12)
            self.assertEqual(positions, labels)
            raw = (json.dumps(hashes, indent=2) + "\n").encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), data["files"]["images.json"])
            self.assertRegex(data["files"]["references.json"], r"^[0-9a-f]{64}$")

    def test_positions_round_trip_wrapped_label_and_accounting_marks(self):
        lines = [["Other"], ["In", "millions", "Dec", "31,", "2024", "Dec", "31,", "2023"],
                 ["Holdings", "(1)"], ["Current", "and"], ["deferred", "$", "(145", ")", "$", "—"],
                 ["Rates", ".", ".", ".", "3.4", "%", "5.2%"], ["Excluded"]]
        cells = rebuild.grid(lines, {"start": 1, "lineCount": 5, "joins": [3]})
        self.assertEqual(cells, [["In millions", "Dec 31, 2024", "Dec 31, 2023"],
                                 ["Holdings (1)", "", ""],
                                 ["Current and deferred", "$ (145)", "$ —"],
                                 ["Rates", "3.4%", "5.2%"]])
        self.assertEqual(rebuild.label(["U.S.", ".", ".", "."]), "U.S.")
        self.assertEqual(rebuild.header(["2024", "2023", "2022"]), ["", "2024", "2023", "2022"])
        with self.assertRaises(ValueError):
            rebuild.grid(lines, {"start": 1, "lineCount": 5, "joins": [4]})

    def test_bbox_line_grouping_uses_coordinates(self):
        words = b"""<html><page>
            <word xMin="36" yMin="4" yMax="14">50</word>
            <word xMin="36" yMin="14" yMax="24">70</word>
            <word xMin="6" yMin="6" yMax="16">Interest</word>
            <word xMin="6" yMin="14" yMax="24">Costs</word>
            </page></html>"""
        with patch.object(rebuild.subprocess, "check_output", return_value=words):
            self.assertEqual(rebuild.page_lines("test.pdf", 1), [["Interest", "50"], ["Costs", "70"]])

    def test_hash_mismatch_rejected_before_any_external_tool(self):
        with TemporaryDirectory() as tmp, patch.object(rebuild.subprocess, "run") as run:
            folder = Path(tmp)
            (folder / "NVDA.pdf").write_bytes(b"Different annual report")
            with self.assertRaisesRegex(ValueError, "NVDA.pdf"):
                rebuild.rebuild("main", folder, folder / "out")
            with self.assertRaisesRegex(ValueError, "Different native grid"):
                rebuild.verify_grid(folder / "NVDA.pdf", {"page": 3, "gridSha256": "0" * 64}, [], 110)
            self.assertFalse((folder / "out").exists())
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
