"""Check the complete release source inventory in a checkout or a GitHub archive."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

MANIFEST = Path("release/source.sha256")
DETACHED = {MANIFEST, MANIFEST.with_suffix(".sha256.sig")}
LOCAL = {Path(name) for name in (".git", ".build", ".codex", "dist", "Excel/build/.venv")}


def inventory():
    for base, folders, files in os.walk(".", onerror=fail):
        for name in folders.copy():
            folder = Path(base, name)
            if folder.is_symlink():
                sys.exit(f"Unexpected link {folder}")
            if folder in LOCAL:
                folders.remove(name)
        for name in files:
            file = Path(base, name)
            if file.is_symlink() or not file.is_file():
                sys.exit(f"Unexpected file type {file}")
            if file not in DETACHED and file not in LOCAL:
                yield file


def fail(error):
    raise error


def generate():
    paths = sorted(inventory())
    if sys.argv[1] == "create":
        tracked = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
        expected = {Path(os.fsdecode(item)) for item in tracked if item} - DETACHED
        if set(paths) != expected:
            sys.exit(f"Check for missing or unstaged files {set(paths) ^ expected}")
    for path in paths:
        if not re.fullmatch(r"[A-Za-z0-9_./ -]+", str(path)):
            sys.exit(f"Unsupported source filename {path!r}")
        with path.open("rb") as stream:
            yield f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {path}\n"


if __name__ == "__main__":
    if sys.argv[1:] not in (["create"], ["verify"]):
        sys.exit("Expected create or verify")
    payload = "".join(generate()).encode("utf-8")
    if sys.argv[1] == "create":
        MANIFEST.write_bytes(payload)
    elif MANIFEST.read_bytes() != payload:
        sys.exit("Unlisted, missing, or changed files in the source tree.")
    print(f"Checked {len(payload.splitlines())} source files.")
