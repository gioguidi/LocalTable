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


def table(top=270):
    rows = [["Income tax", "2025", "2024"], ["Federal", "(12.5)", "0023"], ["Total expenses", "", "43"]]
    return "\n".join("BT /F1 12 Tf %d %d Td (%s) Tj ET" % (x, top - 24 * r, cell)
                     for r, row in enumerate(rows) for x, cell in zip((20, 175, 320), row) if cell)


def document(payload):
    result = subprocess.run([str(WORKER), "document"], input=payload, check=True,
                            capture_output=True, timeout=15)
    return json.loads(result.stdout)


class DocumentTests(unittest.TestCase):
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
            result = document(pdf(stream))
            self.assertNotIn("tables", result)
            self.assertEqual(base64.b64decode(result["scanPNG"])[:8], b"\x89PNG\r\n\x1a\n")

    def test_skipped_pages_are_explicit(self):
        blank = "0 g 20 20 140 40 re f"
        mixed = document(pdf(blank, table(), blank))
        self.assertEqual(mixed["skippedPages"], [1, 3])
        self.assertEqual(mixed["tables"][0]["page"], 2)
        scans = document(pdf(blank, blank))
        self.assertIn("scanPNG", scans)
        self.assertEqual(scans["skippedPages"], [2])

    def test_reject_invalid_and_excess_pages(self):
        self.assertIn("error", document(b"not a PDF"))
        self.assertIn("error", document(pdf(*([table()] * 21))))


if __name__ == "__main__":
    unittest.main()
