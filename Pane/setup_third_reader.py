"""Explicit, optional setup for LocalTable's offline PP-OCRv5 crop reader.

Run after installing the sidebar:
    /usr/bin/python3 -I -B Pane/setup_third_reader.py --install
    /usr/bin/python3 -I -B Pane/setup_third_reader.py --disable

To avoid network access even during setup, append --offline DIR where DIR
contains the four files listed by --sources. No pip or global packages.
"""
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

SUPPORT = Path.home() / "Library/Application Support/LocalTable"
ASSETS = (
    ("numpy-2.0.2-cp39-cp39-macosx_14_0_arm64.whl",
     "https://files.pythonhosted.org/packages/96/ff/06d1aa3eeb1c614eda245c1ba4fb88c483bee6520d361641331872ac4b82/"
     "numpy-2.0.2-cp39-cp39-macosx_14_0_arm64.whl",
     "2b2955fa6f11907cf7a70dab0d0755159bca87755e831e47932367fc8f2f2d0b"),
    ("onnxruntime-1.19.2-cp39-cp39-macosx_11_0_universal2.whl",
     "https://files.pythonhosted.org/packages/52/33/52f81d9a10a027e77f139bab93213702002785c41d6ca254b90d83d7c525/"
     "onnxruntime-1.19.2-cp39-cp39-macosx_11_0_universal2.whl",
     "006c8d326835c017a9e9f74c9c77ebb570a71174a1e89fe078b29a557d9c3848"),
    ("en_PP-OCRv5_rec_mobile.onnx",
     "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5/rec/"
     "en_PP-OCRv5_rec_mobile.onnx",
     "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8"),
    ("PaddleOCR-LICENSE.txt",
     "https://raw.githubusercontent.com/PaddlePaddle/PaddleOCR/release/3.2/LICENSE",
     "3840c5c0c61c294264d2dd77b8777be6ddd90121ef4e0e64abcd22edea581d6e"),
)
VERSION = hashlib.sha256(repr(ASSETS).encode("ascii")).hexdigest()
ATTRIBUTION = """PP-OCRv5 English mobile recognition model
Developed by PaddleOCR contributors, exported as ONNX by RapidOCR.
Unmodified model, distributed under the Apache License 2.0.
See PaddleOCR-LICENSE.txt and https://rapidai.github.io/RapidOCRDocs/latest/en/model_licenses/

NumPy 2.0.2 (BSD-3-Clause and bundled licenses)
See numpy-2.0.2.dist-info/LICENSE.txt

ONNX Runtime 1.19.2 (MIT and third-party notices)
See onnxruntime/LICENSE and onnxruntime/ThirdPartyNotices.txt
"""


def populate(vendor, offline):
    """Unpack only the exact, verified archives into a new private folder."""
    vendor.mkdir(mode=0o700)
    for name, url, digest in ASSETS:
        target = vendor / name
        if offline is not None:
            source = offline / name
            if not source.is_file() or source.is_symlink() or source.stat().st_size > 30_000_000:
                raise SystemExit("Missing or invalid offline asset " + name)
            shutil.copyfile(source, target)
        else:
            print("Fetching " + name, flush=True)
            subprocess.run(["/usr/bin/curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir",
                            "=https", "--max-time", "120", "--max-filesize", "30000000",
                            "--output", str(target), url], check=True)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise SystemExit("Checksum mismatch for " + name)
        if name.endswith(".whl"):
            # No build scripts, entry points or package managers are invoked.
            with ZipFile(target) as archive:
                for item in archive.namelist():
                    if Path(item).is_absolute() or ".." in Path(item).parts:
                        raise SystemExit("Invalid wheel path")
                archive.extractall(vendor)
            target.unlink()
    (vendor / "NOTICES.txt").write_text(ATTRIBUTION)
    (vendor / ".version").write_text(VERSION)


def verify(root, vendor):
    """Load the pinned CPU graph and recognize an embedded synthetic test value."""
    spec = importlib.util.spec_from_file_location("localtable_third", root / "third_reader.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    session = module._session(vendor)
    from PIL import Image
    from io import BytesIO
    import base64

    with Image.open(root / "public/example.png", formats=["PNG"]) as sample:
        value = sample.convert("L").crop((300, 121, 558, 202))
    data = BytesIO()
    value.save(data, "PNG")
    if module._read(session, [base64.b64encode(data.getvalue()).decode()]) != ["1250"]:
        raise SystemExit("The optional model failed to read the bundled example.")


def setup(root, offline=None, disable=False):
    if (root.is_symlink() or not (root / ".localtable-install").is_file()
            or not (root / "third_reader.py").is_file()):
        raise SystemExit("Install the updated LocalTable sidebar first.")
    destination = root / "third-vendor"
    if destination.is_symlink():
        raise SystemExit("Unexpected third-vendor link.")
    if destination.exists() and (not (destination / ".version").is_file()
                                 or (destination / ".version").read_text() != VERSION):
        raise SystemExit("An unrecognized third-vendor folder exists. No changes made.")
    if disable:
        (destination / ".ready").unlink(missing_ok=True)
        print("Third reader disabled. The next scan uses the standard readers.")
        return
    if platform.machine() != "arm64" or sys.version_info[:2] != (3, 9) or sys.platform != "darwin":
        raise SystemExit("Requires Apple silicon and arm64 Python 3.9 on macOS.")
    if destination.exists():
        verify(root, destination)
    else:
        with tempfile.TemporaryDirectory(dir=root, prefix=".third-setup-") as scratch:
            vendor = Path(scratch) / "third-vendor"
            populate(vendor, offline)
            verify(root, vendor)
            vendor.rename(destination)
    (destination / ".ready").touch(mode=0o600)
    print("PP-OCRv5 passed the local sample check and is enabled for future scans.")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--install", action="store_true")
    mode.add_argument("--disable", action="store_true")
    mode.add_argument("--sources", action="store_true")
    parser.add_argument("--offline", type=Path, metavar="DIR")
    options = parser.parse_args()
    if options.sources:
        for filename, source, digest in ASSETS:
            print(filename, source, digest, sep="\n")
    else:
        setup(SUPPORT, options.offline, options.disable)
