"""The release gate uses read-only endpoints and doesn't expose private alert data."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "script"))
import security_check as check


class SecurityReviewTests(unittest.TestCase):
    def setUp(self):
        self.packages, actions = check.pins(check.ROOT)
        self.responses = {check.REPO + "/code-quality/setup": None}
        for (_, name, ver), commit in actions.items():
            self.responses[f"repos/{name}/commits/v{ver}"] = {"sha": commit}

    def run_review(self, *reviewed):
        with patch.object(check, "get", side_effect=lambda path, **params: self.responses.get(path, [])), \
                redirect_stdout(io.StringIO()) as output:
            result = check.audit(check.ROOT, reviewed)
        return result, output.getvalue()

    def test_rejects_excluded_modules_before_vendor_import(self):
        guard = check.ROOT / "Pane/ocr_vendor/check.py"
        for name in ("ImageMath.py", "_imagingmath.cpython-313-darwin.so"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                package = Path(directory) / "PIL"
                package.mkdir()
                (package / name).touch()
                result = subprocess.run([sys.executable, "-IBS", str(guard), directory],
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Unexpected Pillow math module", result.stderr)

    def test_coverage_and_unavailable_quality(self):
        blocked, report = self.run_review()
        self.assertFalse(blocked)
        self.assertIn("unavailable", report)
        for ecosystem, name, version in self.packages:
            self.assertIn(f"{ecosystem} {name}@{version}", report)

    def test_open_alert_requires_review_for_specific_commit(self):
        self.responses[check.REPO + "/code-scanning/alerts"] = [
            {"number": 10, "rule": {"id": "test"}, "most_recent_instance": {"commit_sha": "abc"}}]
        self.assertTrue(self.run_review()[0])
        self.assertTrue(self.run_review("10@def")[0])
        self.assertFalse(self.run_review("10@abc")[0])

    def test_secret_and_quality_findings_block_without_printing_details(self):
        for path in ("secret-scanning/alerts", "code-quality/findings"):
            self.responses[check.REPO + "/code-quality/setup"] = {"state": "configured"}
            self.responses[check.REPO + "/" + path] = [{"number": 2, "secret": "synthetic-data"}]
            blocked, text = self.run_review()
            self.assertTrue(blocked)
            self.assertNotIn("synthetic-data", text)
            self.responses.pop(check.REPO + "/" + path)

    def test_advisory_and_moved_tag(self):
        self.responses["advisories"] = [{"ghsa_id": "GHSA-example", "severity": "low"}]
        self.assertTrue(self.run_review()[0])
        for path in self.responses:
            if "/commits/" in path:
                self.responses[path] = {"sha": "different"}
        with self.assertRaises(ValueError):
            self.run_review()

    def test_only_the_reviewed_pillow_subset_gets_the_imagemath_disposition(self):
        item = {"ghsa_id":"GHSA-rr9w-vmjp-9cg9", "cve_id":"CVE-2026-137940", "severity":"medium"}
        duplicate = {"ghsa_id":"GHSA-fmhg-jj2c-g77v", "withdrawn_at":"2026-12-22", "severity":"medium"}
        pin = ("pip","pillow","13.0.0")
        for record in (item,duplicate):
            self.assertTrue(check.excluded_pillow_module(check.ROOT, pin, record))
            for other in (("pip","pillow","13.0.1"), ("pip","other","13.0.0")):
                self.assertFalse(check.excluded_pillow_module(check.ROOT, other, record))
        for change in (dict(item, severity="high"), dict(item, cve_id="other"),
                       dict(item, ghsa_id="other"), dict(duplicate, withdrawn_at=None)):
            self.assertFalse(check.excluded_pillow_module(check.ROOT, pin, change))
        with patch.object(Path, "read_bytes", return_value=b"changed extraction"):
            self.assertFalse(check.excluded_pillow_module(check.ROOT, pin, item))

    def test_read_only_and_pagination(self):
        pages = [[{"number": 1}], [{"number": 2}]]
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(pages))) as call:
            results = check.items("advisories", affects="@org/package@1.2.3")
        args = call.call_args.args[0]
        self.assertEqual(args[args.index("--method") + 1], "GET")
        self.assertIn("--paginate", args)
        self.assertIn("--raw-field", args)
        self.assertEqual([x["number"] for x in results], [1, 2])

    def test_empty_or_failed_query_never_passes_as_zero(self):
        for rc, payload in [(1, b""), (0, b"[]"), (0, b"null"), (0, b"[{}]")]:
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], rc, payload, b"")), \
                    self.assertRaises(ValueError):
                check.items("advisories")


if __name__ == "__main__":
    unittest.main()
