"""Rebuild the photos30 test from TabRecSet without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "ac87c2fd6042a787b751ef2b5a2aff8335c442a1793182fd72742955d8bb9e44"}
LOCKS = {"photos-test": "30de2d7870e0476fb25c1695c042dc0e06f13f2b4bbad9f8f21265458d40bc56"}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
