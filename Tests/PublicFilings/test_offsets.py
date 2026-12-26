"""Protect the distinction between correct, misplaced, and unavailable numbers."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import offsets


def measured(source, values, percent=None):
    ref = dict(cells=source, headerRows=0, labelColumns=0)
    payload = dict(values=values, percent=percent or [[False]*len(row) for row in values])
    return offsets.displacements(ref, dict(automatic=dict(payload=payload, orange=[])))


class OffsetTests(unittest.TestCase):
    def test_row_column_and_diagonal_displacements(self):
        source = [["1","2","3"],["4","5","6"],["7","8","9"]]
        values = [[4,3,2],[1,8,6],[9,5,7]]
        self.assertEqual(measured(source, values), Counter(targets=9, correct=1, oneRow=4, columns=4))
        self.assertEqual(measured([["1","2"]],[[],[],[1,0,2]]), Counter(targets=2, moreRows=1, both=1))

    def test_repeated_values_never_get_an_invented_location(self):
        self.assertEqual(measured([["1","1","2","3"]],[[1,2,1,2]]),
                         Counter(targets=4, correct=1, ambiguous=2, absent=1))
        self.assertEqual(measured([["5","5"]],[[5]]), Counter(targets=2, correct=1, absent=1))

    def test_sign_scale_text_and_booleans(self):
        expected = [["(11)","4%","5","1","2%"]]
        values = [[11,.04,"5",True,.02]]
        self.assertEqual(measured(expected, values, [[False]*4+[True]]),
                         Counter(targets=5, absent=4, correct=1))

    def test_headers_labels_and_missing_outputs(self):
        case = dict(cells=[["","2025"],["9","12"]], headerRows=1, labelColumns=1)
        payload = dict(values=[[12,12],[12,"12"]], percent=[[False]*2]*2)
        for record in ({}, dict(automatic=dict(payload=payload, orange=[]))):
            self.assertEqual(offsets.displacements(case, record), Counter(targets=1, absent=1))


if __name__ == "__main__":
    unittest.main()
