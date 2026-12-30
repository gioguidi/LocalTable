"""One-to-one matching, retained warnings, and evidence checks on synthetic pairs."""
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent
import paired_placement as placement


def record(values, flags=(), percent=()):
    payload = dict(values=[values], percent=[[c in percent for c in range(len(values))]])
    return dict(automatic=dict(payload=payload, orange=[[0, c] for c in flags]))


def ref(*cells):
    return dict(headerRows=0, labelColumns=0, cells=[list(cells)])


class PlacementTests(unittest.TestCase):
    def test_duplicates_reserve_kept_then_count_only_one_gain_per_prior_copy(self):
        case = ref("10", "10", "10", "20")
        before = record([10, "", "", 10], flags=[0, 1])
        after = record([10, 10, 10, 20], flags=[1, 2, 3])
        self.assertEqual(placement.paired(case, before, after), dict(
            images=1, targets=4, baseline=1, candidate=4, kept=1, gained=3, prior=1,
            traded=0, fresh=2, lost=0, cleared=1, added=0, preserved=2, recovered=2, dropped=0))

    def test_duplicate_traded_between_correct_slots_and_extra_copies_capped(self):
        case = ref("7", "7", "8")
        a, b = record([7, "", 8, 8, 8]), record(["", 7, 8], flags=[1, 2])
        result = placement.paired(case, a, b)
        self.assertEqual([result[k] for k in ("gained", "prior", "traded", "lost", "added")], [1]*5)
        self.assertEqual(result["preserved"], 2)
        self.assertEqual(result["dropped"], 0)

    def test_scale_sign_types_and_body_boundaries(self):
        case = dict(headerRows=1, labelColumns=1,
                    cells=[["", "1", "2", "3", "4", "5"], ["Row", "1", "2", "(3)", "4%", "5"]])
        before = record([2, True, "2", 3, 0.04, "", 5])
        after = record(["Row", 1, 2, -3, 0.04, 5], percent=[4])
        for reading in (before, after):
            data = reading["automatic"]["payload"]
            data["values"].insert(0, [1, 2, -3, 0.04])
            data["percent"].insert(0, [False, False, False, True])
        changes = placement.paired(case, before, after)
        self.assertEqual([changes[k] for k in ("targets", "gained", "prior", "fresh")], [5, 5, 1, 4])
        self.assertEqual(placement.paired(case, after, before)["dropped"], 4)

    def test_partial_conversion_or_missing_flags_rejected(self):
        for bad in [{}, dict(automatic={}), record([3], flags=[1]),
                    dict(automatic=dict(payload=dict(values=[[3]], percent=[[False]]))),
                    dict(automatic=dict(payload=dict(values=[[3]], percent=[[]]), orange=[]))]:
            with self.assertRaises(ValueError):
                placement.paired(ref("3"), bad, record([3]))

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base, self.candidate = [Path(tmp.name) / p for p in ("base", "candidate")]

    def archive(self, root, group, values, source="report"):
        path = root / (group + "-test")
        (path / "images").mkdir(parents=True)
        (path / "outputs").mkdir()
        content = group.encode()
        digest = hashlib.sha256(content).hexdigest()
        (path / "images/a.png").write_bytes(content)
        (path / "images.json").write_text(json.dumps({"a.png": digest}))
        (path / "references.json").write_text(json.dumps({"a": dict(ref("1", "2"), source=source)}))
        reading = dict(record(values), run="one", image="a.png", sha256=digest, readSeconds=1)
        (path / "outputs/a.json").write_text(json.dumps(reading))
        (path / "scores.json").write_text(json.dumps(independent.score(path)))
        return path

    def test_groups_never_lend_values_to_each_other(self):
        for group, a, b in [("a", [1, 2], ["", ""]), ("b", ["", ""], [1, 2])]:
            self.archive(self.base, group, a)
            self.archive(self.candidate, group, b)
        with redirect_stdout(StringIO()) as output:
            placement.main([str(self.base), str(self.candidate)])
        self.assertIn("| Total | 2 | 4 | 2 | 2 | 0 | 2 | 0 | 0 | 2 | 2 |", output.getvalue())
        self.assertIn("| Total | 4 | 0 | 2 | 2 |", output.getvalue())

    def test_rejects_missing_groups_changed_refs_and_incomplete_pairs(self):
        self.archive(self.base, "one", [1, 2])
        with self.assertRaisesRegex(ValueError, "groups"):
            placement.summarize(self.base, self.candidate)
        path = self.archive(self.candidate, "one", [1, 2], source="different")
        with self.assertRaisesRegex(ValueError, "references"):
            placement.summarize(self.base, self.candidate)
        (path / "outputs/a.json").unlink()
        with self.assertRaisesRegex(ValueError, "missing or surplus"):
            placement.summarize(self.base, self.candidate)


if __name__ == "__main__":
    unittest.main()
