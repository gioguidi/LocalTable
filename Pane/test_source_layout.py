"""Small public-independent layouts with known observation positions."""
import base64
import copy
from io import BytesIO
from unittest.mock import patch
from pathlib import Path
import sys
import unittest

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from test_row_alignment import statement, YEARS, BODY
import source_layout as layout
import second_reader as worker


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
        checks = {"checks": copy.deepcopy(tables[0]["cells"])}
        result = layout.choose(picture, request, tables, evidence, checks, deadline)
        chosen = result[0] if result else None
        self.assertEqual((request, tables), before)
        return chosen

    def test_do_not_collapse_separate_units_or_dates(self):
        for labels in [("USD thousands", "EUR millions"), ("March", "September")]:
            image, data = statement(("", 0, *labels), YEARS, *BODY)
            for field in ("cells", "boxes"):
                del data["tables"][0][field][0]
            self.assertIsNone(self.choose(image, data))

    def test_retain_decisions_crops_and_arithmetic_after_digit_checks(self):
        image, data = missing()
        tables = data["tables"]
        observation = layout.observe(image, data)
        checked = copy.deepcopy(tables[0]["cells"])
        checked[1][1] = "(78)"
        reading = dict(checks=checked, decisions={"1:1": {"value":"(73)", "uncertain": True}},
                       snippets={"1:1":"crop bytes"}, arithmetic={"caution":[[1,1]], "issues":[[3,2]]})
        before = copy.deepcopy(reading)
        _, after = layout.choose(image, data, tables, observation, reading, float("inf"))
        self.assertEqual(reading, before)
        self.assertEqual(after["checks"][0], [None]*3)
        self.assertEqual(after["checks"][1:], checked)
        self.assertEqual(after["snippets"], {"2:1":"crop bytes"})
        self.assertEqual(after["decisions"]["2:1"], reading["decisions"]["1:1"])
        self.assertEqual(after["arithmetic"], {"caution":[[2,1]], "issues":[[4,2]]})
        reading["redacted"] = ["1:1"]
        self.assertIsNone(layout.choose(image, data, tables, observation, reading, float("inf")))

    def test_unmapped_heading_conflict_blocks_change(self):
        image, data, original = wrapped()
        evidence = layout.observe(image, data)
        checks = copy.deepcopy(original["cells"])
        checks[0][1] = "West"
        self.assertIsNone(layout.choose(image, data, [original], evidence, {"checks":checks}, float("inf")))

    def test_worker_checks_original_cells_before_caption_and_keeps_review(self):
        image, data = missing()
        png = BytesIO()
        image.save(png, "PNG")
        data["scanPNG"] = base64.b64encode(png.getvalue()).decode()
        table = data["tables"][0]
        checks = copy.deepcopy(table["cells"])
        checks[1][1] = "(78)"
        reading = dict(checks=checks, decisions={}, snippets={"1:1":"crop bytes"})
        seen = []

        def confirm(tables, results, deadline):
            seen.append((tables[0].get("recovered"), tables[0]["cells"][1][1]))
            results[0]["decisions"]["1:1"] = {"value":"(73)", "uncertain":True}

        with (patch.object(worker, "scan_one", return_value=reading),
              patch.object(worker.verify, "corroborate", side_effect=confirm),
              patch.object(worker.verify, "review_grid_amounts")):
            result = worker.check(data)
        self.assertEqual(seen, [(None, "(73)")])
        self.assertTrue(result["grids"][0]["layoutWarning"])
        self.assertEqual(result["readings"][0]["decisions"]["2:1"], reading["decisions"]["1:1"])
        self.assertEqual(result["readings"][0]["snippets"], {"2:1":"crop bytes"})

    def test_spanning_unit_is_anchored_over_both_columns(self):
        image, data = missing()
        data["lines"][0] = ["In millions", 220, 12]
        data["lineRects"][0] = [170, 7, 270, 17]
        # A wide empty left gutter must not move the printed column center.
        data["tables"][0]["boxes"][1][1][0] = 125
        self.assertEqual(self.choose(image, data)["cells"][0], ["", "In millions", ""])
        data["lines"][0][1] = 192
        data["lineRects"][0][2] = 214
        self.assertIsNone(self.choose(image, data))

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
