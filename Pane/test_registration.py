"""Offline registration checks. All descriptors live under a mock HOME."""
import os
from pathlib import Path
import plistlib
import secrets
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import configure
import registration


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "Test Home"
        self.start(patch.dict(os.environ, HOME=str(self.home)))
        self.root = self.home / "Library/Application Support/LocalTable"
        self.wef = self.home / "Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml"
        self.agent = self.home / "Library/LaunchAgents" / (configure.IDENTIFIER + ".plist")
        self.root.mkdir(mode=0o700, parents=True)
        self.token = secrets.token_hex(32)
        (self.root / "token").write_text(self.token)
        (self.root / "token").chmod(0o600)
        self.key = self.root / "localhost.key"
        self.key.write_bytes(b"synthetic")
        self.key.chmod(0o600)
        self.cert = self.root / "localhost.pem"
        self.cert.write_bytes(b"dummy")
        self.template = self.home / "manifest.xml.in"
        self.template.write_text('<OfficeApp><Version>2.3.4.0</Version>'
                                 '<SourceLocation DefaultValue="https://localhost:43827/@TOKEN@/taskpane.html"/>'
                                 '</OfficeApp>')
        self.start(patch.object(configure, "TEMPLATE", self.template))
        self.interpreter = "/example/python@3.13/bin/python3.13"
        self.start(patch.object(configure, "python_command",
                                return_value=[self.interpreter, "-I", "-B", "-S"]))
        configure.configure(self.root)
        for dest in (self.wef, self.agent):
            dest.parent.mkdir(parents=True)
            dest.write_bytes((self.root / dest.name).read_bytes())
            dest.chmod(0o600)
        self.status = f"""gui/{os.getuid()}/{configure.IDENTIFIER} = {{
    path = {self.agent}
    state = running
    program = {self.interpreter}
    arguments = {{
        {self.interpreter}
        -I
        -B
        -S
        {self.root}/server.py
    }}
    working directory = {self.root}
    inherited environment = {{
        PRIVATE = {self.token}
    }}
    resource coalition = {{
        state = active
    }}
}}"""
        self.trusted = True
        self.responses = []
        self.pause = self.start(patch.object(registration.time, "sleep"))
        self.run_command = self.start(patch.object(registration.subprocess, "run", side_effect=self.command))

    def start(self, mock):
        self.addCleanup(mock.stop)
        return mock.start()

    def command(self, args, *, capture_output, timeout):
        self.assertTrue(capture_output)
        self.assertGreater(timeout, 0)
        if args[0] == "/usr/bin/security":
            self.assertEqual(args[1:], ["verify-cert", "-L", "-p", "ssl", "-n", "localhost", "-c", str(self.cert)])
            return subprocess.CompletedProcess(args, int(not self.trusted), b"", self.token.encode())
        self.assertEqual(args, ["/bin/launchctl", "print", f"gui/{os.getuid()}/{configure.IDENTIFIER}"])
        status = self.responses.pop(0) if self.responses else self.status
        return subprocess.CompletedProcess(args, int(not status), status.encode(), self.token.encode())

    def rejects(self, message):
        with self.assertRaisesRegex(ValueError, message) as caught:
            registration.verify(self.root, self.template)
        self.assertNotIn(self.token, str(caught.exception))
        self.assertNotIn("https://", str(caught.exception))

    def test_current_release_and_delayed_launch(self):
        self.responses = ["", self.status.replace("state = running", "state = spawn scheduled")]
        before = {p:p.read_bytes() for p in self.home.rglob("*") if p.is_file()}
        self.assertEqual(registration.verify(self.root, self.template), "2.3.4")
        self.assertEqual(self.pause.call_count, 2)
        self.assertEqual(before, {p:p.read_bytes() for p in self.home.rglob("*") if p.is_file()})

    def test_missing_changed_or_linked_descriptors(self):
        for path in (self.agent, self.wef):
            original = path.read_bytes()
            path.unlink()
            self.rejects("Missing")
            path.symlink_to(self.root / path.name)
            self.rejects("Missing")
            path.unlink()
            path.write_bytes(original + b" ")
            path.chmod(0o600)
            self.rejects("differs")
            path.write_bytes(original)
        self.run_command.assert_not_called()

    def test_check_rejects_exposed_identity_without_changing_permissions(self):
        for path in (self.root, self.root / "token", self.key, self.root / self.wef.name, self.wef):
            with self.subTest(path=path.name):
                before = path.stat().st_mode & 0o777
                for extra in (0o040, 0o004, 0o002):
                    path.chmod(before | extra)
                    self.rejects("private to your account")
                    self.assertEqual(path.stat().st_mode & 0o777, before | extra)
                path.chmod(before)
        with patch.object(registration.os, "getuid", return_value=os.getuid()+1):
            self.rejects("private to your account")
        self.run_command.assert_not_called()

    def test_missing_or_linked_private_key_stops_before_trust_check(self):
        self.key.unlink()
        self.rejects("Missing or unreadable localhost key")
        self.key.symlink_to(self.cert)
        self.rejects("Missing or unreadable localhost key")
        self.run_command.assert_not_called()

    def test_stale_release_or_identity(self):
        original = self.template.read_text()
        self.template.write_text(original.replace("2.3.4.0", "2.3.5.0"))
        self.rejects("release")
        self.template.write_text(original)
        (self.root / "token").write_text(secrets.token_hex(32))
        self.rejects("identity")
        self.run_command.assert_not_called()

    def test_replaced_or_invalid_agent_in_both_locations(self):
        agent = plistlib.loads(self.agent.read_bytes())
        agent["ProgramArguments"][-1] = "/different/server.py"
        for content in (plistlib.dumps(agent), b"not a plist", b"<?xml version='1.0'?><plist>"):
            self.agent.write_bytes(content)
            (self.root / self.agent.name).write_bytes(content)
            self.rejects("login agent")
        self.run_command.assert_not_called()

    def test_wrong_service_identity_or_stopped_job(self):
        original = self.status
        for value in ("state = running", f"path = {self.agent}", f"program = {self.interpreter}",
                      "-I", "-S", "server.py", f"working directory = {self.root}"):
            self.status = original.replace(value, value + "x")
            self.rejects("login helper")
        self.status = ""
        self.rejects("login helper")

    def test_certificate_and_system_failures(self):
        self.trusted = False
        self.rejects("certificate trust")
        self.run_command.side_effect = subprocess.TimeoutExpired(self.token, 5)
        self.rejects("could not verify")
        self.cert.unlink()
        self.rejects("certificate")


if __name__ == "__main__":
    unittest.main()
