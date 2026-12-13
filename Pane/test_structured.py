"""Run /usr/bin/python3 -I -B Pane/test_structured.py. No real clipboard access."""
import base64
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from structured import extract


def html(markup, tsv=None):
    return extract({"clipboardHTML": base64.b64encode(markup.encode()).decode(),
                    "clipboardTSV": tsv})


class ClipboardTests(unittest.TestCase):
    def test_tsv_preserves_shape_and_literals(self):
        item, = extract({"clipboardTSV": '\ufeffID\tText\tValue\r\n0088\t"one\ttwo"\t\r\n\r\n'
                                        '0101\t"two\nlines"\t=1+2\r\n'})["tables"]
        self.assertEqual(item, {"source": "tsv", "styles": [],
                                "cells": [["ID", "Text", "Value"], ["0088", "one\ttwo", ""],
                                          ["", "", ""], ["0101", "two\nlines", "=1+2"]]})

    def test_prose_and_invalid_input_use_fallback(self):
        for text in (None, 1, "one\ntwo", "one\ttwo", "1,2\n3,4", "\t\n\t", "a\tb\nx\ty\tz",
                     "a\tb\n1\t2\0", 'a\tb\n1\t"2', "a\tb\n" + "💵" * 16384 + "\t0"):
            self.assertIsNone(extract({"clipboardTSV": text, "scanPNG": "fallback"}))
        for encoded in ("invalid", "////", "", [], "\udcff"):
            self.assertIsNone(extract({"clipboardHTML": encoded}))
        self.assertIsNone(extract(None))
        self.assertIsNone(html("<p>One</p><p>Two</p>"))
        self.assertIsNone(html("<table><tr><td>One block of text</td></tr></table>"))

    def test_markup_spans_styles_and_empty_cells(self):
        markup = """<table><thead><tr><th rowspan=2>ID<th colspan=2>Gross &amp; net
                    <tr><th>Value<th>Net</thead><tbody>
                    <tr><td bgcolor="#efC">0012</td>
                    <td style="padding-left:16px; background-color: rgb(11, 23, 42);
                               border-top:1px solid black; border-bottom:3px double">
                    <strong>(12.30)</strong></td><td></td></tr></tbody></table>"""
        item, = html(markup)["tables"]
        self.assertEqual(item["source"], "html")
        self.assertEqual(item["cells"], [["ID", "Gross & net", ""], ["", "Value", "Net"],
                                         ["0012", "(12.30)", ""]])
        self.assertEqual(item["styles"][0], {"r": 0, "c": 0, "bold": True})
        self.assertEqual(item["styles"][-2], {"r": 2, "c": 0, "fill": "#EEFFCC"})
        self.assertEqual(item["styles"][-1], {"r": 2, "c": 1, "bold": True, "fill": "#0B172A",
                                               "indent": 1, "top": "single", "bottom": "double"})

    def test_only_text_and_safe_scalars(self):
        markup = """<html><head><style>ignore</style></head><body>
            <table hidden><tr><td>not</td><td>data</td></tr></table>
            <table><tr style="display:none !important"><td>hidden<td>hidden
            <tr><td><a href="https://example.invalid">A</a><br>B
            <script>not data</script><style>secret</style><img src="file:///secret">
            <span aria-hidden=true>hidden</span></td>
            <td style="background:url(https://example.invalid);font-weight:700" onclick="anything()">
            =1+2</td></tr></table><table><tr><td>A</td><td>B</td></tr></table></body></html>"""
        first, last = html(markup)["tables"]
        self.assertEqual(first, {"source": "html", "cells": [["A\nB", "=1+2"]],
                                 "styles": [{"r": 0, "c": 1, "bold": True}]})
        self.assertEqual(last["cells"], [["A", "B"]])

    def test_ambiguous_selection(self):
        markup = "<table><tr><th>ID<th>N<tr><td>01<td>0</table>"
        same = html(markup, "ID\tN\n01\t0")["tables"][0]
        self.assertEqual(same["source"], "html")
        self.assertTrue(same["styles"])
        other = html(markup, "ID\tN\n   01\t0")["tables"][0]
        self.assertEqual(other["cells"][1][0], "   01")
        self.assertEqual(other["source"], "tsv")
        self.assertEqual(other["styles"], [])
        self.assertEqual(html(markup[:-8], "ID\tN\n01\t0")["tables"][0]["source"], "tsv")

    def test_hidden_nested_rows_cannot_close_visible_table(self):
        for hidden in ("<template><table><tr><td>secret<td>hidden</table></template>",
                       "<template><tr><td>secret<td>hidden</template>",
                       "<table hidden><tr><td>secret<td>hidden</table>"):
            result = html("<table><tr><td>A" + hidden + "<td>B</table>")
            self.assertEqual(result["tables"][0]["cells"], [["A", "B"]])

    def test_resource_bounds(self):
        for markup in ("<table><tr><td>A<td>B", "<table><tr><td colspan=9999999>A<td>B</table>",
                       "<table><tr><td rowspan=2>A<td>B</table>",
                       "<table><tr><td>A<td rowspan=2>B<tr><td colspan=2>C</table>",
                       "<table><tr><td>A<td>B<table><tr><td>1<td>2</table></table>",
                       "<div>" * 80 + "<table><tr><td>A<td>B</table>",
                       "<table><tr><td colspan=10000>A<td>B<tr><td>C<tr><td>D</table>",
                       "<table><tr><td colspan=9999>A<td>B</table>" * 4):
            self.assertIsNone(html(markup))
        self.assertIsNone(extract({"clipboardTSV": "ID\tN\n" * 15001}))


if __name__ == "__main__":
    unittest.main()
