"""Small public-independent layouts with known observation positions."""
import copy
from pathlib import Path
import sys
import unittest

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from test_row_alignment import statement, YEARS, BODY
import source_layout as layout


def missing():
    picture, request = statement(("Statement of sales", 0, "", ""), YEARS, *BODY)
    table = request["tables"][0]
    table["layoutWarning"] = True
    for field in ("cells", "boxes"):
        del table[field][0]
    return picture, request


def wrapped():
    picture, request = statement(("", 0, "North", "South"), ("", 0, "Region", "Region"), *BODY)
    native = request['tables'][0]
    original = copy.deepcopy(native)
    second = native['boxes'].pop(1)
    del native['cells'][1]
    for c in (1, 2):
        native['cells'][0][c] += " Region"
        native['boxes'][0][c][3] = second[c][3]
    for y in (6, 32):
        picture.paste(0, (150, y, 287, y+1))
    return picture, request, original


class SourceLayoutTests(unittest.TestCase):
    def choose(self, picture, request, alternative=None, deadline=float("inf")):
        tables = [alternative] if alternative else request["tables"]
        before = copy.deepcopy((request, tables))
        evidence = layout.observe(picture, request)
        chosen = layout.choose(picture, request, tables, evidence, deadline)
        self.assertEqual((request, tables), before)
        return chosen

    def test_caption_preserves_signed_body_and_boundaries(self):
        image, data = missing()
        draft = self.choose(image, data)
        self.assertEqual(draft["cells"][0], ["Statement of sales", "", ""])
        for field in ("cells", "boxes"):
            self.assertEqual(draft[field][1:], data["tables"][0][field])
        self.assertTrue(draft["layoutWarning"] and draft["recovered"] and draft["estimated"])

    def test_rule_resolves_wrapped_heading_and_keeps_each_body_crop(self):
        image, data, alternative = wrapped()
        draft = self.choose(image, data, alternative)
        self.assertEqual(draft["cells"], data["tables"][0]["cells"])
        self.assertEqual(draft["boxes"][1:], alternative["boxes"][2:])
        image.paste(255, (0, 0, image.width, image.height))
        self.assertIsNone(self.choose(image, data, alternative))

    def test_repeated_values_use_location(self):
        image, data = missing()
        data["lines"] = [["12" if y > 30 and x > 150 else v, x, y] for v,x,y in data["lines"]]
        for row in data["tables"][0]["cells"][1:]:
            row[1:] = ["12", "12"]
        self.assertIsNotNone(self.choose(image, data))
        bands = data["tables"][0]["boxes"]
        bands[1], bands[2] = bands[2], bands[1]
        self.assertIsNone(self.choose(image, data))

    def test_masks_duplicate_or_invalid_observations_and_deadline(self):
        for flag in ("redacted", "fallback", "_image", "_headerParts"):
            image, data = missing()
            data["tables"][0][flag] = True
            self.assertIsNone(self.choose(image, data))
        image, data = missing()
        self.assertIsNone(self.choose(image, data, deadline=0))
        data["tables"].append(copy.deepcopy(data["tables"][0]))
        self.assertIsNone(self.choose(image, data))
        image, data = missing()
        image.paste(0, (5, 5, 22, 14))
        self.assertIsNone(self.choose(image, data))
        image, data = missing()
        data["lines"].append(data["lines"][0])
        data["lineRects"].append(data["lineRects"][0])
        self.assertIsNone(self.choose(image, data))

    def test_no_new_period_or_amount_and_no_ambiguous_crop(self):
        image, data = missing()
        data["tables"][0]["cells"][0][1:] = ["2023", "2024"]
        self.assertIsNone(self.choose(image, data))
        image, data = missing()
        data["lines"][0][0] = "12,350"
        self.assertIsNone(self.choose(image, data))
        image, data = missing()
        data['tables'][0]['boxes'][1][1][2] = 290
        self.assertIsNone(self.choose(image, data))


if __name__ == "__main__":
    unittest.main()
