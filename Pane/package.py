"""Assemble the offline sidebar installer without any per-user configuration."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import stat
import sys

root = Path(__file__).resolve().parents[1]
stage = root / "dist/pane/stage"
sys.path.insert(0, str(root / "Pane"))
from integrity import MANIFEST, verify_runtime
from setup_third_reader import ASSETS, collect_assets

parser = argparse.ArgumentParser(description=__doc__)
reader = parser.add_mutually_exclusive_group()
reader.add_argument("--with-reader", action="store_true", help="Download and include the pinned PP-OCRv5 reader")
reader.add_argument("--offline", type=Path, metavar="DIR", help="Include PP-OCRv5 using local pinned assets")
args = parser.parse_args()
runtime = verify_runtime(stage)
files = ["Install Sidebar.command", "Remove Sidebar.command", "Pane/new_certificate.sh",
         "Pane/python.sh", "Pane/integrity.py",
         "Pane/configure.py", "Pane/installer.py", "Pane/registration.py", "Pane/manifest.xml.in",
         "Pane/check_install.py", "Pane/setup_third_reader.py", "Pane/third_integrity.py"]
files.extend("dist/pane/stage/" + name for name in sorted(runtime["files"]))
files.append("dist/pane/stage/" + MANIFEST)
out = root / "dist/LocalTable-Mac.zip"
with TemporaryDirectory(dir=out.parent) as scratch:
    assets = Path(scratch) / "third-assets"
    if args.with_reader or args.offline is not None:
        collect_assets(assets, args.offline)
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        for name in files:
            path = root / name
            assert path.is_file() and not path.is_symlink()
            z.write(path, "LocalTable/" + name)
        z.write(root / "Pane/Install Guide.txt", "LocalTable/Install Guide.txt")
        for name in ["LICENSE", "THIRD_PARTY_NOTICES.md"]:
            z.write(root / name, "LocalTable/" + name)
        if assets.exists():
            for name, _, _ in ASSETS:
                z.write(assets / name, "LocalTable/dist/pane/third-assets/" + name)
with ZipFile(out) as z:
    assert z.testzip() is None
    assert b"@TOKEN@" in z.read("LocalTable/Pane/manifest.xml.in")
    for name in ["Install Sidebar.command", "Remove Sidebar.command", "Pane/new_certificate.sh", "dist/pane/stage/bin/LocalTableOCR"]:
        assert (z.getinfo("LocalTable/" + name).external_attr >> 16) & stat.S_IXUSR
print("Verified", out)
