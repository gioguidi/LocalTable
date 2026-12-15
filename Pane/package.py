"""Assemble the offline sidebar installer without any per-user configuration."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import stat
import sys

root = Path(__file__).resolve().parents[1]
stage = root / "dist/pane/stage"
sys.path.insert(0, str(root / "Pane"))
from integrity import MANIFEST, verify_runtime
runtime = verify_runtime(stage)
files = ["Install Sidebar.command", "Remove Sidebar.command", "Pane/new_certificate.sh",
         "Pane/python.sh", "Pane/integrity.py",
         "Pane/configure.py", "Pane/installer.py", "Pane/registration.py", "Pane/manifest.xml.in",
         "Pane/check_install.py", "Pane/setup_third_reader.py", "Pane/third_integrity.py"]
files.extend("dist/pane/stage/" + name for name in sorted(runtime["files"]))
files.append("dist/pane/stage/" + MANIFEST)
out = root / "dist/LocalTable-Mac.zip"
with ZipFile(out, "w", ZIP_DEFLATED) as z:
    for name in files:
        path = root / name
        assert path.is_file() and not path.is_symlink()
        z.write(path, "LocalTable/" + name)
    z.write(root / "Pane/Install Guide.txt", "LocalTable/Install Guide.txt")
    for name in ["LICENSE", "THIRD_PARTY_NOTICES.md"]:
        z.write(root / name, "LocalTable/" + name)
with ZipFile(out) as z:
    assert z.testzip() is None
    assert b"@TOKEN@" in z.read("LocalTable/Pane/manifest.xml.in")
    for name in ["Install Sidebar.command", "Remove Sidebar.command", "Pane/new_certificate.sh", "dist/pane/stage/bin/LocalTableOCR"]:
        assert (z.getinfo("LocalTable/" + name).external_attr >> 16) & stat.S_IXUSR
print("Verified", out)
