"""Offline verification of the optional reader, before loading native code."""
import hashlib
import os
import stat

LAYOUT_NAME = "table-structure-fin-v1.1.onnx"
LAYOUT_SHA256 = "23b91852e977fe1449c39649d898cb49500829ecb28e9e4e53f19f39aba96096"

# The setup script verifies this identifier against its pinned asset list.
VERSION = "1707da1142fa3713d9a4c7cfd7a8af36c4ba65dc6d5d0a64320f053c449e1e69"
LEGACY_VERSION = "76612ca9834243eb75a1e55397e7d5b48158005e16410819771c4ec796517efa"
UNPACKED_SHA256 = "3fbf3f51fd2f65cfb3795fa50157b66501b97b01a3f6d465bd92676463bb7055"
WARNING = ("The optional PP-OCRv5 reader failed integrity verification. "
           "LocalTable will use the standard readers only. "
           "Restore the verified third-vendor folder and run localtable check.")
STAMP_ENV = "LOCALTABLE_THIRD_INVENTORY"
DISABLED = "disabled"


def state(vendor):
    """Recognize the installed version without importing any of its files."""
    if vendor.is_symlink():
        raise ValueError("Unexpected third-vendor link.")
    if not vendor.exists():
        return None, False
    marker = vendor / ".version"
    ready = vendor / ".ready"
    if (not vendor.is_dir() or marker.is_symlink() or not marker.is_file()
            or marker.stat().st_size != 64 or ready.is_symlink()
            or (ready.exists() and not ready.is_file())):
        raise ValueError("Unrecognized third-vendor folder. No changes made.")
    version = marker.read_bytes()
    if version not in (VERSION.encode(), LEGACY_VERSION.encode()):
        raise ValueError("Unsupported third-vendor version. No changes made.")
    return version.decode("ascii"), ready.is_file()


def _inventory(vendor):
    """Bind a successful hash check to this exact tree, including changes in place."""
    files = {}
    metadata = {}
    pending = [(vendor, "")]
    total = 0
    if vendor.is_symlink() or not vendor.is_dir():
        raise ValueError("Unexpected optional reader folder.")
    while pending:
        directory, prefix = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                name = prefix + entry.name
                info = entry.stat(follow_symlinks=False)
                metadata[name] = (info.st_dev, info.st_ino, info.st_mode, info.st_size,
                                  info.st_mtime_ns, info.st_ctime_ns)
                if len(metadata) > 4096:
                    raise ValueError("Unexpected optional reader file count.")
                if stat.S_ISDIR(info.st_mode):
                    pending.append((entry.path, name + "/"))
                elif not stat.S_ISREG(info.st_mode):
                    raise ValueError("Unexpected link or special file in the optional reader.")
                elif name not in {".version", ".ready", "NOTICES.txt"} and entry.name != ".DS_Store":
                    total += info.st_size
                    if total > 256_000_000:
                        raise ValueError("Unexpected optional reader size.")
                    files[name] = entry.path
    stamp = hashlib.sha256()
    for entry in sorted(metadata.items()):
        stamp.update(repr(entry).encode("utf-8"))
    return stamp.hexdigest(), files


def fingerprint(vendor):
    return _inventory(vendor)[0]


def verify_payload(vendor):
    """Hash every pinned file and its path. Ignore only setup and Finder metadata."""
    before, files = _inventory(vendor)
    digest = hashlib.sha256()
    for name, path in sorted(files.items()):
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Unexpected optional reader file.")
            key = hashlib.file_digest(stream, "sha256").hexdigest()
        digest.update(f"{key}  {name}\n".encode("utf-8"))
    if digest.hexdigest() != UNPACKED_SHA256 or before != fingerprint(vendor):
        raise ValueError("The optional reader files differ from the pinned release.")
    return before


def verify_install(vendor):
    """Check disabled installs too. No reader is a supported configuration."""
    version, enabled = state(vendor)
    if version is None:
        return None
    if version != VERSION:
        raise ValueError("Unsupported optional reader. Upgrade the sidebar first.")
    verify_payload(vendor)
    return enabled
