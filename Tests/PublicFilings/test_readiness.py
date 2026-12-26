"""An unmarked output can still be wrong or incomplete."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent
import readiness


class ReadinessTests(unittest.TestCase):
    def measure(self, numbers=None, flags=(), writes=0):
        case = dict(cells=[["Year", "2026", "2025"], ["Sales", "(13)", "25%"],
                           ["Units", "22", "—"]], headerRows=1, labelColumns=1)
        record = {}
        if numbers:
            values = [["Year", 2026, 2025], ["Sales", *numbers[:2]], ["Units", *numbers[2:]]]
            record["automatic"] = dict(orange=flags, writes=writes,
                payload=dict(values=values, percent=[[False]*3, [False, False, True], [False]*3]))
        row = independent.evaluate(case, record)
        row["extra"] = sum(type(n) in (float, int) for n in numbers[3:]) if numbers else 0
        return readiness.measure(case, record, row)

    def test_wrong_sign_unmarked_extra_and_text(self):
        stats = self.measure([13, .25, "22", 0, 7], [[2, 4], [2, 3]], 1)
        self.assertEqual((stats["correct"], stats["emitted"], stats["expected"]), (1, 3, 3))
        self.assertEqual((stats["extra"], stats["text"], stats["ready"]), (1, 1, 0))

    def test_flagged_numbers_excluded_and_missing_scans_retained(self):
        stats = self.measure([-13, .25, 23, "—"], [[1, 2], [2, 1]])
        stats.update(self.measure())
        self.assertEqual((stats["correct"], stats["emitted"], stats["expected"]), (1, 1, 6))
        self.assertEqual((stats["scans"], stats["missing"]), (2, 3))
        self.assertEqual(readiness.rate(0, 0), "n/a")

    def test_ready_requires_exact_table_and_simulated_write(self):
        correct = [-13, .25, 22, "—"]
        self.assertEqual(self.measure(correct)["ready"], 0)
        self.assertEqual(self.measure(correct, writes=1)["ready"], 1)
        self.assertEqual(self.measure(correct[:-1]+[""], writes=1)["ready"], 0)


if __name__ == "__main__":
    unittest.main()
