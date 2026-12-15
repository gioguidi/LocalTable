"""Generate the two local XML descriptors without printing the install-specific URL."""
from pathlib import Path
import os
import plistlib
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

IDENTIFIER = "local.gguidi.LocalTable"
TEMPLATE = Path(__file__).with_name("manifest.xml.in")
# Relative to the account being installed or inspected.
SUPPORT_DIR = Path("Library/Application Support/LocalTable")
LOGIN_AGENT = Path("Library/LaunchAgents") / (IDENTIFIER + ".plist")
EXCEL_MANIFEST = Path("Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml")


def python_command() -> list[str]:
    """Preserve the stable interpreter path used to launch setup."""
    binary = Path(sys.executable)
    # The macOS framework launcher sometimes expands opt to a versioned Cellar path.
    for location in (os.environ.get("LOCALTABLE_PYTHON"), "/opt/homebrew/opt/python@3.13/bin/python3.13"):
        if location and Path(location).is_absolute() and Path(location).resolve() == binary.resolve():
            binary = Path(location)
            break
    return [str(binary), "-I", "-B", "-S"]


def server_command(root: Path) -> list[str]:
    return python_command() + [str(root.resolve() / "server.py")]


def descriptors(root, *, destination=None):
    """Generate the exact registration bytes for setup or a read-only comparison."""
    if root.is_symlink() or any((root / name).is_symlink() for name in
                                ("token", EXCEL_MANIFEST.name, LOGIN_AGENT.name)):
        raise ValueError("Unexpected link in LocalTable configuration")
    target = (destination or root).resolve()
    token = (root / "token").read_text("ascii").strip()
    if not re.fullmatch("[a-f0-9]{64}", token):
        raise ValueError("Missing LocalTable identity")
    xml = TEMPLATE.read_text().replace("@TOKEN@", token)
    parsed = ET.fromstring(xml)
    for elem in parsed.iter():
        address = elem.attrib.get("DefaultValue", "")
        if "://" in address:
            url = urlsplit(address)
            if url.scheme != "https" or url.netloc != "localhost:43827":
                raise ValueError("All LocalTable content must be local.")
    resources = {el.attrib["id"] for el in parsed.iter() if "id" in el.attrib}
    if any(el.attrib["resid"] not in resources for el in parsed.iter() if "resid" in el.attrib):
        raise ValueError("The add-in contains an unresolved resource.")
    descriptor = {
        "Label": IDENTIFIER,
        "ProgramArguments": server_command(target),
        "WorkingDirectory": str(target),
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 15,
        # Scans are initiated by a click. Use normal scheduling for the OCR workers.
        "LimitLoadToSessionType": "Aqua",
        "Umask": 0o077
    }
    return {EXCEL_MANIFEST.name: xml.encode(), LOGIN_AGENT.name: plistlib.dumps(descriptor)}


def configure(root, *, destination=None):
    """Write descriptors in staging, using the final location for launchd."""
    for name, content in descriptors(root, destination=destination).items():
        (root / name).write_bytes(content)
        (root / name).chmod(0o600)


if __name__ == "__main__":
    os.umask(0o077)
    configure(Path(sys.argv[1]))
