"""Audit the new FRASER reports. Only --download makes network requests."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from banks34.verify_sources import check_file, check_page, fetch


def check_digits(pdf, spec):
    """Compare the visual transcription with existing archive text, including dates."""
    page = str(spec["page"])
    text = subprocess.check_output(
        ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60)
    cells = "".join(cell for row in spec["cells"] for cell in row)
    expected = re.sub("[^0-9]", "", cells)
    if not expected or expected not in re.sub("[^0-9]", "", text):
        raise ValueError(f"{pdf.name}, page {page} differs from the archive digit sequence")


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
        pdf = sources / (name.split("-")[0] + ".pdf")
        check_page(pdf, spec)
        check_digits(pdf, spec)
    print(f"Verified {len(data['reports'])} PDFs and {len(data['tables'])} scans and digit sequences.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--download", action="store_true", help="Fetch missing PDFs from FRASER")
    args = parser.parse_args()
    try:
        verify(args.sources.resolve(), download=args.download)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
