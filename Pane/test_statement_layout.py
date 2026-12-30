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
from statement_grid import align_rows, reconstruct_schedule, refine_periods, restore_rows, single_period
from PIL import Image


class AnnualStatementTests(unittest.TestCase):
    @staticmethod
    def sample(extra=(), *, wrap=True):
        rows = [list(r) for r in extra] + [["", "2025", "2024"], ["Sales", "$801", "$704"]]
        if wrap:
            rows.extend([["Depreciation and amortization of assets", "", ""],
                         ["of overseas subsidiaries", "(240)", "(120)"]])
        rows.extend([["Travel", "15", "20"], ["Other", "20", "25"], ["Fees", "11", "18"]])
        image = Image.new("L", (400, 24 * len(rows)), 255)
        lines, boxes = [], []
        for i, row in enumerate(rows):
            y = i * 24
            boxes.append([[0, y, 200, y+22], [200, y, 300, y+22], [300, y, 400, y+22]])
            for text, x in zip(row, (95, 250, 350)):
                if text:
                    lines.append((text, x, y+11))
                    image.paste(20, (x, y+6, x+4, y+16))
        tables = [{"cells": rows, "boxes": boxes}]
        return image, {"lines": lines, "tables": tables}, tables

    def test_wrap_keeps_all_amounts_and_original_crops_intact(self):
        image, request, tables = self.sample()
        result = refine_periods(image, request, tables)
        self.assertEqual(result["cells"][2],
                         ["Depreciation and amortization of assets of overseas subsidiaries", "(240)", "(120)"])
        self.assertEqual(result["boxes"][2][0], [0, 48, 200, 94])
        self.assertEqual(result["boxes"][2][1:], tables[0]["boxes"][3][1:])
        self.assertEqual(result["cells"][3:], tables[0]["cells"][4:])
        self.assertEqual(tables[0]["boxes"][3][0], [0, 72, 200, 94])
        self.assertEqual(tables[0]["cells"][3][0], "of overseas subsidiaries")
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertIsNone(refine_periods(image, request, [result]))

    def test_incomplete_phrase_requires_a_numeric_continuation(self):
        for first, second, amount, join in (
                ("Increase in provision for", "contract disputes", True, True),
                ("Increase in provision for", "New Contracts", True, False),
                ("Income before charges taken", "into consideration", True, True),
                ("Income before charges taken", "into consideration", False, False),
                ("Cost to acquire an interest in a", "foreign company", True, True),
                ("Balance as of the beginning of", "Quarter", True, True),
                ("Balance as of the beginning of", "Quarter", False, False),
                ("Shares of preferred stock class A", "Temporary investments", True, False),
                ("Change in fair market value of", "OTHER ASSETS", True, False),
                ("Change in fair market value of", "Operating expenses:", True, False)):
            with self.subTest(first=first, second=second, amount=amount):
                image, request, tables = self.sample()
                rows = tables[0]["cells"]
                rows[2][0], rows[3][0] = first, second
                if not amount:
                    rows[3][1:] = ["", ""]
                result = refine_periods(image, request, tables)
                self.assertEqual(bool(result), join)
                if result:
                    self.assertEqual(result["cells"][2], [first + " " + second, "(240)", "(120)"])
                    self.assertTrue(result["layoutWarning"])

    def test_do_not_move_disconnected_labels_or_unrecognized_amounts(self):
        for case in ("unrelated", "heading", "missed digit", "outside", "masked", "nonconsecutive"):
            image, request, tables = self.sample()
            cells = tables[0]["cells"]
            if case == "unrelated":
                cells[3][0] = "maintenance expense"
            elif case == "heading":
                cells[2][0] = "EXPENSES OF THE COMPANY"
            elif case == "missed digit":
                image.paste(0, (320, 52, 324, 65))
            elif case == "outside":
                request["lines"].append(("27", 278, 71))
            elif case == "masked":
                image.paste(0, (208, 105, 243, 115))
            else:
                cells[0][2] = "2022"
            self.assertIsNone(refine_periods(image, request, tables), case)

    def test_shared_period_caption_and_distinct_per_column_dates(self):
        for upper, lower, expected in (
                (["", "For the years ended", ""], ["", "May 31,", ""], ["", "For the years ended May 31,", ""]),
                (["Dollars in thousands", "", ""], ["", "Year ended May 31", ""],
                 ["Dollars in thousands", "Year ended May 31", ""])):
            image, request, tables = self.sample([upper, lower], wrap=False)
            result = refine_periods(image, request, tables)
            self.assertEqual(result["cells"][0], expected)
            self.assertEqual(result["cells"][1:], tables[0]["cells"][2:])
            self.assertEqual(result["boxes"][0][1], [200, 0, 400, 46])
            self.assertTrue(result["layoutWarning"])
        for headings in ([["", "May 30", "May 31"]], [["", "Year ended", ""], ["", "31", ""]]):
            image, request, tables = self.sample(headings, wrap=False)
            self.assertIsNone(refine_periods(image, request, tables))

    def test_keep_stacked_tables_and_damaged_geometry(self):
        image, request, tables = self.sample()
        self.assertIsNone(refine_periods(image, request, tables*2))
        self.assertIsNone(refine_periods(image, dict(request, factor=3), tables))
        tables[0]["boxes"][0][0] = None
        self.assertIsNone(refine_periods(image, request, tables))

    def test_only_connected_ink_from_previous_band_can_touch_a_wrap(self):
        for y, bottom, width, allowed in ((46, 50, 3, True), (48, 49, 3, False),
                                          (46, 52, 3, False), (46, 50, 9, False)):
            image, request, tables = self.sample()
            image.paste(0, (266, y, 266+width, bottom))
            self.assertEqual(bool(refine_periods(image, request, tables)), allowed, (y, bottom, width))

    def section(self):
        image, request, tables = self.sample([["", "Calendar year", ""]], wrap=False)
        table = tables[0]
        table["boxes"][0][0][3] = 46
        table["boxes"][1][0] = None  # Blank native corner spanning both headers.
        table["cells"][2][0] = "Receipts: Sales"
        lines = request["lines"] = [v for v in request["lines"] if v[2] != 59]
        lines += [("Receipts:", 30, 53), ("Sales", 95, 64), ("$801", 250, 64), ("$704", 350, 64)]
        request["lineRects"] = [[x-8, y-3, x+8, y+3] for _, x, y in lines]
        image.paste(255, (0, 48, 400, 70))
        for _, x, y in lines[-4:]:
            image.paste(10, (x-2, y-3, x+2, y+3))
        return image, request, tables

    def test_indented_item_under_colon_heading_retains_amount_crops(self):
        image, request, tables = self.section()
        result = refine_periods(image, request, tables)
        self.assertEqual(result["cells"][2:4], [["Receipts:", "", ""], ["Sales", "$801", "$704"]])
        self.assertEqual(result["boxes"][3][1:], tables[0]["boxes"][2][1:])
        self.assertEqual(result["boxes"][2][0][3], result["boxes"][3][0][1])
        self.assertEqual(tables[0]["cells"][2][0], "Receipts: Sales")
        self.assertEqual(tables[0]["boxes"][2][0][1], 48)
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertIsNone(refine_periods(image, request, [result]))

    def test_section_below_a_year_rule_still_requires_unobstructed_amounts(self):
        for end, y, split in [(395, 49, True), (228, 49, False), (395, 52, False)]:
            image, request, tables = self.section()
            image.paste(0, (210, 48, end, y))
            self.assertEqual(bool(refine_periods(image, request, tables)), split)

    def test_separate_printed_unit_and_heading_without_changing_values(self):
        for issue in ("none", "same baseline", "different unit", "digits", "mask"):
            image, request, tables = self.sample(wrap=False)
            table = tables[0]
            unit = "in thousands" if issue != "digits" else "millions 45"
            table["cells"][1] = ["Receipts:", "", unit]
            y = 41 if issue == "same baseline" else 29
            request["lines"] = [t for t in request["lines"] if t[2] != 35]
            request["lines"] += [("Receipts:", 50, 41), ("millions" if issue == "different unit" else unit, 300, y)]
            image.paste(255, (0, 24, 400, 46))
            image.paste(10, (47, 37, 53, 45))
            image.paste(10, (297, y-3, 303, y+3))
            if issue == "mask":
                image.paste(0, (225, 59, 276, 68))
            result = refine_periods(image, request, tables)
            self.assertEqual(bool(result), issue == "none", issue)
            if result:
                self.assertEqual(result["cells"][1:3], [["", unit, ""], ["Receipts:", "", ""]])
                self.assertEqual(result["boxes"][3:], table["boxes"][2:])
                self.assertTrue(result["layoutWarning"])

    def test_no_section_split_if_heading_or_amount_match_is_ambiguous(self):
        for case in ("outdent", "above", "sign", "extra", "gap", "mask", "unknown"):
            image, request, tables = self.section()
            if case == "outdent":
                request["lineRects"][-3][0] = 22
            elif case == "above":
                request["lines"][-1] = ("$704", 350, 53)
            elif case == "sign":
                request["lines"][-1] = ("($704)", 350, 64)
            elif case == "extra":
                request["lines"].append(("−", 322, 54))
                request["lineRects"].append([320, 51, 324, 57])
            elif case == "gap":
                request["lineRects"][-4][3] = 62
            elif case == "mask":
                image.paste(0, (140, 50, 172, 59))
            else:
                image.paste(0, (321, 51, 323, 54))
            self.assertIsNone(refine_periods(image, request, tables), case)


class AnnualSectionsTests(unittest.TestCase):
    @staticmethod
    def sample(factor=1):
        parts = [
            [["", "2024", "2023"], ["Cash", "$70", "$50"], ["Bonds", "80", "10"],
             ["Total assets", "$150", "$60"]],
            [["Liabilities", "", ""], ["Loans", "$80", "$20"], ["Equity", "70", "40"],
             ["Total liabilities and equity", "$150", "$60"]]
        ]
        image = Image.new("L", (400, 220), 255)
        tables, lines = [], []
        for i, cells in enumerate(parts):
            boxes = []
            for j, row in enumerate(cells):
                y = 116*i + 24*j
                boxes.append([[0,y,200,y+22], [200,y,300,y+22], [300,y,400,y+22]])
                for text, x in zip(row, (90, 275, 375)):
                    if text:
                        image.paste(20, (x, y+6, x+4, y+16))
                        lines.append([text, (x+2)*factor, (y+11)*factor])
            tables.append(dict(cells=cells, boxes=boxes, estimated=True, layoutWarning=True, recovered=True))
        return image, dict(tables=[], lines=lines, factor=factor), tables

    @staticmethod
    def chain():
        parts = [
            [["", "2024", "2023"], ["Sales", "110.1", "80.7"], ["Gross profit", "90.1", "60.7"]],
            [["Expenses", "12.1", "14.4"], ["Operating income", "78.1", "46.3"]],
            [["Interest", "(5.0)", "(4.4)"], ["Income", "73.1", "41.9"]]
        ]
        image = Image.new("L", (400, 220), 255)
        tables, lines = [], []
        y = 0
        for cells in parts:
            boxes = []
            for row in cells:
                boxes.append([[0, y, 200, y+22], [200, y, 300, y+22], [300, y, 400, y+22]])
                for text, x in zip(row, (90, 275, 375)):
                    if text:
                        image.paste(20, (x, y+6, x+4, y+16))
                        lines.append([text, x+2, y+11])
                y += 24
            tables.append(dict(cells=cells, boxes=boxes, estimated=True, layoutWarning=True, recovered=True))
            y += 18
        return image, dict(tables=[], lines=lines), tables

    def test_annual_subtotals_allow_rounding_and_preserve_every_crop(self):
        image, req, tables = self.chain()
        result = align_rows(image, req, tables)
        for key in ("cells", "boxes"):
            self.assertEqual(result[key], [r for t in tables for r in t[key]])
        self.assertTrue(result["layoutWarning"] and result["estimated"])
        self.assertIsNone(align_rows(image, req, [result]))

    def test_broken_chains_are_not_a_reason_to_join_blocks(self):
        for issue in ("rounding exceeded", "mixed signs", "mixed currencies", "malformed",
                      "second header", "mask", "misalignment"):
            image, req, tables = self.chain()
            if issue == "rounding exceeded":
                tables[2]["cells"][-1][2] = "42.1"
            elif issue == "mixed signs":
                tables[2]["cells"][0][2] = "4.4"
            elif issue == "mixed currencies":
                req["lines"].extend([["$", 252, 37], ["€", 352, 37]])
            elif issue == "malformed":
                tables[2]["cells"][0][2] = "4,400"
            elif issue == "second header":
                tables[1]["cells"][0] = ["", "2025", "2024"]
            elif issue == "mask":
                image.paste(0, (211, 76, 254, 86))
            else:
                image.paste(10, (295, 96, 299, 106))
            self.assertIsNone(align_rows(image, req, tables), issue)

    def test_only_the_separator_disappears_and_review_is_mandatory(self):
        for factor in (1, 3):
            image, req, tables = self.sample(factor)
            image.paste(20, (210, 98, 395, 99))  # thin subtotal rule
            result = align_rows(image, req, tables)
            for field in ("cells", "boxes"):
                self.assertEqual(result[field], tables[0][field] + tables[1][field])
            self.assertTrue(result["estimated"] and result["recovered"] and result["layoutWarning"])
            self.assertIsNone(align_rows(image, req, [result]))
            self.assertEqual([len(t["cells"]) for t in tables], [4, 4])

    def test_distinct_headers_totals_and_currencies_do_not_join(self):
        for i,r,c,text in [(0,0,1,"2018"), (0,0,0,"Name"), (1,0,2,"2023"), (1,1,1,"€80"),
                           (1,1,2,"(20"), (1,3,2,"$61"), (1,2,2,""), (1,2,2,"30%")]:
            image, req, tables = self.sample()
            tables[i]["cells"][r][c] = text
            self.assertIsNone(align_rows(image, req, tables), text)
        for total in (["$150", "$150"], ["$150", "$ 150"], ["150", "60"], ["$150", "€60"]):
            image, req, tables = self.sample()
            for table in tables:
                table["cells"][-1][1:] = total
            self.assertIsNone(align_rows(image, req, tables))

    def test_never_join_independent_or_uncertain_grids(self):
        image, req, tables = self.sample()
        self.assertIsNone(align_rows(image, dict(req, tables=tables), tables))
        self.assertIsNone(align_rows(image, dict(req, factor=2), tables))
        self.assertIsNone(align_rows(image, dict(req, lines=req["lines"]+[["New",30,108]]), tables))
        for key, value in (("estimated", False), ("layoutWarning", False), ("recovered", False), ("fallback", True)):
            self.assertIsNone(align_rows(image, req, [tables[0],dict(tables[1], **{key:value})]))
        tables[1]["boxes"][0][0][1] = 160
        self.assertIsNone(align_rows(image, req, tables))

    def test_mask_touching_a_rule_blocks_repair(self):
        image, req, tables = self.sample()
        image.paste(0, (205, 26, 295, 44))
        image.paste(0, (200, 26, 300, 27))
        self.assertIsNone(align_rows(image, req, tables))

    def test_mask_gap_and_misaligned_amount_block_repair(self):
        for rect in ((5,5,45,19), (225,98,250,109), (310,144,342,158), (290,30,295,40)):
            image, req, tables = self.sample()
            image.paste(0, rect)
            self.assertIsNone(align_rows(image, req, tables), rect)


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

    def test_stacked_date_crops_cannot_follow_a_replaced_heading(self):
        image = Image.new("L", (200, 80), 255)
        parts = [[[80, 0, 140, 20], [80, 20, 140, 40]],
                 [[140, 0, 200, 20], [140, 20, 200, 40]]]
        dates = dict(cells=[["Period", "March 31 2025", "March 31 2024"], ["Cash", "20", "10"]],
                     boxes=[[[0, 0, 80, 40], [80, 0, 140, 40], [140, 0, 200, 40]],
                            [[0, 40, 80, 80], [80, 40, 140, 80], [140, 40, 200, 80]]],
                     _headerParts=parts, _statement=True, recovered=True, layoutWarning=True)
        with (patch.object(reader.annual_grid, "propose", return_value=None),
              patch.object(reader.body_grid, "propose", return_value=None),
              patch.object(reader.geometry, "recover", return_value=[dates]),
              patch.object(reader.statement_grid, "single_period") as refine):
            grids, evidence, allow_revision = reader._layout(
                image, {"tables": [], "lines": []}, time.monotonic()+6)
        refine.assert_not_called()
        self.assertIs(grids[0], dates)
        self.assertIsNone(evidence)
        self.assertFalse(allow_revision)


class RestoredRowsTests(unittest.TestCase):
    @staticmethod
    def schedule(headers=(("", "2021", "2020"),), *, wrap=False, missing=()):
        """Synthetic crop grid and a separate positioned transcript."""
        rows = [list(r) for r in headers]
        if wrap:
            rows.extend([["Interest on long term debt", "", ""], ["due in December", "(82)", "14"]])
        rows.extend([["Rent", "36", "18"], ["Insurance", "104", "101"], ["Tax", "52", "44"]])
        image = Image.new("L", (400, 60+24*len(rows)), 255)
        boxes, lines, rects = [], [], []

        def print_line(s, x, y):
            lines.append([s, x, y])
            rects.append([x-15, y-8, x+15, y+8])
            image.paste(40, (x-2, y-5, x+2, y+5))

        for i, row in enumerate(rows):
            top = 48+24*i
            boxes.append([[0, top, 200, top+24], [200, top, 300, top+24], [300, top, 400, top+24]])
            for text, x in zip(row, (90 if row[0][:1].islower() else 70, 250, 350)):
                if text:
                    print_line(text, x, top+12)
        for args in missing:
            print_line(*args)
        tables = [{"cells": rows, "boxes": boxes}]
        return image, {"lines": lines, "lineRects": rects, "tables": tables}, tables

    def test_detached_scale_preserves_body_and_requires_review(self):
        image, request, tables = self.schedule(missing=[("(in millions)", 300, 36)])
        result = restore_rows(image, request, tables)
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertEqual(result["cells"][0], ["", "(in millions)", ""])
        self.assertEqual(result["cells"][1:], tables[0]["cells"])
        self.assertEqual(result["boxes"][1:], tables[0]["boxes"])

    def test_unmatched_data_conflicting_units_and_masks_abstain(self):
        for extra in ("(42)", "−", "(in thousands)"):
            args = self.schedule(missing=[("(in millions)", 300, 44), (extra, 300, 28)])
            self.assertIsNone(restore_rows(*args))
        image, request, tables = self.schedule(missing=[("($000)", 300, 36)])
        image.paste(0, (215, 78, 285, 92))
        self.assertIsNone(restore_rows(image, request, tables))

    def test_multirow_dates_keep_their_own_printed_rows(self):
        for heading in (("", "April 30", "May 1"), ("", "July 1", "June 30")):
            for caption in ([], [("", "Years ended", "")], [("", "Year ended", "Quarter ended")]):
                for label in ("", "As of"):
                    headers = [*caption, heading, (label, "2021", "2020")]
                    with self.subTest(headers=headers):
                        self.assertIsNone(restore_rows(*self.schedule(headers)))

    def test_wrap_repair_preserves_date_rows_and_amount_crops(self):
        headers = [("", "June 30", "March 31"), ("As of", "2021", "2020")]
        image, request, tables = self.schedule(headers, wrap=True)
        result = restore_rows(image, request, tables)
        self.assertEqual(result["cells"][:2], tables[0]["cells"][:2])
        self.assertEqual(result["boxes"][2][1:], tables[0]["boxes"][3][1:])
        self.assertEqual(result["cells"][2][1:], ["(82)", "14"])

    def test_wrap_keeps_signed_figures_and_requires_return_to_margin(self):
        image, request, tables = self.schedule(wrap=True)
        result = restore_rows(image, request, tables)
        self.assertEqual(result["cells"][1], ["Interest on long term debt due in December", "(82)", "14"])
        self.assertEqual(result["boxes"][1][1:], tables[0]["boxes"][2][1:])
        self.assertTrue(result["layoutWarning"])
        rent = next(i for i, line in enumerate(request["lines"]) if line[0] == "Rent")
        request["lineRects"][rent][0] += 20
        self.assertIsNone(restore_rows(image, request, tables))

    def test_printed_amount_must_be_present_on_the_continuation_baseline(self):
        image, request, tables = self.schedule(wrap=True)
        for line in request["lines"]:
            if line[0] in ("(82)", "14"):
                line[2] += 11
        self.assertIsNone(restore_rows(image, request, tables))

    def test_detached_section_needs_an_indented_item_below_it(self):
        image, request, tables = self.schedule(
            [("", "2021", "2020"), ("", "", "")], missing=[("Expenditure:", 50, 84)])
        del tables[0]["boxes"][1], tables[0]["cells"][1]
        result = restore_rows(image, request, tables)
        self.assertEqual(result["cells"][1], ["Expenditure:", "", ""])
        request["lineRects"][-1][0] = 49
        self.assertIsNone(restore_rows(image, request, tables))

    def test_separate_periods_and_unrelated_earlier_amounts_abstain(self):
        for prior in (("Receipts", "29", "61"), ("", "2019", "2018")):
            args = self.schedule([prior, ("", "March 30", "March 31"), ("", "2021", "2020")])
            self.assertIsNone(restore_rows(*args))

    def test_shorter_label_and_overlapping_empty_amount_crop_cannot_hide_a_dash(self):
        image, request, tables = self.schedule(wrap=True)
        boxes = tables[0]["boxes"]
        boxes[1][0][3] -= 8
        boxes[1][1][3] += 6
        boxes[2][1][0] += 24
        self.assertIsNotNone(restore_rows(image, request, tables))
        for y in (92, 99):
            marked = image.copy()
            marked.paste(32, (203, y, 219, y+1))
            self.assertIsNone(restore_rows(marked, request, tables))


class ReconstructedScheduleTests(unittest.TestCase):
    @staticmethod
    def collapsed(headers=(("", "2021", "2020"),)):
        """An independent transcript, with the two year columns fused in the draft."""
        image, request, (native,) = RestoredRowsTests.schedule(headers)
        rows = [[a, (b + " " + c).strip()] for a, b, c in native["cells"]]
        boxes = [[a, [b[0], b[1], c[2], c[3]]] for a, b, c in native["boxes"]]
        return image, request, [{"cells": rows, "boxes": boxes}]

    def test_reconstructs_only_printed_figures_under_years(self):
        image, request, tables = self.collapsed([
            ("Earnings", "", ""), ("", "2021", "2020"), ("Operating costs:", "", ""),
            ("Premises", "(85)", "−42"), ("Shipping", "", "7.4")])
        result = reconstruct_schedule(image, request, tables)
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertEqual(result["cells"], request["tables"][0]["cells"])
        self.assertEqual(tables[0]["cells"][3], ["Premises", "(85) −42"])
        self.assertIsNone(reconstruct_schedule(image, request, [result]))

    def test_irregular_periods_and_unverified_ink_abstain(self):
        for heading in (("", "2021", "2016"), ("", "2021", "2021")):
            self.assertIsNone(reconstruct_schedule(*self.collapsed([heading])))
        image, request, tables = self.collapsed()
        for fill in (0, 255):
            changed = image.copy()
            changed.paste(fill, (235, 76, 265, 92))
            self.assertIsNone(reconstruct_schedule(changed, request, tables))

    def test_bar_straddling_a_row_boundary_blocks_reconstruction(self):
        image, request, tables = self.collapsed()
        self.assertIsNotNone(reconstruct_schedule(image, request, tables))
        image.paste(0, (310, 92, 330, 100))
        self.assertIsNone(reconstruct_schedule(image, request, tables))

    def test_conflicting_sign_duplicate_or_invented_digit_abstains(self):
        for changed in ("(36) 18", "36 36 18", "36 180", "18 36"):
            image, request, tables = self.collapsed()
            tables[0]["cells"][1][1] = changed
            self.assertIsNone(reconstruct_schedule(image, request, tables))
        image, request, tables = self.collapsed()
        request["tables"][0]["cells"][1][1] = "−36"
        self.assertIsNone(reconstruct_schedule(image, request, tables))
        request["tables"][0]["cells"][1][1:] = ["18", "36"]
        self.assertIsNone(reconstruct_schedule(image, request, tables))

    def test_unrelated_tables_and_ambiguous_dates_abstain(self):
        image, request, tables = self.collapsed()
        request["tables"] *= 2
        self.assertIsNone(reconstruct_schedule(image, request, tables))
        for top in (("", "2019", "2018"), ("", "April 30", "May 1")):
            self.assertIsNone(reconstruct_schedule(*self.collapsed([top, ("", "2021", "2020")])))

    def test_overlapping_columns_and_missing_rails_abstain(self):
        image, request, tables = self.collapsed()
        request["lineRects"][3][2] = 345
        self.assertIsNone(reconstruct_schedule(image, request, tables))
        image, request, tables = self.collapsed()
        # The line coordinates remain regular, but the ink is not aligned.
        image.paste(255, (235, 76, 265, 92))
        image.paste(40, (221, 78, 225, 88))
        request["lineRects"][3][0] = 218
        self.assertIsNone(reconstruct_schedule(image, request, tables))

    def test_hanging_label_checks_entire_value_region(self):
        image, request, tables = self.collapsed([
            ("", "2021", "2020"), ("Interest on loans of", "", ""), ("foreign subsidiaries", "(26)", "18")])
        result = reconstruct_schedule(image, request, tables)
        self.assertEqual(result["cells"][1], ["Interest on loans of foreign subsidiaries", "(26)", "18"])
        image.paste(0, (321, 78, 339, 79))
        self.assertIsNone(reconstruct_schedule(image, request, tables))

    def test_same_indent_suggests_siblings_not_a_wrapped_label(self):
        args = self.collapsed([("", "2021", "2020"), ("Interest on loans of", "", ""),
                               ("foreign subsidiaries", "(26)", "18"), ("domestic subsidiaries", "53", "42")])
        self.assertIsNone(reconstruct_schedule(*args))

    def test_left_period_caption_needs_clear_space_beside_it(self):
        image, request, tables = self.collapsed([("Year ended", "", ""), ("March 31", "2021", "2020")])
        result = reconstruct_schedule(image, request, tables)
        self.assertEqual(result["cells"][0], ["Year ended March 31", "2021", "2020"])
        image.paste(0, (231, 58, 252, 59))
        self.assertIsNone(reconstruct_schedule(image, request, tables))

    def test_currency_band_distinct_from_the_following_section(self):
        image, request, (table,) = RestoredRowsTests.schedule([
            ("", "2021", "2020"), ("", "$", "$"), ("Expenses:", "", "")])
        draft = {key: [row[:] for row in table[key]] for key in ("cells", "boxes")}
        for key in draft:
            draft[key][1][0] = draft[key].pop(2)[0]
        result = reconstruct_schedule(image, request, [draft])
        self.assertTrue(result["layoutWarning"])
        self.assertEqual(result["cells"], table["cells"])


if __name__ == "__main__":
    unittest.main()
