"""Rebuild the photos28 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "a5cdaa9012f1da9d27c273df39ecaf454c3e9c151097635ed73a9bafc4e18901"}
LOCKS = {"photos-test": "e60bbd7b0a50a2b179c0769540eead1a00f62489fc8d8d37672e2e2b1dc8f7a8"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
