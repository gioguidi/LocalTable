"""Small counterexamples for the research metrics, independent of the OCR engine."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent / "Architecture"))
from anchors import details


def reading(values, flags=(), pct=()):
    percent = [[(r, c) in pct for c in range(len(row))] for r, row in enumerate(values)]
    return dict(result={"tables": [{}]}, automatic=dict(
        orange=list(flags), payload={"values": values, "percent": percent}))


class AnchorMetrics(unittest.TestCase):
    def test_equal_values_in_different_rows_have_distinct_placement_and_label_scores(self):
        ref = dict(headerRows=1, labelColumns=1,
                   cells=[["Item", "Q1"], ["Cash", "17"], ["Other", "17"], ["Cost", "(9)"]])
        data = reading([["Item", "Q1"], ["Title", ""], ["Cash", 17], ["Other", 71], ["Cost", -9]],
                       flags=[(2, 1)])
        score = details(ref, data, {(3, 1), (2, 1)})
        self.assertEqual(score["anywhere"], 2)
        self.assertEqual(score["single"], 2)
        self.assertEqual(score["labeled"], 2)
        self.assertEqual(score["wrong"], 2)
        self.assertEqual(score["hiddenEither"], 1)
        self.assertEqual(score["markedEither"], 1)
        self.assertEqual(score["reviewCells"], 2)

    def test_only_one_copy_counted_and_scale_must_match(self):
        ref = dict(headerRows=0, labelColumns=0, cells=[["50%", "11"], ["50%", "11"]])
        data = reading([[.5, 11], [.5, "11"]], pct={(0, 0)})
        score = details(ref, data, set())
        self.assertEqual(score["axesTargets"], 0)
        self.assertEqual(score["anywhere"], 2)
        self.assertEqual(score["wrong"], 1)
        self.assertEqual(score["hiddenEither"], 1)

    def test_read_failure_retains_the_reference_denominator(self):
        ref = dict(headerRows=1, labelColumns=1, cells=[["Item", "Amount"], ["Result", "3"]])
        score = details(ref, {"result": {"error": "TimeoutExpired"}}, set())
        self.assertEqual(score["axesTargets"], 1)
        self.assertEqual(score["anywhere"], 0)
        self.assertEqual(score["labeled"], 0)


if __name__ == "__main__":
    unittest.main()
