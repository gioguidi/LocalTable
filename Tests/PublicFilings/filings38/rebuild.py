"""Rebuild collection 38 with the shared annual report extractor."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import rebuild

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", choices=("financial-test",), default="financial-test")
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    count = rebuild(args.set, args.sources, args.work, manifests=HERE)
    print(f"Verified {count} annual report images and reference grids.")
