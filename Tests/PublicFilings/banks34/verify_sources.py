"""Audit the pinned FRASER page images. Only --download makes network requests."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "https://fraser.stlouisfed.org/files/docs/historical/"
LIMIT = 32 * 1024 * 1024


def check_file(pdf, report):
    with pdf.open("rb") as stream:
        if pdf.stat().st_size > LIMIT or hashlib.file_digest(stream, "sha256").hexdigest() != report["sha256"]:
            raise ValueError(f"Unexpected size or digest for {pdf.name}")


def fetch(pdf, report):
    url = report["url"]
    if not url.startswith(BASE):
        raise ValueError(f"Unexpected archive for {pdf.name}")
    with TemporaryDirectory(dir=pdf.parent) as tmp:
        target = Path(tmp) / pdf.name
        subprocess.run(["curl", "--disable", "--fail", "--silent", "--show-error", "--location",
                        "--proto", "=https", "--max-time", "120", "--max-filesize", str(LIMIT),
                        "--output", target, url], check=True, timeout=130)
        check_file(target, report)
        # Fail if the destination appeared while downloading.
        pdf.hardlink_to(target)


def check_page(pdf, spec):
    page = str(spec["page"])
    where = f"{pdf.name}, page {page}"

    def output(tool, *options):
        return subprocess.check_output([tool, "-f", page, "-l", page, *options, pdf],
                                       text=True, timeout=60)

    images = [row.split() for row in output("pdfimages", "-list").splitlines()[2:]]
    # Cleveland and Dallas include tiny markers alongside the full-page image.
    if not images or any(row[2:5] != ["stencil", "1", "1"] for row in images[1:]):
        raise ValueError(f"{where} expected one full-page scan")
    first = images[0]
    kind = "stencil" if "matrixPoints" in spec else "image"
    if len(first) < 14 or first[:3] != [page, "0", kind]:
        raise ValueError(f"{where} unexpected PDF image type or order")
    pixels = list(map(int, first[3:5]))
    ppi = list(map(int, first[12:14]))
    if pixels != spec["native"] or ppi != spec["ppi"]:
        raise ValueError(f"{where} changed scan size or resolution")
    match = re.search(r"size:\s+([0-9.]+) x ([0-9.]+) pts", output("pdfinfo"))
    if not match:
        raise ValueError(f"{where} missing PDF page size")
    points = list(map(float, match.groups()))
    if "matrixPoints" in spec and points != spec["matrixPoints"]:
        raise ValueError(f"{where} incorrect stencil size")
    for size, resolution, extent in zip(pixels, ppi, points, strict=True):
        if not 0.99 <= 72 * size / resolution / extent <= 1.01:
            raise ValueError(f"{where} raster and page dimensions disagree")


def verify(sources, *, download=False):
    data = json.loads((HERE / "banks-test.json").read_text())
    if download:
        sources.mkdir(parents=True, exist_ok=True)
    for key, report in data["reports"].items():
        pdf = sources / f"{key}.pdf"
        if download and not pdf.exists():
            fetch(pdf, report)
        check_file(pdf, report)
    for name, spec in data["tables"].items():
        check_page(sources / (name.split("-")[0] + ".pdf"), spec)
    print(f"Verified {len(data['reports'])} PDFs and {len(data['tables'])} full-page scans.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--download", action="store_true", help="Fetch missing PDFs from FRASER")
    args = parser.parse_args()
    try:
        verify(args.sources.resolve(), download=args.download)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
