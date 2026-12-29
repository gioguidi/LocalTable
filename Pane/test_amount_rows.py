"""Small synthetic layouts. Public evaluation images stay outside the unit tests."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from test_row_alignment import BODY, YEARS, WRAP, statement
import amount_rows as reader


def omitted():
    image, request = statement(("Comparative statement", 0, "", ""), YEARS, *BODY)
    table = request["tables"][0]
    table["cells"].pop(0)
    table["boxes"].pop(0)
    return image, request


class AmountRows(unittest.TestCase):
    def proposal(self, image, request, deadline=float("inf")):
        before = deepcopy(request)
        new = reader.propose(image, request, request["tables"], deadline)
        self.assertEqual(request, before)
        if new:
            self.assertTrue(new["recovered"] and new["estimated"] and new["layoutWarning"])
        return new

    def test_caption_and_sign_preserved(self):
        image, data = omitted()
        new = self.proposal(image, data)
        self.assertEqual(new["cells"], [["Comparative statement", "", ""], *data["tables"][0]["cells"]])
        self.assertEqual(new["boxes"][2][1], data["lineRects"][4])

    def test_no_change_or_unsupported_edge(self):
        self.assertIsNone(self.proposal(*statement(YEARS, *BODY)))
        image, data = omitted()
        data["lines"].pop()
        data["lineRects"].pop()
        self.assertIsNone(self.proposal(image, data))

    def test_wrap_and_sparse_row(self):
        image, data = statement(YEARS, BODY[0], *WRAP, ("Other", 0, "", "16"), *BODY[1:])
        new = self.proposal(image, data)
        self.assertEqual(new["cells"][2:4], [["Fees for goods and services rendered", "(24)", "31"],
                                            ["Other", "", "16"]])
        self.assertIsNone(new["boxes"][3][1])

    def test_two_amounts_in_one_slot(self):
        image, data = omitted()
        data["lines"].append(["10", 167, 40])
        data["lineRects"].append([158, 35, 176, 45])
        self.assertIsNone(self.proposal(image, data))

    def test_detached_currency_is_not_a_new_figure(self):
        image, data = omitted()
        data["lines"].append(["$", 167, 54])
        data["lineRects"].append([161, 49, 174, 59])
        data["tables"][0]["cells"][2][1] = "$49"
        self.assertEqual(self.proposal(image, data)["cells"][3][1], "$ 49")

    def test_blank_lines_masks_and_bad_geometry(self):
        image, data = omitted()
        for update in ({"redacted": ["2:1"]}, {"fallback": True}, {"_headerParts": ["x"]}):
            modified = deepcopy(data)
            modified["tables"][0].update(update)
            self.assertIsNone(self.proposal(image, modified))
        image.paste(0, (178, 35, 210, 45))
        self.assertIsNone(self.proposal(image, data))
        image, data = omitted()
        data["lineRects"][0][0] = -1
        self.assertIsNone(self.proposal(image, data))

    def test_preserve_text_period_sign_and_column_order(self):
        for index in (0, 1, 2):
            image, data = omitted()
            cells = data["tables"][0]["cells"]
            cells[index][1:] = reversed(cells[index][1:])
            self.assertIsNone(self.proposal(image, data))
        image, data = omitted()
        cells = data["tables"][0]["cells"]
        cells[1][1] = "73"
        self.assertIsNone(self.proposal(image, data))
        cells[1][1] = "(73)"
        cells[0][0] = "Millions"
        self.assertIsNone(self.proposal(image, data))

    def test_selective_read_requires_exact_signed_agreement(self):
        image, data = omitted()
        cells = data["tables"][0]["cells"]
        cells[1][1], cells[2][1] = "(73) 49", ""
        with patch.object(reader.ocr_crops, "line_reader"), patch.object(reader.ocr_crops, "recognize") as ocr:
            ocr.return_value = ("73", 99)
            self.assertIsNone(self.proposal(image, data))
            ocr.side_effect = [("(73)", 90), ("49", 87)]
            self.assertEqual(self.proposal(image, data)["cells"][2][1], "(73)")
            self.assertEqual(ocr.call_count, 3)

    def test_abstain_on_multiple_tables_or_expired_budget(self):
        image, data = omitted()
        with patch.object(reader, "drafts") as drafts:
            self.assertIsNone(self.proposal(image, data, 0))
            drafts.assert_not_called()
        data["tables"] *= 2
        self.assertIsNone(self.proposal(image, data))


if __name__ == "__main__":
    unittest.main()
