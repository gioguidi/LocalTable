"""Run with python3.13 -I -B -S Pane/test_fast_layout.py after staging."""
from io import BytesIO
import json
import subprocess
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "dist/pane/stage/ocr-vendor")]
from PIL import Image, ImageOps
from fast_layout import clean_crop, detect, enlargement, redacted, solid_bar


class LayoutTests(unittest.TestCase):
    def test_solid_bar_rejects_small_masks_without_wrapping_edges(self):
        for size in ((9, 8), (12, 5), (10, 6), (11, 6)):
            self.assertEqual(solid_bar(Image.new("L", size, 34)), size[0] >= 10 and size[1] >= 6)
        image = Image.new("L", (30, 20), 255)
        image.paste(0, (0, 0, 6, 8))
        image.paste(0, (24, 0, 30, 8))
        self.assertFalse(solid_bar(image))
        image.paste(0, (20, 2, 30, 8))
        self.assertTrue(solid_bar(image))

    def test_mask_still_detected_when_a_glyph_touches_the_bar(self):
        image = Image.new("L", (100, 24), 255)
        image.paste(20, (48, 4, 53, 20))
        image.paste(0, (25, 10, 76, 19))
        self.assertTrue(redacted(image, [0, 0, 100, 24]))

    def test_touching_rules_minuses_and_bold_text_do_not_count_as_bars(self):
        for left, right, depth in ((0, 100, 7), (25, 76, 5), (40, 60, 6), (19, 70, 3)):
            image = Image.new("L", (100, 24), 255)
            image.paste(20, (48, 4, 53, 20))
            image.paste(0, (left, 10, right, 10+depth))
            self.assertFalse(redacted(image, [0, 0, 100, 24]), (left, right, depth))


    def test_outdented_heading_does_not_join_a_redaction_to_adjacent_text(self):
        image = Image.new("L",(400,140),255)
        for y in (12,72,102):
            for left in (44,156,242):
                for x in range(left,left+36,6):
                    image.paste(0,(x,y,x+3,y+14))
        image.paste(0,(33,42,53,56))
        image.paste(0,(25,46,33,48))
        grid, = detect(image)
        self.assertFalse(redacted(image,[15,39,120,59]))
        self.assertTrue(redacted(image,grid[1][0]))

    def test_outdented_heading_extends_only_its_own_label_crop(self):
        image = Image.new("L",(300,140),255)
        for row in range(4):
            y = 12+row*30
            for left in ([8] if row==1 else [44,156,242]):
                for x in range(left,left+36,6):
                    image.paste(0,(x,y,x+3,y+14))
        grid, = detect(image)
        self.assertEqual([len(row) for row in grid],[3]*4)
        self.assertLessEqual(grid[1][0][0],5)
        self.assertGreater(grid[0][0][0],8)
        self.assertEqual([box[0] for box in grid[0][1:]],[box[0] for box in grid[1][1:]])

    @staticmethod
    def accounting():
        image = Image.new("L", (480, 146), 255)
        for offset in (0, 150):
            # Isolated year, then right-aligned values with occasional currency marks.
            for x in range(245, 266, 5):
                image.paste(20, (x + offset, 8, x + offset + 3, 20))
            for y in (36, 64, 92, 120):
                for x in range(280, 311, 5):
                    image.paste(20, (x + offset, y, x + offset + 3, y + 12))
                if y in (36, 120):
                    image.paste(20, (200 + offset, y, 206 + offset, y + 12))
                for x in range(20, 86, 5):
                    image.paste(20, (x, y, x + 3, y + 12))
        return image

    def test_centered_headings_do_not_turn_currency_padding_into_columns(self):
        image = self.accounting()
        prior, = detect(image, repair=False)
        self.assertEqual(len(prior[0]), 5)
        grid, = detect(image)
        self.assertEqual([len(row) for row in grid], [3]*5)
        for row in grid:
            for c, left in enumerate((200, 350), 1):
                self.assertLess(row[c][0], left)
                self.assertGreater(row[c][2], left + 112)

    def test_separate_blocks_keep_their_original_columns(self):
        single = self.accounting()
        pair = Image.new("L", (single.width, 2*single.height + 40), 255)
        pair.paste(single, (0, 0))
        pair.paste(single, (0, single.height + 40))
        self.assertEqual([len(grid[0]) for grid in detect(pair)], [5, 5])

    def test_narrow_populated_columns_or_masked_values_are_not_merged(self):
        for case in ("regular", "uneven", "under heading", "redaction"):
            image = self.accounting()
            if case == "regular":
                for x in (200, 350):
                    for y in (64, 92):
                        image.paste(20, (x, y, x+6, y+12))
            elif case == "uneven":
                image.paste(255, (200, 36, 206, 48))
            elif case == "under heading":
                image.paste(20, (249, 64, 254, 76))
            else:
                image.paste(0, (280, 64, 313, 76))
            grid, = detect(image)
            self.assertGreater(len(grid[0]), 3, case)

    def test_only_an_outdented_heading_extends_into_the_gap_before_values(self):
        for indent in (0, 20):
            image = Image.new("L", (400, 132), 255)
            for y in (10, 40, 70, 100):
                if y == 40:
                    spans = [(20, 211)]
                else:
                    spans = [(20 + (indent if y == 70 else 0), 101), (240, 276), (320, 356)]
                for left, right in spans:
                    for x in range(left, right, 5):
                        image.paste(20, (x, y, x+3, y+12))
            # A hanging indent by itself can be a continuation. Neither
            # fallback nor an unrelated colon may move the following rows.
            self.assertEqual(len(detect(image)[0]), 3)
            self.assertEqual(len(detect(image, headings=[(100, 12)])[0]), 3)
            grid, = detect(image, headings=[(100, 45)])
            if indent:
                self.assertEqual(len(grid), 4)
                self.assertLess(grid[0][0][2], 210)
                self.assertGreater(grid[1][0][2], 210)
                self.assertEqual(grid[1][0][2], grid[1][1][0])
                self.assertEqual(grid[0][0][2], grid[2][0][2])
            else:
                self.assertEqual(len(grid), 3)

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

    def test_staged_enlarger_handles_small_png_and_skips_plain_images(self):
        helper = ROOT / "dist/pane/stage/fast_layout.py"
        def process(image):
            data = BytesIO()
            image.save(data, format="PNG")
            return subprocess.run([sys.executable, "-I", "-B", "-S", helper, "--enlarge"],
                                  input=data.getvalue(), capture_output=True, check=True, timeout=5).stdout
        image = Image.new("L", (250, 130), 255)
        self.assertEqual(process(image), b"")
        for top in (20, 60, 100):
            for left in (40, 160):
                for x in range(left, left + 40, 8):
                    image.paste(20, (x, top, x + 4, top + 8))
        with Image.open(BytesIO(process(image))) as enlarged:
            self.assertEqual(enlarged.size, (500, 260))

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
