"""Small independent layouts for reconstruction before reading cell crops."""
import base64
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from test_row_alignment import BODY, YEARS, statement
from test_amount_rows import omitted
import amount_rows
import layout_choice
import second_reader


def separate_currency():
    image, request = statement(YEARS, *BODY)
    # The first reader has put each detached currency in its own column.
    table = request["tables"][0]
    table.pop("boxes")
    table["estimated"] = True
    for i, (label, a, b) in enumerate(table["cells"]):
        symbol = "$" if i in (1, 3) else ""
        table["cells"][i] = [label, symbol, a, symbol, b]
        if symbol:
            for x in (165, 235):
                y = 12+14*i
                request["lines"].append([symbol, x, y])
                request["lineRects"].append([x-4, y-5, x+4, y+5])
    return image, request


def missing_periods():
    image, request = statement(("Statement of sales", 0, "", ""), YEARS,
                               ("INCOME:", 0, "", ""), *BODY)
    table = request["tables"][0]
    table["layoutWarning"] = True
    for name in ("cells", "boxes"):
        del table[name][:2]
    return image, request


class NumericBlock(unittest.TestCase):
    def rebuild(self, image, request):
        before = deepcopy(request)
        new = amount_rows.rebuild(image, request, request["tables"])
        self.assertEqual(request, before)
        if new:
            self.assertTrue(new["recovered"] and new["estimated"] and new["layoutWarning"])
            self.assertEqual(len(new["boxes"]), len(new["cells"]))
        return new

    def test_detached_currency_keeps_sign_and_own_box(self):
        image, data = separate_currency()
        result = self.rebuild(image, data)
        self.assertEqual(result["cells"][1], ["Freight", "$ (73)", "$ 40"])
        self.assertEqual(result["boxes"][1][1], [161, 21, 210, 31])
        self.assertEqual(result["cells"][2], ["Supplies", "49", "62"])

    def test_restore_years_above_section(self):
        image, data = missing_periods()
        self.assertEqual(self.rebuild(image, data)["cells"][:3], [
            ["Statement of sales", "", ""], ["", "2024", "2023"], ["INCOME:", "", ""]])

    def test_keep_blank_cell_crop_for_independent_reader(self):
        image, data = statement(("Statement of sales", 0, "", ""), YEARS,
                                ("INCOME:", 0, "", ""), BODY[0], ("Tax", 0, "4", ""), *BODY[1:])
        table = data["tables"][0]
        table["layoutWarning"] = True
        for field in ("cells", "boxes"):
            del table[field][:2]
        box = [230, 62, 285, 72]
        table["boxes"][2][2] = box
        image.paste(0, (254, 67, 270, 69))
        revised = self.rebuild(image, data)
        self.assertEqual(revised["cells"][4][2], "")
        self.assertEqual(revised["boxes"][4][2], box)
        self.assertEqual(revised["boxes"][4][1], table["boxes"][2][1])
        band = table["boxes"][1]
        band[1], band[2] = band[2], band[1]
        self.assertIsNone(self.rebuild(image, data))
        band[1], band[2] = band[2], band[1]
        table["boxes"][2][2] = [150, 62, 285, 72]
        self.assertIsNone(self.rebuild(image, data))

    def test_restore_missing_labels_but_never_replace_one(self):
        image, data = omitted()
        table = data["tables"][0]
        table["layoutWarning"] = True
        table["cells"][1][0] = table["cells"][3][0] = ""
        self.assertEqual(self.rebuild(image, data)["cells"][-1][0], "Cash")
        table["cells"][2][0] = "Unrelated"
        self.assertIsNone(self.rebuild(image, data))

    def test_add_caption_requires_intact_body_and_periods(self):
        for row, col, text in [(0, 1, ""), (1, 1, "73"), (2, 1, "49 62"), (3, 2, "17")]:
            image, data = omitted()
            data["tables"][0]["cells"][row][col] = text
            self.assertFalse(amount_rows.supports_heading(image, data, data["tables"]))

    def test_keep_text_qualifiers_over_the_same_series(self):
        for left, right in [("millions", "thousands"), ("June", "May"), ("Gross", "Net")]:
            image, data = statement(("", 0, left, right), YEARS, *BODY)
            table = data["tables"][0]
            table["layoutWarning"] = True
            for row, band in zip(table["cells"], table["boxes"]):
                row.insert(0, "")
                band.insert(0, None)
            self.assertIsNotNone(self.rebuild(image, data))
            table["cells"][0][-2:] = [right, left]
            self.assertIsNone(self.rebuild(image, data))

    def test_caption_cannot_hide_a_contradictory_period(self):
        for years in (["2023","2024"], ["2024","2024"], ["abc", "???"]):
            image, data = omitted()
            table = data["tables"][0]
            table["cells"][0][1:] = years
            table["layoutWarning"] = True
            self.assertFalse(amount_rows.supports_heading(image, data, [table]))
            self.assertIsNone(layout_choice.choose(
                image, data, [table], {"checks": table["cells"]}, float("inf")))

    def test_reject_ambiguous_and_shifted_dates(self):
        for a, b in [("2024", "2024"), ("2024*", "2024†"), ("", "2023"), ("2024", "Fees")]:
            image, data = missing_periods()
            data["lines"][1][0], data["lines"][2][0] = a, b
            self.assertIsNone(self.rebuild(image, data))
        image, data = separate_currency()
        row = data["tables"][0]["cells"][0]
        row[2], row[4] = row[4], row[2]
        self.assertIsNone(self.rebuild(image, data))

    def test_require_meaningful_qualifiers_for_repeated_period(self):
        for qualifier, allow in [("*", False), ("", False), ("Pro forma", True)]:
            image, data = statement(("Statement of sales", 0, "", ""),
                                    ("", 0, qualifier, ""), ("", 0, "2024*", "2024"),
                                    ("INCOME:", 0, "", ""), *BODY)
            table = data["tables"][0]
            table["layoutWarning"] = True
            for name in ("cells", "boxes"):
                del table[name][:3]
            self.assertEqual(bool(self.rebuild(image, data)), allow)

    def test_reject_sparse_notes_sign_changes_and_lost_amounts(self):
        for row, col, text in [(0, 1, "Notes"), (2, 1, "3"), (1, 1, "-"),
                               (1, 2, "73"), (2, 4, ""), (1, 3, "£")]:
            image, data = separate_currency()
            data["tables"][0]["cells"][row][col] = text
            self.assertIsNone(self.rebuild(image, data))
        image, data = separate_currency()
        data["tables"][0]["cells"].pop(2)
        self.assertIsNone(self.rebuild(image, data))

    def test_empty_stubs_are_distinct_from_real_labels(self):
        image, data = statement(YEARS, *BODY)
        table = data["tables"][0]
        table["layoutWarning"] = True
        for row, band in zip(table["cells"], table["boxes"]):
            row.insert(0, "")
            band.insert(0, None)
        self.assertEqual(self.rebuild(image, data)["cells"][2], ["Supplies", "49", "62"])
        table["cells"][2][0] = "Other"
        self.assertIsNone(self.rebuild(image, data))

    def test_middle_support_sections_and_sparse_rows(self):
        header = [["Sales", "2024", "2023"]]
        full = ["Parts", "5", "(3)"]
        blank = ["Tax", "4", ""]
        body = [full, blank, ["EXPENSES:", "", ""], full, full]
        self.assertEqual(amount_rows._anchors(header+body, body), [1, 2])
        old = header+body
        old[3] = ["word wrap", "", ""]
        self.assertIsNone(amount_rows._anchors(old, old[1:]))
        old[3] = ["EXPENSES:", "", "2"]
        self.assertIsNone(amount_rows._anchors(old, body))
        for sparse in ([full]*3+[blank]*5+[full], [blank, full, full, full], [full]*3+[blank]):
            self.assertIsNone(amount_rows._anchors(header+sparse, sparse))

    def test_mask_bounds_and_single_table_gate(self):
        image, data = separate_currency()
        table = data["tables"][0]
        for key in ("fallback", "_image", "_headerParts", "redacted"):
            altered = deepcopy(data)
            altered["tables"][0][key] = True
            self.assertIsNone(self.rebuild(image, altered))
        self.assertIsNone(self.rebuild(image, dict(data, factor=3)))
        self.assertIsNone(self.rebuild(image, dict(data, tables=[table, table])))
        self.assertIsNone(self.rebuild(image, dict(data, lineRects=data["lineRects"][:-1])))
        image.paste(0, (146, 21, 159, 31))
        self.assertIsNone(self.rebuild(image, data))
        image.paste(255, (146, 21, 159, 31))
        table["estimated"] = False
        self.assertIsNone(self.rebuild(image, data))

    def test_worker_verifies_new_crops_and_keeps_old_grid_on_failure(self):
        for fail in (True, False):
            image, data = separate_currency()
            buf = BytesIO()
            image.save(buf, "PNG")
            data["scanPNG"] = base64.b64encode(buf.getvalue()).decode()
            original = data["tables"][0]
            updated = self.rebuild(image, data)
            with patch.object(amount_rows, "rebuild", return_value=updated,
                              side_effect=ValueError if fail else None), \
                    patch.object(second_reader, "scan_one", return_value=None) as verify, \
                    patch.object(second_reader.verify, "corroborate"), \
                    patch.object(second_reader.verify, "review_grid_amounts"), \
                    patch.object(layout_choice, "choose", return_value=None) as post:
                result = second_reader.check(data)
                self.assertIs(verify.call_args.args[1], original if fail else updated)
                if not fail:
                    post.assert_not_called()
                    self.assertTrue(result["grids"][0]["layoutWarning"])


if __name__ == "__main__":
    unittest.main()
