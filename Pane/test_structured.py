"""Run python3.13 -I -B -S Pane/test_structured.py. No real clipboard access."""
import base64
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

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

    def test_concealed_amount_reserves_its_year_even_with_plain_text(self):
        header = "<table><tr><th>Label<th>2024<th>2025<tr><td>Sale"
        for attribute in ('style="visibility:hidden"', 'style="opacity:0.0"', 'hidden',
                          'aria-hidden="true"', 'style="color:black;background:#000"',
                          'bgcolor="#000000" style="color:rgb(0,0,0)"'):
            for text in (None, "Label\t2024\t2025\nSale\t18\t40"):
                with self.subTest(attribute=attribute, tsv=bool(text)):
                    item, = html(header + "<td " + attribute + ">18<td>40</table>", text)["tables"]
                    self.assertEqual(item["cells"], [["Label", "2024", "2025"], ["Sale", "", "40"]])
                    self.assertNotIn("18", str(item))

    def test_concealed_inherited_colors_spans_and_inline_text(self):
        markup = """<table><tr><td>A<td>B<td>C<td>D
                    <tr><td><span hidden>secret</span>Row<td colspan=2 style="visibility:hidden">secret<td>40
                    <tr style="visibility:hidden"><td>secret<td>secret<td>secret<td>secret
                    <tr><td>End<td bgcolor="#000"><font color="black">secret</font>
                    <td><span style="color:white">secret</span><td>05</table>"""
        item, = html(markup)["tables"]
        self.assertEqual(item["cells"], [["A", "B", "C", "D"], ["Row", "", "", "40"],
                                         ["", "", "", ""], ["End", "", "", "05"]])
        self.assertNotIn("secret", str(item))
        self.assertNotIn("_ink", str(item))

    def test_column_display_declines_html_even_with_matching_tsv(self):
        table = "<table><tr><th>Item<th>Amount<tr><td>Sales{}</table>"
        for cell in ('<td style="display:table-column">123',
                     '<td style="display:table-column-group">123',
                     '<td><span style="DISPLAY: TABLE-COLUMN !important">123</span>',
                     '<td><span style="display:table&#45;column-group"><b>123</b></span>'):
            for tsv in (None, "Item\tAmount\nSales\t123"):
                with self.subTest(cell=cell, tsv=bool(tsv)):
                    self.assertIsNone(html(table.format(cell), tsv))

    def test_rejected_html_never_parses_its_parallel_text(self):
        parallel = "Item\tCost\nFreight\t125"
        with patch("structured._tsv", side_effect=AssertionError("Read unverified text")) as parse:
            for mode in ("table-column", "table-column-group"):
                markup = f'<table><tr><td>Item<td>Cost<tr><td>Freight<td style="display:{mode}">125</table>'
                self.assertIsNone(html(markup, parallel))
            self.assertIsNone(extract({"clipboardHTML": "invalid", "clipboardTSV": parallel}))
            self.assertIsNone(html("<table hidden><tr><td>Item<td>Cost</table>", parallel))
            parse.assert_not_called()

    def test_visible_table_displays_preserve_values_and_styles(self):
        markup = """<table style="display:table"><colgroup><col><col></colgroup>
                    <thead style="display:table-header-group"><tr><th>Item<th>Amount</thead>
                    <tbody style="display:table-row-group"><tr style="display:table-row">
                    <td>Sales<td style="display:table-cell"><b>123</b></tbody></table>"""
        item, = html(markup, "Item\tAmount\nSales\t123")["tables"]
        self.assertEqual(item["source"], "html")
        self.assertEqual(item["cells"], [["Item", "Amount"], ["Sales", "123"]])
        self.assertIn({"r": 1, "c": 1, "bold": True}, item["styles"])

    def test_removed_row_consumes_rowspan_before_visible_rows_are_numbered(self):
        plain = "Region\tQuarter\t2025\nNorth\tQ1\t10\nSouth\tQ1\t30"
        for attribute in ("hidden", 'style="display:none"', 'style="mso-hide:all"'):
            raw = ("<table><tr><th>Region<th>Quarter<th>2025<tr><td rowspan=2>North<td>Q1<td>10"
                   "<tr " + attribute + "><td>Q2<td>20<tr><td>South<td>Q1<td><b>30</b></table>")
            for text in (None, plain):
                item, = html("<!--StartFragment-->" + raw + "<!--EndFragment-->", text)["tables"]
                self.assertEqual(item["cells"], [row.split("\t") for row in plain.splitlines()])
                self.assertEqual(item["styles"][-1], {"r": 2, "c": 2, "bold": True})
        raw = ("<table><tr><th>A<th>B<tbody hidden><tr><td>hidden<td>11</tbody>"
               "<tbody><tr><td>visible<td>22</tbody></table>")
        self.assertEqual(html(raw)["tables"][0]["cells"], [["A","B"],["visible","22"]])

    def test_fragment_cannot_override_conflicting_figure_or_lose_a_sign(self):
        raw = "<!--StartFragment--><table><tr><th>Item<th>Amount<tr><td>Return<td>{}</table><!--EndFragment-->"
        plain = "Item\tAmount\nReturn\t−125"
        for figure in ("125", "−1250", "−125%", "−12.5"):
            self.assertIsNone(html(raw.format(figure), plain))
        for figure in ('<span aria-hidden="true">−</span>125', '125<span aria-hidden=true>%</span>',
                       '<span style="visibility:hidden"><span style="visibility:visible">125</span></span>'):
            for text in (None, plain):
                self.assertIsNone(html(raw.format(figure), text))
        item, = html(raw.format('<span>−</span>125'), plain)["tables"]
        self.assertEqual(item["cells"][1][1], "−125")

    def test_controls_and_footnotes_cannot_become_amounts(self):
        raw = "<table><tr><th>Item<th>Amount<tr><td>Return<td>{}</table>"
        for figure in ("125<sup>1</sup>", "125<sub>2</sub>", '125<span style="vertical-align:super">1</span>',
                       '<input value="125">', "<textarea>125</textarea>", '<progress value="125"></progress>',
                       "<select><option>125</option></select>"):
            for text in (None, "Item\tAmount\nReturn\t1251"):
                with self.subTest(figure=figure, tsv=bool(text)):
                    self.assertIsNone(html(raw.format(figure), text))
        item, = html(raw.format('<input type=hidden value="10"><div>125</div>1'))["tables"]
        self.assertEqual(item["cells"][1][1], "125\n1")

    def test_unresolved_visibility_never_falls_through_to_tsv(self):
        text = "Label\t2024\nA\t18"
        table = "<table><tr><td>Label<td>2024<tr><td>A<td>18</table>"
        selected = "<!--StartFragment-->" + table + "<!--EndFragment-->"
        for markup in ("<style>.keep-out{display:none}</style>" + selected.replace("<td>18", "<td class=keep-out>18"),
                       selected + "<style>td{visibility:hidden}</style>",
                       "<link rel=stylesheet href='local.css'>" + selected,
                       table.replace("<td>18", "<td class=hidden>18"),
                       table.replace("<td>18", '<td style="clip-path:inset(100%)">18'),
                       table.replace("<td>18", '<td style="font-size:0">18'),
                       table.replace("<td>18", '<td style="color:transparent">18'),
                       table.replace("<td>18", '<td style="display:none" style="">18'),
                       "<div hidden>" + selected + "</div>"):
            with self.subTest(markup=markup):
                self.assertIsNone(html(markup, text))
        self.assertIsNone(html(table, "Label\t2024\nA\t99"))
        self.assertIsNone(extract({"clipboardHTMLUnavailable": True, "clipboardTSV": text}))
        self.assertIsNone(extract({"clipboardHTML": "invalid", "clipboardTSV": text}))

    def test_selection_excludes_sibling_tables_and_rows(self):
        markup = ("<table><tr><td>Other<td>01</table><!--StartFragment-->"
                  "<table><tr><td>Chosen<td>02</table><!--EndFragment-->")
        item, = html(markup, "Other\t01\nChosen\t02")["tables"]
        self.assertEqual(item["cells"], [["Chosen", "02"]])
        markup = ("<table><tr><td>Other<td>01<!--StartFragment--><tr><th>Chosen<th>02"
                  "<!--EndFragment--><tr><td>After<td>03</table>")
        item, = html(markup)["tables"]
        self.assertEqual(item["cells"], [["Chosen", "02"]])
        self.assertEqual(item["styles"][0], {"r": 0, "c": 0, "bold": True})

    def test_selection_can_begin_or_end_inside_a_cell(self):
        markup = ("<table><tr><td>Other<td>Before<!--StartFragment-->Chosen"
                  "<th>02<!--EndFragment-->After<td>03</table>")
        item, = html(markup)["tables"]
        self.assertEqual(item["cells"], [["Chosen", "02"]])
        self.assertEqual(item["styles"], [{"r": 0, "c": 1, "bold": True}])

    def test_cf_html_offsets_count_utf8_bytes_and_respect_narrower_selection(self):
        prefix = ("Version:1.0\r\nStartFragment:%010d\r\nEndFragment:%010d\r\n"
                  "StartSelection:%010d\r\nEndSelection:%010d\r\n")
        outer = "<table><!--StartFragment-->"
        before = "<tr><td>€<td>01"
        chosen = "<tr><td>Chosen<td>002"
        after = "<tr><td>After<td>03"
        start = len((prefix % (0, 0, 0, 0) + outer).encode())
        left = start + len(before.encode())
        right = left + len(chosen.encode())
        header = prefix % (start, right + len(after.encode()), left, right)
        item, = html(header + outer + before + chosen + after + "<!--EndFragment--></table>")["tables"]
        self.assertEqual(item["cells"], [["Chosen", "002"]])

    def test_bad_selection_boundaries_decline_even_with_tsv(self):
        start, end = "<!--StartFragment-->", "<!--EndFragment-->"
        table = "<table><tr><td>A<td>B<tr><td>01<td>02</table>"
        for markup in (start + table, table + end, end + table + start,
                       start + table + end + start + table + end, start + end + table,
                       "StartFragment:0\r\nEndFragment:999999\r\n" + table,
                       "StartFragment:999\r\n" + table):
            self.assertIsNone(html(markup, "A\tB\n01\t02"))

    def test_resource_bounds(self):
        large_context = "<table><tr><td colspan=11000>Other</table>" * 3
        self.assertIsNone(html(large_context + "<!--StartFragment--><table><tr><td>Chosen<td>02"
                               "</table><!--EndFragment-->"))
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
