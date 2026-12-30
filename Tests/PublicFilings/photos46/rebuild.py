"""Rebuild the photos46 test from TabRecSet without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "996853a5d2076a32478afe067499bccf4addc59bb977543fee3356f2e152feba"}
LOCKS = {"photos-test": "c34033d1e8bd96a8f1520d6b3fc6d81fc83c8db62f14a4f8cf51571ddf2cc207"}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
