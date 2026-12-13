"""Explicit, optional setup for LocalTable's offline PP-OCRv5 crop reader.

Run after installing the sidebar:
    python3.13 -I -B -S Pane/setup_third_reader.py --install
    python3.13 -I -B -S Pane/setup_third_reader.py --disable

To avoid network access even during setup, append --offline DIR where DIR
contains the four files listed by --sources. No pip or global packages.
"""
import argparse
import hashlib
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
    ("numpy-2.5.5-cp313-cp313-macosx_14_0_arm64.whl",
     "https://files.pythonhosted.org/packages/03/bd/a1a721ab8da5632c811caf56b7735646a440eddbbf6e57817ae1a900c9c9/"
     "numpy-2.5.5-cp313-cp313-macosx_14_0_arm64.whl",
     "e0cf407a83118faf0463ade48a4533982f1737c7c58aac29e08855f7d9ad2977"),
    ("onnxruntime-1.32.0-cp313-cp313-macosx_14_0_arm64.whl",
     "https://files.pythonhosted.org/packages/f1/0c/97eb4ac42266545d7630e8231f8cc969f5c3f144d2ee6cb568ef45f81360/"
     "onnxruntime-1.32.0-cp313-cp313-macosx_14_0_arm64.whl",
     "27bf5dad46355a8a435c9c4e1556464d99ca834ea44e0f452909712068b8821b"),
    ("en_PP-OCRv5_rec_mobile.onnx",
     "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5/rec/"
     "en_PP-OCRv5_rec_mobile.onnx",
     "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8"),
    ("PaddleOCR-LICENSE.txt",
     "https://raw.githubusercontent.com/PaddlePaddle/PaddleOCR/release/3.2/LICENSE",
     "3840c5c0c61c294264d2dd77b8777be6ddd90121ef4e0e64abcd22edea581d6e"),
)
# Only this known LocalTable 1.4 native runtime is eligible for migration.
LEGACY_VERSION = "76612ca9834243eb75a1e55397e7d5b48158005e16410819771c4ec796517efa"
VERSION = hashlib.sha256(repr(ASSETS).encode("ascii")).hexdigest()
# Computed over the two verified wheels' file entries plus the model and license.
# Recheck before loading a previously installed runtime during setup or upgrade.
UNPACKED_SHA256 = "3fbf3f51fd2f65cfb3795fa50157b66501b97b01a3f6d465bd92676463bb7055"
ATTRIBUTION = """PP-OCRv5 English mobile recognition model
Developed by PaddleOCR contributors, exported as ONNX by RapidOCR.
Unmodified model, distributed under the Apache License 2.0.
See PaddleOCR-LICENSE.txt and https://rapidai.github.io/RapidOCRDocs/latest/en/model_licenses/

NumPy 2.5.5 (BSD-3-Clause and bundled licenses)
See numpy-2.5.5.dist-info/licenses/LICENSE.txt

ONNX Runtime 1.32.0 (MIT and third-party notices)
See onnxruntime/LICENSE and onnxruntime/ThirdPartyNotices.txt
"""


def populate(vendor, offline, previous=None):
    """Unpack only the exact, verified archives into a new private folder."""
    vendor.mkdir(mode=0o700)
    for name, url, digest in ASSETS:
        target = vendor / name
        source = offline / name if offline is not None else None
        if previous is not None and not name.endswith(".whl") and (source is None or not source.exists()):
            old = previous / name
            if (not old.is_symlink() and old.is_file() and old.stat().st_size <= 30_000_000
                    and hashlib.sha256(old.read_bytes()).hexdigest() == digest):
                source = old
        if source is not None:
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


def verify_payload(vendor):
    """Hash paths and contents, excluding only LocalTable metadata and Finder files."""
    files = {}
    for path in vendor.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise SystemExit("Unexpected link or special file in the optional reader.")
        name = path.relative_to(vendor).as_posix()
        if path.is_dir() or name in {".version", ".ready", "NOTICES.txt"} or path.name == ".DS_Store":
            continue
        with path.open("rb") as stream:
            files[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    digest = hashlib.sha256()
    for name, key in sorted(files.items()):
        digest.update(f"{key}  {name}\n".encode("utf-8"))
    if digest.hexdigest() != UNPACKED_SHA256:
        raise SystemExit("The optional reader files differ from the pinned release.")


def verify(root, vendor):
    """Exercise the staged model in a fresh interpreter before changing anything live."""
    verify_payload(vendor)
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-S", str(root / "third_reader.py"), "--self-test", str(vendor)],
        capture_output=True, timeout=45,
    )
    if result.returncode or result.stdout.strip() != b"1250":
        raise SystemExit("The optional reader failed its local sample. Check the sidebar version and assets.")


def runtime_check():
    if (sys.platform, platform.machine(), sys.implementation.cache_tag) != ("darwin", "arm64", "cpython-313"):
        raise SystemExit("Requires Apple silicon and arm64 CPython 3.13 on macOS.")


def state(vendor):
    """Reject unknown installations before modifying or executing their contents."""
    if vendor.is_symlink():
        raise SystemExit("Unexpected third-vendor link.")
    if not vendor.exists():
        return None, False
    marker = vendor / ".version"
    ready = vendor / ".ready"
    if (not vendor.is_dir() or marker.is_symlink() or not marker.is_file()
            or marker.stat().st_size != 64 or ready.is_symlink()
            or (ready.exists() and not ready.is_file())):
        raise SystemExit("Unrecognized third-vendor folder. No changes made.")
    version = marker.read_bytes()
    if version not in (VERSION.encode(), LEGACY_VERSION.encode()):
        raise SystemExit("Unsupported third-vendor version. No changes made.")
    return version.decode("ascii"), ready.is_file()


def asset_folder(offline):
    if offline is not None:
        return Path(offline)
    location = os.environ.get("LOCALTABLE_THIRD_ASSETS")
    return Path(location) if location else None


def prepare_upgrade(previous_root, staged_root, *, offline=None):
    """Called by the locked installer, entirely before its registration swap."""
    if previous_root.resolve() == staged_root.resolve():
        raise SystemExit("Reader upgrades require a separate staging directory.")
    previous = previous_root / "third-vendor"
    version, enabled = state(previous)
    if version is None:
        return
    runtime_check()
    staged = staged_root / "third-vendor"
    if staged.is_symlink() or staged.exists():
        raise SystemExit("Unexpected optional reader in the staging directory.")

    # Never overlay native extensions or modify the live reader.
    with tempfile.TemporaryDirectory(dir=staged_root, prefix=".third-upgrade-") as scratch:
        vendor = Path(scratch) / "third-vendor"
        if version == VERSION:
            shutil.copytree(previous, vendor, symlinks=True)
        else:
            populate(vendor, asset_folder(offline), previous)
            if enabled:
                (vendor / ".ready").touch(mode=0o600)
        verify(staged_root, vendor)
        vendor.rename(staged)


def setup(root, offline=None, disable=False):
    marker, worker = root / ".localtable-install", root / "third_reader.py"
    if (root.is_symlink() or marker.is_symlink() or not marker.is_file()
            or worker.is_symlink() or not worker.is_file()):
        raise SystemExit("Install the updated LocalTable sidebar first.")
    destination = root / "third-vendor"
    version, _ = state(destination)
    if disable:
        (destination / ".ready").unlink(missing_ok=True)
        print("Third reader disabled. The next scan uses the standard readers.")
        return
    runtime_check()
    if version == LEGACY_VERSION:
        raise SystemExit("Upgrade the LocalTable sidebar first to migrate the optional reader.")
    if version == VERSION:
        verify(root, destination)
    else:
        with tempfile.TemporaryDirectory(dir=root, prefix=".third-setup-") as scratch:
            vendor = Path(scratch) / "third-vendor"
            populate(vendor, asset_folder(offline))
            verify(root, vendor)
            vendor.rename(destination)
    (destination / ".ready").touch(mode=0o600)
    print("PP-OCRv5 passed the local sample check and is enabled for future scans.")


def main():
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
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import installer
    try:
        with installer.setup_lock(Path.home()):
            setup(SUPPORT, options.offline, options.disable)
    except installer.Problem as error:
        raise SystemExit(str(error)) from error
    except (OSError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Optional reader setup failed. {error}") from error


if __name__ == "__main__":
    main()
