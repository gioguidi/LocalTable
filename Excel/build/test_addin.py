"""Run the packaged VBA in memory with a fake AppleScriptTask and worksheet.

After ./Excel/build_addin.py, run
    Excel/build/.venv/vba/bin/python Excel/build/test_addin.py
This test never launches Excel, reads the clipboard, or opens the helper.
"""

from pathlib import Path
import unittest

from pyopenvba import ExcelFile
from pyopenvba.apps.excel import ExcelApplication

PACKAGE = Path(__file__).resolve().parents[2] / "dist/LocalTable.xlam"
REPLY = "LT1\nTName\tTValue\nT0012\tN-12.34\nT=2+3\tP0.22\nB\tN0\nEND"


class AddInTests(unittest.TestCase):
    def simulate(self, reply=REPLY, *, mode="clipboard", setup=""):
        app = ExcelApplication()
        app.add_workbook()
        with ExcelFile(PACKAGE) as wb:
            app.add_module(wb.get_module("LocalTable"), name="LocalTable")
        result = reply.replace("\n", '" & vbLf & "').replace("\t", '" & vbTab & "')
        app.add_module(f"""
Sub ClickButton()
    Range("C3").Select
    {setup}
    LT{mode.title()}Click Nothing
End Sub

Public Function AppleScriptTask(scriptFile As String, handler As String, argument As String) As String
    If scriptFile = "LocalTable.applescript" And handler = "readTable" And argument = "{mode}|C3" Then
        AppleScriptTask = "{result}"
    Else
        AppleScriptTask = "ERROR|Wrong arguments"
    End If
End Function
""", name="Stub")
        app.run("ClickButton")
        return app

    def test_buttons_and_types(self):
        for mode in ("clipboard", "file"):
            with self.subTest(mode=mode):
                app = self.simulate(mode=mode)
                sheet = app.sheet(1)
                self.assertEqual(sheet.value("C3:D6"), [
                    ["Name", "Value"], ["0012", -12.34], ["=2+3", 0.22], [None, 0]
                ], app.describe())
                self.assertEqual(sheet.sheet.vba_get("Range", ["D5"]).vba_get("NumberFormat"), "0.00%")

    def test_occupied_destination(self):
        app = self.simulate(setup='Range("D4").Value = "keep"')
        self.assertEqual(app.sheet(1).value("C3:D4"), [[None, None], [None, "keep"]])
        self.assertIn("destination contains data", app.describe())

    def test_cancel_or_truncated_reply(self):
        for reply in ["CANCEL", "", "LT1\nTpartial", "LT1\nTpartial\nB\tB\nEND"]:
            with self.subTest(reply=reply):
                app = self.simulate(reply)
                self.assertIsNone(app.sheet(1).value("C3"))
                if reply.startswith("LT1"):
                    self.assertIn("incomplete", app.describe())


if __name__ == "__main__":
    unittest.main()
