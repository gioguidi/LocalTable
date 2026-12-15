"""Check the synthetic references and scoring without invoking OCR, Excel, or AppKit."""
from decimal import Decimal
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark_financial import cases, evaluate, score


class FinancialFixtures(unittest.TestCase):
    def test_reference_values_match_printed_figures(self):
        fixtures = dict(cases())
        self.assertEqual(fixtures, dict(cases()))
        self.assertEqual(len(fixtures), 120)
        self.assertEqual(len({json.dumps(f["targets"]) for f in fixtures.values()}), 120)
        amounts = 0
        for name, case in fixtures.items():
            printed = case["cells"]
            for row, targets in zip(printed[1:], case["targets"], strict=True):
                self.assertEqual(len(row), len(printed[0]))
                for text, reference in zip(row[1:], targets, strict=True):
                    amounts += 1
                    raw = text.strip("()$€%")
                    if "€" in text:
                        raw = raw.replace(".", "").replace(",", ".")
                    else:
                        raw = raw.replace(",", "")
                    amount = Decimal(raw)
                    if text.startswith("("):
                        self.assertTrue(text.endswith(")"))
                        amount = -amount
                    if text.endswith("%"):
                        amount /= 100
                    self.assertEqual(amount, Decimal(reference), (name, text))
        self.assertEqual(amounts, 1861)

    def test_annual_roll_forward_and_independent_rounding(self):
        for name, case in cases():
            columns = sorted(zip(case["cells"][0][1:], *case["targets"], strict=True))
            if name.endswith(("-cash", "-allowance")):
                for prior, current in zip(columns, columns[1:]):
                    self.assertEqual(prior[-1], current[1])
                for _, start, inflow, outflow, change, end in columns:
                    delta = Decimal(inflow) + Decimal(outflow)
                    if name.endswith("-allowance"):
                        delta += Decimal(change)
                    else:
                        self.assertEqual(delta, Decimal(change))
                    self.assertEqual(Decimal(start) + delta, Decimal(end))
            if name.endswith("-rounded"):
                for _, *parts, total in columns:
                    self.assertEqual(sum(map(int, parts)) + 1, int(total))


class FinancialScores(unittest.TestCase):
    def setUp(self):
        self.case = {"cells": [["Item", "2024", "2025"], ["Cost", "(23)", "12.5%"]],
                     "targets": [["-23", "0.125"]]}
        self.values = [["Item", "2024", "2025"], ["Cost", -23, .125]]
        self.pct = [[False, False, False], [False, False, True]]
        self.record = {"result": {"tables": [{}]}, "automatic": {
            "writes": 1, "orange": [[0, 0], [1, 1]],
            "payload": {"values": self.values, "percent": self.pct}}}

    def test_sign_and_percentage_flag_are_required(self):
        counts = evaluate(self.case, self.record)
        self.assertEqual((counts["typed"], counts["typedOrange"], counts["orange"]), (2, 1, 2))
        self.assertEqual(counts["attemptsWithMisses"], 0)
        self.values[1][1] = 23
        self.pct[1][2] = False
        counts = evaluate(self.case, self.record)
        self.assertEqual((counts["wrongNumber"], counts["otherOrange"], counts["typedOrange"]), (2, 1, 0))
        self.assertEqual(counts["attemptsWithMisses"], 1)

    def test_text_and_missing_positions_remain_in_denominator(self):
        self.values[1] = ["Cost", "(23)"]
        self.pct[1].pop()
        counts = evaluate(self.case, self.record)
        self.assertEqual((counts["layoutErrors"], counts["amounts"], counts["missing"], counts["text"]),
                         (1, 2, 1, 1))
        self.assertEqual(counts["attemptsWithMisses"], 1)
        counts = evaluate(self.case, {"result": {"error": "timeout"}})
        self.assertEqual((counts["readFailures"], counts["missing"]), (1, 2))

    def test_extra_columns_and_header_mistakes_reported(self):
        self.values[0][1] = "2026"
        self.values[1].append(1)
        self.pct[1].append(False)
        counts = evaluate(self.case, self.record)
        self.assertEqual((counts["attemptsWithLabelErrors"], counts["attemptsWithMisses"]), (1, 1))

    def test_rejects_stale_or_mixed_outputs(self):
        with TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "outputs").mkdir()
            for name in ("a", "b"):
                record = dict(self.record, image=f"{name}.png", run=name, sha256=name, readSeconds=1)
                (work / f"outputs/{name}.json").write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "Mixed benchmark"):
                score(work, {"a": self.case, "b": self.case}, {"a.png": "a", "b.png": "b"})
            with self.assertRaisesRegex(ValueError, "changed input"):
                score(work, {"a": self.case}, {"a.png": "other"})
            self.assertFalse((work / "scores.json").exists())


if __name__ == "__main__":
    unittest.main()
