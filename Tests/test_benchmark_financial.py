"""Check the synthetic references and scoring without invoking OCR, Excel, or AppKit."""
from contextlib import redirect_stdout
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark_financial import BATCHES, batch_cases, cases, combine, evaluate, score
from financial_holdout import holdout_cases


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


class InternationalHoldout(unittest.TestCase):
    def test_coverage_and_disjoint_batches(self):
        fixtures = list(holdout_cases())
        self.assertEqual(fixtures, list(holdout_cases()))
        self.assertEqual(len(dict(fixtures)), 350)
        self.assertTrue(dict(fixtures).keys().isdisjoint(dict(cases())))
        self.assertEqual(len({json.dumps(x["targets"]) for _, x in fixtures}), 350)
        batches = [batch_cases(fixtures, i) for i in BATCHES]
        for batch in batches:
            self.assertEqual(len(batch), 50)
            self.assertEqual(len({name.split("-")[-1] for name in batch}), 25)
        self.assertEqual([item for batch in batches for item in batch.items()], fixtures)
        with self.assertRaises(ValueError):
            batch_cases(fixtures[:-1], 1)

    def test_printed_amounts_match_independent_references(self):
        amounts = blanks = 0
        discrepancies = set()
        for name, case in holdout_cases():
            locale = name.split("-")[-1]
            comma = locale in ("italy", "france", "germany", "spain", "portugal", "brazil", "nordic")
            for row, targets in zip(case["cells"][1:], case["targets"], strict=True):
                self.assertEqual(len(row), len(case["cells"][0]))
                for raw, reference in zip(row[1:], targets, strict=True):
                    if reference is None:
                        self.assertEqual(raw, "")
                        blanks += 1
                        continue
                    amount = raw.strip("()−-$£€¥%").replace("’", "").replace("\u202f", "")
                    amount = amount.replace(".", "").replace(",", ".") if comma else amount.replace(",", "")
                    number = Decimal(amount)
                    if raw.startswith(("(", "-", "−")):
                        number = -number
                    if raw.endswith(("%", "%)")):
                        number /= 100
                    self.assertEqual(number, Decimal(reference), (name, raw))
                    amounts += 1
            if locale in ("subscriptions", "uk"):
                for column in zip(*case["targets"], strict=True):
                    parts = list(map(Decimal, column))
                    discrepancies.add(parts[-1] - sum(parts[:-1]))
        self.assertEqual(discrepancies, {Decimal(v) for v in ("-1", "-0.1", "0.1", "1")})
        self.assertEqual(amounts, 5943)
        self.assertGreater(blanks, 0)

    def test_exact_reference_payload_passes_all_holdout_positions(self):
        # This is a scorer invariant. No reference or payload is ever sent to OCR.
        for name, case in holdout_cases():
            cells = case["cells"]
            values = [cells[0]]
            for row, targets in zip(cells[1:], case["targets"], strict=True):
                values.append([row[0], *["" if value is None else float(value) for value in targets]])
            percent = [["%" in cell for cell in row] for row in cells]
            record = {"result": {"tables": [{}]}, "automatic": {
                "writes": 1, "orange": [], "payload": {"values": values, "percent": percent}}}
            counts = evaluate(case, record)
            self.assertEqual(counts["allCorrect"], 1, name)
            self.assertEqual(counts["unsafeAttempts"], 0, name)

    def test_combine_uses_all_records_and_rejects_changed_runtimes_and_images(self):
        # Fabricated timeout records need no renderer, models, or private data.
        dataset = list(holdout_cases())
        with TemporaryDirectory() as directory:
            work = Path(directory)
            for batch in BATCHES:
                folder = work / f"batch-{batch:02}"
                (folder / "images").mkdir(parents=True)
                (folder / "outputs").mkdir()
                fixtures = batch_cases(dataset, batch)
                hashes = {}
                for index, name in enumerate(fixtures):
                    image = name + ".png"
                    data = name.encode()
                    hashes[image] = hashlib.sha256(data).hexdigest()
                    (folder / "images" / image).write_bytes(data)
                    record = dict(run=str(batch), image=image, sha256=hashes[image],
                                  result={"error": "timeout"}, readSeconds=index)
                    (folder / "outputs" / (name + ".json")).write_text(json.dumps(record))
                (folder / "images.json").write_text(json.dumps(hashes))
                (folder / "references.json").write_text(json.dumps(fixtures))
                (folder / "batch.json").write_text(json.dumps(dict(reader="abc", run=str(batch))))
            with redirect_stdout(io.StringIO()):
                combine(work, dataset)
            summary = json.loads((work / "scores.json").read_text())["summary"]
            self.assertEqual((summary["images"], summary["missing"], summary["medianSeconds"]),
                             (350, 5943, 24.5))
            (work / "batch-02/batch.json").write_text(json.dumps(dict(reader="new", run="2")))
            with self.assertRaisesRegex(ValueError, "reader changed"):
                combine(work, dataset)
            (work / "batch-01/images" / (dataset[0][0] + ".png")).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed holdout image"):
                combine(work, dataset)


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

    def test_percentage_in_accounting_parentheses(self):
        self.case["cells"][1][2] = "(12.5%)"
        self.case["targets"][0][1] = "-0.125"
        self.values[1][2] = -.125
        self.assertEqual(evaluate(self.case, self.record)["typed"], 2)
        self.pct[1][2] = False
        self.assertEqual(evaluate(self.case, self.record)["wrongNumber"], 1)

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

    def test_headers_row_labels_and_sign_errors_count_as_one_unsafe_attempt(self):
        clean = evaluate(self.case, self.record)
        self.assertEqual((clean["correctLabelOrange"], clean["allCorrect"], clean["unsafeAttempts"]), (1, 1, 0))
        self.values[0][1] = "2025"
        self.values[1][0] = "Costs"
        labels = evaluate(self.case, self.record)
        self.assertEqual((labels["typed"], labels["attemptsWithMisses"], labels["unsafeAttempts"]), (2, 0, 1))
        self.assertEqual((labels["headers"], labels["headerErrors"], labels["rowLabelErrors"]), (3, 1, 1))
        self.values[1][1] = 23
        mixed = evaluate(self.case, self.record)
        self.assertEqual((mixed["attemptsWithWrongNumber"], mixed["unsafeAttempts"]), (1, 1))
        self.record["automatic"]["writes"] = 0
        self.assertEqual(evaluate(self.case, self.record)["unsafeAttempts"], 0)

    def test_sparse_cell_is_distinct_from_a_real_zero(self):
        self.case["targets"][0][0] = None
        self.case["cells"][1][1] = ""
        self.values[1][1] = 0
        counts = evaluate(self.case, self.record)
        self.assertEqual((counts["amounts"], counts["blankErrors"], counts["unsafeAttempts"]), (1, 1, 1))
        self.values[1][1] = ""
        self.assertEqual(evaluate(self.case, self.record)["unsafeAttempts"], 0)

    def test_rejects_invalid_or_duplicate_warnings(self):
        for warnings in ([[0, 0], [0, 0]], [[-1, 1]], [[1, 3]], [[False, 0]]):
            self.record["automatic"]["orange"] = warnings
            with self.assertRaisesRegex(ValueError, "preview coordinates"):
                evaluate(self.case, self.record)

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
