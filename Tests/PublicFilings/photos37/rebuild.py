"""Rebuild the photos37 test from TabRecSet and CORD v2 without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photos27.rebuild import CameraSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "80913057771c990c4e6e37630a1a7ccea8365ad5562476eb5eceb79c8ff3e9f5"}
LOCKS = {"photos-test": "f3dad494c87f1274afce7205adabda3e833e74b586da36dfb4cc5b9d3848f86b"}

datasets = CameraSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
