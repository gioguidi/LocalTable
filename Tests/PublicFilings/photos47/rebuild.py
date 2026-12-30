"""Rebuild the photos47 test from TabRecSet without OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "1c0c07a8381efd464199b8e94fa7161436d44aee71e011c0cece40178cc40b15"}
LOCKS = {"photos-test": "5473785042e126cea2a23318aeb83dfdaa1bda48668f2631b56a263a6cbf81a5"}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)

if __name__ == "__main__":
    datasets.main()
