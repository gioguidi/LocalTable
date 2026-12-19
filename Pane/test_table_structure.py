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


class PeriodAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (500, 125), 255)
        self.current = {"cells": [
            ["", "Jun 30, 2025", "Jun 29, 2024"],
            ["Assets", "1,231", "325"],
            ["Debt", "(42)", "35"],
            ["Fees", "6%", "7%"]]}
        self.request = dict(tables=[self.current], lines=[], lineRects=[])
        for i, row in enumerate([["", "Jun 30,", "Jun 29,"], ["", "2025", "2024"]] +
                                self.current["cells"][1:]):
            for j, value in enumerate(row):
                if value:
                    x = (50, 350, 450)[j]
                    self.add(value, x, 12 + 25*i)

    def add(self, value, x, y):
        self.request["lines"].append([value, x, y])
        self.request["lineRects"].append([x-15, y-6, x+15, y+6])

    def propose(self):
        return layout.aligned_periods(self.image, self.request, [self.current])

    def test_preserves_each_printed_date_line_and_signed_value(self):
        result = self.propose()
        self.assertEqual(result["cells"], [["", "Jun 30,", "Jun 29,"], ["", "2025", "2024"]] +
                         self.current["cells"][1:])
        self.assertTrue(result["layoutWarning"] and result["estimated"] and result["recovered"])
        self.assertEqual(len(result["boxes"]), len(result["cells"]))

    def test_merge_detached_currency_columns_with_only_one_amount_under_each_year(self):
        self.request["lines"][:2] = []
        self.request["lineRects"][:2] = []
        self.add("$", 315, 62)
        self.add("$", 415, 62)
        self.current["cells"] = [["", "2025", "", "2024", ""],
                                 ["Assets", "$", "1,231", "$", "325"],
                                 ["Debt", "", "(42)", "", "35"], ["Fees", "", "6%", "", "7%"]]
        result = self.propose()
        self.assertEqual(result["cells"][1], ["Assets", "$ 1,231", "$ 325"])
        self.assertTrue(result["layoutWarning"])
        self.add("9", 330, 87)
        self.assertIsNone(self.propose())

    def test_no_repair_on_sign_loss_moved_value_or_separate_table(self):
        self.request["lines"][8][0] = "42"
        self.assertIsNone(self.propose())
        self.request["lines"][8][0] = "(42)"
        self.current["cells"][1], self.current["cells"][2] = self.current["cells"][2], self.current["cells"][1]
        self.assertIsNone(self.propose())
        self.request["tables"].append(self.current)
        self.assertIsNone(self.propose())

    def test_no_repair_when_the_first_cut_would_attach_a_sign_to_the_label(self):
        self.add("−", 289, 62)
        for mark in ("−", "-", "+", "(", "$", "%"):
            with self.subTest(mark=mark):
                self.request["lines"][-1][0] = mark
                self.assertIsNone(self.propose())

    def test_no_repair_on_conflicting_years_or_swapped_days(self):
        for header in (["", "Jun 30, 2024", "Jun 29, 2023"],
                       ["", "Jun 29, 2025", "Jun 30, 2024"]):
            self.current["cells"][0] = header
            self.assertIsNone(self.propose())
        self.request["lines"][:2] = []
        self.request["lineRects"][:2] = []
        self.current["cells"][0] = ["", "2024", "", "2025"]
        self.assertIsNone(self.propose())

    def test_no_repair_on_incomplete_date_or_unrelated_caption(self):
        for s in ("Jun", "Sample 30,", "Q2", "2025"):
            self.request["lines"][0][0] = s
            self.assertIsNone(self.propose())
        self.request["lines"][0][0] = "Jun 30,"
        self.request["lines"][3][0] = "2021"
        self.assertIsNone(self.propose())

    def test_no_repair_on_redaction_or_ambiguous_geometry(self):
        self.image.paste(0, (315, 60, 360, 70))
        self.assertIsNone(self.propose())
        self.image.paste(255, (315, 60, 360, 70))
        self.request["lineRects"].pop()
        self.assertIsNone(self.propose())

    def test_already_separate_dates_are_unchanged(self):
        self.current["cells"] = self.propose()["cells"]
        self.assertIsNone(self.propose())


if __name__ == "__main__":
    unittest.main()
