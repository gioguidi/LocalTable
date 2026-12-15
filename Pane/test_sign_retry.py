"""An apparent minus sign must be read from the image, never inferred from arithmetic."""
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
import ocr_crops as crops
import ocr_verification as verify
from PIL import Image


def small_amount():
    # A ten-pixel-wide connected bar with a lighter join on its left.
    image = Image.new("L", (57, 22), 255)
    image.paste(20, (6, 11, 18, 13))
    image.paste(100, (10, 11, 11, 13))
    for x in (15, 25, 32, 39):
        image.paste(20, (x, 5, x+2, 17))
    return image


class SignRetry(unittest.TestCase):
    def test_requires_image_evidence_and_exact_rereading(self):
        image = small_amount()
        with patch.object(crops, "recognize", return_value=("-4.92%", 90)) as ocr:
            retry = crops.check_fused_minus(None, image, [0,0,*image.size], "4.92%")
            self.assertEqual(retry, ("-4.92%", 90))
            self.assertEqual(ocr.call_args.args[1].size, (116, 44))
            for text in ("-4.92%", "(4.92%)", "4.92", "4.93%", "Rate", "0012"):
                self.assertIsNone(crops.check_fused_minus(None, image, [0,0,*image.size], text))
            ocr.return_value = ("-4.92%", 52)
            self.assertIsNone(crops.check_fused_minus(None, image, [0,0,*image.size], "4.92%"))

    def test_ordinary_digit_rule_and_clipped_print_are_left_alone(self):
        digit, rule, clipped = small_amount(), small_amount(), small_amount()
        digit.paste(255, (0, 11, 11, 13))
        rule.paste(0, (6, 11, 18, 13))
        clipped.paste(0, (0, 11, 6, 13))
        with patch.object(crops, "recognize") as ocr:
            for image in (digit, rule, clipped):
                self.assertIsNone(crops.check_fused_minus(None, image, [0,0,*image.size], "4.92%"))
            ocr.assert_not_called()

    def test_only_independent_exact_confirmation_can_select_negative(self):
        tables = [{"cells": [["Rate", "4.92%"]]}]
        for reading in ("-4.92%", "-4.91%", "4.92%", None):
            decision = dict(value="4.92%", reason="Sign", uncertain=True, signRetry=True, passes=1)
            result = dict(checks=[["Rate", "-4.92%"]], decisions={"0:1": decision},
                          snippets={"0:1": "data:image/png;base64," + crops.encode(small_amount())})
            response = {(0, "0:1"): reading} if reading else {}
            with patch.object(verify.third_reader, "available", return_value=True), \
                    patch.object(verify.third_reader, "confirm", return_value=response):
                verify.corroborate(tables, [result], time.monotonic() + 1.5)
            self.assertEqual(decision["value"], "-4.92%" if reading == "-4.92%" else "4.92%")
            self.assertTrue(decision["uncertain"])


if __name__ == "__main__":
    unittest.main()
