"""Hand-calculated alignment bounds. No predictions or private fixtures."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from alignment_limits import limits


def measure(cells, values, percent=None, headers=0, labels=0):
    case = dict(cells=cells, headerRows=headers, labelColumns=labels)
    payload = dict(values=values, percent=percent or [[False]*len(row) for row in values])
    result = limits(case, dict(automatic=dict(payload=payload, orange=[])))
    return tuple(result[k] for k in ("targets", "fixed", "single", "ordered", "anywhere"))


class AlignmentLimits(unittest.TestCase):
    def test_constant_offset_and_internal_gap(self):
        rows = [["1"],["2"],["3"]]
        self.assertEqual(measure(rows, [[],[1],[2],[3]]), (3,0,3,3,3))
        self.assertEqual(measure(rows, [[1],[],[2],[3]]), (3,1,2,3,3))

    def test_no_reuse_reordering_column_swaps_or_combining_rows(self):
        self.assertEqual(measure([["3"],["3"]], [[3]]), (2,1,1,1,1))
        self.assertEqual(measure([["1"],["2"]], [[2],[1]]), (2,0,1,1,2))
        self.assertEqual(measure([["1","2"]], [[2,1]]), (2,0,0,0,2))
        self.assertEqual(measure([["1","2"]], [[1,""],["",2]]), (2,1,1,1,2))

    def test_sign_scale_text_and_header_exclusions(self):
        self.assertEqual(measure([["(2)","3%","0","4"]], [[2,.03,False,"4"]]), (4,0,0,0,0))
        self.assertEqual(measure([["3%"]], [[],[.03]], [[],[True]]), (1,0,1,1,1))
        self.assertEqual(measure([["",""],["Label","2"]], [[2,2],[2,""]], headers=1, labels=1),
                         (1,0,0,0,0))
        self.assertEqual(measure([["1"]], []), (1,0,0,0,0))


if __name__ == "__main__":
    unittest.main()
