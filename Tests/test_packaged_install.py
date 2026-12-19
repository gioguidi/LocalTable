"""Exercise dist/LocalTable-Mac.zip after staging and running Pane/package.py.

Only the unpacked release is available to setup. The profile, TLS key, and token
are disposable. No trust settings, login items, Excel files, or ports are used.
"""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def unpack(folder):
    """Restore the ZIP's Unix modes, including the executable bits."""
    with ZipFile(ROOT / "dist/LocalTable-Mac.zip") as archive:
        for item in archive.infolist():
            path = Path(item.filename)
            mode = item.external_attr >> 16
            if (not path.is_relative_to("LocalTable") or ".." in path.parts
                    or not stat.S_ISREG(mode) or (folder / path).exists()):
                raise ValueError("Unexpected installer archive entry")
            archive.extract(item, folder)
            (folder / path).chmod(mode & 0o777)
    return folder / "LocalTable"


def simulated_mac(app, home):
    class Host(app.Mac):
        running = False
        trusted = None
        fail_ready = False
        verified = 0

        def loaded(self):
            return self.running

        def busy(self):
            return False

        def start(self, agent):
            assert not self.running and agent == self.agent and agent.is_file()
            self.running = True

        def stop(self):
            assert self.running
            self.running = False

        def trust(self, cert):
            self.trusted = cert.read_bytes()

        def untrust(self, cert):
            assert self.trusted == cert.read_bytes()
            self.trusted = None

        def ready(self, root):
            assert self.running and self.trusted == (root / "localhost.pem").read_bytes()
            if self.fail_ready:
                self.fail_ready = False
                raise app.Problem("Simulated startup failure")

        def verify(self, root):
            assert self.running and self.trusted == (root / "localhost.pem").read_bytes()
            self.verified += 1

    return Host(home)


class PackagedInstallTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        temp = Path(self.enterContext(TemporaryDirectory(prefix="LocalTable test "))).resolve()
        home = temp / "Test User"
        home.mkdir()
        self.enterContext(patch.dict(os.environ, HOME=str(home), LOCALTABLE_PYTHON=sys.executable))
        source = unpack(temp)
        for name in ("Install Sidebar.command", "Remove Sidebar.command"):
            self.assertTrue(os.access(source / name, os.X_OK))
            subprocess.run(["/bin/bash", "-n", name], cwd=source, check=True)
        subprocess.run(["/bin/bash", "-ec", 'source Pane/python.sh; test "$PYTHON" = "$LOCALTABLE_PYTHON"'],
                       cwd=source, check=True)
        pane = source / "Pane"
        self.enterContext(patch.object(sys, "path", [str(pane), *sys.path]))
        self.enterContext(patch.dict(sys.modules))
        for name in ("installer", "configure", "integrity", "setup_third_reader"):
            sys.modules.pop(name, None)
        import installer
        self.assertEqual(installer.HERE, pane)
        self.assertEqual(installer.configure.TEMPLATE.parent, pane)
        self.app = installer
        self.mac = simulated_mac(installer, home)
        self.reg = installer.Registration(home, source, self.mac)

        # Allow the real certificate generator (verification against its own
        # explicit anchor), expiry check, local reader check, and Swift conversion.
        run = subprocess.run

        def offline(args, **kwargs):
            program = Path(args[0])
            reader_test = (list(args[:-1]) == [sys.executable, "-I", "-B", "-S",
                                               str(self.reg.new / "third_reader.py"), "--self-test"]
                           and Path(args[-1]).is_relative_to(self.reg.new))
            if not (reader_test or program in (pane / "new_certificate.sh", Path("/usr/bin/openssl"))
                    or (program == Path(sys.executable) and args[-1] == "--self-test")
                    or (program == self.reg.root / "bin/LocalTableOCR" and args[1:] == ["convert"])):
                raise AssertionError(f"Unexpected setup subprocess: {program.name}")
            return run(args, **kwargs)

        self.enterContext(patch.object(subprocess, "run", offline))

    def install(self):
        with self.reg.locked():
            self.reg.install()

    def assert_registered(self):
        r = self.reg
        self.assertTrue(self.mac.running)
        self.assertTrue(self.mac.trusted == (r.root / "localhost.pem").read_bytes())
        self.assertFalse(r.work.exists())
        desc = plistlib.loads(r.agent.read_bytes())
        self.assertEqual(desc["WorkingDirectory"], str(r.root))
        self.assertEqual(desc["ProgramArguments"],
                         [sys.executable, "-I", "-B", "-S", str(r.root / "server.py")])
        token = (r.root / "token").read_bytes().strip()
        self.assertTrue(re.fullmatch(b"[a-f0-9]{64}", token))
        self.assertTrue(r.wef.read_bytes() == self.app.configure.TEMPLATE.read_bytes().replace(b"@TOKEN@", token))
        for path in r.descriptors:
            self.assertTrue(path.read_bytes() == (r.root / path.name).read_bytes())
        for name in self.app.IDENTITY:
            self.assertEqual(stat.S_IMODE((r.root / name).stat().st_mode), 0o600)
        result = subprocess.run([r.root / "bin/LocalTableOCR", "convert"], check=True,
                                input=b'{"cells":[["Item","Value","Rate"],["A","1,250","4%"]],"numbers":"us"}',
                                capture_output=True, timeout=15)
        self.assertEqual(json.loads(result.stdout)["values"][1], ["A", 1250, .04])

    def test_changed_package_stops_before_registration(self):
        r = self.reg
        (r.stage / "server.py").write_bytes(b"# unexpected change")
        with self.assertRaisesRegex((ValueError, self.app.Problem), "Runtime differs"):
            self.install()
        self.assertFalse(self.mac.running or self.mac.trusted)
        self.assertFalse(any(p.exists() for p in (r.root, r.work, *r.descriptors)))

    def test_install_rollback_upgrade_and_remove(self):
        r = self.reg
        self.install()
        self.assert_registered()
        bundled = (r.stage.parent / "third-assets").is_dir()
        ready = r.root / "third-vendor/.ready"
        self.assertEqual(ready.is_file(), bundled)
        self.assertFalse((r.home / "Library/Application Support/Microsoft/DeveloperTools/.onnxruntime").exists())
        self.assertFalse((r.root / "third-assets").exists())
        if bundled:
            ready.unlink()  # A deliberate disable must survive both rollback and upgrade.
        identity = {name: (r.root / name).read_bytes() for name in self.app.IDENTITY}
        other = r.wef.with_name("Unrelated.xml")
        other.write_text("other add-in")
        fallback = r.root / self.app.FALLBACK
        fallback.write_text("preserved")

        # Stand in for a prior release, including a retired module. Keep both
        # manifest copies in sync, just as they would be on an existing install.
        legacy = re.sub(rb"<Version>[^<]+</Version>", b"<Version>1.4.1.0</Version>", r.wef.read_bytes())
        self.assertTrue(legacy != r.wef.read_bytes())
        r.wef.write_bytes(legacy)
        (r.root / r.wef.name).write_bytes(legacy)
        retired = r.root / "retired.py"
        retired.write_text("# obsolete")

        def snapshot():
            return {p: sha256(p.read_bytes()).digest() for p in r.home.rglob("*") if p.is_file()}

        before = snapshot()
        self.mac.fail_ready = True
        with self.assertRaisesRegex(self.app.Problem, "Simulated startup failure"):
            self.install()
        self.assertTrue(self.mac.running and self.mac.trusted == identity["localhost.pem"])
        self.assertEqual(self.mac.verified, 1)
        self.assertFalse(r.work.exists())
        self.assertTrue(snapshot() == before, "Rollback changed files in the prior profile")

        self.install()
        self.assert_registered()
        self.assertEqual(self.mac.verified, 2)
        self.assertFalse(retired.exists())
        self.assertFalse(ready.exists())
        self.assertEqual((r.root / "third-vendor/.version").is_file(), bundled)
        self.assertEqual(fallback.read_text(), "preserved")
        for name, prior in identity.items():
            self.assertTrue((r.root / name).read_bytes() == prior, f"Upgrade replaced {name}")

        with r.locked():
            r.remove()
        self.assertFalse(self.mac.running or self.mac.trusted)
        self.assertFalse(any(p.exists() for p in (r.root, r.work, *r.descriptors)))
        self.assertEqual(other.read_text(), "other add-in")


if __name__ == "__main__":
    unittest.main()
