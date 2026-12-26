"""Offline projection tests. Run python3.13 -I -B -S after staging."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "dist/pane/stage/ocr-vendor")]
from PIL import Image

from recover_layout import _restore_left_edge, _split_dates, printed_crop, recover, restore_headings, separate_periods
from table_structure import ruled_photo
from recover_layout import item_columns, leading_rows, read_header, prefer_header
from second_reader import recover_layout, redundant_column
import statement_grid


def schedule(textured=False, caption=False):
    """Synthetic scan with two right-aligned amount columns and a long gap."""
    image = Image.new("L",(750,284),185 if textured else 248)
    if textured:
        for x in range(0,image.width,5):
            image.paste(153,(x,0,x+2,image.height))
    cells,lines = [],[]
    def print_run(end,y,n):
        for x in range(end-n*7,end,7):
            image.paste(21,(x+3,y,x+7,y+14))
    if caption:
        print_run(667,6,28)
        lines.append(("Fiscal years",565,12))
    for i in range(7):
        y = 34+i*29+(34 if i==6 else 0)
        print_run(110+i*5,y,12)
        for x in range(160,333,10):
            image.paste(35,(x,y+12,x+2,y+14))
        print_run(510,y,8-i%3)
        print_run(697,y,6+i%3)
        if i==3:
            image.paste(10,(340,y+18,725,y+19))
        row = ["Item",str(i+1),str(i+11)]
        cells.append(row)
        lines.extend((text,x,y+7) for text,x in zip(row,(70,482,673)))
    return image,cells,lines


class PrintedHeadingTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (400, 180), 255)
        self.rows = [["", "2022", "2021"]] + [
            ["Line " + str(i), str(i+20), str(i+70)] for i in range(4)]
        self.boxes = [[[l, y, r, y+20] for l, r in ((0, 200), (200, 300), (300, 400))]
                      for y in range(80, 180, 20)]
        self.table = {"cells": self.rows, "boxes": self.boxes}
        self.lines = [["Statement of", 75, 12], ["changes", 70, 32], ["(in millions)", 65, 54]]
        for row, boxes in zip(self.rows, self.boxes):
            self.lines.extend([s, (l+r)//2, t+10] for s, (l, t, r, b) in zip(row, boxes) if s)

    def project(self, native=None):
        rects = [[x-20, y-7, x+20, y+7] for s, x, y in self.lines]
        table = self.table if native is None else {"cells": native}
        request = {"lines": self.lines, "lineRects": rects, "tables": [table]}
        return leading_rows(self.image, request, [self.table])

    def test_title_and_units_are_separate_and_require_review(self):
        result = self.project()
        self.assertEqual(result["cells"][:2], [["Statement of changes", "", ""], ["(in millions)", "", ""]])
        self.assertEqual(result["cells"][2:], self.rows)
        self.assertEqual(result["boxes"][2:], self.boxes)
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertEqual(len(self.rows), 5)

    def test_merged_captions_must_preserve_existing_text(self):
        self.rows.insert(0, ["Statement of changes (in millions)", "", ""])
        self.boxes.insert(0, [[0, 0, 400, 80], None, None])
        self.assertEqual(len(self.project()["cells"]), 7)
        self.rows[0][0] = "Statement of changes (in thousands)"
        self.assertIsNone(self.project())

    def test_title_gap_follows_the_nearby_year_on_a_sloping_scan(self):
        self.lines[2] = ["June 30", 340, 78]
        self.lines[4][2] = 96
        self.assertEqual(self.project()["cells"][1], ["", "June 30", ""])
        self.lines[2][1] = 242
        self.assertIsNone(self.project())

    def test_split_a_merged_title_without_flattening_the_column_heading(self):
        self.rows.insert(0, ["Results (in millions)", "Year ended", ""])
        self.boxes.insert(0, [[0, 20, 200, 80], [200, 20, 400, 80], None])
        self.lines[:3] = [["Results", 75, 35], ["(in millions)", 90, 62], ["Year ended", 301, 65]]
        result = self.project()
        self.assertEqual(result["cells"][:2], [["Results", "", ""], ["(in millions)", "Year ended", ""]])
        self.assertEqual(result["boxes"][2:], self.boxes[1:])
        self.assertTrue(result["layoutWarning"])
        self.assertEqual(self.rows[0][0], "Results (in millions)")
        self.lines[2][0] = "Quarter ended"
        self.assertIsNone(self.project())

    def test_close_unit_requires_independent_confirmation_of_both_lines(self):
        self.lines[:3] = [["(in millions)", 84, 78]]
        self.boxes[0][0][1] = 70
        self.rows[0][0] = "(in millions)"
        self.assertIsNone(self.project())
        native = [["(in millions)", "", ""], ["", "2022", "2021"]]
        result = self.project(native)
        self.assertEqual(result["cells"][:2], native)
        self.assertEqual(result["boxes"][2:], self.boxes[1:])
        self.assertTrue(result["layoutWarning"])
        native[0][0] = self.lines[0][0] = self.rows[0][0] = "Financing"
        self.assertIsNone(self.project(native))

    def test_detached_scale_needs_a_gap_and_a_matching_native_row(self):
        self.lines[:3] = [["(dollars in millions)", 300, 75]]
        self.lines[1][2] = self.lines[2][2] = 50
        for box in self.boxes[0]:
            box[1], box[3] = 40, 60
        self.assertIsNone(self.project())
        native = [self.rows[0], ["", "(dollars in millions)", ""]]
        result = self.project(native)
        self.assertEqual(result["cells"][:2], native)
        self.assertEqual(result["cells"][2:], self.rows[1:])
        self.assertEqual(result["boxes"][2:], self.boxes[1:])
        self.assertTrue(result["layoutWarning"])
        self.boxes[0][1][3] = 80
        self.assertIsNone(self.project(native))
        self.boxes[0][1][3] = 60
        self.image.paste(0, (210, 68, 245, 80))
        self.assertIsNone(self.project(native))
        self.image.paste(255, (210, 68, 245, 80))
        self.lines.insert(0, ["(in thousands)", 70, 19])
        self.assertIsNone(self.project([["(in thousands)", "", ""]]+native))
        self.lines.pop(0)
        native[1][1] = self.lines[0][0] = "(1,000)"
        self.assertIsNone(self.project(native))

    def test_repeated_years_must_have_distinct_aligned_group_labels(self):
        self.image = Image.new("L", (600, 180), 255)
        self.lines[:3] = [["Segment report", 98, 29], ["East", 284, 65], ["West", 480, 65]]
        for row, band in zip(self.rows, self.boxes):
            row.extend(row[1:])
            for value, (l, t, r, b) in zip(row[3:], band[1:]):
                band.append([l+200, t, r+200, b])
                self.lines.append([value, (l+r)//2+200, t+10])
        self.rows.insert(0, ["", "East", "", "West", ""])
        self.boxes.insert(0, [None, [200, 50, 400, 80], None, [400, 50, 600, 80], None])
        result = self.project()
        self.assertEqual(result["cells"][1:], self.rows)
        self.assertEqual(result["boxes"][1:], self.boxes)
        self.assertTrue(result["layoutWarning"])
        self.lines[2][1] = 396
        self.assertIsNone(self.project())
        self.lines[2][1] = 480
        self.lines[2][0] = self.rows[0][3] = "East"
        self.assertIsNone(self.project())

    def test_require_the_printed_years_in_order(self):
        self.lines[3][0], self.lines[4][0] = self.lines[4][0], self.lines[3][0]
        self.assertIsNone(self.project())

    def test_require_an_intact_first_amount_row(self):
        self.lines.append(["80", 252, 114])
        self.assertIsNone(self.project())
        self.lines.pop()
        self.rows[1] = ["", "", ""]
        self.assertIsNone(self.project())

    def test_restore_separate_section_only_with_its_own_printed_line(self):
        self.rows[1][0] = "Assets: Cash"
        self.assertIsNone(self.project())
        self.lines[5] = ["Cash", 100, 114]
        self.lines.append(["Assets:", 100, 98])
        self.boxes[1][0][1] = 96
        self.boxes[0][0][3] = 96
        self.image.paste(40, (84, 99, 109, 102))
        projected = self.project()
        self.assertEqual(projected["cells"][3:5], [["Assets:", "", ""], ["Cash", "20", "70"]])
        self.assertEqual(self.rows[1][0], "Assets: Cash")

    def test_reject_mask_and_uncertain_header_break(self):
        self.image.paste(0, (210, 115, 245, 125))
        self.assertIsNone(self.project())
        self.image.paste(255, (210, 115, 245, 125))
        self.image.paste(0, (220, 14, 267, 23))
        self.assertIsNone(self.project())
        self.image.paste(255, (220, 14, 267, 23))
        self.lines[2][2] = 78
        self.assertIsNone(self.project())

    def test_reject_competing_amount_and_hanging_continuation(self):
        self.lines.append(["800", 330, 54])
        self.assertIsNone(self.project())
        self.lines.pop()
        self.rows[1] = ["A long label running", "", ""]
        self.rows[2][0] = "onto another line"
        self.assertIsNone(self.project())


class AnnualSectionTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (400, 154), 255)
        self.rows = [["", "2021", "2020"], ["Costs Freight", "(12)", "23"],
                     ["Supplies", "24", "31"], ["Rent", "27", "15"], ["Insurance", "17", "12"]]
        self.boxes = [[[l, t, r, b] for l, r in ((0, 200), (200, 300), (300, 400))]
                      for t, b in ((0, 22), (22, 66), (66, 88), (88, 110), (110, 132))]
        self.lines = [["2021", 250, 11], ["2020", 350, 11], ["Costs", 45, 33], ["Freight", 78, 55]]
        for i, row in enumerate(self.rows[1:], 1):
            y = 33+22*i
            if i > 1:
                self.lines.append([row[0], 78, y])
            self.lines.extend([[row[1], 250, y], [row[2], 350, y]])

    def project(self):
        table = {"cells": self.rows, "boxes": self.boxes}
        rects = [[x-18, y-7, x+18, y+7] for s, x, y in self.lines]
        request = {"lines": self.lines, "lineRects": rects, "tables": [table]}
        return leading_rows(self.image, request, [table])

    def test_require_two_aligned_siblings_and_preserve_signed_values(self):
        result = self.project()
        self.assertEqual(result["cells"][1:3], [["Costs", "", ""], ["Freight", "(12)", "23"]])
        self.assertEqual(result["boxes"][2][1:], self.boxes[1][1:])
        self.assertEqual(result["boxes"][3:], self.boxes[2:])
        self.assertTrue(result["layoutWarning"])
        self.assertEqual(self.rows[1][0], "Costs Freight")
        self.lines[6][1] = 45
        self.assertIsNone(self.project())

    def test_reject_staggered_amounts_changed_sign_and_hanging_wrap(self):
        self.lines[4][2] = 33
        self.assertIsNone(self.project())
        self.lines[4][2] = 55
        self.lines[4][0] = "12"
        self.assertIsNone(self.project())
        self.lines[4][0] = "(12)"
        self.lines[2][0] = "Amount allocated to the"
        self.rows[1][0] = "Amount allocated to the Freight"
        self.assertIsNone(self.project())

    def test_detach_section_below_years_only_with_independent_baselines(self):
        self.rows[0][0] = self.lines[2][0] = "Costs:"
        self.rows[1][0] = "Freight"
        for upper, lower in zip(self.boxes[0], self.boxes[1]):
            upper[3] = lower[1] = 44
        self.assertEqual(self.project()["cells"][:2], [["", "2021", "2020"], ["Costs:", "", ""]])
        self.lines[2][2] = 12
        self.assertIsNone(self.project())

    def test_overlapping_qualifier_does_not_hide_dash_in_another_column(self):
        self.rows[1][0] = "Freight"
        self.lines[2][0] = "Costs:"
        self.lines.append(["(Note 1)", 350, 24])
        for box in self.boxes[1]:
            box[1] = 44
        self.rows.insert(1, ["Costs:", "", "(Note 1)"])
        self.boxes.insert(1, [[0, 22, 200, 44], [200, 22, 300, 44], [300, 22, 400, 44]])
        self.assertEqual(self.project()["cells"][1:3], [["", "", "(Note 1)"], ["Costs:", "", ""]])
        self.image.paste(0, (240, 27, 249, 29))
        self.assertIsNone(self.project())

    def test_unit_needs_its_own_printed_line(self):
        self.lines[2][0], self.lines[3][0] = "COSTS", "(in millions)"
        self.rows[1] = ["COSTS (in millions)", "", ""]
        del self.lines[4:6]
        self.assertEqual(self.project()["cells"][1:3], [["COSTS", "", ""], ["(in millions)", "", ""]])
        self.lines[3][2] = 35
        self.assertIsNone(self.project())

    def test_keep_vertical_rule_but_reject_unread_dash_or_redaction(self):
        self.image.paste(0, (300, 0, 301, 140))
        self.assertTrue(self.project()["layoutWarning"])
        self.image.paste(0, (240, 33, 248, 35))
        self.assertIsNone(self.project())
        self.image.paste(255, (240, 33, 248, 35))
        self.image.paste(0, (320, 90, 365, 102))
        self.assertIsNone(self.project())


class ClippedMarginTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (200, 66), 240)
        for y in (5, 25, 45, 64):
            self.image.paste(50, (0, y, 200, y+1))
        self.rows = [["", ""], ["18", "32"], ["12", "85"], ["76", "72"]]
        self.boxes = [[[0, y, 100, b], [100, y, 200, b]]
                      for y, b in ((0, 6), (6, 26), (26, 46), (46, 66))]
        self.lines = [[text, x, y] for row, y in zip(self.rows[1:], (16, 36, 56))
                      for text, x in zip(row, (50, 150))]
        self.table = {"cells": self.rows, "boxes": self.boxes}

    def project(self):
        rects = [[x-12, y-6, x+12, y+6] for _, x, y in self.lines]
        request = {"lines": self.lines, "lineRects": rects, "tables": [self.table]}
        return ruled_photo(self.image, request, [self.table])

    def test_preserve_cells_and_review_clipped_grid(self):
        result = self.project()
        self.assertEqual(result["cells"], self.rows[1:])
        self.assertEqual(result["boxes"], self.boxes[1:])
        self.assertTrue(result["layoutWarning"])

    def test_require_the_printed_boundary_and_no_short_stroke(self):
        self.image.paste(0, (20, 2, 35, 3))
        self.assertIsNone(self.project())
        self.image.paste(240, (0, 0, 200, 6))
        self.assertIsNone(self.project())

    def test_keep_observed_content_and_regular_blank_rows(self):
        self.lines.append(["Year", 45, 3])
        self.assertIsNone(self.project())
        self.lines.pop()
        self.boxes[0][0][3] = 15
        self.assertIsNone(self.project())

    def test_abstain_on_merged_amounts_or_redaction(self):
        self.lines[0][0] = "1"
        self.lines.append(["8", 58, 18])
        self.assertIsNone(self.project())
        self.lines.pop()
        self.lines[0][0] = "18"
        self.image.paste(0, (25, 0, 80, 7))
        self.assertIsNone(self.project())


class ItemColumnTests(unittest.TestCase):
    @staticmethod
    def receipt(names=("1 Paper","2 Coffee","1 Milk"), prices=("1.50","2.50","3.50")):
        image = Image.new("L",(300,34*len(names)+8),255)
        lines, rects, boxes = [], [], []
        for i,(name,price) in enumerate(zip(names,prices)):
            y = 6+i*34
            for left,right in ((12,18),(33,107),(235,276)):
                image.paste(46,(left,y+2,right,y+18))
            lines.extend([[name,60,y+10],[price,255,y+10]])
            rects.extend([[10,y,110,y+20],[230,y,280,y+20]])
            # Native cells extend into the whitespace between the text boxes.
            boxes.append([[0,y,190,y+20],[190,y,300,y+20]])
        table = {"cells":[[a,b] for a,b in zip(names,prices)],"boxes":boxes}
        return image, {"lines":lines,"lineRects":rects}, [table]

    def test_quantity_split_preserves_all_tokens_geometry_and_review(self):
        image,request,tables = self.receipt()
        expected = [["1","Paper","1.50"],["2","Coffee","2.50"],["1","Milk","3.50"]]
        for padded in (False,True):
            if padded:
                for row,boxes in zip(tables[0]["cells"],tables[0]["boxes"]):
                    row.insert(0,"")
                    boxes.insert(0,None)
            result = item_columns(image,request,tables)
            self.assertEqual(result["cells"],expected)
            self.assertEqual(result["boxes"],[
                [[10,y,25,y+20],[25,y,110,y+20],[230,y,280,y+20]] for y in (6,40,74)])
            self.assertTrue(result["estimated"] and result["recovered"] and result["layoutWarning"])
            self.assertEqual(tables[0]["cells"][1][-2:],["2 Coffee","2.50"])

    def test_missing_quantity_needs_three_other_cuts_and_an_aligned_label(self):
        names = ("1 Paper","2 Coffee","1 Milk","Tea")
        prices = ("1.50","2.50","3.50","4. 50")
        image,request,tables = self.receipt(names,prices)
        image.paste(255,(10,108,30,128))
        request["lineRects"][6][0] = 32
        request["lines"][6][1] = 71
        result = item_columns(image,request,tables)
        self.assertEqual(result["cells"][-1],["","Tea","4. 50"])
        self.assertEqual(result["boxes"][-1],[None,[32,108,110,128],[230,108,280,128]])
        self.assertTrue(result["estimated"] and result["layoutWarning"])
        request["lineRects"][6][0] = 70
        request["lines"][6][1] = 90
        self.assertIsNone(item_columns(image,request,tables))
        self.assertIsNone(item_columns(*self.receipt(names[1:],prices[1:])))

    def test_narrow_one_requires_a_visible_gap_and_three_regular_cuts(self):
        for count in (3,4):
            names = ("1 Paper","2 Coffee","1 Milk","1 [Box] Tea")[-count:]
            prices = ("1,500","2, 500","3,500","4,500")[-count:]
            image,request,tables = self.receipt(names,prices)
            y = 6+34*(count-1)
            image.paste(255,(10,y,33,y+20))
            image.paste(46,(18,y+2,19,y+18))
            self.assertIsNone(item_columns(image,request,tables))
            # Only the taller crop sees the serif.
            image.paste(46,(14,y+2,19,y+4))
            result = item_columns(image,request,tables)
            if count == 3:
                self.assertIsNone(result)
                continue
            self.assertEqual(result["cells"][-1],["1","[Box] Tea","4,500"])
            self.assertEqual([row[2] for row in result["cells"]],list(prices))
            self.assertTrue(result["layoutWarning"])
            request["lines"][-2][0] = tables[0]["cells"][-1][0] = "2 [Box] Tea"
            self.assertIsNone(item_columns(image,request,tables))

    def test_clip_only_one_pixel_when_the_line_midpoint_agrees(self):
        image,request,tables = self.receipt()
        image = image.crop((0,0,300,94))
        rect = request["lineRects"][-2]
        request["lines"][-2][1] = 55
        self.assertIsNone(item_columns(image,request,tables))
        request["lines"][-2][1] = 60
        rect[3] = 95
        self.assertEqual(item_columns(image,request,tables)["boxes"][-1][0][3],94)
        self.assertEqual(rect[3],95)
        rect[3] = 96
        self.assertIsNone(item_columns(image,request,tables))
        rect[3] = 95
        request["lines"][-2][2] = 80
        self.assertIsNone(item_columns(image,request,tables))

    def test_partial_bars_on_ink_across_cuts_and_in_margins_abstain(self):
        for rectangle in ((246,46,256,52),(20,44,30,50),(196,2,206,8),(290,104,300,110)):
            image,request,tables = self.receipt()
            image.paste(0,rectangle)
            self.assertIsNone(item_columns(image,request,tables),rectangle)

    def test_mask_outside_proposed_crops_still_protects_the_original_cell(self):
        image,request,tables = self.receipt()
        image.paste(0,(125,44,174,56))
        self.assertIsNone(item_columns(image,request,tables))
        image,request,tables = self.receipt()
        # The proposed price can also reach past a clipped native box.
        tables[0]["boxes"][0][1][2] = 220
        image.paste(0,(12,8,18,24))
        self.assertIsNone(item_columns(image,request,tables))
        image,request,tables = self.receipt()
        image.paste(0,(238,10,270,22))
        self.assertIsNone(item_columns(image,request,tables))

    def test_quantity_requires_an_ink_gap_and_aligned_unscaled_rows(self):
        for issue in ("gap","scale","baseline","stale","height","reused","column","edge","rect","line"):
            image,request,tables = self.receipt()
            if issue=="gap":
                image.paste(46,(18,42,33,58))
            elif issue=="scale":
                request["factor"] = 2
            elif issue=="baseline":
                request["lines"][3][2] += 14
                request["lineRects"][3] = [230,54,280,74]
            elif issue=="stale":
                request["lineRects"][3] = [230,74,280,94]
            elif issue=="height":
                request["lineRects"][3] = [230,47,280,53]
            elif issue=="reused":
                request["lineRects"][3] = request["lineRects"][1]
            elif issue=="column":
                request["lineRects"][3] = [202,40,252,60]
                request["lines"][3][1] = 227
            elif issue=="edge":
                request["lineRects"][1][2] = 301
            elif issue=="rect":
                request["lineRects"].pop()
            else:
                request["lineRects"].pop()
                request["lines"].pop()
            self.assertIsNone(item_columns(image,request,tables),issue)

    def test_skip_numbered_lists_ambiguous_prices_and_incomplete_tokens(self):
        for options in [dict(names=("1 Paper","2 Coffee","3 Milk")),
                        dict(names=("1 Paper","2 Paper","1 Paper")),
                        dict(names=("1 Paper","2 Coffee","1 #5")),
                        dict(prices=("1.50","1.50","1.50")),
                        dict(prices=("1.50","1. 50","1.50")),
                        dict(prices=("1.50","2.50","3.5"))]:
            self.assertIsNone(item_columns(*self.receipt(**options)),options)
        for row in (["1","Paper","1.50"], ["1 Paper extra","1.50"], ["Paper","1.50"], ["1 Paper","1.05"]):
            image,request,tables = self.receipt()
            tables[0]["cells"][0] = row
            self.assertIsNone(item_columns(image,request,tables),row)

    def test_only_one_original_grid_can_be_reconsidered(self):
        image,request,tables = self.receipt()
        self.assertIsNone(item_columns(image,request,tables*2))
        for flag in ("estimated","recovered","fallback","redacted"):
            self.assertIsNone(item_columns(image,request,[{**tables[0],flag:True}]),flag)


class StatementGridTests(unittest.TestCase):
    @staticmethod
    def annual():
        image,rows,lines = schedule()
        rows[0] = ["Period ended","2025","2024"]
        lines[:3] = [(text,x,41) for text,x in zip(rows[0], (70,482,673))]
        merged = [[label,a+" "+b] for label,a,b in rows]
        return image,rows,{"tables":[{"cells":merged}], "lines":lines}

    def test_annual_positions_need_confirmed_years_and_review(self):
        image,rows,request = self.annual()
        result, = recover(image,request)
        self.assertEqual(result["cells"],rows)
        self.assertTrue(result["layoutWarning"] and result["_statement"])
        restore_headings(image,request,[result])
        self.assertTrue(result["layoutWarning"])
        # A complete native table takes priority.
        request["tables"][0]["cells"] = rows
        self.assertIsNone(recover(image,request))

    def test_reject_unplaced_print_two_statements_or_inconsistent_headings(self):
        for change in ("gap","second","extra","duplicate"):
            image,_,request = self.annual()
            lines = request["lines"]
            if change == "gap":
                lines[2] = ("2023",673,41)
            elif change == "second":
                lines[-2:] = [("2025",482,249),("2024",673,249)]
            elif change == "extra":
                lines.append(("200",212,270))
            else:
                lines.append(("2024",673,41))
            result = recover(image,request)
            self.assertFalse(result and result[0].get("_statement"),change)

    def test_rebuild_cannot_drop_native_digits_or_top_edge_amounts(self):
        image,rows,request = self.annual()
        request["tables"][0]["cells"][2][1] += " 49"
        result = recover(image,request)
        self.assertFalse(result and result[0].get("_statement"))
        image,rows,request = self.annual()
        line = request["lines"][4]
        request["lines"][4] = (line[0],line[1],60)
        result, = recover(image,request)
        self.assertEqual(result["cells"],rows)

    def test_full_printed_currency_row_only(self):
        bounds = [[[0,0,100,30],[100,0,200,30],[200,0,300,30]]]
        for text,expected in (("$ 14 $ 26",["$ 14","$ 26"]),
                              ("$ 14 $ 26*",["$ 14 $ 26*",""]),
                              ("$ 14 26",["$ 14 26",""])):
            bands = [(5,25,[(5,80),(140,185),(240,285)])]
            result, = statement_grid._project(bounds,[("Receipts",20,15),(text,185,15)],bands)
            self.assertEqual(result,["Receipts"]+expected)
        # The last column has no ink. A merged reading alone cannot fill it.
        bands = [(5,25,[(5,80),(130,185)])]
        result, = statement_grid._project(bounds,[("$ 14 $ 26",155,15)],bands)
        self.assertEqual(result,["","$ 14 $ 26",""])

    def test_unit_caption_and_footnotes_keep_their_own_row(self):
        image,_,request = self.annual()
        image.paste(255,(0,60,750,81))
        for x in range(475,690,7):
            image.paste(20,(x,63,x+3,77))
        request["lines"][2] = ("2024*",673,41)
        request["lines"][3:6] = [("(in thousands)",585,70)]
        # The caption replaced an amount row in both observations.
        request["tables"][0]["cells"][1] = ["(in thousands)", ""]
        result, = recover(image,request)
        self.assertEqual(result["cells"][:2],[["Period ended","2025","2024*"],["","(in thousands)",""]])
        self.assertEqual(result["cells"][2],["Item","3","13"])
        self.assertTrue(result["layoutWarning"])

    def test_repeated_dots_require_matching_ink_not_just_ocr(self):
        image = Image.new("L",(550,120),255)
        boxes = []
        cells = [["Customer . .","215"], ["Inventory .","320"], ["Partner Inc.","42"]]
        for y in (0,40,80):
            boxes.append([[0,y,430,y+30],[430,y,550,y+30]])
            for x in range(20,66,6):
                image.paste(20,(x,y+5,x+3,y+23))
            for x in range(94,405,25):
                image.paste(20,(x,y+19,x+3,y+22))
        statement_grid._trim_leaders(image,cells,boxes)
        self.assertEqual([r[0] for r in cells],["Customer","Inventory","Partner Inc."])
        cells[0][0] = "Customer . ."
        statement_grid._trim_leaders(image,cells[:1],boxes[:1])
        self.assertEqual(cells[0][0],"Customer . .")

    def test_continuation_cannot_hide_an_unrecognized_figure(self):
        image = Image.new("L",(400,70),255)
        def join():
            cells = [["Investments (fair","",""],["value)","270","380"]]
            bounds = [[[0,y,200,y+26],[200,y,300,y+26],[300,y,400,y+26]] for y in (0,30)]
            return statement_grid._join_wrapped(image,cells,bounds,[],16)[0]
        self.assertEqual(join(),[["Investments (fair value)","270","380"]])
        image.paste(0,(256,8,260,19))
        self.assertEqual(len(join()),2)

    def test_header_pass_is_bounded_and_never_reads_masked_parts(self):
        image = Image.new("L",(200,55),255)
        parts = [[0,0,120,22],[0,23,120,44]]
        read = Mock(side_effect=[("March 25,",94),("2023",91)])
        self.assertEqual(read_header(None,image,parts,read,lambda *args:image),("March 25, 2023",91))
        image.paste(0,(30,29,104,39))
        for invalid in (parts, [parts[0],[-1,0,100,100]],[],[[0,0,4]],None):
            self.assertEqual(read_header(None,image,invalid,read,lambda *args:image),(None,0))
        self.assertEqual(read.call_count,2)

    def test_date_repair_needs_matching_day_and_no_conflicting_year(self):
        second = "February 12, 2025"
        decision = {"value":"Februarv 12.","uncertain":False}
        prefer_header(decision,decision["value"],second)
        self.assertEqual(decision["value"],second)
        self.assertTrue(decision["uncertain"])
        for other in ("February 12, 2024","February 21.","March 12.","Counter 12.","February 12*"):
            decision = {"value":other}
            prefer_header(decision,other,second)
            self.assertEqual(decision,{"value":other})


class RecoverLayoutTests(unittest.TestCase):
    def test_missing_caption_preserves_print_and_years(self):
        image = Image.new("L", (300,100),255)
        for x in range(140,234,5):
            image.paste(30,(x,4,x+2,14))
        def blank():
            return {"cells":[["","2020","2019"],["X","11","12"],["Y","18","19"]],
                    "boxes":[[[x,y,x+100,y+20] for x in (0,100,200)] for y in (25,50,75)]}
        title = ("Quarter ended June 30,",187,9)
        table = blank()
        restore_headings(image,{"lines":[title]},[table])
        self.assertEqual(table["cells"],[[title[0],"",""]]+blank()["cells"])
        self.assertEqual(table["boxes"][1:],blank()["boxes"])
        self.assertGreater(table["boxes"][0][0][2],234)
        self.assertEqual(table["boxes"][0][-1][2],300)
        # Never erase an unplaced number or accept two fragments as a title.
        for lines in ([title,("42",260,9)], [("2021",187,9)], [("Heading",60,9)]):
            table = blank()
            restore_headings(image,{"lines":lines},[table])
            self.assertEqual(table,blank())
        table = blank()
        table["fallback"] = True
        restore_headings(image,{"lines":[]},[table])
        self.assertEqual(table["cells"][0],["","",""])
        self.assertEqual(table["cells"][1:],blank()["cells"])
        self.assertTrue(table["fallback"])

        # A bar removed by the ink splitter must still be checked on the source.
        image.paste(0,(15,4,97,14))
        table = blank()
        restore_headings(image,{"lines":[title]},[table])
        self.assertEqual(table,blank())

    def test_stacked_table_title_stays_with_its_own_block(self):
        image = Image.new("L",(300,180),255)
        for x in range(118,203,5):
            image.paste(0,(x,48,x+2,57))
        cells = [["","2020","2019"],["X","11","12"],["Y","18","19"]]
        def table(offset):
            return {"cells":[r[:] for r in cells],
                    "boxes":[[[x,y,x+100,y+20] for x in (0,100,200)]
                             for y in (offset,offset+40,offset+60)]}
        blocks = [table(20),table(100)]
        restore_headings(image,{"lines":[("RECEIVABLES:",160*3,52*3)],"factor":3},blocks)
        self.assertEqual(blocks[0]["cells"],[cells[0],["RECEIVABLES:","",""],*cells[1:]])
        self.assertEqual(blocks[1],table(100))

    def test_period_row_requires_complete_pairs_and_separate_baselines(self):
        bounds = [[0,0,100,36],[100,0,200,36],[200,0,300,36]]
        lines = [("2023",148,27),("June 30,",150,9),("2022",248,27),("June 29,",247,9)]
        row = ["","2023 June 30,","June 29, 2022"]
        cells,boxes = _split_dates(row,bounds,lines)
        self.assertEqual(cells,[["","June 30,","June 29,"],["","2023","2022"]])
        self.assertEqual(boxes[0][1],[100,0,200,18])
        self.assertEqual(boxes[1][1],[100,18,200,36])
        for alternate in (lines[:-1],lines+[("10",110,15)],lines[:-1]+[("June 29,",246,25)]):
            self.assertIsNone(_split_dates(row,bounds,alternate))
        self.assertIsNone(_split_dates(["Title",*row[1:]],bounds,lines))
        self.assertIsNone(_split_dates(["","101",row[2]],bounds,lines))
        self.assertIsNone(_split_dates(["",row[1],"Item 4 2022"],bounds,
                                       lines[:-1]+[("Item 4",247,9)]))

    def test_splitter_requires_confirmation_even_when_all_crops_are_legible(self):
        cells = [["Item","2023","2022"],["A","1","2"],["B","3","4"],["C","5","6"],["D","7","8"]]
        lines = [(s,50+c*100,10+r*20) for r,row in enumerate(cells) for c,s in enumerate(row)]
        boxes = [[[x,y,x+100,y+20] for x in (0,100,200)] for y in range(0,100,20)]
        image = Image.new("L",(300,100),255)
        for native, warning in (([],True), ([{"cells":cells,"estimated":True}],False)):
            request = {"tables":native,"lines":lines}
            with patch("fast_layout.detect", return_value=[boxes]):
                result = recover_layout(image,request)
            self.assertTrue(result[0]["layoutWarning"])
            restore_headings(image,request,result)
            self.assertEqual(result[0]["layoutWarning"],warning)
        with patch("fast_layout.detect", return_value=[boxes,boxes]):
            blocks = recover_layout(image,request)
        restore_headings(image,request,blocks)
        self.assertTrue(all(block["layoutWarning"] for block in blocks))

    def test_layout_requires_original_grid_and_every_transcript_line(self):
        cells = [["","2023","2022"],["A","1","2"],["B","3","4"],["C","5","6"],["D","7","8"]]
        lines = [(s,50+c*100,10+r*20) for r,row in enumerate(cells) for c,s in enumerate(row) if s]
        original = [[a,b,"",c] for a,b,c in cells]
        def repair(old,seen=lines):
            table = {"cells":[row[:] for row in cells],"layoutWarning":True,
                     "boxes":[[[x,y,x+100,y+20] for x in (0,100,200)] for y in range(0,100,20)]}
            restore_headings(Image.new("L",(300,100),255),{"tables":[{"cells":old}],"lines":seen},[table])
            return table
        self.assertFalse(repair(original)["layoutWarning"])
        self.assertTrue(repair(original,lines[:-1])["layoutWarning"])
        self.assertTrue(repair(original,lines+[("$",203,40)])["layoutWarning"])
        self.assertTrue(repair(original,lines[:-1]+[("8",150,90)])["layoutWarning"])
        self.assertTrue(repair(original[:-1])["layoutWarning"])
        original[-1][2] = "0"
        self.assertTrue(repair(original)["layoutWarning"])
        original[-1][2] = ""
        original[2][3] = "1"
        self.assertTrue(repair(original)["layoutWarning"])

    def test_nonconsecutive_years_and_sparse_values_preserve_layout_warning(self):
        for heading,amount in (("2020","8"),("2022",""),("2022","(87")):
            cells = [["","2023",heading],["A","1","2"],["B","3","4"],["C","5","6"],["D","7",amount]]
            table = {"cells":cells,"layoutWarning":True,
                     "boxes":[[[x,y,x+100,y+20] for x in (0,100,200)] for y in range(0,100,20)]}
            lines = [(s,50+c*100,10+r*20) for r,row in enumerate(cells) for c,s in enumerate(row) if s]
            restore_headings(Image.new("L",(300,100),255),
                             {"tables":[{"cells":cells}],"lines":lines},[table])
            self.assertTrue(table["layoutWarning"])

    def test_complete_rows_partition_from_printed_year_centers(self):
        image = Image.new("L", (400, 80), 255)
        rows = [["", "2024", "2023"], ["Units", "200", "310"], ["Sales", "$ 325", "$ 72"],
                ["Loss", "(35)", "(28)"], ["Rate", "6 %", "7%"]]
        lines = [(s,x,i*16+8) for i,row in enumerate(rows)
                 for x,s in zip((50,250,350),row) if s]
        boxes = [[[0,i*16,290,i*16+16],[290,i*16,400,i*16+16]] for i in range(5)]

        def repair(cells, observations):
            return recover(image, {"tables":[{"cells":cells, "boxes":boxes}], "lines":observations})

        merged = [[" ".join(row[:2]).strip(),row[2]] for row in rows]
        for cells in (merged, [[label,a+" "+b] for label,a,b in rows]):
            candidate, = repair(cells, lines)
            self.assertEqual(candidate["cells"], rows)
            self.assertEqual(candidate["boxes"][1][1], [200,16,300,32])
            self.assertTrue(candidate["layoutWarning"] and candidate["recovered"])
        self.assertIsNone(repair(merged, lines[:-1]))
        self.assertIsNone(repair(merged, lines+[("8",10,81)]))
        self.assertIsNone(repair(merged, lines[:-1]+[("7%",295,72)]))
        self.assertIsNone(repair(merged, [lines[0],("2020",350,8),*lines[2:]]))
        # A literal currency glyph, sign or percentage must not disappear.
        self.assertIsNone(repair(merged, lines[:-1]+[("7",350,72)]))
        with patch("recover_layout.fast_layout.redacted",return_value=True):
            self.assertIsNone(repair(merged, lines))
        for sign in ("−", "(", "$"):
            unsafe = merged[:1]+[["Units "+sign+" 200","310"]]+merged[2:]
            self.assertIsNone(repair(unsafe, lines+[(sign,198,24)]))
        numbers = {"Units":"1", "Sales":"2", "Loss":"3", "Rate":"4"}
        numeric = [[(numbers.get(label,label)+" "+a).strip(),b] for label,a,b in rows]
        self.assertIsNone(repair(numeric, [(numbers.get(s,s),x,y) for s,x,y in lines]))

    def test_two_amounts_under_merged_years_need_matching_row_positions(self):
        cells = [["Item","2025 2024"],["A","500 300"],["B","12.5 40.1"],
                 ["C","99"],["D","150 20"]]
        boxes = [[[0,20*i,130,20*i+20],[130,20*i,270,20*i+20]] for i in range(len(cells))]
        lines = [(t,x,r*20+10) for r,(_,v) in enumerate(cells)
                 for x,t in zip(([245] if r == 3 else [155,245]),v.split())]
        table = {"cells":cells,"boxes":boxes}
        result, = separate_periods(table,lines)
        self.assertEqual(result["cells"][0], ["Item","2025","2024"])
        self.assertEqual(result["cells"][3], ["C","","99"])
        self.assertTrue(result["layoutWarning"])
        self.assertEqual(result["boxes"][3][1:], [[130,60,200,80],[200,60,270,80]])
        # Both the original and proposed crop sets must pass the mask check.
        masked = Image.new("L", (270, 100), 255)
        masked.paste(0, (185,25,215,36))
        self.assertIsNone(recover(masked, {"tables":[table], "lines":lines}))
        self.assertIsNone(separate_periods(table, lines[:-1]))
        self.assertIsNone(separate_periods(table, lines[:-1]+[("20",155,90)]))
        cells[0][1]="2025 2023"
        self.assertIsNone(separate_periods(table, lines))

    def test_only_empty_internal_gutters_between_consecutive_years(self):
        cells = [["", "2024", "", "2023", "2022"]] + [["A","2","","3","4"] for _ in range(3)]
        grids = [[[None]*4 for _ in range(4)]]
        self.assertTrue(redundant_column([{"cells":cells}], grids))
        cells[-1][2] = "0"
        self.assertFalse(redundant_column([{"cells":cells}], grids))
        cells[-1][2] = ""
        cells[0][3] = "Other"
        self.assertFalse(redundant_column([{"cells":cells}], grids))


    def test_narrow_leading_digit_recovers_only_discarded_space(self):
        image = Image.new("L", (100, 40), 255)
        image.paste(24, (47, 13, 49, 26))
        original = image.tobytes()
        self.assertEqual(_restore_left_edge(image, 10, 50, 10, 30, 20), 30)
        self.assertEqual(_restore_left_edge(image, 36, 50, 10, 30, 20), 36)
        self.assertEqual(_restore_left_edge(image, 45, 50, 10, 30, 20), 50)
        self.assertEqual(original, image.tobytes())
        # A previous label at the proposed edge must not enter the cell.
        image.paste(24, (30, 11, 33, 28))
        self.assertEqual(_restore_left_edge(image, 10, 50, 10, 30, 20), 50)

    def test_blank_margin_or_dotted_leader_does_not_move_edge(self):
        image = Image.new("L", (100, 40), 255)
        for x in range(30, 50, 4):
            image.paste(24, (x, 24, x+2, 26))
        self.assertEqual(_restore_left_edge(image, 10, 50, 10, 30, 20), 50)
        self.assertEqual(_restore_left_edge(image, 10, 75, 10, 30, 20), 75)

    def test_merged_column_and_detached_rows(self):
        for textured in (False,True):
            image,cells,lines = schedule(textured)
            damaged = [[" ".join(row[:2]),row[2]] for row in cells[:5]]
            snapshot = image.tobytes()
            result, = recover(image,{"tables":[{"cells":damaged}],"lines":lines})
            self.assertEqual(result["cells"],cells)
            self.assertTrue(result["layoutWarning"] and result["recovered"] and result["estimated"])
            self.assertFalse(result["fallback"])
            self.assertEqual(snapshot,image.tobytes())
            self.assertEqual(result["_image"].size,image.size)
            self.assertEqual(result["_textured"],textured)
            for row in result["boxes"]:
                for left,top,right,bottom in row:
                    self.assertTrue(0 <= left < right <= image.width)
                    self.assertTrue(0 <= top < bottom <= image.height)

    def test_printed_crop_preserves_edges_and_limits_allocation(self):
        paper = Image.new("L",(100,22),255)
        paper.paste(0,(0,1,2,18))
        paper.paste(0,(98,1,100,18))
        crop = printed_crop(paper,[0,0,100,22])
        self.assertEqual(crop.size,(495,96))
        self.assertEqual(crop.getpixel((0,0)),255)
        self.assertEqual(crop.crop((0,0,45,96)).getextrema()[0],0)
        self.assertEqual(crop.crop((450,0,495,96)).getextrema()[0],0)
        wide = printed_crop(Image.new("L",(4000,90),255),[0,0,4000,90])
        self.assertLessEqual(wide.width,2100)

    def test_missing_last_row_and_caption(self):
        image,cells,lines = schedule(caption=True)
        result, = recover(image,{"tables":[{"cells":cells[:-1]}],"lines":lines})
        self.assertEqual(result["cells"],[["Fiscal years","",""]]+cells)
        self.assertEqual(result["boxes"][0][1:],[None,None])
        # An absent transcript must not result in a guessed quantity.
        lines.pop()
        result, = recover(image,{"tables":[{"cells":cells[:-1]}],"lines":lines})
        self.assertEqual(result["cells"][-1][-1],"")

    def test_phantom_currency_columns_but_not_text_data(self):
        image,cells,lines = schedule()
        over = [[a,"$" if i==1 else "",b,"",c] for i,(a,b,c) in enumerate(cells)]
        over[0][1] = "2024"
        request = {"tables":[{"cells":over}],"lines":lines}
        self.assertEqual(recover(image,request)[0]["cells"],cells)
        for row in over:
            row[1] = "West"
        self.assertIsNone(recover(image,request))

    def test_line_estimate_and_measured_anchors_outweigh_a_narrower_split(self):
        image,cells,lines = schedule()
        request = {"tables":[{"cells":cells,"estimated":True}],"lines":lines}
        for ordinary in ([[None,None]]*7, [[None]*3]*5):
            with patch("fast_layout.detect", return_value=[ordinary]):
                result, = recover(image,request)
                self.assertEqual(result["cells"],cells)
                self.assertTrue(result["layoutWarning"])
        # Never replace a complete native table or collapse multiple grids.
        with patch("fast_layout.detect", return_value=[cells,cells]):
            self.assertIsNone(recover(image,request))
        request["tables"][0]["estimated"] = False
        with patch("fast_layout.detect", return_value=[[[None]*2]*7]):
            self.assertIsNone(recover(image,request))

    def test_defer_to_an_ordinary_layout_with_full_width_or_multiple_blocks(self):
        image,cells,lines = schedule()
        request = {"tables":[{"cells":cells[:-1],"estimated":True}],"lines":lines}
        self.assertIsNone(recover(image,request))
        combined = Image.new("L",(image.width,2*image.height),248)
        combined.paste(image,(0,0))
        combined.paste(image,(0,image.height))
        self.assertIsNone(recover(combined,{"tables":[{"cells":cells[:-1]}],"lines":lines}))

    def test_guardrails(self):
        image,cells,lines = schedule()
        table = {"cells":cells}
        self.assertIsNone(recover(image,{"tables":[table],"lines":lines}))
        self.assertIsNone(recover(image,{"tables":[table,table],"lines":lines}))
        self.assertIsNone(recover(image,{"tables":[],"factor":3,"lines":lines}))
        self.assertIsNone(recover(image,{"tables":[],"lines":lines*120}))
        self.assertIsNone(recover(Image.new("L",(2800,2100),255),{"tables":[]}))
        self.assertIsNone(recover(Image.new("L",(750,280),245),{"tables":[]}))

    def test_intact_fixture_tables_are_preserved(self):
        for path in (ROOT / "Tests").glob("*Fixtures/*.png"):
            with self.subTest(image=path.name), Image.open(path) as original:
                rows = json.loads(path.with_suffix(".json").read_bytes())["cells"]
                self.assertIsNone(recover(original.convert("L"),{"tables":[{"cells":rows}]}))


if __name__ == "__main__":
    unittest.main()
