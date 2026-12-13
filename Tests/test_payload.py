"""Check the local conversion service and real staged Swift worker together."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Pane"))
import server


def payload(cells, numbers="automatic", **kwargs):
    body = json.dumps(dict(cells=cells, numbers=numbers, **kwargs)).encode()
    return server.execute(ROOT / "dist/pane/stage", "convert", body, 5)


class PayloadTests(unittest.TestCase):
    costs = [["Item", "Cost"], ["East", "$1,200"], ["West", "300"], ["Total", "$1,500"]]
    rates = [["Issue", "Yield", "Move (bp)"], ["A", "4.105%", "+2,5"], ["B", "4.080%", "-1,3"]]

    def test_override_rechecks_actual_payload(self):
        for mode in ("automatic", "us"):
            result = payload(self.costs, mode, columnModes=["italian"]*2)
            self.assertEqual(result["values"][-1][1], 1500)
            self.assertEqual(result["reports"][0]["exact"], 1)
        result = payload(self.costs, "italian")
        self.assertEqual([row[1] for row in result["values"][1:]], [1.2, 300, 1.5])
        self.assertEqual(result["reports"][0]["issues"], [[3, 1]])
        self.assertEqual(result["reports"][0]["different"], 1)
        text = payload(self.costs, "text")
        self.assertEqual(text["values"], self.costs)
        self.assertEqual(text["reports"][0]["exact"], 0)

    def test_ambiguous_rate_in_mixed_conventions(self):
        result = payload(self.rates, rowModes=[["italian"]*3]*3)
        self.assertEqual(result["values"][1], ["A", "4.105%", 2.5])
        self.assertEqual(result["ambiguous"], 2)
        self.assertEqual(result["reports"][0]["ambiguous"], [[1, 1], [2, 1]])

    def test_stacked_payload_reports_are_table_relative(self):
        rows = [r+[""] for r in self.costs] + [[""]*3] + self.rates
        result = payload(rows, blockHeights=[4, 3])
        first, second = result["reports"]
        self.assertEqual((first["exact"], first["ambiguous"]), (1, []))
        self.assertEqual(second["ambiguous"], [[1, 1], [2, 1]])
        self.assertEqual(result["ambiguous"], 2)


if __name__ == "__main__":
    unittest.main()
