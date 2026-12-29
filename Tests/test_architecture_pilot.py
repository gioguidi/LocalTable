"""Check the frozen comparison offline, without importing a reader or starting Excel."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'Architecture'))
import report
import proposals
import title_crop

RESULTS = HERE.parent / 'docs/ACCURACY-3.0.csv'


class PilotTests(unittest.TestCase):
    def test_reverse_pass_keeps_the_same_targets(self):
        first, repeat = report.published(RESULTS)
        for readings, placed, new_scale in ((first, 246, 8), (repeat, 260, 0)):
            base, trial = (report.total(readings[i::2]) for i in range(2))
            self.assertEqual((base['amounts'], trial['amounts']), (915, 915))
            self.assertEqual((base['placed'], trial['placed']), (251, placed))
            self.assertEqual((base['complete'], trial['complete']), (10, 10))
            self.assertEqual(trial['newScale'], new_scale)

    def test_body_grid_study_keeps_all_paper_and_digital_targets(self):
        path = RESULTS.with_name('ACCURACY-BODY-GRID.csv')
        first, repeat = report.published(path)
        for readings in (first, repeat):
            for side in (0, 1):
                group_totals = Counter()
                for case in readings[side::2]:
                    group_totals[case['group']] += case['amounts']
                    self.assertLessEqual(case['markedCorrect'], case['placed'])
                    self.assertLessEqual(case['linked'], case['covered'])
                    self.assertLessEqual(case['covered'], case['amounts'])
                    if case['rebuilt']:
                        self.assertEqual((case['auto'], case['usAuto']), (0, 0))
                self.assertEqual(group_totals, {
                    'financial-test': 117, 'scans-test': 109, 'banks-test': 88,
                    'history-test': 284, 'textbook-test': 142})

    def test_row_layout_targets_and_proposal_coverage(self):
        path = RESULTS.with_name("ACCURACY-ROW-LAYOUT.csv")
        with (HERE / "Architecture/proposals42.csv").open(newline="") as stream:
            checks = list(csv.DictReader(stream))
        self.assertEqual(len(checks), 39)
        for readings in report.published(path):
            self.assertEqual(len({case["source"] for case in readings}), 31)
            for side in (0, 1):
                group_totals = Counter()
                targets = {}
                for case in readings[side::2]:
                    group_totals[case["group"]] += case["amounts"]
                    targets[case["group"], case["case"]] = case["amounts"]
                    if case["rebuilt"]:
                        self.assertEqual((case["auto"], case["usAuto"]), (0, 0))
                self.assertEqual(group_totals, {
                    "financial-test": 89, "scans-test": 95, "banks-test": 114,
                    "history-test": 311, "textbook-test": 171})
                self.assertEqual(targets, {(c["group"], c["case"]): int(c["targets"]) for c in checks})
        for row in checks:
            self.assertIn(row["proposal"], ("annual", "ruled", "declined", "no_single_grid"))
            self.assertEqual(bool(row["proposal_matches"]), row["proposal"] in ("annual", "ruled"))
            for k in ("native_matches", "proposal_matches"):
                if row[k]:
                    self.assertTrue(0 <= int(row[k]) <= int(row["targets"]))

    def test_proposal_counts_require_exact_position_sign_and_scale(self):
        ref = dict(headerRows=1, labelColumns=1,
                   cells=[["", "2019", "2018"], ["A", "(20)", "5%"], ["B", "15", ""]])
        self.assertEqual(proposals.matched(ref, ref["cells"]), (3, 3))
        self.assertEqual(proposals.matched(ref, [[], ["A", "20", "0.05"], ["15"]]), (3, 0))
        self.assertEqual(proposals.matched(ref, []), (3, 0))

    def test_tighter_capture_matches_the_release_and_retains_all_targets(self):
        folder = HERE / "Architecture"
        cuts = json.loads((folder / "title_cuts42.json").read_bytes())
        eligible = {(g, k) for g, cases in cuts.items() for k, cut in cases.items() if cut is not None}
        with (folder / "titles42.csv").open(newline="") as stream:
            pairs = list(csv.DictReader(stream))
        self.assertEqual(len(pairs), 2 * len(eligible))
        for readings in report.published(RESULTS.with_name("ACCURACY-ROW-LAYOUT.csv")):
            release = {(r["group"], r["case"]): r for r in readings[::2]}
            subset = [r for r in pairs if r["base"] == readings[0]["build"]]
            self.assertEqual({(r["group"], r["case"]) for r in subset}, eligible)
            self.assertEqual(sum(int(r["targets"]) for r in subset), 153)
            for row in subset:
                source = release[row["group"], row["case"]]
                self.assertEqual([int(row[k]) for k in ("targets", "placed", "hidden", "flagged_correct")],
                                 [source[k] for k in ("amounts", "placed", "hidden", "markedCorrect")])
                self.assertTrue(0 <= int(row["crop_flagged_correct"]) <= int(row["crop_placed"]) <= source["amounts"])
                self.assertEqual((row["crop_failed"], row["crop_writes"]), ("0", "0"))

    def test_tighter_capture_keeps_the_same_body_and_a_heading(self):
        ref = dict(headerRows=2, labelColumns=1,
                   cells=[["Report", ""], ["", "2019"], ["Receipts", "100"]])
        cropped = title_crop.trim(ref, 1)
        self.assertEqual(cropped["headerRows"], 1)
        self.assertEqual(cropped["cells"], ref["cells"][1:])
        self.assertEqual(proposals.matched(cropped, cropped["cells"]), (1, 1))
        self.assertEqual(len(ref["cells"]), 3)
        for count in (True, -1, 0, 2, 3):
            with self.assertRaises(ValueError):
                title_crop.trim(ref, count)

    def test_mismatched_cases_fail_even_with_unchanged_sample_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / 'changed.csv'
            lines = RESULTS.read_text().splitlines(keepends=True)
            lines[1] = lines[1].replace(',baseline,', ',candidate,')
            copy.write_text(''.join(lines))
            with self.assertRaisesRegex(ValueError, 'Unmatched'):
                list(report.published(copy))

    @patch.object(report.association, 'assess', return_value=(
        dict(amounts=1, covered=1, correct=1, unmarked=0), {}))
    def test_extra_numbers_and_reconstructed_writes(self, _assess):
        record = {'result': {'tables': [{'recovered': True}]}}
        stats = Counter(typed=1, complete=1, extra=1)
        self.assertEqual(report.audit({}, record, stats)[0]['complete'], 0)
        record['us'] = {'writes': 1}
        with self.assertRaisesRegex(ValueError, 'Reconstructed'):
            report.audit({}, record, stats)


if __name__ == '__main__':
    unittest.main()
