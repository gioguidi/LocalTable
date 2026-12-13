#!/usr/bin/env python3
"""Build dist/LocalTable.xlam locally, without loading Excel or running VBA.

Run ./Excel/build_addin.py. First use downloads build tools into Excel/build/.venv
on a Mac. Alternatively install Excel/build/requirements.txt in Python 3.10+.
Subsequent builds and the Excel add-in work without network access.
"""

import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
DIST = HERE.parent / "dist"
UI = "http://schemas.microsoft.com/office/2006/01/customui"
UI_REL = "http://schemas.microsoft.com/office/2006/relationships/ui/extensibility"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
UI_PART = "customUI/customUI.xml"
MODULE = "LocalTable"


def load_builder():
    """Use an existing install if available, or the isolated Mac build tools."""
    from importlib.metadata import PackageNotFoundError, version
    try:
        if sys.version_info >= (3, 10) and version("pyopenvba") == "6.6.0":
            from pyopenvba import ExcelFile
            return ExcelFile
    except PackageNotFoundError:
        pass
    python = HERE / "build/.venv/vba/bin/python"
    if Path(sys.executable) == python:
        raise SystemExit("Install Excel/build/requirements.txt in the build environment.")
    if not python.exists():
        subprocess.run(["/bin/bash", str(HERE / "build/bootstrap.sh")], check=True)
    os.execv(python, [str(python), str(Path(__file__).resolve())])


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def add_ribbon(parts, source):
    ribbon = (HERE / "customUI.xml").read_bytes()
    buttons = ET.fromstring(ribbon).findall(
        ".//ui:tab[@idMso='TabHome']/ui:group/ui:button", {"ui": UI}
    )
    require(buttons, "Expected at least one button on the Home tab")
    for button in buttons:
        callback = button.attrib["onAction"]
        pattern = rf"^Public Sub {re.escape(callback)}\(ByVal \w+ As (Office\.)?IRibbonControl\)"
        require(re.search(pattern, source, flags=re.MULTILINE | re.IGNORECASE),
                f"Missing ribbon callback {callback}")
    root = ET.fromstring(parts["_rels/.rels"])
    ET.SubElement(root, f"{{{REL_NS}}}Relationship",
                  Id="rIdLocalTable", Type=UI_REL, Target=UI_PART)
    ET.register_namespace("", REL_NS)
    parts["_rels/.rels"] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    parts[UI_PART] = ribbon
    # Replace the blank template's author and timestamps with add-in metadata.
    parts["docProps/core.xml"] = b'''<?xml version="1.0" encoding="UTF-8"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:title>LocalTable</dc:title>
  <dc:description>Insert a table from a picture or the clipboard using on-device recognition.</dc:description>
</cp:coreProperties>'''


def verify(path, source, excel_file):
    with ZipFile(path) as z:
        require(z.testzip() is None, "Invalid add-in archive")
        for name in z.namelist():
            if name.endswith((".xml", ".rels")):
                ET.fromstring(z.read(name))
        require(b"application/vnd.ms-excel.addin.macroEnabled.main+xml"
                in z.read("[Content_Types].xml"), "Unexpected workbook type")
        require(b"vbaProject.bin" in z.read("xl/_rels/workbook.xml.rels"),
                "Missing VBA project relationship")
        require(any(rel.get("Type") == UI_REL and rel.get("Target") == UI_PART
                    for rel in ET.fromstring(z.read("_rels/.rels"))),
                "Missing ribbon relationship")
    with excel_file(path) as wb:
        require(set(wb.module_names()) == {"ThisWorkbook", "Sheet1", MODULE},
                "Unexpected VBA modules")
        require(wb.get_module(MODULE) == source, "VBA source mismatch")
        for name in ("ThisWorkbook", "Sheet1"):
            require(all(line.startswith("Attribute VB_") for line in wb.get_module(name).splitlines()),
                    "Unexpected code in a document module")


def main():
    excel_file = load_builder()
    source = (HERE / "LocalTable.bas").read_text(encoding="utf-8-sig").rstrip("\n") + "\n"
    require(source.startswith(f'Attribute VB_Name = "{MODULE}"\n'), "Incorrect module name")
    source = source.replace("\n", "\r\n")
    DIST.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=DIST) as folder:
        blank = Path(folder) / "blank.xlam"
        output = Path(folder) / "LocalTable.xlam"
        with excel_file.create_new(blank) as wb:
            wb.vba_project().rename_module("Module1", MODULE)
            wb.set_module(MODULE, source)
            wb.save()
        with ZipFile(blank) as z:
            parts = {name: z.read(name) for name in z.namelist()}
        add_ribbon(parts, source)
        with ZipFile(output, "w") as z:
            for name, data in parts.items():
                z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        verify(output, source, excel_file)
        output.replace(DIST / output.name)
    print(f"Built and verified {DIST / 'LocalTable.xlam'}")


if __name__ == "__main__":
    main()
