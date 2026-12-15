"""Synthetic, offline checks for the disputed-amount retry. Run after staging."""
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
STAGE = PANE.parent / "dist/pane/stage"
sys.path[:0] = [str(PANE), str(STAGE / "ocr-vendor")]
import ocr_crops as crops
import ocr_verification as verify
import second_reader as reader
from PIL import Image


def disputed(value):
    return {"value":value, "reason":"Disagreement", "uncertain":True, "passes":2}


class SeparatorTests(unittest.TestCase):
    def test_keep_only_observed_amounts(self):
        choose = verify.separator_choice
        self.assertEqual(choose("7,810","7.810","7.810","7,810",False), "7,810")
        self.assertEqual(choose("","$ 7.810","$ 7.810","$7,810",False), "$7,810")
        self.assertEqual(choose("7.810","7810","7.810","7,810",True), "7,810")
        self.assertIsNone(choose("","$ 7.810","$ 7.810","$7,810",True))
        for a,b,crop in [
                ("7.810","7.811","7,810"), ("7.810","7810","7,811"),
                ("7.810","7810","$ 7,810"), ("$7.810","7810","7,810"),
                ("7.810","€7.810","$ 7,810"), ("7.810","£ 7.810","7,810"),
                ("7.810","7,810%","7,810"), ("7.810","7810","7,810x"),
                ("7.810","(7,810)","7,810"), ("7.810","-7810","7,810"),
                ("7.810","7810","(7,810)"), ("7.810","7810","−7,810"),
                ("7.810","07810","7,810"), ("7.810","7 810","7,810"),
                ("7.810","7.81⁰","7,810"), ("7.810","7810","7,810 20"),
                ("7.810","7.810 $ 35","7,810"), ("1,200.300","1200300","1,200,300")]:
            with self.subTest(a=a,b=b,crop=crop):
                self.assertIsNone(choose(a,b,a,crop,False))

    def test_clipped_parenthesis_requires_complete_independent_reading(self):
        choose = verify.separator_choice
        for crop in ("(7,810", "(7,810)"):
            self.assertEqual(choose("(7,810)","(7.810","(7.810",crop,False), "(7,810)")
            self.assertIsNone(choose("(7,810)","(7.810","(7.810",crop,True))
        for a,b,crop in [("(7,810","(7.810","(7,810)"), ("(7,810)","(7.810","7,810"),
                         ("(7,810)","(7.810","(7,819"), ("(7,810)","7.810","7,810")]:
            self.assertIsNone(choose(a,b,b,crop,False))

    def test_detached_s_needs_dollar_evidence(self):
        choose = verify.separator_choice
        a,b = "S 7,810", "S$ 7.810"
        self.assertEqual(choose(a,b,a,"$ 7,810",False), "$ 7,810")
        self.assertIsNone(choose(a,b,a,"$ 7,810",True))
        self.assertIsNone(choose(a,b,a,"7,810",False))
        self.assertIsNone(choose(a,"7.810",a,"$ 7,810",False))
        self.assertIsNone(choose("S7,810",b,b,"$ 7,810",False))

    def test_targets_require_local_column_evidence(self):
        def eligible(head="Amount", peers=("4,321,900","7,510"), label="Sales", currency="USD"):
            rows = [["Title","",""],["Area",head,"Currency"],["North",peers[0],"USD"],
                    ["South",peers[1],"USD"],["West","80",currency],[label,"7.810","USD"]]
            return list(verify.separator_targets(rows, {"5:1":disputed("7.810")}, {"5:1":""},
                                                 time.monotonic()+2))
        self.assertEqual(eligible(), [("5:1",5,1)])
        for title in ("Rate", "USD/EUR", "Price per share", "Quantity", "ID", "Margin"):
            with self.subTest(title=title):
                self.assertFalse(eligible(head=title))
                self.assertFalse(eligible(label=title))
        self.assertFalse(eligible(currency="EUR"))
        self.assertFalse(eligible(peers=("4,321,900","4,321,900")))
        self.assertFalse(eligible(peers=("4,321,900","7.510")))
        self.assertFalse(eligible(peers=("4.321.900","7.510")))

    def test_limits_weak_readings_and_missing_previews(self):
        rows = [["Area","Amount"],["North","4,321,900"],["South","7,510"],
                ["East","7.810"],["West","6.880"],["Central","1,032"]]
        checks = [row[:] for row in rows]
        checks[3][1], checks[4][1] = "7810", "6880"
        choices = {"3:1":disputed("7.810"),"4:1":disputed("6.880")}
        png = "data:image/png;base64," + crops.encode(Image.new("L",(65,20),225))
        snippets = dict.fromkeys(choices,png)
        deadline = time.monotonic()+10
        with patch.object(crops.tesserocr,"PyTessBaseAPI") as api, \
             patch.object(crops,"recognize",return_value=("7,810",69)) as recognize:
            for previews,until,budget in [({},deadline,[5,1]), (snippets,0,[5,1]),
                                          (snippets,deadline,[5,.01]),(snippets,deadline,[0,1])]:
                verify.retry_separators(rows,checks,choices,previews,False,until,budget)
            api.assert_not_called()
            budget = [1,1]
            for _ in range(2):
                verify.retry_separators(rows,checks,choices,snippets,False,deadline,budget)
            recognize.assert_called_once()
            self.assertEqual(recognize.call_args.args[1].size,(300,120))
            self.assertEqual(budget[0],0)
            self.assertEqual(choices["3:1"]["passes"],3)
            self.assertNotIn("separatorRetry",choices["3:1"])
            self.assertEqual(checks[3][1],"7810")

    def test_scan_keeps_original_evidence_and_requires_review(self):
        image = Image.new("L",(80,60),225)
        for fallback in (False, True):
            amounts = ["4,321,900","7,510","7.810"]
            table = {"cells":[["Area","Amount"]]+[[region,"" if fallback else amount]
                       for region,amount in zip(("North","South","East"), amounts)],
                     "boxes":[[None,None]]+[[None,[0,y,80,y+20]] for y in (0,20,40)],
                     "fallback":fallback}
            readings = (["4,321,900"]*2 + ["7,510"]*2 + ["7.810","7810"] if fallback
                        else ["4,321,900","7,510","7810","7.810"])
            with patch.object(crops.tesserocr,"PyTessBaseAPI"), \
                 patch.object(crops,"alternate",return_value=image), \
                 patch.object(reader,"check_crops",return_value={"3:1":"7,810"}), \
                 patch.object(crops,"recognize",side_effect=[(v,92) for v in readings+["7,810"]]):
                result = reader.scan_one(image,table,time.monotonic()+10,[90000,90000,0,0])
            decision = result["decisions"]["3:1"]
            self.assertEqual(table["cells"][3][1],"7.810")
            self.assertEqual(result["checks"][3][1],"7,810")
            self.assertEqual(decision["value"],"7,810")
            self.assertEqual(decision["previousCheck"],"7810")
            self.assertTrue(decision["separatorRetry"] and decision["uncertain"])
            self.assertNotIn("cropConfirmed",decision)
            with patch.object(verify.third_reader,"available",return_value=True), \
                 patch.object(verify.third_reader,"confirm",return_value={}) as confirm:
                verify.corroborate([table],[result],time.monotonic()+10)
            self.assertFalse(confirm.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
