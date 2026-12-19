"""Paired comparisons use identical evidence and retain failed reads."""
from collections import Counter
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
import independent


class CompareTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base, self.result = (Path(tmp.name) / name for name in ("base", "result"))
        self.cells = [["Year", "A", "B"], ["Sales", "(1,200)", "25%"], ["Units", "15", "—"], ["Cost", "17", "19"]]
        self.archive(self.base)

    def archive(self, root, auto=None, source="report"):
        work = root / "sample"
        (work / "images").mkdir(parents=True)
        (work / "outputs").mkdir()
        data = b"example"
        (work / "images/a.png").write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        ref = dict(source=source, headerRows=1, labelColumns=1, cells=self.cells)
        record = dict(run="one", image="a.png", sha256=digest, readSeconds=8, result={"error": "TimeoutExpired"})
        if auto:
            record.update(automatic=auto, readSeconds=3, result={"tables": [{"fallback": True}]})
        (work / "images.json").write_text(json.dumps({"a.png": digest}))
        (work / "references.json").write_text(json.dumps({"a": ref}))
        (work / "outputs/a.json").write_text(json.dumps(record))
        (work / "scores.json").write_text(json.dumps(independent.score(work)))
        return work

    def report(self):
        with redirect_stdout(StringIO()) as output:
            compare.main([str(self.base), str(self.result), "sample"])
        return output.getvalue()

    def test_signed_amounts_units_flags_extra_and_failed_reads(self):
        values = [self.cells[0], ["Sales", 1200, .25], ["Units", 15, 0], ["Cost", "17", ""]]
        self.archive(self.result, dict(payload={"values": values, "percent": [[False]*3]*4},
                                       writes=1, orange=[[1, 1], [2, 1]]))
        report = self.report()
        self.assertIn("| sample | 1 | 0/5 (0.0%) | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8.000/8.000/8.000 | 0 | 1 |", report)
        self.assertIn("| sample | 1 | 1/5 (20.0%) | 2 | 1 | 2 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 3.000/3.000/3.000 | 1 | 0 |", report)
        self.assertIn("| Total | 1 | +20.00 [n/a] | +0.00 [n/a] | +0.00 [n/a] | 1 |", report)

    def test_rejects_changed_references_and_stale_or_incomplete_runs(self):
        work = self.archive(self.result, source="another report")
        with self.assertRaisesRegex(ValueError, "references or images"):
            self.report()
        (work / "scores.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "scores differ"):
            self.report()
        (work / "outputs/a.json").unlink()
        with self.assertRaisesRegex(ValueError, "missing or surplus"):
            self.report()

    def test_only_pinned_reports_share_the_issuer(self):
        for url in compare.ATT_REPORTS:
            self.assertEqual(compare.cluster(url, "", False), ("AT&T", ""))
            for other in ("https://example.org/?ref=" + url, url + ".bak", url + "?download"):
                self.assertEqual(compare.cluster(other, "photo", False), (other, "photo"))
                self.assertEqual(compare.cluster(other, "photo", True), (other, ""))

    def test_group_by_document_and_repeat_by_collection(self):
        def pair(source, file, gained):
            return source, file, (Counter(amounts=2), Counter(typed=gained))
        pairs = [pair(compare.ATT_REPORTS[0], "", 1),
                 pair(compare.ATT_REPORTS[1], "", 0),
                 pair("collection", "a", 1), pair("collection", "b", 1)]
        with redirect_stdout(StringIO()) as output:
            compare.paired("Documents", pairs)
            compare.paired("Sources", pairs, source_only=True)
        # One issuer with 1/4 gain, plus 2/4 across two files. Pool targets
        # before division and never split the issuer across bootstrap units.
        self.assertIn("| Documents | 3 | +37.50 [+25.00, +50.00]", output.getvalue())
        self.assertIn("| Sources | 2 | +37.50 [+25.00, +50.00]", output.getvalue())


if __name__ == "__main__":
    unittest.main()
