"""Offline projection and fail-closed checks. No trained model required."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import table_structure as layout


class FinancialGridTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (300, 120), 255)
        self.tables = [{"cells": [["", "2024 2023"], ["A", "730 200"], ["B", "(60) 402"]]}]
        self.grid = [["", "2024", "2023"], ["Sales", "730", "200"], ["Costs", "(60)", "402"]]
        self.request = dict(tables=self.tables, scanPNG=base64.b64encode(b"test").decode(),
                            lines=[], lineRects=[])
        for i, row in enumerate(self.grid):
            for j, text in enumerate(row):
                if text:
                    x, y = 50 + j * 100, 20 + i * 40
                    self.request["lines"].append([text, x, y])
                    self.request["lineRects"].append([x - 15, y - 6, x + 15, y + 6])
        self.boxes = [["table", [0, 0, 300, 120], .95]]
        for i in range(3):
            self.boxes.append(["row", [0, 40*i, 300, 40*(i+1)], .91])
            self.boxes.append(["column", [100*i, 0, 100*(i+1), 120], .92])

    def project(self):
        return layout.project(self.image, self.request, self.tables, self.boxes)

    def test_only_the_transcript_supplies_figures(self):
        self.assertTrue(layout.eligible(self.request, self.tables))
        table = self.project()
        self.assertEqual(table["cells"], self.grid)
        self.assertEqual(table["boxes"][1][2], [200, 40, 300, 80])
        self.assertTrue(table["layoutWarning"] and table["recovered"] and table["estimated"])
        self.assertFalse(layout.eligible(self.request, [table]))
        self.assertIsNone(layout.project(self.image, self.request, [table], self.boxes))

    def test_title_and_years_in_a_single_band(self):
        self.request["lines"].append(["Fiscal year", 45, 5])
        self.request["lineRects"].append([0, 0, 90, 10])
        self.assertEqual(self.project()["cells"], [["Fiscal year", "", ""]] + self.grid)

    def test_wrapped_labels_do_not_add_rows_to_intact_native_columns(self):
        self.tables[0]["cells"] = [["Item", "One", "Two"], ["Sales", "730", "200"]]
        self.assertIsNone(self.project())
        self.tables[0]["estimated"] = True
        self.assertEqual(self.project()["cells"], self.grid)

    def test_ambiguous_structure_or_multiple_tables_preserves_draft(self):
        self.boxes.append(self.boxes[0])
        self.assertIsNone(self.project())
        self.boxes.pop()
        self.boxes[2][2] = .79
        self.assertIsNone(self.project())
        self.boxes[2][2] = .99
        self.boxes[2][1][2] = 270
        self.assertIsNone(self.project())

    def test_amounts_cannot_merge_or_vanish(self):
        self.tables[0]["cells"] = self.grid + [["Extra", "3", "5"]]
        self.assertIsNone(self.project())
        self.tables[0]["cells"] = [["bad grid"]]
        self.request["lines"].append(["47", 157, 60])
        self.request["lineRects"].append([141, 47, 175, 70])
        self.assertIsNone(self.project())

    def test_protect_masks_and_misaligned_transcripts(self):
        self.tables[0]["boxes"] = [[[100, 40, 200, 80]]]
        self.image.paste(0, (110, 48, 175, 68))
        self.assertIsNone(self.project())
        self.request["lineRects"].pop()
        self.assertFalse(layout.eligible(self.request, self.tables))

    @patch("table_structure.subprocess.run")
    @patch("table_structure.third_reader.available", return_value=True)
    @patch.object(Path, "is_file", return_value=True)
    def test_bounded_optional_worker(self, exists, available, run):
        def try_worker(budget):
            return layout.propose(self.image, self.request, self.tables, time.monotonic() + budget)

        self.assertIsNone(try_worker(2))
        run.assert_not_called()
        run.return_value.stdout = json.dumps(self.boxes).encode()
        self.assertEqual(try_worker(6)["cells"], self.grid)
        args, options = run.call_args
        self.assertEqual(options["input"], b"test")
        self.assertIn("-IBS", args[0])
        self.assertLessEqual(options["timeout"], 2.3)
        self.assertEqual(options["env"]["ORT_DISABLE_TELEMETRY"], "1")
        self.assertNotIn("PYTHONPATH", options["env"])
        run.return_value.stdout = b"invalid"
        self.assertIsNone(try_worker(6))
        run.side_effect = subprocess.TimeoutExpired("worker", 1)
        self.assertIsNone(try_worker(6))
        run.reset_mock()
        available.return_value = False
        self.assertIsNone(try_worker(6))
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
