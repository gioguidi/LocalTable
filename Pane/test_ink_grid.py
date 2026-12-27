"""Synthetic checks of the local, image-first proposal. No saved OCR required."""
import base64
from copy import deepcopy
from io import BytesIO
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image

import ink_grid
import second_reader


def fixture():
    # Draw simulated glyph strokes so the detector must find both gutters
    # without using the (intentionally incomplete) draft or installed fonts.
    image = Image.new("L", (460, 190), 235)
    lines, rects, cells = [], [], []

    def label(value, left, right, y):
        for x in range(left, right-2, 5):
            image.paste(47, (x, y-5, x+3, y+5))
        lines.append([value, (left+right)//2, y])
        rects.append([left, y-5, right, y+5])

    label("Units by site", 60, 395, 14)
    label("Quarter to date", 220, 445, 35)
    image.paste(65, (5, 65, 455, 66))
    for i, row in enumerate([["Name", "East", "West"], ["Morning", "210", "(54)"],
                             ["Noon", "32", "70"], ["Evening", "505", "36"],
                             ["Night", "55", "28"], ["Weekend", "12", "66"]]):
        y = 55+24*i
        for field, a, b in zip(row, (20, 230, 365), (151, 298, 442)):
            label(field, a, b, y)
        cells.append(row)
    data = {"tables": [{"cells": cells, "boxes": []}], "lines": lines, "lineRects": rects}
    return image, data


class InkGridTests(unittest.TestCase):
    def proposal(self, image, data):
        return ink_grid.propose(image, data, data["tables"])

    def test_caption_recovery_without_periods(self):
        image, data = fixture()
        original = deepcopy(data)
        grid = self.proposal(image, data)
        self.assertIsNotNone(grid)
        self.assertTrue(grid["recovered"] and grid["estimated"] and grid["layoutWarning"])
        self.assertEqual(grid["cells"][:2], [["Units by site", "", ""], ["", "Quarter to date", ""]])
        self.assertEqual(grid["cells"][2:], data["tables"][0]["cells"])
        self.assertEqual(data, original)
        self.assertEqual(grid["boxes"][0][1:], [None, None])
        for _, x, y in data["lines"]:
            crops = [b for row in grid["boxes"] for b in row if b]
            self.assertEqual(sum(l <= x < r and t <= y < b for l, t, r, b in crops), 1)

    def test_equal_or_more_complete_native_grid_wins(self):
        image, data = fixture()
        grid = self.proposal(image, data)
        data["tables"] = [grid]
        self.assertIsNone(self.proposal(image, data))
        grid["cells"].append(["Extra", "72", "55"])
        self.assertIsNone(self.proposal(image, data))

    def test_explicit_and_pixel_masks(self):
        image, data = fixture()
        data["tables"][0]["redacted"] = ["1:1"]
        self.assertIsNone(self.proposal(image, data))
        del data["tables"][0]["redacted"]
        # The bar straddles the gutter and may evade a per-cell check.
        image.paste(0, (301, 72, 366, 80))
        self.assertIsNone(self.proposal(image, data))

    def test_bad_geometry_or_multiple_tables(self):
        image, data = fixture()
        for change in ({"factor": 3}, {"tables": data["tables"]*2}, {"lineRects": []}):
            self.assertIsNone(self.proposal(image, dict(data, **change)))
        data["lineRects"][0][0] = -1
        self.assertIsNone(self.proposal(image, data))

    def test_strip_without_any_text_and_outside_line(self):
        image, data = fixture()
        lines, rects = data["lines"], data["lineRects"]
        self.assertIsNone(self.proposal(image, dict(data, lines=lines[1:], lineRects=rects[1:])))
        lines[-1][1] = image.width
        self.assertIsNone(self.proposal(image, data))

    def test_no_grid_in_plain_or_ruled_background(self):
        image, data = fixture()
        image.paste(255, (0, 0, *image.size))
        self.assertIsNone(self.proposal(image, data))
        for y in range(10, image.height, 15):
            image.paste(0, (0, y, image.width, y+1))
        self.assertIsNone(self.proposal(image, data))

    def test_amended_cell_crops_reach_the_second_reader(self):
        image, data = fixture()
        png = BytesIO()
        image.save(png, "PNG")
        data["scanPNG"] = base64.b64encode(png.getvalue()).decode()
        with patch.object(second_reader.geometry, "recover", return_value=None), \
                patch.object(second_reader, "recover_layout", return_value=None), \
                patch.object(second_reader.table_structure, "propose", return_value=None), \
                patch.object(second_reader, "scan_one", return_value=None) as scan, \
                patch.object(second_reader.verify, "corroborate"), \
                patch.object(second_reader.verify, "review_grid_amounts"):
            result = second_reader.check(data)
        scan.assert_called_once()
        amended = scan.call_args.args[1]
        self.assertTrue(result["grids"][0]["layoutWarning"])
        self.assertEqual(amended["cells"][3][2], "(54)")
        left, top, right, bottom = amended["boxes"][3][2]
        self.assertTrue(298 <= left <= 365 and right >= 442)
        self.assertTrue(60 <= top <= 74 and 84 <= bottom <= 98)

    def test_duplicate_label_alone_cannot_displace_a_complete_draft(self):
        image, data = fixture()
        data["tables"][0]["cells"][:0] = [["Units by site Quarter to date", "", ""]]
        self.assertIsNone(self.proposal(image, data))

    def test_partial_caption_spanning_disjoint_lanes(self):
        data = {"lines": [["Class", 165, 12], ["Region", 45, 28], ["Area", 135, 44],
                          ["Rate", 28, 62], ["56", 140, 62], ["71", 243, 62]],
                "lineRects": [[110, 6, 236, 18], [14, 22, 76, 35], [111, 38, 161, 50],
                              [4, 56, 70, 67], [126, 56, 153, 67], [230, 56, 256, 67]]}
        cells, _ = ink_grid._project(data, [0, 100, 200, 300], [0, 20, 36, 54, 80], 11)
        self.assertEqual(cells, [["", "Class", ""], ["Region", "Area", ""], ["Rate", "56", "71"]])

    def test_keep_time_for_cell_reader(self):
        image, data = fixture()
        png = BytesIO()
        image.save(png, "PNG")
        data["scanPNG"] = base64.b64encode(png.getvalue()).decode()
        with patch.dict(os.environ, {"LOCALTABLE_SCAN_DEADLINE": "0"}), \
                patch.object(ink_grid, "propose") as propose:
            self.assertEqual(second_reader.check(data), [None])
            propose.assert_not_called()


if __name__ == "__main__":
    unittest.main()
