"""Offline regression checks for the layout selection study."""
import csv
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "Architecture"))
import alternatives
import report
import selection_flags
import selection_manual
import selection_report

RESULTS = HERE.parent / "docs/ACCURACY-SELECTION.csv"


class SelectionPilotTests(unittest.TestCase):
    def test_best_is_one_available_grid_and_never_cell_by_cell(self):
        ref = dict(cells=[["A", "1"], ["B", "(2)"]], headerRows=0, labelColumns=1)
        first = [["A", "1"], ["B", "2"]]
        last = [["A", "9"], ["B", "(2)"]]
        self.assertEqual(alternatives.score(ref, [("native", first), ("selected", last)]),
                         [2, 1, 1, 1, "", 2])
        self.assertEqual(alternatives.score(ref, [("native", first), ("selected", [])]),
                         [2, 1, 0, 1, "native", 2])
        self.assertEqual(alternatives.stack([dict(cells=first), dict(cells=last)]), first+[[]]+last)

    def test_known_data_diagnostic_is_separate_and_complete(self):
        with (HERE / "Architecture/alternatives43.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual((len(rows), len({(r["suite"], r["case"]) for r in rows})), (237, 237))
        self.assertEqual(sum(bool(r["recovery"]) for r in rows), 22)
        for r in rows:
            self.assertLessEqual(max(int(r["native"]), int(r["selected"])), int(r["best"]))
            self.assertLessEqual(int(r["best"]), int(r["targets"]))
        self.assertEqual([sum(int(r[k]) for r in rows) for k in ("targets", "native", "selected", "best")],
                         [4746, 1078, 2407, 2613])

    def test_supplemental_cell_markers_preserve_offsets_and_scan_cautions(self):
        scan = dict(tables=[dict(cells=[["10"]], arithmetic=dict(caution=[[0,0]])), dict(cells=[["20"]])])
        auto = dict(request=dict(cells=[["10"], [""], ["20"]]),
                    payload=dict(reports=[{}, dict(groupingReview=[[0,0]])]))
        self.assertEqual(selection_flags.warnings({"demo": dict(result=scan, automatic=auto)}),
                         {"demo": {(0,0), (2,0)}})

    def test_extra_and_missing_amounts_cannot_cancel_out(self):
        ref = dict(cells=[["Rate", "2%"], ["Tax", "5"]], headerRows=0, labelColumns=1)
        payload = dict(values=[["Rate", .02], ["Tax", "5"], ["", 5]],
                       percent=[[False, True], [False, False], [False, False]])
        self.assertEqual(selection_manual.assess(ref, payload), ({(0, 1)}, {(2, 1)}))

    def test_frozen_comparisons(self):
        first, repeat = selection_report.published(RESULTS)
        for batch in (first, repeat):
            old, new = (report.total(batch[i::2]) for i in range(2))
            self.assertEqual((old["amounts"], new["amounts"]), (2956, 2956))
            self.assertEqual((old["badAuto"], new["badAuto"]), (0, 0))
        for batch in selection_report.common_reads([first, repeat]):
            old, new = (report.total(batch[i::2]) for i in range(2))
            self.assertEqual((len(batch)//2, old["amounts"], old["placed"], new["placed"]),
                             (155, 2852, 1011, 1162))

    def test_incomplete_or_misaligned_repeat_is_rejected(self):
        lines = RESULTS.read_text().splitlines(keepends=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "comparison.csv"
            for bad in (lines[:-1], lines[:-2]+lines[1:3], lines[:-2]+lines[-2:][::-1]):
                path.write_text("".join(bad))
                with self.assertRaises(ValueError):
                    selection_report.published(path)


if __name__ == "__main__":
    unittest.main()
