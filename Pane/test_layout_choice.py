"""Small synthetic scans with OCR conflicts, repeated labels and masked cells."""
import base64
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from test_row_alignment import statement, YEARS, BODY
from test_amount_rows import omitted
import layout_choice as layout
import second_reader


def reading(data):
    rows = deepcopy(data["tables"][0]["cells"])
    rows[-1][1] = "71"
    key = f"{len(rows)-1}:1"
    return dict(checks=rows, decisions={key: {"uncertain": True}}, snippets={key:"crop"},
                arithmetic={"issues":[[len(rows)-1, 1]], "caution":[[len(rows)-2, 2]]})


def stacked(units=("USD", "USD")):
    image, data = statement(YEARS, ("", 0, *units), *BODY)
    table = data["tables"][0]
    table["cells"][0] = ["", "2024 "+units[0], "2023 "+units[1]]
    del table["cells"][1]
    second = table["boxes"].pop(1)
    for col in (1, 2):
        table["boxes"][0][col][3] = second[col][3]
    return image, data


class LayoutChoice(unittest.TestCase):
    def choose(self, image, data, checks=None, crops=(), deadline=float("inf")):
        checks = checks or reading(data)
        before = deepcopy((data, checks))
        with patch.object(layout.ocr_crops, "line_reader"), \
                patch.object(layout.ocr_crops, "recognize", side_effect=[(v, 90) for v in crops]):
            result = layout.choose(image, data, data["tables"], checks, deadline)
        self.assertEqual((data, checks), before)
        return result

    def test_caption_preserves_review_evidence(self):
        image, data = omitted()
        data["tables"][0]["layoutWarning"] = True
        table, result = self.choose(image, data)
        self.assertTrue(table["layoutWarning"] and table["recovered"])
        self.assertEqual(table["cells"][1:], data["tables"][0]["cells"])
        self.assertEqual(result["checks"][0], [None]*3)
        self.assertEqual(result["checks"][4][1], "71")
        self.assertEqual(result["snippets"], {"4:1":"crop"})
        self.assertTrue(result["decisions"]["4:1"]["uncertain"])
        self.assertEqual(result["arithmetic"], {"issues":[[4,1]], "caution":[[3,2]]})

    def test_expiry_geometry_and_masks(self):
        image, data = omitted()
        self.assertIsNone(self.choose(image, data, deadline=0))
        for key in ["fallback", "redacted", "_headerParts", "_image"]:
            altered = deepcopy(data)
            altered["tables"][0][key] = True
            self.assertIsNone(self.choose(image, altered))
        self.assertIsNone(self.choose(image, data, dict(reading(data), redacted=["2:1"])))
        data["lineRects"][0][0] = -1
        self.assertIsNone(self.choose(image, data))

    def test_amount_sequence_and_context(self):
        before = [["Year","2025","2024"], ["Fees","-2",""], ["Tax","0","2"], ["Other","0","2"]]
        for r,c,value in [(1,1,"2"), (1,2,"0"), (0,1,"2022"), (2,0,"Other")]:
            after = deepcopy(before)
            after[r][c] = value
            self.assertIsNone(layout._match(before, after))
        self.assertIsNone(layout._match(before, before[:1]+before[2:]+before[1:2]))
        self.assertIsNone(layout._match(before, [["Cash","100","200"]]+before))

    def test_caption_with_possible_continuation_does_not_shift_body(self):
        image, data = statement(("Statement of sales", 0, "", ""),
                                ("and other income", 0, "", ""), YEARS, *BODY)
        table = data["tables"][0]
        table["layoutWarning"] = True
        for field in ("cells", "boxes"):
            del table[field][:2]
        self.assertIsNone(layout._leading(image, data, table))

    def test_no_lost_conflict_on_changed_label_or_repeated_header(self):
        rows = [["Fees","",""], ["Fees","",""], ["Freight","1","2"], ["Tax","2","3"], ["Other","3","4"]]
        revised = [rows[0], ["New fees","",""], *rows[2:]]
        for field in [dict(decisions={"0:0":{"uncertain":True}}), dict(snippets={"1:0":"image"}),
                      dict(arithmetic={"issues":[[1,0]]})]:
            self.assertIsNone(layout._transfer(rows, revised, dict(checks=rows, **field)))

    def test_confirmed_units_and_body_disagreement(self):
        image, data = stacked()
        check = reading(data)
        check["checks"][0][1] = "2024"
        check["decisions"]["0:1"] = {"value":"2024 USD", "uncertain":True}
        table, result = self.choose(image, data, check, ["2024","USD","2023","USD"])
        self.assertEqual(table["cells"][:2], [["","2024","2023"],["","USD","USD"]])
        self.assertTrue(table["layoutWarning"] and table["recovered"])
        self.assertEqual(result["checks"][1], [None,"USD","USD"])
        self.assertEqual(set(result["decisions"]), {"4:1"})

    def test_unit_split_requires_all_columns_and_no_contrary_dates(self):
        for units in [("GBP","USD"), ("900","900"), ("USD","USD")]:
            image, data = stacked(units)
            self.assertIsNone(self.choose(image, data, crops=["2024","USD","2023","EUR"]))
        check = reading(data)
        for conflict in ("2023 USD", "JPY", "CHF", "shares", "2024 bps", "-"):
            check["checks"][0][1] = conflict
            self.assertIsNone(self.choose(image, data, check))
        check["checks"][0][1] = "2024"
        check["decisions"]["0:1"] = {"value":"2024 USD", "contested":True}
        self.assertIsNone(self.choose(image, data, check))

    def test_unit_split_does_not_verify_blank_stub(self):
        image, data = stacked()
        check = reading(data)
        check["checks"][0][0] = "HKD"
        check["snippets"]["0:0"] = "untouched"
        _, output = self.choose(image, data, check, ["2024","USD","2023","USD"])
        self.assertEqual(output["checks"][0][0], "HKD")
        self.assertEqual(output["snippets"]["0:0"], "untouched")

    def test_title_preserves_default_and_never_joins_dates(self):
        image, data = statement(("Statement of sales\nand expenses", 0, "", ""), YEARS, *BODY)
        original = data["tables"][0]
        original["layoutWarning"] = True
        title = ["Statement of sales","and expenses"]
        table, checked = self.choose(image, data, crops=title)
        self.assertIs(table, original)
        self.assertEqual(checked["titleOption"], {"count":1, "lines":title})
        self.assertEqual(checked["snippets"], {"4:1":"crop"})
        conflict = reading(data)
        conflict["checks"][0][1] = "EUR"
        self.assertIsNone(self.choose(image, data, conflict, [*title, "(73)", "17"]))
        self.assertIsNone(layout._title([["Year 2025","",""], *table["cells"]],
                                        [["Year","",""], ["2025","",""], *table["cells"]]))

    def test_optional_error_keeps_previously_checked_draft(self):
        image, data = statement(YEARS, *BODY)
        buffer = BytesIO()
        image.save(buffer, "PNG")
        data["scanPNG"] = base64.b64encode(buffer.getvalue()).decode()
        checks = reading(data)
        with patch.object(second_reader, "scan_one", return_value=checks), \
                patch.object(second_reader.verify, "corroborate"), \
                patch.object(second_reader.verify, "review_grid_amounts"), \
                patch.object(layout, "choose", side_effect=ValueError) as attempt:
            result = second_reader.check(data)
            attempt.assert_called_once()
            self.assertEqual(result[0]["snippets"], {"3:1":"crop"})


if __name__ == "__main__":
    unittest.main()
