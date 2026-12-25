from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import impact


class ImpactTests(unittest.TestCase):
    def test_flag_changes_must_keep_the_exact_number_and_scale(self):
        ref = dict(cells=[["Price","(25)","15%","100","200"]],headerRows=0,labelColumns=1)
        def record(values, flags):
            payload = dict(values=[["Price"]+values], percent=[[False,False,True,False,False]])
            return dict(automatic=dict(payload=payload, orange=[[0,i] for i in flags]))
        before=record([-25,.15,"100",200],[1,4])
        after=record([-25,.15,100,-200],[2,3])
        self.assertEqual(impact.impact(ref,before,after),
                         dict(kept=2,gained=1,lost=1,cleared=1,added=1,gainedMarked=1,lostMarked=1))
        self.assertEqual(impact.impact(ref,before,{})["cleared"],0)

    def test_sensitivity_retains_losses_and_uses_remaining_denominator(self):
        docs = {"A":Counter(net=10, amounts=30)}
        self.assertIsNone(impact.sensitivity(docs))
        docs.update(B=Counter(net=-2,amounts=40), C=Counter(net=1,amounts=10))
        self.assertAlmostEqual(impact.sensitivity(docs),-2.0)
        self.assertIsNone(impact.sensitivity({}))


if __name__ == "__main__":
    unittest.main()
