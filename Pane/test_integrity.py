"""Exercise the stage receipt and installed copy without reading a user profile."""
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import integrity


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.stage = Path(folder.name)/"stage"
        self.installed = Path(folder.name)/"registered"
        for name in integrity.ESSENTIAL:
            file = self.stage/name
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text(name)
        (self.stage/"bin/LocalTableOCR").chmod(0o700)
        integrity.create_manifest(self.stage)
        shutil.copytree(self.stage,self.installed)

    def test_registered_and_distinct(self):
        (self.installed/"token").write_text("test")
        (self.installed/"third-vendor").mkdir()
        integrity.verify_installed(self.installed,self.stage)
        (self.installed/"server.py").write_text("older")
        with self.assertRaises(ValueError):
            integrity.verify_installed(self.installed,self.stage)

    def test_footer_uses_the_registered_build_without_a_version_request(self):
        page = integrity.pane_html()
        footer = page.split(b"<footer>")[1].split(b"</footer>")[0]
        self.assertIn(b"LocalTable v" + integrity.VERSION.removesuffix(".0").encode(), footer)
        self.assertNotIn(b"@VERSION@", page)
        staged = Path(__file__).resolve().parents[1] / "dist/pane/stage/public/taskpane.html"
        self.assertEqual(staged.read_bytes(), page)

    def test_source_build_without_layout_model(self):
        files = integrity.verify_runtime(self.stage)["files"]
        self.assertNotIn(integrity.LAYOUT_NAME, files)
        self.assertNotIn(integrity.LAYOUT_LICENSE, files)
        integrity.verify_installed(self.installed, self.stage)

    def test_layout_model_and_license_are_pinned_before_packaging_and_after_install(self):
        model = self.stage / integrity.LAYOUT_NAME
        license_file = self.stage / integrity.LAYOUT_LICENSE
        license_file.parent.mkdir(parents=True, exist_ok=True)
        (self.stage / integrity.MANIFEST).unlink()
        model.write_bytes(b"offline model fixture")
        with self.assertRaisesRegex(ValueError, "structure model"):
            integrity.create_manifest(self.stage)
        digest = hashlib.sha256(model.read_bytes()).hexdigest()
        with patch.object(integrity, "LAYOUT_SHA256", digest):
            with self.assertRaisesRegex(ValueError, "structure license"):
                integrity.create_manifest(self.stage)
            shutil.copyfile(Path(__file__).resolve().parents[1] / "Tests/StructureModel/LICENSE.txt", license_file)
            integrity.create_manifest(self.stage)
            shutil.copytree(self.stage, self.installed, dirs_exist_ok=True)
            integrity.verify_installed(self.installed, self.stage)
            (self.installed / integrity.LAYOUT_NAME).write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "structure model"):
                integrity.verify_installed(self.installed, self.stage)
            license_file.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "structure license"):
                integrity.verify_runtime(self.stage)
            model.unlink()
            model.symlink_to(self.installed / integrity.LAYOUT_NAME)
            with self.assertRaisesRegex(ValueError, "link"):
                integrity.verify_runtime(self.stage)

    def test_unknown_module_and_mismatch(self):
        (self.installed/"obsolete.py").touch()
        with self.assertRaises(ValueError):
            integrity.verify_installed(self.installed,self.stage)
        (self.stage/"server.py").write_text("drift")
        with self.assertRaises(ValueError):
            integrity.verify_runtime(self.stage)

    def test_identity_and_links_rejected(self):
        (self.stage/"token").write_text("test")
        with self.assertRaises(ValueError):
            integrity.verify_runtime(self.stage)
        (self.stage/"token").unlink()
        (self.stage/"public/other").symlink_to(self.installed/"server.py")
        with self.assertRaises(ValueError):
            integrity.verify_runtime(self.stage)

    def test_only_static_assets_are_served(self):
        import server
        self.assertEqual(set(server.PUBLIC_ASSETS), {"/" + name for name in integrity.PUBLIC})
        for path, parts in server.PUBLIC_ASSETS.items():
            self.assertEqual(path, "/" + "/".join(parts))
            self.assertIn("public" + path, integrity.ESSENTIAL)

    def test_private_registration_and_caches_never_enter_the_package(self):
        for name in ("ocr-vendor/lib/LocalTable.xml", "ocr-vendor/lib/token",
                     "ocr-vendor/__pycache__/scratch", "public/unlisted.js"):
            with self.subTest(path=name):
                file = self.stage / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("private")
                with self.assertRaises(ValueError):
                    integrity._inventory(self.stage)
                file.unlink()
                if file.parent.name == "__pycache__":
                    file.parent.rmdir()

    def test_missing_import_cannot_be_packaged(self):
        (self.stage / "finance_amounts.py").unlink()
        (self.stage / integrity.MANIFEST).unlink()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            integrity.create_manifest(self.stage)

    def test_receipt_and_binary_required(self):
        (self.installed/integrity.MANIFEST).write_text("{}")
        with self.assertRaises(ValueError):
            integrity.verify_installed(self.installed,self.stage)
        (self.stage/"bin/LocalTableOCR").chmod(0o600)
        with self.assertRaises(ValueError):
            integrity.verify_runtime(self.stage)


if __name__=="__main__":
    unittest.main()
