"""Audit the pinned McGill pages with Poppler. No download or recognition."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from scans27.verify_sources import verify


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    args = parser.parse_args()
    try:
        verify(args.sources.resolve(), "scans29-test")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
