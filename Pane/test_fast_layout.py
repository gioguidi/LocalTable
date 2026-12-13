"""Run with /usr/bin/python3 -I -B Pane/test_fast_layout.py after staging."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "dist/pane/stage/ocr-vendor")]
from PIL import Image, ImageOps
from fast_layout import clean_crop, detect, enlargement, redacted


class LayoutTests(unittest.TestCase):
    def test_fixture_positions(self):
        for path in (ROOT / "Tests/ReaderFixtures").glob("*.png"):
            with self.subTest(image=path.stem):
                truth = json.loads(path.with_suffix(".json").read_bytes())["cells"]
                with Image.open(path) as source:
                    image = source.convert("L")
                grid, = detect(image)
                self.assertEqual(list(map(len, grid)), list(map(len, truth)))
                for row in grid:
                    for box in row:
                        self.assertFalse(redacted(image, box))

    def test_stacked(self):
        image = Image.new("L", (290, 220), 255)
        for base, columns in ((15, 3), (128, 2)):
            for r in range(3):
                for c in range(columns):
                    left, top = 15 + c * 90, base + 23 * r
                    for i in range(5):
                        x = left + 7 * i
                        image.paste(20, (x, top, x + 3, top + 12))
        self.assertEqual([(len(t), len(t[0])) for t in detect(image)], [(3, 3), (3, 2)])
        self.assertEqual(enlargement(image), 3)

    def test_small_text_with_rules(self):
        # Identical row spacing and gridlines, varying only the printed ink.
        for height, shade, expected in [(8, 20, 2), (12, 90, 2), (11, 20, 1), (16, 90, 1)]:
            with self.subTest(height=height, shade=shade):
                image = Image.new("L", (260, 140), 255)
                for x in (10, 130, 250):
                    image.paste(0, (x, 10, x + 2, 130))
                for y in (10, 50, 90, 130):
                    image.paste(0, (10, y, 250, y + 2))
                for top in (20, 60, 100):
                    for left in (40, 160):
                        for x in range(left, left + 40, 8):
                            image.paste(shade, (x, top, x + 4, top + height))
                self.assertEqual(enlargement(image), expected)
                self.assertEqual(enlargement(ImageOps.invert(image)), expected)
                self.assertEqual(enlargement(ImageOps.expand(image, 300, fill=255)), 1)

    def test_fixture_scales(self):
        for path in (ROOT / "Tests").glob("*Fixtures/*.png"):
            with self.subTest(image=path.stem), Image.open(path) as original:
                self.assertEqual(enlargement(original.convert("L")), 1)
                if path.stem in {"budget", "invoices", "financing", "spreads", "pnl", "fx", "fund", "cash"}:
                    small = original.resize(tuple(round(d * .6) for d in original.size),
                                            Image.Resampling.LANCZOS)
                    self.assertEqual(enlargement(small.convert("L")), 2)

    def test_censor_bar_and_currency(self):
        image = Image.new("L", (100, 26), 255)
        box = (0, 0, 100, 26)
        self.assertIsNone(clean_crop(image, box))
        image.paste(0, (7, 8, 10, 17))
        self.assertFalse(redacted(image, box))
        self.assertIsNotNone(clean_crop(image, box))
        image.paste(0, (13, 5, 56, 21))
        self.assertTrue(redacted(image, box))

    def test_no_text(self):
        for tone in (0, 255):
            image = Image.new("L", (100, 80), tone)
            self.assertEqual(detect(image), [])
            self.assertEqual(enlargement(image), 1)


if __name__ == "__main__":
    unittest.main()
