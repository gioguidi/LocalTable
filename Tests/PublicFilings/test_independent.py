import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent import amount, evaluate


class TableChecks(unittest.TestCase):
    def setUp(self):
        self.case = {"headerRows":1, "labelColumns":1,
                     "cells":[["Units","2025","2024"],["Sales","$ (1,200)","—"],["Growth","10%",""]]}
        self.payload = {"values":[["Units",2025,2024],["Sales",-1200,"—"],["Growth",.1,""]],
                        "percent":[[False]*3,[False]*3,[False,True,False]]}
        self.record = {"automatic":{"payload":self.payload,"request":{"cells":self.case["cells"]},
                                    "writes":1, "orange":[[1,1]]}}

    def test_coordinates_and_warnings(self):
        report = evaluate(self.case, self.record)
        self.assertEqual((report["typed"], report["typedOrange"], report["fullTables"]),(2,1,1))
        self.assertEqual((report["negatives"], report["typedNegatives"]), (1, 1))
        self.payload["values"][1][1]=1200
        self.payload["percent"][2][1]=False
        bad = evaluate(self.case,self.record)
        self.assertEqual((bad["wrongAtPosition"],bad["attemptsWithMisses"]),(2,1))
        self.assertEqual((bad["writtenAmounts"], bad["wrongWrittenAmounts"]), (2, 2))
        self.assertEqual(bad["wrongAtPositionOrange"],1)
        self.assertEqual((bad["negatives"], bad["typedNegatives"]), (1, 0))
        self.assertIsNone(amount("—"))
        self.assertIsNone(amount("1,3"))

    def test_full_table_differs_from_amounts(self):
        self.payload["values"][0][1]=2026
        self.payload["values"][1][0]="Sa1es"
        self.payload["values"][1][2]=0
        stats=evaluate(self.case,self.record)
        self.assertEqual((stats["typed"],stats["attemptsWithMisses"],stats["attemptsWithTableErrors"]),(2,0,1))
        self.assertEqual(stats["otherErrors"],1)

    def test_extra_numbers_and_dashes_matter_only_if_inserted(self):
        self.payload["values"][1][2] = 0
        self.payload["values"].append(["Extra", 1500, 3])
        stats = evaluate(self.case, self.record)
        self.assertEqual((stats["writtenAmounts"], stats["wrongWrittenAmounts"]), (5, 3))
        self.record["automatic"]["writes"] = 0
        self.assertEqual(evaluate(self.case, self.record)["wrongWrittenAmounts"], 0)

    def test_all_failures_stay_in_denominator(self):
        stats=evaluate(self.case,{})
        self.assertEqual((stats["readFailures"],stats["missing"],stats["amounts"]),(1,2,2))
        self.assertEqual(stats["attempts"],0)


if __name__=="__main__":
    unittest.main()
