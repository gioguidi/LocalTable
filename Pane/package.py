"""Assemble the offline sidebar installer without any per-user configuration."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import stat
import sys

root = Path(__file__).resolve().parents[1]
stage = root / "dist/pane/stage"
sys.path.insert(0, str(root / "Pane"))
from integrity import verify_runtime
runtime = verify_runtime(stage)
files = ["Install Sidebar.command", "Remove Sidebar.command", "Pane/new_certificate.sh",
         "Pane/python.sh", "Pane/integrity.py",
         "Pane/configure.py", "Pane/installer.py", "Pane/registration.py", "Pane/manifest.xml.in",
         "Pane/check_install.py", "Pane/setup_third_reader.py", "Pane/third_integrity.py"]
files.extend("dist/pane/stage/" + name for name in (
    "release-manifest.json", "server.py", "second_reader.py", "fast_layout.py", "recover_layout.py", "choose_reading.py", "finance.py",
    "visual_style.py", "structured.py", "third_reader.py", "third_integrity.py", "public/policy.js", "public/validation.js", "bin/LocalTableOCR", "public/taskpane.html", "public/pane.js", "public/document.js",
    "public/excel.js", "public/pane.css", "public/example.png", "public/office/LICENSE.md",
    "public/office/index.js", "public/office/excel/index.js", "public/office/excel/lib/officebase.js",
    "public/office/excel/lib/excelapis.js", *(f"public/icons/{s}.png" for s in [16,32,64,80])
))
# Never pick up a runtime identity or cached bytecode. Include the hidden dylib folders.
vendor = stage / "ocr-vendor"
assert (vendor / "eng.traineddata").is_file()
for path in sorted(vendor.rglob("*")):
    assert not path.is_symlink() and "__pycache__" not in path.parts
    if path.is_file():
        assert path.name not in {"token", "LocalTable.xml", ".DS_Store"}
        assert path.suffix not in {".key", ".pem", ".pyc"}
        files.append(path.relative_to(root).as_posix())
out = root / "dist/LocalTable-Mac.zip"
if any("dist/pane/stage/" + path not in files for path in runtime["files"]):
    raise ValueError("The staged build contains a file outside the installer allowlist.")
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
