"""Synthetic edge cases for annual statements. Uses no models or saved answers."""
import base64
import copy
from io import BytesIO
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import row_alignment
import second_reader


def statement(*rows):
    """Build positioned words independently of the grid's label breaks."""
    words, rects, cells, boxes = [], [], [], []
    y = 12

    def add(text, left, right, center):
        words.append([text, (left+right)//2, center])
        rects.append([left, center-5, right, center+5])

    for label, amount_line, first, second in rows:
        top = y-6
        for line in label.split("\n"):
            x = 10 + 8*(len(line)-len(line.lstrip()))
            if line.strip():
                add(line.strip(), x, x+100, y)
            y += 14
        cells.append([" ".join(label.split()), first, second])
        band = [[0, top, 150, y-8]]
        amount_y = top+6+14*amount_line
        for text, edge in zip((first, second), (210, 280)):
            if text:
                add(text, edge-32, edge, amount_y)
            band.append([edge-55, amount_y-6, edge+5, amount_y+6] if text else None)
        boxes.append(band)
    image = Image.new("L", (300, y), 255)
    draft = dict(cells=cells, boxes=boxes)
    return image, dict(lines=words, lineRects=rects, tables=[draft])


YEARS = ("", 0, "2024", "2023")
BODY = [(" Freight", 0, "(73)", "40"), (" Supplies", 0, "49", "62"),
        ("Cash", 0, "17", "85")]
WRAP = [("Fees for goods and", 0, "", ""), (" services rendered", 0, "(24)", "31")]


class AlignmentTests(unittest.TestCase):
    def proposal(self, image, request):
        before = copy.deepcopy(request)
        new = row_alignment.align(image, request, request["tables"])
        self.assertEqual(request, before)
        if new:
            self.assertTrue(new["recovered"] and new["estimated"] and new["layoutWarning"])

            def amounts(table):
                return [(r[1:], b[1:]) for r, b in zip(table["cells"], table["boxes"]) if any(r[1:])]

            self.assertEqual(amounts(new), amounts(before["tables"][0]))
        return new

    def test_heading_and_wrap_in_one_grid(self):
        image, data = statement(YEARS, ("Revenue\nExpenses", 0, "148", "147"),
                                *BODY[:2], *WRAP, BODY[2])
        table = self.proposal(image, data)
        self.assertEqual(table["cells"][1:3], [["Revenue", "148", "147"], ["Expenses", "", ""]])
        self.assertEqual(table["cells"][5], ["Fees for goods and services rendered", "(24)", "31"])
        self.assertEqual(table["boxes"][2][1:], [None, None])

    def test_heading_requires_two_indented_children(self):
        self.assertIsNone(self.proposal(*statement(
            YEARS, ("Revenue\nExpenses", 0, "148", "147"), BODY[0], BODY[2], BODY[1])))

    def test_balanced_parenthesis_and_sparse_rows(self):
        args = statement(YEARS, ("Cost of sales (prior", 0, "", ""),
                         ("year adjusted)", 0, "12", "9"), ("Sparse", 0, "", "6"), *BODY)
        table = self.proposal(*args)
        self.assertEqual(table["cells"][1][0], "Cost of sales (prior year adjusted)")
        self.assertEqual(table["cells"][2], ["Sparse", "", "6"])

    def test_separate_heading_under_periods(self):
        self.assertIsNone(self.proposal(*statement(("Expenses", 0, "2024", "2023"), *BODY)))
        image, data = statement(("\nExpenses", 0, "2024", "2023"), *BODY)
        self.assertEqual(self.proposal(image, data)["cells"][:2],
                         [["", "2024", "2023"], ["Expenses", "", ""]])

    def test_competing_wraps_preserve_the_draft(self):
        self.assertIsNone(self.proposal(*statement(
            YEARS, ("Provision for sales and", 0, "", ""),
            (" returns of goods (net", 0, "", ""), (" of tax)", 0, "20", "12"),
            BODY[2], *BODY[:2])))

    def test_non_cash_section_with_two_children(self):
        self.assertIsNone(self.proposal(*statement(YEARS, ("Non-cash charge for", 0, "", ""), *BODY)))

    def test_unresolved_break_vetoes_even_a_clear_later_repair(self):
        image, data = statement(YEARS, ("Costs incurred", 0, "", ""),
                                (" in production", 0, "43", ""), *WRAP, BODY[2], *BODY[:2])
        self.assertIsNone(self.proposal(image, data))

    def test_combined_repairs_in_print_order(self):
        image, data = statement(YEARS, ("Depreciation, depletion", 0, "", ""),
                                (" and amortization", 0, "43", "23"), BODY[2], *WRAP,
                                BODY[2], *BODY[:2])
        table = self.proposal(image, data)
        self.assertEqual(len(table["cells"]), len(data["tables"][0]["cells"])-2)
        self.assertEqual(table["cells"][1][0], "Depreciation, depletion and amortization")
        self.assertEqual(table["cells"][3][0], "Fees for goods and services rendered")

    def test_only_matching_dates_and_units_split(self):
        title = "Year ended 2024\nComparative figures 2023\n(In thousands)"
        args = statement((title, 2, "2024", "2023"), *BODY)
        self.assertEqual(self.proposal(*args)["cells"][2], ["(In thousands)", "2024", "2023"])
        for caption in (title.replace("2023", "2005"), title.split("\n", 1)[1]):
            self.assertIsNone(self.proposal(*statement((caption, caption.count("\n"), "2024", "2023"),
                                                       *BODY)))

    def test_conflicting_units(self):
        self.assertIsNone(self.proposal(*statement(YEARS, ("", 0, "(000's)", "($000)"),
                                                   *WRAP, BODY[2], *BODY[:2])))

    def test_ink_and_masks_block_repairs(self):
        image, data = statement(YEARS, *WRAP, BODY[2], *BODY[:2])
        self.assertIsNotNone(self.proposal(image, data))
        for box in ((178, 26, 185, 27), (100, 2, 112, 11)):
            masked = image.copy()
            masked.paste(0, box)
            self.assertIsNone(self.proposal(masked, data))
        data["tables"][0]["redacted"] = ["1:1"]
        self.assertIsNone(self.proposal(image, data))

    def test_uncovered_input_and_multiple_grids(self):
        image, data = statement(YEARS, *WRAP, BODY[2], *BODY[:2])
        data["tables"] *= 2
        self.assertIsNone(self.proposal(image, data))
        data["tables"].pop()
        data["lines"].append(["$", 240, 26])
        data["lineRects"].append([235, 21, 245, 31])
        self.assertIsNone(self.proposal(image, data))

    def test_expired_budget_never_calls_alignment(self):
        image, data = statement(YEARS, *BODY)
        png = BytesIO()
        image.save(png, "PNG")
        data["scanPNG"] = base64.b64encode(png.getvalue()).decode()
        with patch.dict(os.environ, {"LOCALTABLE_SCAN_DEADLINE": "0"}), \
                patch.object(row_alignment, "align") as align:
            self.assertEqual(second_reader.check(data), [None])
            align.assert_not_called()


class HeadingTests(unittest.TestCase):
    def setUp(self):
        self.image, self.data = statement(
            ("Summary of costs\nFor the year", 0, "", ""), YEARS, *BODY)
        self.table = self.data["tables"][0]

    def proposal(self, *values, deadline=float("inf")):
        before = copy.deepcopy(self.data)
        with patch.object(row_alignment.ocr_crops, "line_reader"), \
                patch.object(row_alignment.ocr_crops, "recognize",
                             side_effect=[(v, 90) for v in values]):
            result = row_alignment.reflow_heading(
                self.image, self.data, self.data["tables"], deadline)
        self.assertEqual(self.data, before)
        return result

    def test_splits_heading_preserving_numeric_rows_and_crops(self):
        updated = self.proposal("(73)", "17")
        self.assertTrue(updated["recovered"] and updated["layoutWarning"])
        self.assertEqual([row[0] for row in updated["cells"][:2]], ["Summary of costs", "For the year"])
        for key in ("cells", "boxes"):
            self.assertEqual(updated[key][3:], self.table[key][2:])

    def test_different_columns_cannot_jointly_confirm_a_shift(self):
        self.assertIsNone(self.proposal("(73)", "170", "4.0"))
        self.assertIsNone(self.proposal("73", "40", "8.5"))

    def test_rejects_bad_label_and_misaligned_endpoint(self):
        self.table["cells"][-1][0] = "Different label"
        self.assertIsNone(self.proposal())
        self.table["cells"][-1][0] = "Cash"
        self.table["boxes"][-1][-1] = None
        self.assertIsNone(self.proposal())

    def test_does_not_drop_native_tokens_absent_from_positioned_text(self):
        for token in ("(in millions)", "(14)", "2025"):
            self.table["cells"][0][1] = token
            self.assertIsNone(self.proposal())

    def test_masks_abstention_and_deadline(self):
        self.assertIsNone(self.proposal(deadline=0))
        self.table["redacted"] = ["2:1"]
        self.assertIsNone(self.proposal())
        self.table.pop("redacted")
        self.data["tables"] *= 2
        self.assertIsNone(self.proposal())

    def test_ambiguous_baselines_keep_original(self):
        project = row_alignment._tiers
        with patch.object(row_alignment, "_tiers",
                          side_effect=lambda *a: project(*a) if a[-1] < .8 else None):
            self.assertIsNone(self.proposal())

    def test_review_crop_bounded_and_withheld_on_masks(self):
        for redacted, budget, include in (([], 4096, True), (["3:1"], 4096, False), ([], 1, False)):
            result = dict(redacted=redacted)
            remaining = [budget]
            second_reader._review_row(self.image, self.table, result, remaining)
            self.assertEqual(result["reviewRow"], 2)
            self.assertEqual(result["reviewLastRow"], 4)
            for name in ("reviewRowCrop", "reviewLastRowCrop"):
                self.assertEqual(name in result, include)
            self.assertEqual(budget - remaining[0],
                             sum(len(v) for k,v in result.items() if k.endswith("Crop")))

    def test_solid_bar_in_gutter_prevents_full_row_preview(self):
        self.image.paste(0, (146, 50, 158, 57))
        result = {}
        second_reader._review_row(self.image, self.table, result, [4096])
        self.assertEqual(result["reviewRow"], 2)
        self.assertNotIn("reviewRowCrop", result)

    def test_single_amount_row_has_no_duplicate_thumbnail(self):
        image, data = statement(YEARS, BODY[0])
        result = {}
        second_reader._review_row(image, data["tables"][0], result, [4096])
        self.assertEqual(result["reviewRow"], 1)
        self.assertNotIn("reviewLastRow", result)


if __name__ == "__main__":
    unittest.main()
