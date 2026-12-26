"""Rebuild one 2.7 financial sample from verified local PDFs without OCR."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
GROUPS = ("financial-dev", "financial-test")
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import rebuild

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--set", choices=GROUPS, required=True)
    cli.add_argument("--sources", type=Path, required=True)
    cli.add_argument("--work", type=Path, required=True)
    args = cli.parse_args()
    count = rebuild(args.set, args.sources, args.work, manifests=HERE)
    print(f"Verified {count} {args.set} images and reference grids.")
