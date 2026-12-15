"""No real user profile, login items, certificates or networking. Run with python3.13 -I -B -S."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import installer as app
import third_integrity


class MockMac:
    def __init__(self):
        self.running = False
        self.trusted = set()
        self.expired = set()
        self.generation = 0
        self.events = []
        self.fail_start = False

    def loaded(self):
        return self.running

    def busy(self):
        return False

    def stop(self):
        self.events.append("stop")
        self.running = False

    def start(self, agent):
        self.events.append("start")
        assert Path(plistlib.loads(agent.read_bytes())["WorkingDirectory"]).is_dir()
        if self.fail_start:
            self.fail_start = False
            raise OSError("interrupted launch")
        self.running = True

    def validate_stage(self, stage):
        assert (stage / "server.py").is_file()

    def validate(self, root):
        assert (root / "bin/LocalTableOCR").is_file()

    def migrate_reader(self, previous, root, offline):
        shutil.copytree(previous / "third-vendor", root / "third-vendor")

    def needs_certificate(self, root):
        cert = root / "localhost.pem"
        key = root / "localhost.key"
        return (not cert.is_file() or not cert.read_text().startswith("synthetic")
                or app.digest(cert) in self.expired or not key.is_file() or key.read_text() != "private")

    def validate_identity(self, root):
        assert not self.needs_certificate(root)
        return app.digest(root / "localhost.pem").upper()

    def create(self, root):
        self.events.append("create")
        self.generation += 1
        (root / "localhost.pem").write_text(f"synthetic-{self.generation}")
        (root / "localhost.key").write_text("private")
        (root / "token").write_text("1" * 64)

    def trust(self, cert):
        self.events.append("trust")
        self.trusted.add(app.digest(cert).upper())

    def untrust(self, cert):
        self.events.append("untrust")
        self.trusted.discard(app.saved_hash(cert.parent) or (app.digest(cert) or "").upper())

    def ready(self, root):
        assert self.running and app.digest(root / "localhost.pem").upper() in self.trusted
        self.events.append("ready")

    def verify(self, root):
        assert self.trusted and self.running
        self.events.append("verify")


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.stdout = redirect_stdout(io.StringIO())
        self.stdout.__enter__()
        self.addCleanup(self.stdout.__exit__, None, None, None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        source = Path(self.tmp.name)
        home = source / "home with spaces"
        self.mac = MockMac()
        self.reg = r = app.Registration(home, source, self.mac)
        # Fail hard if any mocked path accidentally reaches system commands.
        self.guard = patch.object(app.subprocess, "run", side_effect=AssertionError("real subprocess"))
        self.guard.start()
        self.addCleanup(self.guard.stop)
        (r.stage / "public/office").mkdir(parents=True)
        (r.stage / "public/office/index.js").write_text("test")
        (r.stage / "bin").mkdir()
        (r.stage / "bin/LocalTableOCR").touch(mode=0o700)
        (r.stage / "server.py").write_text("new")

    def install(self):
        with self.reg.locked():
            self.reg.install()

    def remove(self):
        with self.reg.locked():
            self.reg.remove()

    def legacy(self):
        r = self.reg
        r.root.mkdir(parents=True)
        self.mac.create(r.root)
        (r.root / app.MARKER).touch()
        (r.root / "server.py").write_text("old")
        (r.root / "third-vendor").mkdir()
        (r.root / "third-vendor/.version").write_text(third_integrity.LEGACY_VERSION)
        (r.root / "third-vendor/.ready").touch()
        (r.root / "token").write_text("b" * 64)
        app.configure.configure(r.root)
        (r.root / r.wef.name).write_text("old manifest")
        for d in r.descriptors:
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_bytes((r.root / d.name).read_bytes())
        self.mac.trust(r.root / "localhost.pem")
        self.mac.running = True
        self.mac.events.clear()

    def test_new_install_and_remove(self):
        r = self.reg
        self.install()
        self.assertFalse(r.work.exists())
        self.assertEqual(plistlib.loads(r.agent.read_bytes())["WorkingDirectory"], str(r.root.resolve()))
        self.assertTrue(self.mac.trusted and self.mac.running)
        self.remove()
        self.assertFalse(self.mac.trusted or self.mac.running)
        self.assertFalse(any(p.exists() for p in (r.agent,r.wef,r.root)))
        self.assertEqual(len(list((r.home/".Trash").glob("*/support/token"))),1)
        self.remove()

    def run_cli(self, *args):
        with (patch.object(app.os, "umask"), patch.object(app.sys, "argv", ["installer.py", *args]),
              patch.object(app, "HERE", self.reg.source / "Pane"),
              patch.object(Path, "home", return_value=self.reg.home),
              patch.object(app, "Mac", return_value=self.mac),
              patch.object(app, "check_mac") as check,
              redirect_stdout(io.StringIO()) as output):
            app.main()
            check.assert_called_once_with(self.reg.home)
            return output.getvalue()

    def test_read_only_preflight_and_phased_setup_use_the_same_checks(self):
        r = self.reg
        with patch.object(self.mac, "validate_stage", wraps=self.mac.validate_stage) as validation:
            message = self.run_cli("install", "--check")
            self.assertIn("Preflight passed", message)
            self.assertNotIn("LocalTable is ready", message)
            self.assertFalse(r.home.exists())
            self.assertEqual(self.mac.events, [])
            validation.assert_called_once_with(r.stage)
            message = self.run_cli("install")
            self.assertEqual(validation.call_count, 2)
        phases = [message.index(f"[{n}/4]") for n in range(1, 5)]
        self.assertEqual(phases, sorted(phases))
        self.assertIn("Home → Add-ins", message)
        self.assertTrue(self.mac.running)

    def test_preflight_never_recovers_or_migrates_an_existing_setup(self):
        self.legacy()
        r = self.reg
        identity = {name: app.digest(r.root / name) for name in app.IDENTITY}
        message = self.run_cli("install", "--check")
        self.assertIn("optional reader", message)
        self.assertNotIn((r.root / "token").read_text(), message)
        self.assertFalse(r.work.exists())
        r.work.mkdir(mode=0o700)
        r.journal.write_text("must stay untouched")
        with self.assertRaisesRegex(app.Problem, "pending"):
            self.run_cli("install", "--check")
        self.assertEqual(r.journal.read_text(), "must stay untouched")
        self.assertEqual(self.mac.events, [])
        self.assertTrue(self.mac.running)
        self.assertEqual(identity, {name: app.digest(r.root / name) for name in app.IDENTITY})

    def test_preflight_rejects_conflicts_and_missing_package_without_installing(self):
        for arguments in [("install", "--check"), ("install",)]:
            with (patch.object(self.mac, "busy", return_value=True),
                  self.assertRaisesRegex(app.Problem, "43827")):
                self.run_cli(*arguments)
        (self.reg.stage / "server.py").unlink()
        for arguments in [("install", "--check"), ("install",)]:
            with self.assertRaisesRegex(app.Problem, "Missing runtime"):
                self.run_cli(*arguments)
        self.assertEqual(self.mac.events, [])
        self.assertFalse(any(p.parent.exists() for p in self.reg.descriptors))

    def test_preflight_checks_the_existing_reader_even_when_disabled(self):
        self.legacy()
        vendor = self.reg.root / "third-vendor"
        (vendor / ".version").write_text(third_integrity.VERSION)
        (vendor / ".ready").unlink()
        with self.assertRaisesRegex(app.Problem, "verify the optional reader"):
            self.run_cli("install", "--check")
        with patch.object(third_integrity, "verify_payload") as verify:
            self.assertIn("disabled", self.run_cli("install", "--check"))
            verify.assert_called_once_with(vendor)
        self.assertEqual(self.mac.events, [])

    def test_check_option_cannot_be_combined_with_a_change(self):
        for arguments in [("remove", "--check"), ("install", "--offline", "--check"),
                          ("install", "--check", "--offline", ".")]:
            with self.assertRaisesRegex(app.Problem, "Expected install"):
                self.run_cli(*arguments)
        self.assertFalse(self.reg.home.exists())
        self.assertEqual(self.mac.events, [])

    def test_platform_check_explains_unsupported_systems_without_opening_excel(self):
        with (patch.object(app.os, "geteuid", return_value=501),
              patch.object(app.sys, "platform", "darwin"),
              patch.object(app.platform, "machine", return_value="arm64"),
              patch.object(app.platform, "mac_ver", return_value=("26.0", (), "")),
              patch.object(Path, "is_dir", return_value=False),
              redirect_stdout(io.StringIO()) as message):
            app.check_mac(self.reg.home)
            self.assertIn("desktop Excel", message.getvalue())
            with patch.object(app.os, "geteuid", return_value=0), self.assertRaisesRegex(app.Problem, "sudo"):
                app.check_mac(self.reg.home)
            with (patch.object(app.platform, "machine", return_value="x86_64"),
                  self.assertRaisesRegex(app.Problem, "Apple silicon")):
                app.check_mac(self.reg.home)
            with (patch.object(app.platform, "mac_ver", return_value=("15.7", (), "")),
                  self.assertRaisesRegex(app.Problem, "macOS 26")):
                app.check_mac(self.reg.home)
            with (patch.object(app.sys, "version_info", (3, 14)), self.assertRaisesRegex(app.Problem, "3.13")):
                app.check_mac(self.reg.home)

    def test_keychain_denial_explains_how_to_retry(self):
        with (patch.object(app.subprocess, "run", side_effect=[
                subprocess.CompletedProcess([], 1), subprocess.CalledProcessError(1, [])]),
              self.assertRaisesRegex(app.Problem, "approve only LocalTable on localhost")):
            app.Mac(self.reg.home).trust(self.reg.root / "localhost.pem")

    def test_upgrade_preserves_private_identity_optional_reader_and_other_addins(self):
        self.legacy()
        r = self.reg
        (r.root / "server.py").chmod(0o444)
        (r.root / app.FALLBACK).write_bytes(b"original fallback")
        (r.root / "obsolete.py").touch()
        (r.root / "ocr-vendor").mkdir()
        (r.root / "ocr-vendor/stale.so").touch()
        (r.root / "ocr-vendor").chmod(0o555)
        (r.stage / "ocr-vendor").mkdir()
        (r.stage / "ocr-vendor/current.so").touch()
        (r.stage / "ocr-vendor").chmod(0o555)
        other = r.wef.with_name("Unrelated.xml")
        other.write_text("private")
        self.install()
        (r.stage / "ocr-vendor").chmod(0o755)
        self.assertEqual((r.root / app.FALLBACK).read_bytes(), b"original fallback")
        self.assertFalse((r.root / "obsolete.py").exists())
        self.assertFalse((r.root / "ocr-vendor/stale.so").exists())
        self.assertTrue((r.root / "ocr-vendor/current.so").is_file())
        self.assertEqual((r.root/"server.py").read_text(),"new")
        self.assertEqual((r.root/"token").read_text(),"b"*64)
        self.assertTrue((r.root/"third-vendor/.ready").is_file())
        self.assertNotIn("create", self.mac.events)
        self.assertEqual(r.wef.read_bytes(),(r.root/r.wef.name).read_bytes())
        self.remove()
        self.assertEqual(other.read_text(),"private")

    def test_lock_rejects_competing_calls(self):
        with self.reg.locked():
            for _ in range(2):
                with self.assertRaisesRegex(app.Problem, "Another LocalTable"):
                    self.install()
            self.assertTrue(self.reg.work.exists())
            with self.assertRaisesRegex(app.Problem, "Another LocalTable"), app.setup_lock(self.reg.home):
                self.fail("reader setup acquired the install lock")
        with app.setup_lock(self.reg.home):
            with self.assertRaisesRegex(app.Problem, "Another LocalTable"):
                self.remove()
        self.assertFalse(self.reg.work.exists())

    def test_failed_bootstrap_restores_old_agent_and_files(self):
        self.legacy()
        self.mac.fail_start = True
        with self.assertRaises(OSError):
            self.install()
        self.assertTrue(self.mac.running and self.mac.trusted)
        self.assertEqual(self.reg.wef.read_text(),"old manifest")
        self.assertEqual((self.reg.root/"server.py").read_text(),"old")
        self.assertFalse(self.reg.work.exists())
        self.install()

    def test_integrity_failure_and_reader_migration_failure_leave_the_live_profile_alone(self):
        self.legacy()
        r = self.reg
        r.offline = r.source / "offline inputs"
        with patch.object(self.mac, "validate_stage", side_effect=ValueError("bad release")):
            with self.assertRaisesRegex(ValueError, "bad release"):
                self.install()
        self.assertFalse(r.work.exists())
        with patch.object(self.mac, "migrate_reader", side_effect=app.Problem("bad model")) as migration:
            with self.assertRaisesRegex(app.Problem, "bad model"):
                self.install()
            migration.assert_called_once_with(r.root, r.new, r.offline)
        self.assertTrue(self.mac.running and self.mac.trusted)
        self.assertFalse(r.work.exists())
        self.assertEqual(self.mac.events, [])
        self.assertEqual((r.root / "server.py").read_text(), "old")
        self.assertTrue((r.root / "third-vendor/.ready").exists())

    def test_private_files_cannot_be_staged(self):
        for name in (app.FINGERPRINT, app.FALLBACK, self.reg.agent.name, self.reg.wef.name, "token"):
            staged = self.reg.stage / name
            staged.touch()
            with self.assertRaisesRegex(app.Problem, "private identity"):
                self.install()
            staged.unlink()
        self.assertFalse(self.reg.root.exists())
        self.assertEqual(self.mac.events, [])

    def test_bootstrapped_but_unhealthy_helper_is_rolled_back_before_the_sample(self):
        self.legacy()
        r = self.reg
        initial = set(self.mac.trusted)
        self.mac.expired.add(app.digest(r.root / "localhost.pem"))

        def not_ready(root):
            self.assertTrue(self.mac.running and r.old.exists() and r.journal.exists())
            self.assertEqual((root / "server.py").read_text(), "new")
            self.assertEqual(len(self.mac.trusted), 2)
            raise app.Problem("not responding")

        with patch.object(self.mac, "ready", not_ready), self.assertRaisesRegex(app.Problem, "not responding"):
            self.install()
        self.assertNotIn("verify", self.mac.events)
        self.assertTrue(self.mac.running)
        self.assertEqual(self.mac.trusted, initial)
        self.assertEqual((r.root / "server.py").read_text(), "old")
        self.assertEqual(r.wef.read_text(), "old manifest")
        self.assertFalse(r.work.exists())

    def test_fresh_failed_readiness_reverts_files_and_trust(self):
        with patch.object(self.mac, "ready", side_effect=KeyboardInterrupt()), self.assertRaises(KeyboardInterrupt):
            self.install()
        self.assertFalse(self.mac.running or self.mac.trusted)
        self.assertFalse(any(p.exists() for p in (self.reg.root, *self.reg.descriptors, self.reg.work)))

    def test_expiring_certificate_rotates_only_after_readiness_and_preserves_token(self):
        self.legacy()
        r = self.reg
        cert = r.root / "localhost.pem"
        old = app.digest(cert)
        self.mac.expired.add(old)
        self.install()
        self.assertNotEqual(app.digest(cert), old)
        self.assertEqual(self.mac.trusted, {app.digest(cert).upper()})
        self.assertLess(self.mac.events.index("ready"), self.mac.events.index("untrust"))
        self.assertLess(self.mac.events.index("untrust"), self.mac.events.index("verify"))
        self.assertEqual(app.saved_hash(r.root), app.digest(cert).upper())
        self.assertEqual((r.root / "token").read_text(), "b" * 64)
        self.mac.events.clear()
        self.install()
        self.assertNotIn("create", self.mac.events)
        self.assertNotIn("untrust", self.mac.events)

    def test_missing_pem_and_damaged_key_are_repaired_without_changing_token(self):
        self.install()
        r = self.reg
        for name in ("localhost.pem", "localhost.key"):
            old = app.saved_hash(r.root)
            (r.root / name).unlink()
            self.install()
            self.assertNotEqual(app.saved_hash(r.root), old)
            self.assertEqual(self.mac.trusted, {app.saved_hash(r.root)})
            self.assertEqual((r.root / "token").read_text(), "1" * 64)

    def test_interrupted_retirement_is_resumed_without_rolling_back_the_healthy_helper(self):
        self.legacy()
        r = self.reg
        self.mac.expired.add(app.digest(r.root / "localhost.pem"))
        with patch.object(self.mac, "untrust", side_effect=KeyboardInterrupt()), self.assertRaises(KeyboardInterrupt):
            self.install()
        self.assertTrue(self.mac.running and r.old.exists() and r.journal.exists())
        self.assertEqual(len(self.mac.trusted), 2)
        self.mac.events.clear()
        with r.locked():
            self.assertEqual((r.root / "server.py").read_text(), "new")
            self.assertEqual(self.mac.events, ["untrust"])
            self.assertEqual(self.mac.trusted, {app.saved_hash(r.root)})
            self.assertFalse(r.journal.exists() or r.old.exists())

    def test_failure_stopping_or_untrusting_keeps_previous_registration(self):
        self.legacy()
        r = self.reg
        for operation in ("stop", "untrust"):
            with patch.object(self.mac, operation, side_effect=OSError("busy")), self.assertRaises(OSError):
                self.remove()
            self.assertTrue(self.mac.running and self.mac.trusted)
            self.assertEqual(r.wef.read_text(), "old manifest")
            self.assertTrue(r.agent.is_file() and r.root.exists())
            self.assertEqual(list((r.home / ".Trash").iterdir()), [])
        self.remove()

    def test_retry_removal_after_interrupted_descriptor_move(self):
        self.legacy()
        r = self.reg
        rename = Path.rename
        def move(source, target):
            if source == r.wef:
                raise KeyboardInterrupt()
            return rename(source, target)
        with patch.object(Path, "rename", move), self.assertRaises(KeyboardInterrupt):
            self.remove()
        self.assertFalse(r.agent.exists() or self.mac.running)
        self.assertTrue(self.mac.trusted)
        self.assertTrue(r.wef.exists() and r.root.exists())
        self.remove()
        self.assertFalse(r.wef.exists() or r.root.exists() or self.mac.trusted)
        for name in (r.agent.name, r.wef.name, "support/token"):
            self.assertEqual(len(list((r.home / ".Trash").glob("*/" + name))), 1)

    def test_denied_excel_container_access_does_not_remove_trust_or_agent(self):
        self.legacy()
        r = self.reg
        rename = Path.rename
        def move(source, target):
            if source == r.wef:
                raise PermissionError("Excel container unavailable")
            return rename(source, target)
        with patch.object(Path, "rename", move), self.assertRaises(PermissionError):
            self.remove()
        self.assertTrue(self.mac.trusted and self.mac.running)
        self.assertNotIn("untrust", self.mac.events)
        self.assertEqual(r.agent.read_bytes(), (r.root / r.agent.name).read_bytes())
        self.assertEqual(r.wef.read_text(), "old manifest")
        self.assertFalse(any((r.home / ".Trash").iterdir()))
        self.remove()

    def test_fresh_failure_cleans_only_new_identity(self):
        self.mac.fail_start = True
        with self.assertRaises(OSError):
            self.install()
        self.assertFalse(self.mac.trusted or self.mac.running)
        self.assertFalse(any(p.exists() for p in (self.reg.root, *self.reg.descriptors)))
        self.install()

    def test_interrupted_publication_recovers_on_next_attempt(self):
        self.legacy()
        r = self.reg
        real = app.write_atomic
        def fail(path, data):
            if path == r.wef:
                raise KeyboardInterrupt()
            real(path, data)
        # Skip install()'s exception handler, as if setup was forcibly killed.
        with self.assertRaises(KeyboardInterrupt), r.locked(), patch.object(app, "write_atomic", fail):
            r.register()
        self.assertTrue(r.journal.exists())
        self.assertEqual((r.root/"server.py").read_text(),"new")
        with self.assertRaisesRegex(app.Problem, "interrupted"), app.setup_lock(r.home):
            self.fail("reader setup would bypass an interrupted install")
        self.assertTrue(r.journal.exists())
        with r.locked():
            self.assertTrue(self.mac.running)
            self.assertEqual((r.root/"server.py").read_text(),"old")
            self.assertEqual(r.wef.read_text(),"old manifest")
            self.assertFalse(r.journal.exists())
            r.install()
        self.assertTrue(self.mac.running)

    def test_unknown_registration_during_interruption_is_not_overwritten(self):
        self.legacy()
        r = self.reg
        self.mac.fail_start = True
        with self.assertRaises(OSError), r.locked():
            r.register()
        r.wef.write_text("someone else")
        for action in (self.install,self.remove):
            with self.assertRaisesRegex(app.Problem,"Recovery stopped"):
                action()
            self.assertEqual(r.wef.read_text(),"someone else")
            self.assertTrue(r.journal.is_file())

    def test_legacy_partial_key_or_token_creation(self):
        r = self.reg
        r.root.mkdir(parents=True)
        (r.root/app.MARKER).touch()
        (r.root/"localhost.key").write_text("partial")
        (r.root/"localhost.pem").write_text("-----BEGIN CERTIFICATE-----")
        self.install()
        self.remove()
        r.root.mkdir()
        (r.root/app.MARKER).touch()
        self.mac.create(r.root)
        (r.root/"token").unlink()
        self.install()
        self.assertRegex((r.root/"token").read_text(),"^[a-f0-9]{64}")

    def test_setup_cancelled_before_key_generation(self):
        r = self.reg
        with patch.object(self.mac, "create", side_effect=KeyboardInterrupt()), self.assertRaises(KeyboardInterrupt):
            self.install()
        self.assertFalse(r.root.exists() or r.work.exists())
        self.install()

    def test_example_interruption_after_commit_preserves_registration(self):
        r = self.reg
        with patch.object(self.mac,"verify",side_effect=KeyboardInterrupt()), self.assertRaisesRegex(app.Problem,"check"):
            self.install()
        self.assertTrue(r.wef.is_file() and r.agent.is_file())
        self.assertTrue(self.mac.running and self.mac.trusted)
        self.assertFalse(r.work.exists())

    def test_unrecognized_descriptor_and_links_refused(self):
        self.legacy()
        r = self.reg
        r.wef.write_text("other")
        for fn in (self.install,self.remove):
            with self.assertRaises(app.Problem):
                fn()
        r.wef.unlink()
        r.wef.symlink_to(r.root/r.wef.name)
        for fn in (self.install,self.remove):
            with self.assertRaises(app.Problem):
                fn()
        r.wef.unlink()
        (r.root/"third-vendor"/"link").symlink_to(r.home)
        for fn in (self.install,self.remove):
            with self.assertRaises(app.Problem):
                fn()
        self.assertEqual(self.mac.events,[])

    def test_restarts_a_rollback_interrupted_by_a_second_failure(self):
        self.legacy()
        r = self.reg
        with patch.object(self.mac, "start", side_effect=OSError("unavailable")):
            with self.assertRaises(OSError):
                self.install()
        self.assertTrue(r.journal.exists())
        self.assertEqual(r.wef.read_text(), "old manifest")
        self.assertFalse(self.mac.running)
        with r.locked():
            self.assertTrue(self.mac.running)
            self.assertFalse(r.journal.exists())
            self.assertEqual((r.root / "server.py").read_text(), "old")

    def test_foreign_launch_agent_refused(self):
        mac = app.Mac(self.reg.home)
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                [],0,stdout="  path = /different/account/other.plist\n")), self.assertRaises(app.Problem):
            mac.loaded()

    def test_keychain_lookup_failure_and_exact_match(self):
        mac = app.Mac(self.reg.home)
        cert = self.reg.home / "cert"
        cert.parent.mkdir()
        cert.write_text("-----BEGIN CERTIFICATE-----\nYWJj\n-----END CERTIFICATE-----\n")
        def response(code,body=b""):
            return subprocess.CompletedProcess([],code,stdout=body)
        with patch.object(subprocess,"run",return_value=response(1)), self.assertRaises(app.Problem):
            mac.untrust(cert)
        with patch.object(subprocess,"run",return_value=response(44)) as run:
            mac.untrust(cert)
            self.assertEqual(run.call_count,1)
        fingerprint = hashlib.sha256(b"abc").hexdigest().upper()
        with patch.object(subprocess,"run",side_effect=[response(0,fingerprint.encode()),response(0)]) as run:
            mac.untrust(cert)
            self.assertEqual(run.call_args.args[0][-2],fingerprint)

    def test_recovery_uses_saved_fingerprint_or_warns_without_deleting_by_name(self):
        mac = app.Mac(self.reg.home)
        root = self.reg.root
        root.mkdir(parents=True)
        cert = root / "localhost.pem"
        cert.write_text("truncated")
        with patch.object(app.subprocess, "run") as cmd, redirect_stderr(io.StringIO()) as warning:
            mac.untrust(cert)
            cmd.assert_not_called()
            self.assertIn("Keychain Access", warning.getvalue())
        expected = "B" * 64
        (root / app.FINGERPRINT).write_text(expected)
        cert.unlink()
        with patch.object(app.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, stdout=b"SHA-256 hash: " + expected.encode())) as cmd:
            mac.untrust(cert)
            self.assertEqual(cmd.call_args.args[0][-2], expected)
        with patch.object(app.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, stdout=b"SHA-256 hash: " + b"A" * 64)) as cmd:
            mac.untrust(cert)
            self.assertEqual(cmd.call_count, 1)

    def test_renewal_window_covers_thirty_days_and_rejects_mismatched_keys(self):
        root = self.reg.root
        root.mkdir(parents=True)
        mac = app.Mac(self.reg.home)
        (root / "localhost.pem").write_text("-----BEGIN CERTIFICATE-----\nYWJj\n-----END CERTIFICATE-----\n")
        (root / "localhost.key").touch()
        with patch.object(app.ssl, "SSLContext") as context, patch.object(app.subprocess, "run") as cmd:
            cmd.return_value.returncode = 0
            self.assertFalse(mac.needs_certificate(root))
            self.assertEqual(cmd.call_args.args[0][-2:], ["-checkend", "2592000"])
            cmd.return_value.returncode = 1
            self.assertTrue(mac.needs_certificate(root))
            cmd.reset_mock()
            context.return_value.load_cert_chain.side_effect = OSError("key mismatch")
            self.assertTrue(mac.needs_certificate(root))
            cmd.assert_not_called()

    def test_ready_child_uses_bounded_timeout_and_isolated_python(self):
        mac = app.Mac(self.reg.home)
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("child", 20)) as cmd:
            with self.assertRaisesRegex(app.Problem, "startup check"):
                mac.ready(self.reg.root)
            self.assertLessEqual(cmd.call_args.kwargs["timeout"], 20)
            self.assertEqual(cmd.call_args.args[0][-1], "--ready")
            self.assertEqual(cmd.call_args.args[0][1:4], ["-I", "-B", "-S"])


if __name__ == "__main__":
    unittest.main()
