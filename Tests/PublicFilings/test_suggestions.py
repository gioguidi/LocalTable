from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from suggestions import measure


class SuggestionsTests(unittest.TestCase):
    def setUp(self):
        self.ref = dict(cells=[["A", "3,500"], ["", ""], ["B", "700"], ["C", "800"]],
                        headerRows=0, labelColumns=1)
        self.auto = dict(request=dict(blockHeights=[1, 2]), orange=[[0, 1]], writes=0,
                         payload=dict(values=[["A", 3500], ["", ""], ["B", 700], ["C", 80]],
                                      percent=[[False, False]]*4,
                                      reports=[dict(groupingReview=[[0, 1]]),
                                               dict(groupingReview=[[0, 1], [1, 1]])]))

    def test_stack_offsets_and_overlapping_flags(self):
        result = measure(self.ref, dict(automatic=self.auto))
        self.assertEqual(result, dict(tables=1, suggestions=3, matched=2, marked=1,
                                      correct=2, clear=0, writes=0))
        self.auto["writes"] = 1
        self.assertTrue(measure(self.ref, dict(automatic=self.auto))["writes"])

    def test_invalid_coordinates_and_unreadable_input(self):
        self.auto["payload"]["reports"][0]["groupingReview"] = [[1, 1]]
        with self.assertRaises(ValueError):
            measure(self.ref, dict(automatic=self.auto))
        self.assertEqual(measure(self.ref, {})["suggestions"], 0)


if __name__ == "__main__":
    unittest.main()
