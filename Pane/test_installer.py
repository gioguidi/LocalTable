"""No real user profile, login items, certificates or networking. Run with /usr/bin/python3 -I -B."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import installer as app


class MockMac:
    def __init__(self):
        self.running = False
        self.trusted = False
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

    def validate(self, root):
        assert (root / "bin/LocalTableOCR").is_file()

    def validate_identity(self, root):
        assert (root / "localhost.key").read_text() == "private"

    def create(self, root):
        self.events.append("create")
        (root / "localhost.pem").write_text("synthetic")
        (root / "localhost.key").write_text("private")
        (root / "token").write_text("1" * 64)

    def trust(self, cert):
        self.events.append("trust")
        self.trusted = True

    def untrust(self, cert):
        assert cert.read_text() == "synthetic"
        self.events.append("untrust")
        self.trusted = False

    def verify(self, root):
        assert self.trusted and self.running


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
        (r.root / "third-vendor/.ready").touch()
        (r.root / "token").write_text("b" * 64)
        app.configure.configure(r.root)
        (r.root / r.wef.name).write_text("old manifest")
        for d in r.descriptors:
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_bytes((r.root / d.name).read_bytes())
        self.mac.trusted = self.mac.running = True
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

    def test_upgrade_preserves_private_identity_optional_reader_and_other_addins(self):
        self.legacy()
        r = self.reg
        other = r.wef.with_name("Unrelated.xml")
        other.write_text("private")
        self.install()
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
        with patch.object(app.ssl,"PEM_cert_to_DER_cert",return_value=b"data"):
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


if __name__ == "__main__":
    unittest.main()
