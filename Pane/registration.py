"""Read-only verification of the current user's sidebar and login service."""
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess
import time
import xml.etree.ElementTree as ET
from xml.parsers.expat import ExpatError

import configure

REINSTALL = "Quit Excel and run localtable install or Install Sidebar.command."


def private_to_user(info):
    return info.st_uid == os.getuid() and not (info.st_mode & 0o077)


def check_identity_permissions(root, published=None):
    """Inspect metadata only. Repair can supply a missing published manifest later."""
    paths = [(root, "LocalTable folder"), (root / "token", "LocalTable token"),
             (root / "localhost.key", "localhost key"),
             (root / configure.EXCEL_MANIFEST.name, "saved Excel registration")]
    if published is not None:
        paths.append((published, "Excel registration"))
    for path, label in paths:
        try:
            info = path.lstat()
        except OSError:
            raise ValueError(f"Missing or unreadable {label}. " + REINSTALL) from None
        expected = stat.S_ISDIR if path == root else stat.S_ISREG
        if not expected(info.st_mode):
            raise ValueError(f"Missing or unreadable {label}. " + REINSTALL)
        if not private_to_user(info):
            raise ValueError(f"The {label} must be private to your account. "
                             "Check its permissions before using the sidebar.")


def certificate_trusted(cert):
    """Verify local SSL trust without contacting a certificate authority."""
    command = ["/usr/bin/security", "verify-cert", "-L", "-p", "ssl", "-n", "localhost", "-c", str(cert)]
    return subprocess.run(command, capture_output=True, timeout=10).returncode == 0


def _read(path, name):
    try:
        if not path.is_symlink() and path.is_file() and path.stat().st_size <= 1_000_000:
            return path.read_bytes()
    except OSError:
        pass
    raise ValueError(f"Missing or unreadable {name}. " + REINSTALL)


def _registered(root, destination, name):
    installed = _read(root / destination.name, name)
    if _read(destination, name) != installed:
        raise ValueError(f"The registered {name} differs from the installed copy. "
                         "Back up and inspect the changed registration before reinstalling.")
    return installed


def _manifest_version(root, template, manifest):
    token = _read(root / "token", "LocalTable identity").strip()
    if not re.fullmatch(b"[a-f0-9]{64}", token):
        raise ValueError("Invalid LocalTable identity. " + REINSTALL)
    source = _read(template, "manifest template").replace(b"\r\n", b"\n")
    try:
        version = ET.fromstring(source).findtext("{*}Version", "")
    except (ET.ParseError, LookupError, ValueError):
        version = ""
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.0", version) or b"@TOKEN@" not in source:
        raise ValueError("Invalid manifest template. Reinstall the LocalTable package.")
    # Check the entire template, including the version and install-specific URLs.
    if manifest != source.replace(b"@TOKEN@", token):
        raise ValueError("The installed Excel manifest does not match this release or identity. " + REINSTALL)
    return version[:-2]


def _running(agent, arguments, directory):
    # launchctl includes inherited environment variables. Capture them privately
    # and inspect only the service fields, never its nested coalition states.
    service = f"gui/{os.getuid()}/{configure.IDENTIFIER}"
    deadline = time.monotonic() + 5
    for attempt in range(20):
        if attempt:
            time.sleep(.25)  # bootstrap can return before launchd starts the job.
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        result = subprocess.run(["/bin/launchctl", "print", service], capture_output=True, timeout=remaining)
        if result.returncode:
            continue
        output = result.stdout.decode("utf-8", "replace")
        fields = {}
        lines = iter(output.splitlines())
        for line in lines:
            if line.startswith("\t\t"):
                continue
            key, _, value = line.strip().partition(" = ")
            if key == "arguments" and value == "{":
                args = []
                for argument in lines:
                    if argument.strip() == "}":
                        break
                    args.append(argument.strip())
                fields.setdefault(key, args)
            elif key in ("state", "path", "program", "working directory"):
                fields.setdefault(key, value)
        if fields.get("state") == "running":
            return (fields.get("path") in (str(agent), str(agent.resolve()))
                    and fields.get("program") == arguments[0]
                    and fields.get("working directory") == directory
                    and fields.get("arguments") == arguments)
    return False


def verify(root: Path, template: Path) -> str:
    """Check both installed copies against the real registration and return x.y.z."""
    home = Path.home()
    support = home / configure.SUPPORT_DIR
    agent = home / configure.LOGIN_AGENT
    if root.is_symlink() or support.is_symlink() or root.resolve() != support.resolve():
        raise ValueError("Unexpected LocalTable installation location. " + REINSTALL)
    published = home / configure.EXCEL_MANIFEST
    check_identity_permissions(root, published)
    manifest = _registered(root, published, "Excel manifest")
    version = _manifest_version(root, template, manifest)
    raw = _registered(root, agent, "login agent")
    try:
        info = plistlib.loads(raw)
    except (ValueError, TypeError, OverflowError, IndexError, KeyError,
            plistlib.InvalidFileException, ExpatError, RecursionError):
        info = None
    directory = str(root.resolve())
    arguments = configure.server_command(root)
    if (not isinstance(info, dict) or info.get("Label") != configure.IDENTIFIER
            or info.get("ProgramArguments") != arguments or info.get("WorkingDirectory") != directory
            or info.get("Program", arguments[0]) != arguments[0]
            or info.get("KeepAlive") is not True or info.get("RunAtLoad") is not True):
        raise ValueError("The login agent does not launch the installed helper. " + REINSTALL)
    cert = root / "localhost.pem"
    _read(cert, "localhost certificate")
    try:
        if not certificate_trusted(cert):
            raise ValueError("Localhost certificate trust failed. Unlock your login keychain. " + REINSTALL)
        if not _running(agent, arguments, directory):
            raise ValueError("The installed LocalTable login helper is not running as registered. " + REINSTALL)
    except (OSError, subprocess.SubprocessError):
        raise ValueError("macOS could not verify the local certificate or login helper. " + REINSTALL) from None
    return version
