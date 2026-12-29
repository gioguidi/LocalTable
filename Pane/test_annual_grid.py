"""Synthetic period layouts. No private images and no access to the clipboard."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import annual_grid
import second_reader


def sample(dates=("Dec. 31, 2021", "Dec. 31, 2020"), title=True):
    image = Image.new("L", (640, 240), 255)
    data = {"tables": [{"cells": [list(dates)], "boxes": []}], "lines": [], "lineRects": []}

    def mark(text, x, y, w):
        data["lines"].append((text, x, y))
        data["lineRects"].append([x - w, y - 8, x + w, y + 8])
        for offset in range(x - w + 1, x + w - 1, 7):
            image.paste(0, (offset, y - 4, offset + 3, y + 5))

    if title:
        mark("Statement of results", 300, 16, 120)
    mark(dates[0], 440, 42, 60)
    mark(dates[1], 564, 42, 60)
    mark("Annual amounts:", 90, 68, 70)
    for i, y in enumerate((95, 125, 155, 185)):
        mark("Line " + str(i), 96, y, 35)
        if i != 2:
            mark(str(101 + i), 455, y, 24)
        mark(str(205 + i), 587, y, 24)
    return image, data, mark


class AnnualGridTests(unittest.TestCase):
    def test_title_sparse_cells_and_reversed_observations(self):
        for title in (True, False):
            image, data, _ = sample(title=title)
            data["lines"].reverse()
            data["lineRects"].reverse()
            original = deepcopy(data)
            grid = annual_grid.propose(image, data)
            self.assertEqual(original, data)
            self.assertEqual(grid["cells"][int(title)], ["", "Dec. 31, 2021", "Dec. 31, 2020"])
            self.assertEqual(grid["cells"][-2], ["Line 2", "", "207"])
            self.assertIsNone(grid["boxes"][-2][1])
            self.assertEqual(grid["cells"][-1], ["Line 3", "104", "208"])
            self.assertTrue(grid["estimated"] and grid["recovered"] and grid["layoutWarning"])

    def test_no_date_no_repair(self):
        for dates in (("2020", "2020"), ("2021", "2017"), ("USD", "USD"), ("Note 2020", "2019")):
            image, data, _ = sample(dates)
            self.assertIsNone(annual_grid.propose(image, data))

    def test_ambiguous_second_axis(self):
        image, data, mark = sample()
        mark("2023", 440, 218, 26)
        mark("2022", 564, 218, 26)
        self.assertIsNone(annual_grid.propose(image, data))

    def test_no_guessing_from_two_pairs_or_a_duplicate(self):
        image, data, mark = sample()
        mark("321", 471, 94, 8)
        self.assertIsNone(annual_grid.propose(image, data))
        image, data, _ = sample()
        for key in ("lines", "lineRects"):
            del data[key][-3:]
        self.assertIsNone(annual_grid.propose(image, data))

    def test_a_real_mask_or_ineligible_source_never_passes(self):
        image, data, _ = sample()
        for extra in ({"factor": 2}, {"lineRects": []}, {"tables": data["tables"] * 2}):
            self.assertIsNone(annual_grid.propose(image, dict(data, **extra)))
        for flag in ("redacted", "fallback"):
            guarded = deepcopy(data)
            guarded["tables"][0][flag] = True
            self.assertIsNone(annual_grid.propose(image, guarded))
        image.paste(0, (404, 148, 481, 164))
        self.assertIsNone(annual_grid.propose(image, data))

    def test_keep_an_intact_amount_sequence_despite_title_disagreement(self):
        image, data, _ = sample()
        data["tables"][0]["cells"] = annual_grid.propose(image, data)["cells"][1:]
        self.assertIsNone(annual_grid.propose(image, data))

    def test_preserve_corroborated_years_against_a_merged_fallback(self):
        image, data, _ = sample(("2021", "2020"))
        original = [
            ["Statement of results", "", ""],
            ["", "2021", "2020"],
            ["Annual amounts:", "", ""],
            ["Line 0", "101", "205"],
            ["Line 1", "102", "206"],
            ["Line 2", "", "207"],
            ["Line 3", "104", "208"],
        ]
        data["tables"] = [dict(estimated=True, cells=deepcopy(original))]
        self.assertIsNone(annual_grid.propose(image, data))
        merged = [
            [
                [[0, top, 320, bottom], [320, top, 640, bottom]]
                for top, bottom in ((0, 30), (30, 55), (55, 240))
            ]
        ]
        with (
            patch.object(second_reader.geometry, "recover", return_value=None),
            patch.object(second_reader.fast_layout, "detect", return_value=merged),
        ):
            self.assertEqual(second_reader.recover_layout(image, data)[0]["cells"][1], ["", "2021 2020"])
            tables, evidence, allow_revision = second_reader._layout(image, data, float("inf"))
        self.assertEqual(tables[0]["cells"], original)
        self.assertTrue(tables[0]["layoutWarning"] and tables[0]["recovered"])
        self.assertIsNone(tables[0]["boxes"][5][1])
        self.assertIsNotNone(tables[0]["boxes"][5][2])
        self.assertIsNone(evidence)
        self.assertFalse(allow_revision)
        self.assertEqual(data["tables"], [dict(estimated=True, cells=original)])

    def test_preservation_keeps_wrapped_lines_at_original_positions(self):
        image, data, mark = sample(("2021", "2020"))
        cells = annual_grid.propose(image, data)["cells"]
        mark("An extended description of", 132, 78, 89)
        cells.insert(3, ["An extended description of", "", ""])
        data["tables"] = [dict(estimated=True, cells=cells)]
        preserved = annual_grid.propose(image, data, collapsed=[["", "2021 2020"]])
        self.assertEqual(preserved["cells"], cells)

    def test_no_preservation_on_disagreement_or_masks(self):
        image, data, _ = sample(("2021", "2020"))
        cells = annual_grid.propose(image, data)["cells"]
        data["tables"] = [dict(estimated=True, cells=cells)]
        collapsed = [["", "2021 2020"]]
        self.assertIsNotNone(annual_grid.propose(image, data, collapsed=collapsed))
        self.assertIsNone(annual_grid.propose(image, data, collapsed=[["", "2020 2021"]]))
        for row, col, changed in (
            (0, 0, "Other"),
            (1, 2, "2019"),
            (3, 0, "Line X"),
            (4, 2, "-206"),
            (5, 1, "0"),
        ):
            other = deepcopy(data)
            other["tables"][0]["cells"][row][col] = changed
            self.assertIsNone(annual_grid.propose(image, other, collapsed=collapsed))
        for flag, value in (("redacted", True), ("estimated", False), ("boxes", [[None]])):
            other = deepcopy(data)
            other["tables"][0][flag] = value
            self.assertIsNone(annual_grid.propose(image, other, collapsed=collapsed))
        image.paste(0, (404, 148, 481, 164))
        self.assertIsNone(annual_grid.propose(image, data, collapsed=collapsed))

    def test_do_not_drop_a_conflicting_original_amount(self):
        image, data, _ = sample()
        data["tables"][0]["cells"].append(["789", ""])
        self.assertIsNone(annual_grid.propose(image, data))

    def test_long_wrapped_label_stops_before_a_section(self):
        image, data, mark = sample()
        mark("An extended description of", 132, 78, 89)
        grid = annual_grid.propose(image, data)
        self.assertEqual(grid["cells"][2][0], "Annual amounts:")
        self.assertEqual(grid["cells"][3], ["An extended description of Line 0", "101", "205"])

    def test_preserve_secondary_stub_with_physical_and_native_support(self):
        image, data, mark = sample(("2020", "2019"))
        for i, y in enumerate((95, 125, 155, 185)):
            mark("Item " + str(i), 290, y, 32)
        data["tables"][0]["cells"] = [["", "", "2020", "2019"], ["", "Item 0", "", ""]]
        grid = annual_grid.propose(image, data)
        self.assertEqual(grid["cells"][-2], ["Line 2", "Item 2", "", "207"])
        data["tables"][0]["cells"][1][1] = ""
        self.assertIsNone(annual_grid.propose(image, data))

    def test_cannot_collapse_a_sparse_second_stub(self):
        image, data, mark = sample(("2020", "2019"))
        for i, y in enumerate((95, 125)):
            mark("Memo " + str(i), 290, y, 32)
        data["tables"][0]["cells"] = [
            ["Statement of results", "", "", ""],
            ["", "", "2020", "2019"],
            ["Annual amounts:", "", "", ""],
            ["Line 0", "Memo 0", "101", "205"],
            ["Line 1", "Memo 1", "102", "206"],
            ["Line 2", "", "", "207"],
            ["Line 3", "", "104", "208"],
        ]
        self.assertIsNone(annual_grid.propose(image, data))

    def test_global_token_counts_cannot_authorize_scale_or_sign_changes(self):
        retains = annual_grid.amounts.retains_printed_values
        self.assertFalse(retains([["", "1.250"]], [["", "1,250"]]))
        self.assertFalse(retains([["", "-25", "25"]], [["", "25", "-25"]]))
        self.assertFalse(retains([["", "13 %", "13"]], [["", "13", "13%"]]))
        self.assertFalse(retains([["", "12 13"]], [["", "13"], ["", "12"]]))
        self.assertTrue(retains([["", "12 13", "$", "25"]], [["", "12", "$ 25"], ["", "13", ""]]))

    def test_run_before_legacy_layout_and_respect_deadline(self):
        image, data, _ = sample()
        with patch.object(second_reader.geometry, "recover", side_effect=AssertionError):
            tables, evidence, allow_revision = second_reader._layout(image, data, float("inf"))
        self.assertTrue(tables[0]["layoutWarning"])
        self.assertIsNone(evidence)
        self.assertFalse(allow_revision)
        with patch.object(annual_grid, "propose", side_effect=AssertionError):
            self.assertIsNone(second_reader._layout(image, data, 0)[0])


if __name__ == "__main__":
    unittest.main()
