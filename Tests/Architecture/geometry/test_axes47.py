"""Offline geometry scorer checks. No images or OCR engine needed."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import axes47


class TestAxes(unittest.TestCase):
    def test_bad_cuts_and_exclusive_bounds(self):
        for x in ([0], [1, 2], [0, 3, 3], [0, 8, 6], [0, 1.5]):
            with self.assertRaises(ValueError):
                axes47.boxes(x, [0, 6])
        self.assertEqual(axes47.boxes([0, 6, 10], [0, 8])[0, 1], [6, 0, 10, 8])

    def test_no_pixels_still_charges_every_target(self):
        ref = dict(cells=[["A", "3%", "-1"]], headerRows=0, labelColumns=1)
        good = dict(automatic=dict(orange=[], payload=dict(values=[["A", .03, -1]],
                                                           percent=[[False, True, False]])))
        with (patch.object(axes47, "predict", return_value=(None, [0, 25])),
              patch.object(axes47, "read", side_effect=[{}, {}, good, good])):
            m = axes47.evaluate(Mock(width=100, height=25), ref, dict(x=[50,75], y=[]), None, None, None)
        self.assertEqual(m["manualColumns"], m["targets"])
        self.assertEqual(m["manualBoth"], 2)
        self.assertEqual(m["pixel"]+m["manualRows"]+m["iou"], 0)

    def test_no_reference_input_to_crop_reader(self):
        with patch.object(axes47.diagnose, "read", return_value={(0, 0): "11"}):
            server = Mock()
            server.execute.return_value = {"error": "conversion failure"}
            with self.assertRaises(ValueError):
                axes47.read(None, {(0, 0): [0, 0, 10, 20]}, Mock(), server)
            self.assertEqual(axes47.json.loads(server.execute.call_args.args[2]),
                             dict(cells=[["11"]], numbers="automatic", redacted=[[]]))


if __name__ == "__main__":
    unittest.main()
