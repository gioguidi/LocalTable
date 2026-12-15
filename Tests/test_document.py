"""Exercise PDF import with synthetic, in-memory PDFs. Never reads the clipboard."""
import base64
import json
from pathlib import Path
import subprocess
import unittest

WORKER = Path(__file__).resolve().parents[1] / ".build/debug/LocalTableOCR"


def pdf(*streams):
    """A self-contained Helvetica PDF with no third-party renderer or files."""
    pages = " ".join("%d 0 R" % (4 + 2*i) for i in range(len(streams)))
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               "<< /Type /Pages /Count %d /Kids [%s] >>" % (len(streams), pages),
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for stream in streams:
        objects.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 300] "
                       "/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % (len(objects) + 2))
        objects.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    out = "%PDF-1.4\n"
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += "%d 0 obj\n%s\nendobj\n" % (index, obj)
    xref = len(out)
    out += "xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += "".join("%010d 00000 n \n" % offset for offset in offsets)
    out += "trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n" % (len(objects)+1, xref)
    return out.encode() + b"%%EOF\n"


def grid(rows, columns=(20, 175, 320), top=270):
    return "\n".join("BT /F1 12 Tf %d %d Td (%s) Tj ET" % (x, top - 24 * r, cell)
                     for r, row in enumerate(rows) for x, cell in zip(columns, row) if cell)


def table(top=270):
    return grid([["Income tax", "2025", "2024"], ["Federal", "(12.5)", "0023"],
                 ["Total expenses", "", "43"]], top=top)


def document(payload, command="document", page=None):
    if page is not None:
        payload = page.encode("ascii") + b"\n" + payload
    result = subprocess.run([str(WORKER), command], input=payload, check=True,
                            capture_output=True, timeout=15)
    return json.loads(result.stdout)


class DocumentTests(unittest.TestCase):
    def assert_raster_only(self, stream):
        result = document(pdf(stream))
        self.assertNotIn("tables", result)
        png = base64.b64decode(result["scanPNG"])
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        return png

    def test_sparse_columns_multiple_tables_and_pages(self):
        reply = document(pdf(table() + "\n" + table(110), table()))
        self.assertEqual(reply["pageCount"], 2)
        self.assertEqual(reply["skippedPages"], [])
        self.assertTrue(reply["preview"].startswith("data:image/png;base64,"))
        self.assertEqual([t["page"] for t in reply["tables"]], [1, 1, 2])
        for t in reply["tables"]:
            self.assertEqual(t["source"], "pdf")
            self.assertTrue(t["estimated"])
            self.assertEqual(t["cells"], [["Income tax", "2025", "2024"], ["Federal", "(12.5)", "0023"],
                                          ["Total expenses", "", "43"]])

    def test_hidden_content_and_nontext_use_pixels_only(self):
        for stream in [table() + "\n0 g 318 244 45 15 re f", table() + "\n1 g 318 244 45 15 re f",
                       "BT 3 Tr ET\n" + table(), "1 g\n" + table(), "0 g 40 30 160 40 re f"]:
            self.assert_raster_only(stream)

    def test_underline_does_not_validate_white_or_clipped_amount(self):
        cell = "BT /F1 12 Tf 320 246 Td (0023) Tj ET"
        rule = "0 G 1 w 317 246 m 351 246 l S"
        for mode in ("1 g", "1 1 1 rg", "0 0 0 0 k", "0 0 2 2 re W n", "0 0 2 2 re W* n"):
            with self.subTest(mode=mode):
                stream = table().replace(cell, f"q {mode} {cell} Q")
                self.assert_raster_only(stream)
                underlined = stream + "\n" + rule
                # The submitted pixels are identical to omitting the hidden amount.
                self.assertEqual(self.assert_raster_only(underlined),
                                 self.assert_raster_only(underlined.replace("0023", "")))

    def test_supported_dark_text_and_sparse_edge_rows(self):
        rows = [["", "", "77"], ["Name", "A", "B"], ["Fri", "5", "7"], ["", "", "20"]]
        reply = document(pdf(*[color + "\n" + grid(rows) for color in ("0 g", "0 0 0 rg", "0 0 0 1 k")]))
        self.assertEqual(reply["skippedPages"], [])
        self.assertEqual([t["cells"] for t in reply["tables"]], [rows] * 3)

    def test_adjacent_numbers_never_become_one_value(self):
        rows = [["Name", "A", "B"], ["Fri", "5", "7"], ["Total", "10000", "99"]]
        for spacing in (35, 36, 38, 40):
            with self.subTest(spacing=spacing):
                self.assert_raster_only(grid(rows, (20, 125, 125 + spacing)))
        # If all rows collapse identically there is no wider anchor row to help.
        self.assert_raster_only(grid([["Fri bus", "10000", "55"], ["Mon bus", "20000", "77"],
                                      ["Total bus", "30000", "99"]], (20, 125, 160)))
        # A single positioning operator can paint two close numbers.
        joined = grid(rows[:2] + [["Total", "10000", ""]], (20, 125, 160))
        self.assert_raster_only(joined.replace("(10000) Tj", "[(10000) -137 (99)] TJ"))
        all_joined = grid([["Fri bus", "10000"], ["Mon bus", "10000"]], (20, 125))
        self.assert_raster_only(all_joined.replace("(10000) Tj", "[(10000) -137 (99)] TJ"))
        simple = grid(rows, (20, 125, 177)).replace("(10000) Tj", "[(10000)] TJ")
        self.assertEqual(document(pdf(simple))["tables"][0]["cells"], rows)
        self.assertEqual(document(pdf(grid(rows, (20, 125, 177))))["tables"][0]["cells"], rows)

    def test_unplaced_sparse_amount_cannot_silently_disappear(self):
        uncertain = table() + "\nBT /F1 12 Tf 240 198 Td (20) Tj ET"
        self.assert_raster_only(uncertain)
        self.assert_raster_only(uncertain + "\n" + table(110))

    def test_detached_total_is_restored_or_the_whole_page_is_declined(self):
        rows = [["Item", "2025", "2024"], ["East", "11", "13"], ["West", "14", "17"]]
        total = ["Total", "25", "30"]
        head = grid(rows) + "\n"
        aligned = head + grid([total], top=156)
        shifted = head + grid([total], (20, 228, 320), top=156)
        sparse = head + grid([["Total", "", "30"]], top=156)
        too_far = head + grid([total], top=52)
        scaled = head + grid([["Total", "25M", "30M"]], top=156)
        currency = head + grid([["Total", "USD 25", "USD 30"]], top=156)
        isolated = head + grid([["", "", "30"]], top=156)
        result = document(pdf(aligned, shifted, sparse, too_far, scaled, currency, isolated))
        self.assertEqual(result["skippedPages"], [2, 3, 4, 5, 6, 7])
        self.assertEqual([t["cells"] for t in result["tables"]], [rows + [total]])
        self.assert_raster_only(shifted)

    def test_previews_follow_table_pages_not_table_indices(self):
        blank = "0 g 20 20 140 40 re f"
        first = table() + "\n" + table(110)
        second = grid([["Quarter", "Sales"], ["Q1", "123"]])
        reply = document(pdf(blank, first, blank, second))
        self.assertEqual([t["page"] for t in reply["tables"]], [2, 2, 4])
        self.assertEqual(reply["skippedPages"], [1, 3])
        self.assertEqual(reply["preview"], document(pdf(first))["preview"])
        self.assertEqual(reply["pagePreviews"], {"4": document(pdf(second))["preview"]})
        self.assertNotEqual(reply["preview"], reply["pagePreviews"]["4"])

    def test_skipped_pages_are_explicit(self):
        blank = "0 g 20 20 140 40 re f"
        mixed = document(pdf(blank, table(), blank))
        self.assertEqual(mixed["skippedPages"], [1, 3])
        self.assertEqual(mixed["tables"][0]["page"], 2)
        scans = document(pdf(blank, blank))
        self.assertIn("scanPNG", scans)
        self.assertEqual(scans["skippedPages"], [2])

    def test_selected_pages_are_independent_even_in_long_filings(self):
        first = grid([["First page", "Year"], ["Cost", "777"]])
        long = pdf(*([first] * 22 + [table()]))
        self.assertEqual(document(long, "pdf"), {"pageCount": 23, "maxPages": 20})
        result = document(long, "page", "23")
        self.assertEqual((result["page"], result["pageCount"], result["skippedPages"]), (23, 23, []))
        self.assertEqual([t["page"] for t in result["tables"]], [23])
        single = document(pdf(table()))
        self.assertEqual(result["tables"][0]["cells"], single["tables"][0]["cells"])
        self.assertEqual(result["preview"], single["preview"])
        self.assertNotIn("pagePreviews", result)

    def test_mixed_document_sends_only_selected_visible_pixels_to_ocr(self):
        # The covered amount and all neighboring pages must have no effect on
        # the selected page's raster. It has no selectable text in the reply.
        hidden = table() + "\n1 g 318 240 55 20 re f"
        mixed = pdf(table(), hidden, "", table(180))
        scan = document(mixed, "page", "2")
        self.assertEqual((scan["page"], scan["pageCount"], scan["skippedPages"]), (2, 4, []))
        self.assertNotIn("tables", scan)
        self.assertEqual(scan["scanPNG"], document(pdf(hidden.replace("0023", "")))["scanPNG"])
        blank = document(mixed, "page", "3")
        self.assertEqual((blank["page"], blank["tables"], blank["skippedPages"]), (3, [], [3]))
        self.assertTrue(blank["skipReason"])
        self.assertNotIn("scanPNG", blank)
        self.assertEqual(document(mixed, "page", "4")["tables"][0]["page"], 4)

    def test_selected_image_only_pdf_is_rasterized(self):
        image = "q 200 0 0 120 30 40 cm BI /W 2 /H 2 /BPC 8 /CS /G /F /AHx ID 00FFFF00> EI Q"
        page = document(pdf(table(), image), "page", "2")
        self.assertEqual(page["page"], 2)
        self.assertNotIn("tables", page)
        self.assertTrue(base64.b64decode(page["scanPNG"]).startswith(b"\x89PNG"))

    def test_metadata_and_page_selection_reject_malformed_files_and_indices(self):
        for payload in (b"", b"not a PDF", b"%PDF-1.4\ntruncated"):
            self.assertIn("error", document(payload, "pdf"))
            self.assertIn("error", document(payload, "page", "1"))
        for index in ["", "0", "-1", "01", "2", "3.0", "100000000000000000000"]:
            with self.subTest(index=index):
                self.assertIn("error", document(pdf(table()), "page", index))

    def test_page_requires_framed_stdin_and_no_page_argument(self):
        content = pdf(table())
        for raw in (content, b"1" + content, b"1\n2\n" + content, b"1\r\n" + content):
            self.assertIn("error", document(raw, "page"))
        legacy = subprocess.run([str(WORKER), "page", "1"], input=content, check=True,
                                capture_output=True, timeout=15)
        self.assertIn("error", json.loads(legacy.stdout))

    def test_reject_invalid_and_excess_pages(self):
        self.assertIn("error", document(b"not a PDF"))
        self.assertIn("error", document(pdf(*([table()] * 21))))


if __name__ == "__main__":
    unittest.main()
