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
from PIL import Image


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
