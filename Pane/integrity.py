"""Bind the staged runtime to this build and verify the separate Excel copy.

Public source authenticity is checked by script/verify_source.sh before build.
The Swift executable is compiled locally, so this second manifest detects drift
relative to that package. It is not a substitute for the release signature.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from third_integrity import LAYOUT_NAME, LAYOUT_SHA256

LAYOUT_LICENSE = "ocr-vendor/licenses/TableTransformer-MIT.txt"
LAYOUT_LICENSE_SHA256 = "c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383"
MANIFEST = "release-manifest.json"
VERSION = ET.parse(Path(__file__).with_name("manifest.xml.in")).findtext("{*}Version")
STATE = {"localhost.pem", "localhost.key", "token", "LocalTable.xml", "local.gguidi.LocalTable.plist",
         ".localtable-install", ".localhost.sha256", "LocalTable.fallback.xlam"}
# The installer and the offline ZIP must ship the same set of files.
# The helper maintains a separate, narrower allowlist of HTTP resources.
MODULES = (
    "server.py", "structured.py", "second_reader.py", "third_reader.py", "third_integrity.py",
    "ocr_crops.py", "ocr_verification.py", "choose_reading.py", "visual_style.py",
    "amount_rows.py", "annual_grid.py", "body_grid.py", "fast_layout.py", "ink_grid.py", "layout_choice.py", "recover_layout.py", "row_alignment.py", "row_anchors.py",
    "printed_bands.py", "source_layout.py", "statement_grid.py", "table_structure.py", "structure_model.py",
    "finance.py", "finance_amounts.py", "finance_formats.py", "finance_relations.py",
)
SCRIPTS = ("pane.js", "excel.js", "document.js", "policy.js", "validation.js")
OFFICE = ("office/index.js", "office/excel/index.js", "office/excel/lib/excelapis.js",
          "office/excel/lib/officebase.js")
PUBLIC = (*SCRIPTS, *OFFICE, "pane.css", "example.png", *(f"icons/{size}.png" for size in (16, 32, 64, 80)))
ESSENTIAL = {*MODULES, "bin/LocalTableOCR", "public/taskpane.html", "public/office/LICENSE.md",
             "ocr-vendor/eng.traineddata", *("public/" + name for name in PUBLIC)}


def stage_modules(destination):
    for name in MODULES:
        target = destination / name
        with target.open("xb") as output:
            output.write(Path(__file__).with_name(name).read_bytes())
        target.chmod(0o600)


def pane_html():
    """Stamp the version from the same Excel manifest used for registration."""
    template = Path(__file__).with_name("public").joinpath("taskpane.html").read_bytes()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.0", VERSION or "") or template.count(b"@VERSION@") != 1:
        raise ValueError("Check the manifest version and sidebar template.")
    return template.replace(b"@VERSION@", VERSION.removesuffix(".0").encode("ascii"))


def _regular(file):
    if not stat.S_ISREG(file.lstat().st_mode):
        raise ValueError("Unexpected link or special file in LocalTable.")


def _inventory(root, installed=False):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected a LocalTable runtime directory.")
    hashes = {}
    def collect(directory):
        for item in directory.iterdir():
            name = item.relative_to(root).as_posix()
            if item.is_symlink():
                raise ValueError("Unexpected link in LocalTable.")
            if item.is_dir():
                if installed and name == "third-vendor":
                    continue  # Optional, separately provisioned and verified.
                if item.name in STATE or item.name in ("__pycache__", "third-vendor"):
                    raise ValueError("Private directories must stay outside the runtime package.")
                collect(item)
                continue
            _regular(item)
            if name == MANIFEST or installed and name in STATE:
                continue
            if item.name in STATE or item.suffix in (".key", ".pem", ".pyc") or item.name == ".DS_Store":
                raise ValueError("Private files must stay outside the runtime package.")
            # Only the pinned OCR bundle has platform-specific contents.
            if name != LAYOUT_NAME and name not in ESSENTIAL and not name.startswith("ocr-vendor/"):
                raise ValueError("Unexpected file outside the runtime allowlist.")
            with item.open("rb") as stream:
                hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    collect(root)
    if LAYOUT_NAME in hashes or LAYOUT_LICENSE in hashes:
        if hashes.get(LAYOUT_NAME) != LAYOUT_SHA256:
            raise ValueError("Missing or unexpected table structure model.")
        if hashes.get(LAYOUT_LICENSE) != LAYOUT_LICENSE_SHA256:
            raise ValueError("Missing or unexpected table structure license.")
    if not ESSENTIAL <= hashes.keys() or not os.access(root / "bin/LocalTableOCR",os.X_OK):
        raise ValueError("Incomplete LocalTable build. Restage or reinstall the package.")
    return {"version":VERSION, "files":hashes}


def create_manifest(stage):
    payload = _inventory(stage)
    with (stage / MANIFEST).open("x", encoding="utf-8") as out:
        json.dump(payload, out, sort_keys=True, indent=2)
        out.write("\n")


def verify_runtime(stage):
    path = stage / MANIFEST
    _regular(path)
    if path.stat().st_size > 1_000_000:
        raise ValueError("Unexpected runtime manifest size.")
    expected = json.loads(path.read_bytes())
    if expected != _inventory(stage):
        raise ValueError("Runtime differs from the packaged build. Restage or reinstall LocalTable.")
    return expected


def verify_installed(root, stage):
    expected = verify_runtime(stage)
    _regular(root / MANIFEST)
    if ((root / MANIFEST).read_bytes() != (stage / MANIFEST).read_bytes()
            or _inventory(root, installed=True) != expected):
        raise ValueError("Installed files differ from the LocalTable package. Run the installer again.")


if __name__ == "__main__":
    if sys.argv[1:] == ["pane"]:
        sys.stdout.buffer.write(pane_html())
        sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "modules":
        stage_modules(Path(sys.argv[2]))
        sys.exit(0)
    if len(sys.argv) != 3 or sys.argv[1] not in ("create","verify"):
        sys.exit("Usage: integrity.py pane | modules|create|verify STAGE")
    stage = Path(sys.argv[2])
    if sys.argv[1] == "create":
        create_manifest(stage)
    verify_runtime(stage)
