"""Audit the pinned McGill pages with Poppler. No download or recognition."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS_27, digest


def verify_page(pdf, spec):
    page = str(spec["page"])
    pages = ["-f", page, "-l", page]
    where = f"{pdf.name}, page {page}"

    def output(tool, *args):
        return subprocess.check_output([tool, *pages, *args], text=True, timeout=60)

    images = output("pdfimages", "-list", pdf).splitlines()[2:]
    if len(images) != 1:
        raise ValueError(f"{where} expected one raster")
    fields = images[0].split()
    if len(fields) < 14 or fields[0] != page or fields[2] != "image":
        raise ValueError(f"{where} unexpected pdfimages output")
    width, height, xppi, yppi = (int(fields[index]) for index in (3, 4, 12, 13))
    if [width, height, xppi, yppi] != spec["scan"] or (xppi, yppi) != (200, 200):
        raise ValueError(f"{where} changed source image dimensions or resolution")
    info = output("pdfinfo", pdf)
    match = re.search(r"size:\s+([0-9.]+) x ([0-9.]+) pts", info)
    if not match:
        raise ValueError(f"{where} missing PDF page dimensions")
    page_width, page_height = map(float, match.groups())
    # Check each axis, allowing for PDF box rounding and scans extending beyond the trim.
    if width * 72 / xppi < page_width * 0.975 or height * 72 / yppi < page_height * 0.975:
        raise ValueError(f"{where} undersized raster")
    if output("pdftotext", pdf, "-").strip():
        raise ValueError(f"{where} unexpected searchable text")


def verify(sources, group):
    data = json.loads(MANIFESTS[group].read_text())
    for key, report in data["reports"].items():
        pdf = sources / f"{key}.pdf"
        if digest(pdf) != report["sha256"]:
            raise ValueError(f"Changed PDF {pdf.name}")
    for name, spec in data["tables"].items():
        verify_page(sources / (name.split("-")[0] + ".pdf"), spec)
    print(f"Verified {len(data['tables'])} single-raster pages without searchable text in {group}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--set", dest="group", choices=SCAN_SETS_27, required=True)
    args = parser.parse_args()
    try:
        verify(args.sources.resolve(), args.group)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
