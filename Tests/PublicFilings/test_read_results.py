"""Synthetic published result tables. No benchmark inputs or OCR required."""
from contextlib import redirect_stdout
import csv
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_results


class ResultTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ACCURACY-2.10.csv"
        self.data = {"primary": [], "repeat": [], "context": []}
        # Gains and losses on two scans from one archive document cancel out.
        for run in ("primary", "repeat"):
            for name, n, before, after in (("a", 2, 0, 2), ("b", 2, 2, 0), ("c", 4, 2, 4)):
                for build, placed in (("v2.10", after), ("v2.9", before)):
                    extra = int(name == "a" and build == "v2.10")
                    wrong = int(not placed)
                    common = dict(group="scans-test" if name != "c" else "photos-test",
                                  case=name, cluster=1 if name != "c" else 2, build=build,
                                  amounts=n, unmarkedWrong=wrong, unmarkedExtra=extra)
                    self.data[run].append(dict(common, placed=placed, extra=extra, exactDimensions=1,
                                               allAmountsAndDimensions=int(placed == n),
                                               strictComplete=int(placed == n and not extra),
                                               markedCorrect=int(name == "c" and run == "repeat"),
                                               seconds={"a": 8, "b": 1, "c": 2}[name]))
                    self.data["context"].append({"pass": run, **common, "covered": n,
                                                 "correct": placed // 2, "unmarked": wrong + extra})
        self.data["context"].reverse()
        self.data["repeat"].reverse()

    def write(self):
        for run, rows in self.data.items():
            path = self.path if run == "primary" else self.path.with_stem(self.path.stem + "-" + run)
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)

    def report(self):
        self.write()
        with redirect_stdout(StringIO()) as output:
            read_results.report(self.path)
        return output.getvalue()

    def test_paired_sources_rates_timing_and_legacy_strict_count(self):
        result = self.report()
        self.assertIn("v2.10 minus v2.9", result)
        self.assertEqual(result.count("v2.10 context 3/8 (37.5%)"), 2)
        self.assertIn("placed 6/8 (75.0%) paper 2/4 (50.0%)", result)
        self.assertIn("strict tables 1/3 (33.3%) correct flagged 1/6 (16.7%)", result)
        self.assertIn("unmarked including extras 2 (250.0 per 1,000)", result)
        self.assertIn("median/p95/max 2.000/8.000/8.000", result)
        self.assertEqual(result.count("context +12.50 [+0.00, +25.00] placed +25.00 [+0.00, +50.00] "
                                      "paper +0.00 [n/a]"), 2)
        for row in self.data["primary"] + self.data["repeat"]:
            del row["strictComplete"]
        self.assertEqual(result, self.report())

    def test_duplicate_or_missing_build_and_context_rows(self):
        for name, rows in self.data.items():
            with self.subTest(file=name, problem="duplicate"), self.assertRaises(ValueError):
                self.data[name] = rows + rows[:1]
                self.report()
            with self.subTest(file=name, problem="missing"), self.assertRaises(ValueError):
                self.data[name] = rows[1:]
                self.report()
            self.data[name] = rows

    def test_mismatched_cases_or_counts(self):
        for key, value in [("case", "other"), ("group", "photos-test"), ("cluster", 3), ("build", "v2.11"),
                           ("amounts", 4), ("strictComplete", 1), ("unmarkedExtra", 0), ("seconds", "nan")]:
            row = self.data["primary"][0]
            original = row[key]
            row[key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.report()
            row[key] = original


if __name__ == "__main__":
    unittest.main()
