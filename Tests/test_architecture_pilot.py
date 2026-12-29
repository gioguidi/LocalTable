"""Check the frozen comparison offline, without importing a reader or starting Excel."""
from collections import Counter
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'Architecture'))
import report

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
