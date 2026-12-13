"""Exercise formatting with synthetic images only. Run after preparing the local OCR vendor."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "dist/pane/ocr-vendor")]
from PIL import Image
import visual_style


def hints(image, table):
    return {(s["r"], s["c"]): s for s in visual_style.detect(image, table)}


class VisualStyleTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB", (270, 180), "white")
        self.table = {
            "cells": [["Item", "1", "2"] for _ in range(6)],
            "boxes": [[[90*c, 30*r, 90*c+90, 30*r+30] for c in range(3)] for r in range(6)],
        }

    def test_color_blank_and_dark_fills(self):
        self.image.paste((204, 238, 255), (0, 30, 270, 60))
        self.image.paste((24, 61, 80), (0, 0, 270, 30))
        self.table["cells"][1][2] = ""
        output = hints(self.image, self.table)
        self.assertEqual(output[1, 2]["fill"], "#CCEEFF")
        self.assertEqual(output[0, 2]["fill"], "#183D50")
        self.assertEqual(len(output), 6)
        gray = hints(self.image.convert("L"), self.table)
        self.assertEqual(gray[1, 0]["fill"], "#E6E6E6")

    def test_rules_across_partial_width_and_gap(self):
        for y in (1, 89, 119, 122):
            self.image.paste("black", (92, y, 268, y+1))
        self.image.paste((190,190,190), (0, 59, 270, 60))
        for box in self.table["boxes"][2]:
            box[3] -= 4
        for box in self.table["boxes"][3]:
            box[1] += 4
        output = hints(self.image, self.table)
        for c in (1, 2):
            self.assertEqual(output[0,c]["top"], "single")
            self.assertEqual(output[2,c]["bottom"], "single")
            self.assertEqual(output[3,c]["bottom"], "double")
        self.assertEqual(len(output), 6)

    def test_indented_text_bold_and_plain(self):
        for r, row in enumerate(self.table["boxes"]):
            for c, (x, y, _, _) in enumerate(row):
                start = x + (18 if r == 2 else 5)
                weight = 3 if r == 0 else 1
                # Repeat the same letter skeleton in two weights.
                for offset in range(0, 42, 10):
                    sx = start + offset
                    self.image.paste("black", (sx, y+9, sx+weight, y+21))
                    self.image.paste("black", (sx, y+9, sx+6, y+9+weight))
        output = hints(self.image, self.table)
        self.assertTrue(output[0, 0]["bold"])
        self.assertEqual(output[2, 0]["indent"], 1)
        self.assertNotIn((2, 1), output)
        self.assertNotIn((3, 0), output)

    def test_blank_missing_and_solid_bar(self):
        self.table["boxes"][1][0] = None
        self.table["boxes"][2][0] = [-1, -1, 90, 62]
        self.image.paste("black", (95, 89, 135, 102))
        self.assertEqual(visual_style.detect(self.image, self.table), [])
        self.assertEqual(visual_style.detect(self.image, {"cells":[["A"]]}), [])


if __name__ == "__main__":
    unittest.main()
