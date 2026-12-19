"""Run against the staged reader using synthetic examples only."""
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
STAGE = PANE.parent / "dist/pane/stage"
sys.path[:0] = [str(PANE), str(STAGE / "ocr-vendor")]
import finance
import ocr_crops as crops
import second_reader as reader
from choose_reading import choose
from statement_grid import single_period
from PIL import Image


class SinglePeriodTests(unittest.TestCase):
    @staticmethod
    def sample():
        image = Image.new("L", (500,180), 245)
        # A heading, two detail lines, one wrapped label, and two totals.
        rows = [("ASSETS", ""), ("Cash", "$1,201.00"), ("Accounts", ""),
                ("receivable", "800.00"), ("Total", "$2,001.00"), ("Equipment", "100.00")]
        lines, boxes = [], []
        for i, (label, amount) in enumerate(rows):
            y = 15 + i*27
            lines.append((label, 80, y))
            boxes.append([20, y-8, 140, y+8])
            if amount:
                x = 300 if i < 4 else 440
                lines.append((amount, x, y))
                boxes.append([x-48, y-8, x+48, y+8])
        return image, {"lines": lines, "lineRects": boxes, "tables": [{"cells": rows}]}

    def test_detail_and_total_columns_keep_wrapped_label_and_review(self):
        image, request = self.sample()
        result = single_period(image, request, request["tables"])
        self.assertEqual(result["cells"], [
            ["ASSETS", "", ""], ["Cash", "$1,201.00", ""],
            ["Accounts receivable", "800.00", ""], ["Total", "", "$2,001.00"],
            ["Equipment", "", "100.00"]])
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertIsNone(result["boxes"][2][2])
        self.assertLess(result["boxes"][2][0][1], request["lineRects"][3][1])
        self.assertIsNone(single_period(image, request, [result]))

    def test_one_column_keeps_the_title_and_all_original_figures(self):
        image, request = self.sample()
        for i in (2, 5):
            text, x, y = request["lines"][i]
            request["lines"][i] = (text, 440, y)
            request["lineRects"][i] = [392, y-8, 488, y+8]
        self.assertIsNone(single_period(image, request, request["tables"]))
        # When the existing grid has a spurious empty column, repair it.
        request["tables"][0]["cells"] = [[label, "", amt] for label, amt in request["tables"][0]["cells"]]
        result = single_period(image, request, request["tables"])
        self.assertEqual(result["cells"][0], ["ASSETS", ""])
        self.assertEqual(result["cells"][2], ["Accounts receivable", "800.00"])
        self.assertEqual(result["cells"][-1], ["Equipment", "100.00"])

    def test_ambiguous_or_incomplete_amounts_leave_native_grid_alone(self):
        for bad in ("2025", "($1,201.00)", "−", "$1,201.00 8.90", "Cash $1,201.00", "1.201,00"):
            image, request = self.sample()
            request["lines"][0] = (bad, 80, 15)
            self.assertIsNone(single_period(image, request, request["tables"]), bad)
        image, request = self.sample()
        for conflict in ("-$1,201.00", "$1,210.00", "$1,201.00%", "£1,201.00"):
            self.assertIsNone(single_period(image, request, [{"cells": [["Cash", conflict]]}]), conflict)
        self.assertIsNone(single_period(image, request, request["tables"]*2))
        request["lineRects"].pop()
        self.assertIsNone(single_period(image, request, request["tables"]))

    def test_opaque_bars_in_prior_or_proposed_crops_block_layout_changes(self):
        for rect in ([283, 37, 331, 46], [160, 20, 220, 40]):
            image, request = self.sample()
            image.paste(0, tuple(rect))
            request["tables"][0]["boxes"] = [[[150, 15, 225, 44]]]
            self.assertIsNone(single_period(image, request, request["tables"]), rect)


class BalanceSheetTests(unittest.TestCase):
    def test_conflicting_three_place_conventions_do_not_inherit_currency(self):
        rows = [["Measure","2024","2023"],["Sales","$ 34.567","$ 45,678"],
                ["Income","7.654","5,670"],["Fees","100","50"]]
        modes = finance.hints(rows,None)["rowModes"]
        self.assertEqual([r[1:] for r in modes[1:3]], [["text","text"]]*2)
        self.assertNotIn("text",modes[-1][1:])

    def test_current_subtotal_and_remaining_components(self):
        for kind in ("assets", "liabilities"):
            rows = [["Measure","2024"],["Current "+kind+":",""],["A","10"],["B","20"],
                    ["Total current "+kind,"30"],["C","7"],["D","13"],["Total "+kind,"50"]]
            self.assertEqual(list(finance.relations(rows)), [
                ((2,1,1),(3,1,1),(4,1,-1)), ((4,1,1),(5,1,1),(6,1,1),(7,1,-1))])
            for printed, state in (("50","exact"),("51","rounded"),("53","different")):
                rows[-1][1] = printed
                check = list(finance.relations(rows))[-1]
                self.assertEqual(finance.balance(rows,check,["text","us"]),state)

    def test_subtotal_with_noncurrent_heading_or_one_more_component(self):
        for title in ([], [["Long-term assets:",""]]):
            rows = [["Total current assets","40"]] + title + [["Equipment","26"],["Total assets","66"]]
            self.assertEqual(list(finance.relations(rows)),[
                ((0,1,1),(len(rows)-2,1,1),(len(rows)-1,1,-1))])

    def test_hidden_term_or_other_subtotal_is_not_a_partial_sum(self):
        for title in ("Total current liabilities","Total current assets"):
            rows = [[title,"12"],["Masked",""],["C","5"],["D","10"],["Total assets","27"]]
            self.assertEqual(list(finance.relations(rows,{1})),[])
        self.assertEqual(list(finance.relations([["Total current liabilities","12"],
                          ["C","5"],["D","10"],["Total assets","27"]])),[])


class ReadingTests(unittest.TestCase):
    def test_keep_equivalent_printed_symbol(self):
        for symbol,plain in (("£ 129","129"),("($1.27)","-1.27"),("16,40 €","16,40")):
            for a,b in ((symbol,plain),(plain,symbol)):
                self.assertEqual(choose(a,b,90,b,90,a)["value"],symbol)
        for conflict in ("€ 12","£ (12)","$ 1.2"):
            self.assertTrue(choose("$ 12",conflict,95,conflict,95)["uncertain"])

    def test_grouped_alternative_requires_matching_digits_and_units(self):
        peers = ["1,230,400","1,280,050","1,801,003"]
        damaged = "$ 4,101.040"
        for other,expected in (("$4,101,040","$4,101,040"),("$4,101,048",damaged),
                               ("€4,101,040",damaged),("($4,101,040)",damaged)):
            picked = choose(damaged,other,90,peers=peers)
            self.assertEqual(picked["value"],expected)
            self.assertTrue(picked["uncertain"])
        self.assertEqual(choose(damaged,"$4,101,040",90)["value"],damaged)

    def test_clipped_last_digit_keeps_review(self):
        for intact,partial in (("(9,434)","(9,434"),("23,680","23,68(")):
            for a,b in ((intact,partial),(partial,intact)):
                decision = choose(a,b,95,partial,95,partial)
                self.assertEqual(decision["value"],intact)
                self.assertTrue(decision["uncertain"])
        peers = ["1,280","2,190","3,400"]
        result = choose("8,216","8,21€",90,"8,21€",93,peers=peers)
        self.assertEqual(result["value"],"8,216")
        self.assertTrue(result["uncertain"])
        self.assertEqual(choose("8,216","8,21€",90,"8,21€",93,peers=["1,20€"])["value"],"8,21€")

    def test_cross_engine_evidence_and_redaction(self):
        base = Image.new("L", (60,36), 230)
        box = [0,0,60,36]
        for a,b,retry,extra,confirmed in [("12","","12",{},True),("12","","",{"0:0":"12"},False),
                                           ("","12","12",{},False),("","12","12",{"0:0":"12"},True)]:
            with patch.object(crops,"recognize",side_effect=[(b,90),(retry,90)]), \
                 patch.object(reader,"check_crops",return_value=extra), \
                 patch.object(crops,"alternate",return_value=base), \
                 patch.object(crops.tesserocr,"PyTessBaseAPI"):
                results = reader.scan_one(base,{"cells":[[a]],"boxes":[[box]]},time.monotonic()+10,[90000,90000,0,0])
                self.assertEqual(bool(results["decisions"]["0:0"].get("cropConfirmed")),confirmed)
        original = base.copy()
        original.paste(0, (8,6,48,30))
        with patch.object(crops.tesserocr,"PyTessBaseAPI"),patch.object(crops,"recognize") as recognize:
            results = reader.scan_one(base,{"cells":[[""]],"boxes":[[box]]},time.monotonic()+10,
                                      [90000,90000,0,0],mask_image=original)
            recognize.assert_not_called()
            self.assertEqual(results["redacted"],["0:0"])
            self.assertFalse(results["snippets"])

    def test_masked_line_protects_the_combined_header_on_original_pixels(self):
        parts = [[0,0,80,20],[0,20,80,40]]
        box = [0,0,80,40]
        processed = Image.new("L",(80,40),255)
        for line in (0,1):
            original = processed.copy()
            y = line*20+4
            original.paste(0,(24,y,48,y+12))
            y = (1-line)*20+8
            original.paste(0,(8,y,68,y+1))
            self.assertFalse(reader.fast_layout.redacted(original,box))
            self.assertTrue(reader.fast_layout.redacted(original,parts[line]))
            table = {"cells":[["Period","Confidential"]],"boxes":[[None,box]],"_headerParts":[parts]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(reader.geometry,"read_header") as header,
                  patch.object(crops,"recognize") as other):
                result = reader.scan_one(processed,table,time.monotonic()+2,[90000,90000,0,0],
                                         mask_image=original)
            header.assert_not_called()
            other.assert_not_called()
            self.assertEqual(result["redacted"],["0:1"])
            self.assertEqual((table["cells"][0][1],result["checks"][0][1]),("",""))
            self.assertFalse(result["snippets"])


if __name__ == "__main__":
    unittest.main()
