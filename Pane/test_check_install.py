"""Exercise cold-start checks without a certificate, model load, or network."""
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_install
from check_install import sample, Busy


class PreparationTests(unittest.TestCase):
    def run_case(self, results, budget=60):
        self.calls = []
        self.seconds = 0
        outcomes = iter(results)
        def request(path, body):
            self.calls.append(path)
            self.assertEqual(body, b"example" if path == "/api/read" else b"")
            value = next(outcomes)
            if isinstance(value, Exception):
                raise value
            return json.dumps(value)
        def pause(seconds):
            self.seconds += seconds
        return sample(request,b"example",budget,clock=lambda: self.seconds,pause=pause)

    def test_warm(self):
        self.assertEqual(self.run_case([{"tables":[{"ok":1}]}]),{"ok":1})
        self.assertEqual(self.calls,["/api/read"])

    def test_only_one_retry(self):
        result = self.run_case([{"tables":[{"fallback":True}]}, Busy(), {"preparing":True},
                                {"preparing":False}, {"tables":[{"ok":1}]}])
        self.assertEqual(result,{"ok":1})
        self.assertEqual(self.calls,["/api/read"]+["/api/status"]*3+["/api/read"])

    def test_deadline(self):
        with self.assertRaisesRegex(ValueError,"localtable check"):
            self.run_case([Busy(), {"preparing":True}, {"preparing":True}],budget=5)
        self.assertEqual(self.seconds,5)
        self.assertEqual(self.calls.count("/api/read"),1)

    def test_bad_retry(self):
        with self.assertRaisesRegex(ValueError,"Apple Vision"):
            self.run_case([{"tables":[]},{"preparing":False},{"error":"not ready"}])
        self.assertEqual(self.calls.count("/api/read"),2)


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.page = b'<title>LocalTable</title><footer><small id="version">LocalTable v1.5.0</small></footer>'
        self.files = {"/example.png": b"example", "/fake/taskpane.html?source=file": self.page}
        public = self.root / "public"
        public.mkdir()
        (public / "taskpane.html").write_bytes(self.page)
        for name in check_install.ASSETS:
            path = public / name
            path.parent.mkdir(parents=True, exist_ok=True)
            self.files["/" + name] = name.encode()
            path.write_bytes(name.encode())
        self.calls = []
        self.preparing = True
        self.converted = ["Milan", 1250, 750, 0.4]
        self.integrity = self.start(patch("integrity.verify_installed"))
        self.registration = self.start(patch("registration.verify", return_value="1.5.0"))
        self.helper = self.start(patch("check_install.Helper")).return_value
        self.helper.token = "fake"
        self.helper.request.side_effect = self.request

    def start(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def request(self, path, body=None):
        self.calls.append(path)
        if path == "/api/status":
            self.assertEqual(body, b"")
            return json.dumps({"preparing": self.preparing})
        if path == "/api/read":
            self.assertEqual(body, b"example")
            cells = [["Milan", "1250", "750", "40%"]] * 5
            return json.dumps({"tables": [{"cells": cells, "checks": cells, "decisions": [],
                                           "checkStatus": "complete"}]})
        if path == "/api/convert":
            self.assertEqual(json.loads(body)["cells"][1], ["Milan", "1250", "750", "40%"])
            return json.dumps({"values": [[], self.converted], "percent": [[], [True]], "reports": [{}]})
        return self.files[path]

    def test_precommit_check_handles_cold_vision_without_a_read(self):
        check_install.check(self.root, "--ready")
        self.registration.assert_called_once()
        self.assertEqual(self.calls[-2:], ["/api/status", "/api/convert"])
        self.assertNotIn("/api/read", self.calls)
        self.assertNotIn("/api/clipboard", self.calls)

    def test_full_check_reports_actionable_diagnosis_without_repair_or_ocr_retry(self):
        import installer
        with (patch.object(check_install, "check", side_effect=ValueError("registration failed")) as check,
              patch.object(Path, "home", return_value=self.root),
              patch.object(installer, "check_mac"),
              patch.object(installer.Registration, "diagnose",
                           side_effect=installer.Problem("Use localtable repair")) as diagnostics):
            root = self.root / "Library/Application Support/LocalTable"
            self.assertEqual(check_install.run_check(root), "Use localtable repair")
            check.assert_called_once_with(root, None)
            diagnostics.assert_called_once_with(probe=False)
            for mode in ("--ready", "--sample"):
                self.assertEqual(check_install.run_check(root, mode), "registration failed")
            self.assertEqual(check_install.run_check(self.root), "registration failed")
            check.side_effect = Busy()
            self.assertIn("LocalTable is busy", check_install.run_check(root))
            self.assertEqual(diagnostics.call_count, 1)

    def test_document_script_is_verified(self):
        self.files["/document.js"] = b"stale"
        with self.assertRaisesRegex(ValueError, "scripts"):
            check_install.check(self.root, "--ready")

    def test_footer_must_match_excel_registration(self):
        self.registration.return_value = "1.6.1"
        with self.assertRaisesRegex(ValueError, "sidebar page"):
            check_install.check(self.root, "--ready")

    def test_probe_rejects_unexpected_responses(self):
        self.preparing = None
        with self.assertRaisesRegex(ValueError, "startup status"):
            check_install.check(self.root, "--ready")
        self.preparing = False
        self.converted[1] = "1250"
        with self.assertRaisesRegex(ValueError, "number conversion"):
            check_install.check(self.root, "--ready")
        self.files["/excel.js"] = b"previous release"
        with self.assertRaisesRegex(ValueError, "scripts"):
            check_install.check(self.root, "--ready")
        self.files["/fake/taskpane.html?source=file"] += b"old"
        with self.assertRaisesRegex(ValueError, "sidebar page"):
            check_install.check(self.root, "--ready")

    def test_postcommit_sample_only_and_full_check(self):
        check_install.check(self.root, "--sample")
        self.registration.assert_not_called()
        self.assertEqual(self.calls, ["/example.png", "/api/read", "/api/convert"])
        self.calls.clear()
        check_install.check(self.root)
        self.registration.assert_called_once()
        self.integrity.assert_called_once_with(self.root, check_install.HERE.parent / "dist/pane/stage")
        self.assertEqual(self.calls.count("/api/read"), 1)
        self.assertEqual(self.calls.count("/api/convert"), 2)

    def test_full_check_stops_before_requesting_modified_runtime(self):
        self.integrity.side_effect = ValueError("changed release")
        with self.assertRaisesRegex(ValueError, "changed release"):
            check_install.check(self.root)
        self.assertFalse(self.calls)

    def test_full_check_rejects_modified_optional_files_before_helper_sample(self):
        import third_integrity
        vendor = self.root / "third-vendor"
        vendor.mkdir()
        (vendor / ".version").write_text(third_integrity.VERSION)
        (vendor / ".ready").touch()
        (vendor / "model.onnx").write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "optional PP-OCRv5 reader failed integrity"):
            check_install.check(self.root)
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
